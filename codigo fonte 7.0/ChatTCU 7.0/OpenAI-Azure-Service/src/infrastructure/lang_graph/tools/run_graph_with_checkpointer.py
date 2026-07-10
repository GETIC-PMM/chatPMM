from http.client import INTERNAL_SERVER_ERROR
from typing import Optional

from src.core.agents.tce.utils.process_utils import (
    handle_checkpoint,
    process_no_checkpoint,
)
from src.exceptions import BusinessException
from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkResponseDTO,
    ChunkResponseTypeEnum,
    ChunkStatusTypeEnum,
)
from src.infrastructure.lang_graph.utils import langgraph_utils as lgraph_utils
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors


async def run_graph_with_checkpointer(
    checkpointer,
    workflow,
    initial_state,
    nodes,
    vote_request,
    sse_handler: Optional[EventSseStreamHandler] = None,
):
    try:
        config, checkpoint_from_db = await lgraph_utils.get_checkpoint_and_config(
            vote_request, checkpointer
        )
        if vote_request.tipo_geracao in ["TCE", "AC", "CC"]:
            interrupt_nodes = [
                "persists_process_parts",
                "generate_history",
                "generate_vote_tce",
            ]
        else:
            interrupt_nodes = ["fetch_process_parts"]
        graph = workflow.compile(
            checkpointer=checkpointer, interrupt_after=interrupt_nodes
        )

        if checkpoint_from_db is None:
            await process_no_checkpoint(graph, initial_state, config)
        else:
            await handle_checkpoint(graph, checkpoint_from_db, nodes)

    except BusinessException as be:
        Bcolors.print_bold_red(f"BusinessException occurred: {be}")
        chunk_bussines_exception = ChunkResponseDTO(
            type_msg=ChunkResponseTypeEnum.MESSAGE.value,
            status_node=ChunkStatusTypeEnum.ERROR.value,
            node_name="vote_execution",
            content=be.message,
        )
        if sse_handler:
            await sse_handler.send_event(chunk_bussines_exception)
    except Exception as e:
        import traceback

        traceback.print_exc()
        raise BusinessException(
            f"Erro ao processamento grafo {e}", INTERNAL_SERVER_ERROR
        )
    finally:
        Bcolors.print_bold_green("FIM DO PROCESSO VOTO")
        if sse_handler:
            await sse_handler.send_stop_stream()
