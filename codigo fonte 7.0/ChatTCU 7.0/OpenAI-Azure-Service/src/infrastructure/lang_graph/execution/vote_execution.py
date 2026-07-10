import asyncio
from typing import Optional

from src.infrastructure.env import (
    COLLECTION_NAME_LANGGRAPH_VOTE_CHECKPOINT_WRITE_IO,
    COLLECTION_NAME_LANGGRAPH_VOTE_CHECKPOINTS,
    DB_NAME_LANGGRAPH_CHECKPOINT,
    MODELOS,
    get_modelo_padrao,
)
from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkResponseDTO,
    ChunkResponseTypeEnum,
    ChunkStatusTypeEnum,
)
from src.infrastructure.lang_graph.dto.vote_request import VoteRequestDTO
from src.infrastructure.lang_graph.nodes.vote.avail_feedback_doc_node import (
    AvailFeedbackDocsNode,
)
from src.infrastructure.lang_graph.nodes.vote.check_answer_human_docs_node import (
    CheckAnswerHumanDocsNode,
)
from src.infrastructure.lang_graph.nodes.vote.fetch_processe_parts_node import (
    FetchProcessPartsNode,
)
from src.infrastructure.lang_graph.nodes.vote.generate_vote_node import GenerateVoteNode
from src.infrastructure.lang_graph.nodes.vote.static_vote_node import StaticVoteNodes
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
from src.infrastructure.lang_graph.workflow import vote_work_flow as workflows
from src.infrastructure.security_tokens import (
    DecodedToken,
    configs,
)
from src.messaging.chatstop import ChatStop
from src.util.modelos_validation import ModelosValidation

chat_stop = ChatStop()


async def do_vote_process(
    vote_request: VoteRequestDTO,
    token: DecodedToken,
    app_origem: str,
    client_app_header: str,
    chat_id: Optional[str] = None,
    sse_handler: EventSseStreamHandler = None,
):
    """Trabalha o grafo de execução do processo de votação."""
    try:
        nodes = StaticVoteNodes()
        llm_handler_gpt4o = LLMHandler(
            entraid_token=token,
            model_name=get_modelo_padrao(token),
            verbose=False,
            temperature=0,
            stream=False,
            sse_handler=sse_handler,
        )

        ModelosValidation(token, MODELOS).validar_disponibilidade_modelo(
            vote_request.parametro_modelo_llm
        )

        llm_handler_vote_generate = LLMHandler(
            entraid_token=token,
            model_name=vote_request.parametro_modelo_llm,
            verbose=False,
            stream=vote_request.stream,
            sse_handler=sse_handler,
        )

        # await TempestividadeService().processar_tempestividade(
        #     "60995185",
        #     "71365884",
        #     "71292819",
        #     token.login,
        #     llm_handler_gpt4o,
        # )
        fetch_pecas_entry = FetchProcessPartsNode(sse_handler=sse_handler)
        avail_feedback_docs = AvailFeedbackDocsNode(vote_request.prompt_usuario)
        check_answer_human_docs = CheckAnswerHumanDocsNode(
            llm_handler=llm_handler_gpt4o
        )
        generate_vote_note = GenerateVoteNode(llm_handler=llm_handler_vote_generate)

        workflow = workflows.build_workflow_vote(
            nodes,
            avail_feedback_docs,
            fetch_pecas_entry,
            check_answer_human_docs,
            generate_vote_note,
        )

        initial_state = UtilState.create_initial_state_sumarizer(
            vote_request, token, app_origem, client_app_header, chat_id
        )

        checkpoint_manager = MongoDBCheckpointManager(
            conn_string=configs.AZURE_COSMOS_CONNECT_STR.get_secret_value(),
            checkpoint_collection_name=COLLECTION_NAME_LANGGRAPH_VOTE_CHECKPOINTS,
            writes_collection_name=COLLECTION_NAME_LANGGRAPH_VOTE_CHECKPOINT_WRITE_IO,
            db_name=DB_NAME_LANGGRAPH_CHECKPOINT,
        )

        async def process_with_checkpointer(checkpointer):
            await run_graph_with_checkpointer(
                checkpointer,
                workflow,
                initial_state,
                nodes,
                vote_request,
                sse_handler,
            )

        task_run_grafo = asyncio.create_task(
            checkpoint_manager.run_with_checkpointer(process_with_checkpointer),
            name="RUN_GRAPH_VOTE_LEGACY_TASK",
        )
        await chat_stop.registra_task(
            vote_request.correlacao_chamada_id, task_run_grafo
        )
        await task_run_grafo

    except asyncio.CancelledError as e:
        chunk_cancel = ChunkResponseDTO(
            type_msg=ChunkResponseTypeEnum.STEPS,
            status_node=ChunkStatusTypeEnum.CANCELLED,
            node_name="vote_chat_endpoint",
            content="Voto cancelado pelo usuário.",
        )
        await sse_handler.send_event(chunk_cancel)
        await sse_handler.send_stop_stream()
    except Exception as e:
        raise e
