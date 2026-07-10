from types import SimpleNamespace

import pytest

from src.core.agents.tce.nodes.send_pieces_sse_node import SendProcessPartsSseNode
from src.infrastructure.lang_graph.dto.chunk_response import ChunkResponseDTO
from src.infrastructure.lang_graph.dto.vote_request import TipoGeracaoEnum


@pytest.mark.asyncio
async def test_send_pieces_sse_node_no_default(
    monkeypatch, fabrica_estado, fabrica_peca, cores_sem_efeito
):
    """Testa se o nó envia erro quando não há peças padrão."""
    state = fabrica_estado()
    # set tipo_geracao to TCE enum
    state["vote_request"].tipo_geracao = TipoGeracaoEnum.TCE
    # no pecas to make pecas_default empty
    state["pecas"] = []

    class FakeSse:
        def __init__(self):
            self.event = None

        async def send_event(self, payload):
            self.event = payload

    sse = FakeSse()
    node = SendProcessPartsSseNode(sse)

    res = await node(state)

    assert res is state
    assert isinstance(sse.event, ChunkResponseDTO)


@pytest.mark.asyncio
async def test_send_pieces_sse_node_ok(
    monkeypatch, fabrica_estado, fabrica_peca, cores_sem_efeito
):
    """Testa se o nó envia metadados quando encontra peças."""
    state = fabrica_estado()
    state["vote_request"].tipo_geracao = TipoGeracaoEnum.TCE
    peca = fabrica_peca()
    state["pecas"] = [peca]
    state["chat_id"] = "chat-1"

    class FakeSse:
        def __init__(self):
            self.calls = []

        async def send_start_step(self, *args, **kwargs):
            self.calls.append(("start", args))

        async def send_founded_step(self, *args, **kwargs):
            self.calls.append(("founded", args))

        async def send_chatcontent_processing(self, *args, **kwargs):
            self.calls.append(("processing", args))

        async def send_metadata_as_done(self, payload, name):
            self.calls.append(("metadata", payload))

    sse = FakeSse()
    node = SendProcessPartsSseNode(sse)

    # monkeypatch DocumentoVoto to simple class to avoid pydantic strictness
    class SimpleDocumento:
        def __init__(self, **kwargs):
            for k, v in kwargs.items():
                setattr(self, k, v)

    monkeypatch.setattr(
        "src.infrastructure.lang_graph.state.vote_states.DocumentoVoto",
        SimpleDocumento,
    )

    res = await node(state)

    assert res is state
    # metadata should contain chat_id and partsProcessSelected
    found = [c for c in sse.calls if c[0] == "metadata"]
    assert found
    assert found[0][1]["chat_id"] == "chat-1"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("tipo_geracao", "tipos_esperados"),
    [
        (TipoGeracaoEnum.AC, ["Pronunciamento da Unidade"]),
        (TipoGeracaoEnum.CC, ["Instrução"]),
    ],
)
async def test_send_pieces_sse_node_cobre_ramos_ac_cc(
    monkeypatch,
    fabrica_estado,
    tipo_geracao,
    tipos_esperados,
):
    """Testa se o nó seleciona peças para AC e CC."""
    state = fabrica_estado()
    state["vote_request"].tipo_geracao = tipo_geracao
    state["vote_request"].prompt_usuario = "123"
    state["chat_id"] = "chat-1"

    peca = SimpleNamespace(numero_ordem_peca=1, model_dump=lambda: {"id": 1})
    state["pecas"] = [peca]

    chamados = {}

    def fake_filtrar_ultimas_pecas_por_tipo(pecas, quantidade, tipos):
        chamados["ultimas"] = (pecas, quantidade, tipos)
        return [peca]

    def fake_filtrar_pecas_para_envio(pecas, tipo):
        chamados["envio"] = (pecas, tipo)
        return [peca]

    class FakeSse:
        def __init__(self):
            self.calls = []

        async def send_start_step(self, *args, **kwargs):
            self.calls.append(("start", args))

        async def send_founded_step(self, *args, **kwargs):
            self.calls.append(("founded", args))

        async def send_chatcontent_processing(self, *args, **kwargs):
            self.calls.append(("processing", args))

        async def send_metadata_as_done(self, payload, name):
            self.calls.append(("metadata", payload))

    monkeypatch.setattr(
        "src.core.agents.tce.nodes.send_pieces_sse_node.filtrar_ultimas_pecas_por_tipo",
        fake_filtrar_ultimas_pecas_por_tipo,
    )
    monkeypatch.setattr(
        "src.core.agents.tce.nodes.send_pieces_sse_node.filtrar_pecas_para_envio",
        fake_filtrar_pecas_para_envio,
    )

    node = SendProcessPartsSseNode(FakeSse())

    resultado = await node(state)

    assert resultado is state
    assert chamados["ultimas"][1] == 1
    assert chamados["ultimas"][2] == tipos_esperados
    assert chamados["envio"][1] == tipo_geracao
