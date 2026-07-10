import asyncio
import gc
from typing import List, Optional

from fastapi import UploadFile

from src.core.agents.tic import tic_workflow as workflows
from src.core.agents.tic.nodes.analise_prestacao_contas_tic import (
    AnalisePrestacaoContasTIC,
)
from src.core.agents.tic.nodes.buscar_pecas_processo import (
    BuscarPecasProcesso,
)
from src.core.agents.tic.nodes.checagem_documentos_fiscais import (
    ChecagemDocumentosFiscais,
)
from src.core.agents.tic.nodes.verificacao_preenchimento_planilha_custos import (
    VerificacaoPreenchimentoPlanilhaCustos,
)
from src.core.agents.tic.tic_state import (
    AnalisePrestacaoContas,
    TicState,
)
from src.domain.schemas import ChatGptInput
from src.exceptions.tic_exception import TicException
from src.infrastructure.lang_graph.nodes.vote.static_vote_node import StaticVoteNodes
from src.infrastructure.lang_graph.state.vote_states import DocumentoVoto
from src.infrastructure.lang_graph.utils.llm_streams_utils import (
    EventSseStreamHandler,
    LLMHandler,
)
from src.infrastructure.security_tokens import DecodedEntraIDToken
from src.util.decorators_utils import monitorar_tempo_e_memoria


class Tic:
    def __init__(
        self,
        chat_input: ChatGptInput,
        token: DecodedEntraIDToken,
        app_origem: str,
        client_app_header: str,
        sse_handler: EventSseStreamHandler,
        files: Optional[List[UploadFile]],
        max_concurrent_pecas: int,
        max_concurrent_pdfs: int,
    ):
        self.sse_handler = sse_handler
        self.token = token
        self.chat_input = chat_input
        self.app_origem = app_origem
        self.client_app_header = client_app_header
        self.files = files
        self.max_concurrent_pecas = max_concurrent_pecas
        self.max_concurrent_pdfs = max_concurrent_pdfs

        self.llm_handler_tic = LLMHandler(
            entraid_token=token,
            model_name=self.chat_input.parametro_modelo_llm,
            verbose=False,
            stream=False,
            sse_handler=self.sse_handler,
        )

    async def executar_prompt(self):
        analise = AnalisePrestacaoContas()
        analise.num_processo = self.chat_input.prompt_usuario
        analise.modelo = self.chat_input.parametro_modelo_llm
        await acionar_agente_tic(
            self.token,
            self.app_origem,
            self.client_app_header,
            self.llm_handler_tic,
            self.sse_handler,
            analise,
            self.max_concurrent_pecas,
            self.max_concurrent_pdfs,
        )


@monitorar_tempo_e_memoria
async def acionar_agente_tic(
    token,
    app_origem,
    client_app_header,
    llm_handler_tic,
    sse_handler,
    analise: AnalisePrestacaoContas,
    max_concurrent_pecas: int,
    max_concurrent_pdfs: int,
):
    """
    Executa o agente TIC para análise de prestações de contas.

    Peças são gerenciadas via referência compartilhada (fora do estado)
    para evitar serialização e garantir eficiência de memória.

    Monitora tempo de execução e uso de memória através do decorator @monitorar_tempo_e_memoria.
    """
    # Referência compartilhada das peças entre nós (não serializada no estado)
    pecas_processadas: list[DocumentoVoto] = []

    try:
        nodes = StaticVoteNodes()
        buscar_pecas_processo = BuscarPecasProcesso(
            sse_handler,
            llm_handler_tic,
            analise.num_processo,
            pecas_processadas,
            max_concurrent_pecas,
            max_concurrent_pdfs,
        )
        checagem_documentos_fiscais = ChecagemDocumentosFiscais(
            sse_handler, pecas_processadas
        )
        verificacao_preenchimento_planilha_custos = (
            VerificacaoPreenchimentoPlanilhaCustos(sse_handler, pecas_processadas)
        )
        analise_prestacao_contas_tic = AnalisePrestacaoContasTIC(
            sse_handler, llm_handler_tic, analise
        )

        workflow_tic = workflows.build_workflow_tic(
            nodes,
            buscar_pecas_processo,
            verificacao_preenchimento_planilha_custos,
            checagem_documentos_fiscais,
            analise_prestacao_contas_tic,
        )
        initial_state = TicState.create_initial_state_tic(
            token, app_origem, client_app_header
        )
        initial_state["num_processo"] = analise.num_processo
        initial_state["analise"] = analise
        app = workflow_tic.compile()
        await app.ainvoke(initial_state)
    except TicException as erro:
        raise erro
    finally:
        await asyncio.to_thread(gc.collect)
