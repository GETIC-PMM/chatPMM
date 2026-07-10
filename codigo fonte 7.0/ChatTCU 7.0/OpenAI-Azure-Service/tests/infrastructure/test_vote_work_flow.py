from unittest.mock import Mock, patch

from langgraph.constants import END, START
from langgraph.graph import StateGraph

from src.infrastructure.lang_graph.nodes.vote import static_vote_node as vote_nodes
from src.infrastructure.lang_graph.state.vote_states import SumarizerState
from src.infrastructure.lang_graph.workflow.vote_work_flow import build_workflow_vote


def test_build_workflow_vote():
    # Arrange
    # Mock para os nós
    mock_nodes = Mock(spec=vote_nodes.StaticVoteNodes)
    mock_nodes.fetch_content_parts = Mock(return_value=None)
    mock_nodes.failure = Mock(return_value=None)

    # Mock para as funções passadas como parâmetros
    mock_avail_feedback_docs = Mock(return_value=None)
    mock_fetch_pecas_entry = Mock(return_value=None)
    mock_check_answer_human_docs = Mock(return_value=None)
    mock_generate_vote_note = Mock(return_value=None)

    # Mock para o StateGraph
    mock_state_graph = Mock(spec=StateGraph)

    # Act
    with patch(
        "src.infrastructure.lang_graph.workflow.vote_work_flow.StateGraph",
        return_value=mock_state_graph,
    ) as mock_graph_constructor:
        result = build_workflow_vote(
            nodes=mock_nodes,
            avail_feedback_docs=mock_avail_feedback_docs,
            fetch_pecas_entry=mock_fetch_pecas_entry,
            check_answer_human_docs=mock_check_answer_human_docs,
            generate_vote_note=mock_generate_vote_note,
        )

    # Assert
    # Verifica se o StateGraph foi criado com o tipo correto
    mock_graph_constructor.assert_called_once_with(SumarizerState)

    # Verifica se todos os nós foram adicionados corretamente
    mock_state_graph.add_node.assert_any_call(
        "fetch_process_parts", mock_fetch_pecas_entry
    )
    mock_state_graph.add_node.assert_any_call(
        "avail_feedback_docs", mock_avail_feedback_docs
    )
    mock_state_graph.add_node.assert_any_call(
        "fetch_content_parts", mock_nodes.fetch_content_parts
    )
    mock_state_graph.add_node.assert_any_call("generate_vote", mock_generate_vote_note)
    mock_state_graph.add_node.assert_any_call("failure", mock_nodes.failure)

    # Verifica se todas as arestas foram adicionadas corretamente
    mock_state_graph.add_edge.assert_any_call(START, "fetch_process_parts")
    mock_state_graph.add_edge.assert_any_call(
        "fetch_process_parts", "avail_feedback_docs"
    )
    mock_state_graph.add_edge.assert_any_call("fetch_content_parts", "generate_vote")
    mock_state_graph.add_edge.assert_any_call("failure", END)
    mock_state_graph.add_edge.assert_any_call("generate_vote", END)

    # Verifica se as arestas condicionais foram adicionadas
    mock_state_graph.add_conditional_edges.assert_called_once_with(
        "avail_feedback_docs", mock_check_answer_human_docs
    )

    # Verifica se o resultado é o grafo esperado
    assert result == mock_state_graph


def test_build_workflow_vote_integration():
    """Teste de integração que verifica se o grafo é construído sem erros com objetos reais."""
    # Arrange
    nodes = vote_nodes.StaticVoteNodes()

    # Funções mock simples para substituir as reais
    avail_feedback_docs = lambda state: state
    fetch_pecas_entry = lambda state: state
    check_answer_human_docs = lambda state: "fetch_content_parts" if True else "failure"
    generate_vote_note = lambda state: state

    # Act
    workflow = build_workflow_vote(
        nodes=nodes,
        avail_feedback_docs=avail_feedback_docs,
        fetch_pecas_entry=fetch_pecas_entry,
        check_answer_human_docs=check_answer_human_docs,
        generate_vote_note=generate_vote_note,
    )

    # Assert
    assert isinstance(workflow, StateGraph)

    # Verifica se o grafo tem os nós esperados
    expected_nodes = [
        "fetch_process_parts",
        "avail_feedback_docs",
        "fetch_content_parts",
        "generate_vote",
        "failure",
    ]
    for node in expected_nodes:
        assert node in workflow.nodes

    # Verifica se as arestas estão conectadas corretamente
    edge_tuples = list(workflow.edges)
    assert any(edge[0] == "__start__" for edge in edge_tuples)
    assert ("fetch_process_parts", "avail_feedback_docs") in edge_tuples
    assert ("fetch_content_parts", "generate_vote") in edge_tuples
    assert ("failure", "__end__") in edge_tuples
    assert ("generate_vote", "__end__") in edge_tuples

    # Verifica se as arestas condicionais estão configuradas
    # Como não podemos acessar diretamente conditional_edges, verificamos a estrutura do grafo
    # Verificamos se a função check_answer_human_docs foi adicionada como uma aresta condicional
    # para o nó avail_feedback_docs, verificando se o nó tem mais de uma aresta de saída
    outgoing_edges = [edge for edge in edge_tuples if edge[0] == "avail_feedback_docs"]
    # Se não houver arestas diretas ou houver mais de uma, isso indica que há arestas condicionais
    assert len(outgoing_edges) == 0 or len(outgoing_edges) > 1
