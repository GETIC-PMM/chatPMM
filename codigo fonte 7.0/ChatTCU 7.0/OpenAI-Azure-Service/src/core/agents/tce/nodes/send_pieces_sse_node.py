import logging
import re

from src.core.agents.vote_2_state import Vote2State
from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkResponseDTO,
    ChunkResponseTypeEnum,
    ChunkStatusTypeEnum,
)
from src.infrastructure.lang_graph.dto.vote_request import TipoGeracaoEnum
from src.infrastructure.lang_graph.utils.filtrar_pecas_util import (
    filtrar_pecas_para_envio,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.lang_graph.utils.vote_utils import (
    filtrar_ultimas_pecas_por_tipo,
)

logger = logging.getLogger(__name__)


class SendProcessPartsSseNode:
    def __init__(self, sse_handler: EventSseStreamHandler):
        self.sse_handler = sse_handler

    async def __call__(self, state: Vote2State) -> Vote2State:
        pecas_default = []
        vote_request = state.get("vote_request")
        pecas = state.get("pecas", [])
        if vote_request.tipo_geracao == TipoGeracaoEnum.TCE:
            pecas_default = filtrar_ultimas_pecas_por_tipo(
                pecas,
                1,
                [
                    "Instrução",
                    "Parecer do Ministério Público",
                ],
            )
        elif vote_request.tipo_geracao == TipoGeracaoEnum.AC:
            # AQUI DEVERÁ SER ALTERADO PELO TIPO DO DOCUMENTO EXATO
            pecas_default = filtrar_ultimas_pecas_por_tipo(
                pecas,
                1,
                [
                    "Pronunciamento da Unidade",
                ],
            )
        elif vote_request.tipo_geracao == TipoGeracaoEnum.CC:
            pecas_default = filtrar_ultimas_pecas_por_tipo(
                pecas,
                1,
                [
                    "Instrução",
                ],
            )
        if not pecas_default:
            await self.sse_handler.send_event(
                ChunkResponseDTO(
                    type_msg=ChunkResponseTypeEnum.MESSAGE,
                    status_node=ChunkStatusTypeEnum.ERROR,
                    node_name="send_sse",
                    content="Nenhuma peça encontrada para exibir.",
                )
            )
            return state

        await self.sse_handler.send_start_step(
            "Enviando peças do processo...", self.__class__.__name__
        )

        for peca in pecas:
            await self.sse_handler.send_founded_step(
                f"Peça {peca.numero_ordem_peca} encontrada.",
                self.__class__.__name__,
            )
        np = state["vote_request"].prompt_usuario
        numero_processo = re.sub(r"\D", "", np).zfill(11)
        msg_system = f"Pelo número que informou **{numero_processo}**, localizei algumas peças desse processo."

        await self.sse_handler.send_chatcontent_processing(
            msg_system, self.__class__.__name__
        )

        pecas_filtradas = filtrar_pecas_para_envio(pecas, vote_request.tipo_geracao)

        await self.sse_handler.send_metadata_as_done(
            {
                "chat_id": state.get("chat_id"),
                "thread_id_checkpoint": (
                    vote_request.thread_id_checkpoint if vote_request else None
                ),
                "partsProcess": [peca.model_dump() for peca in pecas_filtradas[:100]],
                "partsProcessSelected": [peca.model_dump() for peca in pecas_default],
            },
            self.__class__.__name__,
        )

        return state
