from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.infrastructure.cognitive_search.econtrole_cs import EControleCS


@pytest.fixture
def econtrole_cs():
    # Mocka dependências do construtor
    cs = EControleCS(index_name="test-index", chunk_size=100)
    cs.azure_credential = MagicMock()
    cs.index_name = "test-index"
    cs.modelo_embeddding = "text-embedding-ada-002"
    return cs


@pytest.mark.asyncio
@patch("src.infrastructure.cognitive_search.econtrole_cs.SearchIndexClient")
@patch.object(EControleCS, "verifica_existencia_indice", new_callable=AsyncMock)
async def test_cria_indice_skip_if_exists(
    mock_verifica, mock_index_client, econtrole_cs: EControleCS
):
    mock_verifica.return_value = True
    await econtrole_cs.cria_indice()
    mock_index_client.assert_not_called()


@pytest.mark.asyncio
@patch("src.infrastructure.cognitive_search.econtrole_cs.SearchIndexClient")
@patch.object(EControleCS, "verifica_existencia_indice", new_callable=AsyncMock)
async def test_exclui_indice_skip_if_not_exists(
    mock_verifica, mock_index_client, econtrole_cs: EControleCS
):
    mock_verifica.return_value = False
    await econtrole_cs.exclui_indice()
    mock_index_client.assert_not_called()


@pytest.mark.asyncio
@patch("src.infrastructure.cognitive_search.econtrole_cs.EControleCS._get_embeddings")
async def test_create_sections_econtrole(
    mock_get_embeddings, econtrole_cs: EControleCS
):
    mock_embeddings = AsyncMock()
    mock_embeddings.create = AsyncMock(return_value=[0.1, 0.2])
    mock_get_embeddings.return_value = mock_embeddings

    doc = {
        "id": "1",
        "acao_controle": "AC1",
        "file_name": "file.pdf",
        "blob": "blobref",
        "conteudo": "texto",
        "resumo": "resumo",
    }
    # Testa generator
    sections = []
    async for s in econtrole_cs.create_sections_econtrole([doc]):
        sections.append(s)
    assert sections[0]["id"] == "1"
    assert "conteudoVector" in sections[0]


@pytest.mark.asyncio
@patch("src.infrastructure.cognitive_search.econtrole_cs.SearchIndexClient")
async def test_verifica_existencia_indice_true(
    mock_index_client, econtrole_cs: EControleCS
):
    mock_instance = AsyncMock()
    mock_instance.get_index.return_value = True
    mock_instance.close = AsyncMock()
    mock_index_client.return_value = mock_instance

    result = await econtrole_cs.verifica_existencia_indice()
    assert result is True
    mock_instance.close.assert_awaited()


@pytest.mark.asyncio
@patch("src.infrastructure.cognitive_search.econtrole_cs.SearchIndexClient")
async def test_verifica_existencia_indice_false(
    mock_index_client, econtrole_cs: EControleCS
):
    mock_instance = AsyncMock()
    mock_instance.get_index.side_effect = Exception("Not found")
    mock_instance.close = AsyncMock()
    mock_index_client.return_value = mock_instance

    with patch(
        "src.infrastructure.cognitive_search.econtrole_cs.HttpResponseError", Exception
    ):
        result = await econtrole_cs.verifica_existencia_indice()
        assert result is False
        mock_instance.close.assert_awaited()


@pytest.mark.asyncio
@patch("src.infrastructure.cognitive_search.econtrole_cs.SearchIndexClient")
@patch.object(EControleCS, "verifica_existencia_indice", new_callable=AsyncMock)
async def test_cria_indice_success(
    mock_verifica, mock_index_client, econtrole_cs: EControleCS
):
    mock_verifica.return_value = False
    mock_instance = AsyncMock()
    mock_index_client.return_value = mock_instance
    mock_instance.create_or_update_index = AsyncMock(
        return_value=MagicMock(name="test-index")
    )
    mock_instance.close = AsyncMock()
    await econtrole_cs.cria_indice()
    mock_instance.create_or_update_index.assert_awaited()
    mock_instance.close.assert_awaited()


@pytest.mark.asyncio
@patch("src.infrastructure.cognitive_search.econtrole_cs.SearchIndexClient")
@patch.object(EControleCS, "verifica_existencia_indice", new_callable=AsyncMock)
async def test_exclui_indice_success(
    mock_verifica, mock_index_client, econtrole_cs: EControleCS
):
    mock_verifica.return_value = True
    mock_instance = AsyncMock()
    mock_instance.delete_index = AsyncMock()
    mock_instance.close = AsyncMock()
    mock_index_client.return_value = mock_instance
    await econtrole_cs.exclui_indice()
    mock_instance.delete_index.assert_awaited_with(econtrole_cs.index_name)
    mock_instance.close.assert_awaited()


@pytest.mark.asyncio
@patch("src.infrastructure.cognitive_search.econtrole_cs.SearchIndexClient")
@patch.object(EControleCS, "verifica_existencia_indice", new_callable=AsyncMock)
async def test_exclui_indice_exception(
    mock_verifica, mock_index_client, econtrole_cs: EControleCS
):
    mock_verifica.return_value = True
    mock_instance = AsyncMock()
    mock_instance.close = AsyncMock()
    mock_index_client.return_value = mock_instance
    mock_instance.delete_index.side_effect = Exception("fail")
    with pytest.raises(Exception):
        await econtrole_cs.exclui_indice()
    mock_instance.close.assert_awaited()


@pytest.mark.asyncio
@patch("src.infrastructure.cognitive_search.econtrole_cs.SearchClient")
async def test_popular_indice_success(mock_search_client, econtrole_cs: EControleCS):
    mock_instance = AsyncMock()
    mock_search_client.return_value = mock_instance

    async def fake_sections():
        for i in range(3):
            yield {"id": str(i), "conteudo": "abc", "conteudoVector": [0.1, 0.2]}

    await econtrole_cs.popular_indice(fake_sections())
    assert mock_instance.upload_documents.await_count >= 1
    mock_instance.close.assert_awaited()


@pytest.mark.asyncio
@patch("src.infrastructure.cognitive_search.econtrole_cs.SearchClient")
async def test_popular_indice_exception(mock_search_client, econtrole_cs: EControleCS):
    mock_instance = AsyncMock()
    mock_instance.close = AsyncMock()
    mock_instance.upload_documents.side_effect = Exception("fail")
    mock_search_client.return_value = mock_instance

    async def fake_sections():
        yield {"id": "1", "conteudo": "abc", "conteudoVector": [0.1, 0.2]}

    with pytest.raises(Exception):
        await econtrole_cs.popular_indice(fake_sections())
    mock_instance.close.assert_awaited()


@pytest.mark.asyncio
@patch.object(EControleCS, "_get_search_client")
async def test_buscar_por_acao_controle_exception(
    mock_get_search_client, econtrole_cs: EControleCS
):
    mock_search_client = AsyncMock()
    mock_search_client.close = AsyncMock()
    mock_get_search_client.return_value = mock_search_client
    mock_search_client.search.side_effect = Exception("fail")
    with pytest.raises(Exception):
        await econtrole_cs.buscar_por_acao_controle("123")
    mock_search_client.close.assert_awaited()


@pytest.mark.asyncio
@patch.object(EControleCS, "_get_search_client")
async def test_buscar_por_acao_controle_success(
    mock_get_search_client, econtrole_cs: EControleCS
):
    mock_search_client = AsyncMock()
    mock_search_client.close = AsyncMock()
    mock_get_search_client.return_value = mock_search_client
    mock_result = AsyncMock()
    mock_result.__aiter__.return_value = [{"id": "1", "acao_controle": "AC1"}]
    mock_search_client.search.return_value = mock_result

    result = await econtrole_cs.buscar_por_acao_controle("AC1")
    assert isinstance(result, list)
    assert result[0]["id"] == "1"
    mock_search_client.close.assert_awaited()


@pytest.mark.asyncio
@patch.object(EControleCS, "_get_search_client")
async def test_buscar_por_id_exception(
    mock_get_search_client, econtrole_cs: EControleCS
):
    mock_search_client = AsyncMock()
    mock_search_client.close = AsyncMock()
    mock_get_search_client.return_value = mock_search_client
    mock_search_client.get_document.side_effect = Exception("fail")
    with pytest.raises(Exception):
        await econtrole_cs.buscar_por_id("1")
    mock_search_client.close.assert_awaited()


@pytest.mark.asyncio
@patch.object(EControleCS, "_get_search_client")
async def test_buscar_por_acao_controle_empty_result(
    mock_get_search_client, econtrole_cs: EControleCS
):
    mock_search_client = AsyncMock()
    mock_search_client.close = AsyncMock()
    mock_get_search_client.return_value = mock_search_client
    mock_result = AsyncMock()
    mock_result.__aiter__.return_value = []
    mock_search_client.search.return_value = mock_result

    result = await econtrole_cs.buscar_por_acao_controle("notfound")
    assert isinstance(result, list)
    assert len(result) == 0
    mock_search_client.close.assert_awaited()


@pytest.mark.asyncio
@patch.object(EControleCS, "_get_search_client")
async def test_buscar_por_id_finally_close(mock_get_search_client, econtrole_cs):
    mock_search_client = AsyncMock()
    mock_search_client.close = AsyncMock()
    mock_get_search_client.return_value = mock_search_client
    mock_search_client.get_document.return_value = {"id": "1"}
    result = await econtrole_cs.buscar_por_id("1")
    assert result["id"] == "1"
    mock_search_client.close.assert_awaited()


@pytest.mark.asyncio
@patch("src.infrastructure.cognitive_search.econtrole_cs.EControleCS._get_embeddings")
async def test_create_sections_econtrole_with_page_content(
    mock_get_embeddings, econtrole_cs
):
    mock_embeddings = AsyncMock()
    mock_embeddings.create = AsyncMock(return_value=[0.1, 0.2])
    mock_get_embeddings.return_value = mock_embeddings

    class Doc:
        def __init__(self):
            self.page_content = "conteudo do doc"
            self.id = "42"
            self.acao_controle = "ACX"
            self.file_name = "file.pdf"
            self.blob = "blobref"
            self.resumo = "resumo"

        def get(self, key, default=None):
            return getattr(self, key, default)

    doc = Doc()
    sections = []
    async for s in econtrole_cs.create_sections_econtrole([doc]):
        sections.append(s)
    assert sections[0]["conteudo"] == "conteudo do doc"
    assert sections[0]["id"] == "42"


@pytest.mark.asyncio
@patch.object(EControleCS, "_get_search_client")
async def test_buscar_por_acao_controle_exception_logging(
    mock_get_search_client, econtrole_cs
):
    mock_search_client = AsyncMock()
    mock_search_client.close = AsyncMock()
    mock_get_search_client.return_value = mock_search_client
    mock_search_client.search.side_effect = RuntimeError("fail")
    with pytest.raises(RuntimeError):
        await econtrole_cs.buscar_por_acao_controle("123")
    mock_search_client.close.assert_awaited()


@pytest.mark.asyncio
@patch.object(EControleCS, "_get_search_client")
@patch("src.infrastructure.cognitive_search.econtrole_cs.logger")
@patch("src.infrastructure.cognitive_search.econtrole_cs.traceback")
async def test_buscar_por_acao_controle_exception_logging_full(
    mock_traceback, mock_logger, mock_get_search_client, econtrole_cs
):
    mock_search_client = AsyncMock()
    mock_search_client.close = AsyncMock()
    mock_get_search_client.return_value = mock_search_client
    mock_search_client.search.side_effect = RuntimeError("fail")
    with pytest.raises(RuntimeError):
        await econtrole_cs.buscar_por_acao_controle("123")
    mock_logger.error.assert_called()
    mock_traceback.print_exc.assert_called()
    mock_search_client.close.assert_awaited()
