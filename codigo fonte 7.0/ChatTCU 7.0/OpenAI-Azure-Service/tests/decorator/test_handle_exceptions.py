import asyncio
from concurrent.futures import CancelledError

import pytest
from fastapi import status

from src.decorator.handle_exceptions import (
    _DEFAULT_HANDLERS,
    _build_response,
    handle_exceptions_json,
)
from src.exceptions import BusinessException, QuotaException


class TestBuildResponse:
    """Testes unitários para a função _build_response."""

    def test_retorna_status_e_mensagem_para_excecao_conhecida(self):
        exc = BusinessException("campo obrigatório")
        response = _build_response(exc, _DEFAULT_HANDLERS)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert b"Erro negocial:" in response.body
        assert b"campo obrigat" in response.body

    def test_retorna_fallback_para_excecao_desconhecida(self):
        exc = RuntimeError("algo inesperado")
        response = _build_response(exc, _DEFAULT_HANDLERS)

        assert response.status_code == 500
        assert b"Erro interno: algo inesperado" in response.body

    def test_formata_mensagem_com_placeholder(self):
        exc = QuotaException("limite excedido")
        response = _build_response(exc, _DEFAULT_HANDLERS)

        assert response.status_code == status.HTTP_429_TOO_MANY_REQUESTS
        assert b"limite excedido" in response.body

    def test_mensagem_sem_placeholder_nao_substitui(self):
        exc = asyncio.TimeoutError()
        response = _build_response(exc, _DEFAULT_HANDLERS)

        assert response.status_code == status.HTTP_408_REQUEST_TIMEOUT
        assert b"problema de conex" in response.body


class TestHandleExceptionsJsonTimeoutError:
    """Testes para tratamento de asyncio.TimeoutError."""

    @pytest.fixture
    def decorated_func(self):
        @handle_exceptions_json()
        async def endpoint():
            raise asyncio.TimeoutError()

        return endpoint

    @pytest.mark.asyncio
    async def test_retorna_408(self, decorated_func):
        response = await decorated_func()

        assert response.status_code == status.HTTP_408_REQUEST_TIMEOUT

    @pytest.mark.asyncio
    async def test_mensagem_padrao_timeout(self, decorated_func):
        response = await decorated_func()

        assert b"problema de conex" in response.body


class TestHandleExceptionsJsonCancelledError:
    """Testes para tratamento de CancelledError."""

    @pytest.mark.asyncio
    async def test_retorna_408_e_mensagem(self):
        @handle_exceptions_json()
        async def endpoint():
            raise CancelledError("operação cancelada")

        response = await endpoint()

        assert response.status_code == status.HTTP_408_REQUEST_TIMEOUT
        assert b"Cancelamento" in response.body


class TestHandleExceptionsJsonBusinessException:
    """Testes para tratamento de BusinessException."""

    @pytest.mark.asyncio
    async def test_retorna_400(self):
        @handle_exceptions_json()
        async def endpoint():
            raise BusinessException("dados inválidos")

        response = await endpoint()

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert b"dados inv" in response.body


class TestHandleExceptionsJsonQuotaException:
    """Testes para tratamento de QuotaException."""

    @pytest.mark.asyncio
    async def test_retorna_429(self):
        @handle_exceptions_json()
        async def endpoint():
            raise QuotaException("cota esgotada")

        response = await endpoint()

        assert response.status_code == status.HTTP_429_TOO_MANY_REQUESTS
        assert b"cota esgotada" in response.body


class TestHandleExceptionsJsonExcecaoGenerica:
    """Testes para tratamento de exceções não mapeadas (fallback)."""

    @pytest.mark.asyncio
    async def test_retorna_500_para_excecao_nao_mapeada(self):
        @handle_exceptions_json()
        async def endpoint():
            raise ValueError("erro desconhecido")

        response = await endpoint()

        assert response.status_code == 500
        assert b"Erro interno" in response.body


class TestHandleExceptionsJsonExtraHandlers:
    """Testes para handlers customizados via extra_handlers."""

    @pytest.mark.asyncio
    async def test_extra_handler_sobrescreve_fallback(self):
        @handle_exceptions_json(
            extra_handlers={
                ValueError: (422, "Validação falhou: {exc}", "warning"),
            }
        )
        async def endpoint():
            raise ValueError("campo X inválido")

        response = await endpoint()

        assert response.status_code == 422
        assert b"campo X inv" in response.body

    @pytest.mark.asyncio
    async def test_extra_handler_nao_afeta_handlers_padrao(self):
        @handle_exceptions_json(
            extra_handlers={
                ValueError: (422, "Validação: {exc}", "warning"),
            }
        )
        async def endpoint():
            raise BusinessException("regra violada")

        response = await endpoint()

        assert response.status_code == status.HTTP_400_BAD_REQUEST


class TestHandleExceptionsJsonPreservaRetorno:
    """Testes para garantir que o decorator não interfere em execuções sem erro."""

    @pytest.mark.asyncio
    async def test_retorna_valor_original_sem_excecao(self):
        @handle_exceptions_json()
        async def endpoint():
            return {"resultado": "ok"}

        result = await endpoint()

        assert result == {"resultado": "ok"}

    @pytest.mark.asyncio
    async def test_preserva_argumentos_da_funcao(self):
        @handle_exceptions_json()
        async def endpoint(a, b, key=None):
            return {"a": a, "b": b, "key": key}

        result = await endpoint(1, 2, key="valor")

        assert result == {"a": 1, "b": 2, "key": "valor"}

    @pytest.mark.asyncio
    async def test_preserva_nome_da_funcao(self):
        @handle_exceptions_json()
        async def meu_endpoint():
            pass

        assert meu_endpoint.__name__ == "meu_endpoint"
