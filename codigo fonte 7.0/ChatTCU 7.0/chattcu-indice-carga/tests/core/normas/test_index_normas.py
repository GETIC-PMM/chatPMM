from unittest import mock

import pytest

import src.core.normas.index_normas as idx


def test_cria_index_normas(monkeypatch):
    fake_index_client = mock.MagicMock()
    fake_result = mock.MagicMock()
    fake_result.name = "idx-normas"
    fake_index_client.create_or_update_index.return_value = fake_result
    monkeypatch.setattr(idx, "SearchIndexClient", lambda *a, **kw: fake_index_client)
    monkeypatch.setattr(idx, "tracer", mock.MagicMock())
    idx.cria_index_normas("idx-normas", "searchservice", "cred")
    fake_index_client.create_or_update_index.assert_called()


def test_popula_indice_normas(monkeypatch):
    fake_search_client = mock.MagicMock()
    fake_search_client.upload_documents.return_value = [mock.Mock(succeeded=True) for _ in range(5)]
    # Mock the common function that creates SearchClient
    monkeypatch.setattr(idx, "criar_search_client_comum", lambda *a, **kw: fake_search_client)
    monkeypatch.setattr(idx, "tracer", mock.MagicMock())
    batch = [{"id": i} for i in range(5)]
    idx.popula_indice_normas("idx-normas", batch, "searchservice", "cred")
    fake_search_client.upload_documents.assert_called()


def test_popula_indice_normas_lote_grande(monkeypatch):
    fake_search_client = mock.MagicMock()
    fake_search_client.upload_documents.return_value = [mock.Mock(succeeded=True) for _ in range(200)]
    # Mock the common function that creates SearchClient
    monkeypatch.setattr(idx, "criar_search_client_comum", lambda *a, **kw: fake_search_client)
    monkeypatch.setattr(idx, "tracer", mock.MagicMock())
    batch = [{"id": i} for i in range(400)]
    idx.popula_indice_normas("idx-normas", batch, "searchservice", "cred")
    assert fake_search_client.upload_documents.call_count == 2


def test_popula_indice_normas_lote_grande_com_reminder(monkeypatch):
    fake_search_client = mock.MagicMock()
    fake_search_client.upload_documents.return_value = [mock.Mock(succeeded=True) for _ in range(200)]
    # Mock the common function that creates SearchClient
    monkeypatch.setattr(idx, "criar_search_client_comum", lambda *a, **kw: fake_search_client)
    monkeypatch.setattr(idx, "tracer", mock.MagicMock())
    batch = [{"id": i} for i in range(410)]
    idx.popula_indice_normas("idx-normas", batch, "searchservice", "cred")
    assert fake_search_client.upload_documents.call_count == 3


def test_popula_indice_normas_erro(monkeypatch, caplog):
    fake_search_client = mock.MagicMock()

    def raise_exc(*a, **kw):
        raise Exception("erro de upload")

    fake_search_client.upload_documents.side_effect = raise_exc
    # Mock the common function that creates SearchClient
    monkeypatch.setattr(idx, "criar_search_client_comum", lambda *a, **kw: fake_search_client)
    monkeypatch.setattr(idx, "tracer", mock.MagicMock())
    batch = [{"id": i} for i in range(5)]
    with caplog.at_level("ERROR"):
        with pytest.raises(Exception):
            idx.popula_indice_normas("idx-normas", batch, "searchservice", "cred")
    assert "erro de upload" in caplog.text.lower()


def test_cria_index_normas_vetorial(monkeypatch):
    fake_index_client = mock.MagicMock()
    fake_result = mock.MagicMock()
    fake_result.name = "idx-normas-vetorial"
    fake_index_client.create_or_update_index.return_value = fake_result
    monkeypatch.setattr(idx, "SearchIndexClient", lambda *a, **kw: fake_index_client)
    monkeypatch.setattr(idx, "tracer", mock.MagicMock())
    idx.cria_index_normas_vetorial("idx-normas-vetorial", 1536, "cred", "searchservice")
    fake_index_client.create_or_update_index.assert_called()


def test_popula_indice_vector(monkeypatch):
    fake_search_client = mock.MagicMock()
    # Simula merge_documents retornando objetos com .succeeded
    fake_result = [mock.Mock(succeeded=True) for _ in range(500)]
    fake_search_client.merge_documents.return_value = fake_result
    monkeypatch.setattr(idx, "SearchClient", lambda *a, **kw: fake_search_client)
    monkeypatch.setattr(idx, "tracer", mock.MagicMock())
    # 1000 seções: 2 lotes de 500, reminder 0
    sections = [{"id": i} for i in range(1000)]
    idx.popula_indice_vector(sections, "idx-normas", "searchservice", "cred")
    assert fake_search_client.merge_documents.call_count == 2


def test_popula_indice_vector_reminder(monkeypatch):
    fake_search_client = mock.MagicMock()
    fake_search_client.merge_documents.return_value = [mock.Mock(succeeded=True) for _ in range(500)]
    monkeypatch.setattr(idx, "SearchClient", lambda *a, **kw: fake_search_client)
    monkeypatch.setattr(idx, "tracer", mock.MagicMock())
    # 1100 seções: 2 lotes de 500 + 1 de 100
    sections = [{"id": i} for i in range(1100)]
    idx.popula_indice_vector(sections, "idx-normas", "searchservice", "cred")
    assert fake_search_client.merge_documents.call_count == 3
