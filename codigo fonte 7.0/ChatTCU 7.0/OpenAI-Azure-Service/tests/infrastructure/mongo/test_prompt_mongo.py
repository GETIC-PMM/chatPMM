from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pymongo import DESCENDING

from src.exceptions import MongoException
from src.infrastructure.mongo.prompt_mongo import PromptMongo


@pytest.mark.asyncio
async def test_criar_indice_colecao_creates_indexes_successfully():
    """
    Cria índices com sucesso quando db não é None.
    """
    mock_db = AsyncMock()
    mock_collection = AsyncMock()
    mock_collection.index_information.return_value = {
        "_id_1": {"key": [("_id", 1)]},
        "id_1": {"key": [("id", 1)]},
        "autor_id_1": {"key": [("autor_id", 1)]},
        "publico_1": {"key": [("publico", 1)]},
    }
    mock_db.__getitem__.return_value = mock_collection
    mock_db.command = AsyncMock()

    with patch.object(PromptMongo, "db", mock_db):
        with patch.object(PromptMongo, "collection_name", "test_prompts"):
            with patch(
                "src.infrastructure.mongo.prompt_mongo.logger.info"
            ) as mock_logger:
                await PromptMongo._criar_indice_colecao()

                mock_db.command.assert_called_once_with(
                    {
                        "customAction": "UpdateCollection",
                        "collection": "test_prompts",
                        "indexes": [
                            {"key": {"_id": 1}, "name": "_id_1"},
                            {"key": {"id": 1}, "name": "id_1"},
                            {"key": {"autor_id": 1}, "name": "autor_id_1"},
                            {"key": {"publico": 1}, "name": "publico_1"},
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
    with patch.object(PromptMongo, "db", None):
        with patch.object(PromptMongo, "collection_name", "test_prompts"):
            with pytest.raises(
                MongoException,
                match="Falha ao criar indice da collection test_prompts!",
            ):
                await PromptMongo._criar_indice_colecao()


@pytest.mark.asyncio
async def test_criar_indice_colecao_raises_exception_on_error():
    """
    Lança exceção quando ocorre erro ao criar índices.
    """
    mock_db = AsyncMock()
    mock_collection = AsyncMock()
    mock_db.__getitem__.return_value = mock_collection
    mock_db.command.side_effect = Exception("Database error")

    with patch.object(PromptMongo, "db", mock_db):
        with patch.object(PromptMongo, "collection_name", "test_prompts"):
            with patch(
                "src.infrastructure.mongo.prompt_mongo.logger.error"
            ) as mock_logger:
                with pytest.raises(
                    MongoException,
                    match="Falha ao criar índices da coleção test_prompts",
                ):
                    await PromptMongo._criar_indice_colecao()

                mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_inserir_prompt_inserts_successfully():
    """
    Insere prompt com sucesso.
    """
    mock_collection = AsyncMock()
    mock_result = AsyncMock()
    mock_result.inserted_id = "507f1f77bcf86cd799439011"
    mock_collection.insert_one.return_value = mock_result

    documento_prompt = {
        "id": "prompt123",
        "titulo": "Test Prompt",
        "conteudo": "Test content",
        "autor_id": "user123",
    }

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        with patch("src.infrastructure.mongo.prompt_mongo.logger.info") as mock_logger:
            result = await PromptMongo.inserir_prompt(documento_prompt)

    assert result is True
    mock_collection.insert_one.assert_called_once_with(documento_prompt)
    mock_logger.assert_called_once_with(
        "Prompt criado com _id 507f1f77bcf86cd799439011!"
    )


@pytest.mark.asyncio
async def test_inserir_prompt_returns_false_on_exception():
    """
    Retorna False e loga erro quando ocorre exceção.
    """
    mock_collection = AsyncMock()
    mock_collection.insert_one.side_effect = Exception("Database error")

    documento_prompt = {"id": "prompt123", "titulo": "Test"}

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        with patch("src.infrastructure.mongo.prompt_mongo.logger.error") as mock_logger:
            with patch(
                "src.infrastructure.mongo.prompt_mongo.traceback.print_exc"
            ) as mock_traceback:
                result = await PromptMongo.inserir_prompt(documento_prompt)

    assert result is False
    mock_logger.assert_called_once()
    mock_traceback.assert_called_once()


@pytest.mark.asyncio
async def test_buscar_prompt_por_id_returns_document_when_found():
    """
    Retorna documento do prompt quando encontrado.
    """
    mock_collection = AsyncMock()
    mock_document = {
        "_id": "507f1f77bcf86cd799439011",
        "id": "prompt123",
        "titulo": "Test Prompt",
        "conteudo": "Test content",
        "autor_id": "user123",
    }
    mock_collection.find_one.return_value = mock_document

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        result = await PromptMongo.buscar_prompt_por_id("prompt123")

    expected_result = {
        "id": "prompt123",
        "titulo": "Test Prompt",
        "conteudo": "Test content",
        "autor_id": "user123",
    }

    assert result == expected_result
    mock_collection.find_one.assert_called_once_with({"id": "prompt123"})


@pytest.mark.asyncio
async def test_buscar_prompt_por_id_returns_none_when_not_found():
    """
    Retorna None quando documento não é encontrado.
    """
    mock_collection = AsyncMock()
    mock_collection.find_one.return_value = None

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        result = await PromptMongo.buscar_prompt_por_id("prompt123")

    assert result is None
    mock_collection.find_one.assert_called_once_with({"id": "prompt123"})


@pytest.mark.asyncio
async def test_buscar_prompt_por_id_returns_none_on_exception():
    """
    Retorna None e loga erro quando ocorre exceção.
    """
    mock_collection = AsyncMock()
    mock_collection.find_one.side_effect = Exception("Database error")

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        with patch("src.infrastructure.mongo.prompt_mongo.logger.error") as mock_logger:
            with patch(
                "src.infrastructure.mongo.prompt_mongo.traceback.print_exc"
            ) as mock_traceback:
                result = await PromptMongo.buscar_prompt_por_id("prompt123")

    assert result is None
    mock_logger.assert_called_once()
    mock_traceback.assert_called_once()


@pytest.mark.asyncio
async def test_atualizar_prompt_updates_successfully():
    """
    Atualiza prompt com sucesso.
    """
    mock_collection = AsyncMock()
    mock_result = AsyncMock()
    mock_result.modified_count = 1
    mock_collection.update_one.return_value = mock_result

    atualizacoes = {"titulo": "Updated Title", "conteudo": "Updated content"}

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        result = await PromptMongo.atualizar_prompt("prompt123", atualizacoes)

    assert result is True
    mock_collection.update_one.assert_called_once_with(
        {"id": "prompt123"}, {"$set": atualizacoes}
    )


@pytest.mark.asyncio
async def test_atualizar_prompt_returns_false_when_no_modification():
    """
    Retorna False quando nenhum documento é modificado.
    """
    mock_collection = AsyncMock()
    mock_result = AsyncMock()
    mock_result.modified_count = 0
    mock_collection.update_one.return_value = mock_result

    atualizacoes = {"titulo": "Updated Title"}

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        result = await PromptMongo.atualizar_prompt("prompt123", atualizacoes)

    assert result is False


@pytest.mark.asyncio
async def test_atualizar_prompt_returns_false_on_exception():
    """
    Retorna False e loga erro quando ocorre exceção.
    """
    mock_collection = AsyncMock()
    mock_collection.update_one.side_effect = Exception("Database error")

    atualizacoes = {"titulo": "Updated Title"}

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        with patch("src.infrastructure.mongo.prompt_mongo.logger.error") as mock_logger:
            with patch(
                "src.infrastructure.mongo.prompt_mongo.traceback.print_exc"
            ) as mock_traceback:
                result = await PromptMongo.atualizar_prompt("prompt123", atualizacoes)

    assert result is False
    mock_logger.assert_called_once()
    mock_traceback.assert_called_once()


@pytest.mark.asyncio
async def test_excluir_prompt_deletes_successfully():
    """
    Remove prompt com sucesso.
    """
    mock_collection = AsyncMock()
    mock_result = AsyncMock()
    mock_result.deleted_count = 1
    mock_collection.delete_one.return_value = mock_result

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        with patch("src.infrastructure.mongo.prompt_mongo.logger.info") as mock_logger:
            result = await PromptMongo.excluir_prompt("prompt123")

    assert result is True
    mock_collection.delete_one.assert_called_once_with({"id": "prompt123"})
    mock_logger.assert_called_once_with("Prompt removido: 1!")


@pytest.mark.asyncio
async def test_excluir_prompt_returns_false_when_no_modification():
    """
    Retorna False quando nenhum documento é removido.
    """
    mock_collection = AsyncMock()
    mock_result = AsyncMock()
    mock_result.deleted_count = 0
    mock_collection.delete_one.return_value = mock_result

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        with patch("src.infrastructure.mongo.prompt_mongo.logger.info") as mock_logger:
            result = await PromptMongo.excluir_prompt("prompt123")

    assert result is False
    mock_collection.delete_one.assert_called_once_with({"id": "prompt123"})
    mock_logger.assert_called_once_with("Prompt removido: 0!")


@pytest.mark.asyncio
async def test_excluir_prompt_returns_false_on_exception():
    """
    Retorna False e loga erro quando ocorre exceção.
    """
    mock_collection = AsyncMock()
    mock_collection.delete_one.side_effect = Exception("Database error")

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        with patch("src.infrastructure.mongo.prompt_mongo.logger.error") as mock_logger:
            with patch(
                "src.infrastructure.mongo.prompt_mongo.traceback.print_exc"
            ) as mock_traceback:
                result = await PromptMongo.excluir_prompt("prompt123")

    assert result is False
    mock_logger.assert_called_once()
    mock_traceback.assert_called_once()


@pytest.mark.asyncio
async def test_listar_prompts_returns_paginated_results():
    """
    Retorna resultados paginados com sucesso.
    """
    mock_collection = AsyncMock()
    mock_collection.count_documents = AsyncMock(return_value=25)

    # Mock do cursor com métodos encadeados
    mock_cursor = AsyncMock()
    mock_cursor.sort = MagicMock(return_value=mock_cursor)
    mock_cursor.skip = MagicMock(return_value=mock_cursor)
    mock_cursor.limit = MagicMock(return_value=mock_cursor)
    mock_cursor.to_list = AsyncMock(
        return_value=[
            {"_id": "obj1", "id": "prompt1", "titulo": "Prompt 1"},
            {"_id": "obj2", "id": "prompt2", "titulo": "Prompt 2"},
        ]
    )
    mock_collection.find = MagicMock(return_value=mock_cursor)

    filtros = {"publico": True}

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        result = await PromptMongo.listar_prompts(
            filtros=filtros,
            pagina=2,
            por_pagina=10,
            ordenar_por="_id",
            ordem="desc",
        )

    expected_result = {
        "prompts": [
            {"id": "prompt1", "titulo": "Prompt 1"},
            {"id": "prompt2", "titulo": "Prompt 2"},
        ],
        "total": 25,
        "pagina": 2,
        "por_pagina": 10,
        "total_paginas": 3,
    }

    assert result == expected_result
    mock_collection.count_documents.assert_called_once_with(filtros)
    mock_collection.find.assert_called_once_with(filtros)
    mock_cursor.sort.assert_called_once_with("_id", DESCENDING)
    mock_cursor.skip.assert_called_once_with(10)
    mock_cursor.limit.assert_called_once_with(10)
    mock_cursor.to_list.assert_called_once_with(length=None)


@pytest.mark.asyncio
async def test_listar_prompts_returns_empty_on_exception():
    """
    Retorna estrutura vazia e loga erro quando ocorre exceção.
    """
    mock_collection = AsyncMock()
    mock_collection.count_documents.side_effect = Exception("Database error")

    filtros = {"publico": True}

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        with patch("src.infrastructure.mongo.prompt_mongo.logger.error") as mock_logger:
            with patch(
                "src.infrastructure.mongo.prompt_mongo.traceback.print_exc"
            ) as mock_traceback:
                result = await PromptMongo.listar_prompts(
                    filtros=filtros, pagina=1, por_pagina=10
                )

    expected_result = {
        "prompts": [],
        "total": 0,
        "pagina": 1,
        "por_pagina": 10,
        "total_paginas": 0,
    }

    assert result == expected_result
    mock_logger.assert_called_once()
    mock_traceback.assert_called_once()


@pytest.mark.asyncio
async def test_listar_prompts_por_filtros_applies_filters_correctly():
    """
    Aplica filtros corretamente e retorna prompts.
    """
    mock_collection = AsyncMock()
    mock_cursor = AsyncMock()
    mock_cursor.to_list = AsyncMock(
        return_value=[
            {"_id": "obj1", "id": "prompt1", "titulo": "Test Prompt"},
            {"_id": "obj2", "id": "prompt2", "titulo": "Another Prompt"},
        ]
    )
    mock_cursor.sort = MagicMock(return_value=mock_cursor)
    mock_collection.find = MagicMock(return_value=mock_cursor)

    filtros = {
        "autor_id": "user123",
        "publico": True,
        "categoria": "Geral",
        "texto_pesquisa": "test",
    }

    expected_query = {
        "autor_id": "user123",
        "publico": True,
        "categoria": "Geral",
        "$or": [
            {"titulo": {"$regex": "test", "$options": "i"}},
            {"descricao": {"$regex": "test", "$options": "i"}},
        ],
    }

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        result = await PromptMongo.listar_prompts_por_filtros(filtros)

    expected_result = [
        {"id": "prompt1", "titulo": "Test Prompt"},
        {"id": "prompt2", "titulo": "Another Prompt"},
    ]

    assert result == expected_result
    mock_collection.find.assert_called_once_with(expected_query)
    mock_cursor.to_list.assert_called_once_with(length=None)
    mock_cursor.sort.assert_called_once_with("data_criacao", DESCENDING)


@pytest.mark.asyncio
async def test_listar_prompts_por_filtros_returns_empty_on_exception():
    """
    Retorna lista vazia e loga erro quando ocorre exceção.
    """
    mock_collection = AsyncMock()
    mock_collection.find.side_effect = Exception("Database error")

    filtros = {"autor_id": "user123"}

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        with patch("src.infrastructure.mongo.prompt_mongo.logger.error") as mock_logger:
            with patch(
                "src.infrastructure.mongo.prompt_mongo.traceback.print_exc"
            ) as mock_traceback:
                result = await PromptMongo.listar_prompts_por_filtros(filtros)

    assert result == []
    mock_logger.assert_called_once()
    mock_traceback.assert_called_once()


@pytest.mark.asyncio
async def test_contar_prompts_por_filtros_returns_count():
    """
    Retorna contagem correta de prompts.
    """
    mock_collection = AsyncMock()
    mock_collection.count_documents.return_value = 42

    filtros = {"publico": True}

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        result = await PromptMongo.contar_prompts_por_filtros(filtros)

    assert result == 42
    mock_collection.count_documents.assert_called_once_with({"publico": True})


@pytest.mark.asyncio
async def test_contar_prompts_por_filtros_returns_zero_on_exception():
    """
    Retorna zero e loga erro quando ocorre exceção.
    """
    mock_collection = AsyncMock()
    mock_collection.count_documents.side_effect = Exception("Database error")

    filtros = {"publico": True}

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        with patch("src.infrastructure.mongo.prompt_mongo.logger.error") as mock_logger:
            with patch(
                "src.infrastructure.mongo.prompt_mongo.traceback.print_exc"
            ) as mock_traceback:
                result = await PromptMongo.contar_prompts_por_filtros(filtros)

    assert result == 0
    mock_logger.assert_called_once()
    mock_traceback.assert_called_once()


@pytest.mark.asyncio
async def test_verificar_prompt_existe_returns_true_when_exists():
    """
    Retorna True quando prompt existe.
    """
    mock_collection = AsyncMock()
    mock_collection.count_documents.return_value = 1

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        result = await PromptMongo.verificar_prompt_existe("prompt123")

    assert result is True
    mock_collection.count_documents.assert_called_once_with({"id": "prompt123"})


@pytest.mark.asyncio
async def test_verificar_prompt_existe_returns_false_when_not_exists():
    """
    Retorna False quando prompt não existe.
    """
    mock_collection = AsyncMock()
    mock_collection.count_documents.return_value = 0

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        result = await PromptMongo.verificar_prompt_existe("prompt123")

    assert result is False
    mock_collection.count_documents.assert_called_once_with({"id": "prompt123"})


@pytest.mark.asyncio
async def test_verificar_prompt_existe_returns_false_on_exception():
    """
    Retorna False e loga erro quando ocorre exceção.
    """
    mock_collection = AsyncMock()
    mock_collection.count_documents.side_effect = Exception("Database error")

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        with patch("src.infrastructure.mongo.prompt_mongo.logger.error") as mock_logger:
            with patch(
                "src.infrastructure.mongo.prompt_mongo.traceback.print_exc"
            ) as mock_traceback:
                result = await PromptMongo.verificar_prompt_existe("prompt123")

    assert result is False
    mock_logger.assert_called_once()
    mock_traceback.assert_called_once()


@pytest.mark.asyncio
async def test_incrementar_contador_uso_increments_successfully():
    """
    Incrementa contador de uso com sucesso.
    """
    mock_collection = AsyncMock()
    mock_result = AsyncMock()
    mock_result.modified_count = 1
    mock_collection.update_one.return_value = mock_result

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        with patch("datetime.datetime") as mock_datetime:
            mock_now = MagicMock()
            mock_now.isoformat.return_value = "2023-01-01T00:00:00+00:00"
            mock_datetime.now.return_value = mock_now

            result = await PromptMongo.incrementar_contador_uso("prompt123")

    assert result is True

    # Verificar se a chamada foi feita com os parâmetros corretos
    call_args = mock_collection.update_one.call_args
    assert call_args[0][0] == {"id": "prompt123"}
    assert call_args[0][1]["$inc"]["contador_uso"] == 1
    assert call_args[0][1]["$set"]["ultima_utilizacao"] == "2023-01-01T00:00:00+00:00"


@pytest.mark.asyncio
async def test_incrementar_contador_uso_returns_false_on_no_modification():
    """
    Retorna False quando nenhum documento é modificado.
    """
    mock_collection = AsyncMock()
    mock_result = AsyncMock()
    mock_result.modified_count = 0
    mock_collection.update_one.return_value = mock_result

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        result = await PromptMongo.incrementar_contador_uso("prompt123")

    assert result is False


@pytest.mark.asyncio
async def test_incrementar_contador_uso_returns_false_on_exception():
    """
    Retorna False e loga erro quando ocorre exceção.
    """
    mock_collection = AsyncMock()
    mock_collection.update_one.side_effect = Exception("Database error")

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        with patch("src.infrastructure.mongo.prompt_mongo.logger.error") as mock_logger:
            with patch(
                "src.infrastructure.mongo.prompt_mongo.traceback.print_exc"
            ) as mock_traceback:
                result = await PromptMongo.incrementar_contador_uso("prompt123")

    assert result is False
    mock_logger.assert_called_once()
    mock_traceback.assert_called_once()


@pytest.mark.asyncio
async def test_buscar_prompts_por_autor_returns_prompts():
    """
    Busca prompts por autor com sucesso.
    """
    expected_prompts = [
        {"id": "prompt1", "titulo": "Prompt 1", "autor_id": "user123"},
        {"id": "prompt2", "titulo": "Prompt 2", "autor_id": "user123"},
    ]

    with patch.object(
        PromptMongo, "listar_prompts_por_filtros", return_value=expected_prompts
    ) as mock_listar:
        result = await PromptMongo.buscar_prompts_por_autor("user123")

    assert result == expected_prompts
    mock_listar.assert_called_once_with({"autor_id": "user123"})


@pytest.mark.asyncio
async def test_buscar_prompts_por_autor_returns_empty_on_exception():
    """
    Retorna lista vazia e loga erro quando ocorre exceção.
    """
    with patch.object(
        PromptMongo, "listar_prompts_por_filtros", side_effect=Exception("Error")
    ):
        with patch("src.infrastructure.mongo.prompt_mongo.logger.error") as mock_logger:
            with patch(
                "src.infrastructure.mongo.prompt_mongo.traceback.print_exc"
            ) as mock_traceback:
                result = await PromptMongo.buscar_prompts_por_autor("user123")

    assert result == []
    mock_logger.assert_called_once()
    mock_traceback.assert_called_once()


@pytest.mark.asyncio
async def test_adicionar_favorito_creates_user_automatically():
    """Cria usuário automaticamente quando não existe e adiciona favorito."""
    mock_collection = AsyncMock()
    mock_collection.find_one.return_value = None
    mock_collection.insert_one = AsyncMock()

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        result = await PromptMongo.adicionar_favorito("prompt123", "user123")

    assert result is True
    mock_collection.insert_one.assert_called_once_with(
        {"id": "user123", "favoritos": ["prompt123"]}
    )


@pytest.mark.asyncio
async def test_adicionar_favorito_adds_to_existing_user():
    """Adiciona favorito a usuário existente usando $addToSet."""
    mock_collection = AsyncMock()
    mock_collection.find_one.return_value = {
        "id": "user123",
        "favoritos": ["other_prompt"],
    }

    mock_result = AsyncMock()
    mock_result.modified_count = 1
    mock_collection.update_one.return_value = mock_result

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        result = await PromptMongo.adicionar_favorito("prompt123", "user123")

    assert result is True
    mock_collection.update_one.assert_called_once_with(
        {"id": "user123"}, {"$addToSet": {"favoritos": "prompt123"}}
    )


@pytest.mark.asyncio
async def test_adicionar_favorito_handles_already_favorited():
    """Retorna True quando prompt já estava nos favoritos (idempotência)."""
    mock_collection = AsyncMock()
    mock_collection.find_one.side_effect = [
        {"id": "user123", "favoritos": []},
        {"id": "user123", "favoritos": ["prompt123"]},
    ]

    mock_result = AsyncMock()
    mock_result.modified_count = 0
    mock_collection.update_one.return_value = mock_result

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        result = await PromptMongo.adicionar_favorito("prompt123", "user123")

    assert result is True


@pytest.mark.asyncio
async def test_remover_favorito_removes_successfully():
    """Remove favorito com sucesso usando $pull."""
    mock_collection = AsyncMock()
    mock_result = AsyncMock()
    mock_result.modified_count = 1
    mock_collection.update_one.return_value = mock_result

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        result = await PromptMongo.remover_favorito("prompt123", "user123")

    assert result is True
    mock_collection.update_one.assert_called_once_with(
        {"id": "user123"}, {"$pull": {"favoritos": "prompt123"}}
    )


@pytest.mark.asyncio
async def test_remover_favorito_handles_not_favorited():
    """Retorna True mesmo quando prompt não estava nos favoritos (idempotência)."""
    mock_collection = AsyncMock()
    mock_result = AsyncMock()
    mock_result.modified_count = 0
    mock_collection.update_one.return_value = mock_result
    mock_collection.find_one.return_value = None

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        result = await PromptMongo.remover_favorito("prompt123", "user123")

    assert result is True


@pytest.mark.asyncio
async def test_buscar_prompts_favoritos_por_usuario_returns_list():
    """Retorna lista de favoritos do usuário."""
    mock_collection = AsyncMock()
    mock_collection.find_one.return_value = {
        "favoritos": ["prompt1", "prompt2", "prompt3"]
    }

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        result = await PromptMongo.buscar_prompts_favoritos_por_usuario("user123")

    assert result == ["prompt1", "prompt2", "prompt3"]
    mock_collection.find_one.assert_called_once_with(
        {"id": "user123"}, {"favoritos": 1, "_id": 0}
    )


@pytest.mark.asyncio
async def test_buscar_prompts_favoritos_handles_user_not_exists():
    """Retorna lista vazia quando usuário não existe."""
    mock_collection = AsyncMock()
    mock_collection.find_one.return_value = None

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        result = await PromptMongo.buscar_prompts_favoritos_por_usuario("user123")

    assert result == []


@pytest.mark.asyncio
async def test_buscar_prompts_favoritos_handles_no_favorites_field():
    """Retorna lista vazia quando usuário existe mas não tem campo favoritos."""
    mock_collection = AsyncMock()
    mock_collection.find_one.return_value = {"id": "user123"}  # Sem campo favoritos

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        result = await PromptMongo.buscar_prompts_favoritos_por_usuario("user123")

    assert result == []


@pytest.mark.asyncio
async def test_favoritos_operations_handle_database_errors():
    """Testa que operações de favoritos lidam com erros de banco graciosamente."""
    mock_collection = AsyncMock()
    mock_collection.find_one.side_effect = Exception("Database error")

    with patch.object(PromptMongo, "get_collection", return_value=mock_collection):
        with patch("src.infrastructure.mongo.prompt_mongo.logger.error"):
            with patch("src.infrastructure.mongo.prompt_mongo.traceback.print_exc"):
                result1 = await PromptMongo.adicionar_favorito("prompt123", "user123")
                result2 = await PromptMongo.remover_favorito("prompt123", "user123")
                result3 = await PromptMongo.buscar_prompts_favoritos_por_usuario(
                    "user123"
                )

    assert result1 is False
    assert result2 is False
    assert result3 == []
