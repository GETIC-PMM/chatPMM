import datetime
from unittest import mock

import pytest

import src.services.cosmos_service as cosmos


def test_get_cosmos_client(monkeypatch):
    tracer = mock.MagicMock()
    monkeypatch.setattr(cosmos, "tracer", tracer)
    logger = mock.Mock()
    monkeypatch.setattr(cosmos, "logger", logger)
    cosmos_client_mock = mock.Mock()
    monkeypatch.setattr(cosmos.CosmosClient, "from_connection_string", lambda *a, **k: cosmos_client_mock)
    client = cosmos.get_cosmos_client("str")
    assert client is cosmos_client_mock
    # Testa erro
    monkeypatch.setattr(
        cosmos.CosmosClient,
        "from_connection_string",
        lambda *a, **k: (_ for _ in ()).throw(Exception("fail")),
    )
    with pytest.raises(Exception):
        cosmos.get_cosmos_client("str")


def test_get_cosmos_mongo_client(monkeypatch):
    tracer = mock.MagicMock()
    monkeypatch.setattr(cosmos, "tracer", tracer)
    logger = mock.Mock()
    monkeypatch.setattr(cosmos, "logger", logger)
    mongo_mock = mock.Mock()
    monkeypatch.setattr(cosmos, "MongoClient", lambda *a, **k: mongo_mock)
    client = cosmos.get_cosmos_mongo_client("str")
    assert client is mongo_mock
    # Testa erro
    monkeypatch.setattr(cosmos, "MongoClient", lambda *a, **k: (_ for _ in ()).throw(Exception("fail")))
    with pytest.raises(Exception):
        cosmos.get_cosmos_mongo_client("str")


def test_update_data_atualizacao(monkeypatch):
    tracer = mock.MagicMock()
    monkeypatch.setattr(cosmos, "tracer", tracer)
    logger = mock.Mock()
    monkeypatch.setattr(cosmos, "logger", logger)
    collection = mock.Mock()
    collection.update_one.return_value.modified_count = 1
    db = {"agents": collection}
    client = {"agents_data": db}
    # Testa com data explicita
    result = cosmos.update_data_atualizacao("id", "2025-06-04 12:00:00", client)
    assert result == 1
    # Testa com datetime
    result = cosmos.update_data_atualizacao("id", datetime.datetime(2025, 6, 4, 12, 0, 0), client)
    assert result == 1
    # Testa sem data
    result = cosmos.update_data_atualizacao("id", None, client)
    assert result == 1
    # Testa erro
    collection.update_one.side_effect = Exception("fail")
    with pytest.raises(Exception):
        cosmos.update_data_atualizacao("id", None, client)


def test_get_agente_id_by_value(monkeypatch):
    tracer = mock.MagicMock()
    monkeypatch.setattr(cosmos, "tracer", tracer)
    logger = mock.Mock()
    monkeypatch.setattr(cosmos, "logger", logger)
    collection = mock.Mock()
    collection.find_one.return_value = {"_id": "123"}
    db = {"agents": collection}
    client = {"agents_data": db}
    _id = cosmos.get_agente_id_by_value(client, "VAL")
    assert _id == "123"
    # Testa não encontrado
    collection.find_one.return_value = None
    _id = cosmos.get_agente_id_by_value(client, "VAL")
    assert _id is None
    # Testa erro
    collection.find_one.side_effect = Exception("fail")
    with pytest.raises(Exception):
        cosmos.get_agente_id_by_value(client, "VAL")


def test_acao_atualiza_cosmos(monkeypatch):
    tracer = mock.MagicMock()
    monkeypatch.setattr(cosmos, "tracer", tracer)
    logger = mock.Mock()
    monkeypatch.setattr(cosmos, "logger", logger)
    ambiente = mock.Mock()
    ambiente.cosmos_connect_str = "str"
    mongo_client = mock.Mock()
    monkeypatch.setattr(cosmos, "get_cosmos_mongo_client", lambda s: mongo_client)
    monkeypatch.setattr(cosmos, "get_agente_id_by_value", lambda c, v, **kw: "id")
    monkeypatch.setattr(cosmos, "update_data_atualizacao", lambda *a, **k: 1)
    cosmos.acao_atualiza_cosmos(ambiente, "VAL", "2025-06-04 12:00:00")
    # Testa agente não encontrado
    monkeypatch.setattr(cosmos, "get_agente_id_by_value", lambda c, v, **kw: None)
    monkeypatch.setattr(cosmos.utils, "write_cron_log", lambda *a, **k: None)
    cosmos.acao_atualiza_cosmos(ambiente, "VAL", "2025-06-04 12:00:00")
    # Testa falha de conexão
    monkeypatch.setattr(cosmos, "get_cosmos_mongo_client", lambda s: None)
    cosmos.acao_atualiza_cosmos(ambiente, "VAL", "2025-06-04 12:00:00")


def test_get_container(monkeypatch):
    tracer = mock.MagicMock()
    monkeypatch.setattr(cosmos, "tracer", tracer)
    logger = mock.Mock()
    monkeypatch.setattr(cosmos, "logger", logger)
    cosmos_client = mock.Mock()
    db = mock.Mock()
    container = mock.Mock()
    cosmos_client.create_database_if_not_exists.return_value = db
    db.create_container_if_not_exists.return_value = container
    monkeypatch.setattr(cosmos, "get_cosmos_client", lambda cosmos_connect_str: cosmos_client)
    result = cosmos.get_container("test_conn_str", "db", "cont")
    assert result is container
    # Testa erro
    cosmos_client.create_database_if_not_exists.side_effect = Exception("fail")
    with pytest.raises(Exception):
        cosmos.get_container("test_conn_str", "db", "cont")
