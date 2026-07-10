import pytest

from src.core.agents.tce.nodes.manage_chat_status_node import ManageChatStatusNode
from src.exceptions import BusinessException


@pytest.mark.asyncio
async def test_manage_chat_existing_calls_add_message(
    monkeypatch, voto_elastic_falso, fabrica_estado, cores_sem_efeito
):
    state = fabrica_estado()
    state["chat_id"] = "chat-exist"
    state["vote_request"].prompt_usuario = "123"

    node = ManageChatStatusNode(voto_elastic_falso)

    res = await node(state)

    assert res is state
    assert voto_elastic_falso.messages


@pytest.mark.asyncio
async def test_manage_chat_create_new(monkeypatch, fabrica_estado):
    called = {}

    class FakeVoteElastic:
        async def create_vote_chat(self, vote_request, token, app_origem):
            called["created"] = True
            return ("chat-new", "title")

        async def add_message_to_chat(self, *args, **kwargs):
            called["added"] = True

    state = fabrica_estado()
    state.pop("chat_id", None)
    state["vote_request"].prompt_usuario = "999"

    node = ManageChatStatusNode(FakeVoteElastic())

    res = await node(state)

    assert res["chat_id"] == "chat-new"
    assert res["chat_title"] == "title"


@pytest.mark.asyncio
async def test_manage_chat_create_new_with_patch(monkeypatch, fabrica_estado):
    called = {}

    class FakeVoteElastic:
        async def create_vote_chat(self, vote_request, token, app_origem):
            called["created"] = True
            return ("chat-new", "title")

        async def add_message_to_chat(self, *args, **kwargs):
            called["added"] = True

    monkeypatch.setattr(
        "src.infrastructure.lang_graph.service.vote_elastic_service.VoteElasticService",
        lambda *a, **k: FakeVoteElastic(),
    )

    state = fabrica_estado()
    state.pop("chat_id", None)
    state["vote_request"].prompt_usuario = "999"

    node = ManageChatStatusNode(FakeVoteElastic())

    res = await node(state)

    assert res["chat_id"] == "chat-new"
    assert res["chat_title"] == "title"


@pytest.mark.asyncio
async def test_manage_chat_create_failure_raises(monkeypatch, fabrica_estado):
    class FakeVoteElastic:
        async def create_vote_chat(self, vote_request, token, app_origem):
            raise Exception("boom")

        async def add_message_to_chat(self, *args, **kwargs):
            return None

    node = ManageChatStatusNode(FakeVoteElastic())
    state = fabrica_estado()
    state.pop("chat_id", None)

    with pytest.raises(BusinessException):
        await node(state)
