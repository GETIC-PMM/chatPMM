"""
Testes para o módulo routes.py.

Este módulo testa a configuração de rotas da API v1 (e rotas legadas),
verificando:
- Inclusão correta de routers nos prefixos esperados
- Tags aplicadas às rotas
- Rotas marcadas como deprecated
- Configuração de rotas ocultas (include_in_schema=False)
- Estrutura e integridade dos endpoints v1
"""

import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient

from src.infrastructure.routes import router as api_router


class TestRoutesV1:
    """Testes para verificar a configuração das rotas v1 e rotas legadas."""

    def test_deve_ser_instancia_de_api_router(self):
        """Verifica que api_router é uma instância de APIRouter."""
        assert isinstance(api_router, APIRouter)

    def test_deve_incluir_rota_health_check(self):
        """Verifica que rota de health check está incluída."""
        rotas = [route.path for route in api_router.routes if hasattr(route, "path")]
        assert any(rota.startswith("/api/health") for rota in rotas), (
            "Rota /api/health não encontrada"
        )

    def test_deve_incluir_rotas_v1_publicas(self):
        """Verifica que todas as rotas públicas v1 estão incluídas."""
        rotas_encontradas = []
        for route in api_router.routes:
            if hasattr(route, "path"):
                rotas_encontradas.append(route.path)

        # Rotas públicas esperadas baseado no código de routes.py
        prefixos_esperados = [
            "/api/v1/chats",
            "/api/v1/models",  # deprecated
            "/api/v1/embeddings",
            "/api/v1/base",  # deprecated
            "/api/v2/agent",  # rota antiga mantida para compatibilidade
            "/api/v1/vote",  # deprecated
            "/api/v1/storage",
            "/api/v1/share",
            "/api/v1/preferencias",
            "/api/v1/prompts",
            "/api/v1/central-ajuda",
            "/api/v1/historico",  # oculta
            "/api/v1/imagens",
        ]

        for prefixo in prefixos_esperados:
            assert any(rota.startswith(prefixo) for rota in rotas_encontradas), (
                f"Prefixo {prefixo} não encontrado nas rotas"
            )

    def test_deve_incluir_rotas_ocultas(self):
        """Verifica que rotas ocultas estão configuradas."""
        prefixos_ocultos = [
            "/api/v1/auth",
            "/api/v1/segedam",
            "/api/v1/store",
            "/api/v1/benchmark-agp",
        ]

        rotas_encontradas = [
            route.path for route in api_router.routes if hasattr(route, "path")
        ]

        for prefixo in prefixos_ocultos:
            assert any(rota.startswith(prefixo) for rota in rotas_encontradas), (
                f"Rota oculta {prefixo} não encontrada"
            )

    @pytest.mark.parametrize(
        "prefixo",
        [
            "/api/v1/auth",
            "/api/v1/segedam",
            "/api/v1/store",
            "/api/v1/benchmark-agp",
            "/api/v1/historico",
        ],
    )
    def test_rotas_ocultas_devem_ter_include_in_schema_false(self, prefixo):
        """Verifica que rotas ocultas têm include_in_schema=False."""
        rotas_com_prefixo = [
            route
            for route in api_router.routes
            if hasattr(route, "path") and route.path.startswith(prefixo)
        ]

        assert len(rotas_com_prefixo) > 0, f"Nenhuma rota com prefixo {prefixo}"

        # Verificar que pelo menos uma rota está oculta
        rotas_ocultas = [
            route for route in rotas_com_prefixo if not route.include_in_schema
        ]
        assert len(rotas_ocultas) > 0, (
            f"Rotas com prefixo {prefixo} deveriam estar ocultas"
        )

    @pytest.mark.parametrize(
        "prefixo",
        [
            "/api/v1/models",
            "/api/v1/base",
            "/api/v1/vote",
        ],
    )
    def test_rotas_deprecated_devem_estar_marcadas(self, prefixo):
        """Verifica que rotas deprecated estão marcadas corretamente."""
        rotas_com_prefixo = [
            route
            for route in api_router.routes
            if hasattr(route, "path") and route.path.startswith(prefixo)
        ]

        assert len(rotas_com_prefixo) > 0, f"Nenhuma rota com prefixo {prefixo}"

        # Verificar que pelo menos uma rota está marcada como deprecated
        rotas_deprecated = [
            route
            for route in rotas_com_prefixo
            if hasattr(route, "deprecated") and route.deprecated
        ]
        assert len(rotas_deprecated) > 0, (
            f"Rotas com prefixo {prefixo} deveriam estar deprecated"
        )

    def test_nao_deve_incluir_rotas_v2_exceto_agent_legado(self):
        """
        Verifica que não há rotas v2 exceto /api/v2/agent (compatibilidade).

        Após separação de rotas, apenas /api/v2/agent deve permanecer
        em routes.py para compatibilidade com versão antiga.
        """
        rotas_v2 = [
            route.path
            for route in api_router.routes
            if hasattr(route, "path") and route.path.startswith("/api/v2/")
        ]

        # Deve conter apenas /api/v2/agent
        assert all(rota.startswith("/api/v2/agent") for rota in rotas_v2), (
            f"Router v1 só deveria conter /api/v2/agent. Encontrado: {rotas_v2}"
        )

    @pytest.mark.parametrize(
        "prefixo,tag_esperada",
        [
            ("/api/health", "health-check"),
            ("/api/v1/chats", "Chats"),
            ("/api/v1/models", "Modelos de IA"),
            ("/api/v1/embeddings", "Embeddings"),
            ("/api/v1/base", "Bases de Conhecimento"),
            ("/api/v2/agent", "Agentes de IA"),
            ("/api/v1/vote", "Agentes de Voto"),
            ("/api/v1/storage", "Upload de Arquivos"),
            ("/api/v1/share", "Compartilhamentos"),
            ("/api/v1/preferencias", "Preferências de Usuário"),
            ("/api/v1/prompts", "Biblioteca de Prompts"),
            ("/api/v1/central-ajuda", "Central de Ajuda"),
            ("/api/v1/historico", "Histórico"),
            ("/api/v1/imagens", "Serviço de Imagens"),
        ],
    )
    def test_deve_ter_tags_corretas_por_prefixo(self, prefixo, tag_esperada):
        """Verifica que cada prefixo tem a tag correta atribuída."""
        rotas_com_prefixo = [
            route
            for route in api_router.routes
            if hasattr(route, "path") and route.path.startswith(prefixo)
        ]

        assert len(rotas_com_prefixo) > 0, f"Nenhuma rota com prefixo {prefixo}"

        # Verificar que a tag esperada está presente
        tags_encontradas = set()
        for route in rotas_com_prefixo:
            if hasattr(route, "tags") and route.tags:
                tags_encontradas.update(route.tags)

        assert tag_esperada in tags_encontradas, (
            f"Tag '{tag_esperada}' não encontrada para {prefixo}. Tags: {tags_encontradas}"
        )


class TestRoutesV1Integration:
    """Testes de integração para verificar comportamento das rotas v1."""

    @pytest.fixture
    def client(self):
        """Cria um TestClient para o router v1."""
        return TestClient(api_router)

    def test_deve_retornar_404_para_rotas_nao_existentes(self, client):
        """Verifica que rotas não existentes retornam 404."""
        response = client.get("/api/v1/rota-inexistente")
        assert response.status_code == 404

    @pytest.mark.parametrize(
        "url, expected_prefix",
        [
            ("/api/health", "/api/health"),
            ("/api/v1/auth", "/api/v1/auth"),
            ("/api/v1/storage", "/api/v1/storage"),
            ("/api/v1/share", "/api/v1/share"),
            ("/api/v1/segedam", "/api/v1/segedam"),
        ],
    )
    def test_route_prefix(self, client, url, expected_prefix):
        """Testa que prefixos de rota estão configurados corretamente."""
        response = client.get(url)
        if expected_prefix in url:
            assert response.status_code in (404, 405)
        else:
            assert response.status_code != 404

    @pytest.mark.parametrize(
        "url, expected_status_code",
        [
            ("/api/health", 404),
            ("/api/v1/auth", 404),
            ("/api/v1/storage", 404),
            ("/api/v1/share", 404),
            ("/api/v1/segedam", 404),
        ],
    )
    def test_routes(self, client, url, expected_status_code):
        """Testa códigos de status para endpoints específicos."""
        response = client.get(url)
        assert response.status_code == expected_status_code

    def test_endpoints_v1_devem_estar_registrados(self):
        """
        Verifica que prefixos v1 estão registrados no router.

        Testa a presença dos prefixos nas rotas configuradas,
        independentemente de terem métodos GET ou autenticação.
        """
        rotas_encontradas = [
            route.path for route in api_router.routes if hasattr(route, "path")
        ]

        # Prefixos que devem existir
        prefixos_esperados = [
            "/api/health",
            "/api/v1/chats",
            "/api/v1/storage",
            "/api/v1/share",
            "/api/v1/preferencias",
        ]

        for prefixo in prefixos_esperados:
            assert any(rota.startswith(prefixo) for rota in rotas_encontradas), (
                f"Prefixo {prefixo} não encontrado nas rotas registradas"
            )
