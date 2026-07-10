"""Testes para o módulo azure_chattcu_model.

Este módulo contém testes unitários para validar o comportamento das classes
e funções do módulo azure_chattcu_model, incluindo parse_messages,
OpenAILoggingTransport, AzureSearchCaller e AzureChatTCU.
"""

import unittest
from unittest.mock import MagicMock, Mock, patch

import httpx
from langchain_core.messages import (
    AIMessage,
    FunctionMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)

from src.core.llm.azure_chattcu_model import (
    AzureChatTCU,
    AzureSearchCaller,
    OpenAILoggingTransport,
    parse_messages,
)


class TestParseMessages(unittest.TestCase):
    """Testes para a função parse_messages."""

    def test_parse_system_message(self):
        """Testa o parsing de SystemMessage."""
        messages = [SystemMessage(content="Você é um assistente útil.")]
        result, consulta = parse_messages(messages)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["type"], "message")
        self.assertEqual(result[0]["role"], "system")
        self.assertEqual(result[0]["content"], "Você é um assistente útil.")
        self.assertEqual(consulta, "")

    def test_parse_human_message_text(self):
        """Testa o parsing de HumanMessage com texto simples."""
        messages = [HumanMessage(content="Olá, como você está?")]
        result, consulta = parse_messages(messages)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["type"], "message")
        self.assertEqual(result[0]["role"], "user")
        self.assertEqual(result[0]["content"], "Olá, como você está?")
        self.assertEqual(consulta, "Olá, como você está?")

    def test_parse_human_message_with_image_list(self):
        """Testa o parsing de HumanMessage com lista contendo imagem."""
        messages = [
            HumanMessage(
                content=[
                    {"type": "text", "text": "Descreva esta imagem"},
                    {
                        "type": "image",
                        "data": "base64encodeddata",
                        "mime_type": "image/png",
                    },
                ]
            )
        ]
        result, consulta = parse_messages(messages)

        self.assertEqual(len(result), 1)
        # Verifica conversão de tipo
        self.assertEqual(result[0]["content"][0]["type"], "input_text")
        self.assertEqual(result[0]["content"][1]["type"], "input_image")
        self.assertIn("image_url", result[0]["content"][1])

    def test_parse_human_message_with_image_url_dict(self):
        """Testa o parsing de HumanMessage com image_url como dict."""
        messages = [
            HumanMessage(
                content=[
                    {"type": "text", "text": "Analise"},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": "https://example.com/img.jpg",
                            "detail": "high",
                        },
                    },
                ]
            )
        ]
        result, consulta = parse_messages(messages)

        # Verifica que o formato foi convertido
        self.assertEqual(
            result[0]["content"][1]["image_url"], "https://example.com/img.jpg"
        )
        self.assertEqual(result[0]["content"][1]["detail"], "high")

    def test_parse_ai_message_text(self):
        """Testa o parsing de AIMessage com texto."""
        messages = [AIMessage(content="Esta é minha resposta.")]
        result, consulta = parse_messages(messages)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["type"], "message")
        self.assertEqual(result[0]["role"], "assistant")
        self.assertEqual(result[0]["content"], "Esta é minha resposta.")

    def test_parse_ai_message_with_tool_calls(self):
        """Testa o parsing de AIMessage com tool_calls."""
        messages = [
            AIMessage(
                content="Vou buscar isso",
                tool_calls=[
                    {
                        "id": "call_123",
                        "name": "buscar_info",
                        "args": {"query": "teste"},
                    }
                ],
            )
        ]
        result, consulta = parse_messages(messages)

        # Deve ter a mensagem de texto + function_call
        self.assertEqual(len(result), 2)
        self.assertEqual(result[1]["type"], "function_call")
        self.assertEqual(result[1]["call_id"], "call_123")
        self.assertEqual(result[1]["name"], "buscar_info")

    def test_parse_ai_message_with_function_call_legacy(self):
        """Testa o parsing de AIMessage com function_call (formato antigo)."""
        messages = [
            AIMessage(
                content="",
                additional_kwargs={
                    "function_call": {
                        "name": "get_weather",
                        "arguments": '{"location": "SP"}',
                    }
                },
            )
        ]
        result, consulta = parse_messages(messages)

        # Não deve ter mensagem de texto (content vazio)
        # Apenas function_call
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["type"], "function_call")
        self.assertEqual(result[0]["name"], "get_weather")

    def test_parse_function_message(self):
        """Testa o parsing de FunctionMessage."""
        messages = [FunctionMessage(content='{"temperatura": 25}', name="get_weather")]
        result, consulta = parse_messages(messages)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["type"], "function_call_output")
        self.assertEqual(result[0]["output"], '{"temperatura": 25}')

    def test_parse_tool_message(self):
        """Testa o parsing de ToolMessage."""
        messages = [ToolMessage(content='{"resultado": "ok"}', tool_call_id="call_456")]
        result, consulta = parse_messages(messages)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["type"], "function_call_output")
        self.assertEqual(result[0]["call_id"], "call_456")
        self.assertEqual(result[0]["output"], '{"resultado": "ok"}')

    def test_parse_mixed_messages(self):
        """Testa parsing de múltiplas mensagens de tipos diferentes."""
        messages = [
            SystemMessage(content="Sistema"),
            HumanMessage(content="Pergunta"),
            AIMessage(content="Resposta"),
        ]
        result, consulta = parse_messages(messages)

        self.assertEqual(len(result), 3)
        self.assertEqual(result[0]["role"], "system")
        self.assertEqual(result[1]["role"], "user")
        self.assertEqual(result[2]["role"], "assistant")

    def test_parse_ai_message_with_list_content(self):
        """Testa o parsing de AIMessage com content como lista."""
        messages = [
            AIMessage(
                content=[
                    {"type": "text", "text": "Resultado da análise"},
                ]
            )
        ]
        result, consulta = parse_messages(messages)

        # Verifica conversão de tipo text -> output_text
        self.assertEqual(result[0]["content"][0]["type"], "output_text")
        self.assertIn("annotations", result[0]["content"][0])


class TestOpenAILoggingTransport(unittest.TestCase):
    """Testes para a classe OpenAILoggingTransport."""

    def setUp(self):
        """Configura o transport para testes."""
        self.transport = OpenAILoggingTransport()

    def test_sanitize_auth_header_with_authorization(self):
        """Testa sanitização do header authorization."""
        headers = {"authorization": "Bearer sk-1234567890abcdef"}
        self.transport._sanitize_auth_header(headers)

        self.assertEqual(headers["authorization"], "Bearer <REDACTED>")

    def test_sanitize_auth_header_with_short_authorization(self):
        """Testa sanitização de authorization header curto."""
        headers = {"authorization": "short"}
        self.transport._sanitize_auth_header(headers)

        self.assertEqual(headers["authorization"], "<ERROR>")

    def test_sanitize_auth_header_with_api_key(self):
        """Testa sanitização do header api-key."""
        headers = {"api-key": "1234567890abcdef"}
        self.transport._sanitize_auth_header(headers)

        self.assertEqual(headers["api-key"], "<REDACTED>")

    def test_sanitize_auth_header_with_short_api_key(self):
        """Testa sanitização de api-key curto."""
        headers = {"api-key": "short"}
        self.transport._sanitize_auth_header(headers)

        self.assertEqual(headers["api-key"], "<ERROR>")

    @patch("builtins.print")
    @patch.object(httpx.HTTPTransport, "handle_request")
    def test_handle_request_logs_request_and_response(
        self, mock_super_handle, mock_print
    ):
        """Testa que handle_request loga request e response."""
        # Mock da request
        mock_request = Mock(spec=httpx.Request)
        mock_request.method = "POST"
        mock_request.url = "https://api.openai.com/v1/chat/completions"
        mock_request.headers = httpx.Headers({"authorization": "Bearer test"})
        mock_request.content = b'{"model": "gpt-4"}'

        # Mock da response
        mock_response = Mock(spec=httpx.Response)
        mock_response.status_code = 200
        mock_response.reason_phrase = "OK"
        mock_response.headers = httpx.Headers({"content-type": "application/json"})
        mock_response.read = Mock(return_value=b'{"choices": []}')

        mock_super_handle.return_value = mock_response

        # Executa
        result = self.transport.handle_request(mock_request)

        # Verifica que logs foram feitos
        self.assertTrue(mock_print.called)
        self.assertEqual(result, mock_response)

    def test_log_request_body_with_multipart_form_data(self):
        """Testa que não loga corpo de multipart/form-data."""
        mock_request = Mock(spec=httpx.Request)
        mock_request.headers = httpx.Headers(
            {"content-type": "multipart/form-data; boundary=---"}
        )

        with patch("builtins.print") as mock_print:
            self.transport._log_request_body(mock_request)
            # Verifica que imprimiu mensagem sobre file upload
            calls = [str(call) for call in mock_print.call_args_list]
            self.assertTrue(any("file upload" in str(call).lower() for call in calls))

    def test_log_request_body_with_no_content(self):
        """Testa log de request sem conteúdo."""
        mock_request = Mock(spec=httpx.Request)
        mock_request.headers = httpx.Headers({})
        mock_request.content = b""

        with patch("builtins.print") as mock_print:
            self.transport._log_request_body(mock_request)
            calls = [str(call) for call in mock_print.call_args_list]
            self.assertTrue(any("No content" in str(call) for call in calls))


class TestAzureSearchCaller(unittest.TestCase):
    """Testes para a classe AzureSearchCaller."""

    def setUp(self):
        """Configura mocks para AzureSearchCaller."""
        self.mock_instance = MagicMock()
        self.mock_instance.web_search = True
        self.mock_instance.use_responses_api = True
        self.mock_instance._console_logging_enabled = False
        self.mock_instance.root_client = MagicMock()
        self.caller = AzureSearchCaller(self.mock_instance)

    def test_call_with_web_search_enabled(self):
        """Testa chamada com web search habilitado."""
        messages = [HumanMessage(content="Teste")]
        payload = {"model": "gpt-4", "input": []}

        self.mock_instance._get_request_payload = MagicMock(return_value=payload)
        mock_response = MagicMock()
        self.mock_instance.root_client.responses.create = MagicMock(
            return_value=mock_response
        )

        result = self.caller.call(messages)

        # Verifica que a responses API foi chamada
        self.mock_instance.root_client.responses.create.assert_called_once()
        self.assertEqual(result, mock_response)

    def test_call_with_use_completions_api(self):
        """Testa chamada usando completions API."""
        self.mock_instance.use_responses_api = False
        messages = [HumanMessage(content="Teste")]
        payload = {"model": "gpt-4", "messages": []}

        self.mock_instance._get_request_payload = MagicMock(return_value=payload)
        mock_response = MagicMock()
        self.mock_instance.root_client.chat.completions.create = MagicMock(
            return_value=mock_response
        )

        result = self.caller.call(messages)

        # Verifica que a completions API foi chamada
        self.mock_instance.root_client.chat.completions.create.assert_called_once()
        self.assertEqual(result, mock_response)

    def test_call_with_functions_converts_to_tools(self):
        """Testa que 'functions' é convertido para 'tools'."""
        messages = [HumanMessage(content="Teste")]
        payload = {
            "model": "gpt-4",
            "input": [],
            "functions": [
                {
                    "name": "get_weather",
                    "description": "Get weather",
                    "parameters": {"type": "object"},
                }
            ],
        }

        self.mock_instance._get_request_payload = MagicMock(return_value=payload)
        mock_response = MagicMock()
        self.mock_instance.root_client.responses.create = MagicMock(
            return_value=mock_response
        )

        self.caller.call(messages)

        # Verifica que functions foi removido do payload
        call_args = self.mock_instance.root_client.responses.create.call_args
        self.assertNotIn("functions", call_args[1])


class TestAzureChatTCU(unittest.IsolatedAsyncioTestCase):
    """Testes para a classe AzureChatTCU."""

    def setUp(self):
        """Configura instância mockada de AzureChatTCU."""
        # Cria uma instância com configuração mínima
        with patch.dict("os.environ", {"AZURE_AI_PROJECTS_CONSOLE_LOGGING": "false"}):
            self.instance = AzureChatTCU(
                azure_endpoint="https://test.openai.azure.com",
                api_version="2024-02-01",
                deployment_name="gpt-4",
                api_key="test-key",
                use_responses_api=True,
                web_search=True,
            )

    def test_llm_type(self):
        """Testa que _llm_type retorna 'ChatTCU'."""
        self.assertEqual(self.instance._llm_type, "ChatTCU")

    def test_criar_web_search_metadata(self):
        """Testa criação de metadata de web search."""
        metadata = self.instance._AzureChatTCU__criar_web_search_metadata()

        self.assertEqual(metadata["finish_reason"], "stop")
        self.assertEqual(metadata["call"], False)
        self.assertEqual(metadata["queries"], [])
        self.assertEqual(metadata["citations"], [])
        self.assertEqual(metadata["open_pages"], [])

    def test_extract_web_search_calls_with_search(self):
        """Testa extração de web search calls."""
        metadata = self.instance._AzureChatTCU__criar_web_search_metadata()

        # Mock do event
        mock_event = MagicMock()
        mock_event.type = "response.output_item.done"
        mock_event.item.type = "web_search_call"
        mock_event.item.action.type = "search"
        mock_event.item.action.queries = ["query1", "query2"]

        self.instance._AzureChatTCU___extract_web_search_calls(mock_event, metadata)

        self.assertTrue(metadata["call"])
        self.assertEqual(len(metadata["queries"]), 2)

    def test_extract_web_search_calls_with_open_page(self):
        """Testa extração de open_page calls."""
        metadata = self.instance._AzureChatTCU__criar_web_search_metadata()

        mock_event = MagicMock()
        mock_event.type = "response.output_item.done"
        mock_event.item.type = "web_search_call"
        mock_event.item.action.type = "open_page"
        mock_event.item.action.url = "https://example.com"

        self.instance._AzureChatTCU___extract_web_search_calls(mock_event, metadata)

        self.assertEqual(len(metadata["open_pages"]), 1)
        self.assertEqual(metadata["open_pages"][0], "https://example.com")

    def test_extract_web_search_calls_with_citation(self):
        """Testa extração de citations."""
        metadata = self.instance._AzureChatTCU__criar_web_search_metadata()

        mock_event = MagicMock()
        mock_event.type = "response.output_text.annotation.added"
        mock_event.annotation = {
            "type": "url_citation",
            "title": "Example",
            "url": "https://example.com",
            "start_index": 0,
            "end_index": 10,
        }

        self.instance._AzureChatTCU___extract_web_search_calls(mock_event, metadata)

        self.assertEqual(len(metadata["citations"]), 1)
        self.assertEqual(metadata["citations"][0]["title"], "Example")

    def test_format_web_search_metadata(self):
        """Testa formatação de web search metadata."""
        metadata = {
            "queries": ["query1", "query1", "query2", None],
            "citations": [
                {"title": "A", "url": "a.com"},
                {"title": "A", "url": "a.com"},
                {"title": "B", "url": "b.com"},
            ],
            "open_pages": ["url1", "url1", "url2", None],
        }

        self.instance._AzureChatTCU__format_web_search_metadata(metadata)

        # Verifica remoção de duplicatas e None
        self.assertEqual(len(metadata["queries"]), 2)
        self.assertEqual(len(metadata["citations"]), 2)
        self.assertEqual(len(metadata["open_pages"]), 2)

    def test_generate_with_text_response(self):
        """Testa _generate com resposta de texto."""
        messages = [HumanMessage(content="Olá")]

        # Mock da resposta
        mock_event_text = MagicMock()
        mock_event_text.type = "response.output_text.delta"
        mock_event_text.delta = "Olá! "

        mock_response = [mock_event_text]

        with patch.object(
            self.instance,
            "_AzureChatTCU__azure_search_caller",
            MagicMock(call=MagicMock(return_value=mock_response)),
        ):
            result = self.instance._generate(messages)

            self.assertEqual(len(result.generations), 1)
            self.assertEqual(
                [{"type": "text", "text": "Olá! "}],
                result.generations[0].message.content,
            )

    def test_generate_with_tool_calls(self):
        """Testa _generate com tool calls."""
        messages = [HumanMessage(content="Qual o clima?")]

        # Mock de events com function call
        mock_event_done = MagicMock()
        mock_event_done.type = "response.output_item.done"
        mock_event_done.item.type = "function_call"
        mock_event_done.item.name = "get_weather"
        mock_event_done.item.arguments = '{"location": "SP"}'
        mock_event_done.item.call_id = "call_123"

        mock_response = [mock_event_done]

        with patch.object(
            self.instance,
            "_AzureChatTCU__azure_search_caller",
            MagicMock(call=MagicMock(return_value=mock_response)),
        ):
            result = self.instance._generate(messages)

            message = result.generations[0].message
            self.assertEqual(len(message.tool_calls), 1)
            self.assertEqual(message.tool_calls[0]["name"], "get_weather")
            self.assertEqual(message.response_metadata["finish_reason"], "tool_calls")

    def test_stream_yields_chunks(self):
        """Testa que _stream gera chunks de texto."""
        self.instance.should_stream = True
        messages = [HumanMessage(content="Conte uma história")]

        mock_event1 = MagicMock()
        mock_event1.type = "response.output_text.delta"
        mock_event1.delta = "Era "

        mock_event2 = MagicMock()
        mock_event2.type = "response.output_text.delta"
        mock_event2.delta = "uma "

        mock_response = [mock_event1, mock_event2]

        with patch.object(
            self.instance,
            "_AzureChatTCU__azure_search_caller",
            MagicMock(call=MagicMock(return_value=mock_response)),
        ):
            chunks = list(self.instance._stream(messages))

            # Pelo menos 2 chunks de texto + 1 chunk final com metadata
            self.assertGreaterEqual(len(chunks), 3)
            # Verifica conteúdo
            self.assertEqual(
                chunks[0].message.content,
                [{"type": "text", "text": "Era ", "index": 1}],
            )
            self.assertEqual(
                chunks[1].message.content,
                [{"type": "text", "text": "uma ", "index": 1}],
            )

    async def test_agenerate_calls_generate(self):
        """Testa que _agenerate chama _generate de forma assíncrona."""
        messages = [HumanMessage(content="Teste async")]

        mock_result = MagicMock()
        with patch.object(
            self.instance, "_generate", return_value=mock_result
        ) as mock_gen:
            result = await self.instance._agenerate(messages)

            mock_gen.assert_called_once()
            self.assertEqual(result, mock_result)

    async def test_astream_yields_chunks_async(self):
        """Testa que _astream gera chunks de forma assíncrona."""
        self.instance.streaming = True
        messages = [HumanMessage(content="Teste async stream")]

        mock_event = MagicMock()
        mock_event.type = "response.output_text.delta"
        mock_event.delta = "Async"

        mock_response = [mock_event]

        with patch.object(
            self.instance,
            "_AzureChatTCU__azure_search_caller",
            MagicMock(call=MagicMock(return_value=mock_response)),
        ):
            chunks = []
            async for chunk in self.instance._astream(messages):
                chunks.append(chunk)

            # Pelo menos 1 chunk de texto + 1 final
            self.assertGreaterEqual(len(chunks), 2)

    def test_pre_validate_data(self):
        """Testa o validador pre_validate_data."""
        data = {"azure_endpoint": "https://test.com", "api_key": "test"}

        with patch("builtins.print"):
            result = AzureChatTCU.pre_validate_data(data)

        # Deve retornar os dados inalterados
        self.assertEqual(result, data)

    def test_post_validate_setup(self):
        """Testa que post_validate_setup configura corretamente."""
        with patch.dict("os.environ", {"AZURE_AI_PROJECTS_CONSOLE_LOGGING": "false"}):
            instance = AzureChatTCU(
                azure_endpoint="https://test.openai.azure.com",
                api_version="2024-02-01",
                deployment_name="gpt-4",
                api_key="test-key",
            )

            self.assertFalse(instance._console_logging_enabled)
            self.assertIsNotNone(instance._AzureChatTCU__azure_search_caller)


class TestAzureChatTCUIntegration(unittest.TestCase):
    """Testes de integração para verificar fluxos completos."""

    def test_generate_with_invalid_tool_call(self):
        """Testa tratamento de tool call inválido."""
        with patch.dict("os.environ", {"AZURE_AI_PROJECTS_CONSOLE_LOGGING": "false"}):
            instance = AzureChatTCU(
                azure_endpoint="https://test.openai.azure.com",
                api_version="2024-02-01",
                deployment_name="gpt-4",
                api_key="test-key",
            )

        messages = [HumanMessage(content="Teste")]

        # Mock de event com tool call inválido
        mock_event = MagicMock()
        mock_event.type = "response.output_item.done"
        mock_event.item.type = "function_call"
        mock_event.item.name = "invalid_func"
        mock_event.item.arguments = "not a json"  # JSON inválido
        mock_event.item.call_id = "call_999"

        mock_response = [mock_event]

        with patch.object(
            instance,
            "_AzureChatTCU__azure_search_caller",
            MagicMock(call=MagicMock(return_value=mock_response)),
        ):
            result = instance._generate(messages)

            message = result.generations[0].message
            # Deve ter invalid_tool_calls
            self.assertEqual(len(message.invalid_tool_calls), 1)
            self.assertIn("error", message.invalid_tool_calls[0])
