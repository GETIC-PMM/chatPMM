import unittest
from unittest.mock import AsyncMock, patch

from src.domain.schemas import FiltrosAgentes
from src.domain.store import Agente
from src.exceptions import MongoException
from src.infrastructure.mongo.agente_mongo import AgenteMongo


class TestAgenteMongo(unittest.IsolatedAsyncioTestCase):
    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.db")
    async def test_criar_indice_colecao(self, mock_db):
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.index_information.return_value = [
            {"name": "_id_1"},
            {"name": "_id_2"},
        ]
        mock_db.command = AsyncMock()

        await AgenteMongo._criar_indice_colecao()
        mock_db.command.assert_called_once()
        mock_collection.index_information.assert_called_once()

    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.db", None)
    async def test_criar_indice_colecao_fail(self):
        with self.assertRaises(MongoException):
            await AgenteMongo._criar_indice_colecao()

    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_inserir_agente(self, mock_get_collection):
        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection
        mock_collection.insert_one.return_value.inserted_id = "123"

        agente = Agente(
            label="Test",
            value="Test Value",
            quebra_gelo=["Test Quebra Gelo"],
            autor="Test Autor",
            descricao="Test Descricao",
            icon="Test Icon",
            categoria={
                "id": 1,
                "nome": "Test Categoria",
                "descricao": "Test Descricao",
            },
        )

        result = await AgenteMongo.inserir_agente(agente)
        self.assertIsNotNone(result.id)
        self.assertEqual(result.id, "123")

    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_total_agentes_por(self, mock_get_collection):
        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection
        mock_collection.count_documents.return_value = 5

        filtros = FiltrosAgentes(
            categoria=None, usuario_logado=None, page=1, per_page=10
        )
        total = await AgenteMongo.total_agentes_por(filtros)
        self.assertEqual(total, 5)

    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_verificar_agente_existe_found(self, mock_get_collection):
        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection
        mock_collection.count_documents.return_value = 1

        result = await AgenteMongo.verificar_agente_existe("Test Label")
        self.assertTrue(result)
        mock_collection.count_documents.assert_called_once_with(
            {"label": "Test Label", "st_removido": False}
        )

    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_verificar_agente_existe_not_found(self, mock_get_collection):
        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection
        mock_collection.count_documents.return_value = 0

        result = await AgenteMongo.verificar_agente_existe("Test Label")
        self.assertFalse(result)
        mock_collection.count_documents.assert_called_once_with(
            {"label": "Test Label", "st_removido": False}
        )

    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_verificar_agente_existe_exception(self, mock_get_collection):
        mock_get_collection.return_value = AsyncMock()
        mock_get_collection.return_value.count_documents.side_effect = Exception(
            "Test Exception"
        )

        result = await AgenteMongo.verificar_agente_existe("Test Label")
        self.assertFalse(result)


class TestAgenteMongoExcluir(unittest.IsolatedAsyncioTestCase):
    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_excluir_agente_sucesso(self, mock_get_collection):
        from bson.objectid import ObjectId

        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection

        # Mock para o find_one retornar um agente
        mock_collection.find_one.return_value = {
            "_id": ObjectId("507f1f77bcf86cd799439011"),
            "label": "Test Agent",
            "autor": "user123",
            "st_removido": False,
        }

        # Mock para update_one retornar sucesso
        mock_collection.update_one.return_value.modified_count = 1

        id_agente = "507f1f77bcf86cd799439011"
        login = "user123"

        result = await AgenteMongo.excluir_agente(id_agente, login)

        self.assertTrue(result)
        mock_collection.find_one.assert_called_once()
        mock_collection.update_one.assert_called_once()

    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_excluir_agente_nao_encontrado(self, mock_get_collection):
        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection

        # Mock para o find_one não encontrar o agente
        mock_collection.find_one.return_value = None

        id_agente = "507f1f77bcf86cd799439011"
        login = "user123"

        result = await AgenteMongo.excluir_agente(id_agente, login)

        self.assertFalse(result)
        mock_collection.find_one.assert_called_once()
        mock_collection.update_one.assert_not_called()

    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_excluir_agente_exception(self, mock_get_collection):
        mock_get_collection.return_value = AsyncMock()
        mock_get_collection.return_value.find_one.side_effect = Exception(
            "Test Exception"
        )

        id_agente = "507f1f77bcf86cd799439011"
        login = "user123"

        result = await AgenteMongo.excluir_agente(id_agente, login)

        self.assertFalse(result)


class TestFiltragemAgentesExcluidos(unittest.IsolatedAsyncioTestCase):
    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_listar_agentes_por_filtra_removidos(self, mock_get_collection):
        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection

        cursor_mock = AsyncMock()
        mock_collection.find.return_value = cursor_mock
        cursor_mock.skip.return_value = cursor_mock
        cursor_mock.limit.return_value = cursor_mock
        cursor_mock.to_list.return_value = []

        filtros = FiltrosAgentes(
            categoria=None, usuario_logado=None, page=1, per_page=10
        )

        await AgenteMongo.listar_agentes_por(filtros)

        # Verifica se a consulta incluiu o filtro st_removido
        mock_collection.find.assert_called_once()
        args, kwargs = mock_collection.find.call_args
        query = args[0] if args else kwargs.get("filter", {})
        self.assertIn("st_removido", query)
        self.assertEqual(query["st_removido"], {"$ne": True})

    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_total_agentes_por_filtra_removidos(self, mock_get_collection):
        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection
        mock_collection.count_documents.return_value = 5

        filtros = FiltrosAgentes(
            categoria=None, usuario_logado=None, page=1, per_page=10
        )

        await AgenteMongo.total_agentes_por(filtros)

        # Verifica se a consulta incluiu o filtro st_removido
        mock_collection.count_documents.assert_called_once()
        args, kwargs = mock_collection.count_documents.call_args
        query = args[0] if args else kwargs.get("filter", {})
        self.assertIn("st_removido", query)
        self.assertEqual(query["st_removido"], {"$ne": True})

    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_obter_contador_agentes_por_categoria_filtra_removidos(
        self, mock_get_collection
    ):
        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection

        aggregate_mock = AsyncMock()
        mock_collection.aggregate.return_value = aggregate_mock
        aggregate_mock.to_list.return_value = []

        await AgenteMongo.obter_contador_agentes_por_categoria()

        # Verifica se o pipeline de agregação incluiu o filtro st_removido
        mock_collection.aggregate.assert_called_once()
        args, kwargs = mock_collection.aggregate.call_args
        pipeline = args[0] if args else kwargs.get("pipeline", [])
        match_stage = pipeline[0] if pipeline else {}
        self.assertIn("$match", match_stage)
        self.assertIn("st_removido", match_stage["$match"])
        self.assertEqual(match_stage["$match"]["st_removido"], {"$ne": True})


class TestAgenteMongoObterPorId(unittest.IsolatedAsyncioTestCase):
    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_obter_agente_por_id_sucesso(self, mock_get_collection):
        from bson.objectid import ObjectId

        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection

        agente_mock = {
            "_id": ObjectId("507f1f77bcf86cd799439011"),
            "label": "Test Agent",
            "autor": "user123",
            "st_removido": False,
        }
        mock_collection.find_one.return_value = agente_mock

        id_agente = "507f1f77bcf86cd799439011"

        result = await AgenteMongo.obter_agente_por_id(id_agente)

        self.assertEqual(result, agente_mock)
        mock_collection.find_one.assert_called_once()
        # Verifica se a consulta incluiu o filtro st_removido
        args, kwargs = mock_collection.find_one.call_args
        query = args[0] if args else kwargs.get("filter", {})
        self.assertIn("st_removido", query)
        self.assertEqual(query["st_removido"], {"$ne": True})

    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_obter_agente_por_id_nao_encontrado(self, mock_get_collection):
        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection

        mock_collection.find_one.return_value = None

        id_agente = "507f1f77bcf86cd799439011"

        result = await AgenteMongo.obter_agente_por_id(id_agente)

        self.assertIsNone(result)
        mock_collection.find_one.assert_called_once()

    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_obter_agente_por_id_exception(self, mock_get_collection):
        mock_get_collection.return_value = AsyncMock()
        mock_get_collection.return_value.find_one.side_effect = Exception(
            "Test Exception"
        )

        id_agente = "507f1f77bcf86cd799439011"

        result = await AgenteMongo.obter_agente_por_id(id_agente)

        self.assertIsNone(result)


class TestAgenteMongoAtualizar(unittest.IsolatedAsyncioTestCase):
    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_atualizar_agente_sucesso(self, mock_get_collection):
        from bson.objectid import ObjectId

        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection

        mock_collection.find_one.return_value = {
            "_id": ObjectId("507f1f77bcf86cd799439011"),
            "label": "Test Agent",
            "autor": "user123",
            "st_removido": False,
        }

        mock_collection.update_one.return_value.modified_count = 1

        id_agente = "507f1f77bcf86cd799439011"
        login = "user123"

        agente = Agente(
            label="Updated Agent",
            value="Updated Value",
            quebra_gelo=["Updated Quebra Gelo"],
            autor="user123",
            descricao="Updated Description",
            icon="updated-icon",
            categoria={
                "id": 1,
                "nome": "Updated Category",
                "descricao": "Updated Category Description",
            },
            instrucoes="Updated Instructions",
        )

        result = await AgenteMongo.atualizar_agente(id_agente, agente, login)

        self.assertTrue(result)
        mock_collection.find_one.assert_called_once()
        mock_collection.update_one.assert_called_once()

        # Verifica os dados da atualização
        args, kwargs = mock_collection.update_one.call_args
        update_data = args[1] if len(args) > 1 else kwargs.get("update", {})
        self.assertIn("$set", update_data)
        self.assertEqual(update_data["$set"]["label"], "Updated Agent")
        self.assertEqual(update_data["$set"]["value"], "Updated Value")
        self.assertEqual(update_data["$set"]["descricao"], "Updated Description")
        self.assertEqual(update_data["$set"]["icon"], "updated-icon")
        self.assertEqual(update_data["$set"]["instrucoes"], "Updated Instructions")

    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_atualizar_agente_nao_encontrado(self, mock_get_collection):
        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection

        mock_collection.find_one.return_value = None

        id_agente = "507f1f77bcf86cd799439011"
        login = "user123"

        agente = Agente(
            label="Updated Agent",
            value="Updated Value",
            quebra_gelo=["Updated Quebra Gelo"],
            autor="user123",
            descricao="Updated Description",
            icon="updated-icon",
            categoria={
                "id": 1,
                "nome": "Updated Category",
                "descricao": "Updated Category Description",
            },
        )

        result = await AgenteMongo.atualizar_agente(id_agente, agente, login)

        self.assertFalse(result)
        mock_collection.find_one.assert_called_once()
        mock_collection.update_one.assert_not_called()

    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_atualizar_agente_sem_permissao(self, mock_get_collection):
        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection

        mock_collection.find_one.return_value = None

        id_agente = "507f1f77bcf86cd799439011"
        login = "diferente_usuario"

        agente = Agente(
            label="Updated Agent",
            value="Updated Value",
            quebra_gelo=["Updated Quebra Gelo"],
            autor="user123",  # Autor original
            descricao="Updated Description",
            icon="updated-icon",
            categoria={
                "id": 1,
                "nome": "Updated Category",
                "descricao": "Updated Category Description",
            },
        )

        result = await AgenteMongo.atualizar_agente(id_agente, agente, login)

        self.assertFalse(result)
        mock_collection.find_one.assert_called_once()
        mock_collection.update_one.assert_not_called()

    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_atualizar_agente_exception(self, mock_get_collection):
        mock_get_collection.return_value = AsyncMock()
        mock_get_collection.return_value.find_one.side_effect = Exception(
            "Test Exception"
        )

        id_agente = "507f1f77bcf86cd799439011"
        login = "user123"

        agente = Agente(
            label="Updated Agent",
            value="Updated Value",
            quebra_gelo=["Updated Quebra Gelo"],
            autor="user123",
            descricao="Updated Description",
            icon="updated-icon",
            categoria={
                "id": 1,
                "nome": "Updated Category",
                "descricao": "Updated Category Description",
            },
        )

        result = await AgenteMongo.atualizar_agente(id_agente, agente, login)

        self.assertFalse(result)


class TestAgenteMongoContadorAgentesUsuarioLogado(unittest.IsolatedAsyncioTestCase):
    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_obter_contador_agentes_usuario_logado_vazio(
        self, mock_get_collection
    ):
        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection

        aggregate_mock = AsyncMock()
        mock_collection.aggregate.return_value = aggregate_mock

        aggregate_mock.to_list.return_value = []

        login = "user123"

        result = await AgenteMongo.obter_contador_agentes_usuario_logado(login)

        self.assertEqual(result, 0)
        mock_collection.aggregate.assert_called_once()

    @patch("src.infrastructure.mongo.agente_mongo.AgenteMongo.get_collection")
    async def test_obter_contador_agentes_usuario_logado_exception(
        self, mock_get_collection
    ):
        mock_get_collection.return_value = AsyncMock()
        mock_get_collection.return_value.aggregate.side_effect = Exception(
            "Test Exception"
        )

        login = "user123"

        result = await AgenteMongo.obter_contador_agentes_usuario_logado(login)

        self.assertEqual(result, 0)


if __name__ == "__main__":
    unittest.main()
