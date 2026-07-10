import asyncio
import logging

from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


class HandleToolError:
    def __init__(self, sse_handler: EventSseStreamHandler):
        self.sse_handler = sse_handler

    def handle_tool_error(self, e: Exception):
        logger.error(
            Bcolors.string_bold_pink(f"Erro ao executar a ferramenta: {str(e)}")
        )

        # Agenda a tarefa sem bloquear
        try:
            loop = asyncio.get_event_loop()
            loop.create_task(
                self.sse_handler.send_business_error(
                    message=f"Desculpe, ocorreu um erro ao processar sua requisição: {str(e)}",
                    node_name=self.__class__.__name__,
                )
            )
        except RuntimeError:
            # Se não houver loop rodando, cria um novo
            asyncio.run(
                self.sse_handler.send_business_error(
                    message=f"Desculpe, ocorreu um erro ao processar sua requisição: {str(e)}",
                    node_name=self.__class__.__name__,
                )
            )

        return f"Desculpe, ocorreu um erro ao processar sua requisição: {str(e)}"
