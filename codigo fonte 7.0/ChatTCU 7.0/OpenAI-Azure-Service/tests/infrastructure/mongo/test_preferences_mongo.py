from unittest.mock import AsyncMock, patch

import pytest

from src.exceptions import MongoException
from src.infrastructure.mongo.preferences_mongo import PreferencesMongo


@pytest.mark.asyncio
async def test_criar_indice_colecao_creates_indexes_successfully():
    """
    Cria índices com sucesso quando db não é None.
    """
    mock_db = AsyncMock()
    mock_collection = AsyncMock()
    mock_collection.index_information.return_value = [
        {"name": "_id_1", "key": [("_id", 1)]},
        {"name": "_user_id_2", "key": [("user_id", 2)]},
    ]
    mock_db.__getitem__.return_value = mock_collection
    mock_db.command = AsyncMock()

    with patch.object(PreferencesMongo, "db", mock_db):
        with patch.object(PreferencesMongo, "collection_name", "test_preferences"):
            with patch(
                "src.infrastructure.mongo.preferences_mongo.logger.info"
            ) as mock_logger:
                await PreferencesMongo._criar_indice_colecao()

                mock_db.command.assert_called_once_with(
                    {
                        "customAction": "UpdateCollection",
                        "collection": "test_preferences",
                        "indexes": [
                            {"key": {"_id": 1}, "name": "_id_1"},
                            {"key": {"user_id": 2}, "name": "_user_id_2"},
                        ],
                    }
                )
                mock_collection.index_information.assert_called_once()
                mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_criar_indice_colecao_raises_exception_when_db_is_none():
    """
    Lança exceção quando db é None.
    """
    with patch.object(PreferencesMongo, "db", None):
        with patch.object(PreferencesMongo, "collection_name", "test_preferences"):
            with pytest.raises(
                MongoException,
                match="Falha ao criar indice da collection test_preferences!",
            ):
                await PreferencesMongo._criar_indice_colecao()


@pytest.mark.asyncio
async def test_find_user_preferences_returns_document_when_found():
    """
    Retorna documento das preferências quando encontrado.
    """
    mock_collection = AsyncMock()
    mock_document = {
        "_id": "507f1f77bcf86cd799439011",
        "user_id": "user123",
        "theme": "dark",
        "language": "pt-BR",
        "notifications": True,
        "created_at": "2023-01-01T00:00:00",
        "updated_at": "2023-01-01T00:00:00",
    }
    mock_collection.find_one.return_value = mock_document

    with patch.object(PreferencesMongo, "get_collection", return_value=mock_collection):
        result = await PreferencesMongo.find_user_preferences("user123")

    expected_result = {
        "user_id": "user123",
        "theme": "dark",
        "language": "pt-BR",
        "notifications": True,
        "created_at": "2023-01-01T00:00:00",
        "updated_at": "2023-01-01T00:00:00",
    }

    assert result == expected_result
    mock_collection.find_one.assert_called_once_with({"user_id": "user123"})


@pytest.mark.asyncio
async def test_find_user_preferences_returns_none_when_not_found():
    """
    Retorna None quando documento não é encontrado.
    """
    mock_collection = AsyncMock()
    mock_collection.find_one.return_value = None

    with patch.object(PreferencesMongo, "get_collection", return_value=mock_collection):
        result = await PreferencesMongo.find_user_preferences("user123")

    assert result is None
    mock_collection.find_one.assert_called_once_with({"user_id": "user123"})


@pytest.mark.asyncio
async def test_find_user_preferences_returns_none_on_exception():
    """
    Retorna None e loga erro quando ocorre exceção.
    """
    mock_collection = AsyncMock()
    mock_collection.find_one.side_effect = Exception("Database error")

    with patch.object(PreferencesMongo, "get_collection", return_value=mock_collection):
        with patch(
            "src.infrastructure.mongo.preferences_mongo.logger.error"
        ) as mock_logger:
            with patch(
                "src.infrastructure.mongo.preferences_mongo.traceback.print_exc"
            ) as mock_traceback:
                result = await PreferencesMongo.find_user_preferences("user123")

    assert result is None
    mock_logger.assert_called_once()
    mock_traceback.assert_called_once()


@pytest.mark.asyncio
async def test_upsert_user_preferences_updates_successfully():
    """
    Atualiza preferências com sucesso.
    """
    mock_collection = AsyncMock()
    mock_result = AsyncMock()
    mock_collection.update_one.return_value = mock_result

    updates = {"theme": "dark", "language": "en-US"}

    with patch.object(PreferencesMongo, "get_collection", return_value=mock_collection):
        result = await PreferencesMongo.upsert_user_preferences("user123", updates)

    assert result is True
    # Verifica se updated_at foi adicionado
    call_args = mock_collection.update_one.call_args
    assert call_args[0][0] == {"user_id": "user123"}
    assert "updated_at" in call_args[0][1]["$set"]
    assert call_args[1]["upsert"] is True

    set_data = call_args[0][1]["$set"]
    assert set_data["theme"] == "dark"
    assert set_data["language"] == "en-US"


@pytest.mark.asyncio
async def test_upsert_user_preferences_returns_false_on_exception():
    """
    Retorna False e loga erro quando ocorre exceção.
    """
    mock_collection = AsyncMock()
    mock_collection.update_one.side_effect = Exception("Database error")

    updates = {"theme": "dark"}

    with patch.object(PreferencesMongo, "get_collection", return_value=mock_collection):
        with patch(
            "src.infrastructure.mongo.preferences_mongo.logger.error"
        ) as mock_logger:
            with patch(
                "src.infrastructure.mongo.preferences_mongo.traceback.print_exc"
            ) as mock_traceback:
                result = await PreferencesMongo.upsert_user_preferences(
                    "user123", updates
                )

    assert result is False
    mock_logger.assert_called_once()
    mock_traceback.assert_called_once()


@pytest.mark.asyncio
async def test_insert_user_preferences_inserts_successfully():
    """
    Insere novas preferências com sucesso.
    """
    mock_collection = AsyncMock()
    mock_result = AsyncMock()
    mock_result.inserted_id = "507f1f77bcf86cd799439011"
    mock_collection.insert_one.return_value = mock_result

    preferences = {
        "user_id": "user123",
        "theme": "light",
        "language": "pt-BR",
        "notifications": True,
    }

    with patch.object(PreferencesMongo, "get_collection", return_value=mock_collection):
        with patch(
            "src.infrastructure.mongo.preferences_mongo.logger.info"
        ) as mock_logger:
            result = await PreferencesMongo.insert_user_preferences(preferences)

    assert result is True
    mock_collection.insert_one.assert_called_once_with(preferences)
    mock_logger.assert_called_once_with(
        "Preferências criadas com _id 507f1f77bcf86cd799439011!\n"
    )


@pytest.mark.asyncio
async def test_insert_user_preferences_returns_false_on_exception():
    """
    Retorna False e loga erro quando ocorre exceção.
    """
    mock_collection = AsyncMock()
    mock_collection.insert_one.side_effect = Exception("Database error")

    preferences = {"user_id": "user123", "theme": "light"}

    with patch.object(PreferencesMongo, "get_collection", return_value=mock_collection):
        with patch(
            "src.infrastructure.mongo.preferences_mongo.logger.error"
        ) as mock_logger:
            with patch(
                "src.infrastructure.mongo.preferences_mongo.traceback.print_exc"
            ) as mock_traceback:
                result = await PreferencesMongo.insert_user_preferences(preferences)

    assert result is False
    mock_logger.assert_called_once()
    mock_traceback.assert_called_once()


@pytest.mark.asyncio
async def test_verificar_preferencias_existem_returns_true_when_exists():
    """
    Retorna True quando preferências existem.
    """
    mock_collection = AsyncMock()
    mock_collection.count_documents.return_value = 1

    with patch.object(PreferencesMongo, "get_collection", return_value=mock_collection):
        result = await PreferencesMongo.verificar_preferencias_existem("user123")

    assert result is True
    mock_collection.count_documents.assert_called_once_with({"user_id": "user123"})


@pytest.mark.asyncio
async def test_verificar_preferencias_existem_returns_false_when_not_exists():
    """
    Retorna False quando preferências não existem.
    """
    mock_collection = AsyncMock()
    mock_collection.count_documents.return_value = 0

    with patch.object(PreferencesMongo, "get_collection", return_value=mock_collection):
        result = await PreferencesMongo.verificar_preferencias_existem("user123")

    assert result is False
    mock_collection.count_documents.assert_called_once_with({"user_id": "user123"})


@pytest.mark.asyncio
async def test_verificar_preferencias_existem_returns_false_on_exception():
    """
    Retorna False e loga erro quando ocorre exceção.
    """
    mock_collection = AsyncMock()
    mock_collection.count_documents.side_effect = Exception("Database error")

    with patch.object(PreferencesMongo, "get_collection", return_value=mock_collection):
        with patch(
            "src.infrastructure.mongo.preferences_mongo.logger.error"
        ) as mock_logger:
            with patch(
                "src.infrastructure.mongo.preferences_mongo.traceback.print_exc"
            ) as mock_traceback:
                result = await PreferencesMongo.verificar_preferencias_existem(
                    "user123"
                )

    assert result is False
    mock_logger.assert_called_once()
    mock_traceback.assert_called_once()


@pytest.mark.asyncio
async def test_delete_user_preferences_deletes_successfully():
    """
    Remove preferências com sucesso.
    """
    mock_collection = AsyncMock()
    mock_result = AsyncMock()
    mock_result.deleted_count = 1
    mock_collection.delete_one.return_value = mock_result

    with patch.object(PreferencesMongo, "get_collection", return_value=mock_collection):
        with patch(
            "src.infrastructure.mongo.preferences_mongo.logger.info"
        ) as mock_logger:
            result = await PreferencesMongo.delete_user_preferences("user123")

    assert result is True
    mock_collection.delete_one.assert_called_once_with({"user_id": "user123"})
    mock_logger.assert_called_once_with("Preferências removidas: 1!\n")


@pytest.mark.asyncio
async def test_delete_user_preferences_returns_false_when_not_found():
    """
    Retorna False quando nenhum documento é removido.
    """
    mock_collection = AsyncMock()
    mock_result = AsyncMock()
    mock_result.deleted_count = 0
    mock_collection.delete_one.return_value = mock_result

    with patch.object(PreferencesMongo, "get_collection", return_value=mock_collection):
        with patch(
            "src.infrastructure.mongo.preferences_mongo.logger.info"
        ) as mock_logger:
            result = await PreferencesMongo.delete_user_preferences("user123")

    assert result is False
    mock_collection.delete_one.assert_called_once_with({"user_id": "user123"})
    mock_logger.assert_called_once_with("Preferências removidas: 0!\n")


@pytest.mark.asyncio
async def test_delete_user_preferences_returns_false_on_exception():
    """
    Retorna False e loga erro quando ocorre exceção.
    """
    mock_collection = AsyncMock()
    mock_collection.delete_one.side_effect = Exception("Database error")

    with patch.object(PreferencesMongo, "get_collection", return_value=mock_collection):
        with patch(
            "src.infrastructure.mongo.preferences_mongo.logger.error"
        ) as mock_logger:
            with patch(
                "src.infrastructure.mongo.preferences_mongo.traceback.print_exc"
            ) as mock_traceback:
                result = await PreferencesMongo.delete_user_preferences("user123")

    assert result is False
    mock_logger.assert_called_once()
    mock_traceback.assert_called_once()


@pytest.mark.asyncio
async def test_upsert_user_preferences_handles_none_values():
    """
    Testa se valores None são tratados corretamente (para reset de campos).
    """
    mock_collection = AsyncMock()
    mock_result = AsyncMock()
    mock_collection.update_one.return_value = mock_result

    # 🔧 TESTE PRINCIPAL: incluir None nos updates
    updates = {
        "prompt_sistema": None,  # Valor None para reset
        "temperature": 0,
        "theme": "light",
    }

    with patch.object(PreferencesMongo, "get_collection", return_value=mock_collection):
        result = await PreferencesMongo.upsert_user_preferences("user123", updates)

    assert result is True

    # Verificar se o None foi preservado no $set
    call_args = mock_collection.update_one.call_args
    set_data = call_args[0][1]["$set"]

    # 🔧 VERIFICAÇÃO CRÍTICA: None deve estar presente
    assert "prompt_sistema" in set_data
    assert set_data["prompt_sistema"] is None
    assert set_data["temperature"] == 0
    assert set_data["theme"] == "light"
    assert "updated_at" in set_data
