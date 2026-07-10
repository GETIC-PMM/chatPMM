from http.client import INTERNAL_SERVER_ERROR
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.exceptions import BusinessException
from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkResponseTypeEnum,
    ChunkStatusTypeEnum,
)
from src.infrastructure.lang_graph.tools.run_graph_with_checkpointer import (
    run_graph_with_checkpointer,
)


@pytest.mark.asyncio
async def test_run_graph_without_checkpoint_runs_from_start():
    vote_request = MagicMock()
    vote_request.tipo_geracao = "VOTO"
    workflow = MagicMock()
    graph = MagicMock()
    workflow.compile.return_value = graph
    checkpointer = MagicMock()
    initial_state = {"state": "initial"}
    nodes = MagicMock()
    sse_handler = AsyncMock()
    sse_handler.send_event = AsyncMock()
    sse_handler.send_stop_stream = AsyncMock()
    config = {"config": "value"}

    with (
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.lgraph_utils.get_checkpoint_and_config",
            AsyncMock(return_value=(config, None)),
        ),
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.process_no_checkpoint",
            AsyncMock(),
        ) as process_no_checkpoint_mock,
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.handle_checkpoint",
            AsyncMock(),
        ) as handle_checkpoint_mock,
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.Bcolors.print_bold_green"
        ),
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.Bcolors.print_bold_red"
        ),
    ):
        await run_graph_with_checkpointer(
            checkpointer,
            workflow,
            initial_state,
            nodes,
            vote_request,
            sse_handler,
        )

    workflow.compile.assert_called_once_with(
        checkpointer=checkpointer, interrupt_after=["fetch_process_parts"]
    )
    process_no_checkpoint_mock.assert_awaited_once_with(graph, initial_state, config)
    handle_checkpoint_mock.assert_not_awaited()
    sse_handler.send_event.assert_not_awaited()
    sse_handler.send_stop_stream.assert_awaited_once()


@pytest.mark.asyncio
async def test_run_graph_with_checkpoint_resumes_from_checkpoint():
    vote_request = MagicMock()
    vote_request.tipo_geracao = "TCE"
    workflow = MagicMock()
    graph = MagicMock()
    workflow.compile.return_value = graph
    checkpointer = MagicMock()
    initial_state = {"state": "initial"}
    nodes = MagicMock()
    checkpoint_from_db = MagicMock()
    sse_handler = AsyncMock()
    sse_handler.send_event = AsyncMock()
    sse_handler.send_stop_stream = AsyncMock()
    config = {"config": "value"}

    with (
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.lgraph_utils.get_checkpoint_and_config",
            AsyncMock(return_value=(config, checkpoint_from_db)),
        ),
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.process_no_checkpoint",
            AsyncMock(),
        ) as process_no_checkpoint_mock,
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.handle_checkpoint",
            AsyncMock(),
        ) as handle_checkpoint_mock,
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.Bcolors.print_bold_green"
        ),
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.Bcolors.print_bold_red"
        ),
    ):
        await run_graph_with_checkpointer(
            checkpointer,
            workflow,
            initial_state,
            nodes,
            vote_request,
            sse_handler,
        )

    workflow.compile.assert_called_once_with(
        checkpointer=checkpointer,
        interrupt_after=[
            "persists_process_parts",
            "generate_history",
            "generate_vote_tce",
        ],
    )
    handle_checkpoint_mock.assert_awaited_once_with(graph, checkpoint_from_db, nodes)
    process_no_checkpoint_mock.assert_not_awaited()
    sse_handler.send_event.assert_not_awaited()
    sse_handler.send_stop_stream.assert_awaited_once()


@pytest.mark.asyncio
async def test_run_graph_business_exception_sends_chunk_and_stops_stream():
    vote_request = MagicMock()
    vote_request.tipo_geracao = "VOTO"
    workflow = MagicMock()
    graph = MagicMock()
    workflow.compile.return_value = graph
    checkpointer = MagicMock()
    initial_state = {"state": "initial"}
    nodes = MagicMock()
    sse_handler = AsyncMock()
    sse_handler.send_event = AsyncMock()
    sse_handler.send_stop_stream = AsyncMock()
    config = {"config": "value"}
    business_error = BusinessException("erro de negócio", 422)

    with (
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.lgraph_utils.get_checkpoint_and_config",
            AsyncMock(return_value=(config, None)),
        ),
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.process_no_checkpoint",
            AsyncMock(side_effect=business_error),
        ),
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.handle_checkpoint",
            AsyncMock(),
        ),
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.Bcolors.print_bold_green"
        ),
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.Bcolors.print_bold_red"
        ),
    ):
        await run_graph_with_checkpointer(
            checkpointer,
            workflow,
            initial_state,
            nodes,
            vote_request,
            sse_handler,
        )

    sent_chunk = sse_handler.send_event.await_args.args[0]
    assert sent_chunk.type_msg == ChunkResponseTypeEnum.MESSAGE.value
    assert sent_chunk.status_node == ChunkStatusTypeEnum.ERROR.value
    assert sent_chunk.node_name == "vote_execution"
    assert sent_chunk.content == business_error.message
    sse_handler.send_stop_stream.assert_awaited_once()


@pytest.mark.asyncio
async def test_run_graph_generic_exception_rewraps_and_stops_stream():
    vote_request = MagicMock()
    vote_request.tipo_geracao = "VOTO"
    workflow = MagicMock()
    graph = MagicMock()
    workflow.compile.return_value = graph
    checkpointer = MagicMock()
    initial_state = {"state": "initial"}
    nodes = MagicMock()
    sse_handler = AsyncMock()
    sse_handler.send_event = AsyncMock()
    sse_handler.send_stop_stream = AsyncMock()
    config = {"config": "value"}

    with (
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.lgraph_utils.get_checkpoint_and_config",
            AsyncMock(return_value=(config, None)),
        ),
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.process_no_checkpoint",
            AsyncMock(side_effect=ValueError("falha inesperada")),
        ),
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.handle_checkpoint",
            AsyncMock(),
        ),
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.Bcolors.print_bold_green"
        ),
        patch(
            "src.infrastructure.lang_graph.tools.run_graph_with_checkpointer.Bcolors.print_bold_red"
        ),
    ):
        with pytest.raises(BusinessException) as excinfo:
            await run_graph_with_checkpointer(
                checkpointer,
                workflow,
                initial_state,
                nodes,
                vote_request,
                sse_handler,
            )

    assert "Erro ao processamento grafo" in str(excinfo.value)
    assert excinfo.value.code == INTERNAL_SERVER_ERROR
    sse_handler.send_stop_stream.assert_awaited_once()
