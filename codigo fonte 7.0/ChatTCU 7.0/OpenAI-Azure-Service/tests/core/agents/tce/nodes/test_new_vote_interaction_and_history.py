from types import SimpleNamespace

import pytest

from src.core.agents.tce.nodes.new_vote_interaction_node import NovaInteracaoVoto


@pytest.mark.asyncio
async def test_nova_interacao_voto_no_input():
    node = NovaInteracaoVoto(
        SimpleNamespace(llm=SimpleNamespace(ainvoke=lambda *a, **k: None)), ""
    )
    res = await node({"vote_request": SimpleNamespace(tipo_geracao="TCE")})
    assert res == {"next_step": "error"}


@pytest.mark.asyncio
async def test_nova_interacao_voto_parses(monkeypatch):
    content = '{"acao": "APROVAR_FINAL"}'

    class FakeResp:
        def __init__(self, content):
            self.content = content

    class FakeLLM:
        async def ainvoke(self, msgs):
            return FakeResp(content)

    node = NovaInteracaoVoto(SimpleNamespace(llm=FakeLLM()), "user input")
    state = {"vote_request": SimpleNamespace(tipo_geracao="TCE")}

    res = await node(state)

    assert res["next_step"] == "APROVAR_FINAL"
    assert res["feedback_voto"] is None
