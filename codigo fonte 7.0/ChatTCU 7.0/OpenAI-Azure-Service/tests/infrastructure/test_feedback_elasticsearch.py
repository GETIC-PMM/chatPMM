import json
from unittest.mock import AsyncMock, patch

import pytest

from src.exceptions import ElasticException
from src.infrastructure.feedback_elasticsearch import (
    CAMPO_DATA,
    FeedbackElasticSearch,
    _filtros_exclusao_resolvidos,
)


@pytest.fixture
def feedback_elasticsearch():
    """
    Fixture que cria uma instância de FeedbackElasticSearch para testes.

    Returns:
        FeedbackElasticSearch: Instância configurada para testes
    """
    return FeedbackElasticSearch(
        elasticsearch_login="test_user",
        elasticsearch_password="test_password",
        elasticsearch_url="http://localhost:9200",
        elasticsearch_indice="test_index",
    )


@pytest.fixture
def mock_elasticsearch_response_estatisticas():
    """
    Fixture com resposta mockada de estatísticas de feedback.

    Returns:
        dict: Resposta simulada do Elasticsearch
    """
    return {
        "aggregations": {
            "feedbacks": {
                "com_reacao": {
                    "doc_count": 150,
                    "gostei": {"doc_count": 100},
                    "nao_gostei": {"doc_count": 50},
                    "ofensivos": {"doc_count": 5},
                    "inveridicos": {"doc_count": 10},
                    "nao_ajudou": {"doc_count": 20},
                    "desatualizado": {"doc_count": 15},
                    "ajudou": {"doc_count": 80},
                    "clara": {"doc_count": 70},
                    "exata": {"doc_count": 60},
                    "atualizada": {"doc_count": 75},
                    "outra": {"doc_count": 10},
                    "ponto_critico": {"doc_count": 8},
                }
            }
        }
    }


@pytest.fixture
def mock_elasticsearch_response_grafico_mensal():
    """
    Fixture com resposta mockada de gráfico mensal de feedback.

    Returns:
        dict: Resposta simulada do Elasticsearch com dados mensais
    """
    return {
        "aggregations": {
            "por_mes": {
                "meses": {
                    "por_mes": {
                        "buckets": [
                            {
                                "key_as_string": "1",
                                "doc_count": 30,
                                "gostei": {"doc_count": 20},
                                "nao_gostei": {"doc_count": 10},
                            },
                            {
                                "key_as_string": "2",
                                "doc_count": 25,
                                "gostei": {"doc_count": 15},
                                "nao_gostei": {"doc_count": 10},
                            },
                        ]
                    }
                }
            }
        }
    }


@pytest.fixture
def mock_elasticsearch_response_listagem():
    """
    Fixture com resposta mockada de listagem de feedbacks.

    Returns:
        dict: Resposta simulada do Elasticsearch com hits
    """
    return {
        "hits": {
            "total": {"value": 100},
            "hits": [
                {
                    "_id": "chat_123",
                    "_source": {
                        "chat": {"usuario": "user1", "titulo": "Chat sobre processo"},
                    },
                    "inner_hits": {
                        "mensagens": {
                            "hits": {
                                "hits": [
                                    {
                                        "_source": {
                                            "mensagens": {
                                                "codigo": "msg_456",
                                                "conteudo": "Resposta do assistente",
                                                "data_envio": "2024-01-15 10:30:00",
                                                "feedback": {
                                                    "reacao": "LIKED",
                                                    "conteudo": "Muito útil!",
                                                    "data_envio": "2024-01-15 11:00:00",
                                                    "ajudou": True,
                                                    "clara": True,
                                                },
                                            }
                                        }
                                    }
                                ]
                            }
                        }
                    },
                },
            ],
        }
    }


@pytest.fixture
def mock_elasticsearch_response_grafico_barras():
    """
    Fixture com resposta mockada de gráfico de barras de feedback.

    Returns:
        dict: Resposta simulada com agregações por tipo de reação e motivos
    """
    return {
        "aggregations": {
            "feedbacks": {
                "por_reacao": {
                    "tipo_reacao": {
                        "buckets": [
                            {
                                "key": "LIKED",
                                "doc_count": 60,
                                "ajudou": {"doc_count": 45},
                                "clara": {"doc_count": 40},
                                "exata": {"doc_count": 35},
                                "atualizada": {"doc_count": 30},
                                "outra": {"doc_count": 5},
                            },
                            {
                                "key": "DISLIKED",
                                "doc_count": 40,
                                "ofensivo": {"doc_count": 5},
                                "inveridico": {"doc_count": 10},
                                "nao_ajudou": {"doc_count": 15},
                                "desatualizado": {"doc_count": 10},
                                "outra": {"doc_count": 5},
                            },
                        ]
                    }
                }
            }
        }
    }


class TestFiltrosExclusaoResolvidos:
    """Testa a função auxiliar _filtros_exclusao_resolvidos."""

    def test_filtros_exclusao_resolvidos_com_ids(self):
        """
        Testa criação de filtros de exclusão com IDs fornecidos.

        Valida que a função gera corretamente os filtros must_not
        para excluir feedbacks resolvidos no MongoDB.
        """
        ids_resolvidos = [
            {"chat_id": "chat_1", "mensagem_id": "msg_1"},
            {"chat_id": "chat_2", "mensagem_id": "msg_2"},
        ]

        filtros = _filtros_exclusao_resolvidos(ids_resolvidos)

        assert len(filtros) == 2
        assert filtros[0]["bool"]["must"][0] == {"term": {"_id": "chat_1"}}
        assert filtros[0]["bool"]["must"][1] == {"term": {"mensagens.codigo": "msg_1"}}
        assert filtros[1]["bool"]["must"][0] == {"term": {"_id": "chat_2"}}
        assert filtros[1]["bool"]["must"][1] == {"term": {"mensagens.codigo": "msg_2"}}

    def test_filtros_exclusao_resolvidos_lista_vazia(self):
        """
        Testa criação de filtros com lista vazia.

        Valida que uma lista vazia retorna uma lista vazia de filtros.
        """
        filtros = _filtros_exclusao_resolvidos([])
        assert filtros == []


class TestBuscarEstatisticasFeedback:
    """Testa o método buscar_estatisticas_feedback."""

    @pytest.mark.asyncio
    async def test_buscar_estatisticas_sem_ano(
        self, feedback_elasticsearch, mock_elasticsearch_response_estatisticas
    ):
        """
        Testa busca de estatísticas sem filtro de ano.

        Valida que a query é construída corretamente e retorna
        as estatísticas esperadas de todos os períodos.
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_estatisticas),
        ) as mock_query:
            resultado = await feedback_elasticsearch.buscar_estatisticas_feedback()

            # Verifica que a query foi chamada
            mock_query.assert_called_once()
            args = mock_query.call_args

            # Valida estrutura da query
            query = json.loads(args[0][1])
            assert query["size"] == 0
            assert query["query"]["nested"]["path"] == "mensagens"

            # Valida que não tem filtro de ano
            must_filters = query["query"]["nested"]["query"]["bool"]["must"]
            assert len(must_filters) == 1
            assert must_filters[0] == {"term": {"mensagens.papel": "ASSISTANT"}}

            # Valida resultado
            assert resultado == mock_elasticsearch_response_estatisticas

    @pytest.mark.asyncio
    async def test_buscar_estatisticas_com_ano(
        self, feedback_elasticsearch, mock_elasticsearch_response_estatisticas
    ):
        """
        Testa busca de estatísticas com filtro de ano específico.

        Valida que o filtro de range é adicionado corretamente
        para limitar as estatísticas ao ano informado.
        """
        ano = 2024

        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_estatisticas),
        ) as mock_query:
            resultado = await feedback_elasticsearch.buscar_estatisticas_feedback(ano)

            # Valida query
            query = json.loads(mock_query.call_args[0][1])
            must_filters = query["query"]["nested"]["query"]["bool"]["must"]

            # Verifica filtro de ano
            assert len(must_filters) == 2
            range_filter = must_filters[1]
            assert "range" in range_filter
            assert range_filter["range"][CAMPO_DATA]["gte"] == "2024-01-01"
            assert range_filter["range"][CAMPO_DATA]["lte"] == "2024-12-31"

            assert resultado == mock_elasticsearch_response_estatisticas

    @pytest.mark.asyncio
    async def test_buscar_estatisticas_erro_elasticsearch(self, feedback_elasticsearch):
        """
        Testa tratamento de erro ao buscar estatísticas.

        Valida que exceções do Elasticsearch são capturadas
        e convertidas em ElasticException apropriadas.
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(side_effect=Exception("Conexão falhou")),
        ):
            with pytest.raises(ElasticException) as exc_info:
                await feedback_elasticsearch.buscar_estatisticas_feedback()

            assert "Erro ao buscar estatísticas de feedback" in str(exc_info.value)


class TestBuscarGraficoMensalFeedback:
    """Testa o método buscar_grafico_mensal_feedback."""

    @pytest.mark.asyncio
    async def test_buscar_grafico_mensal_success(
        self, feedback_elasticsearch, mock_elasticsearch_response_grafico_mensal
    ):
        """
        Testa busca de gráfico mensal com sucesso.

        Valida que a query contém filtros de data corretos
        e retorna agregações mensais esperadas.
        """
        ano = 2024

        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_grafico_mensal),
        ) as mock_query:
            resultado = await feedback_elasticsearch.buscar_grafico_mensal_feedback(ano)

            # Valida query
            query = json.loads(mock_query.call_args[0][1])

            # Verifica agregação nested
            assert "por_mes" in query["aggs"]
            assert query["aggs"]["por_mes"]["nested"]["path"] == "mensagens"

            # Verifica filtro de range com ano
            filter_query = query["aggs"]["por_mes"]["aggs"]["meses"]["filter"]["bool"][
                "must"
            ]
            range_filter = next(f for f in filter_query if "range" in f)
            assert range_filter["range"][CAMPO_DATA]["gte"] == "2024-01-01 00:00:00"
            assert range_filter["range"][CAMPO_DATA]["lte"] == "2024-12-31 23:59:59"

            assert resultado == mock_elasticsearch_response_grafico_mensal

    @pytest.mark.asyncio
    async def test_buscar_grafico_mensal_erro(self, feedback_elasticsearch):
        """
        Testa tratamento de erro ao buscar gráfico mensal.

        Valida que exceções são convertidas em ElasticException.
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(side_effect=Exception("Erro de rede")),
        ):
            with pytest.raises(ElasticException) as exc_info:
                await feedback_elasticsearch.buscar_grafico_mensal_feedback(2024)

            assert "Erro ao buscar gráfico mensal de feedback" in str(exc_info.value)


class TestBuscarTodosFeedbacks:
    """Testa o método buscar_todos_feedbacks com diversos filtros."""

    @pytest.mark.asyncio
    async def test_buscar_todos_feedbacks_sem_filtros(
        self, feedback_elasticsearch, mock_elasticsearch_response_listagem
    ):
        """
        Testa busca de feedbacks sem filtros adicionais.

        Valida query básica apenas com filtro de papel ASSISTANT
        e exclusão de reações vazias.
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_listagem),
        ) as mock_query:
            resultado = await feedback_elasticsearch.buscar_todos_feedbacks()

            query = json.loads(mock_query.call_args[0][1])

            # Valida filtros básicos
            must_filters = query["query"]["nested"]["query"]["bool"]["must"]
            assert {"term": {"mensagens.papel": "ASSISTANT"}} in must_filters

            must_not_filters = query["query"]["nested"]["query"]["bool"]["must_not"]
            assert {"term": {"mensagens.feedback.reacao": ""}} in must_not_filters

            # Valida paginação padrão
            assert query["size"] == 20
            assert query["from"] == 0

            assert resultado == mock_elasticsearch_response_listagem

    @pytest.mark.asyncio
    async def test_buscar_todos_feedbacks_com_reacao(
        self, feedback_elasticsearch, mock_elasticsearch_response_listagem
    ):
        """
        Testa busca de feedbacks filtrados por reação (LIKED/DISLIKED).

        Valida que o filtro de reação é adicionado corretamente.
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_listagem),
        ) as mock_query:
            await feedback_elasticsearch.buscar_todos_feedbacks(reacao="LIKED")

            query = json.loads(mock_query.call_args[0][1])
            must_filters = query["query"]["nested"]["query"]["bool"]["must"]

            assert {"term": {"mensagens.feedback.reacao": "LIKED"}} in must_filters

    @pytest.mark.asyncio
    async def test_buscar_todos_feedbacks_com_motivo(
        self, feedback_elasticsearch, mock_elasticsearch_response_listagem
    ):
        """
        Testa busca de feedbacks filtrados por motivo específico.

        Valida que o filtro de motivo (ajudou, clara, etc.) é aplicado.
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_listagem),
        ) as mock_query:
            await feedback_elasticsearch.buscar_todos_feedbacks(motivo="ajudou")

            query = json.loads(mock_query.call_args[0][1])
            must_filters = query["query"]["nested"]["query"]["bool"]["must"]

            assert {"term": {"mensagens.feedback.ajudou": True}} in must_filters

    @pytest.mark.asyncio
    async def test_buscar_todos_feedbacks_com_texto_pesquisa(
        self, feedback_elasticsearch, mock_elasticsearch_response_listagem
    ):
        """
        Testa busca de feedbacks com texto de pesquisa.

        Valida que o filtro de match no conteúdo do feedback é aplicado.
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_listagem),
        ) as mock_query:
            await feedback_elasticsearch.buscar_todos_feedbacks(
                texto_pesquisa="muito útil"
            )

            query = json.loads(mock_query.call_args[0][1])
            must_filters = query["query"]["nested"]["query"]["bool"]["must"]

            match_filter = next(f for f in must_filters if "match" in f)
            assert match_filter["match"]["mensagens.feedback.conteudo"] == "muito útil"

    @pytest.mark.asyncio
    async def test_buscar_todos_feedbacks_situacao_critico(
        self, feedback_elasticsearch, mock_elasticsearch_response_listagem
    ):
        """
        Testa busca de feedbacks com situação 'critico'.

        Valida que apenas feedbacks marcados como ponto crítico são retornados.
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_listagem),
        ) as mock_query:
            await feedback_elasticsearch.buscar_todos_feedbacks(situacao="critico")

            query = json.loads(mock_query.call_args[0][1])
            must_filters = query["query"]["nested"]["query"]["bool"]["must"]

            assert {"term": {"mensagens.feedback.ponto_critico": True}} in must_filters

    @pytest.mark.asyncio
    async def test_buscar_todos_feedbacks_situacao_em_analise(
        self, feedback_elasticsearch, mock_elasticsearch_response_listagem
    ):
        """
        Testa busca de feedbacks com situação 'em_analise'.

        Valida filtros para feedbacks não críticos mas já analisados,
        excluindo resolvidos.
        """
        ids_resolvidos = [{"chat_id": "chat_1", "mensagem_id": "msg_1"}]

        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_listagem),
        ) as mock_query:
            await feedback_elasticsearch.buscar_todos_feedbacks(
                situacao="em_analise", ids_resolvidos=ids_resolvidos
            )

            query = json.loads(mock_query.call_args[0][1])
            must_filters = query["query"]["nested"]["query"]["bool"]["must"]
            must_not_filters = query["query"]["nested"]["query"]["bool"]["must_not"]

            # Verifica que não é ponto crítico
            assert {"term": {"mensagens.feedback.ponto_critico": False}} in must_filters

            # Verifica que tem observações
            assert {
                "exists": {"field": "mensagens.feedback.observacoes_ponto_critico"}
            } in must_filters

            # Verifica exclusão de resolvidos
            assert len(must_not_filters) >= 2

    @pytest.mark.asyncio
    async def test_buscar_todos_feedbacks_situacao_nao_analisado(
        self, feedback_elasticsearch, mock_elasticsearch_response_listagem
    ):
        """
        Testa busca de feedbacks com situação 'nao_analisado'.

        Valida filtros para feedbacks não críticos e não analisados,
        excluindo resolvidos.
        """
        ids_resolvidos = [{"chat_id": "chat_1", "mensagem_id": "msg_1"}]

        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_listagem),
        ) as mock_query:
            await feedback_elasticsearch.buscar_todos_feedbacks(
                situacao="nao_analisado", ids_resolvidos=ids_resolvidos
            )

            query = json.loads(mock_query.call_args[0][1])
            must_filters = query["query"]["nested"]["query"]["bool"]["must"]
            must_not_filters = query["query"]["nested"]["query"]["bool"]["must_not"]

            # Verifica que não é ponto crítico
            assert {"term": {"mensagens.feedback.ponto_critico": False}} in must_filters

            # Verifica que NÃO tem observações (not analyzed)
            bool_filter = next(
                f for f in must_not_filters if isinstance(f.get("bool"), dict)
            )
            assert "exists" in bool_filter["bool"]["must"][0]

    @pytest.mark.asyncio
    async def test_buscar_todos_feedbacks_situacao_resolvido(
        self, feedback_elasticsearch, mock_elasticsearch_response_listagem
    ):
        """
        Testa busca de feedbacks com situação 'resolvido'.

        Valida que apenas feedbacks presentes na lista de IDs resolvidos
        do MongoDB são incluídos.
        """
        ids_resolvidos = [
            {"chat_id": "chat_1", "mensagem_id": "msg_1"},
            {"chat_id": "chat_2", "mensagem_id": "msg_2"},
        ]

        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_listagem),
        ) as mock_query:
            await feedback_elasticsearch.buscar_todos_feedbacks(
                situacao="resolvido", ids_resolvidos=ids_resolvidos
            )

            query = json.loads(mock_query.call_args[0][1])
            must_filters = query["query"]["nested"]["query"]["bool"]["must"]

            # Encontra o filtro bool com should
            bool_filter = next(
                f for f in must_filters if "bool" in f and "should" in f["bool"]
            )

            assert bool_filter["bool"]["minimum_should_match"] == 1
            assert len(bool_filter["bool"]["should"]) == 2

    @pytest.mark.asyncio
    async def test_buscar_todos_feedbacks_situacao_resolvido_sem_ids(
        self, feedback_elasticsearch, mock_elasticsearch_response_listagem
    ):
        """
        Testa busca de feedbacks resolvidos sem IDs fornecidos.

        Valida que um filtro impossível é aplicado para retornar
        conjunto vazio quando não há IDs resolvidos.
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_listagem),
        ) as mock_query:
            await feedback_elasticsearch.buscar_todos_feedbacks(situacao="resolvido")

            query = json.loads(mock_query.call_args[0][1])
            must_filters = query["query"]["nested"]["query"]["bool"]["must"]

            # Verifica filtro impossível
            assert {"term": {"_id": "__nenhum__"}} in must_filters

    @pytest.mark.asyncio
    async def test_buscar_todos_feedbacks_com_ids_autorizacao(
        self, feedback_elasticsearch, mock_elasticsearch_response_listagem
    ):
        """
        Testa busca de feedbacks com filtro de autorização de acesso.

        Valida que apenas feedbacks autorizados são retornados.
        """
        ids_autorizacao = [
            {"chat_id": "chat_1", "mensagem_id": "msg_1"},
            {"chat_id": "chat_2", "mensagem_id": "msg_2"},
        ]

        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_listagem),
        ) as mock_query:
            await feedback_elasticsearch.buscar_todos_feedbacks(
                ids_autorizacao=ids_autorizacao
            )

            query = json.loads(mock_query.call_args[0][1])
            must_filters = query["query"]["nested"]["query"]["bool"]["must"]

            # Encontra filtro de autorização
            bool_filter = next(
                (f for f in must_filters if "bool" in f and "should" in f["bool"]),
                None,
            )

            assert bool_filter is not None
            assert len(bool_filter["bool"]["should"]) == 2

    @pytest.mark.asyncio
    async def test_buscar_todos_feedbacks_com_range_data(
        self, feedback_elasticsearch, mock_elasticsearch_response_listagem
    ):
        """
        Testa busca de feedbacks com filtro de período (data início/fim).

        Valida que o filtro de range é aplicado corretamente
        com timezone -03:00 (Brasília).
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_listagem),
        ) as mock_query:
            await feedback_elasticsearch.buscar_todos_feedbacks(
                data_inicio="2024-01-01", data_fim="2024-12-31"
            )

            query = json.loads(mock_query.call_args[0][1])
            must_filters = query["query"]["nested"]["query"]["bool"]["must"]

            range_filter = next(f for f in must_filters if "range" in f)
            assert (
                range_filter["range"]["mensagens.feedback.data_envio"]["gte"]
                == "2024-01-01 00:00:00"
            )
            assert (
                range_filter["range"]["mensagens.feedback.data_envio"]["lte"]
                == "2024-12-31 23:59:59"
            )
            assert (
                range_filter["range"]["mensagens.feedback.data_envio"]["format"]
                == "yyyy-MM-dd HH:mm:ss"
            )
            assert (
                range_filter["range"]["mensagens.feedback.data_envio"]["time_zone"]
                == "-03:00"
            )

    @pytest.mark.asyncio
    async def test_buscar_todos_feedbacks_paginacao(
        self, feedback_elasticsearch, mock_elasticsearch_response_listagem
    ):
        """
        Testa busca de feedbacks com paginação customizada.

        Valida cálculo correto de offset e limit para páginas.
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_listagem),
        ) as mock_query:
            await feedback_elasticsearch.buscar_todos_feedbacks(pagina=3, por_pagina=50)

            query = json.loads(mock_query.call_args[0][1])

            assert query["size"] == 50
            assert query["from"] == 100  # (3-1) * 50

    @pytest.mark.asyncio
    async def test_buscar_todos_feedbacks_ordenacao_por_data(
        self, feedback_elasticsearch, mock_elasticsearch_response_listagem
    ):
        """
        Testa busca de feedbacks com ordenação por data (descendente).

        Valida sort duplo: primeiro por feedback.data_envio,
        depois por mensagens.data_envio (compatibilidade com registros antigos).
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_listagem),
        ) as mock_query:
            await feedback_elasticsearch.buscar_todos_feedbacks(
                ordenar_por="data_envio", ordem="desc"
            )

            query = json.loads(mock_query.call_args[0][1])

            # Verifica sort externo (documento)
            assert len(query["sort"]) == 2
            assert "mensagens.feedback.data_envio" in query["sort"][0]
            assert query["sort"][0]["mensagens.feedback.data_envio"]["order"] == "desc"
            assert CAMPO_DATA in query["sort"][1]

            # Verifica inner_hits sort
            inner_hits_sort = query["query"]["nested"]["inner_hits"]["sort"]
            assert len(inner_hits_sort) == 2

    @pytest.mark.asyncio
    async def test_buscar_todos_feedbacks_ordenacao_por_reacao(
        self, feedback_elasticsearch, mock_elasticsearch_response_listagem
    ):
        """
        Testa busca de feedbacks com ordenação por reação.

        Valida que a ordenação usa o campo de reação ao invés de data.
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_listagem),
        ) as mock_query:
            await feedback_elasticsearch.buscar_todos_feedbacks(
                ordenar_por="reacao", ordem="asc"
            )

            query = json.loads(mock_query.call_args[0][1])

            # Verifica sort por reação
            assert len(query["sort"]) == 1
            assert "mensagens.feedback.reacao" in query["sort"][0]
            assert query["sort"][0]["mensagens.feedback.reacao"]["order"] == "asc"

    @pytest.mark.asyncio
    async def test_buscar_todos_feedbacks_erro(self, feedback_elasticsearch):
        """
        Testa tratamento de erro ao buscar todos os feedbacks.

        Valida que exceções são convertidas em ElasticException.
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(side_effect=Exception("Timeout")),
        ):
            with pytest.raises(ElasticException) as exc_info:
                await feedback_elasticsearch.buscar_todos_feedbacks()

            assert "Erro ao buscar feedbacks no Elasticsearch" in str(exc_info.value)


class TestBuscarGraficoBarraFeedback:
    """Testa o método buscar_grafico_barra_feedback."""

    @pytest.mark.asyncio
    async def test_buscar_grafico_barras_mes_completo(
        self, feedback_elasticsearch, mock_elasticsearch_response_grafico_barras
    ):
        """
        Testa busca de gráfico de barras para um mês específico.

        Valida agregações por tipo de reação e seus respectivos motivos,
        retornando estrutura formatada com descrições.
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_grafico_barras),
        ) as mock_query:
            resultado = await feedback_elasticsearch.buscar_grafico_barra_feedback(
                ano=2024, mes=3
            )

            # Valida query
            query = json.loads(mock_query.call_args[0][1])

            # Verifica filtro de range para março/2024
            must_filters = query["query"]["nested"]["query"]["bool"]["must"]
            range_filter = next(f for f in must_filters if "range" in f)

            assert range_filter["range"][CAMPO_DATA]["gte"] == "2024-03-01 00:00:00"
            assert range_filter["range"][CAMPO_DATA]["lte"] == "2024-03-31 23:59:59"

            # Valida estrutura do resultado
            assert resultado["ano"] == 2024
            assert resultado["mes"] == 3
            assert resultado["reacao_filtro"] is None

            # Valida motivos LIKED
            assert "ajudou" in resultado["motivos_liked"]
            assert resultado["motivos_liked"]["ajudou"]["count"] == 45
            assert "descricao" in resultado["motivos_liked"]["ajudou"]

            # Valida motivos DISLIKED
            assert "ofensivo" in resultado["motivos_disliked"]
            assert resultado["motivos_disliked"]["ofensivo"]["count"] == 5
            assert "descricao" in resultado["motivos_disliked"]["ofensivo"]

    @pytest.mark.asyncio
    async def test_buscar_grafico_barras_com_filtro_reacao(
        self, feedback_elasticsearch, mock_elasticsearch_response_grafico_barras
    ):
        """
        Testa busca de gráfico de barras filtrado por reação específica.

        Valida que o filtro de reação é aplicado na query.
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_grafico_barras),
        ) as mock_query:
            resultado = await feedback_elasticsearch.buscar_grafico_barra_feedback(
                ano=2024, mes=6, reacao="LIKED"
            )

            query = json.loads(mock_query.call_args[0][1])
            must_filters = query["query"]["nested"]["query"]["bool"]["must"]

            assert {"term": {"mensagens.feedback.reacao": "LIKED"}} in must_filters
            assert resultado["reacao_filtro"] == "LIKED"

    @pytest.mark.asyncio
    async def test_buscar_grafico_barras_fevereiro_ano_bissexto(
        self, feedback_elasticsearch, mock_elasticsearch_response_grafico_barras
    ):
        """
        Testa busca de gráfico para fevereiro em ano bissexto.

        Valida cálculo correto do último dia (29 em 2024).
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_grafico_barras),
        ) as mock_query:
            await feedback_elasticsearch.buscar_grafico_barra_feedback(
                ano=2024,
                mes=2,  # Ano bissexto
            )

            query = json.loads(mock_query.call_args[0][1])
            must_filters = query["query"]["nested"]["query"]["bool"]["must"]
            range_filter = next(f for f in must_filters if "range" in f)

            # 2024 é bissexto, fevereiro tem 29 dias
            assert range_filter["range"][CAMPO_DATA]["lte"] == "2024-02-29 23:59:59"

    @pytest.mark.asyncio
    async def test_buscar_grafico_barras_fevereiro_ano_normal(
        self, feedback_elasticsearch, mock_elasticsearch_response_grafico_barras
    ):
        """
        Testa busca de gráfico para fevereiro em ano não bissexto.

        Valida cálculo correto do último dia (28 em 2023).
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_elasticsearch_response_grafico_barras),
        ) as mock_query:
            await feedback_elasticsearch.buscar_grafico_barra_feedback(
                ano=2023,
                mes=2,  # Ano não bissexto
            )

            query = json.loads(mock_query.call_args[0][1])
            must_filters = query["query"]["nested"]["query"]["bool"]["must"]
            range_filter = next(f for f in must_filters if "range" in f)

            # 2023 não é bissexto, fevereiro tem 28 dias
            assert range_filter["range"][CAMPO_DATA]["lte"] == "2023-02-28 23:59:59"

    @pytest.mark.asyncio
    async def test_buscar_grafico_barras_erro(self, feedback_elasticsearch):
        """
        Testa tratamento de erro ao buscar gráfico de barras.

        Valida que exceções são convertidas em ElasticException.
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(side_effect=Exception("Erro na agregação")),
        ):
            with pytest.raises(ElasticException) as exc_info:
                await feedback_elasticsearch.buscar_grafico_barra_feedback(
                    ano=2024, mes=1
                )

            assert "Erro ao buscar gráfico de barras de feedback" in str(exc_info.value)


class TestAtualizarFeedback:
    """Testa o método atualizar_feedback."""

    @pytest.mark.asyncio
    async def test_atualizar_feedback_success_updated(self, feedback_elasticsearch):
        """
        Testa atualização de feedback com sucesso (resultado 'updated').

        Valida construção do script Painless e parâmetros,
        retornando True quando documento é atualizado.
        """
        mock_response = {"result": "updated"}

        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_response),
        ) as mock_query:
            resultado = await feedback_elasticsearch.atualizar_feedback(
                chat_id="chat_123",
                cod_mensagem="msg_456",
                atualizacoes={
                    "ponto_critico": True,
                    "observacoes_ponto_critico": "Necessita revisão urgente",
                },
            )

            # Valida chamada
            mock_query.assert_called_once()
            args = mock_query.call_args

            # Verifica tipo de query
            assert args[0][0] == "_update/chat_123?refresh=wait_for"
            assert args[1]["req_tipo"] == "post"

            # Valida script
            query = json.loads(args[0][1])
            assert "script" in query
            assert query["script"]["lang"] == "painless"
            assert "cod_mensagem" in query["script"]["params"]
            assert query["script"]["params"]["cod_mensagem"] == "msg_456"
            assert "param_ponto_critico" in query["script"]["params"]
            assert query["script"]["params"]["param_ponto_critico"] is True

            # Verifica que script contém atualização dos campos
            script_source = query["script"]["source"]
            assert (
                "msg.feedback.ponto_critico = params.param_ponto_critico;"
                in script_source
            )
            assert (
                "msg.feedback.observacoes_ponto_critico = params.param_observacoes_ponto_critico;"
                in script_source
            )

            assert resultado is True

    @pytest.mark.asyncio
    async def test_atualizar_feedback_noop(self, feedback_elasticsearch):
        """
        Testa atualização que não modifica nada (resultado 'noop').

        Valida que retorna True mesmo quando valores são idênticos.
        """
        mock_response = {"result": "noop"}

        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_response),
        ):
            resultado = await feedback_elasticsearch.atualizar_feedback(
                chat_id="chat_123",
                cod_mensagem="msg_456",
                atualizacoes={"ponto_critico": False},
            )

            assert resultado is True

    @pytest.mark.asyncio
    async def test_atualizar_feedback_not_found(self, feedback_elasticsearch):
        """
        Testa atualização quando documento não existe.

        Valida que retorna False e loga erro apropriado.
        """
        mock_response = {"result": "not_found"}

        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_response),
        ):
            resultado = await feedback_elasticsearch.atualizar_feedback(
                chat_id="chat_inexistente",
                cod_mensagem="msg_999",
                atualizacoes={"ponto_critico": True},
            )

            assert resultado is False

    @pytest.mark.asyncio
    async def test_atualizar_feedback_resultado_inesperado(
        self, feedback_elasticsearch
    ):
        """
        Testa atualização com resultado inesperado do Elasticsearch.

        Valida que retorna False e loga warning para resultados não mapeados.
        """
        mock_response = {"result": "unknown_status"}

        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_response),
        ):
            resultado = await feedback_elasticsearch.atualizar_feedback(
                chat_id="chat_123",
                cod_mensagem="msg_456",
                atualizacoes={"ponto_critico": True},
            )

            assert resultado is False

    @pytest.mark.asyncio
    async def test_atualizar_feedback_multiplos_campos(self, feedback_elasticsearch):
        """
        Testa atualização de múltiplos campos simultaneamente.

        Valida que todos os campos são incluídos no script Painless.
        """
        mock_response = {"result": "updated"}

        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_response),
        ) as mock_query:
            await feedback_elasticsearch.atualizar_feedback(
                chat_id="chat_123",
                cod_mensagem="msg_456",
                atualizacoes={
                    "ponto_critico": True,
                    "observacoes_ponto_critico": "Análise completa",
                    "resolvido": True,
                    "data_resolucao": "2024-04-14 10:30:00",
                },
            )

            query = json.loads(mock_query.call_args[0][1])
            params = query["script"]["params"]

            # Verifica todos os parâmetros
            assert params["param_ponto_critico"] is True
            assert params["param_observacoes_ponto_critico"] == "Análise completa"
            assert params["param_resolvido"] is True
            assert params["param_data_resolucao"] == "2024-04-14 10:30:00"

            # Verifica script
            script_source = query["script"]["source"]
            assert "msg.feedback.ponto_critico" in script_source
            assert "msg.feedback.observacoes_ponto_critico" in script_source
            assert "msg.feedback.resolvido" in script_source
            assert "msg.feedback.data_resolucao" in script_source

    @pytest.mark.asyncio
    async def test_atualizar_feedback_erro_elasticsearch(self, feedback_elasticsearch):
        """
        Testa tratamento de erro ao atualizar feedback.

        Valida que exceções do Elasticsearch são convertidas
        em ElasticException com mensagem apropriada.
        """
        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(side_effect=Exception("Conexão timeout")),
        ):
            with pytest.raises(ElasticException) as exc_info:
                await feedback_elasticsearch.atualizar_feedback(
                    chat_id="chat_123",
                    cod_mensagem="msg_456",
                    atualizacoes={"ponto_critico": True},
                )

            assert "Erro ao atualizar feedback no Elasticsearch" in str(exc_info.value)
            assert "Conexão timeout" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_atualizar_feedback_refresh_wait_for(self, feedback_elasticsearch):
        """
        Testa que atualização usa refresh=wait_for.

        Valida que o parâmetro de refresh está presente na URL
        para garantir visibilidade imediata das mudanças.
        """
        mock_response = {"result": "updated"}

        with patch.object(
            feedback_elasticsearch,
            "elasticsearch_query",
            new=AsyncMock(return_value=mock_response),
        ) as mock_query:
            await feedback_elasticsearch.atualizar_feedback(
                chat_id="chat_123",
                cod_mensagem="msg_456",
                atualizacoes={"ponto_critico": True},
            )

            # Verifica URL com refresh
            tipo_query = mock_query.call_args[0][0]
            assert tipo_query == "_update/chat_123?refresh=wait_for"
