import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.documents import Document
from langchain_core.language_models import BaseLLM
from starlette.responses import StreamingResponse

from src.domain.agent import Agent
from src.domain.agent_core import AgentCore
from src.domain.schemas import ChatGptInput, ChatLLMResponse
from src.infrastructure.env import VERBOSE
from src.infrastructure.security_tokens import DecodedToken
from tests.util.mock_objects import MockObjects


class MockCallbackHandler(BaseCallbackHandler):
    def __init__(self):
        super().__init__()
        self.prompt_set = None

    async def aiter(self):
        # Simula o comportamento de um fluxo assíncrono
        for chunk in ["test_response"]:
            yield chunk

    def on_event(self, *args, **kwargs):
        pass

    def set_prompt(self, prompt: str):
        self.prompt_set = prompt

    def set_done(self, done_callable):
        self.done = done_callable


class MockTask:
    def __init__(self, coro):
        self._coro = coro

    def __await__(self):
        return self._coro.__await__()

    def cancel(self):
        pass


class TestAgentCore:
    @pytest.fixture
    def mock_dependencies(self, decoded_token):
        chatinput = ChatGptInput(
            arquivos_selecionados_prontos=[],
            arquivos_selecionados=[],
            stream=True,
            tool_selecionada=None,
            prompt_usuario="test prompt",
            top_documentos=5,
            correlacao_chamada_id="correlacao_id",
        )
        agent = Agent(
            msg_sistema="",
            parametro_tipo_busca=None,  # ou TipoBuscaEnum.NA se aplicável
            parametro_nome_indice_busca=None,  # ou NomeIndiceEnum.SISTEMA_CASA se aplicável
            use_llm_chain=True,
            tools=[],
            arquivos_busca="Sistema CASA",
        )
        app_origem = "test_app"

        return chatinput, agent, app_origem, decoded_token

    @patch("src.domain.llm.base.llm_base.tiktoken")
    def test_agentcore_initialization(self, mock_tiktoken, mock_dependencies):
        chatinput, agent, app_origem, token = mock_dependencies
        agent_core = AgentCore(
            chat_id="chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        assert agent_core.chatinput == chatinput
        assert agent_core.agent == agent
        assert agent_core.app_origem == app_origem
        assert agent_core.token == token
        assert agent_core.stream == chatinput.stream
        assert agent_core.verbose == VERBOSE

    @pytest.mark.asyncio
    async def test_prepara_prompt_sem_documentos(self, mock_dependencies):
        chatinput, agent, app_origem, token = mock_dependencies
        agent_core = AgentCore(
            chat_id="chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        agent_core.message_process_utils.create_mensagem = MagicMock(
            return_value="mensagem_mock"
        )

        result = await agent_core._prepara_prompt()

        assert agent_core.msg == "mensagem_mock"
        assert result == "mensagem_mock"

    @pytest.mark.asyncio
    async def test_prepara_prompt_documentos(self, mock_dependencies):
        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.arquivos_selecionados_prontos = ["doc1"]
        agent_core = AgentCore(
            chat_id="chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        mock_llm = MagicMock(spec=BaseLLM)
        agent_core._get_llm = MagicMock(return_value=mock_llm)
        agent_core._buscar_docs_relevantes = AsyncMock(
            return_value=({"content": "docs", "trechos": []}, False)
        )
        agent_core.message_process_utils.create_mensagem = MagicMock()

        # Mock da função 'ainvoke' na cadeia de execução
        with patch(
            "langchain.schema.runnable.RunnableSequence.ainvoke",
            new_callable=AsyncMock,
            return_value=json.dumps({"pergunta": "result"}),
        ):
            await agent_core._prepara_prompt_documentos()

        agent_core._buscar_docs_relevantes.assert_called_once_with(chatinput)
        agent_core.message_process_utils.create_mensagem.assert_called_once()

    @pytest.mark.asyncio
    async def test_buscar_docs_relevantes(self):
        chatinput = ChatGptInput(
            prompt_usuario="Test prompt",
            arquivos_selecionados_prontos=["doc1", "doc2"],
            top_documentos=5,
        )
        token = DecodedToken(
            login="test_user",
            siga_culs="value1",
            siga_nuls="value2",
            siga_clot="value3",
            siga_slot="value4",
            siga_lot="value5",
            siga_luls="value6",
        )

        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=AsyncMock(),
            app_origem="test_app",
            token=token,
        )

        with patch(
            "src.domain.agent_core.ArquivosUploadRetriever.get_trechos_relevantes",
            return_value={"content": "test_content", "trechos": []},
        ):
            # agent_core._find_documentos_utilizados = AsyncMock(
            #     return_value=["doc1", "doc2"]
            # )

            # src.domain.agent_core.ArquivosUploadRetriever.get_trechos_relevantes = AsyncMock(
            #     return_value={"content": "test_content", "trechos": []}
            # )

            # agent_core._find_documentos_utilizados = AsyncMock(
            #     return_value=["doc1", "doc2"]
            # )
            # agent_core._find_trechos_relevantes = AsyncMock(
            #     return_value={"content": "test_content", "trechos": []}
            # )

            result = await agent_core._buscar_docs_relevantes(chatinput)

            # agent_core._find_documentos_utilizados.assert_called_once_with(chatinput, token)
            # agent_core._find_trechos_relevantes.assert_called_once_with(
            #     token=token,
            #     docs_sel=["doc1", "doc2"],
            #     top_documents=chatinput.top_documentos,
            #     resp=None,
            # )
            assert result == {"content": "test_content", "trechos": []}

    @pytest.mark.asyncio
    async def test_get_response(self, mock_dependencies):
        mock_llm = AsyncMock()
        mock_prompt = MagicMock()
        mock_prompt.input_variables = [
            "input",
            "agent_scratchpad",
            "chat_history",
        ]  # Adicione as variáveis esperadas
        mock_prompt.format.return_value = (
            "test_prompt_formatted"  # Simula o retorno do método format
        )
        mock_callback = MockCallbackHandler()
        chatinput, agent, app_origem, token = mock_dependencies

        chatinput.tool_selecionada = "teste"

        with patch.object(AgentCore, "_get_llm", return_value=mock_llm):
            agent_core = AgentCore(
                chat_id="test_chat_id",
                chatinput=chatinput,
                agent=agent,
                app_origem=app_origem,
                token=token,
            )
            agent_core.historico = True
            agent_core.prompt = mock_prompt
            agent_core.callback = mock_callback

            mock_chain = MagicMock()
            mock_chain.with_config.return_value = mock_chain
            mock_chain.ainvoke = AsyncMock(return_value="test_response")

            with patch(
                "langchain.schema.runnable.RunnableSequence.ainvoke",
                return_value=mock_chain,
            ):
                mock_task = MockTask(mock_chain.ainvoke({"input": "test_prompt"}))
                with patch("asyncio.create_task", return_value=mock_task):
                    response = await agent_core._get_response(agent_core.chatinput)
                    assert response == "test_response"
                    assert mock_callback.prompt_set == mock_prompt.format(
                        **{"input": "test_prompt"}
                    )

    @pytest.mark.asyncio
    async def test_get_response_by_streaming(self, mock_dependencies):
        mock_llm = AsyncMock()
        mock_prompt = MagicMock()
        mock_callback = MockCallbackHandler()
        chatinput, agent, app_origem, token = mock_dependencies

        with patch.object(AgentCore, "_get_llm", return_value=mock_llm):
            agent_core = AgentCore(
                chat_id="test_chat_id",
                chatinput=chatinput,
                agent=agent,
                app_origem=app_origem,
                token=token,
            )
            agent_core.historico = True
            agent_core.prompt = mock_prompt
            agent_core.callback = mock_callback
            agent_core.msg1 = MockObjects.mock_mensagem
            agent_core.msg2 = MockObjects.mock_mensagem
            agent_core.msg = MockObjects.mock_mensagem
            mock_chain = MagicMock()
            mock_chain.with_config.return_value = mock_chain
            mock_chain.ainvoke = AsyncMock(return_value="test_response")

            with patch(
                "langchain.schema.runnable.RunnableSequence.ainvoke",
                return_value=mock_chain,
            ):
                mock_task = MockTask(mock_chain.ainvoke({"input": "test_prompt"}))
                with patch("asyncio.create_task", return_value=mock_task):
                    mock_callback.set_done(AsyncMock())
                    response = []
                    async for chunk in agent_core._get_response_by_streaming(
                        agent_core.chatinput, "test_title"
                    ):
                        response.append(chunk)

                    assert len(response) == 2
                    response_data = json.loads(response[0].strip())
                    assert response_data["chat_id"] == "test_chat_id"
                    assert response_data["chat_titulo"] == "test_title"
                    assert response_data["response"] == "test_response"

    @pytest.mark.asyncio
    async def test_executar_prompt_not_new_chat(self, mock_dependencies):
        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.stream = False
        agent_core = AgentCore(
            chat_id="new_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        agent_core._define_model = AsyncMock()
        agent_core._criar_novo_chat_com_input = AsyncMock(
            return_value=("new_chat_id", "new_title")
        )
        agent_core._carregar_historico_para_prompt = AsyncMock(return_value=[])
        agent_core._prepara_prompt = AsyncMock()
        agent_core._registrar_mensagens = AsyncMock()
        agent_core._processar_resposta_adapter_stream = AsyncMock(
            return_value=StreamingResponse
        )
        agent_core._processar_resposta = AsyncMock(return_value=ChatLLMResponse)
        agent_core._enviar_resposta_por_stream = AsyncMock(
            return_value=StreamingResponse
        )
        agent_core.client_app_header = "chat-tcu-playground"
        await agent_core.executar_prompt()

        agent_core._define_model.assert_called_once_with(
            arg_model=chatinput.parametro_modelo_llm
        )

        agent_core._carregar_historico_para_prompt.assert_called_once_with(
            chat_id="new_chat_id", login=token.login, app_origem=app_origem
        )

        agent_core._prepara_prompt.assert_called_once()
        agent_core._registrar_mensagens.assert_called_once_with(
            chat_id="new_chat_id", chatinput=chatinput
        )
        agent_core._processar_resposta.assert_called_once_with(
            chat_id="new_chat_id", chatinput=chatinput, titulo=""
        )

    @pytest.mark.asyncio
    async def test_executar_prompt_not_new_chat(self, mock_dependencies):
        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.stream = False
        agent_core = AgentCore(
            chat_id="new_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        agent_core._define_model = AsyncMock()
        agent_core._criar_novo_chat_com_input = AsyncMock(
            return_value=("new_chat_id", "new_title", None)
        )
        agent_core._prepara_prompt = AsyncMock()
        agent_core._registrar_mensagens = AsyncMock()
        agent_core._processar_resposta_adapter_stream = AsyncMock(
            return_value=StreamingResponse
        )
        agent_core._processar_resposta = AsyncMock(return_value=ChatLLMResponse)
        agent_core._enviar_resposta_por_stream = AsyncMock(
            return_value=StreamingResponse
        )
        agent_core.client_app_header = "chat-tcu-playground"

        # Mock do método da classe para evitar chamada real
        with patch(
            "src.util.sagas.saga_maestro.SagaMaestro.executa_e_registra_step_bloqueante",
            new=AsyncMock(return_value="test prompt"),
        ):
            await agent_core.executar_prompt()

        agent_core._define_model.assert_called_once_with(
            arg_model=chatinput.parametro_modelo_llm
        )
        agent_core._prepara_prompt.assert_called_once()
        agent_core._registrar_mensagens.assert_called_once_with(
            chat_id="new_chat_id", chatinput=chatinput
        )
        agent_core._processar_resposta.assert_called_once_with(
            chat_id="new_chat_id", chatinput=chatinput, titulo="test prompt"
        )

    @patch("src.domain.agent_core.RetrieverRelevantDocumentsFactory.create_retriever")
    @pytest.mark.asyncio
    async def test_prepara_prompt_tool_especifica(
        self, mock_create_retriever, mock_dependencies
    ):
        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.tool_selecionada = "JURISPRUDENCIA"
        agent_core = AgentCore(
            chat_id=None,
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        mock_retriever = AsyncMock()
        doc = Document(
            page_content="Test output",
        )
        mock_retriever.execute.return_value = [doc]
        mock_create_retriever.return_value = mock_retriever

        await agent_core._prepara_prompt_tool_especifica()

        assert agent_core.agent.msg_sistema == ""

    @patch("src.domain.agent_core.RetrieverRelevantDocumentsFactory.create_retriever")
    @pytest.mark.asyncio
    async def test_prepara_prompt_tool_especifica_administrativa(
        self, mock_create_retriever, mock_dependencies
    ):
        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.tool_selecionada = "ADMINISTRATIVA"
        agent_core = AgentCore(
            chat_id=None,
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        mock_retriever = AsyncMock()
        doc = Document(
            page_content="Test output",
        )
        mock_retriever.execute.return_value = [doc]
        mock_create_retriever.return_value = mock_retriever

        await agent_core._prepara_prompt_tool_especifica()

        assert agent_core.agent.msg_sistema == ""

    @pytest.mark.asyncio
    async def test_verify_and_create_chat_new_chat(self, mock_dependencies):
        chatinput, agent, app_origem, token = mock_dependencies
        agent_core = AgentCore(
            chat_id=None,
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        with patch(
            "src.domain.llm.base.llm_base_elasticsearch.LLMBaseElasticSearch.criar_novo_chat_com_input",
            new=AsyncMock(return_value=("new_chat_id", "new_title", None)),
        ):
            await agent_core.verify_and_create_chat()

            assert agent_core.chat_id == "new_chat_id"
            assert agent_core.historico == []

    @pytest.mark.asyncio
    async def test_verify_and_create_chat_existing_chat(self, mock_dependencies):
        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.parametro_modelo_llm = "gpt-4"
        agent_core = AgentCore(
            chat_id="existing_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        mock_historico = []

        with patch(
            "src.domain.llm.base.llm_base_elasticsearch.LLMBaseElasticSearch.carregar_historico_para_prompt",
            new=AsyncMock(return_value=mock_historico),
        ):
            titulo = await agent_core.verify_and_create_chat()

            assert agent_core.chat_id == "existing_chat_id"
            assert agent_core.historico == mock_historico

    @pytest.mark.asyncio
    async def test_send_response_without_sse_handler_no_stream(self, mock_dependencies):
        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.stream = False
        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        agent_core._processar_resposta = AsyncMock(return_value=ChatLLMResponse)

        result = await agent_core.send_response(titulo="test_title")

        agent_core._processar_resposta.assert_called_once_with(
            chat_id="test_chat_id", chatinput=chatinput, titulo="test_title"
        )

    @pytest.mark.asyncio
    async def test_send_response_with_stream(self, mock_dependencies):
        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.stream = True
        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        mock_streaming = MagicMock(spec=StreamingResponse)
        agent_core._enviar_resposta_por_stream = MagicMock(return_value=mock_streaming)

        result = await agent_core.send_response(titulo="test_title")

        agent_core._enviar_resposta_por_stream.assert_called_once_with(
            chatinput=chatinput, titulo="test_title"
        )
        assert result == mock_streaming

    @pytest.mark.asyncio
    async def test_get_response_with_sumarizacao(self, mock_dependencies):
        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.tool_selecionada = "SUMARIZACAO"
        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        with patch.object(
            agent_core,
            "_AgentCore__executar_sumarizador_legado",
            new=AsyncMock(return_value="summary_result"),
        ):
            result = await agent_core._get_response(chatinput)

            assert result == "summary_result"

    @pytest.mark.asyncio
    async def test_get_response_cancelled_error(self, mock_dependencies):
        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.tool_selecionada = "TEST"
        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        agent_core.prompt = MagicMock()
        agent_core.historico = []
        agent_core.callback = MockCallbackHandler()

        with patch.object(agent_core, "_get_llm", return_value=AsyncMock()):
            with patch("asyncio.create_task", side_effect=asyncio.CancelledError()):
                result = await agent_core._get_response(chatinput)

                assert result == ""

    @pytest.mark.asyncio
    async def test_prepara_prompt_with_tool_selecionada(self, mock_dependencies):
        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.tool_selecionada = "JURISPRUDENCIA"
        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        agent_core.message_process_utils.create_mensagem = MagicMock(
            return_value="mensagem_mock"
        )
        agent_core._prepara_prompt_tool_especifica = AsyncMock()

        result = await agent_core._prepara_prompt()

        agent_core._prepara_prompt_tool_especifica.assert_called_once()
        assert agent_core.msg == "mensagem_mock"

    @pytest.mark.asyncio
    async def test_prepara_prompt_documentos_with_developer_role(
        self, mock_dependencies
    ):
        from src.infrastructure.roles import DESENVOLVEDOR
        from src.infrastructure.security_tokens import DecodedToken

        chatinput, agent, app_origem, _ = mock_dependencies

        token = DecodedToken(
            login="dev_user",
            siga_culs="value1",
            siga_nuls="value2",
            siga_clot="value3",
            siga_slot="value4",
            siga_lot="value5",
            siga_luls="value6",
            siga_roles=[DESENVOLVEDOR],
        )

        chatinput.arquivos_selecionados_prontos = ["doc1"]
        agent.msg_sistema = "Test message ###Sources: {sources}"

        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        agent_core._buscar_docs_relevantes = AsyncMock(
            return_value=({"content": "test content", "trechos": []}, False)
        )
        agent_core.message_process_utils.create_mensagem = MagicMock()

        await agent_core._prepara_prompt_documentos()

        assert "###Sources:" not in agent_core.agent.msg_sistema
        assert "<sourceschattcu>" in chatinput.prompt_usuario

    @pytest.mark.asyncio
    async def test_send_response_with_o1_model(self, mock_dependencies):
        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.parametro_modelo_llm = "o1"
        chatinput.stream = False
        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
            client_app_header="chat-tcu-playground",
        )

        agent_core._processar_resposta_adapter_stream = AsyncMock(
            return_value=StreamingResponse
        )

        result = await agent_core.send_response(titulo="test_title")

        agent_core._processar_resposta_adapter_stream.assert_called_once_with(
            chat_id="test_chat_id", chatinput=chatinput, titulo="test_title"
        )

    @pytest.mark.asyncio
    async def test_get_response_by_streaming_with_sumarizacao(self, mock_dependencies):
        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.tool_selecionada = "SUMARIZACAO"
        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        agent_core.msg1 = MockObjects.mock_mensagem
        agent_core.msg2 = MockObjects.mock_mensagem
        agent_core.msg = MockObjects.mock_mensagem

        with patch.object(
            agent_core,
            "_AgentCore__executar_sumarizador_legado",
            new=AsyncMock(return_value="summary"),
        ):
            response = []
            async for chunk in agent_core._get_response_by_streaming(
                chatinput, "test_title"
            ):
                response.append(chunk)

            assert len(response) == 1
            response_data = json.loads(response[0].strip())
            assert response_data["response"] == "summary"

    @pytest.mark.asyncio
    async def test_get_response_by_streaming_rate_limit_error(self, mock_dependencies):
        from openai import RateLimitError

        chatinput, agent, app_origem, token = mock_dependencies
        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        agent_core.msg1 = MockObjects.mock_mensagem
        agent_core.msg2 = MockObjects.mock_mensagem
        agent_core.msg = MockObjects.mock_mensagem
        agent_core.prompt = MagicMock()
        agent_core.historico = []
        agent_core.callback = MockCallbackHandler()

        error_message = '{"message": "Rate limit exceeded"}'
        mock_error = RateLimitError(
            message=f"Error code: 429 - {error_message}",
            response=MagicMock(),
            body=None,
        )
        mock_error.code = 429

        with patch.object(agent_core, "_get_llm", return_value=AsyncMock()):
            with patch.object(
                agent_core.stream_process_utils,
                "get_task_llm",
                side_effect=mock_error,
            ):
                response = []
                async for chunk in agent_core._get_response_by_streaming(
                    chatinput, "test_title"
                ):
                    response.append(chunk)

                assert len(response) == 1
                error_data = json.loads(response[0])
                assert error_data["status"] == 429

    @pytest.mark.asyncio
    async def test_get_response_by_streaming_generic_error(self, mock_dependencies):
        chatinput, agent, app_origem, token = mock_dependencies
        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        agent_core.msg1 = MockObjects.mock_mensagem
        agent_core.msg2 = MockObjects.mock_mensagem
        agent_core.msg = MockObjects.mock_mensagem
        agent_core.prompt = MagicMock()
        agent_core.historico = []
        agent_core.callback = MockCallbackHandler()

        with patch.object(agent_core, "_get_llm", return_value=AsyncMock()):
            with patch.object(
                agent_core.stream_process_utils,
                "get_task_llm",
                side_effect=Exception("Test error"),
            ):
                response = []
                async for chunk in agent_core._get_response_by_streaming(
                    chatinput, "test_title"
                ):
                    response.append(chunk)

                assert len(response) == 1
                error_data = json.loads(response[0])
                assert error_data["status"] == 0
                assert "Test error" in error_data["message"]

    @pytest.mark.asyncio
    async def test_verify_and_create_chat_with_image_error(self, mock_dependencies):
        from src.exceptions import BusinessException

        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.parametro_modelo_llm = "gpt-4"
        agent_core = AgentCore(
            chat_id="existing_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        mock_historico = [{"role": "user", "content": [{"type": "image_url"}]}]

        with (
            patch(
                "src.domain.llm.base.llm_base_elasticsearch.LLMBaseElasticSearch.carregar_historico_para_prompt",
                new=AsyncMock(return_value=mock_historico),
            ),
            patch(
                "src.domain.llm.tools.image_handler.verifica_mensagem_com_imagem",
                new=AsyncMock(return_value=False),
            ),
        ):
            with pytest.raises(BusinessException) as exc_info:
                await agent_core.verify_and_create_chat()

            assert exc_info.value.code == 101

    @pytest.mark.asyncio
    async def test_prepara_prompt_with_arquivos_selecionados(self, mock_dependencies):
        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.arquivos_selecionados = ["doc1"]
        chatinput.tool_selecionada = None
        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        agent_core._prepara_prompt_documentos = AsyncMock()

        result = await agent_core._prepara_prompt()

        agent_core._prepara_prompt_documentos.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_response_generic_error(self, mock_dependencies):
        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.tool_selecionada = "TEST"
        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        agent_core.prompt = MagicMock()
        agent_core.historico = []
        agent_core.callback = MockCallbackHandler()

        with patch.object(agent_core, "_get_llm", side_effect=Exception("Test error")):
            with pytest.raises(Exception) as exc_info:
                await agent_core._get_response(chatinput)

            assert "Test error" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_prepara_prompt_with_agent_id(self, mock_dependencies):
        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.arquivos_selecionados_prontos = ["doc1"]
        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
            agent_id="agent_123",
        )

        agent_core.message_process_utils.create_mensagem = MagicMock(
            return_value="mensagem_mock"
        )

        result = await agent_core._prepara_prompt()

        assert agent_core.msg == "mensagem_mock"

    @pytest.mark.asyncio
    async def test_send_response_with_sse_handler(self, mock_dependencies):
        from src.infrastructure.lang_graph.utils.llm_streams_utils import (
            EventSseStreamHandler,
        )

        chatinput, agent, app_origem, token = mock_dependencies
        sse_handler = MagicMock(spec=EventSseStreamHandler)
        sse_handler.send_metadata_as_done = AsyncMock()
        sse_handler.send_stop_stream = AsyncMock()

        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
            sse_handler=sse_handler,
        )

        agent_core._send_response_with_sse_handler = AsyncMock()

        await agent_core.send_response(titulo="test_title")

        agent_core._send_response_with_sse_handler.assert_called_once_with(
            titulo="test_title"
        )

    @pytest.mark.asyncio
    async def test_get_response_without_tool_selecionada(self, mock_dependencies):
        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.tool_selecionada = None
        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        agent_core.prompt = MagicMock()
        agent_core.historico = []
        agent_core.callback = MockCallbackHandler()
        agent_core.msg2 = MockObjects.mock_mensagem

        mock_executor = MagicMock()
        agent_core._get_agent_executor = MagicMock(return_value=mock_executor)

        async def mock_task():
            pass

        agent_core.stream_process_utils.get_task_executor = MagicMock(
            return_value=mock_task()
        )

        result = await agent_core._get_response(chatinput)

        agent_core._get_agent_executor.assert_called_once()

    @pytest.mark.asyncio
    async def test_call_llm_with_tool_sources_with_structured_output(
        self, mock_dependencies
    ):
        """
        Testa a chamada do LLM com fontes de ferramenta e saída estruturada.
        """
        from src.infrastructure.lang_graph.utils.llm_streams_utils import (
            EventSseStreamHandler,
        )

        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.tool_selecionada = "JURISPRUDENCIA"

        sse_handler = MagicMock(spec=EventSseStreamHandler)
        sse_handler.send_start_step = AsyncMock()

        mock_schema = {"type": "object", "properties": {"result": {"type": "string"}}}

        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
            sse_handler=sse_handler,
            structured_output=mock_schema,
        )

        agent_core.msg = MockObjects.mock_mensagem
        agent_core.msg2 = MockObjects.mock_mensagem
        agent_core.historico = []

        mock_llm = AsyncMock()
        agent_core._get_llm = MagicMock(return_value=mock_llm)

        from langchain_core.messages import HumanMessage

        messages = [HumanMessage(content="test")]

        with patch(
            "src.infrastructure.lang_graph.utils.llm_streams_utils.LLMHandler.send",
            new=AsyncMock(
                return_value=(
                    "full_response",
                    "reasoning_content",
                    [],
                    MagicMock(response_metadata={}),
                )
            ),
        ):
            await agent_core._call_llm_with_tool_sources(messages, "test_prompt")

            assert agent_core.msg2.conteudo == "full_response"
            assert agent_core.msg2.raciocinio == "reasoning_content"

    @pytest.mark.asyncio
    async def test_finalizacao_envio_chunk(self, mock_dependencies):
        """
        Testa a finalização do envio de chunk com SSE handler.
        """
        from src.infrastructure.lang_graph.utils.llm_streams_utils import (
            EventSseStreamHandler,
        )

        chatinput, agent, app_origem, token = mock_dependencies

        sse_handler = MagicMock(spec=EventSseStreamHandler)
        sse_handler.send_metadata_as_done = AsyncMock()

        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
            sse_handler=sse_handler,
        )

        agent_core.msg = MockObjects.mock_mensagem
        agent_core.msg1 = MockObjects.mock_mensagem
        agent_core.msg2 = MockObjects.mock_mensagem

        await agent_core.finalizacao_envio_chunk()

        sse_handler.send_metadata_as_done.assert_called_once()

    @pytest.mark.asyncio
    async def test_aguardar_tasks_paralelas_com_excecoes(self, mock_dependencies):
        """
        Testa o aguardo de tarefas paralelas com exceções.
        """
        chatinput, agent, app_origem, token = mock_dependencies

        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        from src.util.sagas.saga_step import SagaStep

        async def mock_method_with_error():
            raise Exception("Test error")

        saga_step = SagaStep(
            name="test_step",
            method_target=mock_method_with_error,
        )

        agent_core.sagas_maestro.steps.append(saga_step)
        saga_step.task = asyncio.create_task(mock_method_with_error())

        await agent_core.aguardar_tasks_paralelas()

    @pytest.mark.asyncio
    async def test_saga_compensation_verify_and_create_chat(self, mock_dependencies):
        """
        Testa a compensação da saga de verificação e criação de chat.
        """
        chatinput, agent, app_origem, token = mock_dependencies

        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        agent_core.msg = MockObjects.mock_mensagem
        agent_core.msg1 = MockObjects.mock_mensagem
        agent_core.msg2 = MockObjects.mock_mensagem

        with patch(
            "src.domain.llm.base.llm_base_elasticsearch.LLMBaseElasticSearch.adicionar_mensagens",
            new=AsyncMock(),
        ) as mock_adicionar:
            await agent_core._saga_compensation_verify_and_create_chat()

            mock_adicionar.assert_called_once()
            assert agent_core.msg2.conteudo == "**cancelado pelo usuário**"

    @pytest.mark.asyncio
    async def test_resgate_task_inferencia_titulo_sem_task(self, mock_dependencies):
        """
        Testa o resgate da task de inferência de título quando a task não existe.
        """
        chatinput, agent, app_origem, token = mock_dependencies

        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        titulo = await agent_core.resgate_task_inferencia_titulo()

        assert titulo == "prejudicado na inferência."

    @pytest.mark.asyncio
    async def test_prepara_prompt_documentos_com_business_exception(
        self, mock_dependencies
    ):
        """
        Testa _prepara_prompt_documentos quando ocorre uma BusinessException.
        """
        from src.exceptions import BusinessException

        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.arquivos_selecionados_prontos = ["doc1"]
        agent.msg_sistema = "Test message ###Sources: {sources}"

        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        agent_core._buscar_docs_relevantes = AsyncMock(
            return_value=({"content": "test content", "trechos": []}, False)
        )

        agent_core.message_process_utils.create_mensagem = MagicMock(
            side_effect=Exception("Test error")
        )

        with pytest.raises(BusinessException) as exc_info:
            await agent_core._prepara_prompt_documentos()

        assert "Erro ao preparar prompt de documentos" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_send_response_with_sse_handler_com_erro(self, mock_dependencies):
        """
        Testa _send_response_with_sse_handler quando ocorre um erro genérico.
        """
        from src.infrastructure.lang_graph.utils.llm_streams_utils import (
            EventSseStreamHandler,
        )

        chatinput, agent, app_origem, token = mock_dependencies

        sse_handler = MagicMock(spec=EventSseStreamHandler)
        sse_handler.send_metadata_as_done = AsyncMock()
        sse_handler.send_business_error = AsyncMock()
        sse_handler.send_stop_stream = AsyncMock()

        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
            sse_handler=sse_handler,
        )

        agent_core.msg = MockObjects.mock_mensagem
        agent_core.msg1 = MockObjects.mock_mensagem
        agent_core.msg2 = MockObjects.mock_mensagem
        agent_core.historico = []
        agent_core.prompt = MagicMock()

        with patch.object(
            agent_core.sagas_maestro,
            "verificar_cancelamento",
            side_effect=Exception("Test error"),
        ):
            await agent_core._send_response_with_sse_handler(titulo="test_title")

            sse_handler.send_business_error.assert_called_once()
            sse_handler.send_stop_stream.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_response_with_sse_handler_com_task_cancelada(
        self, mock_dependencies
    ):
        """
        Testa _send_response_with_sse_handler quando a task é cancelada.
        """
        from src.exceptions import TaskCanceladaPorUsuarioException
        from src.infrastructure.lang_graph.utils.llm_streams_utils import (
            EventSseStreamHandler,
        )

        chatinput, agent, app_origem, token = mock_dependencies

        sse_handler = MagicMock(spec=EventSseStreamHandler)
        sse_handler.send_metadata_as_done = AsyncMock()
        sse_handler.send_stop_stream = AsyncMock()

        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
            sse_handler=sse_handler,
        )

        agent_core.msg = MockObjects.mock_mensagem
        agent_core.msg1 = MockObjects.mock_mensagem
        agent_core.msg2 = MockObjects.mock_mensagem
        agent_core.historico = []
        agent_core.prompt = MagicMock()

        with patch.object(
            agent_core.sagas_maestro,
            "verificar_cancelamento",
            side_effect=TaskCanceladaPorUsuarioException("Cancelado"),
        ):
            with patch.object(
                agent_core.sagas_maestro, "compensate", new=AsyncMock()
            ) as mock_compensate:
                await agent_core._send_response_with_sse_handler(titulo="test_title")

                mock_compensate.assert_called_once()
                sse_handler.send_stop_stream.assert_called_once()

    @pytest.mark.asyncio
    async def test_prepara_prompt_documentos_com_inteiro_teor(self, mock_dependencies):
        """
        Testa _prepara_prompt_documentos quando inteiro_teor é True.
        """
        chatinput, agent, app_origem, token = mock_dependencies
        chatinput.arquivos_selecionados_prontos = ["doc1"]

        agent_core = AgentCore(
            chat_id="test_chat_id",
            chatinput=chatinput,
            agent=agent,
            app_origem=app_origem,
            token=token,
        )

        agent_core._buscar_docs_relevantes = AsyncMock(
            return_value=({"content": "test content", "trechos": []}, True)
        )
        agent_core.message_process_utils.create_mensagem = MagicMock()

        await agent_core._prepara_prompt_documentos()

        # Verifica se o prompt de inteiro teor foi aplicado
        assert agent_core.agent.msg_sistema is not None
