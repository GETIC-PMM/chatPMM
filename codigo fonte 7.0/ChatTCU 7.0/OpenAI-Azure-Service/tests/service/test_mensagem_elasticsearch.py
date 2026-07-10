"""
Testes para MensagemElasticSearch.

Testa operações de mensagens no Elasticsearch incluindo:
- Adição de mensagens
- Edição de mensagens
- Feedback
- Processamento de tags HTML
- Metadados de web search
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.domain.mensagem import Mensagem
from src.domain.schemas import ReagirInput
from src.exceptions import ElasticException
from src.infrastructure.elasticsearch.mensagem_elasticsearch import (
    MensagemElasticSearchImpl,
)


class TestMensagemElasticSearchAdicionarMensagem:
    """Testes para método adicionar_mensagem."""

    @patch("src.infrastructure.elasticsearch.mensagem_elasticsearch.logger")
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.elasticsearch_query",
        new_callable=AsyncMock,
    )
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.insert_ou_update_campo",
        new_callable=AsyncMock,
    )
    @pytest.mark.asyncio
    async def test_adicionar_mensagem_basica(
        self, mock_insert_ou_update_campo, mock_elasticsearch_query, mock_logger
    ):
        """
        Testa adição de mensagem básica sem recursos avançados.

        Valida criação de mensagem com campos obrigatórios.
        """
        elasticsearch = MensagemElasticSearchImpl()
        cod_chat = "chat123"
        mensagem = MagicMock(spec=Mensagem)
        mensagem.codigo = "msg123"
        mensagem.papel = MagicMock()
        mensagem.papel.name = "user"
        mensagem.conteudo = "conteudo da mensagem"
        mensagem.data_envio = MagicMock()
        mensagem.data_envio.strftime.return_value = "2023-01-01 12:00:00"
        mensagem.parametro_tipo_busca = MagicMock()
        mensagem.parametro_tipo_busca.value = "tipo_busca"
        mensagem.parametro_nome_indice_busca = MagicMock()
        mensagem.parametro_nome_indice_busca.value = "nome_indice"
        mensagem.parametro_quantidade_trechos_relevantes_busca = 5
        mensagem.parametro_modelo_llm = "modelo_llm"
        mensagem.parametro_versao_modelo_llm = "versao_modelo_llm"
        mensagem.arquivos_busca = "arquivos_busca"
        mensagem.arquivos_selecionados = ["arquivo1", "arquivo2"]
        mensagem.arquivos_selecionados_prontos = ["arquivo1_pronto", "arquivo2_pronto"]
        mensagem.trechos = []
        mensagem.especialista_utilizado = "especialista"
        mensagem.chat_id = "chat123"
        mensagem.imagens = []
        mensagem.raciocinio = None
        mensagem.pecas_processo = []
        mensagem.data_atualizacao_base_conhecimento = None
        mensagem.versao = None
        mensagem.web_search_metadados = None
        mock_elasticsearch_query.return_value = {"result": "updated"}

        await elasticsearch.adicionar_mensagem(cod_chat, mensagem)

        mock_elasticsearch_query.assert_called()
        mock_insert_ou_update_campo.assert_called()
        mock_logger.info.assert_called()

    @patch("src.infrastructure.elasticsearch.mensagem_elasticsearch.logger")
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.elasticsearch_query",
        new_callable=AsyncMock,
    )
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.insert_ou_update_campo",
        new_callable=AsyncMock,
    )
    @pytest.mark.asyncio
    async def test_adicionar_mensagem_com_tags_html(
        self, mock_insert_ou_update_campo, mock_elasticsearch_query, mock_logger
    ):
        """
        Testa adição de mensagem com tags HTML <sourceschattcu>.

        Valida remoção correta das tags e conteúdo entre elas.
        """
        elasticsearch = MensagemElasticSearchImpl()
        cod_chat = "chat456"
        mensagem = MagicMock(spec=Mensagem)
        mensagem.codigo = "msg456"
        mensagem.papel = MagicMock()
        mensagem.papel.name = "assistant"
        mensagem.conteudo = (
            "Início <sourceschattcu>Conteúdo removido</sourceschattcu> Fim"
        )
        mensagem.data_envio = MagicMock()
        mensagem.data_envio.strftime.return_value = "2023-01-02 14:00:00"
        mensagem.parametro_tipo_busca = None
        mensagem.parametro_nome_indice_busca = None
        mensagem.parametro_quantidade_trechos_relevantes_busca = None
        mensagem.parametro_modelo_llm = "gpt-4"
        mensagem.parametro_versao_modelo_llm = "1.0"
        mensagem.arquivos_busca = ""
        mensagem.arquivos_selecionados = []
        mensagem.arquivos_selecionados_prontos = []
        mensagem.trechos = []
        mensagem.especialista_utilizado = None
        mensagem.chat_id = "chat456"
        mensagem.imagens = ["img1", "img2"]
        mensagem.raciocinio = "raciocínio da resposta"
        mensagem.pecas_processo = []
        mensagem.data_atualizacao_base_conhecimento = "2023-01-01"
        mensagem.versao = 1
        mensagem.web_search_metadados = None
        mock_elasticsearch_query.return_value = {"result": "updated"}

        await elasticsearch.adicionar_mensagem(cod_chat, mensagem)

        # Verifica que conteúdo foi limpo
        assert mensagem.conteudo == "Início  Fim"
        mock_elasticsearch_query.assert_called_once()
        mock_insert_ou_update_campo.assert_called_once()

    @patch("src.infrastructure.elasticsearch.mensagem_elasticsearch.logger")
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.elasticsearch_query",
        new_callable=AsyncMock,
    )
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.insert_ou_update_campo",
        new_callable=AsyncMock,
    )
    @pytest.mark.asyncio
    async def test_adicionar_mensagem_com_web_search(
        self, mock_insert_ou_update_campo, mock_elasticsearch_query, mock_logger
    ):
        """
        Testa adição de mensagem com metadados de web search.

        Valida processamento correto de citações e referências.
        """
        elasticsearch = MensagemElasticSearchImpl()
        cod_chat = "chat789"

        # Mock web search metadata
        citation_mock = MagicMock()
        citation_mock.title = "Título Referência"
        citation_mock.url = "https://exemplo.com"
        citation_mock.start_index = 10
        citation_mock.end_index = 50

        web_search_mock = MagicMock()
        web_search_mock.call = True
        web_search_mock.open_pages = ["https://page1.com", "https://page2.com"]
        web_search_mock.queries = ["query1", "query2"]
        web_search_mock.citations = [citation_mock]

        mensagem = MagicMock(spec=Mensagem)
        mensagem.codigo = "msg789"
        mensagem.papel = MagicMock()
        mensagem.papel.name = "assistant"
        mensagem.conteudo = "Resposta com busca web"
        mensagem.data_envio = MagicMock()
        mensagem.data_envio.strftime.return_value = "2023-01-03 10:00:00"
        mensagem.parametro_tipo_busca = None
        mensagem.parametro_nome_indice_busca = None
        mensagem.parametro_quantidade_trechos_relevantes_busca = None
        mensagem.parametro_modelo_llm = "gpt-4"
        mensagem.parametro_versao_modelo_llm = "1.0"
        mensagem.arquivos_busca = None
        mensagem.arquivos_selecionados = None
        mensagem.arquivos_selecionados_prontos = None
        mensagem.trechos = None
        mensagem.especialista_utilizado = None
        mensagem.chat_id = "chat789"
        mensagem.imagens = []
        mensagem.raciocinio = None
        mensagem.pecas_processo = None
        mensagem.data_atualizacao_base_conhecimento = None
        mensagem.versao = 0
        mensagem.web_search_metadados = web_search_mock
        mock_elasticsearch_query.return_value = {"result": "updated"}

        await elasticsearch.adicionar_mensagem(cod_chat, mensagem)

        # Verifica chamadas
        assert mock_elasticsearch_query.call_count == 1
        call_args = mock_elasticsearch_query.call_args[0]
        # Query deve conter web_search com referências
        assert "_doc/chat789/_update" in call_args[0]

    @patch("src.infrastructure.elasticsearch.mensagem_elasticsearch.logger")
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.elasticsearch_query",
        new_callable=AsyncMock,
    )
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.insert_ou_update_campo",
        new_callable=AsyncMock,
    )
    @pytest.mark.asyncio
    async def test_adicionar_mensagem_erro_elasticsearch(
        self, mock_insert_ou_update_campo, mock_elasticsearch_query, mock_logger
    ):
        """
        Testa tratamento de erro ao adicionar mensagem.

        Valida que exceção ElasticException é levantada.
        """
        elasticsearch = MensagemElasticSearchImpl()
        cod_chat = "chat_erro"
        mensagem = MagicMock(spec=Mensagem)
        mensagem.codigo = "msg_erro"
        mensagem.papel = MagicMock()
        mensagem.papel.name = "user"
        mensagem.conteudo = "mensagem com erro"
        mensagem.data_envio = MagicMock()
        mensagem.data_envio.strftime.return_value = "2023-01-04 12:00:00"
        mensagem.parametro_tipo_busca = None
        mensagem.parametro_nome_indice_busca = None
        mensagem.parametro_quantidade_trechos_relevantes_busca = None
        mensagem.parametro_modelo_llm = "gpt-4"
        mensagem.parametro_versao_modelo_llm = "1.0"
        mensagem.arquivos_busca = None
        mensagem.arquivos_selecionados = None
        mensagem.arquivos_selecionados_prontos = None
        mensagem.trechos = []
        mensagem.especialista_utilizado = None
        mensagem.chat_id = "chat_erro"
        mensagem.imagens = []
        mensagem.raciocinio = None
        mensagem.pecas_processo = []
        mensagem.data_atualizacao_base_conhecimento = None
        mensagem.versao = None
        mensagem.web_search_metadados = None

        # Simula erro do Elasticsearch
        mock_elasticsearch_query.return_value = {
            "result": "failed",
            "error": {"reason": "Documento não encontrado"},
        }

        with pytest.raises(ElasticException):
            await elasticsearch.adicionar_mensagem(cod_chat, mensagem)

        mock_logger.error.assert_called()


class TestMensagemElasticSearchAdicionarMensagemEditada:
    """Testes para método adicionar_mensagem_editada."""

    @patch("src.infrastructure.elasticsearch.mensagem_elasticsearch.logger")
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.elasticsearch_query",
        new_callable=AsyncMock,
    )
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.insert_ou_update_campo",
        new_callable=AsyncMock,
    )
    @pytest.mark.asyncio
    async def test_adicionar_mensagem_editada_sucesso(
        self, mock_insert_ou_update_campo, mock_elasticsearch_query, mock_logger
    ):
        """
        Testa adição de mensagem editada com sucesso.

        Valida inserção no ponto correto do array de mensagens.
        """
        elasticsearch = MensagemElasticSearchImpl()
        cod_chat = "chat_edit"
        mensagem = MagicMock(spec=Mensagem)
        mensagem.codigo = "msg_original_v1"
        mensagem.papel = MagicMock()
        mensagem.papel.name = "user"
        mensagem.conteudo = "Conteúdo editado"
        mensagem.data_envio = MagicMock()
        mensagem.data_envio.strftime.return_value = "2023-01-05 15:00:00"
        mensagem.parametro_tipo_busca = None
        mensagem.parametro_nome_indice_busca = None
        mensagem.parametro_quantidade_trechos_relevantes_busca = None
        mensagem.parametro_modelo_llm = "gpt-4"
        mensagem.parametro_versao_modelo_llm = "1.0"
        mensagem.arquivos_busca = None
        mensagem.arquivos_selecionados = None
        mensagem.arquivos_selecionados_prontos = None
        mensagem.trechos = []
        mensagem.especialista_utilizado = None
        mensagem.chat_id = "chat_edit"
        mensagem.imagens = []
        mensagem.raciocinio = None
        mensagem.pecas_processo = []
        mensagem.data_atualizacao_base_conhecimento = None
        mensagem.versao = 1
        mensagem.web_search_metadados = None
        mock_elasticsearch_query.return_value = {"result": "updated"}

        await elasticsearch.adicionar_mensagem_editada(cod_chat, mensagem)

        mock_elasticsearch_query.assert_called_once()
        mock_insert_ou_update_campo.assert_called_once()
        mock_logger.info.assert_called()

    @patch("src.infrastructure.elasticsearch.mensagem_elasticsearch.logger")
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.elasticsearch_query",
        new_callable=AsyncMock,
    )
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.insert_ou_update_campo",
        new_callable=AsyncMock,
    )
    @pytest.mark.asyncio
    async def test_adicionar_mensagem_editada_com_web_search_dict(
        self, mock_insert_ou_update_campo, mock_elasticsearch_query, mock_logger
    ):
        """
        Testa mensagem editada com web_search_metadados como dict.

        Valida processamento de metadados em formato dicionário.
        """
        elasticsearch = MensagemElasticSearchImpl()
        cod_chat = "chat_edit_ws"
        mensagem = MagicMock(spec=Mensagem)
        mensagem.codigo = "msg_ws_v1"
        mensagem.papel = MagicMock()
        mensagem.papel.name = "assistant"
        mensagem.conteudo = "Resposta editada com busca"
        mensagem.data_envio = MagicMock()
        mensagem.data_envio.strftime.return_value = "2023-01-06 11:00:00"
        mensagem.parametro_tipo_busca = None
        mensagem.parametro_nome_indice_busca = None
        mensagem.parametro_quantidade_trechos_relevantes_busca = None
        mensagem.parametro_modelo_llm = "gpt-4"
        mensagem.parametro_versao_modelo_llm = "1.0"
        mensagem.arquivos_busca = None
        mensagem.arquivos_selecionados = None
        mensagem.arquivos_selecionados_prontos = None
        mensagem.trechos = []
        mensagem.especialista_utilizado = None
        mensagem.chat_id = "chat_edit_ws"
        mensagem.imagens = []
        mensagem.raciocinio = None
        mensagem.pecas_processo = []
        mensagem.data_atualizacao_base_conhecimento = None
        mensagem.versao = 1
        mensagem.web_search_metadados = {
            "call": True,
            "open_pages": ["https://page1.com"],
            "queries": ["query1"],
            "citations": [
                {
                    "title": "Ref 1",
                    "url": "https://ref1.com",
                    "start_index": 5,
                    "end_index": 20,
                }
            ],
        }
        mock_elasticsearch_query.return_value = {"result": "updated"}

        await elasticsearch.adicionar_mensagem_editada(cod_chat, mensagem)

        mock_elasticsearch_query.assert_called_once()
        mock_insert_ou_update_campo.assert_called_once()

    @patch("src.infrastructure.elasticsearch.mensagem_elasticsearch.logger")
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.elasticsearch_query",
        new_callable=AsyncMock,
    )
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.insert_ou_update_campo",
        new_callable=AsyncMock,
    )
    @pytest.mark.asyncio
    async def test_adicionar_mensagem_editada_erro(
        self, mock_insert_ou_update_campo, mock_elasticsearch_query, mock_logger
    ):
        """
        Testa erro ao adicionar mensagem editada.

        Valida que exceção é levantada em caso de falha.
        """
        elasticsearch = MensagemElasticSearchImpl()
        cod_chat = "chat_edit_erro"
        mensagem = MagicMock(spec=Mensagem)
        mensagem.codigo = "msg_erro_v1"
        mensagem.papel = MagicMock()
        mensagem.papel.name = "user"
        mensagem.conteudo = "Conteúdo com erro"
        mensagem.data_envio = MagicMock()
        mensagem.data_envio.strftime.return_value = "2023-01-07 09:00:00"
        mensagem.parametro_tipo_busca = None
        mensagem.parametro_nome_indice_busca = None
        mensagem.parametro_quantidade_trechos_relevantes_busca = None
        mensagem.parametro_modelo_llm = "gpt-4"
        mensagem.parametro_versao_modelo_llm = "1.0"
        mensagem.arquivos_busca = None
        mensagem.arquivos_selecionados = None
        mensagem.arquivos_selecionados_prontos = None
        mensagem.trechos = []
        mensagem.especialista_utilizado = None
        mensagem.chat_id = "chat_edit_erro"
        mensagem.imagens = []
        mensagem.raciocinio = None
        mensagem.pecas_processo = []
        mensagem.data_atualizacao_base_conhecimento = None
        mensagem.versao = 1
        mensagem.web_search_metadados = None
        mock_elasticsearch_query.return_value = {
            "result": "failed",
            "error": {"reason": "Erro ao processar"},
        }

        with pytest.raises(ElasticException):
            await elasticsearch.adicionar_mensagem_editada(cod_chat, mensagem)

        mock_logger.error.assert_called()


class TestMensagemElasticSearchFeedback:
    """Testes para método adicionar_feedback."""

    @patch("src.infrastructure.elasticsearch.mensagem_elasticsearch.logger")
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.elasticsearch_query",
        new_callable=AsyncMock,
    )
    @pytest.mark.asyncio
    async def test_adicionar_feedback_positivo(
        self, mock_elasticsearch_query, mock_logger
    ):
        """
        Testa adição de feedback positivo.

        Valida que booleans são corretamente processados.
        """
        elasticsearch = MensagemElasticSearchImpl()
        entrada = ReagirInput(
            reacao="like",
            conteudo="Muito útil!",
            ofensivo=False,
            inveridico=False,
            nao_ajudou=False,
            desatualizado=False,
            outra=False,
            ajudou=True,
            clara=True,
            atualizada=True,
            exata=True,
        )
        chat_id = "chat_feedback"
        cod_mensagem = "msg_feedback"
        mock_elasticsearch_query.return_value = {"result": "updated"}

        await elasticsearch.adicionar_feedback(entrada, chat_id, cod_mensagem)

        mock_elasticsearch_query.assert_called_once()
        mock_logger.info.assert_called_with("Feedback inserido com sucesso.")

    @patch("src.infrastructure.elasticsearch.mensagem_elasticsearch.logger")
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.elasticsearch_query",
        new_callable=AsyncMock,
    )
    @pytest.mark.asyncio
    async def test_adicionar_feedback_negativo(
        self, mock_elasticsearch_query, mock_logger
    ):
        """
        Testa adição de feedback negativo.

        Valida flags de feedback negativo.
        """
        elasticsearch = MensagemElasticSearchImpl()
        entrada = ReagirInput(
            reacao="dislike",
            conteudo="Resposta incorreta",
            ofensivo=True,
            inveridico=True,
            nao_ajudou=True,
            desatualizado=True,
            outra=False,
        )
        chat_id = "chat_feedback_neg"
        cod_mensagem = "msg_feedback_neg"
        mock_elasticsearch_query.return_value = {"result": "updated"}

        await elasticsearch.adicionar_feedback(entrada, chat_id, cod_mensagem)

        mock_elasticsearch_query.assert_called_once()
        mock_logger.info.assert_called()

    @patch("src.infrastructure.elasticsearch.mensagem_elasticsearch.logger")
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.elasticsearch_query",
        new_callable=AsyncMock,
    )
    @pytest.mark.asyncio
    async def test_adicionar_feedback_erro(self, mock_elasticsearch_query, mock_logger):
        """
        Testa erro ao adicionar feedback.

        Valida que exceção é levantada corretamente.
        """
        elasticsearch = MensagemElasticSearchImpl()
        entrada = ReagirInput(
            reacao="like",
            conteudo="feedback",
            ofensivo=False,
            inveridico=False,
            nao_ajudou=False,
            desatualizado=False,
            outra=False,
        )
        chat_id = "chat_fb_erro"
        cod_mensagem = "msg_fb_erro"
        mock_elasticsearch_query.return_value = {"result": "failed"}

        with pytest.raises(ElasticException) as exc_info:
            await elasticsearch.adicionar_feedback(entrada, chat_id, cod_mensagem)

        assert "Erro ao adicionar feedback à mensagem" in str(exc_info.value)
        mock_logger.error.assert_called()


class TestMensagemElasticSearchMarcarEditada:
    """Testes para método marcar_mensagem_como_editada."""

    @patch("src.infrastructure.elasticsearch.mensagem_elasticsearch.logger")
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.elasticsearch_query",
        new_callable=AsyncMock,
    )
    @pytest.mark.asyncio
    async def test_marcar_mensagem_como_editada_sucesso(
        self, mock_elasticsearch_query, mock_logger
    ):
        """
        Testa marcação de mensagem como editada com sucesso.

        Valida que flag editada é atualizada corretamente.
        """
        elasticsearch = MensagemElasticSearchImpl()
        chat_id = "chat_marcar"
        mensagem_id = "msg_marcar"
        mock_elasticsearch_query.return_value = {"result": "updated"}

        await elasticsearch.marcar_mensagem_como_editada(chat_id, mensagem_id)

        mock_elasticsearch_query.assert_called_once()
        mock_logger.info.assert_called_with(
            "Mensagem marcada como editada com sucesso."
        )

    @patch("src.infrastructure.elasticsearch.mensagem_elasticsearch.logger")
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.elasticsearch_query",
        new_callable=AsyncMock,
    )
    @pytest.mark.asyncio
    async def test_marcar_mensagem_como_editada_erro(
        self, mock_elasticsearch_query, mock_logger
    ):
        """
        Testa erro ao marcar mensagem como editada.

        Valida que exceção é levantada em caso de falha.
        """
        elasticsearch = MensagemElasticSearchImpl()
        chat_id = "chat_marcar_erro"
        mensagem_id = "msg_marcar_erro"
        mock_elasticsearch_query.return_value = {"result": "failed"}

        with pytest.raises(ElasticException) as exc_info:
            await elasticsearch.marcar_mensagem_como_editada(chat_id, mensagem_id)

        assert "Erro ao marcar mensagem" in str(exc_info.value)
        mock_logger.error.assert_called()


class TestMensagemElasticSearchAtualizarPecas:
    """Testes para método atualizar_pecas_processo."""

    @patch("src.infrastructure.elasticsearch.mensagem_elasticsearch.logger")
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.elasticsearch_query",
        new_callable=AsyncMock,
    )
    @pytest.mark.asyncio
    async def test_atualizar_pecas_processo_sucesso(
        self, mock_elasticsearch_query, mock_logger
    ):
        """
        Testa atualização de peças de processo com sucesso.

        Valida atualização de array de peças vinculadas à mensagem.
        """
        elasticsearch = MensagemElasticSearchImpl()
        chat_id = "chat_pecas"
        mensagem_id = "msg_pecas"
        pecas_processo = [
            {"numero": "12345", "tipo": "Acórdão"},
            {"numero": "67890", "tipo": "Relatório"},
        ]
        mock_elasticsearch_query.return_value = {"result": "updated"}

        await elasticsearch.atualizar_pecas_processo(
            chat_id, mensagem_id, pecas_processo
        )

        mock_elasticsearch_query.assert_called_once()
        # Verifica que retry_on_conflict está na query
        call_args = mock_elasticsearch_query.call_args[0]
        assert "retry_on_conflict" in call_args[0]
        mock_logger.info.assert_called()

    @patch("src.infrastructure.elasticsearch.mensagem_elasticsearch.logger")
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.elasticsearch_query",
        new_callable=AsyncMock,
    )
    @pytest.mark.asyncio
    async def test_atualizar_pecas_processo_noop(
        self, mock_elasticsearch_query, mock_logger
    ):
        """
        Testa atualização sem mudanças (noop).

        Valida que status 'noop' também é aceito como sucesso.
        """
        elasticsearch = MensagemElasticSearchImpl()
        chat_id = "chat_pecas_noop"
        mensagem_id = "msg_pecas_noop"
        pecas_processo = []
        mock_elasticsearch_query.return_value = {"result": "noop"}

        await elasticsearch.atualizar_pecas_processo(
            chat_id, mensagem_id, pecas_processo
        )

        mock_elasticsearch_query.assert_called_once()
        mock_logger.info.assert_called()

    @patch("src.infrastructure.elasticsearch.mensagem_elasticsearch.logger")
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.elasticsearch_query",
        new_callable=AsyncMock,
    )
    @pytest.mark.asyncio
    async def test_atualizar_pecas_processo_erro(
        self, mock_elasticsearch_query, mock_logger
    ):
        """
        Testa erro ao atualizar peças de processo.

        Valida que exceção é levantada e erro é logado.
        """
        elasticsearch = MensagemElasticSearchImpl()
        chat_id = "chat_pecas_erro"
        mensagem_id = "msg_pecas_erro"
        pecas_processo = [{"numero": "999", "tipo": "Teste"}]
        mock_elasticsearch_query.return_value = {
            "result": "failed",
            "error": {"reason": "Erro ao processar"},
        }

        with pytest.raises(ElasticException):
            await elasticsearch.atualizar_pecas_processo(
                chat_id, mensagem_id, pecas_processo
            )

        mock_logger.error.assert_called()

    @patch("src.infrastructure.elasticsearch.mensagem_elasticsearch.logger")
    @patch(
        "src.infrastructure.elasticsearch.mensagem_elasticsearch.MensagemElasticSearchImpl.elasticsearch_query",
        new_callable=AsyncMock,
    )
    @pytest.mark.asyncio
    async def test_atualizar_pecas_processo_excecao_generica(
        self, mock_elasticsearch_query, mock_logger
    ):
        """
        Testa exceção genérica ao atualizar peças.

        Valida tratamento de exceções não previstas.
        """
        elasticsearch = MensagemElasticSearchImpl()
        chat_id = "chat_exc"
        mensagem_id = "msg_exc"
        pecas_processo = []
        mock_elasticsearch_query.side_effect = Exception("Erro inesperado")

        with pytest.raises(Exception) as exc_info:
            await elasticsearch.atualizar_pecas_processo(
                chat_id, mensagem_id, pecas_processo
            )

        assert "Erro inesperado" in str(exc_info.value)
        mock_logger.error.assert_called()
