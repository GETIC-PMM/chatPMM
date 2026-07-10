from unittest.mock import AsyncMock, patch

import pytest

from src.domain.component_config import ComponentConfig
from src.exceptions import MongoException
from src.infrastructure.mongo.component_config_mongo import ComponentConfigMongo


@pytest.mark.asyncio
async def criar_indice_colecao_logs_index_information():
    mock_db = AsyncMock()
    mock_collection = AsyncMock()
    mock_collection.index_information.return_value = {"_id_": {"key": [("_id", 1)]}}
    mock_db.__getitem__.return_value = mock_collection

    with patch.object(ComponentConfigMongo, "db", mock_db):
        with patch(
            "src.infrastructure.mongo.component_config_mongo.Bcolors.print_bold_green"
        ) as mock_print:
            await ComponentConfigMongo._criar_indice_colecao()
            mock_collection.index_information.assert_called_once()
            mock_print.assert_called_once_with(
                "Índices são: {'_id_': {'key': [('_id', 1)]}}\n"
            )


@pytest.mark.asyncio
async def criar_indice_colecao_raises_exception_when_db_is_none():
    with patch.object(ComponentConfigMongo, "db", None):
        with pytest.raises(MongoException, match="Falha ao criar índice da collection"):
            await ComponentConfigMongo._criar_indice_colecao()


@pytest.mark.asyncio
async def criar_colecao_cria_nova_colecao_quando_nao_existe():
    mock_db = AsyncMock()
    mock_db.list_collection_names.return_value = []
    mock_db.command = AsyncMock()
    with patch.object(ComponentConfigMongo, "db", mock_db):
        await ComponentConfigMongo._criar_colecao()
        mock_db.list_collection_names.assert_called_once()
        mock_db.command.assert_called_once_with(
            {
                "customAction": "CreateCollection",
                "collection": ComponentConfigMongo.collection_name,
                "partitionKey": {"paths": ["/agent_id"], "kind": "Hash"},
                "indexes": [
                    {
                        "key": {
                            "chat_id": 1,
                            "agent_id": 1,
                            "component_name": 1,
                        },
                        "unique": True,
                        "name": "idx_composto_unico",
                    }
                ],
            }
        )


@pytest.mark.asyncio
async def criar_colecao_nao_cria_colecao_quando_ja_existe():
    mock_db = AsyncMock()
    mock_db.list_collection_names.return_value = [ComponentConfigMongo.collection_name]
    with patch.object(ComponentConfigMongo, "db", mock_db):
        await ComponentConfigMongo._criar_colecao()
        mock_db.list_collection_names.assert_called_once()
        mock_db.command.assert_not_called()


@pytest.mark.asyncio
async def criar_colecao_raises_exception_when_db_is_none():
    with patch.object(ComponentConfigMongo, "db", None):
        with pytest.raises(MongoException, match="Falha ao criar collection"):
            await ComponentConfigMongo._criar_colecao()


@pytest.mark.asyncio
async def inserir_ou_atualizar_component_config_inserts_new_document():
    component = ComponentConfig(
        chat_id="123",
        agent_id="agent_1",
        component_name="component_x",
        thread_id="thread_1",
        content_data=[{"key": "value"}],
        autor="user_1",
    )
    mock_collection = AsyncMock()
    mock_collection.find_one_and_update.return_value = {
        "chat_id": "123",
        "agent_id": "agent_1",
        "component_name": "component_x",
        "thread_id": "thread_1",
        "content_data": [{"key": "value"}],
        "autor": "user_1",
        "created_at": "2023-01-01 00:00:00",
        "updated_at": "2023-01-01 00:00:00",
    }

    with patch.object(
        ComponentConfigMongo, "get_collection", return_value=mock_collection
    ):
        result = await ComponentConfigMongo.inserir_ou_atualizar_component_config(
            component
        )

    assert result == component
    mock_collection.find_one_and_update.assert_called_once()


@pytest.mark.asyncio
async def verificar_component_config_existe_returns_true_if_document_exists():
    mock_collection = AsyncMock()
    mock_collection.count_documents.return_value = 1

    with patch.object(
        ComponentConfigMongo, "get_collection", return_value=mock_collection
    ):
        result = await ComponentConfigMongo.verificar_component_config_existe(
            chat_id="123", agent_id="agent_1", component_name="component_x"
        )

    assert result is True
    mock_collection.count_documents.assert_called_once()


@pytest.mark.asyncio
async def get_component_config_by_returns_component_if_found():
    mock_collection = AsyncMock()
    mock_collection.find_one.return_value = {
        "chat_id": "123",
        "agent_id": "agent_1",
        "component_name": "component_x",
        "content_data": [{"key": "value"}],
        "autor": "user_1",
    }

    with patch.object(
        ComponentConfigMongo, "get_collection", return_value=mock_collection
    ):
        result = await ComponentConfigMongo.get_component_config_by(
            chat_id="123", agent_id="agent_1", component_name="component_x"
        )

    assert result.chat_id == "123"
    assert result.agent_id == "agent_1"
    assert result.component_name == "component_x"
    assert result.content_data == [{"key": "value"}]
    assert result.autor == "user_1"
    mock_collection.find_one.assert_called_once()


@pytest.mark.asyncio
async def get_component_config_by_returns_component_when_found():
    mock_collection = AsyncMock()
    mock_collection.find_one.return_value = {
        "chat_id": "123",
        "agent_id": "agent_1",
        "component_name": "component_x",
        "content_data": [{"key": "value"}],
        "autor": "user_1",
    }

    with patch.object(
        ComponentConfigMongo, "get_collection", return_value=mock_collection
    ):
        result = await ComponentConfigMongo.get_component_config_by(
            chat_id="123", agent_id="agent_1", component_name="component_x"
        )

    assert result.chat_id == "123"
    assert result.agent_id == "agent_1"
    assert result.component_name == "component_x"
    assert result.content_data == [{"key": "value"}]
    assert result.autor == "user_1"
    mock_collection.find_one.assert_called_once()


@pytest.mark.asyncio
async def get_component_config_by_returns_none_when_not_found():
    mock_collection = AsyncMock()
    mock_collection.find_one.return_value = None

    with patch.object(
        ComponentConfigMongo, "get_collection", return_value=mock_collection
    ):
        result = await ComponentConfigMongo.get_component_config_by(
            chat_id="123", agent_id="agent_1", component_name="component_x"
        )

    assert result is None
    mock_collection.find_one.assert_called_once()


@pytest.mark.asyncio
async def get_component_config_by_logs_error_on_exception():
    mock_collection = AsyncMock()
    mock_collection.find_one.side_effect = Exception("Database error")

    with patch.object(
        ComponentConfigMongo, "get_collection", return_value=mock_collection
    ):
        with patch(
            "src.infrastructure.mongo.component_config_mongo.logger.error"
        ) as mock_logger:
            result = await ComponentConfigMongo.get_component_config_by(
                chat_id="123", agent_id="agent_1", component_name="component_x"
            )

    assert result is None
    mock_logger.assert_called_once_with(mock_collection.find_one.side_effect)


@pytest.mark.asyncio
async def criar_indice_colecao_logs_index_information_when_db_is_not_none():
    mock_db = AsyncMock()
    mock_collection = AsyncMock()
    mock_collection.index_information.return_value = {"_id_": {"key": [("_id", 1)]}}
    mock_db.__getitem__.return_value = mock_collection

    with patch.object(ComponentConfigMongo, "db", mock_db):
        with patch(
            "src.infrastructure.mongo.component_config_mongo.Bcolors.print_bold_green"
        ) as mock_print:
            await ComponentConfigMongo._criar_indice_colecao()
            mock_collection.index_information.assert_called_once()
            mock_print.assert_called_once_with(
                "Índices são: {'_id_': {'key': [('_id', 1)]}}\n"
            )


@pytest.mark.asyncio
async def criar_indice_colecao_raises_exception_when_db_is_none():
    with patch.object(ComponentConfigMongo, "db", None):
        with pytest.raises(MongoException, match="Falha ao criar índice da collection"):
            await ComponentConfigMongo._criar_indice_colecao()
