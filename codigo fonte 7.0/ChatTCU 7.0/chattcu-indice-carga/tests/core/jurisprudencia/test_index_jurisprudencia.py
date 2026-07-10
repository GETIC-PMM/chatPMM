from unittest import mock

import pytest

import src.core.jurisprudencia.index_jurisprudencia as idx


def test_cria_index_jurisprudencia(monkeypatch):
    # Mock SearchIndexClient e SearchIndex
    fake_index_client = mock.MagicMock()
    fake_result = mock.MagicMock()
    fake_result.name = "idx-test"
    fake_index_client.create_or_update_index.return_value = fake_result
    monkeypatch.setattr(idx, "SearchIndexClient", lambda *a, **kw: fake_index_client)
    monkeypatch.setattr(idx, "tracer", mock.MagicMock())
    # Executa
    idx.cria_index_jurisprudencia("idx-test", "searchservice", "cred")
    fake_index_client.create_or_update_index.assert_called()


def test_popula_indice_jurisprudencia(monkeypatch):
    # Mock SearchClient
    fake_search_client = mock.MagicMock()
    # Simula upload_documents retornando objetos com .succeeded
    fake_result = [mock.Mock(succeeded=True) for _ in range(5)]
    fake_search_client.upload_documents.return_value = fake_result
    # Mock the common function that creates SearchClient
    monkeypatch.setattr(idx, "criar_search_client_comum", lambda *a, **kw: fake_search_client)
    monkeypatch.setattr(idx, "tracer", mock.MagicMock())
    # batch menor que 200 para testar o caminho do 'reminder'
    batch = [{"id": i} for i in range(5)]
    idx.popula_indice_jurisprudencia("idx-test", batch, "searchservice", "cred")
    fake_search_client.upload_documents.assert_called()


# Testa erro no upload


def test_popula_indice_jurisprudencia_erro(monkeypatch, caplog):
    fake_search_client = mock.MagicMock()

    def raise_exc(*a, **kw):
        raise Exception("erro de upload")

    fake_search_client.upload_documents.side_effect = raise_exc
    # Mock the common function that creates SearchClient
    monkeypatch.setattr(idx, "criar_search_client_comum", lambda *a, **kw: fake_search_client)
    monkeypatch.setattr(idx, "tracer", mock.MagicMock())
    batch = [{"id": i} for i in range(5)]
    with caplog.at_level("ERROR"):
        idx.popula_indice_jurisprudencia("idx-test", batch, "searchservice", "cred")
    assert "erro de upload" in caplog.text.lower()


def test_popula_indice_jurisprudencia_lote_grande(monkeypatch):
    # Testa o caminho do while (lotes de 200)
    fake_search_client = mock.MagicMock()
    # 400 docs: 2 lotes de 200, reminder 0
    fake_result = [mock.Mock(succeeded=True) for _ in range(200)]
    fake_search_client.upload_documents.return_value = fake_result
    # Mock the common function that creates SearchClient
    monkeypatch.setattr(idx, "criar_search_client_comum", lambda *a, **kw: fake_search_client)
    monkeypatch.setattr(idx, "tracer", mock.MagicMock())
    batch = [{"id": i} for i in range(400)]
    idx.popula_indice_jurisprudencia("idx-test", batch, "searchservice", "cred")
    # Deve chamar upload_documents 2 vezes (2 lotes)
    assert fake_search_client.upload_documents.call_count == 2


def test_popula_indice_jurisprudencia_lote_grande_com_reminder(monkeypatch):
    # Testa o caminho do while + reminder (ex: 410 docs: 2 lotes de 200 + 1 de 10)
    fake_search_client = mock.MagicMock()
    fake_result = [mock.Mock(succeeded=True) for _ in range(200)]
    fake_search_client.upload_documents.return_value = fake_result
    # Mock the common function that creates SearchClient
    monkeypatch.setattr(idx, "criar_search_client_comum", lambda *a, **kw: fake_search_client)
    monkeypatch.setattr(idx, "tracer", mock.MagicMock())
    batch = [{"id": i} for i in range(410)]
    idx.popula_indice_jurisprudencia("idx-test", batch, "searchservice", "cred")
    # Deve chamar upload_documents 3 vezes (2 lotes + 1 reminder)
    assert fake_search_client.upload_documents.call_count == 3
