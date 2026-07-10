import logging
import re
import traceback
from http.client import INTERNAL_SERVER_ERROR

from langchain_core.messages import HumanMessage

from src.domain.component_config import ComponentConfig
from src.domain.papel_enum import PapelEnum
from src.exceptions import BusinessException
from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkResponseDTO,
    ChunkResponseTypeEnum,
    ChunkStatusTypeEnum,
)
from src.infrastructure.lang_graph.dto.vote_request import (
    DocumentoVotePartProcessDTO,
    TipoGeracaoEnum,
)
from src.infrastructure.lang_graph.service.vote_elastic_service import (
    VoteElasticService,
)
from src.infrastructure.lang_graph.state.vote_states import SumarizerState
from src.infrastructure.lang_graph.utils.filtrar_pecas_util import (
    filtrar_pecas_para_envio,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.lang_graph.utils.vote_utils import (
    filtrar_ultimas_pecas_por_tipo,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.service import component_config_service as component_service
from src.service.documento_service import (
    obter_pecas_processo,
)

logger = logging.getLogger(__name__)


class FetchProcessPartsNode:
    """Busca as peças do processo através da integração com o sistema e-TCU."""

    def __init__(self, sse_handler: EventSseStreamHandler):
        self.sse_handler = sse_handler

    async def __call__(self, state: SumarizerState):
        vote_elastic = VoteElasticService()
        try:
            state["current_node"] = "fetch_process_parts"
            Bcolors.print_bold_red("==========fetch_process_parts==========")
            await self.sse_handler.send_start_step(
                "Buscando peças no e-tcu.", self.__class__.__name__
            )
            pecas = await obter_pecas_processo(
                state["vote_request"].prompt_usuario, state["token"].login
            )

            # nome_relator = await obter_nome_relator_processo(
            #     state["vote_request"].prompt_usuario, state["token"].login
            # )
            # state["nome_relator"] = (
            #     nome_relator if nome_relator else "NOME RELATOR NÃO ENCONTRADO"
            # )

            if not pecas:
                chunk_bussines_exception = ChunkResponseDTO(
                    type_msg=ChunkResponseTypeEnum.CHAT_CONTENT.value,
                    status_node=ChunkStatusTypeEnum.ERROR.value,
                    node_name="vote_execution",
                    content="Nenhuma peça encontrada, informe novamente o número do processo:",
                )
                await self.sse_handler.send_event(chunk_bussines_exception)
                raise BusinessException(
                    "Nenhuma peça encontrada.", INTERNAL_SERVER_ERROR
                )
            if "chat_id" in state and state["chat_id"]:
                await vote_elastic.add_message_to_chat(
                    chat_id=state["chat_id"],
                    content="Informe o número do processo:",
                    role=PapelEnum.SYSTEM,
                    vote_request=state["vote_request"],
                )

            chat_id, _ = await self.create_chat(state, vote_elastic)
            await self.process_chat_messages(chat_id, state, vote_elastic, pecas)
            return state
        except BusinessException as be:
            Bcolors.print_bold_red(f"BusinessException occurred: {be}")
            chunk_bussines_exception = ChunkResponseDTO(
                type_msg=ChunkResponseTypeEnum.MESSAGE.value,
                status_node=ChunkStatusTypeEnum.ERROR.value,
                node_name="vote_execution",
                content=be.message,
            )
            await self.sse_handler.send_event(chunk_bussines_exception)
        except Exception as erro:
            await self.handle_error(erro)

    async def create_chat(self, state, vote_elastic: VoteElasticService):
        """Verifica ou cria um novo chat no sistema."""
        if "chat_id" in state and state["chat_id"]:
            Bcolors.print_bold_blue(f"Usando chat existente: {state['chat_id']}")
            return state["chat_id"], None
        else:
            chat_id, title = await vote_elastic.create_vote_chat(
                state["vote_request"], state["token"], state["app_origem"]
            )
            Bcolors.print_bold_blue(f"Novo Chat ID: {chat_id} Título: {title}")
            state["chat_id"] = chat_id
            return chat_id, title

    # TODO: refatorar segregando responsabilidades
    async def process_chat_messages(
        self,
        chat_id: str,
        state: SumarizerState,
        vote_elastic: VoteElasticService,
        pecas,
    ):
        """Busca e Processa as mensagens do chat e envia eventos SSE."""
        vote_request = state["vote_request"]
        if vote_request.tipo_geracao == TipoGeracaoEnum.ACORDAO:
            pecas_default = filtrar_ultimas_pecas_por_tipo(
                pecas,
                1,
                [
                    "Instrução",
                    "Parecer do Ministério Público",
                ],
            )
        elif vote_request.tipo_geracao == TipoGeracaoEnum.TCE:
            pecas_default = filtrar_ultimas_pecas_por_tipo(
                pecas,
                1,
                [
                    "Instrução",
                    "Parecer do Ministério Público",
                ],
            )
        elif vote_request.tipo_geracao == TipoGeracaoEnum.EMBARGO_DECLARACAO:
            pecas_default = filtrar_ultimas_pecas_por_tipo(
                pecas,
                1,
                [
                    "Recurso - Inicial",
                    "Voto (Acórdão)",
                    "Relatório (Acórdão)",
                    "Acórdão",
                ],
            )
        else:
            pecas_default = filtrar_ultimas_pecas_por_tipo(
                pecas,
                1,
                [
                    "Instrução",
                    "Parecer do Ministério Público",
                    "Recurso - Inicial",
                    "Despacho de autoridade",
                ],
            )

        # 1 - o 'Recurso - Inicial' da lista filtrada
        ultimo_recurso = [
            peca for peca in pecas_default if peca.tipo_documento == "Recurso - Inicial"
        ]

        if ultimo_recurso and ultimo_recurso[0]:
            # 2 - todos recursos iniciais do dia do último recurso da lista geral caso existam, ordena crescente
            pecas_recursos_do_dia = [
                peca
                for peca in pecas
                if (
                    peca.tipo_documento == "Recurso - Inicial"
                    and peca.data_hora_juntada.date()
                    == ultimo_recurso[0].data_hora_juntada.date()
                )
            ]

            pecas_recursos_do_dia.sort(key=lambda p: p.numero_ordem_peca)

            if pecas_recursos_do_dia and len(pecas_recursos_do_dia) > 1:
                # 3 - o atual recurso da lista deve ser removido da pecas_default
                pecas_default.remove(ultimo_recurso[0])

                # 4 - primeira peça do dia é adicionada então na pecas_default
                primeiro_recurso_dia = (
                    [pecas_recursos_do_dia[0]] if pecas_recursos_do_dia else []
                )
                pecas_default.extend(primeiro_recurso_dia)

        await vote_elastic.add_message_to_chat(
            chat_id=chat_id,
            content=vote_request.prompt_usuario,
            role=PapelEnum.USER,
            vote_request=vote_request,
        )

        state["messages"].append(HumanMessage(vote_request.prompt_usuario))

        for peca in pecas_default:
            await self.sse_handler.send_founded_step(
                f"Peça {peca.numero_ordem_peca} encontrada.",
                self.__class__.__name__,
            )

        msg_system = self.format_system_message(
            vote_request.prompt_usuario, vote_request.tipo_geracao
        )
        await self.sse_handler.send_chatcontent_processing(
            msg_system, self.__class__.__name__
        )

        mensagem_elastic_id = await vote_elastic.add_message_to_chat(
            chat_id=chat_id,
            content=msg_system,
            role=PapelEnum.SYSTEM,
            vote_request=vote_request,
        )
        pecas_filtradas = filtrar_pecas_para_envio(pecas, vote_request.tipo_geracao)

        await self.sse_handler.send_metadata_as_done(
            {
                "chat_id": chat_id,
                "thread_id_checkpoint": vote_request.thread_id_checkpoint,
                "partsProcess": [peca.model_dump() for peca in pecas_filtradas[:100]],
                "partsProcessSelected": [peca.model_dump() for peca in pecas_default],
                "mensagem_elastic_id": mensagem_elastic_id,
            },
            self.__class__.__name__,
        )

        try:
            # salva o estado do componente com a pré-seleção, facilitando a recuperação em tela.
            content_data = [
                DocumentoVotePartProcessDTO(**peca.model_dump(exclude_none=True))
                for peca in pecas_default
            ]

            content_cache_todas_pecas = [
                DocumentoVotePartProcessDTO(**peca.model_dump(exclude_none=True))
                for peca in pecas_filtradas[:100]
            ]

            component_config = ComponentConfig(
                chat_id=chat_id,
                agent_id=(
                    vote_request.tipo_geracao.lower()
                    if vote_request.tipo_geracao
                    else "voto"
                ),
                component_name="PartsProcessLegacy",
                thread_id=vote_request.thread_id_checkpoint,
                content_data=[data.model_dump() for data in content_data],
                autor=state["token"].login,
                cache=[data.model_dump() for data in content_cache_todas_pecas],
            )

            comp_salvo = await component_service.inserir_ou_atualizar_component_config(
                component_config, is_cache=True
            )

        except Exception as erro:
            traceback.print_exc()
            logger.error(erro)

    @staticmethod
    def get_tipo_geracao_descricao(tipo_geracao: TipoGeracaoEnum):
        tipo_geracao_map = {
            TipoGeracaoEnum.ACORDAO: "acórdão de relação",
            TipoGeracaoEnum.VOTO: "voto",
            TipoGeracaoEnum.EMBARGO_DECLARACAO: "contexto de rejeição de embargos de declaração",
            TipoGeracaoEnum.TCE: "tce",
            TipoGeracaoEnum.OUTRO: "outros",
        }
        return tipo_geracao_map.get(
            tipo_geracao, "ATRIBUA UM TIPO NO CONTRATO TipoGeracaoEnum"
        )

    def format_system_message(self, number_process, tipo_geracao):
        """Formata a mensagem do sistema com o número do processo."""
        digits = re.sub(r"\D", "", str(number_process))

        if len(digits) < 11:
            digits = digits.zfill(11)

        prefix = digits[:-11]
        core = digits[-11:]
        formatted_core = f"{core[:3]}.{core[3:6]}/{core[6:10]}-{core[10:]}"
        formatted_number = f"({prefix}{formatted_core})"
        print(formatted_number)

        return (
            f"Pelo número que informou **{formatted_number}**, localizei algumas peças desse processo.\n"
            "Confira se as peças pré-selecionadas estão corretas e, caso precise, você pode alterá-las.\n"
            "Dica:\n"
            f" • **Para geração do {self.get_tipo_geracao_descricao(tipo_geracao)} é preciso informar pelo menos \
{'um tipo de cada: voto, acórdão, recurso e relatório.' if tipo_geracao == TipoGeracaoEnum.EMBARGO_DECLARACAO else 'uma instrução.'}**"
        )

    async def handle_error(self, erro):
        """Trata exceções e envia mensagens de erro via SSE."""

        logger.error(erro)
        traceback.print_exc()
        chunk_bussines_exception = ChunkResponseDTO(
            type_msg=ChunkResponseTypeEnum.CHAT_CONTENT.value,
            status_node=ChunkStatusTypeEnum.ERROR.value,
            node_name="vote_execution",
            content="Processo não encontrado no E-TCU. Verifique se o processo existe ou se você tem permissão para acessá-lo.\nInforme o número do processo válido:",
        )

        await self.sse_handler.send_event(chunk_bussines_exception)

        raise BusinessException(
            "Impossibilidade de buscar peças do processo", INTERNAL_SERVER_ERROR
        ) from erro
