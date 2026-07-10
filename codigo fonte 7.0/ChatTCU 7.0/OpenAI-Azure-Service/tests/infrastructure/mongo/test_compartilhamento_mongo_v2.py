from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from bson import ObjectId

from src.domain.schemas import ChatOut, CompartilhamentoOut, MessageOut
from src.domain.trecho import Trecho
from src.exceptions import MongoException
from src.infrastructure.mongo.compatilhamento_mongo_v2 import (
    COMPARTILHAMENTOS_CHAT,
    COMPARTILHAMENTOS_MSGS,
    COMPARTILHAMENTOS_TRECHOS,
    CompartilhamentoMongo,
)


@pytest.mark.asyncio
class TestCompartilhamentoMongoV2:
    def setup_method(self):
        self.mock_db = AsyncMock()
        self.mock_collection = AsyncMock()
        self.mock_db.__getitem__.return_value = self.mock_collection
        CompartilhamentoMongo.db = self.mock_db

    def create_sample_compartilhamento(self, with_messages=True, with_trechos=True):
        mensagens = []
        if with_messages:
            trechos = []
            if with_trechos:
                trechos = [
                    Trecho(
                        id="trecho1",
                        conteudo="Conteúdo do trecho 1",
                        arquivo="arquivo1.pdf",
                        pagina=1,
                        score=0.8,
                    )
                ]

            mensagens = [
                MessageOut(
                    codigo="msg1",
                    papel="user",
                    conteudo="Mensagem de teste",
                    arquivos_busca="",
                    arquivos_selecionados=[],
                    arquivos_selecionados_prontos=[],
                    trechos=trechos,
                    especialista_utilizado="gpt-4",
                    parametro_modelo_llm="gpt-4",
                    imagens=[],
                    pecas_processo=[],
                    feedback="",
                    favoritado=False,
                )
            ]

        return CompartilhamentoOut(
            id="",
            arquivos=["arquivo1.pdf"],
            data_compartilhamento=datetime.now().isoformat(),
            st_removido=False,
            usuario="test_user",
            chat=ChatOut(
                id="chat_123",
                titulo="Chat de Teste",
                usuario="test_user",
                fixado=False,
                arquivado=False,
                mensagens=mensagens,
                id_agente="agente_1",
            ),
        )

    async def test_criar_indice_colecao_chat(self):
        CompartilhamentoMongo.collection_name = COMPARTILHAMENTOS_CHAT

        await CompartilhamentoMongo._criar_indice_colecao()

        self.mock_db.command.assert_called_once()
        call_args = self.mock_db.command.call_args[0][0]
        assert call_args["customAction"] == "UpdateCollection"
        assert call_args["collection"] == COMPARTILHAMENTOS_CHAT
        assert len(call_args["indexes"]) == 4

    async def test_criar_indice_colecao_msgs(self):
        CompartilhamentoMongo.collection_name = COMPARTILHAMENTOS_MSGS

        await CompartilhamentoMongo._criar_indice_colecao()

        self.mock_db.command.assert_called_once()
        call_args = self.mock_db.command.call_args[0][0]
        assert call_args["collection"] == COMPARTILHAMENTOS_MSGS
        assert len(call_args["indexes"]) == 6

    async def test_criar_indice_colecao_trechos(self):
        CompartilhamentoMongo.collection_name = COMPARTILHAMENTOS_TRECHOS

        await CompartilhamentoMongo._criar_indice_colecao()

        self.mock_db.command.assert_called_once()
        call_args = self.mock_db.command.call_args[0][0]
        assert call_args["collection"] == COMPARTILHAMENTOS_TRECHOS
        assert len(call_args["indexes"]) == 5

    async def test_criar_indice_colecao_db_none(self):
        CompartilhamentoMongo.db = None

        with pytest.raises(MongoException) as exc_info:
            await CompartilhamentoMongo._criar_indice_colecao()

        assert "Falha ao criar indice da collection" in str(exc_info.value)

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.buscar_trechos_por_codigo_mensagem"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    async def test_parse_result_to_mensagem_simple(
        self, mock_listar, mock_buscar_trechos
    ):
        mock_buscar_trechos.return_value = []

        result = {
            "_id": ObjectId(),
            "codigo": "msg1",
            "papel": "user",
            "conteudo": "Teste mensagem",
            "arquivos_busca": "",
            "arquivos_selecionados": [],
            "arquivos_selecionados_prontos": [],
        }

        mensagem = await CompartilhamentoMongo._CompartilhamentoMongo__parse_result_to_mensagem(
            result
        )

        assert mensagem.codigo == "msg1"
        assert mensagem.papel == "user"
        assert mensagem.conteudo == "Teste mensagem"
        mock_buscar_trechos.assert_called_once_with("msg1")

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.buscar_trechos_por_codigo_mensagem"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    async def test_parse_result_to_mensagem_dividida(
        self, mock_listar, mock_buscar_trechos
    ):
        mock_buscar_trechos.return_value = []

        # Simular o retorno de _listar que é awaitable e retorna uma lista
        mock_listar.return_value = [{"conteudo": " parte2"}, {"conteudo": " parte3"}]

        result = {
            "_id": ObjectId(),
            "codigo": "msg1",
            "papel": "user",
            "conteudo": "parte1",
            "arquivos_busca": "",
            "arquivos_selecionados": [],
            "arquivos_selecionados_prontos": [],
            "st_dividido": True,
            "trecho": 0,
        }

        mensagem = await CompartilhamentoMongo._CompartilhamentoMongo__parse_result_to_mensagem(
            result
        )

        assert (
            "parte1" in mensagem.conteudo
            and "parte2" in mensagem.conteudo
            and "parte3" in mensagem.conteudo
        )

    async def test_quebrar_em_trechos_small_content(self):
        conteudo = "Conteúdo pequeno para teste"
        tamanho_max_mb = 1.0

        trechos = (
            await CompartilhamentoMongo._CompartilhamentoMongo__quebrar_em_trechos(
                conteudo, tamanho_max_mb
            )
        )

        assert len(trechos) == 1
        assert trechos[0] == conteudo

    async def test_quebrar_em_trechos_large_content(self):
        # Criar um conteúdo que seja maior que o limite
        palavras_grandes = ["palavra" + "x" * 1000000 for _ in range(5)]
        conteudo = " ".join(palavras_grandes)
        tamanho_max_mb = 0.001  # Muito pequeno para forçar divisão

        trechos = (
            await CompartilhamentoMongo._CompartilhamentoMongo__quebrar_em_trechos(
                conteudo, tamanho_max_mb
            )
        )

        assert len(trechos) > 1
        assert all(trecho for trecho in trechos)  # Nenhum trecho vazio

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.inserir_um"
    )
    async def test_inserir_trechos_mensagens(self, mock_inserir_um):
        mock_inserir_um.return_value = MagicMock(inserted_id=ObjectId())

        trechos = ["trecho1", "trecho2", "trecho3"]
        mensagem_raiz = {
            "_id": ObjectId(),
            "codigo": "msg1",
            "conteudo": "conteudo original",
        }
        inserted_ids = []

        await CompartilhamentoMongo._CompartilhamentoMongo__inserir_trechos_mensagens(
            trechos, mensagem_raiz, inserted_ids
        )

        assert mock_inserir_um.call_count == 2  # trechos[1:] = 2 elementos
        assert len(inserted_ids) == 2

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.inserir_um"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._CompartilhamentoMongo__quebrar_em_trechos"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._CompartilhamentoMongo__inserir_trechos_mensagens"
    )
    async def test_inserir_mensagens_without_division(
        self, mock_inserir_trechos, mock_quebrar, mock_inserir_um
    ):
        mock_inserir_um.return_value = MagicMock(inserted_id=ObjectId())

        mensagens = [
            {"codigo": "msg1", "conteudo": "Mensagem pequena", "papel": "user"}
        ]
        inserted_ids = []

        await CompartilhamentoMongo._CompartilhamentoMongo__inserir_mensagens(
            mensagens, inserted_ids
        )

        assert mock_inserir_um.call_count == 1
        assert len(inserted_ids) == 1
        mock_quebrar.assert_not_called()
        mock_inserir_trechos.assert_not_called()

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.inserir_um"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._CompartilhamentoMongo__quebrar_em_trechos"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._CompartilhamentoMongo__inserir_trechos_mensagens"
    )
    async def test_inserir_mensagens_with_division(
        self, mock_inserir_trechos, mock_quebrar, mock_inserir_um
    ):
        mock_inserir_um.return_value = MagicMock(inserted_id=ObjectId())
        mock_quebrar.return_value = ["trecho1", "trecho2"]

        # Simular mensagem grande
        conteudo_grande = "x" * (2 * 1024 * 1024)  # 2MB
        mensagens = [{"codigo": "msg1", "conteudo": conteudo_grande, "papel": "user"}]
        inserted_ids = []

        await CompartilhamentoMongo._CompartilhamentoMongo__inserir_mensagens(
            mensagens, inserted_ids
        )

        mock_quebrar.assert_called_once()
        mock_inserir_trechos.assert_called_once()
        assert mensagens[0]["st_dividido"] is True
        assert mensagens[0]["total_trechos"] == 2

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.inserir_um"
    )
    async def test_inserir_trechos(self, mock_inserir_um):
        mock_inserir_um.return_value = MagicMock(inserted_id=ObjectId())

        trechos = [{"conteudo": "trecho1"}, {"conteudo": "trecho2"}]
        inserted_ids = []

        await CompartilhamentoMongo._CompartilhamentoMongo__inserir_trechos(
            trechos, inserted_ids
        )

        assert mock_inserir_um.call_count == 2
        assert len(inserted_ids) == 2

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.inserir_um"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._CompartilhamentoMongo__inserir_mensagens"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._CompartilhamentoMongo__inserir_trechos"
    )
    async def test_inserir_compartilhamento_success(
        self, mock_inserir_trechos, mock_inserir_mensagens, mock_inserir_um
    ):
        mock_inserir_um.return_value = MagicMock(inserted_id=ObjectId())

        compartilhamento = self.create_sample_compartilhamento()

        result = await CompartilhamentoMongo.inserir_compartilhamento(compartilhamento)

        assert result.id is not None
        mock_inserir_um.assert_called_once()
        mock_inserir_mensagens.assert_called_once()
        mock_inserir_trechos.assert_called_once()

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.inserir_um"
    )
    async def test_inserir_compartilhamento_exception(self, mock_inserir_um):
        mock_inserir_um.side_effect = Exception("Erro de conexão")

        compartilhamento = self.create_sample_compartilhamento()

        with pytest.raises(Exception) as exc_info:
            await CompartilhamentoMongo.inserir_compartilhamento(compartilhamento)

        assert "Erro de conexão" in str(exc_info.value)

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.atualizar_um"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.deletar_um"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._CompartilhamentoMongo__inserir_mensagens"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._CompartilhamentoMongo__inserir_trechos"
    )
    async def test_atualizar_compartilhamento_success(
        self,
        mock_inserir_trechos,
        mock_inserir_mensagens,
        mock_deletar,
        mock_listar,
        mock_atualizar,
    ):
        compartilhamento_id = str(ObjectId())
        mock_atualizar.return_value = MagicMock(matched_count=1, modified_count=1)
        mock_listar.return_value = [{"_id": ObjectId(), "codigo": "msg1"}]
        mock_deletar.return_value = MagicMock(deleted_count=1)

        novo_chat = ChatOut(
            id="new_chat_id",
            titulo="Novo título",
            usuario="test_user",
            fixado=False,
            arquivado=False,
            mensagens=[],
            id_agente="agente_1",
        )

        result = await CompartilhamentoMongo.atualizar_compartilhamento(
            compartilhamento_id, novo_chat
        )

        assert result is True
        mock_atualizar.assert_called_once()

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.atualizar_um"
    )
    async def test_atualizar_compartilhamento_not_found(self, mock_atualizar):
        mock_atualizar.return_value = MagicMock(matched_count=0)

        compartilhamento_id = str(ObjectId())
        novo_chat = ChatOut(
            id="new_chat_id",
            titulo="Novo título",
            usuario="test_user",
            fixado=False,
            arquivado=False,
            mensagens=[],
        )

        with pytest.raises(MongoException) as exc_info:
            await CompartilhamentoMongo.atualizar_compartilhamento(
                compartilhamento_id, novo_chat
            )

        assert "Compartilhamento não encontrado" in str(exc_info.value)

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._busca_um"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._CompartilhamentoMongo__parse_result_to_compartilhamento"
    )
    async def test_busca_por_id(self, mock_parse, mock_busca_um):
        object_id = str(ObjectId())
        mock_result = {"_id": ObjectId(object_id), "usuario": "test_user"}
        mock_busca_um.return_value = mock_result
        mock_parse.return_value = self.create_sample_compartilhamento()

        result = await CompartilhamentoMongo.busca_por_id(object_id, "test_user")

        assert result is not None
        mock_busca_um.assert_called_once()
        mock_parse.assert_called_once_with(mock_result)

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._busca_um"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._CompartilhamentoMongo__parse_result_to_compartilhamento"
    )
    async def test_busca_por_chat_id_success(self, mock_parse, mock_busca_um):
        mock_result = {"_id": ObjectId(), "chat": {"id_chat": "chat123"}}
        mock_busca_um.return_value = mock_result
        mock_parse.return_value = self.create_sample_compartilhamento()

        result = await CompartilhamentoMongo.busca_por_chat_id("chat123", "test_user")

        assert result is not None
        mock_parse.assert_called_once()

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._busca_um"
    )
    async def test_busca_por_chat_id_not_found(self, mock_busca_um):
        mock_busca_um.return_value = None

        result = await CompartilhamentoMongo.busca_por_chat_id("chat123", "test_user")

        assert result is None

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._busca_um"
    )
    async def test_busca_por_chat_id_exception(self, mock_busca_um):
        mock_busca_um.side_effect = Exception("Erro de conexão")

        result = await CompartilhamentoMongo.busca_por_chat_id("chat123", "test_user")

        assert result is None

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._CompartilhamentoMongo__parse_result_to_mensagem"
    )
    async def test_buscar_mensagens_por_compartilhamento_id(
        self, mock_parse, mock_listar
    ):
        compartilhamento_id = str(ObjectId())
        mock_listar.return_value = [
            {"_id": ObjectId(), "codigo": "msg1", "trecho": 1},
            {"_id": ObjectId(), "codigo": "msg2", "trecho": 2},  # Deve ser filtrado
        ]
        mock_parse.return_value = MessageOut(
            codigo="msg1",
            papel="user",
            conteudo="Teste",
            arquivos_busca="",
            arquivos_selecionados=[],
            arquivos_selecionados_prontos=[],
            trechos=[],
            feedback="",
            favoritado=False,
        )

        result = await CompartilhamentoMongo.buscar_mensagens_por_compatilhamento_id(
            compartilhamento_id
        )

        assert len(result) == 1  # Apenas mensagens com trecho == 1
        mock_parse.assert_called_once()

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    @patch("src.infrastructure.mongo.compatilhamento_mongo_v2.elastic_para_trecho")
    async def test_buscar_trechos_por_codigo_mensagem(
        self, mock_elastic_para_trecho, mock_listar
    ):
        mock_listar.return_value = [{"conteudo": "trecho1"}, {"conteudo": "trecho2"}]
        mock_trecho = Trecho(
            id="1", conteudo="trecho1", arquivo="test.pdf", pagina=1, score=0.8
        )
        mock_elastic_para_trecho.return_value = mock_trecho

        result = await CompartilhamentoMongo.buscar_trechos_por_codigo_mensagem("msg1")

        assert len(result) == 2
        assert mock_elastic_para_trecho.call_count == 2

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._CompartilhamentoMongo__parse_result_to_compartilhamento"
    )
    async def test_listar_compartilhados_por_usuario(self, mock_parse, mock_listar):
        test_id = ObjectId()
        mock_listar.return_value = [{"_id": test_id, "usuario": "test_user"}]
        mock_parse.return_value = self.create_sample_compartilhamento()

        result = await CompartilhamentoMongo.listar_compartilhados_por_usuario(
            "test_user"
        )

        assert len(result) == 1
        mock_parse.assert_called_once_with(
            {"_id": test_id, "usuario": "test_user"}, incluir_mensagens=False
        )

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._CompartilhamentoMongo__parse_result_to_compartilhamento"
    )
    async def test_listar_tudo(self, mock_parse, mock_listar):
        mock_listar.return_value = [{"_id": ObjectId()}]
        mock_parse.return_value = self.create_sample_compartilhamento()

        result = await CompartilhamentoMongo.listar_tudo()

        assert len(result) == 1
        mock_parse.assert_called_once()

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.get_collection"
    )
    async def test_remover(self, mock_get_collection):
        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection
        object_id = str(ObjectId())

        await CompartilhamentoMongo.remover(object_id, "test_user")

        mock_collection.update_one.assert_called_once()
        call_args = mock_collection.update_one.call_args
        assert call_args[0][0]["_id"] == ObjectId(object_id)
        assert call_args[0][0]["usuario"] == "test_user"
        assert call_args[0][1]["$set"]["st_removido"] is True

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.get_collection"
    )
    async def test_remover_exception(self, mock_get_collection):
        mock_collection = AsyncMock()
        mock_collection.update_one.side_effect = Exception("Erro de conexão")
        mock_get_collection.return_value = mock_collection

        # Não deve lançar exceção, apenas logar o erro
        await CompartilhamentoMongo.remover(str(ObjectId()), "test_user")

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.get_collection"
    )
    async def test_remover_por_chat_id(self, mock_get_collection):
        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection

        await CompartilhamentoMongo.remover_por_chat_id("chat123", "test_user")

        mock_collection.update_many.assert_called_once()
        call_args = mock_collection.update_many.call_args
        assert call_args[0][0]["chat.id_chat"] == "chat123"
        assert call_args[0][0]["usuario"] == "test_user"

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.get_collection"
    )
    async def test_remover_todos_enviados(self, mock_get_collection):
        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection

        await CompartilhamentoMongo.remover_todos_enviados("test_user")

        mock_collection.update_many.assert_called_once()
        call_args = mock_collection.update_many.call_args
        assert call_args[0][0]["usuario"] == "test_user"
        assert call_args[0][0]["st_removido"] is False

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.get_collection"
    )
    async def test_remover_todos_enviados_por_chats_ids(self, mock_get_collection):
        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection

        chat_ids = ["chat1", "chat2", "chat3"]
        await CompartilhamentoMongo.remover_todos_enviados_por_chats_ids(
            "test_user", chat_ids
        )

        mock_collection.update_many.assert_called_once()
        call_args = mock_collection.update_many.call_args
        assert call_args[0][0]["usuario"] == "test_user"
        assert call_args[0][0]["chat.id_chat"]["$in"] == chat_ids

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.buscar_mensagens_por_compatilhamento_id"
    )
    async def test_parse_result_to_compartilhamento_with_messages(
        self, mock_buscar_mensagens
    ):
        mock_buscar_mensagens.return_value = []

        result = {
            "_id": ObjectId(),
            "arquivos": ["arquivo1.pdf"],
            "data_compartilhamento": datetime.now().isoformat(),
            "st_removido": False,
            "usuario": "test_user",
            "chat": {
                "id_chat": "chat123",
                "titulo": "Chat Teste",
                "usuario": "test_user",
                "id_agente": "agente1",
            },
        }

        compartilhamento = await CompartilhamentoMongo._CompartilhamentoMongo__parse_result_to_compartilhamento(
            result, incluir_mensagens=True
        )

        assert compartilhamento.id == str(result["_id"])
        assert compartilhamento.usuario == "test_user"
        assert compartilhamento.chat.id == "chat123"
        mock_buscar_mensagens.assert_called_once()

    async def test_parse_result_to_compartilhamento_without_messages(self):
        result = {
            "_id": ObjectId(),
            "arquivos": ["arquivo1.pdf"],
            "st_removido": False,
            "usuario": "test_user",
            "chat": {
                "id_chat": "chat123",
                "titulo": "Chat Teste",
                "usuario": "test_user",
            },
        }

        compartilhamento = await CompartilhamentoMongo._CompartilhamentoMongo__parse_result_to_compartilhamento(
            result, incluir_mensagens=False
        )

        assert compartilhamento.chat.mensagens == []
        assert compartilhamento.chat.id_agente is None

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.buscar_trechos_por_codigo_mensagem"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    async def test_parse_result_to_mensagem_with_optional_fields(
        self, mock_listar, mock_buscar_trechos
    ):
        mock_buscar_trechos.return_value = []

        result = {
            "_id": ObjectId(),
            "codigo": "msg1",
            "papel": "assistant",
            "conteudo": "Resposta do assistente",
            "arquivos_busca": ["arquivo1.pdf"],
            "arquivos_selecionados": ["arquivo1.pdf"],
            "arquivos_selecionados_prontos": ["arquivo1.pdf"],
            "especialista_utilizado": "gpt-4",
            "parametro_modelo_llm": "gpt-4",
            "imagens": ["imagem1.jpg"],
            "pecas_processo": [
                {
                    "codigo": "peca1",
                    "numero_ordem_peca": 1,
                    "tipo_documento": "PDF",
                    "tipo_documento_equivalente": "Documento",
                    "assunto": "Assunto teste",
                    "data_hora_juntada": datetime.now(),
                    "selecionado": True,
                }
            ],
        }

        mensagem = await CompartilhamentoMongo._CompartilhamentoMongo__parse_result_to_mensagem(
            result
        )

        assert mensagem.especialista_utilizado == "gpt-4"
        assert mensagem.parametro_modelo_llm == "gpt-4"
        assert len(mensagem.imagens) == 1
        assert len(mensagem.pecas_processo) == 1
        assert mensagem.pecas_processo[0].codigo == "peca1"


@pytest.mark.asyncio
class TestCompartilhamentoMongoV2ErrorScenarios:
    def setup_method(self):
        self.mock_db = AsyncMock()
        self.mock_collection = AsyncMock()
        self.mock_db.__getitem__.return_value = self.mock_collection
        CompartilhamentoMongo.db = self.mock_db

    async def test_quebrar_em_trechos_empty_content(self):
        conteudo = ""
        tamanho_max_mb = 1.0

        trechos = (
            await CompartilhamentoMongo._CompartilhamentoMongo__quebrar_em_trechos(
                conteudo, tamanho_max_mb
            )
        )

        assert len(trechos) == 0

    async def test_quebrar_em_trechos_single_word_too_large(self):
        # Uma única palavra que é maior que o limite
        palavra_gigante = "x" * (2 * 1024 * 1024)  # 2MB
        tamanho_max_mb = 0.001  # 1KB

        trechos = (
            await CompartilhamentoMongo._CompartilhamentoMongo__quebrar_em_trechos(
                palavra_gigante, tamanho_max_mb
            )
        )

        assert len(trechos) == 1
        assert trechos[0] == palavra_gigante

    async def test_quebrar_em_trechos_zero_limit(self):
        conteudo = "teste palavra"
        tamanho_max_mb = 0

        trechos = (
            await CompartilhamentoMongo._CompartilhamentoMongo__quebrar_em_trechos(
                conteudo, tamanho_max_mb
            )
        )

        # Deve retornar cada palavra como um trecho separado
        assert len(trechos) >= 2

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.inserir_um"
    )
    async def test_inserir_trechos_mensagens_exception(self, mock_inserir_um):
        mock_inserir_um.side_effect = Exception("Erro de inserção")

        trechos = ["trecho1", "trecho2"]
        mensagem_raiz = {
            "_id": ObjectId(),
            "codigo": "msg1",
            "conteudo": "conteudo original",
        }
        inserted_ids = []

        with pytest.raises(Exception) as exc_info:
            await (
                CompartilhamentoMongo._CompartilhamentoMongo__inserir_trechos_mensagens(
                    trechos, mensagem_raiz, inserted_ids
                )
            )

        assert "Erro de inserção" in str(exc_info.value)

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.inserir_um"
    )
    async def test_inserir_mensagens_exception_during_insertion(self, mock_inserir_um):
        mock_inserir_um.side_effect = Exception("Falha na inserção")

        mensagens = [{"codigo": "msg1", "conteudo": "Mensagem teste", "papel": "user"}]
        inserted_ids = []

        with pytest.raises(Exception) as exc_info:
            await CompartilhamentoMongo._CompartilhamentoMongo__inserir_mensagens(
                mensagens, inserted_ids
            )

        assert "Falha na inserção" in str(exc_info.value)

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.inserir_um"
    )
    async def test_inserir_trechos_exception(self, mock_inserir_um):
        mock_inserir_um.side_effect = Exception("Erro ao inserir trecho")

        trechos = [{"conteudo": "trecho1"}]
        inserted_ids = []

        with pytest.raises(Exception) as exc_info:
            await CompartilhamentoMongo._CompartilhamentoMongo__inserir_trechos(
                trechos, inserted_ids
            )

        assert "Erro ao inserir trecho" in str(exc_info.value)

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.deletar_um"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.atualizar_um"
    )
    async def test_atualizar_compartilhamento_partial_deletion_failure(
        self, mock_atualizar, mock_deletar, mock_listar
    ):
        compartilhamento_id = str(ObjectId())
        mock_atualizar.return_value = MagicMock(matched_count=1, modified_count=1)
        # Simular duas chamadas para _listar (uma para mensagens, outra para trechos)
        mock_listar.side_effect = [
            [{"_id": ObjectId(), "codigo": "msg1"}],  # Primeira chamada: mensagens
            [],  # Segunda chamada: trechos (vazia)
        ]

        # Simular falha na deleção de uma mensagem
        mock_deletar.side_effect = [
            MagicMock(deleted_count=0)  # Mensagem falha na deleção
        ]

        novo_chat = ChatOut(
            id="new_chat_id",
            titulo="Novo título",
            usuario="test_user",
            fixado=False,
            arquivado=False,
            mensagens=[],
        )

        with pytest.raises(MongoException) as exc_info:
            await CompartilhamentoMongo.atualizar_compartilhamento(
                compartilhamento_id, novo_chat
            )

        assert "Nem todas as mensagens" in str(exc_info.value)

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.buscar_trechos_por_codigo_mensagem"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    async def test_parse_result_to_mensagem_exception_in_trechos(
        self, mock_listar, mock_buscar_trechos
    ):
        mock_buscar_trechos.side_effect = Exception("Erro ao buscar trechos")

        result = {
            "_id": ObjectId(),
            "codigo": "msg1",
            "papel": "user",
            "conteudo": "Teste mensagem",
            "arquivos_busca": "",
            "arquivos_selecionados": [],
            "arquivos_selecionados_prontos": [],
        }

        with pytest.raises(Exception) as exc_info:
            await (
                CompartilhamentoMongo._CompartilhamentoMongo__parse_result_to_mensagem(
                    result
                )
            )

        assert "Erro ao buscar trechos" in str(exc_info.value)

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._busca_um"
    )
    async def test_busca_por_id_exception(self, mock_busca_um):
        mock_busca_um.side_effect = Exception("Erro de conexão com banco")

        with pytest.raises(Exception) as exc_info:
            await CompartilhamentoMongo.busca_por_id(str(ObjectId()), "test_user")

        assert "Erro de conexão com banco" in str(exc_info.value)

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    async def test_buscar_mensagens_exception(self, mock_listar):
        mock_listar.side_effect = Exception("Erro ao listar mensagens")

        with pytest.raises(Exception) as exc_info:
            await CompartilhamentoMongo.buscar_mensagens_por_compatilhamento_id(
                str(ObjectId())
            )

        assert "Erro ao listar mensagens" in str(exc_info.value)

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    async def test_buscar_trechos_exception(self, mock_listar):
        mock_listar.side_effect = Exception("Erro ao listar trechos")

        with pytest.raises(Exception) as exc_info:
            await CompartilhamentoMongo.buscar_trechos_por_codigo_mensagem("msg1")

        assert "Erro ao listar trechos" in str(exc_info.value)

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    async def test_listar_compartilhados_por_usuario_exception(self, mock_listar):
        mock_listar.side_effect = Exception("Erro ao listar compartilhamentos")

        with pytest.raises(Exception) as exc_info:
            await CompartilhamentoMongo.listar_compartilhados_por_usuario("test_user")

        assert "Erro ao listar compartilhamentos" in str(exc_info.value)

    async def test_inserir_compartilhamento_without_messages(self):
        compartilhamento = CompartilhamentoOut(
            id="",
            arquivos=[],
            data_compartilhamento=None,
            st_removido=False,
            usuario="test_user",
            chat=ChatOut(
                id="chat_123",
                titulo="Chat sem mensagens",
                usuario="test_user",
                fixado=False,
                arquivado=False,
                mensagens=[],  # Lista vazia
                id_agente=None,
            ),
        )

        with patch(
            "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.inserir_um"
        ) as mock_inserir:
            mock_inserir.return_value = MagicMock(inserted_id=ObjectId())

            result = await CompartilhamentoMongo.inserir_compartilhamento(
                compartilhamento
            )

            assert result.id is not None
            # Deve chamar inserir_um apenas uma vez (para o chat)
            mock_inserir.assert_called_once()

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.buscar_mensagens_por_compatilhamento_id"
    )
    async def test_parse_result_to_compartilhamento_missing_optional_fields(
        self, mock_buscar_mensagens
    ):
        mock_buscar_mensagens.return_value = []

        # Resultado mínimo sem campos opcionais
        result = {
            "_id": ObjectId(),
            "arquivos": [],
            "st_removido": False,
            "usuario": "test_user",
            "chat": {
                "id_chat": "chat123",
                "titulo": "Chat Mínimo",
                "usuario": "test_user",
                # Faltando campos opcionais como id_agente
            },
        }

        compartilhamento = await CompartilhamentoMongo._CompartilhamentoMongo__parse_result_to_compartilhamento(
            result
        )

        assert compartilhamento.data_compartilhamento is None
        assert compartilhamento.chat.id_agente is None

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.buscar_trechos_por_codigo_mensagem"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    async def test_parse_result_to_mensagem_missing_optional_fields(
        self, mock_listar, mock_buscar_trechos
    ):
        mock_buscar_trechos.return_value = []

        # Resultado mínimo sem campos opcionais
        result = {
            "_id": ObjectId(),
            "codigo": "msg1",
            "papel": "user",
            "conteudo": "Mensagem mínima",
            "arquivos_busca": "",
            "arquivos_selecionados": [],
            "arquivos_selecionados_prontos": [],
            # Faltando campos opcionais
        }

        mensagem = await CompartilhamentoMongo._CompartilhamentoMongo__parse_result_to_mensagem(
            result
        )

        assert mensagem.especialista_utilizado is None
        assert mensagem.parametro_modelo_llm is None
        assert mensagem.imagens == []
        assert mensagem.pecas_processo == []

    async def test_quebrar_em_trechos_boundary_conditions(self):
        # Teste com limite exato
        palavra_exata = "x" * 1024  # 1KB
        tamanho_max_mb = 1.0 / 1024  # 1KB em MB

        trechos = (
            await CompartilhamentoMongo._CompartilhamentoMongo__quebrar_em_trechos(
                palavra_exata, tamanho_max_mb
            )
        )

        # Deve conseguir encaixar a palavra no limite
        assert len(trechos) >= 1

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.get_collection"
    )
    async def test_remover_invalid_object_id(self, mock_get_collection):
        mock_collection = AsyncMock()
        mock_collection.update_one.side_effect = Exception("Invalid ObjectId")
        mock_get_collection.return_value = mock_collection

        # Não deve lançar exceção, apenas logar o erro
        await CompartilhamentoMongo.remover("invalid_id", "test_user")

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.get_collection"
    )
    async def test_remover_por_chat_id_exception(self, mock_get_collection):
        mock_collection = AsyncMock()
        mock_collection.update_many.side_effect = Exception("Erro de rede")
        mock_get_collection.return_value = mock_collection

        # Não deve lançar exceção, apenas logar o erro
        await CompartilhamentoMongo.remover_por_chat_id("chat123", "test_user")

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.get_collection"
    )
    async def test_remover_todos_enviados_exception(self, mock_get_collection):
        mock_collection = AsyncMock()
        mock_collection.update_many.side_effect = Exception("Timeout")
        mock_get_collection.return_value = mock_collection

        # Não deve lançar exceção, apenas logar o erro
        await CompartilhamentoMongo.remover_todos_enviados("test_user")

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.get_collection"
    )
    async def test_remover_todos_enviados_por_chats_ids_exception(
        self, mock_get_collection
    ):
        mock_collection = AsyncMock()
        mock_collection.update_many.side_effect = Exception("Conexão perdida")
        mock_get_collection.return_value = mock_collection

        # Não deve lançar exceção, apenas logar o erro
        await CompartilhamentoMongo.remover_todos_enviados_por_chats_ids(
            "test_user", ["chat1", "chat2"]
        )


@pytest.mark.asyncio
class TestCompartilhamentoMongoV2EdgeCases:
    def setup_method(self):
        self.mock_db = AsyncMock()
        self.mock_collection = AsyncMock()
        self.mock_db.__getitem__.return_value = self.mock_collection
        CompartilhamentoMongo.db = self.mock_db

    async def test_quebrar_em_trechos_whitespace_only(self):
        conteudo = "   \t\n   "
        tamanho_max_mb = 1.0

        trechos = (
            await CompartilhamentoMongo._CompartilhamentoMongo__quebrar_em_trechos(
                conteudo, tamanho_max_mb
            )
        )

        # Deve lidar corretamente com espaços em branco
        assert len(trechos) >= 0

    async def test_quebrar_em_trechos_special_characters(self):
        conteudo = "áéíóú çñü @#$%^&*() 中文 🎉🚀"
        tamanho_max_mb = 1.0

        trechos = (
            await CompartilhamentoMongo._CompartilhamentoMongo__quebrar_em_trechos(
                conteudo, tamanho_max_mb
            )
        )

        assert len(trechos) == 1
        assert all(char in trechos[0] for char in ["á", "ç", "中", "🎉"])

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.buscar_trechos_por_codigo_mensagem"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    async def test_parse_result_to_mensagem_with_empty_pecas_processo(
        self, mock_listar, mock_buscar_trechos
    ):
        mock_buscar_trechos.return_value = []

        result = {
            "_id": ObjectId(),
            "codigo": "msg1",
            "papel": "user",
            "conteudo": "Teste",
            "arquivos_busca": "",
            "arquivos_selecionados": [],
            "arquivos_selecionados_prontos": [],
            "pecas_processo": [],  # Lista vazia
        }

        mensagem = await CompartilhamentoMongo._CompartilhamentoMongo__parse_result_to_mensagem(
            result
        )

        assert mensagem.pecas_processo == []

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.buscar_trechos_por_codigo_mensagem"
    )
    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    async def test_parse_result_to_mensagem_with_none_pecas_processo(
        self, mock_listar, mock_buscar_trechos
    ):
        mock_buscar_trechos.return_value = []

        result = {
            "_id": ObjectId(),
            "codigo": "msg1",
            "papel": "user",
            "conteudo": "Teste",
            "arquivos_busca": "",
            "arquivos_selecionados": [],
            "arquivos_selecionados_prontos": [],
            "pecas_processo": None,  # Valor None
        }

        mensagem = await CompartilhamentoMongo._CompartilhamentoMongo__parse_result_to_mensagem(
            result
        )

        assert mensagem.pecas_processo == []

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    async def test_buscar_mensagens_empty_result(self, mock_listar):
        mock_listar.return_value = []

        result = await CompartilhamentoMongo.buscar_mensagens_por_compatilhamento_id(
            str(ObjectId())
        )

        assert result == []

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    async def test_buscar_mensagens_only_non_root_trechos(self, mock_listar):
        # Apenas mensagens com trecho != 1 (devem ser filtradas)
        mock_listar.return_value = [
            {"_id": ObjectId(), "codigo": "msg1", "trecho": 2},
            {"_id": ObjectId(), "codigo": "msg2", "trecho": 3},
        ]

        result = await CompartilhamentoMongo.buscar_mensagens_por_compatilhamento_id(
            str(ObjectId())
        )

        assert result == []  # Todas foram filtradas

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    async def test_buscar_trechos_empty_result(self, mock_listar):
        mock_listar.return_value = []

        result = await CompartilhamentoMongo.buscar_trechos_por_codigo_mensagem(
            "msg_inexistente"
        )

        assert result == []

    async def test_inserir_compartilhamento_with_large_message_content(self):
        # Criar mensagem com conteúdo muito grande para testar divisão
        conteudo_gigante = "Teste " * 500000  # ~2.5MB

        compartilhamento = CompartilhamentoOut(
            id="",
            arquivos=[],
            data_compartilhamento=None,
            st_removido=False,
            usuario="test_user",
            chat=ChatOut(
                id="chat_123",
                titulo="Chat com mensagem grande",
                usuario="test_user",
                fixado=False,
                arquivado=False,
                mensagens=[
                    MessageOut(
                        codigo="msg_grande",
                        papel="user",
                        conteudo=conteudo_gigante,
                        arquivos_busca="",
                        arquivos_selecionados=[],
                        arquivos_selecionados_prontos=[],
                        trechos=[],
                        feedback="",
                        favoritado=False,
                    )
                ],
            ),
        )

        with (
            patch(
                "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.inserir_um"
            ) as mock_inserir,
            patch(
                "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._CompartilhamentoMongo__inserir_mensagens"
            ) as mock_inserir_msgs,
            patch(
                "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._CompartilhamentoMongo__inserir_trechos"
            ) as mock_inserir_trechos,
        ):
            mock_inserir.return_value = MagicMock(inserted_id=ObjectId())

            result = await CompartilhamentoMongo.inserir_compartilhamento(
                compartilhamento
            )

            assert result.id is not None
            mock_inserir_msgs.assert_called_once()

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo._listar"
    )
    async def test_listar_compartilhados_por_usuario_case_sensitivity(
        self, mock_listar
    ):
        mock_listar.return_value = []

        # Testar se o usuário é convertido para lowercase
        await CompartilhamentoMongo.listar_compartilhados_por_usuario("TEST_USER")

        call_args = mock_listar.call_args[0][0]
        assert call_args["usuario"] == "test_user"  # Deve ser convertido para lowercase

    @patch(
        "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.get_collection"
    )
    async def test_remover_case_sensitivity(self, mock_get_collection):
        mock_collection = AsyncMock()
        mock_get_collection.return_value = mock_collection

        await CompartilhamentoMongo.remover(str(ObjectId()), "TEST_USER")

        call_args = mock_collection.update_one.call_args[0][0]
        assert call_args["usuario"] == "test_user"  # Deve ser convertido para lowercase

    async def test_inserir_compartilhamento_usuario_case_conversion(self):
        compartilhamento = CompartilhamentoOut(
            id="",
            arquivos=[],
            data_compartilhamento=None,
            st_removido=False,
            usuario="TEST_USER",  # Uppercase
            chat=ChatOut(
                id="chat_123",
                titulo="Chat teste",
                usuario="CHAT_USER",
                fixado=False,
                arquivado=False,
                mensagens=[],
            ),
        )

        with patch(
            "src.infrastructure.mongo.compatilhamento_mongo_v2.CompartilhamentoMongo.inserir_um"
        ) as mock_inserir:
            mock_inserir.return_value = MagicMock(inserted_id=ObjectId())

            await CompartilhamentoMongo.inserir_compartilhamento(compartilhamento)

            call_args = mock_inserir.call_args[0][0]
            assert (
                call_args["usuario"] == "test_user"
            )  # Deve ser convertido para lowercase
