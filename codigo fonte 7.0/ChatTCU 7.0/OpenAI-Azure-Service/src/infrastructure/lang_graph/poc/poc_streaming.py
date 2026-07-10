import asyncio

from fastapi.responses import StreamingResponse

from src.infrastructure.lang_graph.utils import llm_streams_utils
from src.infrastructure.lang_graph.utils.llm_streams_utils import (
    EventSseStreamHandler,
    LLMHandler,
)


async def do_this(token: str, sse_handle: EventSseStreamHandler) -> StreamingResponse:
    """Teste de streaming com LLM."""

    llm_handler = LLMHandler(
        entraid_token=token, model_name="GPT-4o", sse_handler=sse_handle
    )

    messages_1 = llm_streams_utils.build_msgs_sys_user_prompt(
        content_system="Você é o Forrest Gump! Responda sempre em duas linhas no máximo.",
        content_human="Você já correu alguma vez?",
    )

    messages_2 = llm_streams_utils.build_msgs_sys_user_prompt(
        content_system="Você é o Batman. Responda em no máximo duas linhas.",
        content_human="O que você acha dos poderes do Superman?",
    )

    task1 = asyncio.create_task(
        llm_handler.call_llm_response(
            messages_1,
            node="nó-teste",
            status_node="teste-status",
            sse_handle=sse_handle,
        )
    )

    task2 = asyncio.create_task(
        llm_handler.call_llm_response(
            messages_2,
            node="nó-teste-02",
            status_node="teste-status-02",
            sse_handle=sse_handle,
        )
    )

    # lança no sequencial...
    # await task1
    # await task2

    # lança no "paralelo"...
    await asyncio.gather(task1, task2)

    await sse_handle.send_stop_stream()
