from unittest.mock import AsyncMock, MagicMock

import pytest

from src.domain.llm.base.llm_base_elasticsearch import LLMBaseElasticSearch
from src.domain.schemas import ChatGptInput
from src.exceptions import BusinessException
from src.infrastructure.roles import DESENVOLVEDOR
from src.infrastructure.security_tokens import DecodedToken
from tests.util.mock_objects import MockObjects


class DummyChatOut:
    def __init__(self, titulo):
        self.titulo = titulo

    def __getitem__(self, item):
        # Allow dict-like access for compatibility with test expectations
        if item == "titulo":
            return self.titulo
        raise KeyError(item)


class TestLLMBaseElasticSearch:
    @pytest.mark.asyncio
    async def test_criar_novo_chat_com_input(self, mocker):
        mocker.patch(
            "src.infrastructure.elasticsearch.elasticsearch.ElasticSearch.criar_novo_chat",
            new_callable=AsyncMock,
        )
        mocker.patch(
            "src.infrastructure.elasticsearch.elasticsearch.ElasticSearch.listar_chats_paginado",
            new_callable=AsyncMock,
        )
        chat_input = ChatGptInput(
            prompt_usuario="There are many variations of passages of Lorem Ipsum available"
            ", but the majority have suffered alteration in some"
        )
        token_usr = DecodedToken(
            login="test_user",
            siga_culs="value1",
            siga_nuls="value2",
            siga_clot="value3",
            siga_slot="value4",
            siga_lot="value5",
            siga_luls="value6",
        )
        app_origem = "app"

        chat_id, titulo, _ = await LLMBaseElasticSearch.criar_novo_chat_com_input(
            chat_input, "teste", token_usr, app_origem
        )

        assert chat_id is not None
        assert titulo == (
            "There are many variations of passages of Lorem Ipsum available, but the "
            "majority have suffered alter..."
        )

    @pytest.mark.asyncio
    async def test_carregar_historico_para_prompt(self, mocker):
        mocker.patch(
            "src.infrastructure.elasticsearch.elasticsearch.ElasticSearch.buscar_chat",
            new_callable=AsyncMock,
            return_value=MockObjects.mock_chat,
        )
        chat_id = "123"
        login = "user"

        historico = await LLMBaseElasticSearch.carregar_historico_para_prompt(
            chat_id, login, "app_origem"
        )

        assert isinstance(historico, list)

    @pytest.mark.asyncio
    async def test_adicionar_mensagem(self, mocker):
        mocker.patch(
            "src.infrastructure.elasticsearch.elasticsearch.ElasticSearch.adicionar_mensagem",
            new_callable=AsyncMock,
        )
        cod_chat = "123"
        mensagem = MockObjects.mock_mensagem

        await LLMBaseElasticSearch.adicionar_mensagem(cod_chat, mensagem)

        assert True

    @pytest.mark.asyncio
    async def test_adicionar_mensagens(self, mocker):
        mocker.patch(
            "src.infrastructure.elasticsearch.elasticsearch.ElasticSearch.adicionar_mensagem",
            new_callable=AsyncMock,
        )
        cod_chat = "123"
        mensagens = [MockObjects.mock_mensagem]

        await LLMBaseElasticSearch.adicionar_mensagens(cod_chat, mensagens)

        assert True

    @pytest.mark.asyncio
    async def test_inferir_titulo_chat(self, mocker):
        mock_lista_chats = mocker.AsyncMock()
        mock_lista_chats.chats = [mocker.Mock(titulo="Titulo existente")]
        mocker.patch(
            "src.infrastructure.elasticsearch.elasticsearch.ElasticSearch.listar_chats_paginado",
            new_callable=AsyncMock,
            return_value=mock_lista_chats,
        )
        mocker.patch(
            "src.util.app_verification.verificar_app_origem",
            new_callable=AsyncMock,
            return_value=["app"],
        )
        mock_llm_response = mocker.Mock(content="Titulo gerado [modelo]")
        mocker.patch(
            "src.infrastructure.lang_graph.utils.llm_streams_utils.LLMHandler.call_llm_structured_without_event",
            new_callable=AsyncMock,
            return_value=mock_llm_response,
        )

        mocker.patch(
            "src.core.llm.model_factory.ModelFactory.get_model",
            new_callable=mocker.Mock,
            return_value=mocker.Mock(),
        )

        chat_input = ChatGptInput(
            prompt_usuario="Teste de prompt", parametro_modelo_llm="modelo"
        )
        token_usr = DecodedToken(
            login="test_user",
            siga_roles=[DESENVOLVEDOR],
            siga_culs="value1",
            siga_nuls="value2",
            siga_clot="value3",
            siga_slot="value4",
            siga_lot="value5",
            siga_luls="value6",
        )
        app_origem = "app"

        elastic_mock = mocker.AsyncMock()
        chat_id = "chat123"
        titulo = await LLMBaseElasticSearch._inferir_atualizar_titulo_chat(
            chat_input, token_usr, app_origem, elastic=elastic_mock, chat_id=chat_id
        )
        assert titulo == "Titulo gerado [modelo]"

    def test_prompt_none_lanca_excecao(self):
        with pytest.raises(BusinessException) as excinfo:
            LLMBaseElasticSearch._captura_insumo_janela_inferencia(10, None)
        assert "O prompt do usuário não pode ser vazio." in str(excinfo.value)

    def test_prompt_string_vazia_lanca_excecao(self):
        with pytest.raises(BusinessException) as excinfo:
            LLMBaseElasticSearch._captura_insumo_janela_inferencia(10, "")
        assert "O prompt do usuário não pode ser vazio." in str(excinfo.value)

    def test_prompt_apenas_espacos_lanca_excecao(self):
        with pytest.raises(BusinessException) as excinfo:
            LLMBaseElasticSearch._captura_insumo_janela_inferencia(10, "   ")
        assert "O prompt do usuário não pode ser vazio." in str(excinfo.value)

    def test_prompt_menor_que_limite_retorna_completo(self):
        prompt = "short prompt"
        result = LLMBaseElasticSearch._captura_insumo_janela_inferencia(100, prompt)
        assert result == prompt

    def test_prompt_exatamente_dobro_limite_retorna_completo(self):
        prompt = "a" * 20
        result = LLMBaseElasticSearch._captura_insumo_janela_inferencia(10, prompt)
        assert result == prompt

    def test_prompt_maior_que_dobro_limite_retorna_fatiado(self):
        prompt = "a" * 30
        limite = 10
        result = LLMBaseElasticSearch._captura_insumo_janela_inferencia(limite, prompt)
        expected = prompt[:limite] + "\n...\n" + prompt[-limite:]
        assert result == expected

    def test_monta_prompt_inferencia_sem_chats(self):
        chatinput = ChatGptInput(
            prompt_usuario="Pergunta do usuário", parametro_modelo_llm="gpt-4"
        )
        prompt = "Pergunta do usuário"
        chats = []
        msgs = LLMBaseElasticSearch._monta_prompt_inferencia(chatinput, prompt, chats)
        assert isinstance(msgs, list)
        system_msgs = [
            m["content"] if isinstance(m, dict) else m.content
            for m in msgs
            if (m.get("role") if isinstance(m, dict) else getattr(m, "type", None))
            == "system"
        ]
        assert any("gerador de títulos ultra-concisos" in msg for msg in system_msgs)
        human_msgs = [
            m["content"] if isinstance(m, dict) else m.content
            for m in msgs
            if (m.get("role") if isinstance(m, dict) else getattr(m, "type", None))
            == "human"
        ]
        assert any("Pergunta do usuário" in msg for msg in human_msgs)

    def test_monta_prompt_inferencia_com_chats(self):
        chatinput = ChatGptInput(prompt_usuario="Outra pergunta")
        prompt = "Outra pergunta"
        chats = [DummyChatOut("Titulo 1"), DummyChatOut("Titulo 2")]
        msgs = LLMBaseElasticSearch._monta_prompt_inferencia(chatinput, prompt, chats)
        system_msgs = [
            m["content"] if isinstance(m, dict) else m.content
            for m in msgs
            if (m.get("role") if isinstance(m, dict) else getattr(m, "type", None))
            == "system"
        ]
        assert "Titulo 1" in system_msgs[0]
        assert "Titulo 2" in system_msgs[0]

    def test_monta_prompt_inferencia_titulos_unicos(self):
        chatinput = ChatGptInput(prompt_usuario="Teste", parametro_modelo_llm="gpt-4")
        prompt = "Teste"
        chats = [DummyChatOut("Resumo de reunião"), DummyChatOut("Resumo da reunião")]
        msgs = LLMBaseElasticSearch._monta_prompt_inferencia(chatinput, prompt, chats)
        system_msgs = [
            m["content"] if isinstance(m, dict) else m.content
            for m in msgs
            if (m.get("role") if isinstance(m, dict) else getattr(m, "type", None))
            == "system"
        ]
        assert "Resumo de reunião" in system_msgs[0]
        assert "Resumo da reunião" in system_msgs[0]
        assert "Se o título pretendido colidir com a lista abaixo" in system_msgs[0]

    @pytest.mark.asyncio
    async def test_inferir_titulo_chat_gabi_calls_dependencies(self, mocker):
        chatinput = ChatGptInput(
            prompt_usuario="Conteúdo Diverso",
            arquivos_selecionados_prontos=["hash123"],
            parametro_modelo_llm="gpt-4",
        )
        token_usr = DecodedToken(
            login="test_user",
            siga_roles=["DESENVOLVEDOR"],
            siga_culs="value1",
            siga_nuls="value2",
            siga_clot="value3",
            siga_slot="value4",
            siga_lot="value5",
            siga_luls="test_user",
        )
        app_origem = "app"
        elastic = AsyncMock()

        mock_aisearch_client = AsyncMock()
        mock_aisearch_client.buscar_resumo_por_id_secao = AsyncMock(
            return_value="Resumo do arquivo"
        )
        mock_documentocs = mocker.patch(
            "src.domain.llm.base.llm_base_elasticsearch.DocumentoCS",
            return_value=mock_aisearch_client,
        )

        mock_metadado = MagicMock()
        mock_metadado.nome_blob = "nome_blob"
        mock_uploadmongo = mocker.patch(
            "src.domain.llm.base.llm_base_elasticsearch.UploadMongo.buscar_arquivo_existente",
            new_callable=AsyncMock,
            return_value=mock_metadado,
        )

        mocker.patch.object(
            LLMBaseElasticSearch,
            "_inferir_atualizar_titulo_chat",
            new_callable=AsyncMock,
            return_value="Titulo Inferido",
        )

        chat_id = "chat123"
        titulo = await LLMBaseElasticSearch._inferir_atualizar_titulo_chat_gabi(
            chatinput, token_usr, app_origem, elastic, chat_id=chat_id
        )

        mock_documentocs.assert_called_once()
        mock_uploadmongo.assert_awaited_once_with("hash123", "test_user")
        mock_aisearch_client.buscar_resumo_por_id_secao.assert_awaited_once()
        LLMBaseElasticSearch._inferir_atualizar_titulo_chat.assert_awaited_once()
        assert titulo == "Titulo Inferido"

    @pytest.mark.asyncio
    async def test_inferir_titulo_chat_gabi_resumo_and_title_combined(self, mocker):
        """Teste acabou deprecado, será mantido somente para garantir cobertura e caso tenha\
            que retornar com a feture de título combinado com tipo de execução Gabi"""
        chatinput = ChatGptInput(
            prompt_usuario="Reunião",
            arquivos_selecionados_prontos=["hash456"],
            parametro_modelo_llm="gpt-3.5",
        )
        token_usr = DecodedToken(
            login="user2",
            siga_roles=["PREVIEW"],
            siga_culs="value1",
            siga_nuls="value2",
            siga_clot="value3",
            siga_slot="value4",
            siga_lot="value5",
            siga_luls="user2",
        )
        app_origem = "app"
        elastic = AsyncMock()

        mock_aisearch_client = AsyncMock()
        mock_aisearch_client.buscar_resumo_por_id_secao = AsyncMock(
            return_value="Resumo especial"
        )
        mocker.patch(
            "src.domain.llm.base.llm_base_elasticsearch.DocumentoCS",
            return_value=mock_aisearch_client,
        )

        mock_metadado = MagicMock()
        mock_metadado.nome_blob = "arquivo_reuniao"
        mocker.patch(
            "src.domain.llm.base.llm_base_elasticsearch.UploadMongo.buscar_arquivo_existente",
            new_callable=AsyncMock,
            return_value=mock_metadado,
        )

        mocker.patch.object(
            LLMBaseElasticSearch,
            "_inferir_atualizar_titulo_chat",
            new_callable=AsyncMock,
            return_value="Titulo Gabi",
        )

        chat_id = "chat456"
        titulo = await LLMBaseElasticSearch._inferir_atualizar_titulo_chat_gabi(
            chatinput, token_usr, app_origem, elastic, chat_id=chat_id
        )

        assert titulo == "Titulo Gabi"
