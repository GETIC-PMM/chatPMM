import unittest
from unittest.mock import patch

from src.domain.schemas import FiltrosAgentes
from src.domain.store import Agente, Categoria
from src.service.store_service import (
    atualizar_agente,
    contador_agentes_por_categoria,
    excluir_agente,
    inserir_agente,
    listar_agentes_por,
    listar_categorias_disponiveis,
    obter_agente_por_id,
)


class TestStoreService(unittest.IsolatedAsyncioTestCase):
    @patch("src.service.store_service.AgenteMongo.listar_agentes_por")
    @patch("src.service.store_service.AgenteMongo.total_agentes_por")
    async def test_listar_agentes_por(
        self, mock_total_agentes_por, mock_listar_agentes_por
    ):
        mock_listar_agentes_por.return_value = [
            {
                "label": "Test",
                "value": "Test Value",
                "selected": False,
                "quebra_gelo": ["Test Quebra Gelo"],
                "autor": "Test Autor",
                "descricao": "Test Descricao",
                "icon": "Test Icon",
                "instrucoes": "Test Instrucoes",
                "categoria": {"nome": "Test Categoria", "descricao": "Test Descricao"},
            }
        ]
        mock_total_agentes_por.return_value = 1

        filtros = FiltrosAgentes(
            categoria=None, usuario_logado=None, page=1, per_page=10
        )
        response = await listar_agentes_por("Test Login", filtros)

        self.assertEqual(response.total, 1)
        self.assertEqual(len(response.agentes), 1)
        self.assertEqual(response.agentes[0].label, "Test")

    @patch("src.service.store_service.AgenteMongo.inserir_agente")
    async def test_inserir_agente(self, mock_inserir_agente):
        mock_inserir_agente.return_value = Agente(
            id="123",
            label="Test",
            value="Test Value",
            quebra_gelo=["Test Quebra Gelo"],
            autor="Test Autor",
            descricao="Test Descricao",
            icon="Test Icon",
            categoria=Categoria(nome="Test Categoria", descricao="Test Descricao"),
        )

        agente = Agente(
            label="Test",
            value="Test Value",
            quebra_gelo=["Test Quebra Gelo"],
            autor="Test Autor",
            descricao="Test Descricao",
            icon="Test Icon",
            categoria=Categoria(nome="Test Categoria", descricao="Test Descricao"),
        )

        result = await inserir_agente(agente, "Test Login")
        self.assertIsNotNone(result.id)
        self.assertEqual(result.id, "123")

    @patch("src.service.store_service.CategoriaMongo.listar_categorias_disponiveis")
    async def test_listar_categorias_disponiveis(
        self, mock_listar_categorias_disponiveis
    ):
        mock_listar_categorias_disponiveis.return_value = [
            {"id_": "1", "nome": "Categoria Teste", "descricao": "Test Descricao"}
        ]

        result = await listar_categorias_disponiveis("Test Login")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].nome, "Categoria Teste")

    @patch("src.service.store_service.AgenteMongo.obter_contador_agentes_por_categoria")
    @patch(
        "src.service.store_service.AgenteMongo.obter_contador_agentes_usuario_logado"
    )
    async def test_contador_agentes_por_categoria(
        self,
        mock_obter_contador_agentes_usuario_logado,
        mock_obter_contador_agentes_por_categoria,
    ):
        mock_obter_contador_agentes_por_categoria.return_value = [
            {"_id": "Categoria Teste", "total_agentes": 10}
        ]
        mock_obter_contador_agentes_usuario_logado.return_value = [
            {"_id": "Meus Agentes", "total_agentes": 5}
        ]

        result = await contador_agentes_por_categoria("Test Login")
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0].categoria, "Categoria Teste")
        self.assertEqual(result[0].total, 10)
        self.assertEqual(result[1].categoria, "Meus Agentes")
        self.assertEqual(result[1].total, 5)

    @patch("src.service.store_service.AgenteMongo.verificar_agente_existe")
    @patch("src.service.store_service.CategoriaMongo.get_categoria")
    @patch("src.service.store_service.AgenteMongo.inserir_agente")
    async def test_inserir_agente_com_verificacao(
        self, mock_inserir_agente, mock_get_categoria, mock_verificar_agente_existe
    ):
        mock_verificar_agente_existe.return_value = False
        mock_get_categoria.return_value = Categoria(
            nome="Test Categoria", descricao="Test Descricao"
        )
        mock_inserir_agente.return_value = Agente(
            id="123",
            label="Test",
            value="Test Value",
            quebra_gelo=["Test Quebra Gelo"],
            autor="Test Login",
            descricao="Test Descricao",
            icon="Test Icon",
            categoria=Categoria(nome="Test Categoria", descricao="Test Descricao"),
        )

        agente = Agente(
            label="Test",
            value="Test Value",
            quebra_gelo=["Test Quebra Gelo"],
            autor="Original Autor",
            descricao="Test Descricao",
            icon="Test Icon",
            categoria=Categoria(nome="Test Categoria", descricao="Test Descricao"),
        )

        result = await inserir_agente(agente, "Test Login")

        self.assertIsNotNone(result.id)
        self.assertEqual(result.id, "123")
        self.assertEqual(agente.autor, "Test Login")

        mock_verificar_agente_existe.assert_called_once_with("Test")
        mock_inserir_agente.assert_called_once()


class TestStoreServiceExcluir(unittest.IsolatedAsyncioTestCase):
    @patch("src.service.store_service.AgenteMongo.excluir_agente")
    async def test_excluir_agente_sucesso(self, mock_excluir_agente):
        mock_excluir_agente.return_value = True

        id_agente = "507f1f77bcf86cd799439011"
        login = "user123"

        result = await excluir_agente(id_agente, login)

        self.assertTrue(result)
        mock_excluir_agente.assert_called_once_with(id_agente=id_agente, login=login)

    @patch("src.service.store_service.AgenteMongo.excluir_agente")
    async def test_excluir_agente_falha(self, mock_excluir_agente):
        mock_excluir_agente.return_value = False

        id_agente = "507f1f77bcf86cd799439011"
        login = "user123"

        with self.assertRaises(Exception) as context:
            await excluir_agente(id_agente, login)

        self.assertIn("Não foi possível excluir o agente", str(context.exception))
        mock_excluir_agente.assert_called_once_with(id_agente=id_agente, login=login)

    async def test_excluir_agente_usuario_nao_identificado(self):
        id_agente = "507f1f77bcf86cd799439011"
        login = None

        with self.assertRaises(Exception) as context:
            await excluir_agente(id_agente, login)

        self.assertIn("Usuário não identificado", str(context.exception))


class TestStoreServiceObterEAtualizar(unittest.IsolatedAsyncioTestCase):
    @patch("src.service.store_service.AgenteMongo.obter_agente_por_id")
    async def test_obter_agente_por_id_sucesso(self, mock_obter_agente_por_id):
        mock_obter_agente_por_id.return_value = {
            "_id": "507f1f77bcf86cd799439011",
            "label": "Test",
            "value": "Test Value",
            "selected": True,
            "quebra_gelo": ["Test Quebra Gelo"],
            "autor": "Test Autor",
            "descricao": "Test Descricao",
            "icon": "Test Icon",
            "instrucoes": "Test Instrucoes",
            "categoria": {"nome": "Test Categoria", "descricao": "Test Descricao"},
        }

        id_agente = "507f1f77bcf86cd799439011"
        login = "user123"

        result = await obter_agente_por_id(id_agente, login)

        self.assertEqual(result.id, "507f1f77bcf86cd799439011")
        self.assertEqual(result.label, "Test")
        self.assertEqual(result.value, "Test Value")
        self.assertEqual(result.selected, True)
        self.assertEqual(result.quebra_gelo, ["Test Quebra Gelo"])
        self.assertEqual(result.autor, "Test Autor")
        self.assertEqual(result.descricao, "Test Descricao")
        self.assertEqual(result.icon, "Test Icon")
        self.assertEqual(result.instrucoes, "Test Instrucoes")
        self.assertEqual(result.categoria.nome, "Test Categoria")
        self.assertEqual(result.categoria.descricao, "Test Descricao")

        mock_obter_agente_por_id.assert_called_once_with(id_agente=id_agente)

    @patch("src.service.store_service.AgenteMongo.obter_agente_por_id")
    async def test_obter_agente_por_id_nao_encontrado(self, mock_obter_agente_por_id):
        mock_obter_agente_por_id.return_value = None

        id_agente = "507f1f77bcf86cd799439011"
        login = "user123"

        with self.assertRaises(Exception) as context:
            await obter_agente_por_id(id_agente, login)

        self.assertIn(
            f"Agente não encontrado com ID '{id_agente}'", str(context.exception)
        )
        mock_obter_agente_por_id.assert_called_once_with(id_agente=id_agente)

    async def test_obter_agente_por_id_usuario_nao_identificado(self):
        id_agente = "507f1f77bcf86cd799439011"
        login = None

        with self.assertRaises(Exception) as context:
            await obter_agente_por_id(id_agente, login)

        self.assertIn("Usuário não identificado", str(context.exception))

    @patch("src.service.store_service.AgenteMongo.obter_agente_por_id")
    @patch("src.service.store_service.CategoriaMongo.get_categoria")
    @patch("src.service.store_service.AgenteMongo.atualizar_agente")
    async def test_atualizar_agente_sucesso(
        self, mock_atualizar_agente, mock_get_categoria, mock_obter_agente_por_id
    ):
        mock_obter_agente_por_id.return_value = {
            "_id": "507f1f77bcf86cd799439011",
            "label": "Test Original",
            "value": "Test Value Original",
            "selected": True,
            "quebra_gelo": ["Test Quebra Gelo Original"],
            "autor": "Test Autor Original",
            "descricao": "Test Descricao Original",
            "icon": "Test Icon Original",
            "instrucoes": "Test Instrucoes Original",
            "categoria": {
                "nome": "Test Categoria Original",
                "descricao": "Test Descricao Original",
            },
        }

        mock_get_categoria.return_value = Categoria(
            nome="Nova Categoria", descricao="Nova Descricao"
        )

        mock_atualizar_agente.return_value = True

        id_agente = "507f1f77bcf86cd799439011"
        login = "user123"

        agente_atualizado = Agente(
            label="Test Atualizado",
            value="Test Value Atualizado",
            quebra_gelo=["Test Quebra Gelo Atualizado"],
            descricao="Test Descricao Atualizado",
            icon="Test Icon Atualizado",
            instrucoes="Test Instrucoes Atualizado",
            categoria=Categoria(nome="Nova Categoria", descricao="Nova Descricao"),
        )

        result = await atualizar_agente(id_agente, agente_atualizado, login)

        self.assertTrue(result)
        self.assertEqual(agente_atualizado.autor, "Test Autor Original")

        mock_obter_agente_por_id.assert_called_once_with(id_agente)
        mock_get_categoria.assert_called_once_with("Nova Categoria")
        mock_atualizar_agente.assert_called_once_with(
            id_agente=id_agente, agente=agente_atualizado, login=login
        )

    @patch("src.service.store_service.AgenteMongo.obter_agente_por_id")
    @patch("src.service.store_service.AgenteMongo.atualizar_agente")
    async def test_atualizar_agente_mesma_categoria(
        self, mock_atualizar_agente, mock_obter_agente_por_id
    ):
        mock_obter_agente_por_id.return_value = {
            "_id": "507f1f77bcf86cd799439011",
            "label": "Test Original",
            "value": "Test Value Original",
            "selected": True,
            "quebra_gelo": ["Test Quebra Gelo Original"],
            "autor": "Test Autor Original",
            "descricao": "Test Descricao Original",
            "icon": "Test Icon Original",
            "instrucoes": "Test Instrucoes Original",
            "categoria": {"nome": "Test Categoria", "descricao": "Test Descricao"},
        }

        mock_atualizar_agente.return_value = True

        id_agente = "507f1f77bcf86cd799439011"
        login = "user123"

        agente_atualizado = Agente(
            label="Test Atualizado",
            value="Test Value Atualizado",
            quebra_gelo=["Test Quebra Gelo Atualizado"],
            descricao="Test Descricao Atualizado",
            icon="Test Icon Atualizado",
            instrucoes="Test Instrucoes Atualizado",
            categoria=Categoria(nome="Test Categoria", descricao="Nova Descricao"),
        )

        result = await atualizar_agente(id_agente, agente_atualizado, login)

        self.assertTrue(result)
        self.assertEqual(agente_atualizado.autor, "Test Autor Original")

        mock_obter_agente_por_id.assert_called_once_with(id_agente)
        mock_atualizar_agente.assert_called_once_with(
            id_agente=id_agente, agente=agente_atualizado, login=login
        )

    @patch("src.service.store_service.AgenteMongo.obter_agente_por_id")
    @patch("src.service.store_service.AgenteMongo.atualizar_agente")
    async def test_atualizar_agente_falha(
        self, mock_atualizar_agente, mock_obter_agente_por_id
    ):
        mock_obter_agente_por_id.return_value = {
            "_id": "507f1f77bcf86cd799439011",
            "label": "Test Original",
            "value": "Test Value Original",
            "selected": True,
            "quebra_gelo": ["Test Quebra Gelo Original"],
            "autor": "Test Autor Original",
            "descricao": "Test Descricao Original",
            "icon": "Test Icon Original",
            "instrucoes": "Test Instrucoes Original",
            "categoria": {"nome": "Test Categoria", "descricao": "Test Descricao"},
        }

        mock_atualizar_agente.return_value = False

        id_agente = "507f1f77bcf86cd799439011"
        login = "user123"

        agente_atualizado = Agente(
            label="Test Atualizado",
            value="Test Value Atualizado",
            quebra_gelo=["Test Quebra Gelo Atualizado"],
            descricao="Test Descricao Atualizado",
            icon="Test Icon Atualizado",
            instrucoes="Test Instrucoes Atualizado",
            categoria=Categoria(nome="Test Categoria", descricao="Nova Descricao"),
        )

        with self.assertRaises(Exception) as context:
            await atualizar_agente(id_agente, agente_atualizado, login)

        self.assertIn(
            f"Não foi possível atualizar o agente com ID '{id_agente}' ou você não tem permissão para esta operação",
            str(context.exception),
        )

        mock_obter_agente_por_id.assert_called_once_with(id_agente)
        mock_atualizar_agente.assert_called_once_with(
            id_agente=id_agente, agente=agente_atualizado, login=login
        )

    @patch("src.service.store_service.AgenteMongo.obter_agente_por_id")
    async def test_atualizar_agente_nao_encontrado(self, mock_obter_agente_por_id):
        mock_obter_agente_por_id.return_value = None

        id_agente = "507f1f77bcf86cd799439011"
        login = "user123"

        agente_atualizado = Agente(
            label="Test Atualizado",
            value="Test Value Atualizado",
            quebra_gelo=["Test Quebra Gelo Atualizado"],
            descricao="Test Descricao Atualizado",
            icon="Test Icon Atualizado",
            instrucoes="Test Instrucoes Atualizado",
            categoria=Categoria(nome="Test Categoria", descricao="Nova Descricao"),
        )

        with self.assertRaises(Exception) as context:
            await atualizar_agente(id_agente, agente_atualizado, login)

        self.assertIn(
            f"Agente não encontrado com ID '{id_agente}'", str(context.exception)
        )
        mock_obter_agente_por_id.assert_called_once_with(id_agente)

    async def test_atualizar_agente_usuario_nao_identificado(self):
        id_agente = "507f1f77bcf86cd799439011"
        login = None

        agente_atualizado = Agente(
            label="Test Atualizado",
            value="Test Value Atualizado",
            quebra_gelo=["Test Quebra Gelo Atualizado"],
            descricao="Test Descricao Atualizado",
            icon="Test Icon Atualizado",
            instrucoes="Test Instrucoes Atualizado",
            categoria=Categoria(nome="Test Categoria", descricao="Nova Descricao"),
        )

        with self.assertRaises(Exception) as context:
            await atualizar_agente(id_agente, agente_atualizado, login)

        self.assertIn("Usuário não identificado", str(context.exception))


if __name__ == "__main__":
    unittest.main()
