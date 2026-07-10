from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from openai import RateLimitError

from src.core.agents.gabi.gabi import Gabi
from src.domain.agent import Agent
from src.domain.schemas import ChatGptInput
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from tests.util.mock_objects import MockObjects


@pytest.fixture
def mock_chatinput():
    chatinput = MagicMock(spec=ChatGptInput)
    chatinput.prompt_usuario = "reunião"
    chatinput.parametro_modelo_llm = "gpt-4"
    chatinput.stream = True
    chatinput.arquivos_selecionados_prontos = ["file_id_123"]
    chatinput.correlacao_chamada_id = None
    chatinput.busca_web = False
    chatinput.raciocinio = False
    return chatinput


@pytest.fixture
def mock_agent():
    agent = MagicMock(spec=Agent)
    return agent


@pytest.fixture
def mock_sse_handler():
    handler = MagicMock(spec=EventSseStreamHandler)
    handler.send_metadata_as_done = AsyncMock()
    handler.send_event = AsyncMock()
    handler.send_stop_stream = AsyncMock()
    handler.send_business_error = AsyncMock()
    return handler


@pytest.fixture
def gabi_instance(mock_chatinput, mock_agent, mock_sse_handler):
    token = MockObjects.mock_token
    with (
        patch("src.domain.llm.base.llm_base.LLMBase.__init__", return_value=None),
        patch("src.domain.agent_core.AgentCore._prepara_prompt", new=AsyncMock()),
    ):
        gabi = Gabi(
            chat_id="test_chat_123",
            chatinput=mock_chatinput,
            agent=mock_agent,
            app_origem="test_app",
            token=token,
            sse_handler=mock_sse_handler,
            client_app_header="test-client",
            agent_id="GABI",
        )
        gabi.historico = []
        gabi.chat_id = "test_chat_123"
        gabi.msg = MagicMock()
        gabi.msg.arquivos_busca = "Gabi"
        gabi.msg1 = MagicMock()
        gabi.msg1.codigo = "prompt_code"
        gabi.msg2 = MagicMock()
        gabi.msg2.codigo = "response_code"
        gabi.prompt = MagicMock()
        gabi.callback = MagicMock()
    return gabi


@pytest.mark.asyncio
async def test_gabi_initialization(mock_chatinput, mock_agent, mock_sse_handler):
    token = MockObjects.mock_token

    with (
        patch("src.domain.llm.base.llm_base.LLMBase.__init__", return_value=None),
        patch("src.domain.agent_core.AgentCore._prepara_prompt", new=AsyncMock()),
    ):
        gabi = Gabi(
            chat_id="test_chat_123",
            chatinput=mock_chatinput,
            agent=mock_agent,
            app_origem="test_app",
            token=token,
            sse_handler=mock_sse_handler,
            client_app_header="test-client",
            agent_id="GABI",
        )

    assert gabi.llm is None
    assert gabi.draw_graph is False
    assert gabi.graph is None


@pytest.mark.asyncio
async def test_build_graph(gabi_instance):
    await gabi_instance._Gabi__build_graph()

    assert gabi_instance.graph is not None


@pytest.mark.asyncio
async def test_config_graph_returns_correct_state(gabi_instance, mock_chatinput):
    mock_chatinput.prompt_usuario = "reunião de teste"
    gabi_instance.chat_id = "chat_123"
    gabi_instance.historico = [SystemMessage(content="Você é um agente útil!")]

    state, config_graph = await gabi_instance.config_graph()

    assert state["type_content"] == "reunião de teste"
    assert state["transcription"] is None
    assert state["summary"] is None
    assert state["original_midia_name"] is None
    assert state["report_filename"] is None
    assert state["additional_data"] is None
    assert len(state["messages"]) > 0
    assert config_graph["configurable"]["thread_id"] == "chat_123"


@pytest.mark.asyncio
async def test_config_graph_with_no_chat_id(gabi_instance, mock_chatinput):
    mock_chatinput.prompt_usuario = "teste"
    gabi_instance.chat_id = None
    gabi_instance.historico = []

    state, config_graph = await gabi_instance.config_graph()

    assert config_graph["configurable"]["thread_id"] == "1"


@pytest.mark.asyncio
async def test_send_response_builds_graph_and_sends_response(
    gabi_instance, mock_chatinput
):
    mock_llm = MagicMock()
    mock_llm.callbacks = [MagicMock()]

    gabi_instance.historico = []
    gabi_instance.system_msg = SystemMessage(content="Você é um agente útil!")
    gabi_instance.msg = MagicMock()

    with (
        patch.object(gabi_instance, "_get_llm", return_value=mock_llm),
        patch.object(gabi_instance, "_Gabi__build_graph", new=AsyncMock()),
        patch.object(gabi_instance, "get_response_by_streaming", new=AsyncMock()),
    ):
        await gabi_instance.send_response("Teste")

        assert gabi_instance.llm == mock_llm
        assert len(gabi_instance.historico) > 0
        assert gabi_instance.msg.arquivos_busca == "Gabi"


@pytest.mark.asyncio
async def test_get_response_by_streaming_with_gerar_ata_node(
    gabi_instance, mock_sse_handler
):
    mock_state = {
        "type_content": "reunião",
        "transcription": "test transcription",
        "summary": "test summary",
        "messages": [AIMessage(content="Ata gerada")],
        "report_filename": "ata_123.docx",
    }

    async def async_generator():
        yield {"Gerar_Ata": mock_state}

    gabi_instance.graph = MagicMock()
    gabi_instance.graph.astream = MagicMock(return_value=async_generator())

    with (
        patch.object(
            gabi_instance, "config_graph", new=AsyncMock(return_value=(mock_state, {}))
        ),
        patch(
            "src.core.agents.gabi.gabi.LLMBaseElasticSearch.adicionar_mensagens",
            new=AsyncMock(),
        ),
    ):
        await gabi_instance.get_response_by_streaming(gabi_instance.chatinput, "Teste")

        assert mock_sse_handler.send_event.called
        assert mock_sse_handler.send_metadata_as_done.called
        assert mock_sse_handler.send_stop_stream.called


@pytest.mark.asyncio
async def test_get_response_by_streaming_with_qa_node(gabi_instance, mock_sse_handler):
    mock_state = {
        "messages": [AIMessage(content="Resposta Q&A")],
    }

    async def async_generator():
        yield {"Q&A": mock_state}

    gabi_instance.graph = MagicMock()
    gabi_instance.graph.astream = MagicMock(return_value=async_generator())

    with (
        patch.object(
            gabi_instance, "config_graph", new=AsyncMock(return_value=(mock_state, {}))
        ),
        patch(
            "src.core.agents.gabi.gabi.LLMBaseElasticSearch.adicionar_mensagens",
            new=AsyncMock(),
        ),
    ):
        await gabi_instance.get_response_by_streaming(gabi_instance.chatinput, "Teste")

        assert mock_sse_handler.send_metadata_as_done.called
        assert mock_sse_handler.send_stop_stream.called


@pytest.mark.asyncio
async def test_get_response_by_streaming_handles_rate_limit_error(
    gabi_instance, mock_sse_handler
):
    error_msg = '{"message": "Rate limit exceeded"}'
    rate_limit_error = RateLimitError(
        message=f"Error code: 429 - {error_msg}", response=MagicMock(), body=None
    )

    async def async_generator_with_error():
        raise rate_limit_error
        yield

    gabi_instance.graph = MagicMock()
    gabi_instance.graph.astream = MagicMock(return_value=async_generator_with_error())

    with patch.object(
        gabi_instance, "config_graph", new=AsyncMock(return_value=({}, {}))
    ):
        await gabi_instance.get_response_by_streaming(gabi_instance.chatinput, "Teste")

        assert mock_sse_handler.send_business_error.called
        assert mock_sse_handler.send_stop_stream.called


@pytest.mark.asyncio
async def test_get_response_by_streaming_handles_generic_exception(
    gabi_instance, mock_sse_handler
):
    async def async_generator_with_error():
        raise Exception("Generic error")
        yield

    gabi_instance.graph = MagicMock()
    gabi_instance.graph.astream = MagicMock(return_value=async_generator_with_error())

    with patch.object(
        gabi_instance, "config_graph", new=AsyncMock(return_value=({}, {}))
    ):
        await gabi_instance.get_response_by_streaming(gabi_instance.chatinput, "Teste")

        assert mock_sse_handler.send_business_error.called
        assert mock_sse_handler.send_stop_stream.called


@pytest.mark.asyncio
async def test_get_response_invokes_graph_and_returns_content(gabi_instance):
    mock_messages = {
        "messages": [
            HumanMessage(content="Pergunta"),
            AIMessage(content="Resposta 1"),
            AIMessage(content="Resposta 2"),
        ]
    }

    gabi_instance.graph = MagicMock()
    gabi_instance.graph.ainvoke = AsyncMock(return_value=mock_messages)
    gabi_instance.chat_id = "chat_123"
    gabi_instance.msg = MagicMock()
    gabi_instance.msg2 = MagicMock()

    with (
        patch.object(
            gabi_instance, "config_graph", new=AsyncMock(return_value=({}, {}))
        ),
        patch(
            "src.core.agents.gabi.gabi.LLMBaseElasticSearch.adicionar_mensagens",
            new=AsyncMock(),
        ),
    ):
        result = await gabi_instance._get_response(gabi_instance.chatinput)

        assert result == "Resposta 1Resposta 2"
        assert gabi_instance.msg2.conteudo == "Resposta 1Resposta 2"


@pytest.mark.asyncio
async def test_get_response_handles_rate_limit_error(gabi_instance):
    error_msg = '{"message": "Rate limit exceeded"}'
    rate_limit_error = RateLimitError(
        message=f"Error code: 429 - {error_msg}", response=MagicMock(), body=None
    )

    gabi_instance.graph = MagicMock()
    gabi_instance.graph.ainvoke = AsyncMock(side_effect=rate_limit_error)

    with patch.object(
        gabi_instance, "config_graph", new=AsyncMock(return_value=({}, {}))
    ):
        result = await gabi_instance._get_response(gabi_instance.chatinput)

        assert result is None


@pytest.mark.asyncio
async def test_get_response_handles_generic_exception(gabi_instance):
    gabi_instance.graph = MagicMock()
    gabi_instance.graph.ainvoke = AsyncMock(side_effect=Exception("Generic error"))

    with patch.object(
        gabi_instance, "config_graph", new=AsyncMock(return_value=({}, {}))
    ):
        result = await gabi_instance._get_response(gabi_instance.chatinput)

        assert result is None


@pytest.mark.asyncio
async def test_get_response_by_streaming_with_list_content_in_message(
    gabi_instance, mock_sse_handler
):
    mock_message = AIMessage(content=[{"text": "Resposta em formato de lista"}])
    mock_state = {
        "messages": [mock_message],
    }

    async def async_generator():
        yield {"Q&A": mock_state}

    gabi_instance.graph = MagicMock()
    gabi_instance.graph.astream = MagicMock(return_value=async_generator())

    with (
        patch.object(
            gabi_instance, "config_graph", new=AsyncMock(return_value=(mock_state, {}))
        ),
        patch(
            "src.core.agents.gabi.gabi.LLMBaseElasticSearch.adicionar_mensagens",
            new=AsyncMock(),
        ),
    ):
        await gabi_instance.get_response_by_streaming(gabi_instance.chatinput, "Teste")

        assert gabi_instance.msg2.conteudo == "Resposta em formato de lista"


@pytest.mark.asyncio
async def test_send_response_appends_system_message_to_existing_history(
    gabi_instance, mock_chatinput
):
    mock_llm = MagicMock()
    mock_llm.callbacks = [MagicMock()]

    existing_message = HumanMessage(content="Mensagem anterior")
    gabi_instance.historico = [existing_message]
    gabi_instance.system_msg = SystemMessage(content="Você é um agente útil!")
    gabi_instance.msg = MagicMock()

    with (
        patch.object(gabi_instance, "_get_llm", return_value=mock_llm),
        patch.object(gabi_instance, "_Gabi__build_graph", new=AsyncMock()),
        patch.object(gabi_instance, "get_response_by_streaming", new=AsyncMock()),
    ):
        await gabi_instance.send_response("Teste")

        assert len(gabi_instance.historico) == 2
        assert gabi_instance.historico[0] == existing_message
        assert gabi_instance.historico[1] == gabi_instance.system_msg


@pytest.mark.asyncio
async def test_get_response_by_streaming_with_report_filename_updates_codigo(
    gabi_instance, mock_sse_handler
):
    mock_state = {
        "type_content": "reunião",
        "messages": [AIMessage(content="Ata gerada")],
        "report_filename": "ata_123.docx",
    }

    async def async_generator():
        yield {"Gerar_Ata": mock_state}

    gabi_instance.graph = MagicMock()
    gabi_instance.graph.astream = MagicMock(return_value=async_generator())

    with (
        patch.object(
            gabi_instance, "config_graph", new=AsyncMock(return_value=(mock_state, {}))
        ),
        patch(
            "src.core.agents.gabi.gabi.LLMBaseElasticSearch.adicionar_mensagens",
            new=AsyncMock(),
        ),
    ):
        await gabi_instance.get_response_by_streaming(gabi_instance.chatinput, "Teste")

        assert gabi_instance.msg2.codigo.endswith("_ata")
