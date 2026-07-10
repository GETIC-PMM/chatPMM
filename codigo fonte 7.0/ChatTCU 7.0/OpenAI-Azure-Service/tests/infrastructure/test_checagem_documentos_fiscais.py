from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from src.core.agents.tic.nodes.checagem_documentos_fiscais import (
    ChecagemDocumentosFiscais,
)


def _doc(ordem, codigo):
    return SimpleNamespace(
        numero_ordem_peca=ordem, codigo=codigo, assunto="a", conteudo_peca="x"
    )


@pytest.mark.asyncio
@patch("src.core.agents.tic.nodes.checagem_documentos_fiscais.montar_prompt_insumos")
@patch("src.core.agents.tic.nodes.checagem_documentos_fiscais.montar_prompt_regras")
async def test_checagem_documentos_fiscais_flow(mock_regras, mock_insumos):
    sse = AsyncMock()
    pecas = [_doc(1, "x"), _doc(3, "a"), _doc(4, "b")]
    state = {
        "is_pecas_processo": True,
        "codigo_formulario_preenchido": "a",
    }
    instancia = ChecagemDocumentosFiscais(sse, pecas)
    result = await instancia(state)
    assert result is state
    mock_regras.assert_awaited()
    mock_insumos.assert_awaited()


@pytest.mark.asyncio
async def test_checagem_documentos_fiscais_sem_pecas_processo():
    sse = AsyncMock()
    state = {"is_pecas_processo": False}
    instancia = ChecagemDocumentosFiscais(sse, [])
    result = await instancia(state)
    assert result is state


@pytest.mark.asyncio
@patch(
    "src.core.agents.tic.nodes.checagem_documentos_fiscais.montar_prompt_regras",
    side_effect=Exception("e"),
)
async def test_checagem_documentos_fiscais_exception(mock_regras):
    sse = AsyncMock()
    pecas = [_doc(3, "a"), _doc(4, "b")]
    state = {"is_pecas_processo": True, "codigo_formulario_preenchido": ""}
    instancia = ChecagemDocumentosFiscais(sse, pecas)
    with pytest.raises(Exception):
        await instancia(state)
