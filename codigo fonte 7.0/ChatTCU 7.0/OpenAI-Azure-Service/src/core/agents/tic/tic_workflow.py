from langgraph.constants import END, START
from langgraph.graph import StateGraph

from src.core.agents.tic.tic_state import TicStateDTO
from src.infrastructure.lang_graph.nodes.vote import static_vote_node as vote_nodes


def build_workflow_tic(
    nodes: vote_nodes.StaticVoteNodes,
    buscar_pecas_processo,
    verificacao_preenchimento_planilha_custos,
    checagem_documentos_fiscais,
    analise_prestacao_contas_tic,
):
    workflow_tic = StateGraph(TicStateDTO)

    workflow_tic.add_node("buscar_pecas_processo", buscar_pecas_processo)
    workflow_tic.add_node(
        "verificacao_preenchimento_planilha_custos",
        verificacao_preenchimento_planilha_custos,
    )
    workflow_tic.add_node("checagem_documentos_fiscais", checagem_documentos_fiscais)
    workflow_tic.add_node("analise_prestacao_contas_tic", analise_prestacao_contas_tic)
    workflow_tic.add_node("falha", nodes.failure)

    workflow_tic.add_edge(START, "buscar_pecas_processo")
    workflow_tic.add_edge(
        "buscar_pecas_processo", "verificacao_preenchimento_planilha_custos"
    )
    workflow_tic.add_edge(
        "verificacao_preenchimento_planilha_custos", "checagem_documentos_fiscais"
    )
    workflow_tic.add_edge("checagem_documentos_fiscais", "analise_prestacao_contas_tic")
    workflow_tic.add_edge("falha", END)
    workflow_tic.add_edge("analise_prestacao_contas_tic", END)

    return workflow_tic
