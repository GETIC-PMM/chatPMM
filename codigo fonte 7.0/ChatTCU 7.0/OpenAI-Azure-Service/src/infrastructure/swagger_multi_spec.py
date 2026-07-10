"""
Utilitário para gerar documentação Swagger UI com múltiplas especificações OpenAPI.

Este módulo fornece uma função genérica e reutilizável para criar páginas
de documentação Swagger UI que permitem selecionar entre múltiplas definições
OpenAPI através de um dropdown.
"""

import json
from typing import Any, Dict, Optional

from fastapi.openapi.docs import swagger_ui_default_parameters
from starlette.responses import HTMLResponse

from src.domain.schemas import SwaggerUIConfig


def get_swagger_ui_html_multiple_specs(
    *,
    urls: list[dict[str, str]],
    primary_name: str,
    title: str,
    ui_config: Optional[SwaggerUIConfig] = None,
    oauth2_redirect_url: Optional[str] = None,
    init_oauth: Optional[Dict[str, Any]] = None,
    swagger_ui_parameters: Optional[Dict[str, Any]] = None,
) -> HTMLResponse:
    """
    Gera HTML do Swagger UI com suporte a múltiplas especificações OpenAPI.

    Esta função é uma versão customizada de get_swagger_ui_html() que permite
    múltiplas definições OpenAPI com um seletor dropdown, necessário porque
    a função padrão do FastAPI sempre adiciona o parâmetro 'url' (singular),
    o que conflita com 'urls' (plural) requerido pelo Swagger UI para múltiplas specs.

    Args:
        urls: Lista de dicionários com 'url' e 'name' para cada definição OpenAPI.
              Exemplo: [{"url": "/api/v1/openapi.json", "name": "API v1"}]
        primary_name: Nome da definição que deve ser selecionada por padrão.
                     Deve corresponder exatamente a um dos valores 'name' em urls.
        title: Título da página HTML (aparece na aba do navegador)
        ui_config: Configuração de URLs dos recursos do Swagger UI (opcional).
                  Se None, usa valores padrão do CDN.
        oauth2_redirect_url: URL de redirect do OAuth2 (opcional)
        init_oauth: Configurações de inicialização do OAuth2 (opcional)
        swagger_ui_parameters: Parâmetros adicionais do Swagger UI.
                              Serão mesclados com swagger_ui_default_parameters.

    Returns:
        HTMLResponse com a página completa do Swagger UI

    Exemplo de uso:
    Para adicionar uma página de documentação unificada com múltiplas especificações, importe a função
    'get_swagger_ui_html_multiple_specs' e utilize em uma rota FastAPI:
    from src.infrastructure.swagger_multi_spec import get_swagger_ui_html_multiple_specs, SwaggerUIConfig

    @app.get('/api/docs', include_in_schema=False)
    def unified_docs():
        return get_swagger_ui_html_multiple_specs(
            urls=[
                {'url': '/api/v1/openapi.json', 'name': 'API v1'},
                {'url': '/api/v2/openapi.json', 'name': 'API v2'},
            ],
            primary_name='API v2',
            title='Documentação Unificada',
        )

    # Para customizar URLs do CDN:
    @app.get('/api/docs', include_in_schema=False)
    def unified_docs():
        custom_config = SwaggerUIConfig(
            url_js='https://custom.cdn.com/swagger.js',
            url_css='https://custom.cdn.com/swagger.css',
        )
        return get_swagger_ui_html_multiple_specs(
            urls=[...],
            primary_name='API v2',
            title='Documentação',
            ui_config=custom_config,
        )
    """
    # Usar configuração padrão se não fornecida
    config = ui_config or SwaggerUIConfig()

    # Mesclar parâmetros customizados com os padrões
    current_swagger_ui_parameters = swagger_ui_default_parameters.copy()
    if swagger_ui_parameters:
        current_swagger_ui_parameters.update(swagger_ui_parameters)

    # Construir HTML base
    html = f"""<!DOCTYPE html>
<html>
<head>
    <link type="text/css" rel="stylesheet" href="{config.url_css}">
    <link rel="shortcut icon" href="{config.url_icone}">
    <title>{title}</title>
</head>
<body>
    <div id="swagger-ui"></div>
    <script src="{config.url_js}"></script>
    <script src="{config.url_preset_autonomo}"></script>
    <script>
    window.onload = function() {{
        const ui = SwaggerUIBundle({{
            urls: {json.dumps(urls)},
            "urls.primaryName": {json.dumps(primary_name)},
            dom_id: "#swagger-ui",
            deepLinking: true,
"""

    # Adicionar parâmetros customizados do Swagger UI
    for key, value in current_swagger_ui_parameters.items():
        html += f"            {json.dumps(key)}: {json.dumps(value)},\n"

    # Adicionar presets e plugins
    html += """            presets: [
                SwaggerUIBundle.presets.apis,
                SwaggerUIStandalonePreset
            ],
            plugins: [
                SwaggerUIBundle.plugins.DownloadUrl
            ],
            layout: "StandaloneLayout"
"""

    # Adicionar OAuth2 redirect URL se fornecido
    if oauth2_redirect_url:
        html += f",\n            oauth2RedirectUrl: window.location.origin + {json.dumps(oauth2_redirect_url)}"

    html += """
        })
"""

    # Adicionar inicialização OAuth2 se fornecido
    if init_oauth:
        html += f"""
        ui.initOAuth({json.dumps(init_oauth)})
"""

    # Fechar script e HTML
    html += """    }
    </script>
</body>
</html>
"""
    return HTMLResponse(html)
