from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.agents.clima_brasil.clima_brasil import ClimaBrasil
from src.core.agents.clima_brasil.clima_brasil_state import ClimaBrasilState
from src.domain.agent import Agent
from src.domain.schemas import ChatGptInput
from src.infrastructure.lang_graph.dto.clima_brasil_dto import ClimaBrasilCheckpointDTO
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from tests.util.mock_objects import MockObjects


@pytest.fixture
def mock_chatinput():
    """Cria um mock de ChatGptInput para agente Clima Brasil."""
    chatinput = MagicMock(spec=ChatGptInput)
    chatinput.prompt_usuario = "Analisar condições climáticas no Brasil"
    chatinput.parametro_modelo_llm = "gpt-4"
    chatinput.stream = True
    chatinput.checkpoint_id = None
    chatinput.correlacao_chamada_id = None
    return chatinput


@pytest.fixture
def mock_agent():
    """Cria um mock de Agent para agente Clima Brasil."""
    agent = MagicMock(spec=Agent)
    agent.id = "CLIMA_BRASIL_001"
    return agent


@pytest.fixture
def mock_sse_handler():
    """Cria um mock de EventSseStreamHandler para agente Clima Brasil."""
    handler = MagicMock(spec=EventSseStreamHandler)
    handler.send_start_step = AsyncMock()
    handler.send_event = AsyncMock()
    handler.send_stop_stream = AsyncMock()
    return handler


class TestClimaBrasilAgent:
    """Testes para o agente Clima Brasil."""

    def test_inicializacao_clima_brasil(
        self, mock_chatinput, mock_agent, mock_sse_handler
    ):
        """Testa inicialização do agente Clima Brasil."""
        token = MockObjects.mock_token

        with (
            patch("src.domain.llm.base.llm_base.LLMBase.__init__", return_value=None),
            patch("src.domain.agent_core.AgentCore._prepara_prompt", new=AsyncMock()),
        ):
            agente = ClimaBrasil(
                chat_id="chat_brasil_123",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test_app",
                token=token,
                sse_handler=mock_sse_handler,
                agent_id="CLIMA_BRASIL",
            )

            assert agente.chat_id == "chat_brasil_123"
            assert agente.agent_id == "CLIMA_BRASIL"
            assert agente.chatinput == mock_chatinput
            assert agente.sse_handler == mock_sse_handler

    def test_get_state_class_retorna_clima_brasil_state(
        self, mock_chatinput, mock_agent, mock_sse_handler
    ):
        """Testa que _get_state_class retorna ClimaBrasilState."""
        token = MockObjects.mock_token

        with (
            patch("src.domain.llm.base.llm_base.LLMBase.__init__", return_value=None),
            patch("src.domain.agent_core.AgentCore._prepara_prompt", new=AsyncMock()),
        ):
            agente = ClimaBrasil(
                chat_id="chat_brasil_123",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test_app",
                token=token,
                sse_handler=mock_sse_handler,
            )

            state_class = agente._get_state_class()
            assert state_class == ClimaBrasilState

    def test_get_checkpoint_dto(self, mock_chatinput, mock_agent, mock_sse_handler):
        """Testa geração do DTO de checkpoint para Clima Brasil."""
        token = MockObjects.mock_token

        with (
            patch("src.domain.llm.base.llm_base.LLMBase.__init__", return_value=None),
            patch("src.domain.agent_core.AgentCore._prepara_prompt", new=AsyncMock()),
        ):
            agente = ClimaBrasil(
                chat_id="chat_brasil_123",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test_app",
                token=token,
                sse_handler=mock_sse_handler,
            )

            dto = agente._get_checkpoint_dto()

            assert isinstance(dto, ClimaBrasilCheckpointDTO)
            assert dto.prompt_usuario == "Analisar condições climáticas no Brasil"
            assert dto.parametro_modelo_llm == "gpt-4"
            assert dto.thread_id_checkpoint == "chat_brasil_123"

    def test_get_checkpoint_config(self, mock_chatinput, mock_agent, mock_sse_handler):
        """Testa configuração de checkpoint para Clima Brasil."""
        token = MockObjects.mock_token

        with (
            patch("src.domain.llm.base.llm_base.LLMBase.__init__", return_value=None),
            patch("src.domain.agent_core.AgentCore._prepara_prompt", new=AsyncMock()),
        ):
            agente = ClimaBrasil(
                chat_id="chat_brasil_123",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test_app",
                token=token,
                sse_handler=mock_sse_handler,
            )

            config = agente._get_checkpoint_config()

            assert isinstance(config, dict)
            assert "db_name" in config
            assert "checkpoint_collection_name" in config
            assert "writes_collection_name" in config
            assert config["db_name"] == "langgraph_checkpoint"

    def test_estado_clima_brasil(self, mock_chatinput, mock_agent, mock_sse_handler):
        """Testa que o estado do Clima Brasil herda de ClimaState."""
        token = MockObjects.mock_token

        with (
            patch("src.domain.llm.base.llm_base.LLMBase.__init__", return_value=None),
            patch("src.domain.agent_core.AgentCore._prepara_prompt", new=AsyncMock()),
        ):
            agente = ClimaBrasil(
                chat_id="chat_brasil_123",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test_app",
                token=token,
                sse_handler=mock_sse_handler,
            )

            state_class = agente._get_state_class()
            estado = state_class(
                id_agente="CLIMA_BRASIL",
                usuario="usuario_teste",
                chat_id="chat_brasil_123",
            )

            assert estado.id_agente == "CLIMA_BRASIL"
            assert estado.usuario == "usuario_teste"
            assert estado.chat_id == "chat_brasil_123"

    def test_checkpoint_dto_com_checkpoint_id(
        self, mock_chatinput, mock_agent, mock_sse_handler
    ):
        """Testa DTO de checkpoint com checkpoint_id customizado."""
        token = MockObjects.mock_token
        mock_chatinput.checkpoint_id = "checkpoint_456"

        with (
            patch("src.domain.llm.base.llm_base.LLMBase.__init__", return_value=None),
            patch("src.domain.agent_core.AgentCore._prepara_prompt", new=AsyncMock()),
        ):
            agente = ClimaBrasil(
                chat_id="chat_brasil_123",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test_app",
                token=token,
                sse_handler=mock_sse_handler,
            )

            dto = agente._get_checkpoint_dto()

            assert dto.checkpoint_id == "checkpoint_456"
