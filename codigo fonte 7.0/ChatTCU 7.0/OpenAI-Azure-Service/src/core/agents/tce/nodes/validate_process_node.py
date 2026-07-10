import traceback

from aiohttp import ContentTypeError

from src.core.agents.vote_2_state import Vote2State
from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkResponseDTO,
    ChunkResponseTypeEnum,
    ChunkStatusTypeEnum,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.service.documento_service import obter_pecas_processo


class ValidateProcessNode:
    def __init__(self, sse_handler: EventSseStreamHandler):
        self.sse_handler = sse_handler

    async def __call__(self, state: Vote2State):
        state["current_node"] = "validate_process"
        Bcolors.print_bold_red("========== validate_process ==========")

        try:
            await self.sse_handler.send_start_step(
                "Validando processo no e-TCU...", self.__class__.__name__
            )

            pecas = await obter_pecas_processo(
                state["vote_request"].prompt_usuario, state["token"].login
            )

            if not pecas:
                await self._send_sse_error(
                    "Processo não encontrado no E-TCU. Verifique se o processo existe ou se você tem permissão "
                    + "para acessá-lo. Informe o número do processo válido:",
                    "validate_process",
                )
                return {**state, "pecas": [], "errors": ["Processo sem peças"]}

            return {**state, "pecas": pecas, "errors": []}

        except ContentTypeError as cte:
            Bcolors.print_bold_red(f"Erro de formato na API: {cte}")
            await self._send_sse_error(
                "Processo não encontrado no E-TCU. Verifique se o processo existe ou se você tem permissão para acessá-lo. "
                + "Informe o número do processo válido:",
                "validate_process",
            )
            return {**state, "pecas": [], "errors": [str(cte)]}

        except Exception as erro:
            Bcolors.print_bold_red(f"Erro inesperado no nó de validação: {erro}")
            traceback.print_exc()
            await self._send_sse_error(
                "Processo não encontrado no E-TCU. Verifique se o processo existe ou se você tem permissão para acessá-lo."
                + " Informe o número do processo válido:",
                "validate_process",
            )
            return {**state, "pecas": [], "errors": [str(erro)]}

    async def _send_sse_error(self, message: str, node_name: str):
        """Apenas envia a mensagem para o front-end via SSE."""
        chunk = ChunkResponseDTO(
            type_msg=ChunkResponseTypeEnum.CHAT_CONTENT,
            status_node=ChunkStatusTypeEnum.ERROR,
            node_name=node_name,
            content=message,
        )
        await self.sse_handler.send_event(chunk)
