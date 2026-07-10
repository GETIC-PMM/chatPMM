from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.agents.e_controle.e_controle_descricao import (
    gerar_descricao_documento,
    gerar_descricao_por_id,
)


@pytest.mark.asyncio
@patch("src.core.agents.e_controle.e_controle_descricao.ModelFactory")
@patch("src.core.agents.e_controle.e_controle_descricao.LLMHandler")
async def test_gerar_descricao_documento_success(mock_llmhandler, mock_modelfactory):
    # Mock documento
    documento = MagicMock()
    documento.conteudo = "Conteúdo do documento"
    documento.resumo = None
    documento.id = "doc123"
    documento.file_name = "arquivo.pdf"
    documento.acao_controle = "AC1"

    # Mock LLM
    mock_llm = AsyncMock()
    mock_modelfactory.get_model.return_value = mock_llm
    mock_llm.ainvoke.return_value = MagicMock(content="Descrição gerada")
    mock_llmhandler._parse_chunk_content.return_value = (
        "Descrição estruturada",
        None,
        None,
    )

    result = await gerar_descricao_documento(documento, token="tok")
    assert result["descricao"] == "Descrição estruturada"
    assert result["doc_id"] == "doc123"
    assert result["file_name"] == "arquivo.pdf"


@pytest.mark.asyncio
@patch("src.core.agents.e_controle.e_controle_descricao.ModelFactory")
@patch("src.core.agents.e_controle.e_controle_descricao.LLMHandler")
async def test_gerar_descricao_documento_sem_conteudo(
    mock_llmhandler, mock_modelfactory
):
    documento = MagicMock()
    documento.conteudo = None
    documento.resumo = None
    documento.id = "doc123"
    documento.file_name = "arquivo.pdf"

    result = await gerar_descricao_documento(documento, token="tok")
    assert result["descricao"] == ""
    assert result["doc_id"] == "doc123"
    assert result["file_name"] == "arquivo.pdf"


@pytest.mark.asyncio
@patch("src.core.agents.e_controle.e_controle_descricao.ModelFactory")
@patch("src.core.agents.e_controle.e_controle_descricao.LLMHandler")
async def test_gerar_descricao_documento_llm_exception(
    mock_llmhandler, mock_modelfactory
):
    documento = MagicMock()
    documento.conteudo = "Conteúdo"
    documento.resumo = None
    documento.id = "doc123"
    documento.file_name = "arquivo.pdf"

    mock_llm = AsyncMock()
    mock_modelfactory.get_model.return_value = mock_llm
    mock_llm.ainvoke.side_effect = Exception("erro LLM")

    result = await gerar_descricao_documento(documento, token="tok")
    assert "Erro ao gerar descrição" in result["descricao"]


@pytest.mark.asyncio
@patch("src.core.agents.e_controle.e_controle_descricao.EControleDocumentoService")
@patch("src.core.agents.e_controle.e_controle_descricao.gerar_descricao_documento")
async def test_gerar_descricao_por_id_success(
    mock_gerar_descricao_documento, mock_servico
):
    mock_servico.return_value.buscar_por_id = AsyncMock(
        return_value=MagicMock(id="doc123", file_name="arquivo.pdf")
    )
    mock_gerar_descricao_documento.return_value = {
        "descricao": "desc",
        "doc_id": "doc123",
        "file_name": "arquivo.pdf",
    }

    result = await gerar_descricao_por_id("doc123", token="tok")
    assert result["descricao"] == "desc"
    assert result["doc_id"] == "doc123"
    assert result["file_name"] == "arquivo.pdf"


@pytest.mark.asyncio
@patch("src.core.agents.e_controle.e_controle_descricao.EControleDocumentoService")
async def test_gerar_descricao_por_id_not_found(mock_servico):
    mock_servico.return_value.buscar_por_id = AsyncMock(return_value=None)
    result = await gerar_descricao_por_id("doc404", token="tok")
    assert result["descricao"] == "Documento não encontrado"
    assert result["doc_id"] == "doc404"
    assert result["file_name"] is None
