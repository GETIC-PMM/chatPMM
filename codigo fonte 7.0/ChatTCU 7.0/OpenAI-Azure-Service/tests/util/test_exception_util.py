"""
Testes para o módulo exception_util.

Verifica:
- Envio de mensagens de erro através do SSE handler
- Formatação correta de chunks de erro
- Registro de erros no logger
"""

from unittest.mock import AsyncMock, Mock

import pytest

from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkResponseTypeEnum,
    ChunkStatusTypeEnum,
)
from src.util.exception_util import handle_exception_chunck


class TestHandleExceptionChunck:
    """Testes para a função handle_exception_chunck."""

    @pytest.mark.asyncio
    async def test_deve_enviar_evento_de_erro(self):
        """Testa se envia evento de erro através do SSE handler."""
        mock_sse_handler = Mock()
        mock_sse_handler.send_event = AsyncMock()
        mock_sse_handler.send_stop_stream = AsyncMock()

        mock_logger = Mock()

        await handle_exception_chunck(
            sse_handler=mock_sse_handler,
            logger=mock_logger,
            error_type="ValueError",
            error_message="Valor inválido fornecido",
            node_name="test_node",
        )

        # Verifica que o erro foi logado
        mock_logger.error.assert_called_once_with("Valor inválido fornecido")

        # Verifica que o evento foi enviado
        assert mock_sse_handler.send_event.called
        chunk_error = mock_sse_handler.send_event.call_args[0][0]

        assert chunk_error.type_msg == ChunkResponseTypeEnum.MESSAGE.value
        assert chunk_error.status_node == ChunkStatusTypeEnum.ERROR.value
        assert chunk_error.node_name == "test_node"
        assert "ValueError" in chunk_error.content
        assert "Valor inválido fornecido" in chunk_error.content

        # Verifica que stop_stream foi chamado
        mock_sse_handler.send_stop_stream.assert_called_once()

    @pytest.mark.asyncio
    async def test_deve_formatar_mensagem_erro_corretamente(self):
        """Testa se a mensagem de erro é formatada corretamente."""
        mock_sse_handler = Mock()
        mock_sse_handler.send_event = AsyncMock()
        mock_sse_handler.send_stop_stream = AsyncMock()

        mock_logger = Mock()

        await handle_exception_chunck(
            sse_handler=mock_sse_handler,
            logger=mock_logger,
            error_type="CustomError",
            error_message="Mensagem personalizada",
            node_name="custom_node",
        )

        chunk_error = mock_sse_handler.send_event.call_args[0][0]
        assert chunk_error.content == "CustomError: Mensagem personalizada"

    @pytest.mark.asyncio
    async def test_deve_chamar_send_event_antes_de_stop_stream(self):
        """Testa se send_event é chamado antes de send_stop_stream."""
        mock_sse_handler = Mock()
        call_order = []

        async def mock_send_event(*args):
            call_order.append("send_event")

        async def mock_send_stop():
            call_order.append("send_stop_stream")

        mock_sse_handler.send_event = mock_send_event
        mock_sse_handler.send_stop_stream = mock_send_stop

        mock_logger = Mock()

        await handle_exception_chunck(
            sse_handler=mock_sse_handler,
            logger=mock_logger,
            error_type="Error",
            error_message="Mensagem",
            node_name="node",
        )

        assert call_order == ["send_event", "send_stop_stream"]

    @pytest.mark.asyncio
    async def test_deve_funcionar_com_mensagem_vazia(self):
        """Testa se funciona corretamente com mensagem de erro vazia."""
        mock_sse_handler = Mock()
        mock_sse_handler.send_event = AsyncMock()
        mock_sse_handler.send_stop_stream = AsyncMock()

        mock_logger = Mock()

        await handle_exception_chunck(
            sse_handler=mock_sse_handler,
            logger=mock_logger,
            error_type="EmptyError",
            error_message="",
            node_name="empty_node",
        )

        chunk_error = mock_sse_handler.send_event.call_args[0][0]
        assert chunk_error.content == "EmptyError: "
        mock_logger.error.assert_called_once_with("")

    @pytest.mark.asyncio
    async def test_deve_configurar_campos_corretos_no_chunk(self):
        """Testa se todos os campos do chunk são configurados corretamente."""
        mock_sse_handler = Mock()
        mock_sse_handler.send_event = AsyncMock()
        mock_sse_handler.send_stop_stream = AsyncMock()

        mock_logger = Mock()

        await handle_exception_chunck(
            sse_handler=mock_sse_handler,
            logger=mock_logger,
            error_type="TestError",
            error_message="Test message",
            node_name="test_node_123",
        )

        chunk_error = mock_sse_handler.send_event.call_args[0][0]

        # Verifica todos os campos
        assert hasattr(chunk_error, "type_msg")
        assert hasattr(chunk_error, "status_node")
        assert hasattr(chunk_error, "node_name")
        assert hasattr(chunk_error, "content")

        assert chunk_error.node_name == "test_node_123"
