from types import SimpleNamespace

import pytest
from pydantic import BaseModel, Field

from src.core.agents.tce.nodes.fetch_pieces_node import (
    fetch_pecas_node,
    get_tool_schemas,
)
from src.core.agents.tce.nodes.generate_history_node import GenerateHistoryHILNode


def test_get_tool_schemas_removes_self():
    class Args(BaseModel):
        self_: int = Field(0, alias="self")
        x: int = Field(1)

    class ToolMock:
        def __init__(self):
            self.name: str = "t"
            self.description: str = "d"
            self.args_schema = Args

    schemas = get_tool_schemas([ToolMock()])
    params = schemas[0]["parameters"]
    assert "properties" in params
    assert "self" not in params["properties"]


@pytest.mark.asyncio
async def test_fetch_pecas_node_handles_exception(monkeypatch):
    async def fake_generate():
        class R:
            pass

        r = R()
        r.text = None
        r.function_calls = None
        return r

    monkeypatch.setattr("asyncio.to_thread", lambda f: fake_generate())

    class Args(BaseModel):
        a: int = Field(0)

    class ToolMock:
        name = "t"
        description = "d"
        args_schema = Args

    state = {"vote_request": SimpleNamespace(prompt_usuario="123"), "messages": []}
    res = await fetch_pecas_node(state, tools_list=[ToolMock()])
    assert state["messages"]


@pytest.mark.asyncio
async def test_generate_history_build_prompt_and_call(monkeypatch, fabrica_estado):
    handler = SimpleNamespace()

    # mock call_llm_response
    async def fake_call_llm_response(
        messages, _stream, node, status_node, permitir_truncamento
    ):
        return ("conteudo", None, None, None)

    async def fake_send_start_step(*a, **k):
        return None

    async def fake_send_metadata_as_done(*a, **k):
        return None

    async def fake_send_end_step(*a, **k):
        return None

    handler.call_llm_response = fake_call_llm_response
    handler.get_sse_handle = lambda: SimpleNamespace(
        send_start_step=fake_send_start_step,
        send_metadata_as_done=fake_send_metadata_as_done,
        send_end_step=fake_send_end_step,
    )

    # monkeypatch VoteElasticService.add_message_to_chat to avoid internal expectations
    async def fake_add_message_to_chat(*a, **k):
        return "code"

    monkeypatch.setattr(
        "src.infrastructure.lang_graph.service.vote_elastic_service.VoteElasticService.add_message_to_chat",
        fake_add_message_to_chat,
    )

    node = GenerateHistoryHILNode(handler)
    state = fabrica_estado()
    # create a peca-like object
    p = SimpleNamespace(
        conteudo_peca="c",
        tipo_documento="Parecer",
        tipo_documento_equivalente=None,
        numero_ordem_peca=1,
    )
    state["pecas"] = [p]
    state["vote_request"].stream = False

    # monkeypatch PROMPTS_CONFIG for historico
    from src.core.agents import prompts_agentes_voto

    monkeypatch.setattr(
        prompts_agentes_voto,
        "PROMPTS_CONFIG",
        {"TCE": {"historico": {"instrucao": "x"}}},
    )

    res = await node(state)
    assert "historico_voto" in state
    assert state["awaiting_human_feedback"] is True
