"""Testes para o decorator langfuse_tracing."""

import uuid
from unittest.mock import Mock, patch

import pytest
from fastapi import Request


# Mock das configurações antes de importar o módulo
@pytest.fixture(autouse=True)
def mock_module_configs():
    """Mock das configurações no nível do módulo."""
    mock_frontends = Mock()
    mock_frontends.get_list = [
        "test-browser-uuid",
        "test-browser-dev-uuid",
        "test-teams-web-uuid",
        "test-teams-mobile-uuid",
    ]
    mock_frontends.CHATTCU_BROWSER = "test-browser-uuid"
    mock_frontends.CHATTCU_BROWSER_DEV = "test-browser-dev-uuid"
    mock_frontends.MS_TEAMSAPP_WEB = "test-teams-web-uuid"
    mock_frontends.MS_TEAMSAPP_MOBILE_DESK = "test-teams-mobile-uuid"

    mock_config = Mock()
    mock_config.AUTHORIZATED_FRONTENDS = mock_frontends

    with patch("src.decorator.langfuse_tracing.configs", mock_config):
        yield mock_config


class TestLangfuseDecorator:
    """Testes unitários para o decorator langfuse."""

    @pytest.fixture
    def mock_span(self):
        """Mock de span do OpenTelemetry."""
        return Mock()

    @pytest.fixture
    def create_request(self):
        """Factory para criar mocks de Request."""

        def _create(
            login="usuario@test.com",
            azp="test-browser-uuid",
            has_login=True,
            has_azp=True,
        ):
            request = Mock(spec=Request)
            decoded_token = Mock()

            if has_login:
                decoded_token.login = login
            else:
                # Remove o atributo simulando hasattr == False
                del decoded_token.login

            if has_azp:
                decoded_token.azp = azp
            else:
                # Remove o atributo simulando hasattr == False
                del decoded_token.azp

            request.state = Mock()
            request.state.decoded_token = decoded_token
            return request

        return _create

    @pytest.mark.asyncio
    async def test_decorator_funcao_async_com_request_como_argumento(
        self, create_request, mock_span
    ):
        """Testa decorator em função async com Request como argumento posicional."""
        request = create_request()

        with (
            patch(
                "src.decorator.langfuse_tracing.trace.get_current_span",
                return_value=mock_span,
            ),
            patch(
                "src.decorator.langfuse_tracing.uuid.uuid4",
                return_value=uuid.UUID("12345678-1234-5678-1234-567812345678"),
            ),
        ):
            from src.decorator.langfuse_tracing import langfuse

            @langfuse()
            async def async_endpoint(request: Request):
                return {"status": "ok"}

            result = await async_endpoint(request)

            assert result == {"status": "ok"}
            mock_span.set_attribute.assert_any_call(
                "langfuse.user.id", "usuario@test.com"
            )

            # Verifica que session.id foi configurado com o frontend
            session_calls = [
                call
                for call in mock_span.set_attribute.call_args_list
                if call[0][0] == "langfuse.session.id"
            ]
            assert len(session_calls) == 1
            assert session_calls[0][0][1].startswith("CHATTCU_BROWSER-")

    @pytest.mark.asyncio
    async def test_decorator_funcao_async_com_request_como_kwarg(
        self, create_request, mock_span
    ):
        """Testa decorator em função async com Request como keyword argument."""
        request = create_request()

        with patch(
            "src.decorator.langfuse_tracing.trace.get_current_span",
            return_value=mock_span,
        ):
            from src.decorator.langfuse_tracing import langfuse

            @langfuse()
            async def async_endpoint(data: dict, request: Request = None):
                return {"status": "ok", "data": data}

            result = await async_endpoint({"test": "data"}, request=request)

            assert result == {"status": "ok", "data": {"test": "data"}}
            mock_span.set_attribute.assert_any_call(
                "langfuse.user.id", "usuario@test.com"
            )

    def test_decorator_funcao_sync_com_request_como_argumento(
        self, create_request, mock_span
    ):
        """Testa decorator em função síncrona com Request como argumento."""
        request = create_request()

        with patch(
            "src.decorator.langfuse_tracing.trace.get_current_span",
            return_value=mock_span,
        ):
            from src.decorator.langfuse_tracing import langfuse

            @langfuse()
            def sync_endpoint(request: Request):
                return {"status": "ok"}

            result = sync_endpoint(request)

            assert result == {"status": "ok"}
            mock_span.set_attribute.assert_any_call(
                "langfuse.user.id", "usuario@test.com"
            )

    def test_decorator_funcao_sync_com_request_como_kwarg(
        self, create_request, mock_span
    ):
        """Testa decorator em função síncrona com Request como keyword argument."""
        request = create_request()

        with patch(
            "src.decorator.langfuse_tracing.trace.get_current_span",
            return_value=mock_span,
        ):
            from src.decorator.langfuse_tracing import langfuse

            @langfuse()
            def sync_endpoint(data: dict, request: Request = None):
                return {"status": "ok", "data": data}

            result = sync_endpoint({"test": "data"}, request=request)

            assert result == {"status": "ok", "data": {"test": "data"}}
            mock_span.set_attribute.assert_any_call(
                "langfuse.user.id", "usuario@test.com"
            )

    @pytest.mark.asyncio
    async def test_decorator_sem_request_nao_configura_span(self, mock_span):
        """Testa que decorator não configura span quando Request não está presente."""
        with patch(
            "src.decorator.langfuse_tracing.trace.get_current_span",
            return_value=mock_span,
        ):
            from src.decorator.langfuse_tracing import langfuse

            @langfuse()
            async def async_endpoint_no_request(data: str):
                return {"data": data}

            result = await async_endpoint_no_request("test")

            assert result == {"data": "test"}
            mock_span.set_attribute.assert_not_called()

    @pytest.mark.asyncio
    async def test_decorator_request_sem_login_usa_desconhecido(
        self, create_request, mock_span
    ):
        """Testa que decorator usa 'desconhecido' quando login não está presente."""
        request = create_request(has_login=False)

        with patch(
            "src.decorator.langfuse_tracing.trace.get_current_span",
            return_value=mock_span,
        ):
            from src.decorator.langfuse_tracing import langfuse

            @langfuse()
            async def async_endpoint(request: Request):
                return {"status": "ok"}

            await async_endpoint(request)

            mock_span.set_attribute.assert_any_call("langfuse.user.id", "desconhecido")

    @pytest.mark.asyncio
    async def test_decorator_azp_nao_chattcu_usa_origem(
        self, create_request, mock_span
    ):
        """Testa que decorator usa 'origem-{azp}' quando azp não é ChatTCU."""
        request = create_request(azp="outro-app-uuid")

        with patch(
            "src.decorator.langfuse_tracing.trace.get_current_span",
            return_value=mock_span,
        ):
            from src.decorator.langfuse_tracing import langfuse

            @langfuse()
            async def async_endpoint(request: Request):
                return {"status": "ok"}

            await async_endpoint(request)

            mock_span.set_attribute.assert_any_call(
                "langfuse.session.id", "origem-outro-app-uuid"
            )

    @pytest.mark.asyncio
    async def test_decorator_sem_azp_usa_desconhecido(self, create_request, mock_span):
        """Testa que decorator usa 'desconhecido' quando azp não está presente."""
        request = create_request(has_azp=False)

        with patch(
            "src.decorator.langfuse_tracing.trace.get_current_span",
            return_value=mock_span,
        ):
            from src.decorator.langfuse_tracing import langfuse

            @langfuse()
            async def async_endpoint(request: Request):
                return {"status": "ok"}

            await async_endpoint(request)

            mock_span.set_attribute.assert_any_call(
                "langfuse.session.id", "desconhecido"
            )

    @pytest.mark.asyncio
    async def test_decorator_chattcu_browser_dev_identifica_frontend(
        self, create_request, mock_span
    ):
        """Testa identificação do frontend ChatTCU Browser Dev."""
        request = create_request(azp="test-browser-dev-uuid")

        with (
            patch(
                "src.decorator.langfuse_tracing.trace.get_current_span",
                return_value=mock_span,
            ),
            patch(
                "src.decorator.langfuse_tracing.uuid.uuid4",
                return_value=uuid.UUID("12345678-1234-5678-1234-567812345678"),
            ),
        ):
            from src.decorator.langfuse_tracing import langfuse

            @langfuse()
            async def async_endpoint(request: Request):
                return {"status": "ok"}

            await async_endpoint(request)

            session_calls = [
                call
                for call in mock_span.set_attribute.call_args_list
                if call[0][0] == "langfuse.session.id"
            ]
            assert len(session_calls) == 1
            assert session_calls[0][0][1].startswith("CHATTCU_BROWSER_DEV-")

    @pytest.mark.asyncio
    async def test_decorator_ms_teams_web_identifica_frontend(
        self, create_request, mock_span
    ):
        """Testa identificação do frontend MS Teams Web."""
        request = create_request(azp="test-teams-web-uuid")

        with (
            patch(
                "src.decorator.langfuse_tracing.trace.get_current_span",
                return_value=mock_span,
            ),
            patch(
                "src.decorator.langfuse_tracing.uuid.uuid4",
                return_value=uuid.UUID("12345678-1234-5678-1234-567812345678"),
            ),
        ):
            from src.decorator.langfuse_tracing import langfuse

            @langfuse()
            async def async_endpoint(request: Request):
                return {"status": "ok"}

            await async_endpoint(request)

            session_calls = [
                call
                for call in mock_span.set_attribute.call_args_list
                if call[0][0] == "langfuse.session.id"
            ]
            assert len(session_calls) == 1
            assert session_calls[0][0][1].startswith("MS_TEAMSAPP_WEB-")

    @pytest.mark.asyncio
    async def test_decorator_ms_teams_mobile_identifica_frontend(
        self, create_request, mock_span
    ):
        """Testa identificação do frontend MS Teams Mobile/Desktop."""
        request = create_request(azp="test-teams-mobile-uuid")

        with (
            patch(
                "src.decorator.langfuse_tracing.trace.get_current_span",
                return_value=mock_span,
            ),
            patch(
                "src.decorator.langfuse_tracing.uuid.uuid4",
                return_value=uuid.UUID("12345678-1234-5678-1234-567812345678"),
            ),
        ):
            from src.decorator.langfuse_tracing import langfuse

            @langfuse()
            async def async_endpoint(request: Request):
                return {"status": "ok"}

            await async_endpoint(request)

            session_calls = [
                call
                for call in mock_span.set_attribute.call_args_list
                if call[0][0] == "langfuse.session.id"
            ]
            assert len(session_calls) == 1
            assert session_calls[0][0][1].startswith("MS_TEAMSAPP_MOBILE_DESK-")

    @pytest.mark.asyncio
    async def test_decorator_preserva_metadata_funcao_async(self):
        """Testa que decorator preserva metadata da função async original."""
        from src.decorator.langfuse_tracing import langfuse

        @langfuse()
        async def async_endpoint(request: Request):
            """Docstring original."""
            return {"status": "ok"}

        assert async_endpoint.__name__ == "async_endpoint"
        assert async_endpoint.__doc__ == "Docstring original."

    def test_decorator_preserva_metadata_funcao_sync(self):
        """Testa que decorator preserva metadata da função síncrona original."""
        from src.decorator.langfuse_tracing import langfuse

        @langfuse()
        def sync_endpoint(request: Request):
            """Docstring original."""
            return {"status": "ok"}

        assert sync_endpoint.__name__ == "sync_endpoint"
        assert sync_endpoint.__doc__ == "Docstring original."

    @pytest.mark.asyncio
    async def test_decorator_propaga_retorno_funcao_async(
        self, create_request, mock_span
    ):
        """Testa que decorator propaga corretamente o retorno da função async."""
        request = create_request()

        with patch(
            "src.decorator.langfuse_tracing.trace.get_current_span",
            return_value=mock_span,
        ):
            from src.decorator.langfuse_tracing import langfuse

            @langfuse()
            async def async_endpoint(request: Request):
                return {"data": "test", "count": 42}

            result = await async_endpoint(request)

            assert result == {"data": "test", "count": 42}

    def test_decorator_propaga_retorno_funcao_sync(self, create_request, mock_span):
        """Testa que decorator propaga corretamente o retorno da função sync."""
        request = create_request()

        with patch(
            "src.decorator.langfuse_tracing.trace.get_current_span",
            return_value=mock_span,
        ):
            from src.decorator.langfuse_tracing import langfuse

            @langfuse()
            def sync_endpoint(request: Request):
                return {"data": "test", "count": 42}

            result = sync_endpoint(request)

            assert result == {"data": "test", "count": 42}

    @pytest.mark.asyncio
    async def test_frontend_desconhecido_para_azp_nao_mapeado(
        self, create_request, mock_span
    ):
        """Testa que retorna DESCONHECIDO para azp em get_list mas sem mapeamento específico."""
        # Cria request com azp válido mas não mapeado especificamente
        request = Mock(spec=Request)
        decoded_token = Mock()
        decoded_token.login = "usuario@test.com"
        decoded_token.azp = "outro-uuid-valido-mas-nao-mapeado"
        request.state = Mock()
        request.state.decoded_token = decoded_token

        # Adiciona o azp à lista de autorizados temporariamente
        with (
            patch(
                "src.decorator.langfuse_tracing.configs.AUTHORIZATED_FRONTENDS.get_list",
                [
                    "test-browser-uuid",
                    "test-browser-dev-uuid",
                    "test-teams-web-uuid",
                    "test-teams-mobile-uuid",
                    "outro-uuid-valido-mas-nao-mapeado",
                ],
            ),
            patch(
                "src.decorator.langfuse_tracing.trace.get_current_span",
                return_value=mock_span,
            ),
            patch(
                "src.decorator.langfuse_tracing.uuid.uuid4",
                return_value=uuid.UUID("12345678-1234-5678-1234-567812345678"),
            ),
        ):
            from src.decorator.langfuse_tracing import langfuse

            @langfuse()
            async def async_endpoint(request: Request):
                return {"status": "ok"}

            await async_endpoint(request)

            session_calls = [
                call
                for call in mock_span.set_attribute.call_args_list
                if call[0][0] == "langfuse.session.id"
            ]
            assert len(session_calls) == 1
            assert session_calls[0][0][1].startswith("DESCONHECIDO-")
