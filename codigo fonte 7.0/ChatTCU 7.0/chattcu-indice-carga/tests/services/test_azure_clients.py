from unittest import mock

import pytest

import src.services.azure_clients as azure_clients


def test_configura_embeddings(monkeypatch):
    tracer_mock = mock.MagicMock()
    monkeypatch.setattr(azure_clients, "tracer", tracer_mock)
    cred_mock = mock.Mock()
    emb_mock = mock.Mock()
    token_provider_mock = mock.Mock()
    # azure_clients uses get_azure_credential from src.services.auth
    monkeypatch.setattr(azure_clients, "get_azure_credential", lambda **kw: cred_mock)
    monkeypatch.setattr(azure_clients, "get_bearer_token_provider", lambda cred, scope: token_provider_mock)
    monkeypatch.setattr(azure_clients, "AzureOpenAIEmbeddings", lambda **kw: emb_mock)
    emb, cred = azure_clients.configura_embeddings("v1", "endpoint")
    assert emb is emb_mock
    assert cred is cred_mock


def test_metricas_indice_azure_search(monkeypatch):
    tracer_mock = mock.MagicMock()
    monkeypatch.setattr(azure_clients, "tracer", tracer_mock)
    logger_mock = mock.Mock()
    monkeypatch.setattr(azure_clients, "logger", logger_mock)
    index_client = mock.Mock()
    index_client.get_index.return_value = mock.Mock(fields=[1, 2, 3])
    search_client_mock = mock.Mock()
    search_client_mock.get_document_count.return_value = 42
    monkeypatch.setattr(azure_clients, "SearchClient", lambda **kw: search_client_mock)
    result = azure_clients.metricas_indice_azure_search("svc", "cred", index_client, "idx")
    assert result == {"document_count": 42, "field_count": 3}
    # Testa exceção
    index_client.get_index.side_effect = Exception("fail")
    tracer_mock.start_as_current_span.return_value.__enter__.return_value = tracer_mock
    result = azure_clients.metricas_indice_azure_search("svc", "cred", index_client, "idx")
    assert result is None


def test_cria_index_client(monkeypatch):
    logger_mock = mock.Mock()
    monkeypatch.setattr(azure_clients, "logger", logger_mock)
    client_mock = mock.Mock()
    monkeypatch.setattr(azure_clients, "SearchIndexClient", lambda **kw: client_mock)
    result = azure_clients.cria_index_client("svc", "cred")
    assert result is client_mock

    # Testa exceção
    def raise_exc(**kw):
        raise Exception("fail")

    monkeypatch.setattr(azure_clients, "SearchIndexClient", raise_exc)
    result = azure_clients.cria_index_client("svc", "cred")
    assert result is None


def test_carrega_componentes_azure(monkeypatch):
    tracer_mock = mock.MagicMock()
    monkeypatch.setattr(azure_clients, "tracer", tracer_mock)
    ambiente = mock.Mock()
    ambiente.api_version = "v1"
    ambiente.endpoint = "endpoint"
    ambiente.searchservice = "svc"
    cred_mock = mock.Mock()
    index_client_mock = mock.Mock()
    monkeypatch.setattr(azure_clients, "configura_embeddings", lambda api_version, endpoint: (None, cred_mock))
    monkeypatch.setattr(azure_clients, "cria_index_client", lambda svc, cred: index_client_mock)
    result = azure_clients.carrega_componentes_azure(ambiente)
    assert result == (cred_mock, index_client_mock)
    # Testa index_client None
    monkeypatch.setattr(azure_clients, "cria_index_client", lambda svc, cred: None)
    result = azure_clients.carrega_componentes_azure(ambiente)
    assert result is None
