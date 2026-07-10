from src.core.agents.tce.nodes.error_node import ErrorNode


def test_error_node_adiciona_erro():
    estado = {}
    resultado = ErrorNode().failure(estado)
    assert resultado["current_node"] == "error"
    assert "Ocorreu uma falha" in resultado["errors"][0]
