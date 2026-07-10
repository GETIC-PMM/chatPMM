"""
Testes para FeedbackMetadataMongo.

Este módulo testa todas as funcionalidades da classe FeedbackMetadataMongo,
incluindo criação de índices, CRUD de metadados de feedback, histórico e consultas.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.exceptions import MongoException
from src.infrastructure.mongo.feedback_metadata_mongo import FeedbackMetadataMongo


@pytest.mark.asyncio
async def test_criar_indice_colecao_sucesso():
    """
    Testa criação de índices com sucesso quando db não é None.
    """
    mock_db = AsyncMock()
    mock_collection = AsyncMock()
    mock_db.__getitem__.return_value = mock_collection
    mock_db.command = AsyncMock()

    with patch.object(FeedbackMetadataMongo, "db", mock_db):
        with patch.object(
            FeedbackMetadataMongo, "collection_name", "feedback_metadata"
        ):
            await FeedbackMetadataMongo._criar_indice_colecao()

            mock_db.command.assert_called_once()
            call_args = mock_db.command.call_args[0][0]
            assert call_args["customAction"] == "UpdateCollection"
            assert call_args["collection"] == "feedback_metadata"
            assert len(call_args["indexes"]) == 6


@pytest.mark.asyncio
async def test_criar_indice_colecao_db_none():
    """
    Testa que lança exceção quando db é None.
    """
    with patch.object(FeedbackMetadataMongo, "db", None):
        with patch.object(
            FeedbackMetadataMongo, "collection_name", "feedback_metadata"
        ):
            with pytest.raises(
                MongoException, match="Falha ao criar indice da collection"
            ):
                await FeedbackMetadataMongo._criar_indice_colecao()


@pytest.mark.asyncio
async def test_criar_indice_colecao_erro_comando():
    """
    Testa que lança exceção quando comando de criação de índice falha.
    """
    mock_db = AsyncMock()
    mock_db.command = AsyncMock(side_effect=Exception("Erro no comando"))

    with patch.object(FeedbackMetadataMongo, "db", mock_db):
        with patch.object(
            FeedbackMetadataMongo, "collection_name", "feedback_metadata"
        ):
            with pytest.raises(
                MongoException, match="Falha ao criar índices da coleção"
            ):
                await FeedbackMetadataMongo._criar_indice_colecao()


def test_criar_id():
    """
    Testa criação de ID único a partir de chat_id e mensagem_id.
    """
    result = FeedbackMetadataMongo._criar_id("chat123", "msg456")
    assert result == "chat123_msg456"


@pytest.mark.asyncio
async def test_criar_ou_atualizar_sucesso_completo():
    """
    Testa criação/atualização de metadata com todos os parâmetros.
    """
    mock_collection = AsyncMock()
    mock_result = MagicMock()
    mock_result.upserted_id = "chat123_msg456"
    mock_collection.update_one = AsyncMock(return_value=mock_result)

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.criar_ou_atualizar(
            chat_id="chat123",
            mensagem_id="msg456",
            resolvido=True,
            motivo_resolucao="Corrigido",
            usuario="user@teste.com",
            autoriza_acesso_interacao=True,
            melhoria=True,
        )

        assert result is True
        mock_collection.update_one.assert_called_once()
        call_args = mock_collection.update_one.call_args

        # Verifica filtro
        assert call_args[0][0] == {"_id": "chat123_msg456"}

        # Verifica dados de atualização
        update_data = call_args[0][1]["$set"]
        assert update_data["chat_id"] == "chat123"
        assert update_data["mensagem_id"] == "msg456"
        assert update_data["resolvido"] is True
        assert update_data["motivo_resolucao"] == "Corrigido"
        assert update_data["resolvido_por"] == "user@teste.com"
        assert update_data["autoriza_acesso_interacao"] is True
        assert update_data["melhoria"] is True
        assert "data_atualizacao" in update_data
        assert "data_resolucao" in update_data

        # Verifica upsert
        assert call_args[1]["upsert"] is True


@pytest.mark.asyncio
async def test_criar_ou_atualizar_resolvido_false():
    """
    Testa atualização com resolvido=False (limpa campos de resolução).
    """
    mock_collection = AsyncMock()
    mock_result = MagicMock()
    mock_collection.update_one = AsyncMock(return_value=mock_result)

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.criar_ou_atualizar(
            chat_id="chat123", mensagem_id="msg456", resolvido=False
        )

        assert result is True
        call_args = mock_collection.update_one.call_args
        update_data = call_args[0][1]["$set"]

        assert update_data["resolvido"] is False
        assert update_data["data_resolucao"] is None
        assert update_data["motivo_resolucao"] is None
        assert update_data["resolvido_por"] is None


@pytest.mark.asyncio
async def test_criar_ou_atualizar_melhoria_false():
    """
    Testa atualização com melhoria=False.
    """
    mock_collection = AsyncMock()
    mock_result = MagicMock()
    mock_collection.update_one = AsyncMock(return_value=mock_result)

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.criar_ou_atualizar(
            chat_id="chat123", mensagem_id="msg456", melhoria=False
        )

        assert result is True
        call_args = mock_collection.update_one.call_args
        update_data = call_args[0][1]["$set"]

        assert update_data["melhoria"] is False


@pytest.mark.asyncio
async def test_criar_ou_atualizar_apenas_autorizacao():
    """
    Testa atualização apenas do campo autoriza_acesso_interacao.
    """
    mock_collection = AsyncMock()
    mock_result = MagicMock()
    mock_collection.update_one = AsyncMock(return_value=mock_result)

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.criar_ou_atualizar(
            chat_id="chat123", mensagem_id="msg456", autoriza_acesso_interacao=False
        )

        assert result is True
        call_args = mock_collection.update_one.call_args
        update_data = call_args[0][1]["$set"]

        assert update_data["autoriza_acesso_interacao"] is False
        assert "resolvido" not in update_data
        assert "melhoria" not in update_data


@pytest.mark.asyncio
async def test_criar_ou_atualizar_erro():
    """
    Testa que retorna False quando ocorre erro.
    """
    mock_collection = AsyncMock()
    mock_collection.update_one = AsyncMock(side_effect=Exception("Erro no MongoDB"))

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.criar_ou_atualizar(
            chat_id="chat123", mensagem_id="msg456", resolvido=True
        )

        assert result is False


@pytest.mark.asyncio
async def test_buscar_sucesso():
    """
    Testa busca de metadata quando documento existe.
    """
    mock_collection = AsyncMock()
    mock_document = {
        "_id": "chat123_msg456",
        "chat_id": "chat123",
        "mensagem_id": "msg456",
        "resolvido": True,
        "data_resolucao": "2024-01-01T00:00:00",
    }
    mock_collection.find_one = AsyncMock(return_value=mock_document)

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.buscar("chat123", "msg456")

        assert result is not None
        assert "_id" not in result
        assert result["chat_id"] == "chat123"
        assert result["mensagem_id"] == "msg456"
        assert result["resolvido"] is True
        mock_collection.find_one.assert_called_once_with({"_id": "chat123_msg456"})


@pytest.mark.asyncio
async def test_buscar_nao_encontrado():
    """
    Testa busca quando documento não existe.
    """
    mock_collection = AsyncMock()
    mock_collection.find_one = AsyncMock(return_value=None)

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.buscar("chat123", "msg456")

        assert result is None


@pytest.mark.asyncio
async def test_buscar_erro():
    """
    Testa que retorna None quando ocorre erro na busca.
    """
    mock_collection = AsyncMock()
    mock_collection.find_one = AsyncMock(side_effect=Exception("Erro no MongoDB"))

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.buscar("chat123", "msg456")

        assert result is None


@pytest.mark.asyncio
async def test_buscar_em_lote_sucesso():
    """
    Testa busca em lote de múltiplos metadados.
    """
    mock_collection = AsyncMock()
    mock_cursor = AsyncMock()
    mock_documentos = [
        {
            "_id": "chat1_msg1",
            "chat_id": "chat1",
            "mensagem_id": "msg1",
            "resolvido": True,
        },
        {
            "_id": "chat2_msg2",
            "chat_id": "chat2",
            "mensagem_id": "msg2",
            "resolvido": False,
        },
    ]
    mock_cursor.to_list = AsyncMock(return_value=mock_documentos)
    mock_collection.find = MagicMock(return_value=mock_cursor)

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        ids = [("chat1", "msg1"), ("chat2", "msg2")]
        result = await FeedbackMetadataMongo.buscar_em_lote(ids)

        assert len(result) == 2
        assert "chat1_msg1" in result
        assert "chat2_msg2" in result
        assert result["chat1_msg1"]["resolvido"] is True
        assert result["chat2_msg2"]["resolvido"] is False

        # Verifica que find foi chamado com os IDs corretos
        call_args = mock_collection.find.call_args[0][0]
        assert "$in" in call_args["_id"]
        assert "chat1_msg1" in call_args["_id"]["$in"]
        assert "chat2_msg2" in call_args["_id"]["$in"]


@pytest.mark.asyncio
async def test_buscar_em_lote_vazio():
    """
    Testa busca em lote quando nenhum documento é encontrado.
    """
    mock_collection = AsyncMock()
    mock_cursor = AsyncMock()
    mock_cursor.to_list = AsyncMock(return_value=[])
    mock_collection.find = MagicMock(return_value=mock_cursor)

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        ids = [("chat1", "msg1")]
        result = await FeedbackMetadataMongo.buscar_em_lote(ids)

        assert result == {}


@pytest.mark.asyncio
async def test_buscar_em_lote_erro():
    """
    Testa que retorna dicionário vazio quando ocorre erro.
    """
    mock_collection = AsyncMock()
    mock_collection.find = MagicMock(side_effect=Exception("Erro no MongoDB"))

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        ids = [("chat1", "msg1")]
        result = await FeedbackMetadataMongo.buscar_em_lote(ids)

        assert result == {}


@pytest.mark.asyncio
async def test_deletar_sucesso():
    """
    Testa deleção de metadata com sucesso.
    """
    mock_collection = AsyncMock()
    mock_result = MagicMock()
    mock_result.deleted_count = 1
    mock_collection.delete_one = AsyncMock(return_value=mock_result)

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.deletar("chat123", "msg456")

        assert result is True
        mock_collection.delete_one.assert_called_once_with({"_id": "chat123_msg456"})


@pytest.mark.asyncio
async def test_deletar_nao_encontrado():
    """
    Testa deleção quando documento não existe.
    """
    mock_collection = AsyncMock()
    mock_result = MagicMock()
    mock_result.deleted_count = 0
    mock_collection.delete_one = AsyncMock(return_value=mock_result)

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.deletar("chat123", "msg456")

        assert result is False


@pytest.mark.asyncio
async def test_deletar_erro():
    """
    Testa que retorna False quando ocorre erro na deleção.
    """
    mock_collection = AsyncMock()
    mock_collection.delete_one = AsyncMock(side_effect=Exception("Erro no MongoDB"))

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.deletar("chat123", "msg456")

        assert result is False


@pytest.mark.asyncio
async def test_registrar_mudanca_historico_sucesso():
    """
    Testa registro de mudança no histórico com sucesso.
    """
    mock_collection = AsyncMock()
    mock_result = MagicMock()
    mock_result.inserted_id = "some_id"
    mock_collection.insert_one = AsyncMock(return_value=mock_result)

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.registrar_mudanca_historico(
            chat_id="chat123",
            mensagem_id="msg456",
            situacao_anterior="aberto",
            situacao_nova="resolvido",
            usuario="user@teste.com",
            observacoes="Corrigido bug",
            motivo_resolucao="Bug corrigido",
        )

        assert result is True
        mock_collection.insert_one.assert_called_once()
        call_args = mock_collection.insert_one.call_args[0][0]

        assert call_args["chat_id"] == "chat123"
        assert call_args["mensagem_id"] == "msg456"
        assert call_args["acao"] == "mudanca_situacao"
        assert call_args["situacao_anterior"] == "aberto"
        assert call_args["situacao_nova"] == "resolvido"
        assert call_args["usuario"] == "user@teste.com"
        assert call_args["observacoes"] == "Corrigido bug"
        assert call_args["motivo_resolucao"] == "Bug corrigido"
        assert "data_acao" in call_args


@pytest.mark.asyncio
async def test_registrar_mudanca_historico_sem_opcionalidades():
    """
    Testa registro de histórico sem campos opcionais.
    """
    mock_collection = AsyncMock()
    mock_result = MagicMock()
    mock_result.inserted_id = "some_id"
    mock_collection.insert_one = AsyncMock(return_value=mock_result)

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.registrar_mudanca_historico(
            chat_id="chat123",
            mensagem_id="msg456",
            situacao_anterior=None,
            situacao_nova="resolvido",
            usuario="user@teste.com",
        )

        assert result is True
        call_args = mock_collection.insert_one.call_args[0][0]
        assert call_args["situacao_anterior"] is None
        assert call_args["observacoes"] is None
        assert call_args["motivo_resolucao"] is None


@pytest.mark.asyncio
async def test_registrar_mudanca_historico_erro():
    """
    Testa que retorna False quando ocorre erro ao registrar histórico.
    """
    mock_collection = AsyncMock()
    mock_collection.insert_one = AsyncMock(side_effect=Exception("Erro no MongoDB"))

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.registrar_mudanca_historico(
            chat_id="chat123",
            mensagem_id="msg456",
            situacao_anterior="aberto",
            situacao_nova="resolvido",
            usuario="user@teste.com",
        )

        assert result is False


@pytest.mark.asyncio
async def test_buscar_historico_sucesso():
    """
    Testa busca de histórico de um feedback específico.
    """
    mock_collection = AsyncMock()
    mock_cursor = AsyncMock()
    mock_registros = [
        {
            "_id": "id1",
            "chat_id": "chat123",
            "mensagem_id": "msg456",
            "acao": "mudanca_situacao",
            "data_acao": "2024-01-02T00:00:00",
        },
        {
            "_id": "id2",
            "chat_id": "chat123",
            "mensagem_id": "msg456",
            "acao": "mudanca_situacao",
            "data_acao": "2024-01-01T00:00:00",
        },
    ]
    mock_cursor.to_list = AsyncMock(return_value=mock_registros)
    mock_collection.find = MagicMock(return_value=mock_cursor)

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.buscar_historico("chat123", "msg456")

        assert len(result) == 2
        # Verifica ordenação reversa por data
        assert result[0]["data_acao"] == "2024-01-02T00:00:00"
        assert result[1]["data_acao"] == "2024-01-01T00:00:00"

        mock_collection.find.assert_called_once_with(
            {"chat_id": "chat123", "mensagem_id": "msg456"}
        )


@pytest.mark.asyncio
async def test_buscar_historico_vazio():
    """
    Testa busca de histórico quando não há registros.
    """
    mock_collection = AsyncMock()
    mock_cursor = AsyncMock()
    mock_cursor.to_list = AsyncMock(return_value=[])
    mock_collection.find = MagicMock(return_value=mock_cursor)

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.buscar_historico("chat123", "msg456")

        assert result == []


@pytest.mark.asyncio
async def test_buscar_historico_erro():
    """
    Testa que retorna lista vazia quando ocorre erro.
    """
    mock_collection = AsyncMock()
    mock_collection.find = MagicMock(side_effect=Exception("Erro no MongoDB"))

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.buscar_historico("chat123", "msg456")

        assert result == []


@pytest.mark.asyncio
async def test_listar_ids_resolvidos_sucesso():
    """
    Testa listagem de IDs de feedbacks resolvidos.
    """
    mock_collection = AsyncMock()
    mock_cursor = AsyncMock()
    mock_ids = [
        {"chat_id": "chat1", "mensagem_id": "msg1"},
        {"chat_id": "chat2", "mensagem_id": "msg2"},
    ]
    mock_cursor.to_list = AsyncMock(return_value=mock_ids)
    mock_collection.find = MagicMock(return_value=mock_cursor)

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.listar_ids_resolvidos()

        assert len(result) == 2
        assert result[0]["chat_id"] == "chat1"
        assert result[1]["mensagem_id"] == "msg2"

        # Verifica filtro e projeção
        call_args = mock_collection.find.call_args
        assert call_args[0][0] == {"resolvido": True}
        assert call_args[0][1] == {"chat_id": 1, "mensagem_id": 1, "_id": 0}


@pytest.mark.asyncio
async def test_listar_ids_resolvidos_erro():
    """
    Testa que retorna lista vazia quando ocorre erro.
    """
    mock_collection = AsyncMock()
    mock_collection.find = MagicMock(side_effect=Exception("Erro no MongoDB"))

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.listar_ids_resolvidos()

        assert result == []


@pytest.mark.asyncio
async def test_listar_ids_por_autorizacao_true():
    """
    Testa listagem de IDs autorizados.
    """
    mock_collection = AsyncMock()
    mock_cursor = AsyncMock()
    mock_ids = [{"chat_id": "chat1", "mensagem_id": "msg1"}]
    mock_cursor.to_list = AsyncMock(return_value=mock_ids)
    mock_collection.find = MagicMock(return_value=mock_cursor)

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.listar_ids_por_autorizacao(True)

        assert len(result) == 1
        call_args = mock_collection.find.call_args
        assert call_args[0][0] == {"autoriza_acesso_interacao": True}


@pytest.mark.asyncio
async def test_listar_ids_por_autorizacao_false():
    """
    Testa listagem de IDs não autorizados.
    """
    mock_collection = AsyncMock()
    mock_cursor = AsyncMock()
    mock_ids = [{"chat_id": "chat2", "mensagem_id": "msg2"}]
    mock_cursor.to_list = AsyncMock(return_value=mock_ids)
    mock_collection.find = MagicMock(return_value=mock_cursor)

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.listar_ids_por_autorizacao(False)

        assert len(result) == 1
        call_args = mock_collection.find.call_args
        assert call_args[0][0] == {"autoriza_acesso_interacao": False}


@pytest.mark.asyncio
async def test_listar_ids_por_autorizacao_erro():
    """
    Testa que retorna lista vazia quando ocorre erro.
    """
    mock_collection = AsyncMock()
    mock_collection.find = MagicMock(side_effect=Exception("Erro no MongoDB"))

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.listar_ids_por_autorizacao(True)

        assert result == []


@pytest.mark.asyncio
async def test_listar_ids_melhoria_sucesso():
    """
    Testa listagem de IDs marcados como melhoria.
    """
    mock_collection = AsyncMock()
    mock_cursor = AsyncMock()
    mock_ids = [
        {"chat_id": "chat1", "mensagem_id": "msg1"},
        {"chat_id": "chat2", "mensagem_id": "msg2"},
    ]
    mock_cursor.to_list = AsyncMock(return_value=mock_ids)
    mock_collection.find = MagicMock(return_value=mock_cursor)

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.listar_ids_melhoria()

        assert len(result) == 2
        call_args = mock_collection.find.call_args
        assert call_args[0][0] == {"melhoria": True}


@pytest.mark.asyncio
async def test_listar_ids_melhoria_erro():
    """
    Testa que retorna None quando ocorre erro.
    """
    mock_collection = AsyncMock()
    mock_collection.find = MagicMock(side_effect=Exception("Erro no MongoDB"))

    with patch.object(
        FeedbackMetadataMongo, "get_collection", return_value=mock_collection
    ):
        result = await FeedbackMetadataMongo.listar_ids_melhoria()

        assert result is None
