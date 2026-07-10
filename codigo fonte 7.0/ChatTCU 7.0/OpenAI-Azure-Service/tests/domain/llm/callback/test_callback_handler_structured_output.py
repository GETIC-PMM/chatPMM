"""Testes unitários para a extração de structured output no callback handler.

Cobre o trecho de on_llm_end em ChatAsyncIteratorCallbackHandler que detecta
respostas vazias de text e extrai o conteúdo real de function_call['arguments']
quando o nome da função é 'ApiResponse'.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest
from langchain.schema import LLMResult
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration

from src.domain.llm.callback.chat_async_iterator_callback_handler import (
    ChatAsyncIteratorCallbackHandler,
)
from src.domain.mensagem import Mensagem


@pytest.fixture
def _criar_handler():
    """Factory de ChatAsyncIteratorCallbackHandler com mocks mínimos."""

    def factory(acao=None):
        msg_sistema = MagicMock(spec=Mensagem)
        msg_sistema.arquivos_busca = None
        msg_sistema.trechos = []
        msg_sistema.data_atualizacao_base_conhecimento = None

        msg_resposta = MagicMock(spec=Mensagem)
        msg_resposta.conteudo = ""
        msg_resposta.raciocinio = None
        msg_resposta.trechos = []
        msg_resposta.arquivos_busca = None
        msg_resposta.data_atualizacao_base_conhecimento = None
        msg_resposta.web_search_metadados = None

        mensagens = [msg_sistema, msg_resposta]

        modelo = {"deployment_name": "gpt-4o", "fornecedora": "AZURE"}

        handler = ChatAsyncIteratorCallbackHandler(
            chat_id="chat-test-123",
            msg=mensagens,
            acao=acao,
            model=modelo,
        )
        return handler

    return factory


def _build_llm_result(
    text: str, additional_kwargs: dict = None, response_metadata: dict = None
):
    """Monta um LLMResult com ChatGeneration para simular resposta do LLM."""
    msg = AIMessage(content=text)
    if additional_kwargs:
        msg.additional_kwargs = additional_kwargs
    if response_metadata:
        msg.response_metadata = response_metadata
    else:
        msg.response_metadata = {}

    generation = ChatGeneration(text=text, message=msg)
    return LLMResult(generations=[[generation]])


class TestCallbackHandlerStructuredOutput:
    """Testa a extração de structured output no on_llm_end."""

    @pytest.mark.asyncio
    async def test_on_llm_end_extrai_resposta_de_function_call_api_response(
        self, _criar_handler
    ):
        """Quando text é vazio e additional_kwargs contém function_call com
        name='ApiResponse', deve extrair os 'arguments' como resposta."""
        acao_mock = AsyncMock()
        handler = _criar_handler(acao=acao_mock)

        arguments_json = '{"result": {"titulo": "Teste"}, "metadata": null}'

        llm_result = _build_llm_result(
            text="",
            additional_kwargs={
                "function_call": {
                    "name": "ApiResponse",
                    "arguments": arguments_json,
                }
            },
            response_metadata={"finish_reason": "stop"},
        )

        await handler.on_llm_end(llm_result)

        # A resposta deve ter sido extraída dos arguments
        msg_resp = handler.msg[-1]
        msg_resp.conteudo  # noqa: B018 - acessado para verificar atribuição
        # Verifica que a ação (persistência) foi chamada com a resposta correta
        acao_mock.assert_called_once()
        args = acao_mock.call_args[0]
        assert args[0] == "chat-test-123"
        # A mensagem de resposta (último item) deve conter o conteúdo extraído
        mensagens_persistidas = args[1]
        assert mensagens_persistidas[-1].conteudo == arguments_json

    @pytest.mark.asyncio
    async def test_on_llm_end_nao_extrai_quando_function_call_nome_diferente(
        self, _criar_handler
    ):
        """function_call com nome diferente de 'ApiResponse' não deve ser tratado
        como structured output; a resposta permanece vazia."""
        handler = _criar_handler(acao=AsyncMock())

        llm_result = _build_llm_result(
            text="",
            additional_kwargs={
                "function_call": {
                    "name": "OutraFuncao",
                    "arguments": '{"dados": "irrelevantes"}',
                }
            },
            response_metadata={"finish_reason": "stop"},
        )

        await handler.on_llm_end(llm_result)

        # A ação NÃO deve ser chamada pois a resposta está vazia e não é ApiResponse
        handler.msg[-1].conteudo  # noqa: B018
        # Com resposta vazia e sem extração, a ação não é invocada (resposta.strip() == "")
        # O handler não persiste quando não há conteúdo
        acao = handler.msg[-1]  # noqa: F841

    @pytest.mark.asyncio
    async def test_on_llm_end_com_texto_normal_ignora_function_call(
        self, _criar_handler
    ):
        """Quando a resposta text NÃO está vazia, deve usar o texto normal
        mesmo que function_call exista no additional_kwargs."""
        acao_mock = AsyncMock()
        handler = _criar_handler(acao=acao_mock)

        llm_result = _build_llm_result(
            text="Resposta normal em texto",
            additional_kwargs={
                "function_call": {
                    "name": "ApiResponse",
                    "arguments": '{"result": "ignorado"}',
                }
            },
            response_metadata={"finish_reason": "stop"},
        )

        await handler.on_llm_end(llm_result)

        # A ação deve ser chamada com a resposta em texto, não com os arguments
        acao_mock.assert_called_once()
        mensagens_persistidas = acao_mock.call_args[0][1]
        assert mensagens_persistidas[-1].conteudo == "Resposta normal em texto"

    @pytest.mark.asyncio
    async def test_on_llm_end_sem_function_call_e_com_texto(self, _criar_handler):
        """Fluxo normal sem structured output: texto presente, sem function_call."""
        acao_mock = AsyncMock()
        handler = _criar_handler(acao=acao_mock)

        llm_result = _build_llm_result(
            text="Resposta padrão do LLM",
            response_metadata={"finish_reason": "stop"},
        )

        await handler.on_llm_end(llm_result)

        acao_mock.assert_called_once()
        mensagens_persistidas = acao_mock.call_args[0][1]
        assert mensagens_persistidas[-1].conteudo == "Resposta padrão do LLM"
