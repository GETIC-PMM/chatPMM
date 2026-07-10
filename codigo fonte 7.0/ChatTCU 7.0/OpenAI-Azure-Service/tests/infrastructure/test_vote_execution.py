from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.exceptions import BusinessException
from src.infrastructure.env import MODELO_PADRAO
from src.infrastructure.lang_graph.dto.vote_request import VoteRequestDTO
from src.infrastructure.lang_graph.execution.vote_execution import do_vote_process
from src.infrastructure.lang_graph.nodes.vote.static_vote_node import StaticVoteNodes
from src.infrastructure.lang_graph.utils.llm_streams_utils import (
    EventSseStreamHandler,
    LLMHandler,
)
from src.infrastructure.roles import COMUM


class AsyncIterator:
    """Auxiliar para criar iterador assíncrono para mocks"""

    def __init__(self, items):
        self.items = items

    def __aiter__(self):
        return self

    async def __anext__(self):
        if not self.items:
            raise StopAsyncIteration
        return self.items.pop(0)


#


@pytest.mark.asyncio
async def test_do_vote_process_tipo_geracao_voto():
    # Arrange
    vote_request = MagicMock(spec=VoteRequestDTO)
    vote_request.tipo_geracao = "VOTO"
    vote_request.parametro_modelo_llm = MODELO_PADRAO
    vote_request.stream = True
    vote_request.prompt_usuario = "prompt teste"
    vote_request.thread_id_checkpoint = None
    vote_request.correlacao_chamada_id = "correlacao_id_teste"

    token = MagicMock()
    token.siga_roles = [COMUM]
    app_origem = "app_origem_teste"
    client_app_header = "client_app_teste"
    chat_id = None

    sse_handler = None

    mock_nodes = MagicMock(spec=StaticVoteNodes)
    mock_nodes.failure.__name__ = "failure"

    mock_llm_handler = MagicMock(spec=LLMHandler)
    mock_fetch_node = MagicMock()
    mock_avail_node = MagicMock()
    mock_check_node = MagicMock()
    mock_generate_node = MagicMock()

    mock_workflow = MagicMock()
    mock_graph = MagicMock()
    mock_stream_items = [MagicMock()]
    mock_graph.astream = MagicMock(return_value=AsyncIterator(mock_stream_items))
    mock_workflow.compile.return_value = mock_graph

    mock_checkpoint_manager = AsyncMock()
    mock_checkpoint_manager.__aenter__.return_value = mock_checkpoint_manager
    mock_checkpoint_manager.__aexit__.return_value = None

    with (
        patch(
            "src.infrastructure.lang_graph.execution.vote_execution.StaticVoteNodes",
            return_value=mock_nodes,
        ),
        patch(
            "src.infrastructure.lang_graph.execution.vote_execution.LLMHandler",
            side_effect=[mock_llm_handler, mock_llm_handler],
        ),
        patch(
            "src.infrastructure.lang_graph.execution.vote_execution.FetchProcessPartsNode",
            return_value=mock_fetch_node,
        ),
        patch(
            "src.infrastructure.lang_graph.execution.vote_execution.AvailFeedbackDocsNode",
            return_value=mock_avail_node,
        ),
        patch(
            "src.infrastructure.lang_graph.execution.vote_execution.CheckAnswerHumanDocsNode",
            return_value=mock_check_node,
        ),
        patch(
            "src.infrastructure.lang_graph.execution.vote_execution.GenerateVoteNode",
            return_value=mock_generate_node,
        ),
        patch(
            "src.infrastructure.lang_graph.execution.vote_execution.workflows.build_workflow_vote",
            return_value=mock_workflow,
        ),
        patch(
            "src.infrastructure.lang_graph.execution.vote_execution.UtilState.create_initial_state_sumarizer"
        ),
        patch(
            "src.infrastructure.lang_graph.execution.vote_execution.MongoDBCheckpointManager",
            return_value=mock_checkpoint_manager,
        ),
        patch(
            "src.infrastructure.lang_graph.execution.vote_execution.run_graph_with_checkpointer",
            new_callable=AsyncMock,
        ),
        patch("src.core.llm.model_factory.vertexai", new=MagicMock()),
        patch(
            "src.core.llm.model_factory.ModelFactory._VertexAIModelCreator.authenticate_vertex_ai",
            return_value=True,
        ),
        patch(
            "src.core.llm.model_factory.ModelFactory.get_model",
            return_value=MagicMock(),
        ),
    ):
        # Act
        await do_vote_process(
            vote_request, token, app_origem, client_app_header, chat_id, sse_handler
        )

        # Assert
        mock_workflow.compile.assert_not_called()
        mock_checkpoint_manager.run_with_checkpointer.assert_awaited_once()


@pytest.mark.asyncio
async def test_do_vote_process_checkpoint_exception():
    # Arrange
    vote_request = MagicMock(spec=VoteRequestDTO)
    vote_request.tipo_geracao = "VOTO"
    vote_request.parametro_modelo_llm = MODELO_PADRAO
    vote_request.stream = False
    vote_request.prompt_usuario = "prompt teste"
    vote_request.thread_id_checkpoint = "existing_thread_id"
    vote_request.correlacao_chamada_id = "correlacao_id_teste"

    token = MagicMock()
    token.siga_roles = [COMUM]
    app_origem = "app_origem_teste"
    client_app_header = "client_app_teste"
    chat_id = None

    sse_handler = AsyncMock(spec=EventSseStreamHandler)
    sse_handler.send_event = AsyncMock()
    sse_handler.send_stop_stream = AsyncMock()

    mock_nodes = MagicMock(spec=StaticVoteNodes)
    mock_nodes.failure.__name__ = "failure"

    mock_llm_handler = MagicMock(spec=LLMHandler)
    mock_fetch_node = MagicMock()
    mock_avail_node = MagicMock()
    mock_check_node = MagicMock()
    mock_generate_node = MagicMock()

    mock_workflow = MagicMock()
    mock_graph = MagicMock()
    mock_stream_items = [MagicMock()]
    mock_graph.astream = MagicMock(return_value=AsyncIterator(mock_stream_items))
    mock_workflow.compile.return_value = mock_graph

    mock_checkpoint_manager = AsyncMock()
    mock_checkpoint_manager.__aenter__.return_value = mock_checkpoint_manager
    mock_checkpoint_manager.__aexit__.return_value = None
    mock_checkpoint_manager.run_with_checkpointer.side_effect = BusinessException(
        "Erro de teste"
    )

    with (
        patch(
            "src.infrastructure.lang_graph.execution.vote_execution.StaticVoteNodes",
            return_value=mock_nodes,
        ),
        patch(
            "src.infrastructure.lang_graph.execution.vote_execution.LLMHandler",
            side_effect=[mock_llm_handler, mock_llm_handler],
        ),
        patch(
            "src.infrastructure.lang_graph.execution.vote_execution.FetchProcessPartsNode",
            return_value=mock_fetch_node,
        ),
        patch(
            "src.infrastructure.lang_graph.execution.vote_execution.AvailFeedbackDocsNode",
            return_value=mock_avail_node,
        ),
        patch(
            "src.infrastructure.lang_graph.execution.vote_execution.CheckAnswerHumanDocsNode",
            return_value=mock_check_node,
        ),
        patch(
            "src.infrastructure.lang_graph.execution.vote_execution.GenerateVoteNode",
            return_value=mock_generate_node,
        ),
        patch(
            "src.infrastructure.lang_graph.execution.vote_execution.workflows.build_workflow_vote",
            return_value=mock_workflow,
        ),
        patch(
            "src.infrastructure.lang_graph.execution.vote_execution.UtilState.create_initial_state_sumarizer"
        ),
        patch(
            "src.infrastructure.lang_graph.execution.vote_execution.MongoDBCheckpointManager",
            return_value=mock_checkpoint_manager,
        ),
        patch("src.core.llm.model_factory.vertexai", new=MagicMock()),
        patch(
            "src.core.llm.model_factory.ModelFactory._VertexAIModelCreator.authenticate_vertex_ai",
            return_value=True,
        ),
        patch(
            "src.core.llm.model_factory.ModelFactory.get_model",
            return_value=MagicMock(),
        ),
    ):
        # Act & Assert
        with pytest.raises(BusinessException):
            await do_vote_process(
                vote_request, token, app_origem, client_app_header, chat_id, sse_handler
            )
        mock_checkpoint_manager.run_with_checkpointer.assert_awaited_once()
