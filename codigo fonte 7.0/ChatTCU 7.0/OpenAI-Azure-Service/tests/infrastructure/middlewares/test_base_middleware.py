"""
Testes para o middleware base.

Verifica:
- Implementação abstrata do método dispatch
- Funcionalidade de debug com VERBOSE
"""

from unittest.mock import AsyncMock, Mock, patch

import pytest
from starlette.requests import Request
from starlette.responses import Response

from src.infrastructure.middlewares.base_middleware import BaseMiddleware
from src.infrastructure.realtimeaudio.util_realtime import Bcolors


class TestBaseMiddleware:
    """Testes para o BaseMiddleware."""

    def test_deve_implementar_metodo_debug(self):
        """Verifica que a classe possui método _debug."""

        class ConcreteMiddleware(BaseMiddleware):
            async def dispatch(self, request: Request, call_next):
                return await call_next(request)

        middleware = ConcreteMiddleware(Mock())
        assert hasattr(middleware, "_debug")
        assert callable(middleware._debug)

    @patch("src.infrastructure.middlewares.base_middleware.VERBOSE", True)
    def test_debug_deve_imprimir_quando_verbose_true(self):
        """Verifica que _debug imprime quando VERBOSE é True."""

        class ConcreteMiddleware(BaseMiddleware):
            async def dispatch(self, request: Request, call_next):
                return await call_next(request)

        middleware = ConcreteMiddleware(Mock())

        with patch.object(Bcolors, "print_bold_blue") as mock_print:
            middleware._debug("Mensagem de teste")
            mock_print.assert_called_once_with("Mensagem de teste")

    @patch("src.infrastructure.middlewares.base_middleware.VERBOSE", False)
    def test_debug_nao_deve_imprimir_quando_verbose_false(self):
        """Verifica que _debug não imprime quando VERBOSE é False."""

        class ConcreteMiddleware(BaseMiddleware):
            async def dispatch(self, request: Request, call_next):
                return await call_next(request)

        middleware = ConcreteMiddleware(Mock())

        with patch.object(Bcolors, "print_bold_blue") as mock_print:
            middleware._debug("Mensagem de teste")
            mock_print.assert_not_called()

    @patch("src.infrastructure.middlewares.base_middleware.VERBOSE", True)
    def test_debug_deve_usar_metodo_customizado_quando_fornecido(self):
        """Verifica que _debug usa método customizado quando fornecido."""

        class ConcreteMiddleware(BaseMiddleware):
            async def dispatch(self, request: Request, call_next):
                return await call_next(request)

        middleware = ConcreteMiddleware(Mock())

        with patch.object(Bcolors, "print_bold_red") as mock_print:
            middleware._debug("Mensagem de teste", method=Bcolors.print_bold_red)
            mock_print.assert_called_once_with("Mensagem de teste")

    @pytest.mark.asyncio
    async def test_dispatch_deve_ser_implementado_por_subclasse(self):
        """Verifica que dispatch pode ser implementado por subclasse."""

        class ConcreteMiddleware(BaseMiddleware):
            async def dispatch(self, request: Request, call_next):
                response = await call_next(request)
                return response

        middleware = ConcreteMiddleware(Mock())

        mock_request = Mock(spec=Request)
        mock_call_next = AsyncMock(return_value=Response())

        response = await middleware.dispatch(mock_request, mock_call_next)

        assert isinstance(response, Response)
        mock_call_next.assert_called_once_with(mock_request)
