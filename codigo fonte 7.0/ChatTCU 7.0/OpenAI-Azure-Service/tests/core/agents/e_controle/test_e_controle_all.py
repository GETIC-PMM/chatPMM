from unittest.mock import AsyncMock, patch

import pytest

from src.core.agents.e_controle.e_controle_all import gerar_todas_informacoes_por_id


@pytest.mark.asyncio
@patch(
    "src.core.agents.e_controle.e_controle_all.gerar_resumo_por_id",
    new_callable=AsyncMock,
)
@patch(
    "src.core.agents.e_controle.e_controle_all.classificar_tipo_por_id",
    new_callable=AsyncMock,
)
@patch(
    "src.core.agents.e_controle.e_controle_all.gerar_descricao_por_id",
    new_callable=AsyncMock,
)
async def test_gerar_todas_informacoes_por_id_success(
    mock_descricao, mock_tipo, mock_resumo
):
    mock_resumo.return_value = {
        "summary": "Resumo",
        "doc_id": "doc1",
        "file_name": "file.pdf",
    }
    mock_tipo.return_value = {
        "tipo_documento": "Acórdão",
        "doc_id": "doc1",
        "file_name": "file.pdf",
    }
    mock_descricao.return_value = {
        "descricao": "Descrição",
        "doc_id": "doc1",
        "file_name": "file.pdf",
    }

    result = await gerar_todas_informacoes_por_id("doc1", "Pergunta?", "tok")
    todas = result["todas"]
    assert todas["doc_id"] == "doc1"
    assert todas["file_name"] == "file.pdf"
    assert todas["summary"] == "Resumo"
    assert todas["tipo_documento"] == "Acórdão"
    assert todas["descricao"] == "Descrição"


@pytest.mark.asyncio
@patch(
    "src.core.agents.e_controle.e_controle_all.gerar_resumo_por_id",
    new_callable=AsyncMock,
)
@patch(
    "src.core.agents.e_controle.e_controle_all.classificar_tipo_por_id",
    new_callable=AsyncMock,
)
@patch(
    "src.core.agents.e_controle.e_controle_all.gerar_descricao_por_id",
    new_callable=AsyncMock,
)
async def test_gerar_todas_informacoes_por_id_exceptions(
    mock_descricao, mock_tipo, mock_resumo
):
    mock_resumo.return_value = Exception("erro resumo")
    mock_tipo.return_value = Exception("erro tipo")
    mock_descricao.return_value = Exception("erro descricao")

    result = await gerar_todas_informacoes_por_id("doc2", "Pergunta?", "tok")
    todas = result["todas"]
    assert todas["doc_id"] == "doc2"
    assert todas["summary"] == "Erro ao gerar resumo"
    assert todas["tipo_documento"] == "Erro ao classificar"
    assert todas["descricao"] == "Erro ao gerar descrição"


@pytest.mark.asyncio
@patch(
    "src.core.agents.e_controle.e_controle_all.gerar_resumo_por_id",
    new_callable=AsyncMock,
)
@patch(
    "src.core.agents.e_controle.e_controle_all.classificar_tipo_por_id",
    new_callable=AsyncMock,
)
@patch(
    "src.core.agents.e_controle.e_controle_all.gerar_descricao_por_id",
    new_callable=AsyncMock,
)
async def test_gerar_todas_informacoes_por_id_keyerror(
    mock_descricao, mock_tipo, mock_resumo
):
    # Simula KeyError no resultado do resumo
    mock_resumo.side_effect = KeyError("summary")
    mock_tipo.side_effect = KeyError("tipo_documento")
    mock_descricao.side_effect = KeyError("descricao")

    result = await gerar_todas_informacoes_por_id("doc3", "Pergunta?", "tok")
    todas = result["todas"]
    assert todas["doc_id"] == "doc3"
    assert todas["summary"] == "Erro ao gerar resumo"
    assert todas["tipo_documento"] == "Erro ao classificar"
    assert todas["descricao"] == "Erro ao gerar descrição"


@pytest.mark.asyncio
@patch("src.core.agents.e_controle.e_controle_all.asyncio.gather")
async def test_gerar_todas_informacoes_por_id_keyerror_externo(mock_gather):
    # Força o gather a lançar KeyError, que será capturado pelo except externo
    mock_gather.side_effect = KeyError("summary")
    result = await gerar_todas_informacoes_por_id("docX", "Pergunta?", "tok")
    todas = result["todas"]
    assert todas["doc_id"] == "docX"
    assert todas["file_name"] is None
    assert todas["summary"].startswith("Erro: ")
    assert todas["tipo_documento"].startswith("Erro: ")
    assert todas["descricao"].startswith("Erro: ")
