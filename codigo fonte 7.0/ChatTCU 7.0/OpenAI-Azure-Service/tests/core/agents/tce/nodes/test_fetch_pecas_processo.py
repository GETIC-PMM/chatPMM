import re

import pytest

from src.core.agents.tce.nodes import fetch_pecas_processo


@pytest.mark.asyncio
async def test_init_with_raw_token_object():
    class TokenObj:
        raw_token = "RAW123"

    tool = fetch_pecas_processo.ProcessoPecaTool(TokenObj(), None)

    assert tool._auth_token == "RAW123"


@pytest.mark.asyncio
async def test_init_with_string_token():
    tool = fetch_pecas_processo.ProcessoPecaTool("SOME_TOKEN", None)
    assert tool._auth_token == "SOME_TOKEN"


@pytest.mark.asyncio
async def test_fetch_pecas_processo_calls_service(monkeypatch, fabrica_estado):
    captured = {}

    async def fake_obter_pecas(digits, login):
        captured["digits"] = digits
        captured["login"] = login
        return [{"ok": True}]

    monkeypatch.setattr(
        "src.core.agents.tce.nodes.fetch_pecas_processo.obter_pecas_processo",
        fake_obter_pecas,
    )

    state = fabrica_estado()
    tool = fetch_pecas_processo.ProcessoPecaTool("TOK", state)

    resultado = await tool.fetch_pecas_processo("12.345/00001-2")

    assert resultado == [{"ok": True}]
    # only digits expected, zfilled to 11
    assert re.match(r"^\d+$", captured["digits"])
    assert len(captured["digits"]) >= 11
    assert captured["login"] == state.get("token").login
