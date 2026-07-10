import json
import logging
from typing import List, Optional, override

from langchain.schema import Document
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.tools import Tool
from langgraph.graph import END, START, MessagesState, StateGraph

from src.core.agents.base_agent import USE_MCP_ETCU_TOOLS
from src.core.agents.sumarizador_refine.sumarizador_refine import (
    EstadoSumarizadorRefine,
    SumarizadorRefine,
)
from src.core.tools.etcu_tools import ETCUTools
from src.domain.mensagem import Mensagem
from src.domain.schemas import ChatGptInput
from src.domain.trecho import Trecho
from src.infrastructure.lang_graph.dto.chunk_response import ChunkStatusTypeEnum
from src.infrastructure.lang_graph.utils.llm_streams_utils import (
    EventSseStreamHandler,
    LLMHandler,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedToken

logger = logging.getLogger(__name__)

NOME_TOOL_OBTENCAO_DOC_PECA_PROCESSO_ETCU = (
    "obter_insumos_sumarizacao_peca_por_processo_e_numero_peca"
)


class SumarizadorPecaProcessoETCU(SumarizadorRefine):
    def __init__(
        self,
        chatinput: ChatGptInput,
        mensagem_sistema: Mensagem,
        mensagem_ia: Mensagem,
        llm: BaseChatModel,
        sse_handler: EventSseStreamHandler,
        token: DecodedToken,
        historico: Optional[List[BaseMessage]] = None,
        **kwargs,
    ):
        super().__init__(
            llm,
            chatinput,
            mensagem_sistema,
            mensagem_ia,
            sse_handler,
            token,
            historico=historico,
            **kwargs,
        )

        # define a fonte de informação antecipadamente para registro de que entrou na tool
        self.mensagem_sistema.arquivos_busca = "Processos e-TCU"

        self.numero_peca: str = None
        self.numero_processo: str = None
        self.prompt_usuario: str = None

        self.resumo: str = None
        self.docs: List[Document] = []

    @override
    async def _carrega_ferramentas_locais(self) -> List[Tool]:
        return []

    @override
    async def _obter_documento(self, estado: EstadoSumarizadorRefine):
        tools = (
            await self._carrega_ferramentas()
            if USE_MCP_ETCU_TOOLS
            else ETCUTools(self.token, self.get_janela_dinamica()).get_tools()
        )

        await self.sse_handler.send_start_step(
            "Obtendo a peça do processo E-TCU para sumarização",
            self.__class__.__name__,
        )

        Bcolors.print_bold_green(
            f"Obtendo documento da peça {str(self.numero_peca)} do processo {str(self.numero_processo)} ..."
        )

        docs = await self.invoca_ferramenta(
            tools,
            NOME_TOOL_OBTENCAO_DOC_PECA_PROCESSO_ETCU,
            {
                "numero_processo": str(self.numero_processo),
                "numero_peca": str(self.numero_peca),
            },
        )

        if USE_MCP_ETCU_TOOLS:
            docs = json.loads(docs) if docs else []
            docs = [Document(**d) for d in docs["structuredContent"]]

        self.docs = docs if docs else []

        return {**estado}

    @override
    async def _prepara_refinamento(self, estado: EstadoSumarizadorRefine):
        preffix = (
            f"Considerando que o conteúdo da peça {self.numero_peca}"
            + f" do processo {self.numero_processo} é"
        )

        self.prefixo = preffix

        return {
            **estado,
            "preffix": preffix,
        }

    @override
    async def _sumarizar_diretamente(self, estado: EstadoSumarizadorRefine):
        logger.info(
            "Invocando modelo para sumarização direta (Texto curto) de peça de processo do E-TCU ..."
        )

        content = (
            f"Considerando que o conteúdo da peça {self.numero_peca}"
            + f" do processo {self.numero_processo} é: "
            + f'"{self.docs[0].page_content}", {self.prompt_usuario}'
        )

        output_parser = StrOutputParser()

        (
            full_response,
            reasoning_content,
            _,
            _,
        ) = await LLMHandler.send(
            absolute_stream=self.chatinput.stream,
            sse_handler=self.sse_handler,
            messages=[HumanMessage(content=content)],
            llm=self.llm,
            node_name=self.__class__.__name__,
            output_parser=output_parser,
            status_node=ChunkStatusTypeEnum.STREAMING.value,
            trechos=self.mensagem_sistema.trechos,
            output_schema=self.saida_estruturada,
        )

        trecho = Trecho(conteudo=full_response)

        self.mensagem_sistema.trechos = [trecho]
        self.mensagem_ia.raciocinio = reasoning_content

        self.resumo = full_response

        return {**estado, "summary": full_response}

    @override
    async def monta_agente(self) -> None:
        logger.info("Montando Agente de Sumarização de Peças de Processos do E-TCU ...")

        workflow = StateGraph(MessagesState)

        workflow.add_node("obter_documento", self._obter_documento)
        workflow.add_node("sumarizar_diretamente", self._sumarizar_diretamente)
        workflow.add_node("prepara_refinamento", self._prepara_refinamento)
        workflow.add_node("gerar_resumo_inicial", self.gerar_resumo_inicial)
        workflow.add_node("refinar_resumo", self.refinar_resumo)

        workflow.add_edge(START, "obter_documento")
        workflow.add_conditional_edges("obter_documento", self._descobrir_tecnica)
        workflow.add_edge("prepara_refinamento", "gerar_resumo_inicial")
        workflow.add_conditional_edges("gerar_resumo_inicial", self.devo_refinar)
        workflow.add_conditional_edges("refinar_resumo", self.devo_refinar)
        workflow.add_edge("sumarizar_diretamente", END)

        app = workflow.compile()

        logger.info(
            "Agente de Sumarização de Peças de Processos do E-TCU montado com sucesso."
        )

        return app

    async def sumarizar(
        self,
        numero_peca: str,
        numero_processo: str,
        prompt_usuario: str = None,
    ) -> str:
        """
        Executa o processo de sumarização de uma peça de processo do E-TCU.

        :param numero_peca: Número da peça a ser sumarizada.
        :param numero_processo: Número do processo ao qual a peça pertence.
        :param prompt_usuario: Prompt fornecido pelo usuário.
        :return: Resumo gerado.
        """

        logger.info("Executando sumarização de peça de processo do E-TCU ...")

        self.numero_peca = numero_peca
        self.numero_processo = numero_processo
        self.prompt_usuario = prompt_usuario

        estado_inicial = {
            "numero_peca": numero_peca,
            "numero_processo": numero_processo,
            "prompt_usuario": prompt_usuario,
        }

        app = await self.monta_agente()

        await app.ainvoke(estado_inicial)

        logger.info("Sumarização de peça de processo do E-TCU concluída.")

        Bcolors.print_bold_green("Sumarização concluída.")

        self.mensagem_ia.conteudo = self.resumo
        self.mensagem_ia.arquivos_busca = self.mensagem_sistema.arquivos_busca
        self.mensagem_ia.trechos = self.mensagem_sistema.trechos

        return self.resumo
