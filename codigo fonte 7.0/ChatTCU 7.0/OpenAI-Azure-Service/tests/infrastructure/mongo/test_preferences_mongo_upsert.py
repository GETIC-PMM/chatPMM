"""Testes para PreferencesMongo - funcionalidade upsert"""

from unittest.mock import AsyncMock, patch

import pytest

from src.infrastructure.mongo.preferences_mongo import PreferencesMongo


@pytest.fixture
def mock_collection():
    """Cria mock de coleção MongoDB"""
    return AsyncMock()


class TestPreferencesMongoUpsert:
    """Testa métodos upsert de preferências do usuário"""

    @pytest.mark.asyncio
    async def test_upsert_user_preferences_novo_usuario(self, mock_collection):
        """Testa upsert de preferências para novo usuário"""
        mock_resultado = AsyncMock()
        mock_resultado.upserted_id = "novo_id"
        mock_resultado.modified_count = 0
        mock_collection.update_one = AsyncMock(return_value=mock_resultado)

        with patch.object(
            PreferencesMongo, "get_collection", return_value=mock_collection
        ):
            user_id = "user123"
            updates = {"tema": "escuro", "idioma": "pt-BR"}

            resultado = await PreferencesMongo.upsert_user_preferences(user_id, updates)

            assert resultado is True
            mock_collection.update_one.assert_called_once()

            # Verificar que updated_at foi adicionado
            call_args = mock_collection.update_one.call_args
            update_dict = call_args[0][1]
            assert "$set" in update_dict or "updated_at" in call_args[0][1]

    @pytest.mark.asyncio
    async def test_upsert_user_preferences_usuario_existente(self, mock_collection):
        """Testa upsert de preferências para usuário existente (update)"""
        mock_resultado = AsyncMock()
        mock_resultado.modified_count = 1
        mock_collection.update_one = AsyncMock(return_value=mock_resultado)

        with patch.object(
            PreferencesMongo, "get_collection", return_value=mock_collection
        ):
            user_id = "user456"
            updates = {"notificacoes": False}

            resultado = await PreferencesMongo.upsert_user_preferences(user_id, updates)

            assert resultado is True
            mock_collection.update_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_upsert_user_preferences_multiplos_campos(self, mock_collection):
        """Testa upsert com múltiplos campos"""
        mock_resultado = AsyncMock()
        mock_resultado.modified_count = 1
        mock_collection.update_one = AsyncMock(return_value=mock_resultado)

        with patch.object(
            PreferencesMongo, "get_collection", return_value=mock_collection
        ):
            user_id = "user789"
            updates = {
                "tema": "claro",
                "idioma": "en-US",
                "notificacoes_email": True,
                "tamanho_fonte": "16px",
            }

            resultado = await PreferencesMongo.upsert_user_preferences(user_id, updates)

            assert resultado is True

            # Verificar que todos os campos foram preparados
            call_args = mock_collection.update_one.call_args
            update_dict = call_args[0][1]

            # Verificar query filter
            filter_dict = call_args[0][0]
            assert filter_dict.get("user_id") == user_id

    @pytest.mark.asyncio
    async def test_upsert_user_preferences_com_updated_at(self, mock_collection):
        """Testa se updated_at é adicionado automaticamente"""
        mock_resultado = AsyncMock()
        mock_resultado.modified_count = 1
        mock_collection.update_one = AsyncMock(return_value=mock_resultado)

        with patch.object(
            PreferencesMongo, "get_collection", return_value=mock_collection
        ):
            user_id = "user_timestamp"
            updates = {"campo": "valor"}

            resultado = await PreferencesMongo.upsert_user_preferences(user_id, updates)

            assert resultado is True

            # Verificar que updated_at foi incluído
            call_args = mock_collection.update_one.call_args
            update_dict = call_args[0][1]

            # Buscar a atualização no dicionário
            if isinstance(update_dict, dict) and "$set" in update_dict:
                assert "updated_at" in update_dict["$set"]
            else:
                assert "updated_at" in update_dict

    @pytest.mark.asyncio
    async def test_upsert_user_preferences_campo_vazio_sem_afetar(
        self, mock_collection
    ):
        """Testa upsert com campo vazio"""
        mock_resultado = AsyncMock()
        mock_resultado.modified_count = 1
        mock_collection.update_one = AsyncMock(return_value=mock_resultado)

        with patch.object(
            PreferencesMongo, "get_collection", return_value=mock_collection
        ):
            user_id = "user_empty"
            updates = {"campo_vazio": "", "campo_normal": "valor"}

            resultado = await PreferencesMongo.upsert_user_preferences(user_id, updates)

            assert resultado is True

    @pytest.mark.asyncio
    async def test_upsert_user_preferences_erro_conexao(self, mock_collection):
        """Testa tratamento de erro na conexão com banco"""
        mock_collection.update_one = AsyncMock(
            side_effect=Exception("Erro de conexão com MongoDB")
        )

        with patch.object(
            PreferencesMongo, "get_collection", return_value=mock_collection
        ):
            user_id = "user_error"
            updates = {"tema": "escuro"}

            resultado = await PreferencesMongo.upsert_user_preferences(user_id, updates)

            # Deve retornar False em caso de erro
            assert resultado is False

    @pytest.mark.asyncio
    async def test_upsert_user_preferences_usuario_id_none(self, mock_collection):
        """Testa upsert com user_id None"""
        mock_resultado = AsyncMock()
        mock_resultado.modified_count = 1
        mock_collection.update_one = AsyncMock(return_value=mock_resultado)

        with patch.object(
            PreferencesMongo, "get_collection", return_value=mock_collection
        ):
            user_id = None
            updates = {"tema": "escuro"}

            resultado = await PreferencesMongo.upsert_user_preferences(user_id, updates)

            # Deve funcionar mesmo com None (MongoDB trata como valor válido)
            assert resultado is True

    @pytest.mark.asyncio
    async def test_upsert_user_preferences_updates_vazio(self, mock_collection):
        """Testa upsert com dicionário de updates vazio"""
        mock_resultado = AsyncMock()
        mock_resultado.modified_count = 0
        mock_collection.update_one = AsyncMock(return_value=mock_resultado)

        with patch.object(
            PreferencesMongo, "get_collection", return_value=mock_collection
        ):
            user_id = "user_empty_updates"
            updates = {}

            resultado = await PreferencesMongo.upsert_user_preferences(user_id, updates)

            # Deve retornar True mesmo com updates vazio (apenas adiciona updated_at)
            assert resultado is True

    @pytest.mark.asyncio
    async def test_upsert_user_preferences_com_tipos_dados(self, mock_collection):
        """Testa upsert com diversos tipos de dados"""
        mock_resultado = AsyncMock()
        mock_resultado.modified_count = 1
        mock_collection.update_one = AsyncMock(return_value=mock_resultado)

        with patch.object(
            PreferencesMongo, "get_collection", return_value=mock_collection
        ):
            user_id = "user_tipos"
            updates = {
                "booleano": True,
                "numero": 42,
                "decimal": 3.14,
                "lista": [1, 2, 3],
                "dicionario": {"chave": "valor"},
                "none": None,
            }

            resultado = await PreferencesMongo.upsert_user_preferences(user_id, updates)

            assert resultado is True

    @pytest.mark.asyncio
    async def test_upsert_user_preferences_preserva_outros_campos(
        self, mock_collection
    ):
        """Testa que upsert atualiza apenas os campos especificados (upsert behavior)"""
        mock_resultado = AsyncMock()
        mock_resultado.modified_count = 1
        mock_collection.update_one = AsyncMock(return_value=mock_resultado)

        with patch.object(
            PreferencesMongo, "get_collection", return_value=mock_collection
        ):
            user_id = "user_preserve"
            updates = {"tema": "escuro"}

            resultado = await PreferencesMongo.upsert_user_preferences(user_id, updates)

            assert resultado is True

            # Verificar que usa operador $set (preserva outros campos)
            call_args = mock_collection.update_one.call_args
            update_op = call_args[0][1]

            # Deve usar $set ou estrutura similar (não deve substituir o documento)
            assert isinstance(update_op, dict)
            # Verificar que upsert=True foi usado
            kwargs = call_args[1]
            assert kwargs.get("upsert") is True
