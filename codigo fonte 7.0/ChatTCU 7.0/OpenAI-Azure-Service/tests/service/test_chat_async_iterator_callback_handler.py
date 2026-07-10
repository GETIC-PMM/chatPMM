import logging
from typing import List
from unittest.mock import AsyncMock

import pytest
from langchain_core.outputs import Generation, LLMResult

from src.domain.llm.callback.chat_async_iterator_callback_handler import (
    ChatAsyncIteratorCallbackHandler,
)
from src.domain.mensagem import Mensagem
from tests.util.mock_objects import MockObjects

logger = logging.getLogger(__name__)


class TestChatAsyncInteratorCallbackHandler:
    @staticmethod
    async def _adicionar_mensagens(cod_chat: str, mensagens: List[Mensagem]):
        logger.info(">> MENSAGENS ADICIONADAS COM SUCESSO")

    @pytest.mark.asyncio
    async def test_on_llm_new_token(self):
        chat_async = ChatAsyncIteratorCallbackHandler(
            chat_id="chat_id_test",
            msg=[MockObjects.mock_mensagem],
            acao="Teste",
            model={"deployment_name": "teste"},
        )
        resposta = await chat_async.on_llm_new_token("[Teste]")
        assert resposta is None

    @pytest.mark.asyncio
    async def test_on_llm_new_token_sem_filtrar_trechos(self):
        mensagem = MockObjects.mock_mensagem
        mensagem.arquivos_busca = "Teste"
        chat_async = ChatAsyncIteratorCallbackHandler(
            chat_id="chat_id_test",
            msg=[mensagem],
            acao="Teste",
            model={"deployment_name": "teste"},
        )
        resposta = await chat_async.on_llm_new_token("[Teste]")
        assert resposta is None

    @pytest.mark.asyncio
    async def test_on_llm_end_sem_resposta(self):
        chat_async = ChatAsyncIteratorCallbackHandler(
            chat_id="chat_id_test",
            msg=[MockObjects.mock_mensagem],
            acao=self._adicionar_mensagens,
            model={"deployment_name": "teste"},
        )
        generation = Generation(text="")
        llm_result = LLMResult(generations=[[generation]])
        resposta = await chat_async.on_llm_end(llm_result)
        assert resposta is None

    @pytest.mark.asyncio
    async def test_get_stop_reason(self):
        chat_async = ChatAsyncIteratorCallbackHandler(
            chat_id="chat_id_test",
            msg=[MockObjects.mock_mensagem],
            acao=self._adicionar_mensagens,
            model={"deployment_name": "teste"},
        )

        generation = Generation(text="Teste")
        llm_result = LLMResult(generations=[[generation]])

        stop_reason = await chat_async._get_stop_reason(llm_result)
        assert stop_reason is None

    @pytest.mark.asyncio
    async def test_handle_resposta(self):
        chat_async = ChatAsyncIteratorCallbackHandler(
            chat_id="chat_id_test",
            msg=[MockObjects.mock_mensagem],
            acao=AsyncMock(),
            model={"deployment_name": "teste"},
        )
        await chat_async._handle_resposta("Teste", raciocinio=None)
        chat_async.acao.assert_awaited_once()

    def test_update_trechos_utilizados(self):
        chat_async = ChatAsyncIteratorCallbackHandler(
            chat_id="chat_id_test",
            msg=[MockObjects.mock_mensagem],
            acao=self._adicionar_mensagens,
            model={"deployment_name": "teste"},
        )
        resultado = chat_async._update_trechos_utilizados(
            "Jurisprudência Selecionada", "Resposta"
        )
        assert isinstance(resultado, list)
