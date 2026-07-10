from langgraph.constants import END
from langgraph.graph import StateGraph

from src.core.agents.acompanhamento_consolidado.ac_vote_state import ACVoteState


def got_to_history(state: ACVoteState):
    if state["pecas_selected"] is not None and len(state["pecas_selected"]) > 0:
        return "fetch_content_etcu_node"
    else:
        return "error"


def check_validation_router(state: ACVoteState):
    """
    Verifica se houve erro na validação ou se não foram encontradas peças.
    """
    if state.get("errors") or not state.get("pecas"):
        return "invalid"
    return "valid"


def router(state: ACVoteState):
    """
    Roteador central que decide o próximo passo com base na decisão
    tomada nos nós de interação (Histórico ou Voto).
    """
    next_step = state.get("next_step")

    if next_step == "REVISAR":
        return "generate_history"
    elif next_step == "APROVAR":
        return "generate_vote_tce"
    elif next_step == "REVISAR_VOTO":
        return "generate_vote_tce"
    elif next_step == "APROVAR_FINAL":
        return "final_message"

    return END


def build_ac_workflow(
    validate_process,
    manage_chat_status,
    send_parts_sse_node,
    persists_process_parts,
    avail_feedback_docs,
    validate_human_return,
    fetch_content_etcu_node,
    generate_history,
    persist_human_message,
    nova_interacao,
    generate_vote_tce_node,
    nova_interacao_voto,
    final_message,
    error,
):
    agent = StateGraph(ACVoteState)

    agent.add_node("validate_process", validate_process)
    agent.add_node("manage_chat_status", manage_chat_status)
    agent.add_node("send_parts_sse_node", send_parts_sse_node)
    agent.add_node("persists_process_parts", persists_process_parts)
    agent.add_node("avail_feedback_docs", avail_feedback_docs)
    agent.add_node("validate_human_return", validate_human_return)
    agent.add_node("fetch_content_etcu_node", fetch_content_etcu_node)

    agent.add_node("generate_history", generate_history)
    agent.add_node("persist_human_message", persist_human_message)
    agent.add_node("nova_interacao", nova_interacao)

    agent.add_node("generate_vote_tce", generate_vote_tce_node)
    agent.add_node("nova_interacao_voto", nova_interacao_voto)
    agent.add_node("final_message", final_message)
    agent.add_node("error", error.failure)

    agent.set_entry_point("validate_process")
    agent.add_conditional_edges(
        "validate_process",
        check_validation_router,
        {"valid": "manage_chat_status", "invalid": END},
    )

    agent.add_edge("manage_chat_status", "send_parts_sse_node")
    agent.add_edge("send_parts_sse_node", "persists_process_parts")
    agent.add_edge("persists_process_parts", "avail_feedback_docs")
    agent.add_edge("avail_feedback_docs", "validate_human_return")

    agent.add_conditional_edges(source="validate_human_return", path=got_to_history)

    agent.add_edge("fetch_content_etcu_node", "generate_history")
    agent.add_edge("generate_history", "nova_interacao")
    agent.add_edge("nova_interacao", "persist_human_message")
    agent.add_edge("generate_vote_tce", "nova_interacao_voto")
    agent.add_edge("nova_interacao_voto", "persist_human_message")

    agent.add_conditional_edges(
        "persist_human_message",
        router,
        {
            "generate_history": "generate_history",
            "generate_vote_tce": "generate_vote_tce",
            "final_message": "final_message",
            END: END,
        },
    )
    agent.add_edge("final_message", END)

    return agent
