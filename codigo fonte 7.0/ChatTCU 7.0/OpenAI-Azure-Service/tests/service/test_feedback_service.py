import logging
from datetime import datetime
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import HTTPException

from src.domain.reacao_enum import ReacaoEnum
from src.domain.schemas import (
    DadosGraficoMensalFeedback,
    EstatisticasFeedback,
    HistoricoOut,
    ItemListagemFeedback,
    ListagemFeedback,
    ReagirInput,
)
from src.service.feedback_service import (
    ANO_MINIMO,
    _identificar_motivo_feedback,
    _identificar_motivo_selecionado,
    _mapear_situacao,
    _montar_lista_feedbacks,
    _registrar_historico_feedback,
    adicionar_feedback,
    atualizar_feedback,
    buscar_mensagens_chat,
    exportar_todos_feedbacks,
    listar_todos_feedbacks,
    obter_estatisticas_feedback,
    obter_grafico_barra_feedback,
    obter_grafico_mensal_feedback,
    obter_historico_feedback,
)


@pytest.fixture
def mock_elasticsearch():
    """Fixture para mock do FeedbackElasticSearch."""
    with patch("src.service.feedback_service.FeedbackElasticSearch") as mock_es_class:
        mock_es = AsyncMock()
        mock_es_class.return_value = mock_es
        yield mock_es


@pytest.fixture
def mock_metadata_mongo():
    """Fixture para mock do FeedbackMetadataMongo."""
    with patch("src.service.feedback_service.FeedbackMetadataMongo") as mock_mongo:
        yield mock_mongo


@pytest.fixture
def reagir_input_valido():
    """Fixture para ReagirInput válido."""
    return ReagirInput(
        reacao=ReacaoEnum.LIKED.value,
        conteudo="Ótima resposta!",
        ajudou=True,
    )


@pytest.fixture
def reagir_input_invalido():
    """Fixture para ReagirInput com reação inválida."""
    return ReagirInput(
        reacao="INVALID",
        conteudo="Test",
    )


# =============================================================================
# TESTES PARA _identificar_motivo_selecionado
# =============================================================================


class TestIdentificarMotivoSelecionado:
    """Testes para a função _identificar_motivo_selecionado."""

    def test_identifica_motivo_ajudou(self):
        """Testa identificação do motivo 'ajudou'."""
        entrada = ReagirInput(reacao="LIKED", conteudo="", ajudou=True)
        assert _identificar_motivo_selecionado(entrada) == "ajudou"

    def test_identifica_motivo_clara(self):
        """Testa identificação do motivo 'clara'."""
        entrada = ReagirInput(reacao="LIKED", conteudo="", clara=True)
        assert _identificar_motivo_selecionado(entrada) == "clara"

    def test_identifica_motivo_atualizada(self):
        """Testa identificação do motivo 'atualizada'."""
        entrada = ReagirInput(reacao="LIKED", conteudo="", atualizada=True)
        assert _identificar_motivo_selecionado(entrada) == "atualizada"

    def test_identifica_motivo_exata(self):
        """Testa identificação do motivo 'exata'."""
        entrada = ReagirInput(reacao="LIKED", conteudo="", exata=True)
        assert _identificar_motivo_selecionado(entrada) == "exata"

    def test_identifica_motivo_ofensivo(self):
        """Testa identificação do motivo 'ofensivo'."""
        entrada = ReagirInput(reacao="DISLIKED", conteudo="", ofensivo=True)
        assert _identificar_motivo_selecionado(entrada) == "ofensivo"

    def test_identifica_motivo_inveridico(self):
        """Testa identificação do motivo 'inveridico'."""
        entrada = ReagirInput(reacao="DISLIKED", conteudo="", inveridico=True)
        assert _identificar_motivo_selecionado(entrada) == "inveridico"

    def test_identifica_motivo_nao_ajudou(self):
        """Testa identificação do motivo 'nao_ajudou'."""
        entrada = ReagirInput(reacao="DISLIKED", conteudo="", nao_ajudou=True)
        assert _identificar_motivo_selecionado(entrada) == "nao_ajudou"

    def test_identifica_motivo_desatualizado(self):
        """Testa identificação do motivo 'desatualizado'."""
        entrada = ReagirInput(reacao="DISLIKED", conteudo="", desatualizado=True)
        assert _identificar_motivo_selecionado(entrada) == "desatualizado"

    def test_identifica_motivo_outra(self):
        """Testa identificação do motivo 'outra'."""
        entrada = ReagirInput(reacao="LIKED", conteudo="Outro motivo", outra=True)
        assert _identificar_motivo_selecionado(entrada) == "outra"

    def test_retorna_none_quando_nenhum_motivo_selecionado(self):
        """Testa que retorna None quando nenhum motivo é selecionado."""
        entrada = ReagirInput(reacao="LIKED", conteudo="")
        assert _identificar_motivo_selecionado(entrada) is None

    def test_prioridade_motivos_multiplos(self):
        """Testa prioridade quando múltiplos motivos são selecionados (primeiro na lista)."""
        entrada = ReagirInput(
            reacao="LIKED", conteudo="", ajudou=True, clara=True, exata=True
        )
        # "ajudou" aparece primeiro na lista de motivos
        assert _identificar_motivo_selecionado(entrada) == "ajudou"


# =============================================================================
# TESTES PARA _identificar_motivo_feedback
# =============================================================================


class TestIdentificarMotivoFeedback:
    """Testes para a função _identificar_motivo_feedback."""

    def test_identifica_ofensivo(self):
        assert _identificar_motivo_feedback({"ofensivo": True}) == "ofensivo"

    def test_identifica_inveridico(self):
        assert _identificar_motivo_feedback({"inveridico": True}) == "inveridico"

    def test_identifica_desatualizado(self):
        assert _identificar_motivo_feedback({"desatualizado": True}) == "desatualizado"

    def test_identifica_nao_ajudou(self):
        assert _identificar_motivo_feedback({"nao_ajudou": True}) == "nao_ajudou"

    def test_identifica_ajudou(self):
        assert _identificar_motivo_feedback({"ajudou": True}) == "ajudou"

    def test_identifica_clara(self):
        assert _identificar_motivo_feedback({"clara": True}) == "clara"

    def test_identifica_exata(self):
        assert _identificar_motivo_feedback({"exata": True}) == "exata"

    def test_identifica_atualizada(self):
        assert _identificar_motivo_feedback({"atualizada": True}) == "atualizada"

    def test_identifica_outra(self):
        assert _identificar_motivo_feedback({"outra": True}) == "outra"

    def test_identifica_ponto_critico(self):
        assert _identificar_motivo_feedback({"ponto_critico": True}) == "ponto_critico"

    def test_retorna_sem_motivo_quando_vazio(self):
        assert _identificar_motivo_feedback({}) == "sem_motivo"

    def test_prioridade_motivos_negativos_sobre_positivos(self):
        assert (
            _identificar_motivo_feedback({"ofensivo": True, "ajudou": True})
            == "ofensivo"
        )


# =============================================================================
# TESTES PARA _mapear_situacao
# =============================================================================


class TestMapearSituacao:
    """Testes para a função _mapear_situacao."""

    def test_retorna_resolvido_quando_resolvido_true(self):
        """Testa que retorna 'resolvido' quando resolvido=True."""
        assert _mapear_situacao(False, None, True) == "resolvido"
        assert _mapear_situacao(True, "obs", True) == "resolvido"
        assert _mapear_situacao(False, "obs", True) == "resolvido"

    def test_retorna_critico_quando_ponto_critico_true_e_nao_resolvido(self):
        """Testa que retorna 'critico' quando ponto_critico=True e não resolvido."""
        assert _mapear_situacao(True, None, False) == "critico"
        assert _mapear_situacao(True, "observacao", False) == "critico"

    def test_retorna_melhoria_quando_melhoria_true(self):
        # ADICIONADO: testa novo estado melhoria
        assert _mapear_situacao(False, None, False, melhoria=True) == "melhoria"

    def test_retorna_em_analise_quando_tem_observacoes_e_nao_resolvido_nem_critico(
        self,
    ):
        assert _mapear_situacao(False, "", False) == "em_analise"
        assert _mapear_situacao(False, "alguma observação", False) == "em_analise"

    def test_retorna_nao_analisado_quando_nenhum_campo_setado(self):
        """Testa que retorna 'nao_analisado' quando nenhum campo está setado."""
        assert _mapear_situacao(False, None, False) == "nao_analisado"

    def test_resolvido_tem_maior_prioridade(self):
        """Testa que 'resolvido' tem prioridade máxima."""
        # Mesmo com ponto_critico e observações, se resolvido=True, retorna "resolvido"
        assert _mapear_situacao(True, "observação", True) == "resolvido"


# =============================================================================
# TESTES PARA adicionar_feedback
# =============================================================================


class TestAdicionarFeedback:
    """Testes para a função adicionar_feedback."""

    @pytest.mark.asyncio
    async def test_adiciona_feedback_com_sucesso(
        self, mock_elasticsearch, mock_metadata_mongo, reagir_input_valido
    ):
        """Testa adição de feedback com sucesso."""
        mock_elasticsearch.adicionar_feedback.return_value = None
        mock_metadata_mongo.criar_ou_atualizar = AsyncMock(return_value=True)

        await adicionar_feedback(
            entrada=reagir_input_valido,
            chat_id="chat123",
            cod_mensagem="msg456",
            usuario="user@test.com",
            app_origem="web",
        )

        mock_elasticsearch.adicionar_feedback.assert_called_once_with(
            entrada=reagir_input_valido, chat_id="chat123", cod_mensagem="msg456"
        )

    @pytest.mark.asyncio
    async def test_adiciona_feedback_com_autorizacao_acesso(
        self, mock_elasticsearch, mock_metadata_mongo
    ):
        """Testa adição de feedback com autorização de acesso à interação."""
        entrada = ReagirInput(
            reacao=ReacaoEnum.LIKED.value,
            conteudo="Ótimo!",
            ajudou=True,
            autoriza_acesso_interacao=True,
        )
        mock_elasticsearch.adicionar_feedback.return_value = None
        mock_metadata_mongo.criar_ou_atualizar = AsyncMock(return_value=True)

        await adicionar_feedback(
            entrada=entrada,
            chat_id="chat123",
            cod_mensagem="msg456",
            usuario="user@test.com",
            app_origem="web",
        )

        mock_metadata_mongo.criar_ou_atualizar.assert_called_once_with(
            chat_id="chat123",
            mensagem_id="msg456",
            autoriza_acesso_interacao=True,
        )

    @pytest.mark.asyncio
    async def test_adiciona_feedback_sem_autorizacao_nao_salva_mongo(
        self, mock_elasticsearch, mock_metadata_mongo
    ):
        """Testa que não salva no MongoDB quando autoriza_acesso_interacao é None."""
        entrada = ReagirInput(
            reacao=ReacaoEnum.LIKED.value,
            conteudo="Bom",
            ajudou=True,
            autoriza_acesso_interacao=None,
        )
        mock_elasticsearch.adicionar_feedback.return_value = None

        await adicionar_feedback(
            entrada=entrada,
            chat_id="chat123",
            cod_mensagem="msg456",
            usuario="user@test.com",
            app_origem="web",
        )

        mock_metadata_mongo.criar_ou_atualizar.assert_not_called()

    @pytest.mark.asyncio
    async def test_erro_quando_chat_id_vazio(self, reagir_input_valido):
        """Testa erro quando chat_id está vazio."""
        with pytest.raises(
            ValueError, match="Identificador da mensagem ou feedback inválido"
        ):
            await adicionar_feedback(
                entrada=reagir_input_valido,
                chat_id="",
                cod_mensagem="msg456",
                usuario="user@test.com",
                app_origem="web",
            )

    @pytest.mark.asyncio
    async def test_erro_quando_cod_mensagem_vazio(self, reagir_input_valido):
        """Testa erro quando cod_mensagem está vazio."""
        with pytest.raises(
            ValueError, match="Identificador da mensagem ou feedback inválido"
        ):
            await adicionar_feedback(
                entrada=reagir_input_valido,
                chat_id="chat123",
                cod_mensagem="",
                usuario="user@test.com",
                app_origem="web",
            )

    @pytest.mark.asyncio
    async def test_erro_quando_reacao_invalida(self):
        """Testa erro quando reação é inválida."""
        entrada = ReagirInput(reacao="INVALID_REACTION", conteudo="Test")

        with pytest.raises(ValueError, match="Reação inválida. Use LIKED ou DISLIKED."):
            await adicionar_feedback(
                entrada=entrada,
                chat_id="chat123",
                cod_mensagem="msg456",
                usuario="user@test.com",
                app_origem="web",
            )

    @pytest.mark.asyncio
    async def test_erro_quando_outra_sem_conteudo(self):
        """Testa erro quando 'outra' é selecionado mas conteúdo está vazio."""
        entrada = ReagirInput(reacao=ReacaoEnum.LIKED.value, conteudo="", outra=True)

        with pytest.raises(
            ValueError, match="Comentário obrigatório quando 'outra' é selecionado."
        ):
            await adicionar_feedback(
                entrada=entrada,
                chat_id="chat123",
                cod_mensagem="msg456",
                usuario="user@test.com",
                app_origem="web",
            )

    @pytest.mark.asyncio
    async def test_erro_quando_outra_com_conteudo_apenas_espacos(self):
        """Testa erro quando 'outra' é selecionado mas conteúdo tem apenas espaços."""
        entrada = ReagirInput(reacao=ReacaoEnum.LIKED.value, conteudo="   ", outra=True)

        with pytest.raises(
            ValueError, match="Comentário obrigatório quando 'outra' é selecionado."
        ):
            await adicionar_feedback(
                entrada=entrada,
                chat_id="chat123",
                cod_mensagem="msg456",
                usuario="user@test.com",
                app_origem="web",
            )


# =============================================================================
# TESTES PARA obter_estatisticas_feedback
# =============================================================================


class TestObterEstatisticasFeedback:
    """Testes para a função obter_estatisticas_feedback."""

    @pytest.fixture
    def mock_resultado_estatisticas(self):
        """Mock do resultado do Elasticsearch para estatísticas."""
        return {
            "aggregations": {
                "feedbacks": {
                    "com_reacao": {
                        "gostei": {"doc_count": 150},
                        "nao_gostei": {"doc_count": 50},
                        "ofensivos": {"doc_count": 5},
                        "inveridicos": {"doc_count": 10},
                        "nao_ajudou": {"doc_count": 20},
                        "desatualizado": {"doc_count": 15},
                        "ajudou": {"doc_count": 80},
                        "clara": {"doc_count": 40},
                        "exata": {"doc_count": 20},
                        "atualizada": {"doc_count": 10},
                        "outra": {"doc_count": 8},
                        "ponto_critico": {"doc_count": 12},
                    }
                }
            }
        }

    @pytest.mark.asyncio
    async def test_obter_estatisticas_sem_filtro_ano(
        self, mock_elasticsearch, mock_resultado_estatisticas
    ):
        mock_elasticsearch.buscar_estatisticas_feedback.return_value = (
            mock_resultado_estatisticas
        )

        resultado = await obter_estatisticas_feedback()

        assert isinstance(resultado, EstatisticasFeedback)
        assert resultado.total_gostei == 150
        assert resultado.total_nao_gostei == 50
        assert resultado.motivos_nao_gostei["ofensivos"] == 5
        assert resultado.motivos_nao_gostei["inveridicos"] == 10
        assert resultado.motivos_nao_gostei["nao_ajudou"] == 20
        assert resultado.motivos_nao_gostei["desatualizado"] == 15
        assert resultado.motivos_gostei["ajudou"] == 80
        assert resultado.motivos_gostei["clara"] == 40
        assert resultado.motivos_gostei["exata"] == 20
        assert resultado.motivos_gostei["atualizada"] == 10
        assert resultado.outras == 8
        assert resultado.pontos_criticos == 12

    @pytest.mark.asyncio
    async def test_obter_estatisticas_com_filtro_ano_valido(
        self, mock_elasticsearch, mock_resultado_estatisticas
    ):
        mock_elasticsearch.buscar_estatisticas_feedback.return_value = (
            mock_resultado_estatisticas
        )

        resultado = await obter_estatisticas_feedback(ano=2024)

        assert resultado.total_gostei == 150
        mock_elasticsearch.buscar_estatisticas_feedback.assert_called_once_with(2024)

    @pytest.mark.asyncio
    async def test_erro_quando_ano_menor_que_minimo(self):
        """Testa erro quando ano é menor que ANO_MINIMO."""
        with pytest.raises(
            ValueError,
            match="Ano inválido. Não há dados de feedback anteriores a 2020.",
        ):
            await obter_estatisticas_feedback(ano=2019)

    @pytest.mark.asyncio
    async def test_aceita_ano_igual_ao_minimo(
        self, mock_elasticsearch, mock_resultado_estatisticas
    ):
        mock_elasticsearch.buscar_estatisticas_feedback.return_value = (
            mock_resultado_estatisticas
        )

        resultado = await obter_estatisticas_feedback(ano=ANO_MINIMO)

        assert resultado is not None
        mock_elasticsearch.buscar_estatisticas_feedback.assert_called_once_with(
            ANO_MINIMO
        )


# =============================================================================
# TESTES PARA obter_grafico_mensal_feedback
# =============================================================================


class TestObterGraficoMensalFeedback:
    """Testes para a função obter_grafico_mensal_feedback."""

    @pytest.fixture
    def mock_resultado_grafico_mensal(self):
        """Mock do resultado do Elasticsearch para gráfico mensal."""
        return {
            "aggregations": {
                "por_mes": {
                    "meses": {
                        "por_mes": {
                            "buckets": [
                                {
                                    "key_as_string": "1",
                                    "gostei": {"doc_count": 10},
                                    "nao_gostei": {"doc_count": 5},
                                },
                                {
                                    "key_as_string": "2",
                                    "gostei": {"doc_count": 15},
                                    "nao_gostei": {"doc_count": 8},
                                },
                                {
                                    "key_as_string": "3",
                                    "gostei": {"doc_count": 20},
                                    "nao_gostei": {"doc_count": 10},
                                },
                            ]
                        }
                    }
                }
            }
        }

    @pytest.mark.asyncio
    async def test_obter_grafico_mensal_com_dados(
        self, mock_elasticsearch, mock_resultado_grafico_mensal
    ):
        """Testa obtenção de gráfico mensal com dados."""
        mock_elasticsearch.buscar_grafico_mensal_feedback.return_value = (
            mock_resultado_grafico_mensal
        )

        resultado = await obter_grafico_mensal_feedback(ano=2024)

        assert isinstance(resultado, DadosGraficoMensalFeedback)
        assert resultado.ano == 2024
        assert len(resultado.meses) == 3
        assert resultado.meses[0].mes == "Jan"
        assert resultado.meses[0].gostei == 10
        assert resultado.meses[0].nao_gostei == 5
        assert resultado.meses[1].mes == "Fev"
        assert resultado.meses[1].gostei == 15
        assert resultado.meses[1].nao_gostei == 8
        assert resultado.total_gostei == 45
        assert resultado.total_nao_gostei == 23

    @pytest.mark.asyncio
    async def test_obter_grafico_mensal_sem_aggregations(self, mock_elasticsearch):
        """Testa obtenção de gráfico mensal quando não há aggregations (sem dados)."""
        mock_elasticsearch.buscar_grafico_mensal_feedback.return_value = {}

        resultado = await obter_grafico_mensal_feedback(ano=2024)

        assert isinstance(resultado, DadosGraficoMensalFeedback)
        assert resultado.ano == 2024
        assert len(resultado.meses) == 12
        # Todos os meses devem ter zero
        for mes_item in resultado.meses:
            assert mes_item.gostei == 0
            assert mes_item.nao_gostei == 0
        assert resultado.total_gostei == 0
        assert resultado.total_nao_gostei == 0

    @pytest.mark.asyncio
    async def test_erro_quando_ano_menor_que_minimo(self):
        """Testa erro quando ano é menor que ANO_MINIMO."""
        with pytest.raises(
            ValueError,
            match=f"Ano deve ser maior ou igual a {ANO_MINIMO}. Não há dados de feedback anteriores a este período.",
        ):
            await obter_grafico_mensal_feedback(ano=2019)

    @pytest.mark.asyncio
    async def test_erro_quando_ano_maior_que_atual(self):
        """Testa erro quando ano é maior que o ano atual."""
        ano_atual = datetime.now().year
        ano_futuro = ano_atual + 1

        with pytest.raises(
            ValueError,
            match=f"Ano não pode ser maior que o ano atual \\({ano_atual}\\).",
        ):
            await obter_grafico_mensal_feedback(ano=ano_futuro)

    @pytest.mark.asyncio
    async def test_aceita_ano_atual(self, mock_elasticsearch):
        """Testa que aceita o ano atual."""
        ano_atual = datetime.now().year
        mock_elasticsearch.buscar_grafico_mensal_feedback.return_value = {}

        resultado = await obter_grafico_mensal_feedback(ano=ano_atual)

        assert resultado.ano == ano_atual

    @pytest.mark.asyncio
    async def test_ignora_mes_invalido(self, mock_elasticsearch):
        """Testa que ignora meses com índice inválido (fora de 1-12)."""
        resultado_mock = {
            "aggregations": {
                "por_mes": {
                    "meses": {
                        "por_mes": {
                            "buckets": [
                                {
                                    "key_as_string": "0",
                                    "gostei": {"doc_count": 10},
                                    "nao_gostei": {"doc_count": 5},
                                },
                                {
                                    "key_as_string": "13",
                                    "gostei": {"doc_count": 15},
                                    "nao_gostei": {"doc_count": 8},
                                },
                                {
                                    "key_as_string": "1",
                                    "gostei": {"doc_count": 20},
                                    "nao_gostei": {"doc_count": 10},
                                },
                            ]
                        }
                    }
                }
            }
        }
        mock_elasticsearch.buscar_grafico_mensal_feedback.return_value = resultado_mock

        resultado = await obter_grafico_mensal_feedback(ano=2024)

        # Apenas o mês 1 (Janeiro) deve ser incluído
        assert len(resultado.meses) == 1
        assert resultado.total_gostei == 20
        assert resultado.total_nao_gostei == 10


# =============================================================================
# TESTES PARA _montar_lista_feedbacks
# =============================================================================


class TestMontarListaFeedbacks:
    """Testes para a função _montar_lista_feedbacks."""

    @pytest.fixture
    def hits_mock(self):
        """Mock de hits do Elasticsearch."""
        return [
            {
                "_id": "chat123",
                "_source": {
                    "chat": {"usuario": "user1@test.com"},
                    "mensagens": [],
                },
                "inner_hits": {
                    "mensagens": {
                        "hits": {
                            "hits": [
                                {
                                    "_source": {
                                        "codigo": "msg456",
                                        "data_envio": "2024-01-15T10:00:00Z",
                                        "parametro_modelo_llm": "gpt-4",
                                        "feedback": {
                                            "reacao": "LIKED",
                                            "data_envio": "2024-01-15T10:05:00Z",
                                            "conteudo": "Ótimo!",
                                            "ajudou": True,
                                            "ofensivo": False,
                                            "inveridico": False,
                                            "nao_ajudou": False,
                                            "desatualizado": False,
                                            "clara": False,
                                            "exata": False,
                                            "atualizada": False,
                                            "outra": False,
                                            "ponto_critico": False,
                                        },
                                    }
                                }
                            ]
                        }
                    }
                },
            }
        ]

    @pytest.fixture
    def metadados_map_mock(self):
        """Mock do mapa de metadados do MongoDB."""
        return {
            "chat123_msg456": {
                "resolvido": True,
                "motivo_resolucao": "Bug corrigido",
                "data_resolucao": "2024-01-16T08:00:00Z",
                "autoriza_acesso_interacao": True,
            }
        }

    def test_monta_lista_feedbacks_com_sucesso(self, hits_mock, metadados_map_mock):
        """Testa montagem de lista de feedbacks com sucesso."""
        resultado = _montar_lista_feedbacks(hits_mock, metadados_map_mock)

        assert len(resultado) == 1
        item = resultado[0]
        assert isinstance(item, ItemListagemFeedback)
        assert item.chat_id == "chat123"
        assert item.usuario == "user1@test.com"
        assert item.mensagem_id == "msg456"
        assert item.data_envio == "2024-01-15T10:00:00Z"
        assert item.modelo == "gpt-4"
        assert item.feedback.reacao == "LIKED"
        assert item.feedback.conteudo == "Ótimo!"
        assert item.feedback.ajudou is True
        assert item.feedback.resolvido is True
        assert item.feedback.motivo_resolucao == "Bug corrigido"
        assert item.feedback.data_resolucao == "2024-01-16T08:00:00Z"
        assert item.feedback.autoriza_acesso_interacao is True

    def test_monta_lista_feedbacks_sem_metadados(self, hits_mock):
        """Testa montagem de lista sem metadados do MongoDB."""
        resultado = _montar_lista_feedbacks(hits_mock, {})

        assert len(resultado) == 1
        item = resultado[0]
        assert item.feedback.resolvido is False
        assert item.feedback.motivo_resolucao is None
        assert item.feedback.data_resolucao is None
        assert item.feedback.autoriza_acesso_interacao is None

    def test_ignora_hits_sem_inner_hits(self):
        """Testa que ignora hits sem inner_hits."""
        hits_sem_inner = [
            {
                "_id": "chat999",
                "_source": {"chat": {"usuario": "user@test.com"}},
            }
        ]

        resultado = _montar_lista_feedbacks(hits_sem_inner, {})

        assert len(resultado) == 0

    def test_usa_data_envio_mensagem_quando_feedback_sem_data(self):
        """Testa que usa data_envio da mensagem quando feedback não tem data_envio."""
        hits = [
            {
                "_id": "chat123",
                "_source": {"chat": {"usuario": "user@test.com"}},
                "inner_hits": {
                    "mensagens": {
                        "hits": {
                            "hits": [
                                {
                                    "_source": {
                                        "codigo": "msg123",
                                        "data_envio": "2024-01-10T10:00:00Z",
                                        "parametro_modelo_llm": "gpt-4",
                                        "feedback": {
                                            "reacao": "LIKED",
                                            "conteudo": "Bom",
                                        },
                                    }
                                }
                            ]
                        }
                    }
                },
            }
        ]

        resultado = _montar_lista_feedbacks(hits, {})

        assert resultado[0].feedback.data_envio == "2024-01-10T10:00:00Z"


# =============================================================================
# TESTES PARA listar_todos_feedbacks
# =============================================================================


class TestListarTodosFeedbacks:
    """Testes para a função listar_todos_feedbacks."""

    @pytest.fixture
    def mock_resultado_es(self):
        """Mock do resultado do Elasticsearch para listagem."""
        return {
            "hits": {
                "total": {"value": 50},
                "hits": [
                    {
                        "_id": "chat1",
                        "_source": {"chat": {"usuario": "user1@test.com"}},
                        "inner_hits": {
                            "mensagens": {
                                "hits": {
                                    "hits": [
                                        {
                                            "_source": {
                                                "codigo": "msg1",
                                                "data_envio": "2024-01-01T10:00:00Z",
                                                "parametro_modelo_llm": "gpt-4",
                                                "feedback": {
                                                    "reacao": "LIKED",
                                                    "conteudo": "Ótimo",
                                                    "ajudou": True,
                                                },
                                            }
                                        }
                                    ]
                                }
                            }
                        },
                    }
                ],
            }
        }

    @pytest.mark.asyncio
    async def test_listar_feedbacks_com_parametros_padrao(
        self, mock_elasticsearch, mock_metadata_mongo, mock_resultado_es
    ):
        """Testa listagem de feedbacks com parâmetros padrão."""
        mock_elasticsearch.buscar_todos_feedbacks.return_value = mock_resultado_es
        # ADICIONADO: mocks para os novos métodos chamados sem filtro de situação
        mock_metadata_mongo.listar_ids_resolvidos = AsyncMock(return_value=[])
        mock_metadata_mongo.listar_ids_melhoria = AsyncMock(return_value=[])
        mock_metadata_mongo.buscar_em_lote = AsyncMock(return_value={})

        resultado = await listar_todos_feedbacks()

        assert isinstance(resultado, ListagemFeedback)
        assert resultado.total == 50
        assert resultado.pagina == 1
        assert resultado.por_pagina == 20
        assert resultado.total_paginas == 3
        assert len(resultado.feedbacks) == 1

    @pytest.mark.asyncio
    async def test_listar_feedbacks_com_filtro_situacao_resolvido(
        self, mock_elasticsearch, mock_metadata_mongo, mock_resultado_es
    ):
        """Testa listagem com filtro de situação 'resolvido'."""
        mock_elasticsearch.buscar_todos_feedbacks.return_value = mock_resultado_es
        mock_metadata_mongo.listar_ids_resolvidos = AsyncMock(
            return_value=[{"chat_id": "chat1", "mensagem_id": "msg1"}]
        )
        mock_metadata_mongo.listar_ids_melhoria = AsyncMock(
            return_value=[]
        )  # ADICIONADO
        mock_metadata_mongo.buscar_em_lote = AsyncMock(return_value={})

        resultado = await listar_todos_feedbacks(situacao="arquivado")

        mock_metadata_mongo.listar_ids_resolvidos.assert_called_once()
        assert resultado is not None

    @pytest.mark.asyncio
    async def test_listar_feedbacks_com_filtro_autorizacao(
        self, mock_elasticsearch, mock_metadata_mongo, mock_resultado_es
    ):
        """Testa listagem com filtro de autorização de acesso."""
        mock_elasticsearch.buscar_todos_feedbacks.return_value = mock_resultado_es
        # ADICIONADO: mocks necessários
        mock_metadata_mongo.listar_ids_resolvidos = AsyncMock(return_value=[])
        mock_metadata_mongo.listar_ids_melhoria = AsyncMock(return_value=[])
        mock_metadata_mongo.listar_ids_por_autorizacao = AsyncMock(
            return_value=[{"chat_id": "chat1", "mensagem_id": "msg1"}]
        )
        mock_metadata_mongo.buscar_em_lote = AsyncMock(return_value={})

        resultado = await listar_todos_feedbacks(autoriza_acesso_interacao=True)

        mock_metadata_mongo.listar_ids_por_autorizacao.assert_called_once_with(True)
        assert resultado is not None

    @pytest.mark.asyncio
    async def test_erro_quando_pagina_menor_que_1(self):
        """Testa erro quando página é menor que 1."""
        with pytest.raises(ValueError, match="Página deve ser maior que 0"):
            await listar_todos_feedbacks(pagina=0)

    @pytest.mark.asyncio
    async def test_erro_quando_por_pagina_menor_que_1(self):
        """Testa erro quando por_pagina é menor que 1."""
        with pytest.raises(ValueError, match="Por página deve estar entre 1 e 100"):
            await listar_todos_feedbacks(por_pagina=0)

    @pytest.mark.asyncio
    async def test_erro_quando_por_pagina_maior_que_100(self):
        """Testa erro quando por_pagina é maior que 100."""
        with pytest.raises(ValueError, match="Por página deve estar entre 1 e 100"):
            await listar_todos_feedbacks(por_pagina=101)

    @pytest.mark.asyncio
    async def test_erro_quando_reacao_invalida(self):
        """Testa erro quando reação é inválida."""
        with pytest.raises(ValueError, match="Reação inválida. Use LIKED ou DISLIKED."):
            await listar_todos_feedbacks(reacao="INVALID")

    @pytest.mark.asyncio
    async def test_erro_quando_ordem_invalida(self):
        """Testa erro quando ordem é inválida."""
        with pytest.raises(ValueError, match="Ordem deve ser 'asc' ou 'desc'."):
            await listar_todos_feedbacks(ordem="invalid")


# =============================================================================
# TESTES PARA exportar_todos_feedbacks
# =============================================================================


class TestExportarTodosFeedbacks:
    """Testes para a função exportar_todos_feedbacks."""

    @pytest.mark.asyncio
    async def test_exportar_todos_feedbacks_com_dados(
        self, mock_elasticsearch, mock_metadata_mongo
    ):
        """Testa exportação de todos os feedbacks com dados."""
        # Primeira chamada retorna total
        mock_resultado_total = {"hits": {"total": {"value": 150}, "hits": []}}
        # Segunda chamada retorna todos os dados
        mock_resultado_completo = {
            "hits": {
                "total": {"value": 150},
                "hits": [
                    {
                        "_id": f"chat{i}",
                        "_source": {"chat": {"usuario": f"user{i}@test.com"}},
                        "inner_hits": {
                            "mensagens": {
                                "hits": {
                                    "hits": [
                                        {
                                            "_source": {
                                                "codigo": f"msg{i}",
                                                "data_envio": "2024-01-01T10:00:00Z",
                                                "parametro_modelo_llm": "gpt-4",
                                                "feedback": {
                                                    "reacao": "LIKED",
                                                    "conteudo": "Ótimo",
                                                },
                                            }
                                        }
                                    ]
                                }
                            }
                        },
                    }
                    for i in range(150)
                ],
            }
        }

        mock_elasticsearch.buscar_todos_feedbacks.side_effect = [
            mock_resultado_total,
            mock_resultado_completo,
        ]

        mock_metadata_mongo.listar_ids_resolvidos = AsyncMock(return_value=[])
        mock_metadata_mongo.listar_ids_melhoria = AsyncMock(return_value=[])
        mock_metadata_mongo.buscar_em_lote = AsyncMock(return_value={})

        resultado = await exportar_todos_feedbacks()

        assert resultado.total == 150
        assert resultado.pagina == 1
        assert resultado.por_pagina == 150
        assert resultado.total_paginas == 1
        assert len(resultado.feedbacks) == 150

    @pytest.mark.asyncio
    async def test_exportar_retorna_vazio_quando_nao_ha_dados(
        self, mock_elasticsearch, mock_metadata_mongo
    ):
        """Testa exportação retorna vazio quando não há dados."""
        mock_resultado_vazio = {"hits": {"total": {"value": 0}, "hits": []}}
        mock_elasticsearch.buscar_todos_feedbacks.return_value = mock_resultado_vazio

        mock_metadata_mongo.listar_ids_resolvidos = AsyncMock(return_value=[])
        mock_metadata_mongo.listar_ids_melhoria = AsyncMock(return_value=[])

        resultado = await exportar_todos_feedbacks()

        assert resultado.total == 0
        assert resultado.pagina == 1
        assert resultado.por_pagina == 0
        assert resultado.total_paginas == 0
        assert len(resultado.feedbacks) == 0

    @pytest.mark.asyncio
    async def test_exportar_erro_quando_reacao_invalida(self):
        """Testa erro quando reação é inválida."""
        with pytest.raises(ValueError, match="Reação inválida. Use LIKED ou DISLIKED."):
            await exportar_todos_feedbacks(reacao="INVALID")

    @pytest.mark.asyncio
    async def test_exportar_erro_quando_ordem_invalida(self):
        """Testa erro quando ordem é inválida."""
        with pytest.raises(ValueError, match="Ordem deve ser 'asc' ou 'desc'."):
            await exportar_todos_feedbacks(ordem="invalid")


# =============================================================================
# TESTES PARA obter_grafico_barra_feedback
# =============================================================================


class TestObterGraficoBarraFeedback:
    """Testes para a função obter_grafico_barra_feedback."""

    @pytest.mark.asyncio
    async def test_obter_grafico_barra_com_sucesso(self, mock_elasticsearch):
        """Testa obtenção de gráfico de barras com sucesso."""
        mock_resultado = {"data": "grafico_barra"}
        mock_elasticsearch.buscar_grafico_barra_feedback.return_value = mock_resultado

        resultado = await obter_grafico_barra_feedback(ano=2024, mes=1)

        assert resultado == {"data": "grafico_barra"}
        mock_elasticsearch.buscar_grafico_barra_feedback.assert_called_once_with(
            2024, 1, None
        )

    @pytest.mark.asyncio
    async def test_obter_grafico_barra_com_filtro_reacao(self, mock_elasticsearch):
        """Testa obtenção de gráfico de barras com filtro de reação."""
        mock_resultado = {"data": "grafico_barra"}
        mock_elasticsearch.buscar_grafico_barra_feedback.return_value = mock_resultado

        resultado = await obter_grafico_barra_feedback(ano=2024, mes=1, reacao="LIKED")

        assert resultado == {"data": "grafico_barra"}
        mock_elasticsearch.buscar_grafico_barra_feedback.assert_called_once_with(
            2024, 1, "LIKED"
        )

    @pytest.mark.asyncio
    async def test_erro_quando_ano_menor_que_minimo(self):
        """Testa erro quando ano é menor que ANO_MINIMO."""
        with pytest.raises(
            ValueError, match=f"Ano deve ser maior ou igual a {ANO_MINIMO}."
        ):
            await obter_grafico_barra_feedback(ano=2019, mes=1)

    @pytest.mark.asyncio
    async def test_erro_quando_ano_maior_que_atual(self):
        """Testa erro quando ano é maior que o ano atual."""
        ano_atual = datetime.now().year
        ano_futuro = ano_atual + 1

        with pytest.raises(
            ValueError,
            match=f"Ano não pode ser maior que o ano atual \\({ano_atual}\\).",
        ):
            await obter_grafico_barra_feedback(ano=ano_futuro, mes=1)

    @pytest.mark.asyncio
    async def test_erro_generico_levanta_http_exception(self, mock_elasticsearch):
        mock_elasticsearch.buscar_grafico_barra_feedback.side_effect = Exception(
            "Erro no ES"
        )

        with pytest.raises(HTTPException) as exc_info:
            await obter_grafico_barra_feedback(ano=2024, mes=1)

        assert exc_info.value.status_code == 500
        assert exc_info.value.detail == "Erro ao obter gráfico de barras."


# =============================================================================
# TESTES PARA atualizar_feedback
# =============================================================================


class TestAtualizarFeedback:
    """Testes para a função atualizar_feedback."""

    @pytest.mark.asyncio
    async def test_atualizar_com_situacao_nao_analisado(
        self, mock_elasticsearch, mock_metadata_mongo
    ):
        """Testa atualização com situação 'nao_analisado'."""
        mock_elasticsearch.elasticsearch_query.return_value = {"found": False}
        mock_elasticsearch.atualizar_feedback.return_value = True
        mock_metadata_mongo.criar_ou_atualizar = AsyncMock(return_value=True)
        mock_metadata_mongo.registrar_mudanca_historico = AsyncMock(return_value=True)

        await atualizar_feedback(
            chat_id="chat123",
            cod_mensagem="msg456",
            situacao="nao_analisado",
            usuario="admin@test.com",
        )

        # Verifica chamadas ES
        mock_elasticsearch.atualizar_feedback.assert_called_once()
        args = mock_elasticsearch.atualizar_feedback.call_args[0]
        assert args[0] == "chat123"
        assert args[1] == "msg456"
        assert args[2]["ponto_critico"] is False
        # observacoes_ponto_critico=None não é adicionado ao dict (condição: is not None)
        assert "observacoes_ponto_critico" not in args[2]

        # Verifica chamadas MongoDB
        mock_metadata_mongo.criar_ou_atualizar.assert_called_once()
        mongo_args = mock_metadata_mongo.criar_ou_atualizar.call_args[1]
        assert mongo_args["resolvido"] is False
        assert mongo_args["motivo_resolucao"] is None

    @pytest.mark.asyncio
    async def test_atualizar_com_situacao_em_analise(
        self, mock_elasticsearch, mock_metadata_mongo
    ):
        """Testa atualização com situação 'em_analise'."""
        mock_elasticsearch.elasticsearch_query.return_value = {"found": False}
        mock_elasticsearch.atualizar_feedback.return_value = True
        mock_metadata_mongo.criar_ou_atualizar = AsyncMock(return_value=True)
        mock_metadata_mongo.registrar_mudanca_historico = AsyncMock(return_value=True)

        await atualizar_feedback(
            chat_id="chat123",
            cod_mensagem="msg456",
            situacao="em_analise",
            observacoes_ponto_critico="Analisando o caso",
            usuario="admin@test.com",
        )

        args = mock_elasticsearch.atualizar_feedback.call_args[0]
        assert args[2]["ponto_critico"] is False
        assert args[2]["observacoes_ponto_critico"] == "Analisando o caso"

        mongo_args = mock_metadata_mongo.criar_ou_atualizar.call_args[1]
        assert mongo_args["resolvido"] is False

    @pytest.mark.asyncio
    async def test_atualizar_com_situacao_critico(
        self, mock_elasticsearch, mock_metadata_mongo
    ):
        """Testa atualização com situação 'critico'."""
        mock_elasticsearch.elasticsearch_query.return_value = {"found": False}
        mock_elasticsearch.atualizar_feedback.return_value = True
        mock_metadata_mongo.criar_ou_atualizar = AsyncMock(return_value=True)
        mock_metadata_mongo.registrar_mudanca_historico = AsyncMock(return_value=True)

        await atualizar_feedback(
            chat_id="chat123",
            cod_mensagem="msg456",
            situacao="critico",
            observacoes_ponto_critico="Bug crítico",
            usuario="admin@test.com",
        )

        args = mock_elasticsearch.atualizar_feedback.call_args[0]
        assert args[2]["ponto_critico"] is True
        assert args[2]["observacoes_ponto_critico"] == "Bug crítico"

        mongo_args = mock_metadata_mongo.criar_ou_atualizar.call_args[1]
        assert mongo_args["resolvido"] is False

    @pytest.mark.asyncio
    async def test_atualizar_com_situacao_resolvido(
        self, mock_elasticsearch, mock_metadata_mongo
    ):
        """Testa atualização com situação 'resolvido'."""
        mock_elasticsearch.elasticsearch_query.return_value = {"found": False}
        mock_elasticsearch.atualizar_feedback.return_value = True
        mock_metadata_mongo.criar_ou_atualizar = AsyncMock(return_value=True)
        mock_metadata_mongo.registrar_mudanca_historico = AsyncMock(return_value=True)

        await atualizar_feedback(
            chat_id="chat123",
            cod_mensagem="msg456",
            situacao="resolvido",
            motivo_resolucao="Bug corrigido na versão 2.0",
            usuario="admin@test.com",
        )

        args = mock_elasticsearch.atualizar_feedback.call_args[0]
        assert args[2]["ponto_critico"] is False

        mongo_args = mock_metadata_mongo.criar_ou_atualizar.call_args[1]
        assert mongo_args["resolvido"] is True
        assert mongo_args["motivo_resolucao"] == "Bug corrigido na versão 2.0"

    @pytest.mark.asyncio
    async def test_erro_quando_chat_id_vazio(self):
        """Testa erro quando chat_id está vazio."""
        with pytest.raises(
            ValueError, match="Chat ID e código da mensagem são obrigatórios"
        ):
            await atualizar_feedback(chat_id="", cod_mensagem="msg456")

    @pytest.mark.asyncio
    async def test_erro_quando_cod_mensagem_vazio(self):
        """Testa erro quando cod_mensagem está vazio."""
        with pytest.raises(
            ValueError, match="Chat ID e código da mensagem são obrigatórios"
        ):
            await atualizar_feedback(chat_id="chat123", cod_mensagem="")

    @pytest.mark.asyncio
    async def test_erro_quando_situacao_invalida(self, mock_elasticsearch):
        """Testa erro quando situação é inválida."""
        mock_elasticsearch.elasticsearch_query.return_value = {"found": False}

        with pytest.raises(
            ValueError,
            match="Situação inválida: invalida. Use: pendente, verificado, bug, melhoria, arquivado",
        ):
            await atualizar_feedback(
                chat_id="chat123", cod_mensagem="msg456", situacao="invalida"
            )

    @pytest.mark.asyncio
    async def test_erro_quando_nenhum_campo_para_atualizar(self, mock_elasticsearch):
        """Testa erro quando não há nenhum campo para atualizar."""
        mock_elasticsearch.elasticsearch_query.return_value = {"found": False}

        with pytest.raises(ValueError, match="Nenhum campo para atualizar"):
            await atualizar_feedback(chat_id="chat123", cod_mensagem="msg456")

    @pytest.mark.asyncio
    async def test_http_exception_quando_feedback_nao_encontrado(
        self, mock_elasticsearch, mock_metadata_mongo
    ):
        """Testa HTTPException quando feedback não é encontrado no Elasticsearch."""
        mock_elasticsearch.elasticsearch_query.return_value = {"found": False}
        mock_elasticsearch.atualizar_feedback.return_value = False

        with pytest.raises(HTTPException) as exc_info:
            await atualizar_feedback(
                chat_id="chat123",
                cod_mensagem="msg456",
                ponto_critico=True,
            )

        assert exc_info.value.status_code == 404
        assert "não foi possível atualizar no Elasticsearch" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_usa_usuario_sistema_quando_nao_fornecido(
        self, mock_elasticsearch, mock_metadata_mongo
    ):
        """Testa que usa 'Sistema' como usuário quando não é fornecido."""
        mock_elasticsearch.elasticsearch_query.return_value = {"found": False}
        mock_elasticsearch.atualizar_feedback.return_value = True
        mock_metadata_mongo.criar_ou_atualizar = AsyncMock(return_value=True)
        mock_metadata_mongo.registrar_mudanca_historico = AsyncMock(return_value=True)

        await atualizar_feedback(
            chat_id="chat123",
            cod_mensagem="msg456",
            situacao="resolvido",
        )

        # Verifica que registra_mudanca_historico foi chamado com usuario="Sistema"
        mongo_args = mock_metadata_mongo.registrar_mudanca_historico.call_args[1]
        assert mongo_args["usuario"] == "Sistema"


# =============================================================================
# TESTES PARA _registrar_historico_feedback
# =============================================================================


class TestRegistrarHistoricoFeedback:
    """Testes para a função _registrar_historico_feedback."""

    @pytest.mark.asyncio
    async def test_registra_historico_quando_situacao_muda(self, mock_metadata_mongo):
        """Testa que registra histórico quando situação muda."""
        mock_metadata_mongo.registrar_mudanca_historico = AsyncMock(return_value=True)

        await _registrar_historico_feedback(
            chat_id="chat123",
            cod_mensagem="msg456",
            situacao_anterior="nao_analisado",
            situacao_nova="em_analise",
            observacoes="Verificando",
            motivo_resolucao=None,
            usuario="admin@test.com",
        )

        mock_metadata_mongo.registrar_mudanca_historico.assert_called_once_with(
            chat_id="chat123",
            mensagem_id="msg456",
            situacao_anterior="nao_analisado",
            situacao_nova="em_analise",
            usuario="admin@test.com",
            observacoes="Verificando",
            motivo_resolucao=None,
        )

    @pytest.mark.asyncio
    async def test_nao_registra_quando_situacao_nao_muda(self, mock_metadata_mongo):
        """Testa que não registra histórico quando situação não muda."""
        mock_metadata_mongo.registrar_mudanca_historico = AsyncMock(return_value=True)

        await _registrar_historico_feedback(
            chat_id="chat123",
            cod_mensagem="msg456",
            situacao_anterior="em_analise",
            situacao_nova="em_analise",
            observacoes="Observação atualizada",
            motivo_resolucao=None,
            usuario="admin@test.com",
        )

        mock_metadata_mongo.registrar_mudanca_historico.assert_not_called()

    @pytest.mark.asyncio
    async def test_registra_motivo_resolucao_quando_situacao_resolvido(
        self, mock_metadata_mongo
    ):
        """Testa que registra motivo_resolucao quando situacao_nova='resolvido'."""
        mock_metadata_mongo.registrar_mudanca_historico = AsyncMock(return_value=True)

        await _registrar_historico_feedback(
            chat_id="chat123",
            cod_mensagem="msg456",
            situacao_anterior="critico",
            situacao_nova="resolvido",
            observacoes=None,
            motivo_resolucao="Corrigido na v2.0",
            usuario="admin@test.com",
        )

        args = mock_metadata_mongo.registrar_mudanca_historico.call_args[1]
        assert args["motivo_resolucao"] == "Corrigido na v2.0"
        assert args["observacoes"] is None

    @pytest.mark.asyncio
    async def test_registra_observacoes_quando_situacao_em_analise(
        self, mock_metadata_mongo
    ):
        """Testa que registra observações quando situacao_nova='em_analise'."""
        mock_metadata_mongo.registrar_mudanca_historico = AsyncMock(return_value=True)

        await _registrar_historico_feedback(
            chat_id="chat123",
            cod_mensagem="msg456",
            situacao_anterior="nao_analisado",
            situacao_nova="em_analise",
            observacoes="Analisando detalhes",
            motivo_resolucao=None,
            usuario="admin@test.com",
        )

        args = mock_metadata_mongo.registrar_mudanca_historico.call_args[1]
        assert args["observacoes"] == "Analisando detalhes"

    @pytest.mark.asyncio
    async def test_nao_quebra_quando_mongodb_falha(self, mock_metadata_mongo, caplog):
        """Testa que não quebra quando MongoDB falha (apenas loga erro)."""
        mock_metadata_mongo.registrar_mudanca_historico = AsyncMock(
            side_effect=Exception("Erro no MongoDB")
        )

        with caplog.at_level(logging.ERROR):
            await _registrar_historico_feedback(
                chat_id="chat123",
                cod_mensagem="msg456",
                situacao_anterior="nao_analisado",
                situacao_nova="em_analise",
                observacoes=None,
                motivo_resolucao=None,
                usuario="admin@test.com",
            )

        assert "Erro ao registrar histórico" in caplog.text


# =============================================================================
# TESTES PARA obter_historico_feedback
# =============================================================================


class TestObterHistoricoFeedback:
    """Testes para a função obter_historico_feedback."""

    @pytest.fixture
    def mock_registros_historico(self):
        """Mock de registros de histórico do MongoDB."""
        return [
            {
                "_id": "hist1",
                "situacao_anterior": "nao_analisado",
                "situacao_nova": "em_analise",
                "usuario": "admin@test.com",
                "data_acao": "2024-01-15T10:00:00Z",
                "observacoes": "Verificando",
                "motivo_resolucao": None,
            },
            {
                "_id": "hist2",
                "situacao_anterior": "em_analise",
                "situacao_nova": "resolvido",
                "usuario": "dev@test.com",
                "data_acao": "2024-01-16T12:00:00Z",
                "observacoes": None,
                "motivo_resolucao": "Bug corrigido",
            },
        ]

    @pytest.mark.asyncio
    async def test_obter_historico_com_sucesso(
        self, mock_metadata_mongo, mock_registros_historico
    ):
        """Testa obtenção de histórico com sucesso."""
        mock_metadata_mongo.buscar_historico = AsyncMock(
            return_value=mock_registros_historico
        )

        resultado = await obter_historico_feedback(
            chat_id="chat123", cod_mensagem="msg456"
        )

        assert isinstance(resultado, HistoricoOut)
        assert resultado.entidade_tipo == "feedback"
        assert resultado.entidade_id == "chat123_msg456"
        assert len(resultado.historico) == 2

        # Primeiro registro
        hist1 = resultado.historico[0]
        assert hist1.acao == "mudanca_situacao"
        assert hist1.descricao == "Mudou de 'Pendente' para 'Verificado'"
        assert hist1.usuario_nome == "admin@test.com"
        assert hist1.observacoes_equipe == "Verificando"

        # Segundo registro
        hist2 = resultado.historico[1]
        assert hist2.descricao == "Mudou de 'Verificado' para 'Arquivado'"
        assert hist2.motivo_resolucao == "Bug corrigido"

    @pytest.mark.asyncio
    async def test_obter_historico_vazio(self, mock_metadata_mongo):
        """Testa obtenção de histórico vazio."""
        mock_metadata_mongo.buscar_historico = AsyncMock(return_value=[])

        resultado = await obter_historico_feedback(
            chat_id="chat123", cod_mensagem="msg456"
        )

        assert len(resultado.historico) == 0

    @pytest.mark.asyncio
    async def test_obter_historico_sem_situacao_anterior(self, mock_metadata_mongo):
        """Testa formatação quando não há situação anterior."""
        registros = [
            {
                "_id": "hist1",
                "situacao_anterior": None,
                "situacao_nova": "em_analise",
                "usuario": "admin@test.com",
                "data_acao": "2024-01-15T10:00:00Z",
            }
        ]
        mock_metadata_mongo.buscar_historico = AsyncMock(return_value=registros)

        resultado = await obter_historico_feedback(
            chat_id="chat123", cod_mensagem="msg456"
        )

        assert resultado.historico[0].descricao == "Marcou como 'Verificado'"

    @pytest.mark.asyncio
    async def test_http_exception_quando_mongodb_falha(self, mock_metadata_mongo):
        """Testa HTTPException quando MongoDB falha."""
        mock_metadata_mongo.buscar_historico = AsyncMock(
            side_effect=Exception("Erro no MongoDB")
        )

        with pytest.raises(HTTPException) as exc_info:
            await obter_historico_feedback(chat_id="chat123", cod_mensagem="msg456")

        assert exc_info.value.status_code == 500
        assert "Erro interno" in exc_info.value.detail


# =============================================================================
# TESTES PARA buscar_mensagens_chat
# =============================================================================


class TestBuscarMensagensChat:
    """Testes para a função buscar_mensagens_chat."""

    @pytest.mark.asyncio
    async def test_buscar_mensagens_com_sucesso(self, mock_elasticsearch):
        """Testa busca de mensagens do chat com sucesso."""
        mock_resultado = {
            "found": True,
            "_source": {
                "mensagens": [
                    {"codigo": "msg1", "conteudo": "Mensagem 1"},
                    {"codigo": "msg2", "conteudo": "Mensagem 2"},
                ]
            },
        }
        mock_elasticsearch.elasticsearch_query.return_value = mock_resultado

        resultado = await buscar_mensagens_chat(chat_id="chat123")

        assert len(resultado) == 2
        assert resultado[0]["codigo"] == "msg1"
        assert resultado[1]["codigo"] == "msg2"

    @pytest.mark.asyncio
    async def test_buscar_mensagens_chat_nao_encontrado(self, mock_elasticsearch):
        """Testa busca de mensagens quando chat não é encontrado."""
        mock_elasticsearch.elasticsearch_query.return_value = {"found": False}

        resultado = await buscar_mensagens_chat(chat_id="chat_inexistente")

        assert resultado == []

    @pytest.mark.asyncio
    async def test_buscar_mensagens_retorna_vazio_quando_erro(
        self, mock_elasticsearch, caplog
    ):
        """Testa que retorna lista vazia quando há erro no Elasticsearch."""
        mock_elasticsearch.elasticsearch_query.side_effect = Exception("Erro no ES")

        with caplog.at_level(logging.ERROR):
            resultado = await buscar_mensagens_chat(chat_id="chat123")

        assert resultado == []
        assert "Erro ao buscar mensagens do chat" in caplog.text
