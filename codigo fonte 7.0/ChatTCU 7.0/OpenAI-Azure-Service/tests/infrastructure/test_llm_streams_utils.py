import asyncio
import json
from http.client import BAD_REQUEST
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.responses import JSONResponse, StreamingResponse
from langchain.schema import HumanMessage, SystemMessage
from pydantic import BaseModel

from src.exceptions import BusinessException
from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkResponseDTO,
    ChunkResponseTypeEnum,
    ChunkStatusTypeEnum,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import (
    EventSseStreamHandler,
    LLMHandler,
    build_msgs_sys_user_prompt,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedToken


@pytest.fixture
def mock_modelos():
    return {
        "test_model": {
            "max_tokens": 100,
            "max_tokens_out": 50,
            "tiktoken_modelo": "gpt-3.5-turbo",
            "tiktoken_encodding": "cl100k_base",
            "fornecedora": "AZURE",
            "deployment_name": "test-deployment",
        }
    }


@pytest.fixture
def mock_decoded_token():
    return MagicMock(spec=DecodedToken)


@pytest.fixture
def mock_sse_handler():
    return MagicMock(spec=EventSseStreamHandler)


@pytest.fixture
def sse_handler():
    return EventSseStreamHandler()


@pytest.fixture
def mock_llm_handler():
    handler = MagicMock(spec=LLMHandler)
    handler.stream = True
    handler.sse_handler = AsyncMock()
    handler.llm = AsyncMock()
    handler._do_truncate_prompt = MagicMock(return_value="truncated_prompt")

    async def mock_astream(messages):
        chunk_contents = [
            [
                {"type": "text", "text": "chunk_part1"},
                {"type": "text", "text": "chunk_part2"},
            ],
            [
                {"type": "text", "text": "chunk_part3"},
                {"type": "text", "text": "chunk_part4"},
            ],
        ]
        for content in chunk_contents:
            yield MagicMock(content=content)

    handler.llm.astream = mock_astream
    return handler


@pytest.fixture
def mock_llm_prompt_handler():
    handler = MagicMock(spec=LLMHandler)
    handler.tokenizer = MagicMock()
    handler.encoding = "mock_encoding"
    handler.modelo = {
        "max_tokens": 100,
        "max_tokens_out": 50,
    }
    return handler


# Testes para EventSseStreamHandler
@pytest.mark.asyncio
async def test_send_event(sse_handler):
    message = {"key": "value"}
    result = await sse_handler.send_event(message)
    assert result is True
    event = await sse_handler.event_queue.get()
    assert event == message


@pytest.mark.asyncio
async def test_send_chunk(sse_handler):
    type_msg = ChunkResponseTypeEnum.CHAT_CONTENT.value
    status = ChunkStatusTypeEnum.PROCESSING.value
    content = "Teste de conteúdo"
    node_name = "nó_teste"

    await sse_handler.send_chunk(type_msg, status, content, node_name)

    event = await sse_handler.event_queue.get()
    assert isinstance(event, ChunkResponseDTO)
    assert event.type_msg == type_msg
    assert event.status_node == status
    assert event.content == content
    assert event.node_name == node_name


@pytest.mark.asyncio
async def test_send_stop_stream(sse_handler):
    result = await sse_handler.send_stop_stream()
    assert result is True
    event = await sse_handler.event_queue.get()
    assert event == sse_handler.END_OF_STREAM


@pytest.mark.asyncio
async def test_event_stream(sse_handler):
    chunkDTO = ChunkResponseDTO(
        type_msg=ChunkResponseTypeEnum.MESSAGE.value,
        status_node=ChunkStatusTypeEnum.ERROR.value,
        node_name="vote_execution",
        content="12345",
    )

    await sse_handler.send_event(chunkDTO)
    await sse_handler.send_stop_stream()
    events = [event async for event in sse_handler._event_stream()]

    assert len(events) == 1


@pytest.mark.asyncio
async def test_send_stream_to_client(sse_handler):
    response = await sse_handler.send_stream_to_client()
    assert isinstance(response, StreamingResponse)
    assert response.media_type == "text/event-stream"
    assert response.headers["X-Content-Type-Options"] == "nosniff"


# ── Testes send_stream_to_client (fluxos com task) ──────────────────────────


@pytest.mark.asyncio
async def test_send_stream_to_client_sse_with_task():
    """Fluxo SSE com task: retorna StreamingResponse e a task roda em background."""
    handler = EventSseStreamHandler()

    async def _producer():
        await handler.send_chatcontent_processing("hello", "node")
        await handler.send_stop_stream()

    task = asyncio.create_task(_producer())
    response = await handler.send_stream_to_client(task=task)

    assert isinstance(response, StreamingResponse)
    assert response.media_type == "text/event-stream"

    events = [ev async for ev in response.body_iterator]
    assert len(events) == 1
    data = json.loads(events[0].split("data: ")[1])
    assert data["content"] == "hello"


@pytest.mark.asyncio
async def test_send_stream_to_client_json_success():
    """Fluxo application/json com task bem-sucedida retorna JSONResponse 200."""
    handler = EventSseStreamHandler(is_accept_applicationjson=True)

    chunk = ChunkResponseDTO(
        type_msg=ChunkResponseTypeEnum.CHAT_CONTENT.value,
        status_node=ChunkStatusTypeEnum.DONE.value,
        node_name="node_ok",
        content="resposta ok",
    )

    async def _producer():
        await handler.send_event(chunk)

    task = asyncio.create_task(_producer())
    response = await handler.send_stream_to_client(task=task)

    assert isinstance(response, JSONResponse)
    assert response.status_code == 200
    assert response.body is not None

    body = json.loads(response.body.decode())
    assert len(body) == 1
    assert body[0]["content"] == "resposta ok"


@pytest.mark.asyncio
async def test_send_stream_to_client_json_include_steps_filtering():
    """Fluxo JSON filtra STEPS quando include_steps=False."""
    handler = EventSseStreamHandler(is_accept_applicationjson=True, include_steps=False)

    step_chunk = ChunkResponseDTO(
        type_msg=ChunkResponseTypeEnum.STEPS.value,
        status_node=ChunkStatusTypeEnum.BEGIN.value,
        node_name="step_node",
        content="step ignorado",
    )
    chat_chunk = ChunkResponseDTO(
        type_msg=ChunkResponseTypeEnum.CHAT_CONTENT.value,
        status_node=ChunkStatusTypeEnum.DONE.value,
        node_name="chat_node",
        content="resposta final",
    )

    async def _producer():
        await handler.send_event(step_chunk)
        await handler.send_event(chat_chunk)

    task = asyncio.create_task(_producer())
    response = await handler.send_stream_to_client(task=task)

    body = json.loads(response.body.decode())
    assert len(body) == 1
    assert body[0]["content"] == "resposta final"


# ── Testes _safe_task_wrapper ────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_safe_task_wrapper_success():
    """Task bem-sucedida: nenhum erro é enviado e stream NÃO é encerrado."""
    handler = EventSseStreamHandler()

    async def _ok_task():
        pass

    task = asyncio.create_task(_ok_task())
    await handler._safe_task_wrapper(task)

    # A fila deve estar vazia (sem erro, sem stop)
    assert handler.event_queue.empty()


@pytest.mark.asyncio
async def test_safe_task_wrapper_failure_sends_error_and_stop():
    """Task que falha: envia business_error e stop_stream pela fila SSE."""
    handler = EventSseStreamHandler()

    async def _failing():
        raise ValueError("erro simulado")

    task = asyncio.create_task(_failing())
    await handler._safe_task_wrapper(task)

    # Primeiro evento: mensagem de erro
    error_event = await handler.event_queue.get()
    assert isinstance(error_event, ChunkResponseDTO)
    assert error_event.type_msg == ChunkResponseTypeEnum.MESSAGE.value
    assert error_event.status_node == ChunkStatusTypeEnum.ERROR.value
    assert "erro simulado" in error_event.content
    assert error_event.node_name == "send_stream_to_client"

    # Segundo evento: END_OF_STREAM
    stop_event = await handler.event_queue.get()
    assert stop_event == handler.END_OF_STREAM


@pytest.mark.asyncio
async def test_safe_task_wrapper_integrates_with_sse_stream():
    """Integração: task falha → _safe_task_wrapper alimenta _event_stream com erro + stop."""
    handler = EventSseStreamHandler()

    async def _failing():
        raise RuntimeError("falha integração")

    task = asyncio.create_task(_failing())
    await handler._safe_task_wrapper(task)

    events = [ev async for ev in handler._event_stream()]

    assert len(events) == 1
    data = json.loads(events[0].split("data: ")[1])
    assert data["status_node"] == ChunkStatusTypeEnum.ERROR.value
    assert "falha integração" in data["content"]


@pytest.mark.asyncio
async def test_facilitators(sse_handler):
    node_name = "test_node"

    await sse_handler.send_chatcontent_processing("Processing message", node_name)
    event = await sse_handler.event_queue.get()
    assert isinstance(event, ChunkResponseDTO)
    assert event.type_msg == ChunkResponseTypeEnum.CHAT_CONTENT.value
    assert event.status_node == ChunkStatusTypeEnum.PROCESSING.value

    await sse_handler.send_start_step("Start step message", node_name)
    event = await sse_handler.event_queue.get()
    assert isinstance(event, ChunkResponseDTO)
    assert event.type_msg == ChunkResponseTypeEnum.STEPS.value
    assert event.status_node == ChunkStatusTypeEnum.BEGIN.value

    await sse_handler.send_founded_step("Founded step message", node_name)
    event = await sse_handler.event_queue.get()
    assert isinstance(event, ChunkResponseDTO)
    assert event.type_msg == ChunkResponseTypeEnum.STEPS.value
    assert event.status_node == ChunkStatusTypeEnum.FOUNDED.value

    await sse_handler.send_end_step("End step message", node_name)
    event = await sse_handler.event_queue.get()
    assert isinstance(event, ChunkResponseDTO)
    assert event.type_msg == ChunkResponseTypeEnum.STEPS.value
    assert event.status_node == ChunkStatusTypeEnum.DONE.value


@pytest.mark.asyncio
async def test_send_metadata_as_done(sse_handler):
    metadata = {"key": "value"}
    await sse_handler.send_metadata_as_done(metadata, "test_node")
    event = await sse_handler.event_queue.get()
    assert isinstance(event, ChunkResponseDTO)
    assert event.type_msg == ChunkResponseTypeEnum.METADATA.value
    assert event.status_node == ChunkStatusTypeEnum.DONE.value
    assert json.loads(event.content) == metadata


@pytest.mark.asyncio
async def test_send_business_error(sse_handler):
    await sse_handler.send_business_error("Error message", "test_node")
    event = await sse_handler.event_queue.get()
    assert isinstance(event, ChunkResponseDTO)
    assert event.type_msg == ChunkResponseTypeEnum.MESSAGE.value
    assert event.status_node == ChunkStatusTypeEnum.ERROR.value
    assert event.content == "Error message"
    assert event.node_name == "test_node"


@pytest.mark.asyncio
async def test_send_business_warning(sse_handler):
    await sse_handler.send_business_warning("Warning message", "test_node")
    event = await sse_handler.event_queue.get()
    assert isinstance(event, ChunkResponseDTO)
    assert event.type_msg == ChunkResponseTypeEnum.MESSAGE.value
    assert event.status_node == ChunkStatusTypeEnum.WARNING.value
    assert event.content == "Warning message"
    assert event.node_name == "test_node"


# Testes para tratamento de erros
@pytest.mark.asyncio
async def test_send_event_error():
    handler = EventSseStreamHandler()
    with patch.object(
        handler.event_queue, "put", side_effect=Exception("Erro simulado")
    ):
        result = await handler.send_event({"key": "value"})
        assert result is False


@pytest.mark.asyncio
async def test_send_stop_stream_error():
    handler = EventSseStreamHandler()
    with patch.object(
        handler.event_queue, "put", side_effect=Exception("Erro simulado")
    ):
        result = await handler.send_stop_stream()
        assert result is False


@pytest.mark.asyncio
async def test_event_stream_with_exception_handling(sse_handler):
    with patch.object(
        sse_handler.event_queue, "get", side_effect=Exception("Erro simulado")
    ):
        with pytest.raises(Exception, match="Erro simulado"):
            async for _ in sse_handler._event_stream():
                pass


# Testes para o método _event_stream
@pytest.mark.asyncio
async def test_event_stream_with_chunk_response():
    handler = EventSseStreamHandler()
    chunk = ChunkResponseDTO(
        type_msg=ChunkResponseTypeEnum.CHAT_CONTENT.value,
        status_node=ChunkStatusTypeEnum.PROCESSING.value,
        node_name="test_node",
        content="test_content",
    )
    await handler.event_queue.put(chunk)
    await handler.event_queue.put(handler.END_OF_STREAM)

    events = [event async for event in handler._event_stream()]

    assert len(events) == 1
    generated_data = json.loads(events[0][6:])
    expected_data = {
        "type_msg": ChunkResponseTypeEnum.CHAT_CONTENT.value,
        "status_node": ChunkStatusTypeEnum.PROCESSING.value,
        "node_name": "test_node",
        "content": "test_content",
    }
    assert generated_data == expected_data


@pytest.mark.asyncio
async def test_event_stream_with_multiple_chunks(sse_handler):
    sse_handler.include_steps = True
    chunk1 = ChunkResponseDTO(
        type_msg=ChunkResponseTypeEnum.CHAT_CONTENT.value,
        status_node=ChunkStatusTypeEnum.PROCESSING.value,
        node_name="node1",
        content="Content 1",
    )
    chunk2 = ChunkResponseDTO(
        type_msg=ChunkResponseTypeEnum.STEPS.value,
        status_node=ChunkStatusTypeEnum.BEGIN.value,
        node_name="node2",
        content="Content 2",
    )

    await sse_handler.event_queue.put(chunk1)
    await sse_handler.event_queue.put(chunk2)
    await sse_handler.event_queue.put(sse_handler.END_OF_STREAM)

    events = [event async for event in sse_handler._event_stream()]

    assert len(events) == 2
    generated_data1 = json.loads(events[0][6:])
    generated_data2 = json.loads(events[1][6:])

    expected_data1 = {
        "type_msg": chunk1.type_msg,
        "status_node": chunk1.status_node,
        "node_name": chunk1.node_name,
        "content": chunk1.content,
    }
    expected_data2 = {
        "type_msg": chunk2.type_msg,
        "status_node": chunk2.status_node,
        "node_name": chunk2.node_name,
        "content": chunk2.content,
    }

    assert generated_data1 == expected_data1
    assert generated_data2 == expected_data2


@pytest.mark.asyncio
async def test_event_stream_end_of_stream(sse_handler):
    await sse_handler.event_queue.put(sse_handler.END_OF_STREAM)
    events = [event async for event in sse_handler._event_stream()]
    assert len(events) == 0


@pytest.mark.asyncio
async def test_event_stream_with_invalid_data(sse_handler):
    await sse_handler.event_queue.put("invalid_data")
    await sse_handler.event_queue.put(sse_handler.END_OF_STREAM)

    events = [event async for event in sse_handler._event_stream()]
    Bcolors.print_bold_green(f"Events received: {events}")
    assert len(events) == 0


# Testes para LLMHandler
@patch(
    "src.infrastructure.lang_graph.utils.llm_streams_utils.MODELOS",
    new_callable=lambda: {
        "test_model": {
            "max_tokens": 100,
            "max_tokens_out": 50,
            "tiktoken_modelo": "gpt-3.5-turbo",
            "tiktoken_encodding": "cl100k_base",
            "fornecedora": "AZURE",
            "deployment_name": "test-deployment",
        }
    },
)
@patch("src.core.llm.model_factory.ModelFactory.get_model")
@patch("tiktoken.encoding_for_model")
@patch("tiktoken.get_encoding")
def test_llm_handler_init_keyerror(
    mock_get_encoding,
    mock_encoding_for_model,
    mock_get_model,
    mock_modelos,
    mock_decoded_token,
    mock_sse_handler,
):
    mock_encoding_for_model.side_effect = KeyError("Forçando KeyError")
    mock_get_encoding.return_value = "mock_fallback_encoding"
    mock_get_model.return_value = MagicMock()

    handler = LLMHandler(
        entraid_token=mock_decoded_token,
        model_name="test_model",
        verbose=False,
        temperature=0.5,
        stream=False,
        sse_handler=mock_sse_handler,
    )

    assert handler.encoding == "mock_fallback_encoding"
    assert handler.modelo == mock_modelos["test_model"]
    assert handler.sse_handler == mock_sse_handler
    assert handler.stream is False
    mock_get_encoding.assert_called_once_with("cl100k_base")


# Testes para o método _do_truncate_prompt
def test_do_truncate_prompt_success(mock_llm_prompt_handler):
    """Testa o método _do_truncate_prompt com sucesso."""

    # Configura o mock do tokenizer
    mock_llm_prompt_handler.tokenizer.truncar_prompt.return_value = "truncated_prompt"

    # Chama o método com valores válidos
    result = LLMHandler._do_truncate_prompt(
        mock_llm_prompt_handler,
        system_message="Valid system message",
        prompt="Valid prompt",
        permitir_truncamento=True,
    )

    # Verifica se o tokenizer foi chamado corretamente
    mock_llm_prompt_handler.tokenizer.truncar_prompt.assert_called_once_with(
        prompt="Valid prompt",
        msg_sistema="Valid system message",
        encoding="mock_encoding",
        max_tokens=100,
        min_espaco_tokens_resposta=50,
        llm_model=mock_llm_prompt_handler.modelo,
        top_documentos=0,
        use_truncation=True,
    )

    # Verifica o resultado retornado
    assert result == "truncated_prompt"


def test_do_truncate_prompt_no_truncation(mock_llm_prompt_handler):
    """Testa o método _do_truncate_prompt sem truncamento permitido."""

    # Configura o mock do tokenizer
    mock_llm_prompt_handler.tokenizer.truncar_prompt.return_value = (
        "non_truncated_prompt"
    )

    # Chama o método com truncamento desabilitado
    result = LLMHandler._do_truncate_prompt(
        mock_llm_prompt_handler,
        system_message="Another valid system message",
        prompt="Another valid prompt",
        permitir_truncamento=False,
    )

    # Verifica se o tokenizer foi chamado corretamente com use_truncation=False
    mock_llm_prompt_handler.tokenizer.truncar_prompt.assert_called_once_with(
        prompt="Another valid prompt",
        msg_sistema="Another valid system message",
        encoding="mock_encoding",
        max_tokens=100,
        min_espaco_tokens_resposta=50,
        llm_model=mock_llm_prompt_handler.modelo,
        top_documentos=0,
        use_truncation=False,
    )

    # Verifica o resultado retornado
    assert result == "non_truncated_prompt"


def test_do_truncate_prompt_invalid_system_message(mock_llm_prompt_handler):
    """Testa o método _do_truncate_prompt com system_message inválido."""

    with pytest.raises(BusinessException) as exc_info:
        LLMHandler._do_truncate_prompt(
            mock_llm_prompt_handler,
            system_message=123,  # Valor inválido (não é string)
            prompt="Valid prompt",
            permitir_truncamento=True,
        )

    # Verifica a exceção levantada
    assert (
        str(exc_info.value)
        == "[Erro 400] Mensagem de sistema necessita de ser uma string"
    )
    assert exc_info.value.code == BAD_REQUEST


def test_do_truncate_prompt_invalid_prompt(mock_llm_prompt_handler):
    """Testa o método _do_truncate_prompt com prompt inválido."""

    with pytest.raises(BusinessException) as exc_info:
        LLMHandler._do_truncate_prompt(
            mock_llm_prompt_handler,
            system_message="Valid system message",
            prompt=None,  # Valor inválido (não é string)
            permitir_truncamento=True,
        )

    # Verifica a exceção levantada
    assert (
        str(exc_info.value)
        == "[Erro 400] Mensagem do prompt necessita de ser uma string"
    )
    assert exc_info.value.code == BAD_REQUEST


# Testes para call_llm_response sem streaming


# Teste para get_sse_handle
def test_get_sse_handle(mock_llm_handler):
    """Testa o método get_sse_handle."""

    # Chama o método e verifica se retorna o handler correto
    sse_handler = LLMHandler.get_sse_handle(mock_llm_handler)

    assert sse_handler == mock_llm_handler.sse_handler


# Teste para build_msgs_sys_user_prompt
def test_build_msgs_sys_user_prompt():
    """Testa a função build_msgs_sys_user_prompt."""

    # Dados de entrada
    content_system = "Mensagem do sistema"
    content_human = "Mensagem do usuário"

    # Chama a função para construir as mensagens
    messages = build_msgs_sys_user_prompt(content_system, content_human)

    # Verifica se as mensagens foram criadas corretamente
    assert len(messages) == 2
    assert isinstance(messages[0], SystemMessage)
    assert messages[0].content == content_system
    assert isinstance(messages[1], HumanMessage)
    assert messages[1].content == content_human


@pytest.mark.asyncio
async def test_call_llm_structured_without_event_direct_response():
    """Testa o método call_llm_structured_without_event quando schema=None."""

    # Configura o mock para retornar um objeto com atributo content
    mock_response = MagicMock()
    mock_response.content = "resposta_estruturada"

    # Cria uma instância real de LLMHandler com mocks injetados
    handler = AsyncMock(spec=LLMHandler)
    handler.llm = AsyncMock()
    handler._add_prompt_to_callback = AsyncMock()
    handler.llm.ainvoke = AsyncMock(return_value=mock_response)
    handler.llm.with_structured_output = MagicMock()

    # Prepara as mensagens para o teste
    messages = [
        SystemMessage(content="mensagem_sistema"),
        HumanMessage(content="mensagem_usuario"),
    ]

    # Chama o método com schema=None (deve usar ainvoke diretamente)
    response = await LLMHandler.call_llm_structured_without_event(
        handler,
        messages=messages,
        schema=None,
    )

    # Verifica se o método _add_prompt_to_callback foi chamado corretamente
    handler._add_prompt_to_callback.assert_called_once_with(handler.llm, messages)

    # Verifica se o método ainvoke foi chamado corretamente
    handler.llm.ainvoke.assert_called_once_with(messages)

    # Verifica que with_structured_output NÃO foi chamado quando schema=None
    handler.llm.with_structured_output.assert_not_called()

    # Verifica a resposta retornada
    assert response == mock_response


@pytest.mark.asyncio
async def test_call_llm_structured_without_event_with_schema():
    """Testa o método call_llm_structured_without_event com um schema BaseModel fornecido."""

    # Define um schema BaseModel de exemplo
    class RespostaEstruturada(BaseModel):
        titulo: str
        descricao: str
        pontos: int

    # Configura o mock para retornar um objeto estruturado
    mock_structured_response = RespostaEstruturada(
        titulo="Título da Resposta",
        descricao="Descrição detalhada",
        pontos=5,
    )

    # Cria uma instância real de LLMHandler com mocks injetados
    handler = AsyncMock(spec=LLMHandler)
    handler.llm = AsyncMock()
    handler._add_prompt_to_callback = AsyncMock()

    # Mock do llm com_structured_output que retorna um objeto estruturado
    mock_with_structured = AsyncMock()
    mock_with_structured.ainvoke = AsyncMock(return_value=mock_structured_response)
    handler.llm.with_structured_output = MagicMock(return_value=mock_with_structured)

    # Prepara as mensagens para o teste
    messages = [
        SystemMessage(content="mensagem_sistema"),
        HumanMessage(content="mensagem_usuario"),
    ]

    # Chama o método com schema fornecido (deve usar with_structured_output)
    response = await LLMHandler.call_llm_structured_without_event(
        handler,
        messages=messages,
        schema=RespostaEstruturada,
    )

    # Verifica se o método _add_prompt_to_callback foi chamado corretamente
    handler._add_prompt_to_callback.assert_called_once_with(handler.llm, messages)

    # Verifica se with_structured_output foi chamado com o schema correto
    handler.llm.with_structured_output.assert_called_once_with(RespostaEstruturada)

    # Verifica se ainvoke foi chamado no objeto estruturado
    mock_with_structured.ainvoke.assert_called_once_with(messages)

    # Verifica a resposta retornada é a resposta estruturada
    assert response == mock_structured_response
    assert response.titulo == "Título da Resposta"
    assert response.descricao == "Descrição detalhada"
    assert response.pontos == 5


# ============================================================================
# Testes de structured output: _send_streaming, _send_full_response e Bedrock
# ============================================================================


class _FakeApiResponse(BaseModel):
    """Modelo falso que simula o ApiResponse gerado pelo structured output."""

    result: dict
    metadata: dict | None = None
    additional_kwargs: dict | None = None


@pytest.mark.asyncio
async def test_send_streaming_com_structured_output():
    """Quando output_schema é passado, _send_streaming deve:
    1) chamar with_structured_output no LLM
    2) acumular chunks BaseModel com 'result'
    3) enviar conteúdo ao SSE apenas após o stream terminar
    """

    # Monta o chunk de resposta estruturada
    fake_response = _FakeApiResponse(result={"titulo": "Teste"}, metadata=None)

    # Mock do LLM
    mock_llm = AsyncMock()

    async def mock_astream(messages):
        yield fake_response  # um único chunk estruturado

    mock_structured_llm = MagicMock()
    mock_structured_llm.astream = mock_astream
    mock_llm.with_structured_output = MagicMock(return_value=mock_structured_llm)
    mock_llm.model_name = "test-model"

    # Mock do SSE handler
    mock_sse = AsyncMock(spec=EventSseStreamHandler)
    mock_sse.send_chunk = AsyncMock()

    # Mock do output_parser
    mock_parser = AsyncMock()
    mock_parser.aparse = AsyncMock(side_effect=lambda x: x)

    schema = MagicMock()

    with patch.object(LLMHandler, "_add_prompt_to_callback", new_callable=AsyncMock):
        with patch.object(LLMHandler, "_ajust_trace"):
            with patch.object(
                LLMHandler,
                "send_used_chunks",
                new_callable=AsyncMock,
                return_value=None,
            ):
                with patch.object(
                    LLMHandler, "_send_chunk_events", new_callable=AsyncMock
                ) as mock_send_chunk:
                    with patch.object(
                        LLMHandler, "_send_websearch_metadata", new_callable=AsyncMock
                    ):
                        (
                            full_content,
                            reasoning,
                            trechos,
                            full_resp,
                        ) = await LLMHandler._send_streaming(
                            mock_sse,
                            mock_llm,
                            [SystemMessage(content="sys"), HumanMessage(content="usr")],
                            "test_node",
                            "processing",
                            mock_parser,
                            [],
                            output_schema=schema,
                        )

    # with_structured_output deve ter sido chamado com o schema
    mock_llm.with_structured_output.assert_called_once_with(
        schema, method="function_calling"
    )

    # O conteúdo final deve ser o JSON do modelo estruturado
    assert '"result"' in full_content
    assert '"titulo"' in full_content

    # _send_chunk_events deve ter sido chamado (envio pós-stream)
    mock_send_chunk.assert_called()


@pytest.mark.asyncio
async def test_send_full_response_com_structured_output():
    """Quando output_schema é passado, _send_full_response deve:
    1) chamar with_structured_output no LLM
    2) detectar resposta BaseModel com 'result' e serializar via model_dump_json
    """

    fake_response = _FakeApiResponse(
        result={"descricao": "Resposta completa"},
        metadata={"tokens": 50},
        additional_kwargs={
            "token_usage": {
                "prompt_tokens": 10,
                "response_tokens": 40,
                "total_tokens": 80,
                "completion_tokens": 40,
                "completion_tokens_details": {"reasoning_tokens": 30},
            }
        },
    )

    mock_llm = AsyncMock()
    mock_structured_llm = AsyncMock()
    mock_structured_llm.ainvoke = AsyncMock(return_value=fake_response)
    mock_llm.with_structured_output = MagicMock(return_value=mock_structured_llm)
    mock_llm.model_name = "test-model"

    mock_sse = AsyncMock(spec=EventSseStreamHandler)
    mock_parser = AsyncMock()

    schema = MagicMock()

    with patch.object(LLMHandler, "_add_prompt_to_callback", new_callable=AsyncMock):
        with patch.object(LLMHandler, "_ajust_trace"):
            with patch.object(
                LLMHandler,
                "send_used_chunks",
                new_callable=AsyncMock,
                return_value=None,
            ):
                with patch.object(
                    LLMHandler, "_send_chunk_events", new_callable=AsyncMock
                ):
                    with patch.object(
                        LLMHandler, "_send_websearch_metadata", new_callable=AsyncMock
                    ):
                        (
                            full_content,
                            reasoning,
                            trechos,
                            resp,
                        ) = await LLMHandler._send_full_response(
                            mock_sse,
                            mock_llm,
                            [SystemMessage(content="sys"), HumanMessage(content="usr")],
                            "test_node",
                            "processing",
                            mock_parser,
                            [],
                            output_schema=schema,
                        )

    # with_structured_output deve ter sido chamado
    mock_llm.with_structured_output.assert_called_once_with(
        schema, method="function_calling"
    )

    # O conteúdo deve conter o JSON serializado
    assert '"result"' in full_content
    assert '"descricao"' in full_content

    # A resposta bruta deve ser o objeto BaseModel
    assert resp == fake_response


@pytest.mark.asyncio
async def test_call_llm_structured_without_event_bedrock_com_thinking():
    """Verifica que quando o LLM é ChatBedrockConverse e tem 'thinking' nos fields,
    o campo é removido antes de chamar with_structured_output."""
    from langchain_aws import ChatBedrockConverse

    class SchemaExemplo(BaseModel):
        resposta: str

    mock_response = SchemaExemplo(resposta="ok")

    handler = AsyncMock(spec=LLMHandler)
    handler._add_prompt_to_callback = AsyncMock()

    # Cria um mock que simula ChatBedrockConverse
    mock_llm = MagicMock(spec=ChatBedrockConverse)
    mock_llm.additional_model_request_fields = {
        "thinking": {"type": "enabled", "budget_tokens": 5000},
        "other_field": "value",
    }

    # Mock da cópia do modelo sem thinking
    mock_llm_copy = MagicMock()
    mock_structured = AsyncMock()
    mock_structured.ainvoke = AsyncMock(return_value=mock_response)
    mock_llm_copy.with_structured_output = MagicMock(return_value=mock_structured)
    mock_llm.model_copy = MagicMock(return_value=mock_llm_copy)

    handler.llm = mock_llm

    messages = [
        SystemMessage(content="sistema"),
        HumanMessage(content="usuario"),
    ]

    response = await LLMHandler.call_llm_structured_without_event(
        handler,
        messages=messages,
        schema=SchemaExemplo,
    )

    # model_copy deve ter sido chamado removendo thinking
    mock_llm.model_copy.assert_called_once()
    call_kwargs = mock_llm.model_copy.call_args
    update_fields = call_kwargs.kwargs["update"]["additional_model_request_fields"]
    assert "thinking" not in update_fields
    assert "other_field" in update_fields

    # with_structured_output deve ser chamado na cópia
    mock_llm_copy.with_structured_output.assert_called_once_with(SchemaExemplo)

    assert response == mock_response


@pytest.mark.asyncio
async def test_call_llm_structured_without_event_bedrock_sem_thinking():
    """Quando ChatBedrockConverse NÃO tem 'thinking' nos fields,
    deve usar o LLM original sem model_copy."""
    from langchain_aws import ChatBedrockConverse

    class SchemaExemplo(BaseModel):
        resposta: str

    mock_response = SchemaExemplo(resposta="direto")

    handler = AsyncMock(spec=LLMHandler)
    handler._add_prompt_to_callback = AsyncMock()

    mock_llm = MagicMock(spec=ChatBedrockConverse)
    mock_llm.additional_model_request_fields = {"other_field": "value"}

    mock_structured = AsyncMock()
    mock_structured.ainvoke = AsyncMock(return_value=mock_response)
    mock_llm.with_structured_output = MagicMock(return_value=mock_structured)

    handler.llm = mock_llm

    messages = [
        SystemMessage(content="sistema"),
        HumanMessage(content="usuario"),
    ]

    response = await LLMHandler.call_llm_structured_without_event(
        handler,
        messages=messages,
        schema=SchemaExemplo,
    )

    # model_copy NÃO deve ter sido chamado
    mock_llm.model_copy.assert_not_called()

    # with_structured_output deve ser chamado no LLM original
    mock_llm.with_structured_output.assert_called_once_with(SchemaExemplo)

    assert response == mock_response
