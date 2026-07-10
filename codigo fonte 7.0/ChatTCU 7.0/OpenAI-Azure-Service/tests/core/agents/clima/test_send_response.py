from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from openai import RateLimitError

from src.core.agents.clima_brasil.clima_brasil import ClimaBrasil
from src.domain.agent import Agent
from src.domain.schemas import ChatGptInput
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from tests.util.mock_objects import MockObjects


class _AsyncContextManager:
    def __init__(self, value):
        self._value = value

    async def __aenter__(self):
        return self._value

    async def __aexit__(self, exc_type, exc, tb):
        return False


def criar_agente_para_send_response(chat_id: str = "chat_test") -> ClimaBrasil:
    """Helper que cria um ClimaBrasil com mocks básicos para testar send_response."""
    mock_chatinput = MagicMock(spec=ChatGptInput)
    mock_chatinput.prompt_usuario = "Brasil"
    mock_chatinput.parametro_modelo_llm = "gpt-4"
    mock_chatinput.checkpoint_id = None
    mock_chatinput.imagens = []
    mock_chatinput.correlacao_chamada_id = None

    mock_agent = MagicMock(spec=Agent)
    mock_agent.id = "CLIMA_BASE_001"
    mock_agent.msg_sistema = None

    mock_sse_handler = MagicMock(spec=EventSseStreamHandler)
    mock_sse_handler.send_start_step = AsyncMock()
    mock_sse_handler.send_event = AsyncMock()
    mock_sse_handler.send_metadata_as_done = AsyncMock()
    mock_sse_handler.send_stop_stream = AsyncMock()
    mock_sse_handler.send_end_step = AsyncMock()

    token = MockObjects.mock_token

    with (
        patch("src.domain.llm.base.llm_base.LLMBase.__init__", return_value=None),
        patch("src.domain.agent_core.AgentCore._prepara_prompt", new=AsyncMock()),
    ):
        agente = ClimaBrasil(
            chat_id=chat_id,
            chatinput=mock_chatinput,
            agent=mock_agent,
            app_origem="test",
            token=token,
            sse_handler=mock_sse_handler,
        )
        # evitar buscar chat externamente
        agente.verify_and_create_chat = AsyncMock(return_value="Chat")
    return agente


@pytest.mark.asyncio
async def test_send_response_com_checkpoint_none():
    """Quando não há checkpoint no DB, deve usar config_graph gerado por config_graph() e chamar get_response_by_streaming."""
    agente = criar_agente_para_send_response()

    # Mock do llm retornado por _get_llm
    mock_llm = MagicMock()
    mock_llm.callbacks = ["cb1"]
    mock_llm.thinking_budget = None
    mock_llm.include_thoughts = False

    agente._get_llm = MagicMock(return_value=mock_llm)

    # Forçar retorno de callback contador de tokens
    with patch(
        "src.domain.llm.base.llm_base_utils.LLMBaseUtils._retornar_callback_contador_tokens",
        return_value="token_cb",
    ):
        # Mock da configuração e DTO de checkpoint (métodos da subclasse)
        agente._get_checkpoint_config = MagicMock(
            return_value={
                "db_name": "db",
                "checkpoint_collection_name": "cp",
                "writes_collection_name": "writes",
            }
        )
        agente._get_checkpoint_dto = MagicMock(return_value=MagicMock())

        # Mock do checkpointer (context manager async)
        mock_checkpointer = MagicMock()
        with patch(
            "src.core.agents.clima.clima_agente_base.AsyncMongoDBSaver.from_conn_string",
            return_value=_AsyncContextManager(mock_checkpointer),
        ):
            # Forçar get_checkpoint_and_config para retornar (None, None)
            with patch(
                "src.core.agents.clima.clima_agente_base.get_checkpoint_and_config",
                new=AsyncMock(return_value=(None, None)),
            ):
                # Evitar construir grafo complexo
                agente._build_graph = AsyncMock()
                # Espiar get_response_by_streaming
                agente.get_response_by_streaming = AsyncMock()

                await agente.send_response(titulo="Titulo Teste")

                # Asserts
                agente._get_llm.assert_called_once()
                assert agente.llm_token_callback == "token_cb"
                agente._get_checkpoint_config.assert_called_once()
                agente._get_checkpoint_dto.assert_called_once()
                agente._build_graph.assert_called_once()
                agente.get_response_by_streaming.assert_awaited_once()


@pytest.mark.asyncio
async def test_send_response_com_checkpoint_existente():
    """Quando existe checkpoint no DB, deve usar o state retornado pelo checkpoint e chamar get_response_by_streaming com ele."""
    agente = criar_agente_para_send_response()

    mock_llm = MagicMock()
    mock_llm.callbacks = ["cb1"]
    agente._get_llm = MagicMock(return_value=mock_llm)

    agente._get_checkpoint_config = MagicMock(
        return_value={
            "db_name": "db",
            "checkpoint_collection_name": "cp",
            "writes_collection_name": "writes",
        }
    )
    agente._get_checkpoint_dto = MagicMock(return_value=MagicMock())

    mock_checkpointer = MagicMock()
    with patch(
        "src.core.agents.clima.clima_agente_base.AsyncMongoDBSaver.from_conn_string",
        return_value=_AsyncContextManager(mock_checkpointer),
    ):
        # Simular checkpoint vindo do DB
        estado_do_db = {"type_content": "estado_do_db"}
        with patch(
            "src.core.agents.clima.clima_agente_base.get_checkpoint_and_config",
            new=AsyncMock(return_value=(None, [estado_do_db])),
        ):
            agente._build_graph = AsyncMock()
            agente.get_response_by_streaming = AsyncMock()

            await agente.send_response(titulo="Titulo Teste 2")

            agente._get_checkpoint_config.assert_called_once()
            agente._get_checkpoint_dto.assert_called_once()
            agente._build_graph.assert_called_once()
            agente.get_response_by_streaming.assert_awaited_once()

            # garantir que o estado passado para get_response_by_streaming foi o do checkpoint
            called_kwargs = agente.get_response_by_streaming.await_args.kwargs
            assert "state" in called_kwargs
            assert called_kwargs["state"] == estado_do_db


@pytest.mark.asyncio
async def test_send_response_rate_limit_error():
    """Simula um RateLimitError gerado durante o streaming (graph.astream) e valida handling."""
    agente = criar_agente_para_send_response()

    mock_llm = MagicMock()
    mock_llm.callbacks = ["cb1"]
    agente._get_llm = MagicMock(return_value=mock_llm)

    agente._get_checkpoint_config = MagicMock(
        return_value={
            "db_name": "db",
            "checkpoint_collection_name": "cp",
            "writes_collection_name": "writes",
        }
    )
    agente._get_checkpoint_dto = MagicMock(return_value=MagicMock())

    mock_checkpointer = MagicMock()

    async def fake_build(checkpointer):
        class G:
            async def astream(self, state, config):
                # Simula RateLimitError lançado ao iterar
                raise RateLimitError("Error code: 429 - {'message': 'rate limited'}")
                # Garantir que a função seja um async generator (compilada como tal)
                if False:
                    yield None

        agente.graph = G()

    # Substitui _build_graph por nosso fake que monta graph com astream que levanta RateLimitError
    agente._build_graph = fake_build

    with patch(
        "src.core.agents.clima.clima_agente_base.AsyncMongoDBSaver.from_conn_string",
        return_value=_AsyncContextManager(mock_checkpointer),
    ):
        with patch(
            "src.core.agents.clima.clima_agente_base.get_checkpoint_and_config",
            new=AsyncMock(return_value=(None, None)),
        ):
            await agente.send_response(titulo="Titulo RateLimit Test")

            # O handler deve receber o end_step e o stop_stream (tratamento interno em get_response_by_streaming)
            agente.sse_handler.send_end_step.assert_called()
            agente.sse_handler.send_stop_stream.assert_called()
