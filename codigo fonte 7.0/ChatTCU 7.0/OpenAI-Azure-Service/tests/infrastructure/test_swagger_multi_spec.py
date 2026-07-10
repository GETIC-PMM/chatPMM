"""
Testes para o módulo swagger_multi_spec.py.

Este módulo testa a função get_swagger_ui_html_multiple_specs que permite
criar páginas de documentação Swagger UI com múltiplas especificações OpenAPI.
"""

from unittest.mock import patch

from src.domain.schemas import SwaggerUIConfig
from src.infrastructure.swagger_multi_spec import get_swagger_ui_html_multiple_specs


class TestGetSwaggerUiHtmlMultipleSpecs:
    """Testes para a função get_swagger_ui_html_multiple_specs."""

    def test_deve_retornar_html_response(self):
        """Verifica que a função retorna uma HTMLResponse."""
        resultado = get_swagger_ui_html_multiple_specs(
            urls=[
                {"url": "/api/v1/openapi.json", "name": "v1"},
                {"url": "/api/v2/openapi.json", "name": "v2"},
            ],
            primary_name="v2",
            title="Test API",
        )

        from starlette.responses import HTMLResponse

        assert isinstance(resultado, HTMLResponse)

    def test_deve_incluir_urls_no_html(self):
        """Verifica que as URLs são incluídas no HTML gerado."""
        urls = [
            {"url": "/api/v1/openapi.json", "name": "API v1"},
            {"url": "/api/v2/openapi.json", "name": "API v2"},
        ]

        resultado = get_swagger_ui_html_multiple_specs(
            urls=urls,
            primary_name="API v2",
            title="Test API",
        )

        html_content = resultado.body.decode("utf-8")

        # Verificar que as URLs estão presentes no HTML
        assert "/api/v1/openapi.json" in html_content
        assert "/api/v2/openapi.json" in html_content
        assert "API v1" in html_content
        assert "API v2" in html_content

    def test_deve_incluir_primary_name_no_html(self):
        """Verifica que o primary_name é incluído no HTML."""
        resultado = get_swagger_ui_html_multiple_specs(
            urls=[
                {"url": "/api/v1/openapi.json", "name": "v1"},
                {"url": "/api/v2/openapi.json", "name": "v2"},
            ],
            primary_name="v2",
            title="Test API",
        )

        html_content = resultado.body.decode("utf-8")
        assert '"urls.primaryName": "v2"' in html_content

    def test_deve_incluir_titulo_no_html(self):
        """Verifica que o título é incluído no HTML."""
        titulo = "Minha API de Teste"
        resultado = get_swagger_ui_html_multiple_specs(
            urls=[{"url": "/api/v1/openapi.json", "name": "v1"}],
            primary_name="v1",
            title=titulo,
        )

        html_content = resultado.body.decode("utf-8")
        assert f"<title>{titulo}</title>" in html_content

    def test_deve_incluir_swagger_ui_cdn_padrao(self):
        """Verifica que URLs do CDN do Swagger UI são incluídas por padrão."""
        resultado = get_swagger_ui_html_multiple_specs(
            urls=[{"url": "/api/v1/openapi.json", "name": "v1"}],
            primary_name="v1",
            title="Test",
        )

        html_content = resultado.body.decode("utf-8")
        assert "swagger-ui-dist@5/swagger-ui-bundle.js" in html_content
        assert "swagger-ui-dist@5/swagger-ui.css" in html_content
        assert "swagger-ui-dist@5/swagger-ui-standalone-preset.js" in html_content

    def test_deve_usar_urls_customizadas_do_cdn(self):
        """Verifica que URLs customizadas do CDN podem ser fornecidas."""
        custom_js = "https://custom.cdn.com/swagger.js"
        custom_css = "https://custom.cdn.com/swagger.css"
        custom_preset = "https://custom.cdn.com/preset.js"

        custom_config = SwaggerUIConfig(
            url_js=custom_js,
            url_css=custom_css,
            url_preset_autonomo=custom_preset,
        )

        resultado = get_swagger_ui_html_multiple_specs(
            urls=[{"url": "/api/v1/openapi.json", "name": "v1"}],
            primary_name="v1",
            title="Test",
            ui_config=custom_config,
        )

        html_content = resultado.body.decode("utf-8")
        assert custom_js in html_content
        assert custom_css in html_content
        assert custom_preset in html_content

    def test_deve_incluir_oauth2_redirect_url_quando_fornecido(self):
        """Verifica que *oauth2_redirect_url* é incluído quando fornecido."""
        oauth_url = "/api/docs/oauth2-redirect"
        resultado = get_swagger_ui_html_multiple_specs(
            urls=[{"url": "/api/v1/openapi.json", "name": "v1"}],
            primary_name="v1",
            title="Test",
            oauth2_redirect_url=oauth_url,
        )

        html_content = resultado.body.decode("utf-8")
        assert "oauth2RedirectUrl" in html_content
        assert oauth_url in html_content

    def test_nao_deve_incluir_oauth2_quando_nao_fornecido(self):
        """Verifica que *oauth2* não aparece quando não fornecido."""
        resultado = get_swagger_ui_html_multiple_specs(
            urls=[{"url": "/api/v1/openapi.json", "name": "v1"}],
            primary_name="v1",
            title="Test",
        )

        html_content = resultado.body.decode("utf-8")
        # oauth2RedirectUrl não deve estar no config do SwaggerUIBundle
        # mas pode aparecer no parâmetro da função
        assert "oauth2RedirectUrl: window.location.origin" not in html_content

    def test_deve_incluir_init_oauth_quando_fornecido(self):
        """Verifica que *initOAuth* é chamado quando *init_oauth* é fornecido."""
        init_oauth = {"clientId": "test-client", "appName": "Test App"}
        resultado = get_swagger_ui_html_multiple_specs(
            urls=[{"url": "/api/v1/openapi.json", "name": "v1"}],
            primary_name="v1",
            title="Test",
            init_oauth=init_oauth,
        )

        html_content = resultado.body.decode("utf-8")
        assert "ui.initOAuth" in html_content
        assert "test-client" in html_content

    def test_nao_deve_incluir_init_oauth_quando_nao_fornecido(self):
        """Verifica que *initOAuth* não aparece quando não fornecido."""
        resultado = get_swagger_ui_html_multiple_specs(
            urls=[{"url": "/api/v1/openapi.json", "name": "v1"}],
            primary_name="v1",
            title="Test",
        )

        html_content = resultado.body.decode("utf-8")
        assert "ui.initOAuth" not in html_content

    def test_deve_mesclar_swagger_ui_parameters_customizados(self):
        """Verifica que parâmetros customizados do Swagger UI são incluídos."""
        custom_params = {
            "displayRequestDuration": True,
            "filter": True,
            "syntaxHighlight.theme": "monokai",
        }

        resultado = get_swagger_ui_html_multiple_specs(
            urls=[{"url": "/api/v1/openapi.json", "name": "v1"}],
            primary_name="v1",
            title="Test",
            swagger_ui_parameters=custom_params,
        )

        html_content = resultado.body.decode("utf-8")
        assert '"displayRequestDuration": true' in html_content
        assert '"filter": true' in html_content
        assert '"syntaxHighlight.theme": "monokai"' in html_content

    @patch("src.infrastructure.swagger_multi_spec.swagger_ui_default_parameters")
    def test_deve_usar_parametros_padrao_do_fastapi(self, mock_defaults):
        """Verifica que parâmetros padrão do FastAPI são utilizados."""
        mock_defaults.copy.return_value = {
            "dom_id": "#swagger-ui",
            "layout": "BaseLayout",
        }

        resultado = get_swagger_ui_html_multiple_specs(
            urls=[{"url": "/api/v1/openapi.json", "name": "v1"}],
            primary_name="v1",
            title="Test",
        )

        html_content = resultado.body.decode("utf-8")
        assert '"dom_id": "#swagger-ui"' in html_content

    def test_deve_incluir_standalone_layout(self):
        """Verifica que *StandaloneLayout* é configurado."""
        resultado = get_swagger_ui_html_multiple_specs(
            urls=[{"url": "/api/v1/openapi.json", "name": "v1"}],
            primary_name="v1",
            title="Test",
        )

        html_content = resultado.body.decode("utf-8")
        assert 'layout: "StandaloneLayout"' in html_content

    def test_deve_incluir_presets_necessarios(self):
        """Verifica que os *presets* necessários são incluídos."""
        resultado = get_swagger_ui_html_multiple_specs(
            urls=[{"url": "/api/v1/openapi.json", "name": "v1"}],
            primary_name="v1",
            title="Test",
        )

        html_content = resultado.body.decode("utf-8")
        assert "SwaggerUIBundle.presets.apis" in html_content
        assert "SwaggerUIStandalonePreset" in html_content

    def test_deve_incluir_plugin_download_url(self):
        """Verifica que o *plugin* *DownloadUrl* é incluído."""
        resultado = get_swagger_ui_html_multiple_specs(
            urls=[{"url": "/api/v1/openapi.json", "name": "v1"}],
            primary_name="v1",
            title="Test",
        )

        html_content = resultado.body.decode("utf-8")
        assert "SwaggerUIBundle.plugins.DownloadUrl" in html_content

    def test_deve_funcionar_com_multiplas_urls(self):
        """Verifica que funciona com várias URLs de especificações."""
        urls = [
            {"url": "/api/v1/openapi.json", "name": "Version 1"},
            {"url": "/api/v2/openapi.json", "name": "Version 2"},
            {"url": "/api/v3/openapi.json", "name": "Version 3"},
            {"url": "/external/openapi.json", "name": "External API"},
        ]

        resultado = get_swagger_ui_html_multiple_specs(
            urls=urls,
            primary_name="Version 3",
            title="Multi-Version API",
        )

        html_content = resultado.body.decode("utf-8")

        # Verificar que todas as URLs estão presentes
        for url_info in urls:
            assert url_info["url"] in html_content
            assert url_info["name"] in html_content

    def test_deve_escapar_caracteres_especiais_no_json(self):
        """Verifica que caracteres especiais no JSON são tratados corretamente."""
        urls = [
            {"url": "/api/v1/openapi.json", "name": 'API v1 - "Production"'},
            {"url": "/api/v2/openapi.json", "name": "API v2 - 'Test'"},
        ]

        resultado = get_swagger_ui_html_multiple_specs(
            urls=urls,
            primary_name="API v2 - 'Test'",
            title='Test API with "quotes"',
        )

        # Não deve lançar exceção
        html_content = resultado.body.decode("utf-8")
        assert html_content  # Verificar que HTML foi gerado

    def test_deve_incluir_deep_linking(self):
        """Verifica que *deepLinking* está habilitado."""
        resultado = get_swagger_ui_html_multiple_specs(
            urls=[{"url": "/api/v1/openapi.json", "name": "v1"}],
            primary_name="v1",
            title="Test",
        )

        html_content = resultado.body.decode("utf-8")
        assert "deepLinking: true" in html_content

    def test_deve_incluir_favicon_padrao(self):
        """Verifica que o *favicon* padrão do FastAPI é incluído."""
        resultado = get_swagger_ui_html_multiple_specs(
            urls=[{"url": "/api/v1/openapi.json", "name": "v1"}],
            primary_name="v1",
            title="Test",
        )

        html_content = resultado.body.decode("utf-8")
        assert "fastapi.tiangolo.com/img/favicon.png" in html_content

    def test_deve_usar_favicon_customizado(self):
        """Verifica que um *favicon* customizado pode ser fornecido."""
        custom_favicon = "https://example.com/favicon.ico"
        custom_config = SwaggerUIConfig(url_icone=custom_favicon)

        resultado = get_swagger_ui_html_multiple_specs(
            urls=[{"url": "/api/v1/openapi.json", "name": "v1"}],
            primary_name="v1",
            title="Test",
            ui_config=custom_config,
        )

        html_content = resultado.body.decode("utf-8")
        assert custom_favicon in html_content
