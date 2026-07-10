import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.agents.tic.nodes.analise_prestacao_contas_tic import (
    AnalisePrestacaoContasTIC,
)


@pytest.fixture
def state_base():
    return {
        "is_pecas_processo": True,
        "check_list_validacoes": [],
        "prompt_regras": '["r1"]',
        "prompt_insumos": "dados",
    }


@pytest.mark.asyncio
@patch("src.core.agents.tic.nodes.analise_prestacao_contas_tic.processar_check_list")
@patch("src.core.agents.tic.nodes.analise_prestacao_contas_tic.AnaliseTicMongo")
async def test_analise_prestacao_contas_tic_success(
    mock_mongo_cls, mock_proc, state_base
):
    sse = AsyncMock()
    llm_handler = MagicMock()
    llm_handler.get_sse_handle.return_value = AsyncMock()
    llm_response = SimpleNamespace(content=json.dumps([["x", {"a": 1}]]))
    llm_handler.call_llm_structured_without_event = AsyncMock(return_value=llm_response)
    mock_proc.return_value = [{"a": 1}]
    analise = SimpleNamespace(num_processo="123", analise="")
    mock_mongo_cls.return_value.criar_analise = AsyncMock()

    instancia = AnalisePrestacaoContasTIC(sse, llm_handler, analise)
    await instancia(state_base)
    assert analise.analise == [{"a": 1}]
    mock_mongo = mock_mongo_cls.return_value
    mock_mongo.criar_analise.assert_awaited()
    sse.send_stop_stream.assert_awaited()
    llm_handler.get_sse_handle.return_value.send_metadata_as_done.assert_awaited()
    llm_handler.get_sse_handle.return_value.send_end_step.assert_awaited()


@pytest.mark.asyncio
@patch("src.core.agents.tic.nodes.analise_prestacao_contas_tic.AnaliseTicMongo")
async def test_analise_prestacao_contas_tic_exception(mock_mongo_cls, state_base):
    sse = AsyncMock()
    llm_handler = MagicMock()
    llm_handler.get_sse_handle.return_value = AsyncMock()
    llm_handler.call_llm_structured_without_event = AsyncMock(
        side_effect=Exception("falha")
    )
    analise = SimpleNamespace(num_processo="123", analise="")
    instancia = AnalisePrestacaoContasTIC(sse, llm_handler, analise)
    with pytest.raises(Exception):
        await instancia(state_base)
    sse.send_stop_stream.assert_awaited()
