import types

from src.core.agents.tce import tce_workflow


def test_goto_history_retorna_destinos_corretos():
    assert (
        tce_workflow.got_to_history({"pecas_selected": [1]})
        == "fetch_content_etcu_node"
    )
    assert tce_workflow.got_to_history({"pecas_selected": []}) == "error"


def test_check_validation_router_analisa_erros():
    assert (
        tce_workflow.check_validation_router({"errors": ["falha"], "pecas": [1]})
        == "invalid"
    )
    assert (
        tce_workflow.check_validation_router({"errors": [], "pecas": []}) == "invalid"
    )
    assert tce_workflow.check_validation_router({"errors": [], "pecas": [1]}) == "valid"


def test_router_redireciona_proximos_passos():
    assert tce_workflow.router({"next_step": "REVISAR"}) == "generate_history"
    assert tce_workflow.router({"next_step": "APROVAR"}) == "generate_vote_tce"
    assert tce_workflow.router({"next_step": "REVISAR_VOTO"}) == "generate_vote_tce"
    assert tce_workflow.router({"next_step": "APROVAR_FINAL"}) == "final_message"
    assert tce_workflow.router({"next_step": None}) == tce_workflow.END


class GrafoFalso:
    def __init__(self, estado):
        self.estado = estado
        self.nos = []
        self.arestas = []
        self.condicionais = []
        self.ponto_entrada = None

    def add_node(self, nome, referencia):
        self.nos.append((nome, referencia))

    def set_entry_point(self, nome):
        self.ponto_entrada = nome

    def add_edge(self, origem, destino):
        self.arestas.append((origem, destino))

    def add_conditional_edges(self, source=None, path=None, mapping=None, **kwargs):
        self.condicionais.append((source, path, mapping or kwargs))


def test_build_tce_workflow_registra_fluxo(monkeypatch):
    grafo = GrafoFalso
    monkeypatch.setattr(tce_workflow, "StateGraph", grafo)

    fluxo = tce_workflow.build_tce_workflow(
        validate_process="v",
        manage_chat_status="m",
        send_parts_sse_node="s",
        persists_process_parts="p",
        avail_feedback_docs="a",
        validate_human_return="vh",
        fetch_content_etcu_node="f",
        generate_history="h",
        persist_human_message="ph",
        nova_interacao="ni",
        generate_vote_tce_node="gv",
        nova_interacao_voto="niv",
        final_message="fm",
        error=types.SimpleNamespace(failure="falha"),
    )

    assert isinstance(fluxo, GrafoFalso)
    nomes = [n for n, _ in fluxo.nos]
    esperados = {
        "validate_process",
        "manage_chat_status",
        "send_parts_sse_node",
        "persists_process_parts",
        "avail_feedback_docs",
        "validate_human_return",
        "fetch_content_etcu_node",
        "generate_history",
        "persist_human_message",
        "nova_interacao",
        "generate_vote_tce",
        "nova_interacao_voto",
        "final_message",
        "error",
    }
    assert set(nomes) == esperados
    assert fluxo.ponto_entrada == "validate_process"
    assert ("final_message", tce_workflow.END) in fluxo.arestas
    assert any(cond[0] == "persist_human_message" for cond in fluxo.condicionais)
