import logging

from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkResponseDTO,
    ChunkResponseTypeEnum,
    ChunkStatusTypeEnum,
)

logger = logging.getLogger(__name__)


async def handle_exception_chunck(
    sse_handler, logger, error_type, error_message, node_name
):
    """
    Função auxiliar para tratar exceções e enviar mensagens de erro para o cliente.

    :param node_name:
    :param sse_handler: Instância do EventSseStreamHandler.
    :param logger: Logger para registrar mensagens de erro.
    :param error_type: Tipo da exceção (string descrevendo o erro).
    :param error_message: Mensagem detalhada da exceção.
    """
    logger.error(error_message)

    chunk_error = ChunkResponseDTO(
        type_msg=ChunkResponseTypeEnum.MESSAGE.value,
        status_node=ChunkStatusTypeEnum.ERROR.value,
        node_name=node_name,
        content=error_type + f": {error_message}",
    )

    await sse_handler.send_event(chunk_error)
    await sse_handler.send_stop_stream()
