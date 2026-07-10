"""Testes para o módulo poc_streaming.

Este módulo testa a função do_this que demonstra streaming com LLM
usando múltiplas tasks assíncronas executadas em paralelo.
"""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain.schema import HumanMessage, SystemMessage

from src.infrastructure.lang_graph.poc import poc_streaming
from src.infrastructure.lang_graph.utils.llm_streams_utils import (
    EventSseStreamHandler,
    LLMHandler,
)


@pytest.fixture
def mock_sse_handler():
    """Cria um mock do EventSseStreamHandler."""
    handler = MagicMock(spec=EventSseStreamHandler)
    handler.send_stop_stream = AsyncMock()
    return handler


@pytest.fixture
def mock_llm_handler():
    """Cria um mock do LLMHandler."""
    handler = MagicMock(spec=LLMHandler)
    handler.call_llm_response = AsyncMock(return_value="Resposta do LLM")
    return handler


@pytest.fixture
def mock_messages():
    """Cria mensagens de exemplo para testes."""
    return [
        SystemMessage(content="Sistema"),
        HumanMessage(content="Humano"),
    ]


class TestDoThis:
    """Testes para a função do_this."""

    @pytest.mark.asyncio
    async def test_do_this_executa_com_sucesso(
        self, mock_sse_handler, mock_llm_handler, mock_messages
    ):
        """Testa execução bem-sucedida da função do_this com tasks em paralelo."""
        token = "test_token"

        with (
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
                return_value=mock_llm_handler,
            ),
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.llm_streams_utils.build_msgs_sys_user_prompt",
                return_value=mock_messages,
            ),
        ):
            result = await poc_streaming.do_this(token, mock_sse_handler)

            # Verifica que LLMHandler foi criado com parâmetros corretos
            assert isinstance(result, type(None))  # Função não retorna nada

            # Verifica que build_msgs_sys_user_prompt foi chamado duas vezes
            assert (
                poc_streaming.llm_streams_utils.build_msgs_sys_user_prompt.call_count
                == 2
            )

            # Verifica que call_llm_response foi chamado duas vezes (task1 e task2)
            assert mock_llm_handler.call_llm_response.call_count == 2

            # Verifica que send_stop_stream foi chamado ao final
            mock_sse_handler.send_stop_stream.assert_called_once()

    @pytest.mark.asyncio
    async def test_do_this_cria_llm_handler_corretamente(self, mock_sse_handler):
        """Testa que LLMHandler é criado com parâmetros corretos."""
        token = "test_token_123"

        mock_llm_handler = MagicMock(spec=LLMHandler)
        mock_llm_handler.call_llm_response = AsyncMock(return_value="Resposta")

        with (
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
                return_value=mock_llm_handler,
            ) as mock_llm_constructor,
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.llm_streams_utils.build_msgs_sys_user_prompt",
                return_value=[SystemMessage(content="test")],
            ),
        ):
            await poc_streaming.do_this(token, mock_sse_handler)

            # Verifica que LLMHandler foi construído com os parâmetros esperados
            mock_llm_constructor.assert_called_once_with(
                entraid_token=token, model_name="GPT-4o", sse_handler=mock_sse_handler
            )

    @pytest.mark.asyncio
    async def test_do_this_constroi_mensagens_forrest_gump(self, mock_sse_handler):
        """Testa que mensagens do Forrest Gump são construídas corretamente."""
        token = "test_token"

        mock_llm_handler = MagicMock(spec=LLMHandler)
        mock_llm_handler.call_llm_response = AsyncMock(return_value="Resposta")

        with (
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
                return_value=mock_llm_handler,
            ),
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.llm_streams_utils.build_msgs_sys_user_prompt",
                return_value=[SystemMessage(content="test")],
            ) as mock_build_msgs,
        ):
            await poc_streaming.do_this(token, mock_sse_handler)

            # Verifica primeira chamada (Forrest Gump)
            first_call = mock_build_msgs.call_args_list[0]
            assert (
                first_call[1]["content_system"]
                == "Você é o Forrest Gump! Responda sempre em duas linhas no máximo."
            )
            assert first_call[1]["content_human"] == "Você já correu alguma vez?"

    @pytest.mark.asyncio
    async def test_do_this_constroi_mensagens_batman(self, mock_sse_handler):
        """Testa que mensagens do Batman são construídas corretamente."""
        token = "test_token"

        mock_llm_handler = MagicMock(spec=LLMHandler)
        mock_llm_handler.call_llm_response = AsyncMock(return_value="Resposta")

        with (
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
                return_value=mock_llm_handler,
            ),
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.llm_streams_utils.build_msgs_sys_user_prompt",
                return_value=[SystemMessage(content="test")],
            ) as mock_build_msgs,
        ):
            await poc_streaming.do_this(token, mock_sse_handler)

            # Verifica segunda chamada (Batman)
            second_call = mock_build_msgs.call_args_list[1]
            assert (
                second_call[1]["content_system"]
                == "Você é o Batman. Responda em no máximo duas linhas."
            )
            assert (
                second_call[1]["content_human"]
                == "O que você acha dos poderes do Superman?"
            )

    @pytest.mark.asyncio
    async def test_do_this_chama_call_llm_response_task1_com_parametros_corretos(
        self, mock_sse_handler, mock_messages
    ):
        """Testa que call_llm_response da task1 é chamado com parâmetros corretos."""
        token = "test_token"

        mock_llm_handler = MagicMock(spec=LLMHandler)
        mock_llm_handler.call_llm_response = AsyncMock(return_value="Resposta")

        with (
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
                return_value=mock_llm_handler,
            ),
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.llm_streams_utils.build_msgs_sys_user_prompt",
                return_value=mock_messages,
            ),
        ):
            await poc_streaming.do_this(token, mock_sse_handler)

            # Verifica primeira chamada (task1)
            first_call = mock_llm_handler.call_llm_response.call_args_list[0]
            assert first_call[0][0] == mock_messages  # messages_1
            assert first_call[1]["node"] == "nó-teste"
            assert first_call[1]["status_node"] == "teste-status"
            assert first_call[1]["sse_handle"] == mock_sse_handler

    @pytest.mark.asyncio
    async def test_do_this_chama_call_llm_response_task2_com_parametros_corretos(
        self, mock_sse_handler, mock_messages
    ):
        """Testa que call_llm_response da task2 é chamado com parâmetros corretos."""
        token = "test_token"

        mock_llm_handler = MagicMock(spec=LLMHandler)
        mock_llm_handler.call_llm_response = AsyncMock(return_value="Resposta")

        with (
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
                return_value=mock_llm_handler,
            ),
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.llm_streams_utils.build_msgs_sys_user_prompt",
                return_value=mock_messages,
            ),
        ):
            await poc_streaming.do_this(token, mock_sse_handler)

            # Verifica segunda chamada (task2)
            second_call = mock_llm_handler.call_llm_response.call_args_list[1]
            assert second_call[0][0] == mock_messages  # messages_2
            assert second_call[1]["node"] == "nó-teste-02"
            assert second_call[1]["status_node"] == "teste-status-02"
            assert second_call[1]["sse_handle"] == mock_sse_handler

    @pytest.mark.asyncio
    async def test_do_this_executa_tasks_em_paralelo(self, mock_sse_handler):
        """Testa que as tasks são executadas em paralelo usando asyncio.gather."""
        token = "test_token"

        mock_llm_handler = MagicMock(spec=LLMHandler)
        mock_llm_handler.call_llm_response = AsyncMock(return_value="Resposta")

        with (
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
                return_value=mock_llm_handler,
            ),
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.llm_streams_utils.build_msgs_sys_user_prompt",
                return_value=[SystemMessage(content="test")],
            ),
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.asyncio.gather",
                new_callable=AsyncMock,
            ) as mock_gather,
        ):
            await poc_streaming.do_this(token, mock_sse_handler)

            # Verifica que asyncio.gather foi chamado com duas tasks
            mock_gather.assert_called_once()
            args = mock_gather.call_args[0]
            assert len(args) == 2  # task1 e task2

            # Verifica que ambas são tasks do asyncio
            assert all(isinstance(arg, asyncio.Task) for arg in args)

    @pytest.mark.asyncio
    async def test_do_this_chama_send_stop_stream_ao_final(self, mock_sse_handler):
        """Testa que send_stop_stream é chamado ao final da execução."""
        token = "test_token"

        mock_llm_handler = MagicMock(spec=LLMHandler)
        mock_llm_handler.call_llm_response = AsyncMock(return_value="Resposta")

        with (
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
                return_value=mock_llm_handler,
            ),
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.llm_streams_utils.build_msgs_sys_user_prompt",
                return_value=[SystemMessage(content="test")],
            ),
        ):
            await poc_streaming.do_this(token, mock_sse_handler)

            # Verifica que send_stop_stream foi chamado exatamente uma vez
            mock_sse_handler.send_stop_stream.assert_called_once()

    @pytest.mark.asyncio
    async def test_do_this_com_excecao_na_task1(self, mock_sse_handler):
        """Testa comportamento quando task1 lança exceção."""
        token = "test_token"

        mock_llm_handler = MagicMock(spec=LLMHandler)
        # Primeira chamada lança exceção, segunda funciona normalmente
        mock_llm_handler.call_llm_response = AsyncMock(
            side_effect=[Exception("Erro na task1"), "Resposta task2"]
        )

        with (
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
                return_value=mock_llm_handler,
            ),
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.llm_streams_utils.build_msgs_sys_user_prompt",
                return_value=[SystemMessage(content="test")],
            ),
        ):
            # A exceção deve ser propagada
            with pytest.raises(Exception, match="Erro na task1"):
                await poc_streaming.do_this(token, mock_sse_handler)

            # send_stop_stream NÃO deve ser chamado quando há exceção
            mock_sse_handler.send_stop_stream.assert_not_called()

    @pytest.mark.asyncio
    async def test_do_this_com_excecao_na_task2(self, mock_sse_handler):
        """Testa comportamento quando task2 lança exceção."""
        token = "test_token"

        mock_llm_handler = MagicMock(spec=LLMHandler)
        # Primeira chamada funciona, segunda lança exceção
        mock_llm_handler.call_llm_response = AsyncMock(
            side_effect=["Resposta task1", Exception("Erro na task2")]
        )

        with (
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
                return_value=mock_llm_handler,
            ),
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.llm_streams_utils.build_msgs_sys_user_prompt",
                return_value=[SystemMessage(content="test")],
            ),
        ):
            # A exceção deve ser propagada
            with pytest.raises(Exception, match="Erro na task2"):
                await poc_streaming.do_this(token, mock_sse_handler)

            # send_stop_stream NÃO deve ser chamado quando há exceção
            mock_sse_handler.send_stop_stream.assert_not_called()

    @pytest.mark.asyncio
    async def test_do_this_com_excecao_em_ambas_tasks(self, mock_sse_handler):
        """Testa comportamento quando ambas tasks lançam exceção."""
        token = "test_token"

        mock_llm_handler = MagicMock(spec=LLMHandler)
        mock_llm_handler.call_llm_response = AsyncMock(
            side_effect=Exception("Erro no LLM")
        )

        with (
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
                return_value=mock_llm_handler,
            ),
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.llm_streams_utils.build_msgs_sys_user_prompt",
                return_value=[SystemMessage(content="test")],
            ),
        ):
            # Uma das exceções deve ser propagada
            with pytest.raises(Exception, match="Erro no LLM"):
                await poc_streaming.do_this(token, mock_sse_handler)

            # send_stop_stream NÃO deve ser chamado quando há exceção
            mock_sse_handler.send_stop_stream.assert_not_called()

    @pytest.mark.asyncio
    async def test_do_this_com_excecao_em_send_stop_stream(self, mock_sse_handler):
        """Testa comportamento quando send_stop_stream lança exceção."""
        token = "test_token"

        mock_llm_handler = MagicMock(spec=LLMHandler)
        mock_llm_handler.call_llm_response = AsyncMock(return_value="Resposta")

        # send_stop_stream lança exceção
        mock_sse_handler.send_stop_stream = AsyncMock(
            side_effect=Exception("Erro ao parar stream")
        )

        with (
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
                return_value=mock_llm_handler,
            ),
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.llm_streams_utils.build_msgs_sys_user_prompt",
                return_value=[SystemMessage(content="test")],
            ),
        ):
            # A exceção deve ser propagada
            with pytest.raises(Exception, match="Erro ao parar stream"):
                await poc_streaming.do_this(token, mock_sse_handler)

    @pytest.mark.asyncio
    async def test_do_this_com_token_vazio(self, mock_sse_handler):
        """Testa comportamento com token vazio."""
        token = ""

        mock_llm_handler = MagicMock(spec=LLMHandler)
        mock_llm_handler.call_llm_response = AsyncMock(return_value="Resposta")

        with (
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
                return_value=mock_llm_handler,
            ) as mock_llm_constructor,
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.llm_streams_utils.build_msgs_sys_user_prompt",
                return_value=[SystemMessage(content="test")],
            ),
        ):
            await poc_streaming.do_this(token, mock_sse_handler)

            # Mesmo com token vazio, LLMHandler deve ser criado
            mock_llm_constructor.assert_called_once_with(
                entraid_token="", model_name="GPT-4o", sse_handler=mock_sse_handler
            )

    @pytest.mark.asyncio
    async def test_do_this_retorna_none(self, mock_sse_handler):
        """Testa que a função do_this não retorna valor."""
        token = "test_token"

        mock_llm_handler = MagicMock(spec=LLMHandler)
        mock_llm_handler.call_llm_response = AsyncMock(return_value="Resposta")

        with (
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
                return_value=mock_llm_handler,
            ),
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.llm_streams_utils.build_msgs_sys_user_prompt",
                return_value=[SystemMessage(content="test")],
            ),
        ):
            result = await poc_streaming.do_this(token, mock_sse_handler)

            # Função não deve retornar nada
            assert result is None

    @pytest.mark.asyncio
    async def test_do_this_cria_tasks_assincronas(self, mock_sse_handler):
        """Testa que create_task é usado para criar tasks assíncronas."""
        token = "test_token"

        mock_llm_handler = MagicMock(spec=LLMHandler)
        mock_llm_handler.call_llm_response = AsyncMock(return_value="Resposta")

        with (
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
                return_value=mock_llm_handler,
            ),
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.llm_streams_utils.build_msgs_sys_user_prompt",
                return_value=[SystemMessage(content="test")],
            ),
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.asyncio.create_task",
                wraps=asyncio.create_task,
            ) as mock_create_task,
        ):
            await poc_streaming.do_this(token, mock_sse_handler)

            # Verifica que create_task foi chamado duas vezes
            assert mock_create_task.call_count == 2

    @pytest.mark.asyncio
    async def test_do_this_ordem_de_execucao(self, mock_sse_handler):
        """Testa que a ordem de execução é respeitada: tasks criadas, gather, stop stream."""
        token = "test_token"
        call_order = []

        mock_llm_handler = MagicMock(spec=LLMHandler)

        async def mock_call_llm(*args, **kwargs):
            call_order.append("call_llm")
            return "Resposta"

        mock_llm_handler.call_llm_response = mock_call_llm

        async def mock_send_stop():
            call_order.append("send_stop")

        mock_sse_handler.send_stop_stream = mock_send_stop

        with (
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
                return_value=mock_llm_handler,
            ),
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.llm_streams_utils.build_msgs_sys_user_prompt",
                return_value=[SystemMessage(content="test")],
            ),
        ):
            await poc_streaming.do_this(token, mock_sse_handler)

            # Verifica ordem: duas chamadas call_llm (paralelo) e depois send_stop
            assert call_order.count("call_llm") == 2
            assert call_order[-1] == "send_stop"

    @pytest.mark.asyncio
    async def test_do_this_com_sse_handler_none(self):
        """Testa comportamento quando sse_handler é None (caso edge)."""
        token = "test_token"

        mock_llm_handler = MagicMock(spec=LLMHandler)
        mock_llm_handler.call_llm_response = AsyncMock(return_value="Resposta")

        with (
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
                return_value=mock_llm_handler,
            ),
            patch(
                "src.infrastructure.lang_graph.poc.poc_streaming.llm_streams_utils.build_msgs_sys_user_prompt",
                return_value=[SystemMessage(content="test")],
            ),
        ):
            # Mesmo com sse_handler=None, deve funcionar até a linha 52
            # Mas vai falhar na linha 54 ao chamar send_stop_stream
            with pytest.raises(AttributeError):
                await poc_streaming.do_this(token, None)


class TestIntegracaoCompleta:
    """Testes de integração mais completos."""

    @pytest.mark.asyncio
    async def test_integracao_completa_sem_mocks_internos(self, mock_sse_handler):
        """Testa integração completa permitindo que build_msgs_sys_user_prompt execute normalmente."""
        token = "integration_token"

        mock_llm_handler = MagicMock(spec=LLMHandler)
        mock_llm_handler.call_llm_response = AsyncMock(return_value="Resposta LLM")

        with patch(
            "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
            return_value=mock_llm_handler,
        ):
            # Permitir que build_msgs_sys_user_prompt execute sem mock
            await poc_streaming.do_this(token, mock_sse_handler)

            # Verifica que as mensagens foram criadas e passadas corretamente
            assert mock_llm_handler.call_llm_response.call_count == 2

            # Verifica que as mensagens passadas são do tipo correto
            first_call_messages = mock_llm_handler.call_llm_response.call_args_list[0][
                0
            ][0]
            assert len(first_call_messages) == 2
            assert isinstance(first_call_messages[0], SystemMessage)
            assert isinstance(first_call_messages[1], HumanMessage)

            # Verifica conteúdo da primeira mensagem (Forrest Gump)
            assert (
                "Forrest Gump" in first_call_messages[0].content
                or "Forrest Gump" in first_call_messages[0].content
            )

            second_call_messages = mock_llm_handler.call_llm_response.call_args_list[1][
                0
            ][0]
            assert len(second_call_messages) == 2
            assert isinstance(second_call_messages[0], SystemMessage)
            assert isinstance(second_call_messages[1], HumanMessage)

            # Verifica conteúdo da segunda mensagem (Batman)
            assert "Batman" in second_call_messages[0].content

            # Verifica que send_stop_stream foi chamado
            mock_sse_handler.send_stop_stream.assert_called_once()

    @pytest.mark.asyncio
    async def test_verificar_conteudo_completo_mensagens_forrest_gump(
        self, mock_sse_handler
    ):
        """Verifica o conteúdo completo das mensagens do Forrest Gump."""
        token = "test_token"

        mock_llm_handler = MagicMock(spec=LLMHandler)
        mock_llm_handler.call_llm_response = AsyncMock(return_value="Resposta")

        with patch(
            "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
            return_value=mock_llm_handler,
        ):
            await poc_streaming.do_this(token, mock_sse_handler)

            # Pega as mensagens da primeira chamada
            first_call_messages = mock_llm_handler.call_llm_response.call_args_list[0][
                0
            ][0]

            # Verifica sistema
            assert (
                first_call_messages[0].content
                == "Você é o Forrest Gump! Responda sempre em duas linhas no máximo."
            )

            # Verifica humano
            assert first_call_messages[1].content == "Você já correu alguma vez?"

    @pytest.mark.asyncio
    async def test_verificar_conteudo_completo_mensagens_batman(self, mock_sse_handler):
        """Verifica o conteúdo completo das mensagens do Batman."""
        token = "test_token"

        mock_llm_handler = MagicMock(spec=LLMHandler)
        mock_llm_handler.call_llm_response = AsyncMock(return_value="Resposta")

        with patch(
            "src.infrastructure.lang_graph.poc.poc_streaming.LLMHandler",
            return_value=mock_llm_handler,
        ):
            await poc_streaming.do_this(token, mock_sse_handler)

            # Pega as mensagens da segunda chamada
            second_call_messages = mock_llm_handler.call_llm_response.call_args_list[1][
                0
            ][0]

            # Verifica sistema
            assert (
                second_call_messages[0].content
                == "Você é o Batman. Responda em no máximo duas linhas."
            )

            # Verifica humano
            assert (
                second_call_messages[1].content
                == "O que você acha dos poderes do Superman?"
            )
