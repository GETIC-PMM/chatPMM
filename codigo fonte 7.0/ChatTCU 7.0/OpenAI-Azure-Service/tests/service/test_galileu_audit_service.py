import unittest
from unittest.mock import AsyncMock, MagicMock, patch

# Mock get_configs before importing service to avoid KeyVault access
with patch("src.conf.env.get_configs"):
    from src.domain.papel_enum import PapelEnum
    from src.domain.schemas import ChatGptInput
    from src.infrastructure.security_tokens import DecodedToken
    from src.service.galileu_audit_service import (
        Content,
        GalileuAuditService,
        GeminiInput,
        GenerationConfig,
        Part,
    )


class TestGalileuAuditService(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.chatinput = GeminiInput(
            model="gemini-2.0-flash",
            contents=[Content(role="user", parts=[Part(text="Olá, tudo bem?")])],
            generationConfig=GenerationConfig(temperature=0.7, stream=False),
        )
        self.token = DecodedToken.model_validate(
            {
                "siga_luls": "user_test",
                "siga_nuls": "User Test",
                "siga_culs": "culs_test",
                "siga_clot": "clot_test",
                "siga_slot": "slot_test",
                "siga_lot": "lot_test",
                "siga_roles": ["USER"],
            }
        )
        self.service = GalileuAuditService(
            chatinput=self.chatinput,
            token=self.token,
            chat_id="chat_123",
            app_origem="test_app",
        )

    def test_init(self):
        self.assertEqual(self.service.project_id, "gcp-tcu-chattcu-sandbox")
        self.assertEqual(self.service.location, "us-central1")
        self.assertEqual(self.service.chat_id, "chat_123")
        self.assertEqual(self.service.app_origem, "test_app")
        self.assertIsNotNone(self.service.sagas_maestro)

    @patch(
        "src.domain.llm.base.llm_base_elasticsearch.LLMBaseElasticSearch.criar_novo_chat_com_input",
        new_callable=AsyncMock,
    )
    async def test_verify_and_create_chat(self, mock_criar_chat):
        mock_criar_chat.return_value = ("new_chat_id", "Titulo Teste", MagicMock())

        titulo = await self.service.verify_and_create_chat()

        self.assertEqual(titulo, "Titulo Teste")
        self.assertEqual(self.service.chat_id, "new_chat_id")
        self.assertIsInstance(self.service.chatinput_gpt, ChatGptInput)
        self.assertEqual(self.service.chatinput_gpt.prompt_usuario, "Olá, tudo bem?")
        mock_criar_chat.assert_called_once()

    @patch(
        "src.service.galileu_audit_service.MODELOS",
        {"gemini-2.0-flash": {"display_name": "Gemini Flash", "version": "2.0"}},
    )
    @patch(
        "src.domain.llm.base.llm_base_elasticsearch.LLMBaseElasticSearch.adicionar_mensagens",
        new_callable=AsyncMock,
    )
    async def test_registrar_mensagens(self, mock_add_msgs):
        chat_id = "chat_123"
        chatinput_gpt = ChatGptInput(
            prompt_usuario="Olá",
            prompt_sistema="",
            arquivos_selecionados=[],
            arquivos_selecionados_prontos=[],
            parametro_modelo_llm="gemini-2.0-flash",
        )

        await self.service._registrar_mensagens(chat_id, chatinput_gpt)

        self.assertIsNotNone(self.service.msg1)
        self.assertIsNotNone(self.service.msg2)
        self.assertEqual(self.service.msg1.papel, PapelEnum.USER)
        self.assertEqual(self.service.msg2.papel, PapelEnum.ASSISTANT)
        self.assertEqual(self.service.msg1.conteudo, "Olá")
        self.assertEqual(self.service.modelo["display_name"], "Gemini Flash")
        self.assertIsNotNone(self.service.callback)

    def test_get_mime_type(self):
        # Test with explicit mime_type
        part1 = Part(text="test", mime_type="image/jpeg")
        self.assertEqual(self.service._get_mime_type(part1), "image/jpeg")

        # Test with image_url extension
        part2 = Part(image_url="http://example.com/image.webp")
        self.assertEqual(self.service._get_mime_type(part2), "image/webp")

        # Test default
        part3 = Part(image_url="http://example.com/image")
        self.assertEqual(self.service._get_mime_type(part3), "image/png")

    @patch("google.genai.Client")
    @patch(
        "src.domain.llm.base.llm_base_elasticsearch.LLMBaseElasticSearch.adicionar_mensagens",
        new_callable=AsyncMock,
    )
    async def test_generate_content_no_stream(self, mock_add_msgs, mock_genai_client):
        # Setup mock client
        mock_client_instance = mock_genai_client.return_value
        mock_response = MagicMock()
        mock_response.text = "Resposta do modelo"
        mock_response.model_dump.return_value = {"text": "Resposta do modelo"}
        mock_client_instance.models.generate_content.return_value = mock_response

        # Mocking verify_and_create_chat through saga executor might be tricky,
        # let's mock the saga maestro executa_e_registra_step_bloqueante
        self.service.sagas_maestro.executa_e_registra_step_bloqueante = AsyncMock()
        self.service.chat_id = "chat_123"
        self.service.chatinput_gpt = ChatGptInput(
            prompt_usuario="Olá",
            prompt_sistema="",
            arquivos_selecionados=[],
            arquivos_selecionados_prontos=[],
            parametro_modelo_llm="gemini-2.0-flash",
        )

        result = await self.service.generate_content(self.chatinput)

        self.assertEqual(result["text"], "Resposta do modelo")
        mock_client_instance.models.generate_content.assert_called_once()
        mock_add_msgs.assert_called_once()

    @patch("google.genai.Client")
    async def test_generate_content_stream(self, mock_genai_client):
        # Setup mock client for stream
        self.chatinput.generationConfig.stream = True
        mock_client_instance = mock_genai_client.return_value

        mock_chunk = MagicMock()
        mock_chunk.text = "Chunk"
        mock_chunk.model_dump_json.return_value = '{"text": "Chunk"}'

        mock_client_instance.models.generate_content_stream.return_value = [mock_chunk]

        self.service.sagas_maestro.executa_e_registra_step_bloqueante = AsyncMock()
        self.service.chat_id = "chat_123"
        self.service.chatinput_gpt = ChatGptInput(
            prompt_usuario="Olá",
            prompt_sistema="",
            arquivos_selecionados=[],
            arquivos_selecionados_prontos=[],
            parametro_modelo_llm="gemini-2.0-flash",
        )

        # Mock _registrar_mensagens to avoid setting up callback
        self.service._registrar_mensagens = AsyncMock()

        generator = await self.service.generate_content(self.chatinput)

        chunks = []
        async for chunk in generator:
            chunks.append(chunk)

        self.assertEqual(len(chunks), 1)
        self.assertIn('{"text": "Chunk"}', chunks[0])


if __name__ == "__main__":
    unittest.main()
