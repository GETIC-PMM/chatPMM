from types import SimpleNamespace

import pytest

from src.core.agents.tce.nodes.agent_final_message import AgentFinalMessage
from src.core.agents.tce.nodes.generate_tce_vote_node import GenerateVoteTCENode


@pytest.mark.asyncio
async def test_generate_vote_missing_config(monkeypatch):
    # monkeypatch PROMPTS_CONFIG empty for tipo
    from src.core.agents import prompts_agentes_voto

    monkeypatch.setattr(prompts_agentes_voto, "PROMPTS_CONFIG", {})

    node = GenerateVoteTCENode(SimpleNamespace())
    state = {"vote_request": SimpleNamespace(tipo_geracao="TCE", stream=False)}

    with pytest.raises(Exception):
        await node(state)


@pytest.mark.asyncio
async def test_agent_final_message_success(monkeypatch, fabrica_estado):
    class FakeSse:
        def __init__(self):
            self.calls = []

        async def send_start_step(self, *a, **k):
            self.calls.append(("start", a))

        async def send_chunk(self, *a, **k):
            self.calls.append(("chunk", a))

        async def send_metadata_as_done(self, payload, name):
            self.calls.append(("metadata", payload))

        async def send_end_step(self, *a, **k):
            self.calls.append(("end", a))

        async def send_stop_stream(self):
            self.calls.append(("stop", True))

    class FakeHandler:
        def __init__(self):
            self.sse = FakeSse()

        def get_sse_handle(self):
            return self.sse

    async def fake_add_message(*a, **k):
        return "code"

    monkeypatch.setattr(
        "src.infrastructure.lang_graph.service.vote_elastic_service.VoteElasticService.add_message_to_chat",
        fake_add_message,
    )

    node = AgentFinalMessage(FakeHandler())
    state = fabrica_estado()
    state["messages"] = []

    res = await node(state)

    assert "messages" in res
    assert len(res["messages"]) == 1
