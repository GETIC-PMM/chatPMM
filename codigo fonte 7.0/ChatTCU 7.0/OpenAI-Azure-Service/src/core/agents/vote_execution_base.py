import asyncio
import logging
from dataclasses import dataclass
from typing import Callable, Optional

from src.core.agents.tce.nodes.agent_final_message import AgentFinalMessage
from src.core.agents.tce.nodes.error_node import ErrorNode
from src.core.agents.tce.nodes.fetch_etcu_content_node import (
    FetchContentFromETCUToolNode,
)
from src.core.agents.tce.nodes.generate_history_node import GenerateHistoryHILNode
from src.core.agents.tce.nodes.generate_tce_vote_node import GenerateVoteTCENode
from src.core.agents.tce.nodes.manage_chat_status_node import ManageChatStatusNode
from src.core.agents.tce.nodes.new_interaction import NovaInteracao
from src.core.agents.tce.nodes.new_vote_interaction_node import NovaInteracaoVoto
from src.core.agents.tce.nodes.persist_human_message import PersistHumanMessageNode
from src.core.agents.tce.nodes.persist_process_pieces_node import (
    PersistProcessPartsNode,
)
from src.core.agents.tce.nodes.send_pieces_sse_node import SendProcessPartsSseNode
from src.core.agents.tce.nodes.validate_human_process_piece_selector import (
    ValidateHumanProcessPieceSelector,
)
from src.core.agents.tce.nodes.validate_process_node import ValidateProcessNode
from src.infrastructure.env import DB_NAME_LANGGRAPH_CHECKPOINT, get_modelo_padrao
from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkResponseDTO,
    ChunkResponseTypeEnum,
    ChunkStatusTypeEnum,
)
from src.infrastructure.lang_graph.dto.vote_request import VoteRequestDTO
from src.infrastructure.lang_graph.nodes.vote.avail_feedback_doc_node import (
    AvailFeedbackDocsNode,
)
from src.infrastructure.lang_graph.service.vote_elastic_service import (
    VoteElasticService,
)
from src.infrastructure.lang_graph.state.vote_states import UtilState
from src.infrastructure.lang_graph.tools.mongo_db_checkpointer_manager import (
    MongoDBCheckpointManager,
)
from src.infrastructure.lang_graph.tools.run_graph_with_checkpointer import (
    run_graph_with_checkpointer,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import (
    EventSseStreamHandler,
    LLMHandler,
)
from src.infrastructure.security_tokens import DecodedToken, configs
from src.messaging.chatstop import ChatStop

logger = logging.getLogger(__name__)
chat_stop = ChatStop()


@dataclass
class VoteAgentConfig:
    workflow_builder: Callable
    checkpoint_collection: str
    write_collection: str


async def execute_generic_vote_process(
    config: VoteAgentConfig,
    vote_request: VoteRequestDTO,
    token: DecodedToken,
    app_origem: str,
    client_app_header: str,
    chat_id: Optional[str] = None,
    sse_handler: EventSseStreamHandler = None,
):
    try:
        llm_handler_gpt4o = LLMHandler(
            entraid_token=token,
            model_name=get_modelo_padrao(token),
            verbose=False,
            temperature=0,
            stream=False,
            sse_handler=sse_handler,
        )

        vote_elastic = VoteElasticService()
        nodes = {
            "validate_process": ValidateProcessNode(sse_handler=sse_handler),
            "manage_chat_status": ManageChatStatusNode(vote_elastic),
            "avail_feedback_docs": AvailFeedbackDocsNode(vote_request.prompt_usuario),
            "send_parts_sse_node": SendProcessPartsSseNode(sse_handler=sse_handler),
            "persists_process_parts": PersistProcessPartsNode(sse_handler=sse_handler),
            "validate_human_return": ValidateHumanProcessPieceSelector(
                llm_handler=llm_handler_gpt4o
            ),
            "fetch_content_etcu_node": FetchContentFromETCUToolNode(
                llm_handler=llm_handler_gpt4o
            ),
            "generate_history": GenerateHistoryHILNode(llm_handler=llm_handler_gpt4o),
            "persist_human_message": PersistHumanMessageNode(
                vote_elastic, user_prompt=vote_request.prompt_usuario
            ),
            "nova_interacao": NovaInteracao(
                llm_handler=llm_handler_gpt4o, user_prompt=vote_request.prompt_usuario
            ),
            "generate_vote_tce_node": GenerateVoteTCENode(
                llm_handler=llm_handler_gpt4o
            ),
            "nova_interacao_voto": NovaInteracaoVoto(
                llm_handler=llm_handler_gpt4o, user_prompt=vote_request.prompt_usuario
            ),
            "final_message": AgentFinalMessage(llm_handler=llm_handler_gpt4o),
            "error": ErrorNode(),
        }

        workflow = config.workflow_builder(**nodes)

        initial_state = UtilState.create_initial_state_sumarizer(
            vote_request, token, app_origem, client_app_header, chat_id
        )

        checkpoint_manager = MongoDBCheckpointManager(
            conn_string=configs.AZURE_COSMOS_CONNECT_STR.get_secret_value(),
            checkpoint_collection_name=config.checkpoint_collection,
            writes_collection_name=config.write_collection,
            db_name=DB_NAME_LANGGRAPH_CHECKPOINT,
        )

        async def process_with_checkpointer(checkpointer):
            await run_graph_with_checkpointer(
                checkpointer,
                workflow,
                initial_state,
                nodes["error"],
                vote_request,
                sse_handler,
            )

        task_run_grafo = asyncio.create_task(
            checkpoint_manager.run_with_checkpointer(process_with_checkpointer)
        )
        await chat_stop.registra_task(
            vote_request.correlacao_chamada_id, task_run_grafo
        )
        await task_run_grafo

    except asyncio.CancelledError as ce:
        logger.warning(f"Voto consolidado cancelado pelo usuário: {ce}")
        chunk_cancel = ChunkResponseDTO(
            type_msg=ChunkResponseTypeEnum.STEPS,
            status_node=ChunkStatusTypeEnum.CANCELLED,
            node_name="vote_execution",
            content="Voto cancelado pelo usuário.",
        )
        await sse_handler.send_event(chunk_cancel)
        await sse_handler.send_stop_stream()

    except Exception as e:
        logger.error(f"Error occurred while processing vote: {e}")
        raise e
