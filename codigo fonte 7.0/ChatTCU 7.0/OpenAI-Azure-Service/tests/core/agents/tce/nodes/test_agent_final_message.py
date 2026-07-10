from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.agents.tce.nodes.agent_final_message import AgentFinalMessage
from src.core.agents.tce.tce_vote_state import TCEVoteState


@pytest.mark.asyncio
async def test_agent_final_message_fluxo_sucesso(manipulador_llm_falso):
    sse = manipulador_llm_falso.get_sse_handle()
    voto_elastic_falso = MagicMock()
    voto_elastic_falso.add_message_to_chat = AsyncMock(return_value="cod")

    with patch(
        "src.core.agents.tce.nodes.agent_final_message.VoteElasticService",
        return_value=voto_elastic_falso,
    ):
        estado = TCEVoteState(chat_id="c", vote_request=SimpleNamespace(), messages=[])
        no = AgentFinalMessage(manipulador_llm_falso)
        resultado = await no(estado)

    assert resultado["messages"][-1].content.startswith("✅")
    voto_elastic_falso.add_message_to_chat.assert_awaited_once()
    sse.send_metadata_as_done.assert_awaited_once()
    sse.send_stop_stream.assert_awaited_once()


@pytest.mark.asyncio
async def test_agent_final_message_trata_excecao(manipulador_llm_falso):
    sse = manipulador_llm_falso.get_sse_handle()

    with patch(
        "src.core.agents.tce.nodes.agent_final_message.VoteElasticService",
        side_effect=Exception("falha"),
    ):
        estado = {"chat_id": "c", "vote_request": SimpleNamespace(), "messages": []}
        no = AgentFinalMessage(manipulador_llm_falso)
        resultado = await no(estado)

    assert resultado is estado
    sse.send_stop_stream.assert_awaited()


@pytest.mark.asyncio
async def test_agent_final_message_add_response_message(manipulador_llm_falso):
    voto_elastic_falso = MagicMock()
    voto_elastic_falso.add_message_to_chat = AsyncMock(return_value="codigo")
    no = AgentFinalMessage(manipulador_llm_falso)
    estado = {"chat_id": "c", "vote_request": SimpleNamespace()}
    resposta = await no._add_response_message_to_chat(
        estado, "conteudo", voto_elastic_falso
    )
    assert resposta == "codigo"
    voto_elastic_falso.add_message_to_chat.assert_awaited_once()
