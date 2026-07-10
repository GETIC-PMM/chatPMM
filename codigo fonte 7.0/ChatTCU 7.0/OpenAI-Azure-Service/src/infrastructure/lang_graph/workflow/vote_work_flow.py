from langgraph.constants import END, START
from langgraph.graph import StateGraph

from src.infrastructure.lang_graph.nodes.vote import static_vote_node as vote_nodes
from src.infrastructure.lang_graph.state.vote_states import SumarizerState


def build_workflow_vote(
    nodes: vote_nodes.StaticVoteNodes,
    avail_feedback_docs,
    fetch_pecas_entry,
    check_answer_human_docs,
    generate_vote_note,
):
    """Constrói o grafo de execução do processo de sumarização."""

    workflow_vote = StateGraph(SumarizerState)

    workflow_vote.add_node("fetch_process_parts", fetch_pecas_entry)
    workflow_vote.add_node("avail_feedback_docs", avail_feedback_docs)
    workflow_vote.add_node("fetch_content_parts", nodes.fetch_content_parts)
    workflow_vote.add_node("generate_vote", generate_vote_note)
    workflow_vote.add_node("failure", nodes.failure)

    workflow_vote.add_edge(START, "fetch_process_parts")
    workflow_vote.add_edge("fetch_process_parts", "avail_feedback_docs")
    workflow_vote.add_conditional_edges("avail_feedback_docs", check_answer_human_docs)
    workflow_vote.add_edge("fetch_content_parts", "generate_vote")
    workflow_vote.add_edge("failure", END)
    workflow_vote.add_edge("generate_vote", END)

    return workflow_vote
