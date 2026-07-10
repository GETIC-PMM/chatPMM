from datetime import datetime
from unittest.mock import AsyncMock

import pytest
from fastapi.responses import StreamingResponse

from src.domain.llm.base.llm_base_operations import LLMBaseOperations
from src.domain.schemas import ChatGptInput


class DummyLLMBaseOperations(LLMBaseOperations):
    async def _get_response_by_streaming(self, *args, **kwargs):
        return "mocked response"


@pytest.mark.asyncio
class TestLLMBaseOperations:
    @pytest.fixture
    def setup(self):
        self.instance = DummyLLMBaseOperations()
        self.instance._prepara_prompt = AsyncMock()
        self.instance._buscar_docs_relevantes = AsyncMock()
        self.instance._get_response_by_streaming = AsyncMock()
        self.instance.modelo = {
            "deployment_name": "model_deployment",
            "version": "v1.0",
        }
        self.chatinput = ChatGptInput(
            prompt_usuario="Prompt",
            arquivos_selecionados=[],
            arquivos_selecionados_prontos=[],
            tool_selecionada="Tool",
            imagens=["base64image1"],
            # historico_mensagens=[],
        )

        def _get_response_by_streaming(self, *args, **kwargs):
            return "mocked response"

        self.instance._get_response_by_streaming = _get_response_by_streaming.__get__(
            self.instance, DummyLLMBaseOperations
        )
        self.data_hora_atual = datetime.now()
        return self.instance

    @pytest.mark.asyncio
    # TODO CORRIGIR TESTE
    # async def test_registrar_mensagens(self, setup):
    #     self.instance._gerar_codigo_mensagem = MagicMock(return_value="code123")
    #     self.instance._adicionar_mensagens = MagicMock()

    #     self.instance._registrar_mensagens(chat_id="chat_123", chatinput=self.chatinput)

    #     print(f"msg1: {self.instance.msg1}")
    #     print(f"msg2: {self.instance.msg2}")

    #     assert self.instance.msg1 is not None
    #     assert self.instance.msg2 is not None
    #     assert isinstance(self.instance.callback, ChatAsyncIteratorCallbackHandler)
    #     self.instance._gerar_codigo_mensagem.assert_called()

    def test_gerar_codigo_mensagem(self, setup):
        result = self.instance._gerar_codigo_mensagem(
            chat_id="chat_123",
            historico=[],
            data_hora_atual=self.data_hora_atual,
            index=2,
        )
        assert "c_chat_123_" in result
        assert "_2" in result

    @pytest.mark.asyncio
    async def test_enviar_resposta_por_stream(self, setup):
        response = self.instance._enviar_resposta_por_stream(self.chatinput, "titulo")
        assert isinstance(response, StreamingResponse)
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert response.headers["Cache-Control"] == "no-cache"
        assert response.headers["Connection"] == "keep-alive"
        assert self.instance._get_response_by_streaming() == "mocked response"
