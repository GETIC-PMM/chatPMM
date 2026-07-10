import pytest

from src.core.agents.tce.nodes.persist_process_pieces_node import (
    PersistProcessPartsNode,
)


@pytest.mark.asyncio
async def test_persist_process_parts_ok(
    monkeypatch, fabrica_estado, fabrica_peca, voto_elastic_falso, cores_sem_efeito
):
    # prepara estado
    state = fabrica_estado()
    state["vote_request"].tipo_geracao = "TCE"
    peca1 = fabrica_peca()
    state["pecas"] = [peca1]
    state["chat_id"] = "chat-1"

    sent = {}

    class FakeSse:
        async def send_metadata_as_done(self, payload, name):
            sent["metadata"] = payload

        async def send_event(self, *args, **kwargs):
            sent["event"] = True

    # monkeypatch vote_elastic on instance
    node = PersistProcessPartsNode(FakeSse())

    async def fake_add_message_to_chat(chat_id, content, role, vote_request):
        return "mensagem-elastic-id"

    node.vote_elastic.add_message_to_chat = fake_add_message_to_chat

    async def fake_inserir(component_config, is_cache=True):
        sent["component_saved"] = True

    monkeypatch.setattr(
        "src.service.component_config_service.inserir_ou_atualizar_component_config",
        fake_inserir,
    )

    class SimpleDocumento:
        def __init__(self, **kwargs):
            for k, v in kwargs.items():
                setattr(self, k, v)

    monkeypatch.setattr(
        "src.infrastructure.lang_graph.state.vote_states.DocumentoVoto",
        SimpleDocumento,
    )

    result = await node(state)

    assert result is state
    assert "metadata" in sent
    assert sent["metadata"]["chat_id"] == "chat-1"
    assert sent.get("component_saved") is True


@pytest.mark.asyncio
async def test_persist_process_parts_exception(
    monkeypatch, fabrica_estado, fabrica_peca, cores_sem_efeito
):
    state = fabrica_estado()
    state["vote_request"].tipo_geracao = "TCE"
    state["pecas"] = [fabrica_peca()]
    state["chat_id"] = "chat-1"

    class FakeSse:
        async def send_metadata_as_done(self, payload, name):
            pass

        async def send_event(self, *args, **kwargs):
            self.event_called = True

    node = PersistProcessPartsNode(FakeSse())

    async def fake_add_message_to_chat(chat_id, content, role, vote_request):
        return "mensagem-elastic-id"

    node.vote_elastic.add_message_to_chat = fake_add_message_to_chat

    async def fake_inserir(component_config, is_cache=True):
        raise Exception("boom")

    monkeypatch.setattr(
        "src.service.component_config_service.inserir_ou_atualizar_component_config",
        fake_inserir,
    )

    with pytest.raises(Exception):
        await node(state)
