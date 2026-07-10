from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from src.core.agents.tic.tic_workflow import build_workflow_tic


def test_build_workflow_tic_wires_nodes_and_edges():
    nodes = SimpleNamespace(failure=MagicMock(name="failure"))
    b = MagicMock(name="buscar")
    v = MagicMock(name="verifica")
    c = MagicMock(name="checagem")
    a = MagicMock(name="analise")
    with patch("src.core.agents.tic.tic_workflow.StateGraph") as MockGraph:
        instance = MagicMock()
        MockGraph.return_value = instance
        wf = build_workflow_tic(nodes, b, v, c, a)
        assert wf is instance
        instance.add_node.assert_any_call("buscar_pecas_processo", b)
        instance.add_node.assert_any_call(
            "verificacao_preenchimento_planilha_custos", v
        )
        instance.add_node.assert_any_call("checagem_documentos_fiscais", c)
        instance.add_node.assert_any_call("analise_prestacao_contas_tic", a)
        instance.add_node.assert_any_call("falha", nodes.failure)
        assert instance.add_edge.call_count >= 5
