from unittest.mock import MagicMock, patch

import pytest

from src.infrastructure.mongo.preferences_mongo import PreferencesMongo
from src.service.preferences_service import PreferencesService, get_preferences_service


@pytest.fixture
def preferences_service():
    """
    Fixture para criar uma instância do PreferencesService.
    """
    return PreferencesService()


@pytest.mark.asyncio
async def test_get_user_preferences_returns_existing_preferences_merged_with_defaults(
    preferences_service,
):
    """
    Retorna preferências existentes mescladas com padrões quando encontradas.
    """
    existing_preferences = {
        "user_id": "user123",
        "theme": "dark",
        "llm_padrao": "GPT-4o",
        "language": "en-US",
        "created_at": "2023-01-01T00:00:00",
    }

    with patch.object(
        PreferencesMongo, "find_user_preferences", return_value=existing_preferences
    ):
        with patch("src.service.preferences_service.logger.info") as mock_logger:
            result = await preferences_service.get_user_preferences("user123")

    assert result["user_id"] == "user123"
    assert result["theme"] == "dark"  # Do documento existente
    assert result["llm_padrao"] == "GPT-4o"  # Do documento existente
    assert result["language"] == "en-US"  # Do documento existente
    assert result["notifications"] is True  # Do padrão
    assert "updated_at" in result  # Do padrão
    mock_logger.assert_called_once_with("Preferências encontradas para user123")


@pytest.mark.asyncio
async def test_get_user_preferences_creates_default_when_not_found(preferences_service):
    """
    Cria preferências padrão quando não encontradas.
    """
    with patch.object(PreferencesMongo, "find_user_preferences", return_value=None):
        with patch.object(
            PreferencesMongo, "insert_user_preferences", return_value=True
        ):
            with patch("src.service.preferences_service.logger.info") as mock_logger:
                result = await preferences_service.get_user_preferences("user123")

    assert result["user_id"] == "user123"
    assert result["theme"] == "light"
    assert result["llm_padrao"] == "GPT-4o"
    assert result["language"] == "pt-BR"
    assert result["notifications"] is True
    assert "created_at" in result
    assert "updated_at" in result
    mock_logger.assert_called_once_with("Preferências padrão criadas para user123")


@pytest.mark.asyncio
async def test_get_user_preferences_returns_defaults_on_exception(preferences_service):
    """
    Retorna preferências padrão quando ocorre exceção.
    """
    with patch.object(
        PreferencesMongo,
        "find_user_preferences",
        side_effect=Exception("Database error"),
    ):
        with patch("src.service.preferences_service.logger.error") as mock_logger:
            result = await preferences_service.get_user_preferences("user123")

    assert result["user_id"] == "user123"
    assert result["theme"] == "light"
    assert result["llm_padrao"] == "GPT-4o"
    assert result["language"] == "pt-BR"
    assert result["notifications"] is True
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_update_user_preferences_updates_successfully(preferences_service):
    """
    Atualiza preferências com sucesso.
    """
    updates = {"theme": "dark", "language": "en-US"}

    with patch.object(
        PreferencesMongo, "upsert_user_preferences", return_value=True
    ) as mock_upsert:
        result = await preferences_service.update_user_preferences("user123", updates)

    assert result is True
    mock_upsert.assert_called_once_with("user123", updates)


@pytest.mark.asyncio
async def test_update_user_preferences_returns_false_on_exception(preferences_service):
    """
    Retorna False e loga erro quando ocorre exceção.
    """
    updates = {"theme": "dark"}

    with patch.object(
        PreferencesMongo,
        "upsert_user_preferences",
        side_effect=Exception("Database error"),
    ):
        with patch("src.service.preferences_service.logger.error") as mock_logger:
            result = await preferences_service.update_user_preferences(
                "user123", updates
            )

    assert result is False
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_get_user_theme_returns_theme_from_preferences(preferences_service):
    """
    Retorna o tema das preferências do usuário.
    """
    preferences = {
        "user_id": "user123",
        "theme": "dark",
        "llm_padrao": "GPT-4o",
        "language": "pt-BR",
        "notifications": True,
    }

    with patch.object(
        preferences_service, "get_user_preferences", return_value=preferences
    ):
        with patch("src.service.preferences_service.logger.info") as mock_logger:
            result = await preferences_service.get_user_theme("user123")

    assert result == "dark"
    mock_logger.assert_called_once_with("Tema encontrado para user123: dark")


@pytest.mark.asyncio
async def test_get_user_theme_returns_default_when_theme_not_in_preferences(
    preferences_service,
):
    """
    Retorna tema padrão quando não existe nas preferências.
    """
    preferences = {"user_id": "user123", "language": "pt-BR", "notifications": True}

    with patch.object(
        preferences_service, "get_user_preferences", return_value=preferences
    ):
        with patch("src.service.preferences_service.logger.info") as mock_logger:
            result = await preferences_service.get_user_theme("user123")

    assert result == "light"
    mock_logger.assert_called_once_with("Tema encontrado para user123: light")


@pytest.mark.asyncio
async def test_get_user_theme_returns_default_on_exception(preferences_service):
    """
    Retorna tema padrão e loga erro quando ocorre exceção.
    """
    with patch.object(
        preferences_service,
        "get_user_preferences",
        side_effect=Exception("Service error"),
    ):
        with patch("src.service.preferences_service.logger.error") as mock_logger:
            result = await preferences_service.get_user_theme("user123")

    assert result == "light"
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_save_user_theme_updates_theme_successfully(preferences_service):
    """
    Atualiza o tema do usuário com sucesso.
    """
    with patch.object(
        preferences_service, "update_user_preferences", return_value=True
    ) as mock_update:
        result = await preferences_service.save_user_theme("user123", "dark")

    assert result is True
    mock_update.assert_called_once_with("user123", {"theme": "dark"})


@pytest.mark.asyncio
async def test_save_user_theme_returns_false_on_exception(preferences_service):
    """
    Retorna False e loga erro quando ocorre exceção.
    """
    with patch.object(
        preferences_service,
        "update_user_preferences",
        side_effect=Exception("Update error"),
    ):
        with patch("src.service.preferences_service.logger.error") as mock_logger:
            result = await preferences_service.save_user_theme("user123", "dark")

    assert result is False
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_update_language_updates_language_successfully(preferences_service):
    """
    Atualiza o idioma do usuário com sucesso.
    """
    with patch.object(
        preferences_service, "update_user_preferences", return_value=True
    ) as mock_update:
        result = await preferences_service.update_language("user123", "en-US")

    assert result is True
    mock_update.assert_called_once_with("user123", {"language": "en-US"})


@pytest.mark.asyncio
async def test_update_language_returns_false_on_exception(preferences_service):
    """
    Retorna False quando update_user_preferences falha.
    """
    with patch.object(
        preferences_service, "update_user_preferences", return_value=False
    ):
        result = await preferences_service.update_language("user123", "en-US")

    assert result is False


@pytest.mark.asyncio
async def test_update_notifications_updates_notifications_successfully(
    preferences_service,
):
    """
    Atualiza as configurações de notificação com sucesso.
    """
    with patch.object(
        preferences_service, "update_user_preferences", return_value=True
    ) as mock_update:
        result = await preferences_service.update_notifications("user123", False)

    assert result is True
    mock_update.assert_called_once_with("user123", {"notifications": False})


@pytest.mark.asyncio
async def test_update_notifications_returns_false_on_exception(preferences_service):
    """
    Retorna False quando update_user_preferences falha.
    """
    with patch.object(
        preferences_service, "update_user_preferences", return_value=False
    ):
        result = await preferences_service.update_notifications("user123", False)

    assert result is False


@pytest.mark.asyncio
async def test_check_user_preferences_exist_returns_true_when_exists(
    preferences_service,
):
    """
    Retorna True quando preferências existem.
    """
    with patch.object(
        PreferencesMongo, "verificar_preferencias_existem", return_value=True
    ) as mock_verificar:
        result = await preferences_service.check_user_preferences_exist("user123")

    assert result is True
    mock_verificar.assert_called_once_with("user123")


@pytest.mark.asyncio
async def test_check_user_preferences_exist_returns_false_when_not_exists(
    preferences_service,
):
    """
    Retorna False quando preferências não existem.
    """
    with patch.object(
        PreferencesMongo, "verificar_preferencias_existem", return_value=False
    ) as mock_verificar:
        result = await preferences_service.check_user_preferences_exist("user123")

    assert result is False
    mock_verificar.assert_called_once_with("user123")


@pytest.mark.asyncio
async def test_check_user_preferences_exist_returns_false_on_exception(
    preferences_service,
):
    """
    Retorna False e loga erro quando ocorre exceção.
    """
    with patch.object(
        PreferencesMongo,
        "verificar_preferencias_existem",
        side_effect=Exception("Database error"),
    ):
        with patch("src.service.preferences_service.logger.error") as mock_logger:
            result = await preferences_service.check_user_preferences_exist("user123")

    assert result is False
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_delete_user_preferences_deletes_successfully(preferences_service):
    """
    Remove preferências do usuário com sucesso.
    """
    with patch.object(
        PreferencesMongo, "delete_user_preferences", return_value=True
    ) as mock_delete:
        result = await preferences_service.delete_user_preferences("user123")

    assert result is True
    mock_delete.assert_called_once_with("user123")


@pytest.mark.asyncio
async def test_delete_user_preferences_returns_false_when_not_found(
    preferences_service,
):
    """
    Retorna False quando preferências não são encontradas para remoção.
    """
    with patch.object(
        PreferencesMongo, "delete_user_preferences", return_value=False
    ) as mock_delete:
        result = await preferences_service.delete_user_preferences("user123")

    assert result is False
    mock_delete.assert_called_once_with("user123")


@pytest.mark.asyncio
async def test_delete_user_preferences_returns_false_on_exception(preferences_service):
    """
    Retorna False e loga erro quando ocorre exceção.
    """
    with patch.object(
        PreferencesMongo,
        "delete_user_preferences",
        side_effect=Exception("Database error"),
    ):
        with patch("src.service.preferences_service.logger.error") as mock_logger:
            result = await preferences_service.delete_user_preferences("user123")

    assert result is False
    mock_logger.assert_called_once()


def test_get_preferences_service_returns_service_instance():
    """
    Factory function retorna uma instância do PreferencesService.
    """
    service = get_preferences_service()

    assert isinstance(service, PreferencesService)
    assert isinstance(service.preferences_mongo, type(PreferencesMongo))


def test_preferences_service_initializes_with_mongo_class():
    """
    PreferencesService inicializa com a classe PreferencesMongo.
    """
    service = PreferencesService()

    assert service.preferences_mongo == PreferencesMongo


def test_get_default_preferences_returns_correct_structure():
    """
    _get_default_preferences retorna estrutura correta com valores padrão.
    """
    service = PreferencesService()

    with patch("src.service.preferences_service.datetime") as mock_datetime:
        mock_now = MagicMock()
        mock_now.isoformat.return_value = "2023-01-01T00:00:00"
        mock_datetime.now.return_value = mock_now

        defaults = service._get_default_preferences("user123")

    expected_defaults = {
        "user_id": "user123",
        "theme": "light",
        "llm_padrao": "GPT-4o",
        "language": "pt-BR",
        "notifications": True,
        "viu_onboarding": False,
        "created_at": "2023-01-01T00:00:00",
        "updated_at": "2023-01-01T00:00:00",
    }

    assert defaults == expected_defaults
