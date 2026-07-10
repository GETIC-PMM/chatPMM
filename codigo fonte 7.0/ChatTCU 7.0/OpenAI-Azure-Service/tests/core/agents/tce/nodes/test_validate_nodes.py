import pytest
from aiohttp import ClientResponse, ContentTypeError, RequestInfo

from src.core.agents.tce.nodes.validate_process_node import ValidateProcessNode
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler


class FakeSse(EventSseStreamHandler):
    async def send_start_step(self, *a, **k):
        return None

    async def send_event(self, *a, **k):
        return None


@pytest.mark.asyncio
async def test_validate_process_success(
    monkeypatch, fabrica_estado, fabrica_peca, cores_sem_efeito
):
    state = fabrica_estado()
    state["vote_request"].prompt_usuario = "123"

    # Mock para garantir que não faz chamada real
    async def fake_obter(numero, login):
        return [fabrica_peca()]

    monkeypatch.setattr(
        "src.service.documento_service.obter_pecas_processo", fake_obter
    )
    monkeypatch.setattr(
        "src.core.agents.tce.nodes.validate_process_node.obter_pecas_processo",
        fake_obter,
    )

    sse = FakeSse()
    node = ValidateProcessNode(sse)

    res = await node(state)

    assert res["pecas"]
    assert res["errors"] == []


@pytest.mark.asyncio
async def test_validate_process_no_pecas(monkeypatch, fabrica_estado, cores_sem_efeito):
    async def fake_obter(numero, login):
        return []

    monkeypatch.setattr(
        "src.service.documento_service.obter_pecas_processo", fake_obter
    )
    monkeypatch.setattr(
        "src.core.agents.tce.nodes.validate_process_node.obter_pecas_processo",
        fake_obter,
    )

    sse = FakeSse()
    node = ValidateProcessNode(sse)

    res = await node(fabrica_estado())

    assert res["pecas"] == []
    assert any("Processo sem peças" in err for err in res["errors"])


@pytest.mark.asyncio
async def test_validate_process_content_type_error(
    monkeypatch, fabrica_estado, cores_sem_efeito
):
    async def fake_obter(numero, login):
        req_info = RequestInfo(url="http://test", method="GET", headers={})
        history = (ClientResponse("GET", "http://test"),)
        raise ContentTypeError(request_info=req_info, history=history)

    monkeypatch.setattr(
        "src.service.documento_service.obter_pecas_processo", fake_obter
    )
    monkeypatch.setattr(
        "src.core.agents.tce.nodes.validate_process_node.obter_pecas_processo",
        fake_obter,
    )

    sse = FakeSse()
    node = ValidateProcessNode(sse)

    res = await node(fabrica_estado())

    assert res["pecas"] == []
    assert res["errors"]


@pytest.mark.asyncio
async def test_validate_process_exception(
    monkeypatch, fabrica_estado, cores_sem_efeito
):
    async def fake_obter(numero, login):
        raise RuntimeError("boom")

    monkeypatch.setattr(
        "src.service.documento_service.obter_pecas_processo", fake_obter
    )
    monkeypatch.setattr(
        "src.core.agents.tce.nodes.validate_process_node.obter_pecas_processo",
        fake_obter,
    )

    sse = FakeSse()
    node = ValidateProcessNode(sse)

    res = await node(fabrica_estado())

    assert res["pecas"] == []
    assert res["errors"]
