from types import SimpleNamespace

import pytest

from src.core.agents.tce.utils import process_utils


def _make_astream(items):
    async def _astream(*args, **kwargs):
        for it in items:
            yield it

    return _astream


@pytest.mark.asyncio
async def test_process_no_checkpoint_itera_e_chama_print(monkeypatch):
    estados = [{"a": 1}, {"b": 2}]
    graph = SimpleNamespace(astream=_make_astream(estados))
    chamadas = []

    def fake_print(msg):
        chamadas.append(msg)

    monkeypatch.setattr(process_utils.Bcolors, "print_bold_green", fake_print)

    await process_utils.process_no_checkpoint(graph, "ESTADO_INICIAL", {"cfg": True})

    assert len(chamadas) == 2
    assert chamadas[0] == str(estados[0])
    assert chamadas[1] == str(estados[1])


@pytest.mark.asyncio
async def test_process_fetch_process_parts_chama_astream_com_None(monkeypatch):
    estados = [{"x": 9}]
    graph = SimpleNamespace(astream=_make_astream(estados))
    chamadas = []

    def fake_print(msg):
        chamadas.append(msg)

    monkeypatch.setattr(process_utils.Bcolors, "print_bold_green", fake_print)

    await process_utils.process_fetch_process_parts(graph, {"cfg": 1})

    assert chamadas == [str(estados[0])]


@pytest.mark.asyncio
async def test_process_failure_chama_print(monkeypatch):
    chamadas = []

    def fake_print(msg):
        chamadas.append(msg)

    monkeypatch.setattr(process_utils.Bcolors, "print_bold_green", fake_print)

    await process_utils.process_failure()

    assert chamadas == ["FALHOU - FAZ ALGUMA COISA..."]


@pytest.mark.asyncio
async def test_process_other_chama_ainvoke(monkeypatch):
    async def fake_ainvoke(arg, config=None):
        return "ok"

    graph = SimpleNamespace(ainvoke=fake_ainvoke)

    result = await process_utils.process_other(graph, {"cfg": 2})

    assert result is None


@pytest.mark.asyncio
async def test_handle_checkpoint_chama_fetch_process_parts(monkeypatch):
    graph = SimpleNamespace()
    checkpoint = SimpleNamespace(config={"cfg": True})
    current_state = SimpleNamespace(
        values={"current_node": process_utils.FetchProcessPartsNode.__name__}
    )

    async def fake_aget_state(config):
        return current_state

    graph.aget_state = fake_aget_state

    called = {}

    async def fake_process_fetch_process_parts(g, cfg):
        called["fetch"] = (g, cfg)

    monkeypatch.setattr(
        process_utils, "process_fetch_process_parts", fake_process_fetch_process_parts
    )

    await process_utils.handle_checkpoint(
        graph, checkpoint, SimpleNamespace(failure=type("X", (), {}))
    )

    assert "fetch" in called
    assert called["fetch"][0] is graph
    assert called["fetch"][1] == checkpoint.config


@pytest.mark.asyncio
async def test_handle_checkpoint_chama_failure(monkeypatch):
    graph = SimpleNamespace()
    checkpoint = SimpleNamespace(config={"k": "v"})
    current_state = SimpleNamespace(values={"current_node": "FAILURE_NODE_NAME"})

    async def fake_aget_state(config):
        return current_state

    graph.aget_state = fake_aget_state

    class Nodo:
        pass

    Nodo.__name__ = "FAILURE_NODE_NAME"

    called = {}

    async def fake_process_failure():
        called["failure"] = True

    monkeypatch.setattr(process_utils, "process_failure", fake_process_failure)

    await process_utils.handle_checkpoint(
        graph, checkpoint, SimpleNamespace(failure=Nodo)
    )

    assert called.get("failure") is True


@pytest.mark.asyncio
async def test_handle_checkpoint_chama_process_other_quando_outro(monkeypatch):
    graph = SimpleNamespace()
    checkpoint = SimpleNamespace(config={"cfg": 123})
    current_state = SimpleNamespace(values={"current_node": "ALGUMA_COISA"})

    async def fake_aget_state(config):
        return current_state

    graph.aget_state = fake_aget_state

    called = {}

    async def fake_process_other(g, cfg):
        called["other"] = (g, cfg)

    monkeypatch.setattr(process_utils, "process_other", fake_process_other)

    await process_utils.handle_checkpoint(
        graph, checkpoint, SimpleNamespace(failure=type("F", (), {}))
    )

    assert "other" in called
    assert called["other"][0] is graph
    assert called["other"][1] == checkpoint.config
