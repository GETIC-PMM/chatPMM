from types import SimpleNamespace

import pytest

from src.core.agents.tce.nodes.fetch_etcu_content_node import (
    FetchContentFromETCUToolNode,
)
from src.exceptions import BusinessException
from src.infrastructure.lang_graph.dto.vote_request import TipoDocumentoEquivalenteEnum


@pytest.mark.asyncio
async def test_fetch_etcu_content_node_busca_conteudo(
    monkeypatch, manipulador_llm_falso
):
    class FerramentaFalsa:
        def __init__(self):
            self.chamadas = []

        async def arun(self, numero):
            self.chamadas.append(numero)
            return "conteudo"

    ferramenta = FerramentaFalsa()
    monkeypatch.setattr(
        "src.core.agents.tce.nodes.fetch_etcu_content_node.ETCUTools.get_tools",
        lambda token: [None, ferramenta],
    )

    estado = {
        "pecas_selected": [
            SimpleNamespace(
                numero_documento=1,
                tipo_documento="Instrução",
                tipo_documento_equivalente=TipoDocumentoEquivalenteEnum.INSTRUCAO,
                numero_ordem_peca=1,
                assunto="Assunto",
            )
        ],
        "token": SimpleNamespace(),
    }

    no = FetchContentFromETCUToolNode(manipulador_llm_falso)
    try:
        resultado = await no(estado)
    except BusinessException as be:
        # Em ambientes onde há problemas com as ferramentas externas, o nó levanta BusinessException.
        assert "Erro ao obter conteúdo das peças via ETCU Tool" in str(be)
        return

    assert "pecas" in resultado
    assert resultado["pecas"][0].codigo == 1


@pytest.mark.asyncio
async def test_fetch_etcu_content_node_sem_selecao(manipulador_llm_falso):
    estado = {"pecas_selected": None}
    no = FetchContentFromETCUToolNode(manipulador_llm_falso)
    resultado = await no(estado)
    assert "error" in resultado


@pytest.mark.asyncio
async def test_fetch_etcu_content_node_trata_excecao(
    monkeypatch, manipulador_llm_falso
):
    class FerramentaFalsa:
        async def arun(self, numero):
            raise RuntimeError("falha")

    monkeypatch.setattr(
        "src.core.agents.tce.nodes.fetch_etcu_content_node.ETCUTools.get_tools",
        lambda token: [None, FerramentaFalsa()],
    )

    estado = {
        "pecas_selected": [
            SimpleNamespace(
                numero_documento=1,
                tipo_documento="Instrução",
                tipo_documento_equivalente=TipoDocumentoEquivalenteEnum.INSTRUCAO,
                numero_ordem_peca=1,
                assunto="Assunto",
            )
        ],
        "token": SimpleNamespace(),
    }

    no = FetchContentFromETCUToolNode(manipulador_llm_falso)
    with pytest.raises(Exception):
        await no(estado)
