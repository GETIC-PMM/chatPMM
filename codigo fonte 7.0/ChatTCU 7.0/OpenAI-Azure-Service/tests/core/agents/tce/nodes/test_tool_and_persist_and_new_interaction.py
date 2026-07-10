from types import SimpleNamespace

import pytest

from src.core.agents.tce.nodes.new_interaction import NovaInteracao
from src.core.agents.tce.nodes.persist_human_message import PersistHumanMessageNode
from src.core.agents.tce.nodes.tool_executor_node import ToolExecutorWithStateNode


@pytest.mark.asyncio
async def test_tool_executor_sets_pecas(monkeypatch, fabrica_estado):
    class FakeTool:
        async def fetch_pecas_processo(self, numero):
            return [{"p": 1}]

    node = ToolExecutorWithStateNode(FakeTool())
    state = fabrica_estado()
    state["vote_request"].prompt_usuario = "123"

    res = await node(state)

    assert res["pecas_do_processo"] == [{"p": 1}]


@pytest.mark.asyncio
async def test_persist_human_message_calls_add(
    monkeypatch, fabrica_estado, voto_elastic_falso
):
    state = fabrica_estado()
    state["chat_id"] = "chat-1"
    node = PersistHumanMessageNode(voto_elastic_falso, "uma msg")

    res = await node(state)

    assert res is state
    assert voto_elastic_falso.messages


class FakeLLM:
    def __init__(self, content):
        self.content = content


class FakeLLMHandler:
    def __init__(self, llm):
        self.llm = llm


@pytest.mark.asyncio
async def test_nova_interacao_agent_when_no_input():
    node = NovaInteracao(FakeLLMHandler(FakeLLM("{}")), "")
    res = await node({"vote_request": SimpleNamespace(tipo_geracao="TCE")})
    assert res == {"next_step": "agent"}


@pytest.mark.asyncio
async def test_nova_interacao_parses_decision(monkeypatch):
    content = '{"acao": "REVISAR", "feedback_revisao": "mudar"}'

    class FakeResp:
        def __init__(self, content):
            self.content = content

    class FakeLLM:
        async def ainvoke(self, msgs):
            return FakeResp(content)

    node = NovaInteracao(FakeLLMHandler(FakeLLM()), "user input")

    state = {"vote_request": SimpleNamespace(tipo_geracao="TCE")}

    res = await node(state)

    assert res["next_step"] == "REVISAR"
    assert res["feedback_historico"] == "mudar"
