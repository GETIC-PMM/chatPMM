from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Mock das classes e exceções reais para o teste
from src.exceptions import MongoException
from src.infrastructure.mongo.central_ajuda_mongo import CentralAjudaMongo

# Mock dos valores de ambiente
MOCK_DB_NAME = "mock_db_user"
MOCK_COLLECTION_NAME = "mock_collection_solicitacoes"
MOCK_ISO_DATE = "2023-10-26T10:00:00+00:00"


# Configuração dos mocks globais
@pytest.fixture(autouse=True)
def setup_mongo_constants():
    """Moca as variáveis de ambiente para a classe CentralAjudaMongo."""
    with (
        patch(
            "src.infrastructure.mongo.central_ajuda_mongo.DB_NAME_USER", MOCK_DB_NAME
        ),
        patch(
            "src.infrastructure.mongo.central_ajuda_mongo.COLLECTION_NAME_CENTRAL_AJUDA_SOLICITACOES",
            MOCK_COLLECTION_NAME,
        ),
    ):
        yield


@pytest.mark.asyncio
async def test_criar_indice_colecao_raises_exception_when_db_is_none():
    """Deve lançar exceção quando db é None."""
    with patch.object(CentralAjudaMongo, "db", None):
        with pytest.raises(MongoException, match="Falha ao criar indice da collection"):
            await CentralAjudaMongo._criar_indice_colecao()


@pytest.mark.asyncio
async def test_criar_indice_colecao_raises_exception_on_command_failure():
    """Deve lançar MongoException se o comando db.command falhar."""
    mock_db = MagicMock()
    mock_db.command = AsyncMock(side_effect=Exception("Falha no comando Mongo"))
    mock_db.__getitem__ = MagicMock()

    with (
        patch.object(CentralAjudaMongo, "db", mock_db),
        patch(
            "src.infrastructure.mongo.central_ajuda_mongo.logger.error"
        ) as mock_logger,
        pytest.raises(MongoException, match="Falha ao criar índices da coleção"),
    ):
        await CentralAjudaMongo._criar_indice_colecao()

    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_inserir_solicitacao_inserts_successfully():
    """Deve inserir uma solicitação com sucesso."""
    mock_collection = AsyncMock()
    mock_result = MagicMock(inserted_id="507f1f77bcf86cd799439011")
    mock_collection.insert_one = AsyncMock(return_value=mock_result)

    documento_solicitacao = {"id": "t1", "descricao": "Nova Solicitação"}

    with patch.object(
        CentralAjudaMongo, "get_collection", new_callable=AsyncMock
    ) as mock_get_collection:
        mock_get_collection.return_value = mock_collection
        result = await CentralAjudaMongo.inserir_solicitacao(documento_solicitacao)

    assert result is True
    mock_get_collection.assert_awaited_once_with(MOCK_DB_NAME, MOCK_COLLECTION_NAME)
    mock_collection.insert_one.assert_awaited_once_with(documento_solicitacao)


@pytest.mark.asyncio
async def test_inserir_solicitacao_returns_false_on_exception():
    """Deve retornar False e logar erro quando ocorre exceção."""
    mock_collection = AsyncMock()
    mock_collection.insert_one = AsyncMock(side_effect=Exception("Database error"))

    with (
        patch.object(
            CentralAjudaMongo, "get_collection", new_callable=AsyncMock
        ) as mock_get_collection,
        patch(
            "src.infrastructure.mongo.central_ajuda_mongo.logger.error"
        ) as mock_logger,
    ):
        mock_get_collection.return_value = mock_collection
        result = await CentralAjudaMongo.inserir_solicitacao({"id": "t1"})

    assert result is False
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_buscar_solicitacao_por_id_returns_document_when_found():
    """Deve retornar o documento da solicitação (sem _id) quando encontrado."""
    mock_collection = AsyncMock()
    mock_document = {
        "_id": "mongo_id",
        "id": "t1",
        "descricao": "Solicitação Teste",
        "usuario_id": "u1",
    }
    mock_collection.find_one = AsyncMock(return_value=mock_document)

    with patch.object(
        CentralAjudaMongo, "get_collection", new_callable=AsyncMock
    ) as mock_get_collection:
        mock_get_collection.return_value = mock_collection
        result = await CentralAjudaMongo.buscar_solicitacao_por_id("t1")

    expected_result = {"id": "t1", "descricao": "Solicitação Teste", "usuario_id": "u1"}
    assert result == expected_result
    mock_collection.find_one.assert_awaited_once_with({"id": "t1"})


@pytest.mark.asyncio
async def test_buscar_solicitacao_por_id_returns_none_when_not_found():
    """Deve retornar None quando documento não é encontrado."""
    mock_collection = AsyncMock()
    mock_collection.find_one = AsyncMock(return_value=None)

    with patch.object(
        CentralAjudaMongo, "get_collection", new_callable=AsyncMock
    ) as mock_get_collection:
        mock_get_collection.return_value = mock_collection
        result = await CentralAjudaMongo.buscar_solicitacao_por_id("t999")

    assert result is None


@pytest.mark.asyncio
async def test_buscar_solicitacao_por_id_returns_none_on_exception():
    """Deve retornar None e logar erro quando ocorre exceção."""
    with (
        patch.object(
            CentralAjudaMongo, "get_collection", new_callable=AsyncMock
        ) as mock_get_collection,
        patch(
            "src.infrastructure.mongo.central_ajuda_mongo.logger.error"
        ) as mock_logger,
    ):
        mock_collection = AsyncMock()
        mock_collection.find_one = AsyncMock(side_effect=Exception("Erro de busca"))
        mock_get_collection.return_value = mock_collection

        result = await CentralAjudaMongo.buscar_solicitacao_por_id("t1")

    assert result is None
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_buscar_solicitacoes_por_usuario_returns_paginated_results():
    """Deve retornar solicitações paginadas para um usuário."""
    mock_collection = AsyncMock()
    mock_collection.count_documents = AsyncMock(return_value=25)

    mock_cursor = MagicMock()
    mock_cursor.skip = MagicMock(return_value=mock_cursor)
    mock_cursor.limit = MagicMock(return_value=mock_cursor)
    mock_cursor.to_list = AsyncMock(
        return_value=[
            {"_id": "obj1", "id": "t1", "usuario_id": "u1"},
            {"_id": "obj2", "id": "t2", "usuario_id": "u1"},
        ]
    )
    mock_collection.find = MagicMock(return_value=mock_cursor)

    with patch.object(
        CentralAjudaMongo, "get_collection", new_callable=AsyncMock
    ) as mock_get_collection:
        mock_get_collection.return_value = mock_collection
        result = await CentralAjudaMongo.buscar_solicitacoes_por_usuario(
            "u1", pagina=2, por_pagina=10
        )

    assert result["total"] == 25
    assert result["pagina"] == 2
    assert result["por_pagina"] == 10
    assert result["total_paginas"] == 3
    assert len(result["solicitacoes"]) == 2

    mock_collection.count_documents.assert_awaited_once_with({"usuario_id": "u1"})
    mock_cursor.skip.assert_called_once_with(10)
    mock_cursor.limit.assert_called_once_with(10)


@pytest.mark.asyncio
async def test_listar_solicitacoes_returns_empty_on_exception():
    """Deve retornar uma estrutura de paginação vazia em caso de exceção."""
    mock_filtros = MagicMock(pagina=1, por_pagina=10, ordenar_por=None, ordem=None)

    with (
        patch.object(
            CentralAjudaMongo, "get_collection", new_callable=AsyncMock
        ) as mock_get_collection,
        patch(
            "src.infrastructure.mongo.central_ajuda_mongo.logger.error"
        ) as mock_logger,
    ):
        mock_collection = AsyncMock()
        mock_collection.count_documents = AsyncMock(side_effect=Exception("Erro DB"))
        mock_get_collection.return_value = mock_collection

        result = await CentralAjudaMongo.listar_solicitacoes(mock_filtros)

    assert result["solicitacoes"] == []
    assert result["total"] == 0
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_atualizar_solicitacao_updates_successfully():
    """Deve atualizar campos com sucesso (SEM historico_item)."""
    mock_collection = AsyncMock()
    mock_result = MagicMock(modified_count=1)
    mock_collection.update_one = AsyncMock(return_value=mock_result)

    with patch.object(
        CentralAjudaMongo, "get_collection", new_callable=AsyncMock
    ) as mock_get_collection:
        mock_get_collection.return_value = mock_collection
        # Assinatura nova: apenas 2 parâmetros (sem historico_item)
        result = await CentralAjudaMongo.atualizar_solicitacao(
            "t1", {"is_critical": True}
        )

    assert result is True
    mock_collection.update_one.assert_awaited_once()


@pytest.mark.asyncio
async def test_atualizar_solicitacao_returns_false_when_not_modified():
    """Deve retornar False quando nenhum documento é modificado."""
    mock_collection = AsyncMock()
    mock_result = MagicMock(modified_count=0)
    mock_collection.update_one = AsyncMock(return_value=mock_result)

    with patch.object(
        CentralAjudaMongo, "get_collection", new_callable=AsyncMock
    ) as mock_get_collection:
        mock_get_collection.return_value = mock_collection
        result = await CentralAjudaMongo.atualizar_solicitacao(
            "t999", {"is_critical": True}
        )

    assert result is False


@pytest.mark.asyncio
async def test_atualizar_solicitacao_returns_false_on_exception():
    """Deve retornar False em caso de exceção."""
    mock_collection = AsyncMock()
    mock_collection.update_one = AsyncMock(side_effect=Exception("Erro DB"))

    with (
        patch.object(
            CentralAjudaMongo, "get_collection", new_callable=AsyncMock
        ) as mock_get_collection,
        patch(
            "src.infrastructure.mongo.central_ajuda_mongo.logger.error"
        ) as mock_logger,
    ):
        mock_get_collection.return_value = mock_collection
        result = await CentralAjudaMongo.atualizar_solicitacao(
            "t1", {"is_critical": True}
        )

    assert result is False
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_excluir_solicitacao_deletes_successfully():
    """Deve remover a solicitação com sucesso."""
    mock_collection = AsyncMock()
    mock_result = MagicMock(deleted_count=1)
    mock_collection.delete_one = AsyncMock(return_value=mock_result)

    with patch.object(
        CentralAjudaMongo, "get_collection", new_callable=AsyncMock
    ) as mock_get_collection:
        mock_get_collection.return_value = mock_collection
        result = await CentralAjudaMongo.excluir_solicitacao("t1")

    assert result is True
    mock_collection.delete_one.assert_awaited_once_with({"id": "t1"})


@pytest.mark.asyncio
async def test_excluir_solicitacao_returns_false_when_not_deleted():
    """Deve retornar False quando nenhum documento é deletado."""
    mock_collection = AsyncMock()
    mock_result = MagicMock(deleted_count=0)
    mock_collection.delete_one = AsyncMock(return_value=mock_result)

    with patch.object(
        CentralAjudaMongo, "get_collection", new_callable=AsyncMock
    ) as mock_get_collection:
        mock_get_collection.return_value = mock_collection
        result = await CentralAjudaMongo.excluir_solicitacao("t999")

    assert result is False


@pytest.mark.asyncio
async def test_excluir_solicitacao_returns_false_on_exception():
    """Deve retornar False em caso de exceção."""
    mock_collection = AsyncMock()
    mock_collection.delete_one = AsyncMock(side_effect=Exception("Erro DB"))

    with (
        patch.object(
            CentralAjudaMongo, "get_collection", new_callable=AsyncMock
        ) as mock_get_collection,
        patch(
            "src.infrastructure.mongo.central_ajuda_mongo.logger.error"
        ) as mock_logger,
    ):
        mock_get_collection.return_value = mock_collection
        result = await CentralAjudaMongo.excluir_solicitacao("t1")

    assert result is False
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_obter_estatisticas_returns_simplified_stats():
    """Deve retornar estatísticas simplificadas (total + por_tipo)."""
    mock_collection = AsyncMock()
    mock_collection.count_documents = AsyncMock(return_value=100)

    # Mock do aggregate para por_tipo
    mock_cursor_tipo = AsyncMock()
    mock_cursor_tipo.to_list = AsyncMock(
        return_value=[
            {"_id": "problema", "count": 60},
            {"_id": "recurso", "count": 30},
            {"_id": "elogio", "count": 10},
        ]
    )
    mock_collection.aggregate = MagicMock(return_value=mock_cursor_tipo)

    with patch.object(
        CentralAjudaMongo, "get_collection", new_callable=AsyncMock
    ) as mock_get_collection:
        mock_get_collection.return_value = mock_collection
        result = await CentralAjudaMongo.obter_estatisticas()

    assert result["total_solicitacoes"] == 100
    assert result["por_tipo"] == {"problema": 60, "recurso": 30, "elogio": 10}
    # NÃO deve ter campos obsoletos
    assert "abertos" not in result
    assert "em_andamento" not in result
    assert "resolvidos" not in result
    assert "por_prioridade" not in result
    assert "tempo_medio_resolucao_horas" not in result


@pytest.mark.asyncio
async def test_obter_estatisticas_with_year_filter():
    """Deve aplicar filtro de ano corretamente."""
    mock_collection = AsyncMock()
    mock_collection.count_documents = AsyncMock(return_value=50)

    mock_cursor_tipo = AsyncMock()
    mock_cursor_tipo.to_list = AsyncMock(
        return_value=[
            {"_id": "problema", "count": 30},
            {"_id": "recurso", "count": 20},
        ]
    )
    mock_collection.aggregate = MagicMock(return_value=mock_cursor_tipo)

    with patch.object(
        CentralAjudaMongo, "get_collection", new_callable=AsyncMock
    ) as mock_get_collection:
        mock_get_collection.return_value = mock_collection
        result = await CentralAjudaMongo.obter_estatisticas(ano=2023)

    assert result["total_solicitacoes"] == 50
    # Verificar se count_documents foi chamado com filtro de ano
    call_args = mock_collection.count_documents.call_args[0][0]
    assert "data_criacao" in call_args


@pytest.mark.asyncio
async def test_obter_estatisticas_returns_empty_on_exception():
    """Deve retornar a estrutura vazia em caso de erro."""
    mock_collection = AsyncMock()
    mock_collection.count_documents = AsyncMock(side_effect=Exception("Erro DB"))

    with (
        patch.object(
            CentralAjudaMongo, "get_collection", new_callable=AsyncMock
        ) as mock_get_collection,
        patch(
            "src.infrastructure.mongo.central_ajuda_mongo.logger.error"
        ) as mock_logger,
    ):
        mock_get_collection.return_value = mock_collection
        result = await CentralAjudaMongo.obter_estatisticas()

    assert result["total_solicitacoes"] == 0
    assert result["por_tipo"] == {}
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_obter_dados_grafico_mensal_returns_data_by_type():
    """Deve retornar dados do gráfico mensal por tipo."""
    mock_collection = AsyncMock()

    mock_cursor = AsyncMock()
    mock_cursor.to_list = AsyncMock(
        return_value=[
            {"_id": {"mes": 1, "tipo": "problema"}, "total": 10},
            {"_id": {"mes": 1, "tipo": "recurso"}, "total": 5},
            {"_id": {"mes": 2, "tipo": "problema"}, "total": 15},
        ]
    )
    mock_collection.aggregate = MagicMock(return_value=mock_cursor)

    with patch.object(
        CentralAjudaMongo, "get_collection", new_callable=AsyncMock
    ) as mock_get_collection:
        mock_get_collection.return_value = mock_collection
        result = await CentralAjudaMongo.obter_dados_grafico_mensal(2023)

    assert result["ano"] == 2023
    assert len(result["meses"]) == 12
    assert result["dados_por_tipo"]["problema"][0] == 10  # Janeiro
    assert result["dados_por_tipo"]["recurso"][0] == 5  # Janeiro
    assert result["dados_por_tipo"]["problema"][1] == 15  # Fevereiro


@pytest.mark.asyncio
async def test_obter_dados_grafico_mensal_returns_empty_on_exception():
    """Deve retornar estrutura padrão em caso de erro."""
    mock_collection = AsyncMock()
    mock_collection.aggregate = MagicMock(side_effect=Exception("Erro na agregação"))

    with (
        patch.object(
            CentralAjudaMongo, "get_collection", new_callable=AsyncMock
        ) as mock_get_collection,
        patch(
            "src.infrastructure.mongo.central_ajuda_mongo.logger.error"
        ) as mock_logger,
    ):
        mock_get_collection.return_value = mock_collection
        result = await CentralAjudaMongo.obter_dados_grafico_mensal(2023)

    assert result["dados_por_tipo"]["problema"] == [0] * 12
    assert result["dados_por_tipo"]["recurso"] == [0] * 12
    assert result["dados_por_tipo"]["elogio"] == [0] * 12
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_buscar_solicitacoes_recentes_returns_sorted_list():
    """Deve retornar solicitações ordenadas por data de criação (DESC)."""
    mock_collection = AsyncMock()

    mock_cursor = AsyncMock()
    mock_cursor.to_list = AsyncMock(
        return_value=[
            {"_id": "obj1", "id": "t1", "data_criacao": "2023-10-26T12:00:00"},
            {"_id": "obj2", "id": "t2", "data_criacao": "2023-10-25T10:00:00"},
            {"_id": "obj3", "id": "t3", "data_criacao": "2023-10-24T08:00:00"},
        ]
    )
    mock_collection.aggregate = MagicMock(return_value=mock_cursor)

    with patch.object(
        CentralAjudaMongo, "get_collection", new_callable=AsyncMock
    ) as mock_get_collection:
        mock_get_collection.return_value = mock_collection
        result = await CentralAjudaMongo.buscar_solicitacoes_recentes(3)

    assert len(result) == 3
    assert result[0]["id"] == "t1"
    assert "_id" not in result[0]  # _id deve ser removido


@pytest.mark.asyncio
async def test_buscar_solicitacoes_recentes_uses_default_limit():
    """Deve usar limite padrão de 5 se não especificado."""
    mock_collection = AsyncMock()

    mock_cursor = AsyncMock()
    mock_cursor.to_list = AsyncMock(return_value=[])
    mock_collection.aggregate = MagicMock(return_value=mock_cursor)

    with patch.object(
        CentralAjudaMongo, "get_collection", new_callable=AsyncMock
    ) as mock_get_collection:
        mock_get_collection.return_value = mock_collection
        result = await CentralAjudaMongo.buscar_solicitacoes_recentes()

    # Verificar se aggregate foi chamado com $limit: 5
    call_args = mock_collection.aggregate.call_args[0][0]
    limit_stage = [stage for stage in call_args if "$limit" in stage]
    assert len(limit_stage) > 0
    assert limit_stage[0]["$limit"] == 5


@pytest.mark.asyncio
async def test_buscar_solicitacoes_recentes_returns_empty_on_exception():
    """Deve retornar lista vazia em caso de erro."""
    mock_collection = AsyncMock()
    mock_collection.aggregate = MagicMock(side_effect=Exception("Erro DB"))

    with (
        patch.object(
            CentralAjudaMongo, "get_collection", new_callable=AsyncMock
        ) as mock_get_collection,
        patch(
            "src.infrastructure.mongo.central_ajuda_mongo.logger.error"
        ) as mock_logger,
    ):
        mock_get_collection.return_value = mock_collection
        result = await CentralAjudaMongo.buscar_solicitacoes_recentes(5)

    assert result == []
    mock_logger.assert_called_once()
