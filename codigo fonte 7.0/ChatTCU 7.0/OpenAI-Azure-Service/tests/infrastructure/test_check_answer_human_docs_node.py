from http.client import INTERNAL_SERVER_ERROR
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.exceptions import BusinessException
from src.infrastructure.lang_graph.dto.vote_request import VoteRequestDTO
from src.infrastructure.lang_graph.nodes.vote.check_answer_human_docs_node import (
    CheckAnswerHumanDocsNode,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import LLMHandler


@pytest.fixture
def mock_llm_handler():
    """Fixture para criar um mock do LLMHandler."""
    mock_handler = MagicMock(spec=LLMHandler)
    mock_sse = MagicMock()
    mock_sse.send_start_step = AsyncMock()
    mock_sse.send_business_error = AsyncMock()
    mock_handler.get_sse_handle.return_value = mock_sse
    return mock_handler


@pytest.fixture
def state_with_pecas():
    """Fixture para criar um estado com peças selecionadas."""
    return {
        "pecas_selected": [MagicMock(), MagicMock()],
        "vote_request": VoteRequestDTO(
            stream=True,
            prompt_usuario="Prompt do usuário",
            prompt_sistema="Prompt do sistema",
            parametro_modelo_llm='{"temperatura": 0.7}',
            correlacao_chamada_id="correlacao_123",
            thread_id_checkpoint="thread_123",
            checkpoint_id="checkpoint_123",
        ),
    }


@pytest.fixture
def state_without_pecas():
    """Fixture para criar um estado sem peças selecionadas."""
    return {
        "pecas_selected": [],
        "vote_request": VoteRequestDTO(
            stream=True,
            prompt_usuario="Prompt do usuário",
            prompt_sistema="Prompt do sistema",
            parametro_modelo_llm='{"temperatura": 0.7}',
            correlacao_chamada_id="correlacao_123",
            thread_id_checkpoint="thread_123",
            checkpoint_id="checkpoint_123",
        ),
    }


@pytest.fixture
def state_with_none_pecas():
    """Fixture para criar um estado com pecas_selected como None."""
    return {
        "pecas_selected": None,
        "vote_request": VoteRequestDTO(
            stream=True,
            prompt_usuario="Prompt do usuário",
            prompt_sistema="Prompt do sistema",
            parametro_modelo_llm='{"temperatura": 0.7}',
            correlacao_chamada_id="correlacao_123",
            thread_id_checkpoint="thread_123",
            checkpoint_id="checkpoint_123",
        ),
    }


@pytest.mark.asyncio
@patch(
    "src.infrastructure.lang_graph.nodes.vote.check_answer_human_docs_node.Bcolors.print_bold_red"
)
async def test_check_answer_human_docs_with_pecas(
    mock_print_red, mock_llm_handler, state_with_pecas
):
    """Testa o método __call__ quando há peças selecionadas."""
    # Configuração
    node = CheckAnswerHumanDocsNode(mock_llm_handler)

    # Execução
    result = await node(state_with_pecas)

    # Verificações
    assert result == "fetch_content_parts"
    mock_print_red.assert_called_once_with(
        "==========check_answer_human_docs=========="
    )
    mock_llm_handler.get_sse_handle().send_start_step.assert_called_once()
    mock_llm_handler.get_sse_handle().send_business_error.assert_not_called()


@pytest.mark.asyncio
@patch(
    "src.infrastructure.lang_graph.nodes.vote.check_answer_human_docs_node.Bcolors.print_bold_red"
)
async def test_check_answer_human_docs_without_pecas(
    mock_print_red, mock_llm_handler, state_without_pecas
):
    """Testa o método __call__ quando não há peças selecionadas."""
    # Configuração
    node = CheckAnswerHumanDocsNode(mock_llm_handler)

    # Execução
    result = await node(state_without_pecas)

    # Verificações
    assert result == "failure"
    mock_print_red.assert_called_once_with(
        "==========check_answer_human_docs=========="
    )
    mock_llm_handler.get_sse_handle().send_start_step.assert_called_once()
    mock_llm_handler.get_sse_handle().send_business_error.assert_called_once()


@pytest.mark.asyncio
@patch(
    "src.infrastructure.lang_graph.nodes.vote.check_answer_human_docs_node.Bcolors.print_bold_red"
)
async def test_check_answer_human_docs_with_none_pecas(
    mock_print_red, mock_llm_handler, state_with_none_pecas
):
    """Testa o método __call__ quando pecas_selected é None."""
    # Configuração
    node = CheckAnswerHumanDocsNode(mock_llm_handler)

    # Execução
    result = await node(state_with_none_pecas)

    # Verificações
    assert result == "failure"
    mock_print_red.assert_called_once_with(
        "==========check_answer_human_docs=========="
    )
    mock_llm_handler.get_sse_handle().send_start_step.assert_called_once()
    mock_llm_handler.get_sse_handle().send_business_error.assert_called_once()


@pytest.mark.asyncio
@patch(
    "src.infrastructure.lang_graph.nodes.vote.check_answer_human_docs_node.Bcolors.print_bold_red"
)
@patch(
    "src.infrastructure.lang_graph.nodes.vote.check_answer_human_docs_node.logger.error"
)
@patch(
    "src.infrastructure.lang_graph.nodes.vote.check_answer_human_docs_node.traceback.print_exc"
)
async def test_check_answer_human_docs_exception(
    mock_print_exc, mock_logger, mock_print_red, mock_llm_handler, state_with_pecas
):
    """Testa o método __call__ quando ocorre uma exceção."""
    # Configuração
    node = CheckAnswerHumanDocsNode(mock_llm_handler)
    mock_llm_handler.get_sse_handle().send_start_step.side_effect = Exception(
        "Erro de teste"
    )

    # Execução e verificação
    with pytest.raises(BusinessException) as excinfo:
        await node(state_with_pecas)

    assert "Ocorreu um erro ao checar a resposta do usuário." in str(excinfo.value)
    assert excinfo.value.code == INTERNAL_SERVER_ERROR
    mock_print_red.assert_called_once_with(
        "==========check_answer_human_docs=========="
    )
    mock_logger.assert_called_once()
    mock_print_exc.assert_called_once()


def test_init_method(mock_llm_handler):
    """Testa o método __init__ da classe CheckAnswerHumanDocsNode."""
    # Execução
    node = CheckAnswerHumanDocsNode(mock_llm_handler)

    # Verificação
    assert node.llm_handler == mock_llm_handler
