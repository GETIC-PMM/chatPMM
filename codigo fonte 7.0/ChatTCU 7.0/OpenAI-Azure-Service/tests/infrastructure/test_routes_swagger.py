"""
Testes unitários para o módulo routes_swagger.py.

Este módulo contém TESTES UNITÁRIOS que verificam o comportamento interno
das funções de geração de OpenAPI usando mocks. Para testes de integração
que verificam endpoints HTTP reais, veja test_main_openapi.py.

Foco dos testes unitários:
- Lógica de filtragem de rotas por versão
- Comportamento de cache (v1 usa cache, v2 não)
- Argumentos corretos passados para get_openapi()
- Registro de rotas no app FastAPI
"""

from unittest.mock import MagicMock, Mock, patch

import pytest
from fastapi import FastAPI
from fastapi.routing import APIRoute

from src.infrastructure.routes_swagger import (
    criar_custom_openapi_v1,
    criar_custom_openapi_v2,
    registrar_endpoint_docs_unificado,
    registrar_endpoints_openapi_v2,
)


class TestCriarCustomOpenApiV1:
    """
    Testes unitários para a função criar_custom_openapi_v1.

    Estes testes usam MOCKS para verificar a lógica interna da função,
    como argumentos passados, filtragem de rotas, e comportamento de cache.
    Para testes de integração que verificam o resultado HTTP final,
    veja test_main_openapi.py.
    """

    @pytest.fixture
    def app_mock(self):
        """Cria um mock da aplicação FastAPI com rotas de teste."""
        app = MagicMock(spec=FastAPI)
        app.openapi_schema = None

        # Criar rotas mock
        rota_v1 = Mock(spec=APIRoute)
        rota_v1.path = "/api/v1/test"

        rota_v2 = Mock(spec=APIRoute)
        rota_v2.path = "/api/v2/test"

        rota_health = Mock(spec=APIRoute)
        rota_health.path = "/api/health"

        app.routes = [rota_v1, rota_v2, rota_health]
        return app

    def test_deve_retornar_funcao(self, app_mock):
        """Verifica que criar_custom_openapi_v1 retorna uma função."""
        resultado = criar_custom_openapi_v1(app_mock)
        assert callable(resultado), "Deve retornar uma função callable"

    @patch("src.infrastructure.routes_swagger.get_openapi")
    def test_deve_filtrar_rotas_v2(self, mock_get_openapi, app_mock):
        """Verifica que rotas v2 são filtradas do schema v1."""
        mock_get_openapi.return_value = {"openapi": "3.0.0", "paths": {}}

        custom_openapi_v1 = criar_custom_openapi_v1(app_mock)
        custom_openapi_v1()

        # Verificar que get_openapi foi chamado
        assert mock_get_openapi.called

        # Obter as rotas passadas para get_openapi
        chamada_args = mock_get_openapi.call_args
        rotas_filtradas = chamada_args.kwargs["routes"]

        # Verificar que apenas rotas não-v2 foram incluídas
        paths_filtrados = [route.path for route in rotas_filtradas]
        assert "/api/v1/test" in paths_filtrados
        assert "/api/health" in paths_filtrados
        assert "/api/v2/test" not in paths_filtrados

    @patch("src.infrastructure.routes_swagger.get_openapi")
    def test_deve_usar_cache_se_schema_existe(self, mock_get_openapi, app_mock):
        """Verifica que o schema é cacheado após primeira geração."""
        schema_existente = {"openapi": "3.0.0", "info": {"title": "Cached"}}
        app_mock.openapi_schema = schema_existente

        custom_openapi_v1 = criar_custom_openapi_v1(app_mock)
        resultado = custom_openapi_v1()

        # Não deve chamar get_openapi se já existe schema
        assert not mock_get_openapi.called
        assert resultado == schema_existente

    @patch("src.infrastructure.routes_swagger.get_openapi")
    def test_deve_configurar_metadata_v1_corretamente(self, mock_get_openapi, app_mock):
        """Verifica que metadados corretos são passados para OpenAPI v1."""
        mock_get_openapi.return_value = {"openapi": "3.0.0"}

        custom_openapi_v1 = criar_custom_openapi_v1(app_mock)
        custom_openapi_v1()

        # Verificar argumentos da chamada
        chamada_args = mock_get_openapi.call_args
        assert chamada_args.kwargs["title"] == "OpenAI Azure Service - API v1"
        assert chamada_args.kwargs["version"] == "7.0.3"
        assert chamada_args.kwargs["description"] == "API do ChatTCU - Versão 1"

    @patch("src.infrastructure.routes_swagger.get_openapi")
    def test_deve_armazenar_schema_no_app(self, mock_get_openapi, app_mock):
        """Verifica que o schema gerado é armazenado no app."""
        schema_esperado = {"openapi": "3.0.0", "info": {"title": "Test"}}
        mock_get_openapi.return_value = schema_esperado

        custom_openapi_v1 = criar_custom_openapi_v1(app_mock)
        resultado = custom_openapi_v1()

        assert app_mock.openapi_schema == schema_esperado
        assert resultado == schema_esperado


class TestCriarCustomOpenApiV2:
    """
    Testes unitários para a função criar_custom_openapi_v2.

    Estes testes usam MOCKS para verificar a lógica interna da função,
    especialmente o comportamento de NÃO usar cache (diferente de v1).
    Para testes de integração HTTP, veja test_main_openapi.py.
    """

    @pytest.fixture
    def app_mock(self):
        """Cria um mock da aplicação FastAPI com rotas de teste."""
        app = MagicMock(spec=FastAPI)

        # Criar rotas mock
        rota_v1 = Mock(spec=APIRoute)
        rota_v1.path = "/api/v1/test"

        rota_v2_chats = Mock(spec=APIRoute)
        rota_v2_chats.path = "/api/v2/chats"

        rota_v2_modelos = Mock(spec=APIRoute)
        rota_v2_modelos.path = "/api/v2/modelos"

        rota_health = Mock(spec=APIRoute)
        rota_health.path = "/api/health"

        app.routes = [rota_v1, rota_v2_chats, rota_v2_modelos, rota_health]
        return app

    def test_deve_retornar_funcao(self, app_mock):
        """Verifica que criar_custom_openapi_v2 retorna uma função."""
        resultado = criar_custom_openapi_v2(app_mock)
        assert callable(resultado), "Deve retornar uma função callable"

    @patch("src.infrastructure.routes_swagger.get_openapi")
    def test_deve_filtrar_apenas_rotas_v2(self, mock_get_openapi, app_mock):
        """Verifica que apenas rotas v2 são incluídas no schema v2."""
        mock_get_openapi.return_value = {"openapi": "3.0.0", "paths": {}}

        custom_openapi_v2 = criar_custom_openapi_v2(app_mock)
        custom_openapi_v2()

        # Verificar que get_openapi foi chamado
        assert mock_get_openapi.called

        # Obter as rotas passadas para get_openapi
        chamada_args = mock_get_openapi.call_args
        rotas_filtradas = chamada_args.kwargs["routes"]

        # Verificar que apenas rotas v2 foram incluídas
        paths_filtrados = [route.path for route in rotas_filtradas]
        assert "/api/v2/chats" in paths_filtrados
        assert "/api/v2/modelos" in paths_filtrados
        assert "/api/v1/test" not in paths_filtrados
        assert "/api/health" not in paths_filtrados

    @patch("src.infrastructure.routes_swagger.get_openapi")
    def test_deve_configurar_metadata_v2_corretamente(self, mock_get_openapi, app_mock):
        """Verifica que metadados corretos são passados para OpenAPI v2."""
        mock_get_openapi.return_value = {"openapi": "3.0.0"}

        custom_openapi_v2 = criar_custom_openapi_v2(app_mock)
        custom_openapi_v2()

        # Verificar argumentos da chamada
        chamada_args = mock_get_openapi.call_args
        assert chamada_args.kwargs["title"] == "OpenAI Azure Service - API v2"
        assert chamada_args.kwargs["version"] == "7.0.3"
        assert chamada_args.kwargs["description"] == "API do ChatTCU - Versão 2"

    @patch("src.infrastructure.routes_swagger.get_openapi")
    def test_nao_deve_usar_cache(self, mock_get_openapi, app_mock):
        """
        Verifica que v2 não usa cache do app.openapi_schema.

        Diferente de v1, v2 sempre gera novo schema para evitar
        conflito com o schema v1 armazenado no app.
        """
        # Configurar schema existente (que seria de v1)
        app_mock.openapi_schema = {"openapi": "3.0.0", "info": {"title": "v1"}}
        mock_get_openapi.return_value = {"openapi": "3.0.0", "info": {"title": "v2"}}

        custom_openapi_v2 = criar_custom_openapi_v2(app_mock)
        resultado = custom_openapi_v2()

        # Deve sempre chamar get_openapi, mesmo com schema existente
        assert mock_get_openapi.called
        assert resultado["info"]["title"] == "v2"

    @patch("src.infrastructure.routes_swagger.get_openapi")
    def test_deve_incluir_todas_rotas_v2(self, mock_get_openapi, app_mock):
        """Verifica que todas as variações de rotas v2 são incluídas."""
        # Adicionar várias rotas v2 com prefixos diferentes
        rotas_v2 = [
            "/api/v2/chats",
            "/api/v2/chats/123",
            "/api/v2/modelos",
            "/api/v2/bases",
            "/api/v2/agentes",
        ]

        app_mock.routes = []
        for path in rotas_v2:
            rota = Mock(spec=APIRoute)
            rota.path = path
            app_mock.routes.append(rota)

        # Adicionar rota não-v2
        rota_v1 = Mock(spec=APIRoute)
        rota_v1.path = "/api/v1/test"
        app_mock.routes.append(rota_v1)

        mock_get_openapi.return_value = {"openapi": "3.0.0"}

        custom_openapi_v2 = criar_custom_openapi_v2(app_mock)
        custom_openapi_v2()

        # Verificar rotas filtradas
        chamada_args = mock_get_openapi.call_args
        rotas_filtradas = chamada_args.kwargs["routes"]
        paths_filtrados = [route.path for route in rotas_filtradas]

        # Todas as rotas v2 devem estar presentes
        for path in rotas_v2:
            assert path in paths_filtrados

        # Rota v1 não deve estar presente
        assert "/api/v1/test" not in paths_filtrados


class TestRegistrarEndpointsOpenApiV2:
    """Testes unitários para a função registrar_endpoints_openapi_v2."""

    @pytest.fixture
    def app_real(self):
        """Cria uma aplicação FastAPI real para verificar registro de rotas."""
        return FastAPI()

    @pytest.fixture
    def custom_openapi_v2_func(self):
        """Cria uma função mock que retorna schema OpenAPI v2."""

        def mock_func():
            return {
                "openapi": "3.0.0",
                "info": {"title": "API v2", "version": "0.0.3"},
                "paths": {"/api/v2/test": {}},
            }

        return mock_func

    def test_deve_registrar_endpoint_openapi_json(
        self, app_real, custom_openapi_v2_func
    ):
        """Verifica que endpoint /api/v2/openapi.json é registrado no app."""
        registrar_endpoints_openapi_v2(app_real, custom_openapi_v2_func)

        # Verificar que rota foi adicionada
        rotas = [route.path for route in app_real.routes]
        assert "/api/v2/openapi.json" in rotas

    def test_deve_registrar_endpoint_docs(self, app_real, custom_openapi_v2_func):
        """Verifica que endpoint /api/v2/docs é registrado no app."""
        registrar_endpoints_openapi_v2(app_real, custom_openapi_v2_func)

        # Verificar que rota foi adicionada
        rotas = [route.path for route in app_real.routes]
        assert "/api/v2/docs" in rotas

    def test_endpoints_devem_estar_ocultos_do_schema(
        self, app_real, custom_openapi_v2_func
    ):
        """Verifica que endpoints de documentação têm include_in_schema=False."""
        registrar_endpoints_openapi_v2(app_real, custom_openapi_v2_func)

        # Buscar rotas de documentação
        for route in app_real.routes:
            if route.path in ["/api/v2/openapi.json", "/api/v2/docs"]:
                assert not route.include_in_schema, (
                    f"Rota {route.path} deveria estar oculta (include_in_schema=False)"
                )

    @patch("src.infrastructure.routes_swagger.get_swagger_ui_html")
    def test_deve_configurar_swagger_ui_com_parametros_corretos(
        self, mock_swagger_ui, app_real, custom_openapi_v2_func
    ):
        """
        Verifica que get_swagger_ui_html é chamado com parâmetros corretos.

        Este é um teste unitário que verifica a CHAMADA da função,
        não o resultado HTTP (isso é testado em test_main_openapi.py).
        """
        from fastapi.testclient import TestClient

        mock_swagger_ui.return_value = "<html>Mocked Swagger UI</html>"

        registrar_endpoints_openapi_v2(app_real, custom_openapi_v2_func)
        client = TestClient(app_real)

        client.get("/api/v2/docs")

        # Verificar que get_swagger_ui_html foi chamado com parâmetros corretos
        assert mock_swagger_ui.called
        chamada_args = mock_swagger_ui.call_args
        assert chamada_args.kwargs["openapi_url"] == "/api/v2/openapi.json"
        assert chamada_args.kwargs["title"] == "ChatTCU - API v2 Documentation"
        assert (
            chamada_args.kwargs["oauth2_redirect_url"] == "/api/v2/docs/oauth2-redirect"
        )


class TestRegistrarEndpointDocsUnificado:
    """Testes para a função registrar_endpoint_docs_unificado."""

    @pytest.fixture
    def app_real(self):
        """Cria uma aplicação FastAPI real para verificar registro de rotas."""
        return FastAPI()

    def test_deve_registrar_endpoint_api_docs(self, app_real):
        """Verifica que endpoint /api/docs é registrado no app."""
        registrar_endpoint_docs_unificado(app_real)

        # Verificar que rota foi adicionada
        rotas = [route.path for route in app_real.routes]
        assert "/api/docs" in rotas

    def test_endpoint_deve_estar_oculto_do_schema(self, app_real):
        """Verifica que endpoint /api/docs tem include_in_schema=False."""
        registrar_endpoint_docs_unificado(app_real)

        # Buscar rota de documentação
        for route in app_real.routes:
            if route.path == "/api/docs":
                assert not route.include_in_schema, (
                    f"Rota {route.path} deveria estar oculta (include_in_schema=False)"
                )

    @patch("src.infrastructure.routes_swagger.get_swagger_ui_html_multiple_specs")
    def test_deve_chamar_funcao_com_urls_corretas(self, mock_multi_spec, app_real):
        """Verifica que get_swagger_ui_html_multiple_specs é chamado com URLs corretas."""
        from fastapi.testclient import TestClient
        from starlette.responses import HTMLResponse

        mock_multi_spec.return_value = HTMLResponse("<html>Mocked</html>")

        registrar_endpoint_docs_unificado(app_real)
        client = TestClient(app_real)

        client.get("/api/docs")

        # Verificar que função foi chamada
        assert mock_multi_spec.called

        # Verificar argumentos
        chamada_args = mock_multi_spec.call_args
        urls = chamada_args.kwargs["urls"]

        assert len(urls) == 2
        assert {"url": "/api/v1/openapi.json", "name": "v1"} in urls
        assert {"url": "/api/v2/openapi.json", "name": "v2"} in urls

    @patch("src.infrastructure.routes_swagger.get_swagger_ui_html_multiple_specs")
    def test_deve_definir_v2_como_primary(self, mock_multi_spec, app_real):
        """Verifica que API v2 é definida como primária por padrão."""
        from fastapi.testclient import TestClient
        from starlette.responses import HTMLResponse

        mock_multi_spec.return_value = HTMLResponse("<html>Mocked</html>")

        registrar_endpoint_docs_unificado(app_real)
        client = TestClient(app_real)

        client.get("/api/docs")

        chamada_args = mock_multi_spec.call_args
        assert chamada_args.kwargs["primary_name"] == "API v2"

    @patch("src.infrastructure.routes_swagger.get_swagger_ui_html_multiple_specs")
    def test_deve_usar_titulo_correto(self, mock_multi_spec, app_real):
        """Verifica que título correto é usado."""
        from fastapi.testclient import TestClient
        from starlette.responses import HTMLResponse

        mock_multi_spec.return_value = HTMLResponse("<html>Mocked</html>")

        registrar_endpoint_docs_unificado(app_real)
        client = TestClient(app_real)

        client.get("/api/docs")

        chamada_args = mock_multi_spec.call_args
        assert chamada_args.kwargs["title"] == "ChatTCU - Documentação API"

    @patch("src.infrastructure.routes_swagger.get_swagger_ui_html_multiple_specs")
    def test_deve_configurar_oauth2_redirect_url(self, mock_multi_spec, app_real):
        """Verifica que OAuth2 redirect URL é configurada corretamente."""
        from fastapi.testclient import TestClient
        from starlette.responses import HTMLResponse

        mock_multi_spec.return_value = HTMLResponse("<html>Mocked</html>")

        registrar_endpoint_docs_unificado(app_real)
        client = TestClient(app_real)

        client.get("/api/docs")

        chamada_args = mock_multi_spec.call_args
        assert chamada_args.kwargs["oauth2_redirect_url"] == "/api/docs/oauth2-redirect"

    def test_endpoint_deve_retornar_html(self, app_real):
        """Verifica que endpoint retorna HTML válido."""
        from fastapi.testclient import TestClient

        registrar_endpoint_docs_unificado(app_real)
        client = TestClient(app_real)

        response = client.get("/api/docs")

        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert "<html>" in response.text.lower()

    def test_html_deve_conter_swagger_ui(self, app_real):
        """Verifica que HTML contém elementos do Swagger UI."""
        from fastapi.testclient import TestClient

        registrar_endpoint_docs_unificado(app_real)
        client = TestClient(app_real)

        response = client.get("/api/docs")
        html = response.text

        # Verificar elementos essenciais
        assert "swagger-ui" in html.lower()
        assert "/api/v1/openapi.json" in html
        assert "/api/v2/openapi.json" in html
        assert "v1" in html
        assert "v2" in html

    def test_html_deve_incluir_configuracao_urls(self, app_real):
        """Verifica que configuração 'urls' está presente no HTML."""
        from fastapi.testclient import TestClient

        registrar_endpoint_docs_unificado(app_real)
        client = TestClient(app_real)

        response = client.get("/api/docs")
        html = response.text

        # Deve ter array 'urls' no JavaScript
        assert "urls:" in html or '"urls"' in html
        assert '"urls.primaryName"' in html or "'urls.primaryName'" in html
