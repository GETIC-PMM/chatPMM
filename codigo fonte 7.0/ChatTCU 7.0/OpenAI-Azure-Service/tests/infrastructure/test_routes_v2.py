"""
Testes para o módulo routes_v2.py.

Este módulo testa a configuração de rotas da API v2, verificando:
- Inclusão correta de routers nos prefixos esperados
- Tags aplicadas às rotas
- Configuração de rotas ocultas (include_in_schema=False)
- Estrutura e integridade dos endpoints v2
"""

import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient

from src.infrastructure.routes_v2 import router as router_v2


class TestRoutesV2:
    """Testes para verificar a configuração das rotas v2."""

    def test_deve_ser_instancia_de_api_router(self):
        """Verifica que router_v2 é uma instância de APIRouter."""
        assert isinstance(router_v2, APIRouter)

    def test_deve_incluir_todas_rotas_publicas_v2(self):
        """Verifica que todas as rotas públicas v2 estão incluídas."""
        # Coletar todas as rotas registradas
        rotas_encontradas = []
        for route in router_v2.routes:
            if hasattr(route, "path"):
                rotas_encontradas.append(route.path)

        # Rotas esperadas (baseado no código de routes_v2.py)
        prefixos_esperados = [
            "/api/v2/chats",
            "/api/v2/avaliacao",
            "/api/v2/modelos",
            "/api/v2/bases",
            "/api/v2/agentes",
            "/api/v2/armazenamento",
            "/api/v2/compartilhamentos",
            "/api/v2/processamento",
        ]

        # Verificar que cada prefixo esperado aparece em pelo menos uma rota
        for prefixo in prefixos_esperados:
            assert any(rota.startswith(prefixo) for rota in rotas_encontradas), (
                f"Prefixo {prefixo} não encontrado nas rotas"
            )

    def test_deve_conter_rota_oculta_processamento(self):
        """Verifica que a rota de processamento está marcada como oculta."""
        # Buscar rotas com prefixo /api/v2/processamento
        rotas_processamento = [
            route
            for route in router_v2.routes
            if hasattr(route, "path") and route.path.startswith("/api/v2/processamento")
        ]

        # Deve haver pelo menos uma rota de processamento
        assert len(rotas_processamento) > 0, "Nenhuma rota de processamento encontrada"

        # Verificar que pelo menos uma rota tem include_in_schema=False
        # (rotas ocultas do Swagger)
        rotas_ocultas = [
            route for route in rotas_processamento if not route.include_in_schema
        ]
        assert len(rotas_ocultas) > 0, (
            "Rotas de processamento deveriam estar ocultas (include_in_schema=False)"
        )

    @pytest.mark.parametrize(
        "prefixo,tag_esperada",
        [
            ("/api/v2/chats", "Chats"),
            ("/api/v2/avaliacao", "Reações e Feedbacks"),
            ("/api/v2/modelos", "Modelos de IA"),
            ("/api/v2/bases", "Bases de Conhecimento"),
            ("/api/v2/agentes", "Agentes de IA"),
            ("/api/v2/armazenamento", "Upload de Arquivos"),
            ("/api/v2/compartilhamentos", "Compartilhamentos"),
            ("/api/v2/processamento", "Processamento"),
        ],
    )
    def test_deve_ter_tags_corretas_por_prefixo(self, prefixo, tag_esperada):
        """Verifica que cada prefixo tem a tag correta atribuída."""
        # Buscar rotas com o prefixo especificado
        rotas_com_prefixo = [
            route
            for route in router_v2.routes
            if hasattr(route, "path") and route.path.startswith(prefixo)
        ]

        # Deve haver pelo menos uma rota com esse prefixo
        assert len(rotas_com_prefixo) > 0, (
            f"Nenhuma rota encontrada com prefixo {prefixo}"
        )

        # Verificar que a tag esperada está presente em pelo menos uma rota
        tags_encontradas = set()
        for route in rotas_com_prefixo:
            if hasattr(route, "tags") and route.tags:
                tags_encontradas.update(route.tags)

        assert tag_esperada in tags_encontradas, (
            f"Tag '{tag_esperada}' não encontrada para prefixo {prefixo}. Tags encontradas: {tags_encontradas}"
        )

    def test_nao_deve_ter_rotas_v1(self):
        rotas_v1 = [
            route.path
            for route in router_v2.routes
            if hasattr(route, "path") and "/api/v1/" in route.path
        ]

        assert len(rotas_v1) == 0, f"Router v2 não deveria conter rotas v1: {rotas_v1}"

    def test_todas_rotas_devem_comecar_com_api_v2(self):
        """Verifica que todas as rotas começam com /api/v2/."""
        rotas_invalidas = [
            route.path
            for route in router_v2.routes
            if hasattr(route, "path") and not route.path.startswith("/api/v2/")
        ]

        assert len(rotas_invalidas) == 0, (
            f"Todas as rotas v2 devem começar com /api/v2/. Rotas inválidas: {rotas_invalidas}"
        )


class TestRoutesV2Integration:
    """Testes de integração para verificar comportamento das rotas v2."""

    @pytest.fixture
    def client(self):
        """Cria um TestClient para o router v2."""
        return TestClient(router_v2)

    def test_deve_retornar_404_para_rotas_nao_existentes(self, client):
        """Verifica que rotas não existentes retornam 404."""
        response = client.get("/api/v2/rota-inexistente")
        assert response.status_code == 404

    def test_endpoints_v2_devem_estar_registrados(self):
        """
        Verifica que prefixos v2 estão registrados no router.

        Testa a presença dos prefixos nas rotas configuradas,
        independentemente de terem métodos GET ou autenticação.
        """
        rotas_encontradas = [
            route.path for route in router_v2.routes if hasattr(route, "path")
        ]

        # Prefixos que devem existir
        prefixos_esperados = [
            "/api/v2/chats",
            "/api/v2/avaliacao",
            "/api/v2/modelos",
            "/api/v2/bases",
            "/api/v2/agentes",
            "/api/v2/armazenamento",
            "/api/v2/compartilhamentos",
        ]

        for prefixo in prefixos_esperados:
            assert any(rota.startswith(prefixo) for rota in rotas_encontradas), (
                f"Prefixo {prefixo} não encontrado nas rotas registradas"
            )

    def test_endpoint_processamento_deve_estar_registrado(self):
        """
        Verifica que endpoint de processamento está registrado.

        Mesmo sendo oculto no schema, deve existir nas rotas.
        """
        rotas_encontradas = [
            route.path for route in router_v2.routes if hasattr(route, "path")
        ]

        tem_processamento = any(
            rota.startswith("/api/v2/processamento") for rota in rotas_encontradas
        )
        assert tem_processamento, "Rota /api/v2/processamento não está registrada"
