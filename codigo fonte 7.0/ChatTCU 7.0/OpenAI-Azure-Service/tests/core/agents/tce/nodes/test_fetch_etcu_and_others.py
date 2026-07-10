from types import SimpleNamespace

import pytest

from src.core.agents.tce.nodes.fetch_etcu_content_node import (
    FetchContentFromETCUToolNode,
)
from src.infrastructure.lang_graph.state.vote_states import DocumentoVoto


class FakeTool:
    async def arun(self, numero):
        return f"conteudo-{numero}"


class FakeLLMHandler:
    def __init__(self):
        self._sse = SimpleNamespace()

        async def send_start_step(*a, **k):
            return None

        async def send_business_error(msg, node_name=None):
            self._sse.last_error = msg

        self._sse.send_start_step = send_start_step
        self._sse.send_business_error = send_business_error

    def get_sse_handle(self):
        return self._sse


@pytest.mark.asyncio
async def test_fetch_etcu_no_selected(monkeypatch):
    handler = FakeLLMHandler()
    node = FetchContentFromETCUToolNode(handler)
    state = {"token": SimpleNamespace(), "pecas_selected": []}

    res = await node(state)

    assert res.get("error")


@pytest.mark.asyncio
async def test_fetch_etcu_success(monkeypatch, fabrica_estado, fabrica_peca):
    handler = FakeLLMHandler()
    node = FetchContentFromETCUToolNode(handler)

    # monkeypatch ETCUTools.get_tools
    class Tools:
        pass

    tools = [None, FakeTool()]

    monkeypatch.setattr(
        "src.core.tools.etcu_tools.ETCUTools.get_tools", lambda token: tools
    )

    peca = SimpleNamespace(
        numero_documento=123,
        tipo_documento="Instrução",
        tipo_documento_equivalente="",
        numero_ordem_peca=1,
        assunto="assunto",
    )
    state = {"token": SimpleNamespace(), "pecas_selected": [peca]}

    res = await node(state)

    assert res.get("generate_history") == "generate_history"
    assert isinstance(state["pecas"][0], DocumentoVoto)
