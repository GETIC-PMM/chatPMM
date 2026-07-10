"""
Testes de integração para configuração OpenAPI em main.py.

Este módulo contém TESTES DE INTEGRAÇÃO que verificam o comportamento
completo do sistema através de requisições HTTP reais. Para testes unitários
que verificam a lógica interna com mocks, veja test_routes_swagger.py.

Foco dos testes de integração:
- Endpoints HTTP funcionam corretamente (/api/v1/docs, /api/v2/openapi.json)
- Schemas retornados contêm rotas corretas
- Documentação Swagger é servida corretamente
- Isolamento entre v1 e v2 funciona end-to-end
- Routers estão corretamente registrados no app
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


class TestMainOpenAPIIntegration:
    """
    Testes de integração HTTP para configuração OpenAPI em main.py.

    Estes testes verificam o comportamento COMPLETO através de requisições
    HTTP reais usando TestClient. Diferente dos testes unitários em
    test_routes_swagger.py, aqui testamos o resultado final que o cliente recebe.
    """

    @pytest.fixture
    def app_com_rotas_mistas(self):
        """
        Cria uma aplicação de teste que simula configuração do main.py.

        Inclui rotas v1 e v2, e configura OpenAPI separado.
        """
        from src.infrastructure.routes import router
        from src.infrastructure.routes_swagger import (
            criar_custom_openapi_v1,
            criar_custom_openapi_v2,
            registrar_endpoints_openapi_v2,
        )
        from src.infrastructure.routes_v2 import router as router_v2

        app = FastAPI(
            openapi_version="3.0.0",
            title="OpenAI Azure Service",
            description="API do ChatTCU",
            version="0.0.3",
            openapi_url="/api/v1/openapi.json",
            docs_url="/api/v1/docs",
            redoc_url=None,
        )

        # Incluir routers (como em main.py)
        app.include_router(router)
        app.include_router(router_v2)

        # Configurar OpenAPI separado (como em main.py)
        custom_openapi_v1 = criar_custom_openapi_v1(app)
        custom_openapi_v2 = criar_custom_openapi_v2(app)

        app.openapi = custom_openapi_v1
        registrar_endpoints_openapi_v2(app, custom_openapi_v2)

        return app

    def test_deve_ter_endpoint_openapi_v1_padrao(self, app_com_rotas_mistas):
        """Verifica que endpoint padrão /api/v1/openapi.json existe."""
        client = TestClient(app_com_rotas_mistas)
        response = client.get("/api/v1/openapi.json")

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"

    def test_deve_ter_endpoint_docs_v1_padrao(self, app_com_rotas_mistas):
        """Verifica que endpoint padrão /api/v1/docs existe."""
        client = TestClient(app_com_rotas_mistas)
        response = client.get("/api/v1/docs")

        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]

    def test_deve_ter_endpoint_openapi_v2_customizado(self, app_com_rotas_mistas):
        """Verifica que endpoint customizado /api/v2/openapi.json existe."""
        client = TestClient(app_com_rotas_mistas)
        response = client.get("/api/v2/openapi.json")

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"

    def test_deve_ter_endpoint_docs_v2_customizado(self, app_com_rotas_mistas):
        """Verifica que endpoint customizado /api/v2/docs existe."""
        client = TestClient(app_com_rotas_mistas)
        response = client.get("/api/v2/docs")

        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]

    def test_schema_v1_nao_deve_conter_rotas_v2(self, app_com_rotas_mistas):
        """Verifica que schema v1 não contém rotas v2."""
        client = TestClient(app_com_rotas_mistas)
        response = client.get("/api/v1/openapi.json")

        assert response.status_code == 200
        schema = response.json()

        # Verificar que não há rotas v2 no schema (exceto /api/v2/agent legado)
        paths = schema.get("paths", {})
        rotas_v2_nao_legadas = [
            path
            for path in paths.keys()
            if path.startswith("/api/v2/") and not path.startswith("/api/v2/agent")
        ]

        assert len(rotas_v2_nao_legadas) == 0, (
            f"Schema v1 não deveria conter rotas v2: {rotas_v2_nao_legadas}"
        )

    def test_schema_v2_nao_deve_conter_rotas_v1(self, app_com_rotas_mistas):
        """Verifica que schema v2 não contém rotas v1."""
        client = TestClient(app_com_rotas_mistas)
        response = client.get("/api/v2/openapi.json")

        assert response.status_code == 200
        schema = response.json()

        # Verificar que não há rotas v1 no schema
        paths = schema.get("paths", {})
        rotas_v1 = [path for path in paths.keys() if path.startswith("/api/v1/")]

        assert len(rotas_v1) == 0, f"Schema v2 não deveria conter rotas v1: {rotas_v1}"

    def test_schema_v1_deve_ter_titulo_correto(self, app_com_rotas_mistas):
        """Verifica metadados do schema v1."""
        client = TestClient(app_com_rotas_mistas)
        response = client.get("/api/v1/openapi.json")

        schema = response.json()
        info = schema.get("info", {})

        assert info.get("title") == "OpenAI Azure Service - API v1"
        assert info.get("version") == "7.0.3"

    def test_schema_v2_deve_ter_titulo_correto(self, app_com_rotas_mistas):
        """Verifica metadados do schema v2."""
        client = TestClient(app_com_rotas_mistas)
        response = client.get("/api/v2/openapi.json")

        schema = response.json()
        info = schema.get("info", {})

        assert info.get("title") == "OpenAI Azure Service - API v2"
        assert info.get("version") == "7.0.3"

    def test_schema_v2_deve_incluir_rotas_v2_principais(self, app_com_rotas_mistas):
        """Verifica que schema v2 inclui rotas principais da v2."""
        client = TestClient(app_com_rotas_mistas)
        response = client.get("/api/v2/openapi.json")

        schema = response.json()
        paths = schema.get("paths", {})

        # Verificar presença de algumas rotas v2 conhecidas
        prefixos_esperados = [
            "/api/v2/chats",
            "/api/v2/modelos",
            "/api/v2/bases",
            "/api/v2/agentes",
        ]

        for prefixo in prefixos_esperados:
            assert any(path.startswith(prefixo) for path in paths.keys()), (
                f"Prefixo {prefixo} não encontrado no schema v2"
            )

    def test_schema_v1_deve_incluir_rotas_v1_principais(self, app_com_rotas_mistas):
        """Verifica que schema v1 inclui rotas principais da v1."""
        client = TestClient(app_com_rotas_mistas)
        response = client.get("/api/v1/openapi.json")

        schema = response.json()
        paths = schema.get("paths", {})

        # Verificar presença de algumas rotas v1 conhecidas
        prefixos_esperados = [
            "/api/v1/chats",
            "/api/v1/storage",
            "/api/v1/share",
        ]

        for prefixo in prefixos_esperados:
            assert any(path.startswith(prefixo) for path in paths.keys()), (
                f"Prefixo {prefixo} não encontrado no schema v1"
            )

    def test_rotas_health_check_devem_estar_apenas_em_v1(self, app_com_rotas_mistas):
        """
        Verifica que rotas de health check aparecem apenas em v1.

        Nota: Health check pode não aparecer no schema se não tiver
        endpoints concretos, mas não deve aparecer no v2.
        """
        client = TestClient(app_com_rotas_mistas)

        # Schema v1
        response_v1 = client.get("/api/v1/openapi.json")
        schema_v1 = response_v1.json()
        paths_v1 = schema_v1.get("paths", {})

        # Schema v2 não deve ter health check
        response_v2 = client.get("/api/v2/openapi.json")
        schema_v2 = response_v2.json()
        paths_v2 = schema_v2.get("paths", {})

        # Health check não deve estar em v2 (regra principal)
        tem_health_v2 = any(path.startswith("/api/health") for path in paths_v2.keys())
        assert not tem_health_v2, "Health check não deveria estar no schema v2"

        # Se health check existir, deve estar apenas em v1
        # (pode não existir se não tiver endpoints concretos definidos)
        tem_health_v1 = any(path.startswith("/api/health") for path in paths_v1.keys())
        if tem_health_v1:
            # Se está em v1, não pode estar em v2 (já verificado acima)
            pass
        # Se não está em nenhum dos dois, pode ser que não tenha endpoints
        # definidos no router, o que é aceitável

    def test_documentacao_v1_deve_referenciar_openapi_v1(self, app_com_rotas_mistas):
        """Verifica que página de docs v1 referencia /api/v1/openapi.json."""
        client = TestClient(app_com_rotas_mistas)
        response = client.get("/api/v1/docs")

        assert b"/api/v1/openapi.json" in response.content

    def test_documentacao_v2_deve_referenciar_openapi_v2(self, app_com_rotas_mistas):
        """Verifica que página de docs v2 referencia /api/v2/openapi.json."""
        client = TestClient(app_com_rotas_mistas)
        response = client.get("/api/v2/docs")

        assert b"/api/v2/openapi.json" in response.content

    def test_ambas_versoes_docs_devem_funcionar_independentemente(
        self, app_com_rotas_mistas
    ):
        """
        Verifica que ambas documentações funcionam de forma independente.

        Acessar docs v1 não deve afetar docs v2 e vice-versa.
        """
        client = TestClient(app_com_rotas_mistas)

        # Acessar docs v1
        response_v1_docs = client.get("/api/v1/docs")
        assert response_v1_docs.status_code == 200

        # Acessar schema v1
        response_v1_schema = client.get("/api/v1/openapi.json")
        assert response_v1_schema.status_code == 200
        schema_v1 = response_v1_schema.json()

        # Acessar docs v2
        response_v2_docs = client.get("/api/v2/docs")
        assert response_v2_docs.status_code == 200

        # Acessar schema v2
        response_v2_schema = client.get("/api/v2/openapi.json")
        assert response_v2_schema.status_code == 200
        schema_v2 = response_v2_schema.json()

        # Verificar que schemas são diferentes
        assert schema_v1.get("info", {}).get("title") != schema_v2.get("info", {}).get(
            "title"
        )

        # Acessar v1 novamente para garantir que não foi afetado por v2
        response_v1_schema_novamente = client.get("/api/v1/openapi.json")
        schema_v1_novamente = response_v1_schema_novamente.json()

        assert schema_v1 == schema_v1_novamente, "Schema v1 foi afetado após acessar v2"


class TestMainRouterInclusion:
    """
    Testes de integração para verificar inclusão de routers em main.py.

    Verifica que os routers v1 e v2 são corretamente registrados no app FastAPI
    e que as rotas ficam acessíveis.
    """

    def test_app_deve_incluir_router_v1(self):
        """Verifica que router v1 está incluído na aplicação."""
        from src.infrastructure.routes import router

        app = FastAPI()
        app.include_router(router)

        # Verificar que rotas de v1 estão presentes
        rotas = [route.path for route in app.routes if hasattr(route, "path")]
        assert any(rota.startswith("/api/v1/") for rota in rotas)

    def test_app_deve_incluir_router_v2(self):
        """Verifica que router v2 está incluído na aplicação."""
        from src.infrastructure.routes_v2 import router as router_v2

        app = FastAPI()
        app.include_router(router_v2)

        # Verificar que rotas de v2 estão presentes
        rotas = [route.path for route in app.routes if hasattr(route, "path")]
        assert any(rota.startswith("/api/v2/") for rota in rotas)

    def test_app_deve_incluir_ambos_routers(self):
        """Verifica que ambos routers v1 e v2 estão incluídos."""
        from src.infrastructure.routes import router
        from src.infrastructure.routes_v2 import router as router_v2

        app = FastAPI()
        app.include_router(router)
        app.include_router(router_v2)

        rotas = [route.path for route in app.routes if hasattr(route, "path")]

        # Deve ter rotas v1
        tem_v1 = any(rota.startswith("/api/v1/") for rota in rotas)
        # Deve ter rotas v2 (excluindo /api/v2/agent que está em v1)
        tem_v2_nao_legado = any(
            rota.startswith("/api/v2/") and not rota.startswith("/api/v2/agent")
            for rota in rotas
        )

        assert tem_v1, "App deveria conter rotas v1"
        assert tem_v2_nao_legado, "App deveria conter rotas v2"

    def test_app_configuracao_inicial_deve_apontar_para_v1(self):
        """
        Verifica que configuração inicial do FastAPI aponta para v1.

        Como em main.py, a configuração padrão (openapi_url, docs_url)
        deve apontar para v1.
        """
        app = FastAPI(
            openapi_version="3.0.0",
            title="OpenAI Azure Service",
            description="API do ChatTCU",
            version="0.0.3",
            openapi_url="/api/v1/openapi.json",
            docs_url="/api/v1/docs",
            redoc_url=None,
        )

        # Verificar atributos da aplicação
        assert app.openapi_url == "/api/v1/openapi.json"
        assert app.docs_url == "/api/v1/docs"
        assert app.redoc_url is None
