"""
Configuração de documentação OpenAPI separada por versão.

Este módulo gerencia a geração de schemas OpenAPI independentes para as
APIs v1 (deprecated) e v2 (atual), permitindo que cada versão tenha a sua
própria documentação no Swagger/Redoc.
"""

from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi

from src.infrastructure.swagger_multi_spec import get_swagger_ui_html_multiple_specs


def criar_custom_openapi_v1(app):
    """
    Gera OpenAPI apenas para rotas v1 (não inclui /api/v2).

    Args:
        app: Instância da aplicação FastAPI

    Returns:
        Dict com o schema OpenAPI v1 filtrado
    """

    def custom_openapi_v1():
        """
        Gera OpenAPI apenas para rotas v1 (não inclui /api/v2).
        """
        if app.openapi_schema:
            return app.openapi_schema

        # Filtrar rotas que NÃO são /api/v2
        filtered_routes = []
        for route in app.routes:
            route_path = getattr(route, "path", "")
            if not route_path.startswith("/api/v2"):
                filtered_routes.append(route)

        openapi_schema = get_openapi(
            title="OpenAI Azure Service - API v1",
            version="7.0.3",
            description="API do ChatTCU - Versão 1",
            routes=filtered_routes,
        )
        app.openapi_schema = openapi_schema
        return app.openapi_schema

    return custom_openapi_v1


def criar_custom_openapi_v2(app):
    """
    Gera OpenAPI apenas para rotas v2 (/api/v2/*).

    Args:
        app: Instância da aplicação FastAPI

    Returns:
        Função que retorna o schema OpenAPI v2 filtrado
    """

    def custom_openapi_v2():
        """
        Gera OpenAPI apenas para rotas v2 (/api/v2/*).
        """
        # Filtrar apenas rotas /api/v2
        filtered_routes = []
        for route in app.routes:
            route_path = getattr(route, "path", "")
            if route_path.startswith("/api/v2"):
                filtered_routes.append(route)

        openapi_schema = get_openapi(
            title="OpenAI Azure Service - API v2",
            version="7.0.3",
            description="API do ChatTCU - Versão 2",
            routes=filtered_routes,
        )
        return openapi_schema

    return custom_openapi_v2


def registrar_endpoints_openapi_v2(app, custom_openapi_v2_func):
    """
    Registra os endpoints de documentação OpenAPI para API v2.

    Adiciona dois endpoints:
    - GET /api/v2/openapi.json: Retorna o schema OpenAPI v2
    - GET /api/v2/docs: UI do OpenAPI customizada para v2

    Args:
        app: Instância da aplicação FastAPI
        custom_openapi_v2_func: Função que gera o schema OpenAPI v2
    """

    @app.get("/api/v2/openapi.json", include_in_schema=False)
    async def get_openapi_v2():
        """Retorna o schema OpenAPI para API v2."""
        return custom_openapi_v2_func()

    @app.get("/api/v2/docs", include_in_schema=False)
    def openapi_ui_v2():
        """OpenAPI UI customizado para API v2."""
        return get_swagger_ui_html(
            openapi_url="/api/v2/openapi.json",
            title="ChatTCU - API v2 Documentation",
            oauth2_redirect_url="/api/v2/docs/oauth2-redirect",
        )


def registrar_endpoint_docs_unificado(app):
    """
    Registra o endpoint de documentação unificado com seletor de versões.

    Adiciona endpoint:
    - GET /api/docs: UI do OpenAPI com seletor entre v1 e v2

    Args:
        app: Instância da aplicação FastAPI
    """

    @app.get("/api/docs", include_in_schema=False)
    def openapi_ui_unificado():
        """OpenAPI UI unificado com seletor de versões."""
        return get_swagger_ui_html_multiple_specs(
            urls=[
                {"url": "/api/v1/openapi.json", "name": "v1"},
                {"url": "/api/v2/openapi.json", "name": "v2"},
            ],
            primary_name="API v2",
            title="ChatTCU - Documentação API",
            oauth2_redirect_url="/api/docs/oauth2-redirect",
        )
