from unittest.mock import AsyncMock, MagicMock

import pytest

from src.domain.agent_config import AgentConfig
from src.domain.agent_core import AgentCore
from src.domain.llm.rag.engine_factory import EngineFactory
from src.domain.schemas import ChatGptInput
from src.infrastructure.env_agent_config import get_agent_config
from src.infrastructure.mongo import base_conhecimento_mongo
from src.infrastructure.security_tokens import DecodedToken


@pytest.fixture
def mock_chat_input():
    mock_input = MagicMock(spec=ChatGptInput)
    mock_input.arquivos_selecionados = []
    mock_input.arquivos_selecionados_prontos = []
    mock_input.tool_selecionada = None
    mock_input.stream = None
    mock_input.temperature = 0
    mock_input.prompt_sistema = None
    mock_input.correlacao_chamada_id = None
    return mock_input


@pytest.fixture
def mock_token():
    return MagicMock(spec=DecodedToken)


@pytest.fixture
def setup_agents_config():
    get_agent_config()["RAGDocumentos"] = "agent_1"
    get_agent_config()["LLM"] = "agent_2"
    get_agent_config()["EspecificTollRag"] = "agent_3"
    get_agent_config()["ConversationalRAG"] = "agent_4"


@pytest.mark.asyncio
class TestEngineFactory:
    async def test_create_engine_with_files(
        self, mock_chat_input, mock_token, setup_agents_config
    ):
        mock_chat_input.arquivos_selecionados_prontos = ["file1"]
        mock_chat_input.prompt_sistema = None
        app_origem = "app_1"
        mock_token.siga_roles = []

        engine = await EngineFactory.create_engine(
            chat_id="chat_123",
            chat_input=mock_chat_input,
            token=mock_token,
            app_origem=app_origem,
            client_app_header="chat-tcu-playground",
        )

        assert isinstance(engine, AgentCore)
        assert engine.chatinput == mock_chat_input
        assert engine.agent == get_agent_config()["RAGDocumentos"]
        assert engine.app_origem == app_origem
        assert engine.token == mock_token

    async def test_create_engine_with_tool_selection(
        self, mock_chat_input, mock_token, setup_agents_config
    ):
        mock_chat_input.tool_selecionada = "CONHECIMENTOGERAL"
        mock_chat_input.prompt_sistema = None
        app_origem = "app_2"
        mock_token.siga_roles = []

        engine = await EngineFactory.create_engine(
            chat_id="chat_123",
            chat_input=mock_chat_input,
            token=mock_token,
            app_origem=app_origem,
            client_app_header="chat-tcu-playground",
        )

        assert isinstance(engine, AgentCore)
        assert engine.agent == get_agent_config()["LLM"]

    async def test_create_engine_with_other_tool(
        self, mock_chat_input, mock_token, setup_agents_config
    ):
        mock_chat_input.tool_selecionada = "OTHER_TOOL"
        mock_chat_input.prompt_sistema = None
        app_origem = "app_3"
        mock_token.siga_roles = []

        engine = await EngineFactory.create_engine(
            chat_id="chat_123",
            chat_input=mock_chat_input,
            token=mock_token,
            app_origem=app_origem,
            client_app_header="chat-tcu-playground",
        )

        assert isinstance(engine, AgentCore)
        assert engine.agent == get_agent_config()["EspecificTollRag"]

    async def test_create_engine_with_no_tool_and_no_files(
        self, mock_chat_input, mock_token, setup_agents_config
    ):
        mock_chat_input.config = AgentConfig(
            labelAgente="Agent1",
            valueAgente="Value1",
            selected=True,
            quebraGelo=["Quebra Gelo 1"],
            autor="Autor 1",
            descricao="Descricao 1",
            icon="Icon 1",
            instrucoes="Instrucoes 1",
        )
        mock_chat_input.prompt_sistema = None
        app_origem = "app_4"
        mock_token.siga_roles = ["P400S1"]

        base_conhecimento_mongo.buscar_agent_por_value = AsyncMock(
            return_value={"instrucoes": "Mocked Instructions"}
        )

        engine = await EngineFactory.create_engine(
            chat_id="chat_123",
            chat_input=mock_chat_input,
            token=mock_token,
            app_origem=app_origem,
            client_app_header="chat-tcu-playground",
        )

        rag_ = get_agent_config()["ConversationalRAG"]
        assert isinstance(engine, AgentCore)
        assert engine.agent == rag_

    async def test_create_engine_with_no_tool_and_no_files_and_no_value_agente(
        self, mock_chat_input, mock_token, setup_agents_config
    ):
        mock_chat_input.config = AgentConfig(
            labelAgente="Agent1",
            valueAgente=None,
            selected=True,
            quebraGelo=["Quebra Gelo 1"],
            autor="Autor 1",
            descricao="Descricao 1",
            icon="Icon 1",
            instrucoes="Instrucoes 1",
        )
        mock_chat_input.prompt_sistema = None
        app_origem = "app_5"
        mock_token.siga_roles = ["P400S1"]

        base_conhecimento_mongo.buscar_agent_por_value = AsyncMock(
            return_value={"instrucoes": "Mocked Instructions for None"}
        )

        engine = await EngineFactory.create_engine(
            chat_id="chat_123",
            chat_input=mock_chat_input,
            token=mock_token,
            app_origem=app_origem,
            client_app_header="chat-tcu-playground",
        )

        rag_ = get_agent_config()["ConversationalRAG"]
        assert isinstance(engine, AgentCore)
        assert engine.agent == rag_
