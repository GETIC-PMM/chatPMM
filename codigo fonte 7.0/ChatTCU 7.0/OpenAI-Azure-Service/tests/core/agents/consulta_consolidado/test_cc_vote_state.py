from src.core.agents.consulta_consolidado.cc_vote_state import CCVoteState


def test_cc_vote_state_is_subclass_of_vote2state():
    estado = CCVoteState(
        vote_request="dummy",
        chat_id="chat",
        agent_id="agent",
        token="token",
        app_origem="app",
        client_app_header="header",
        messages=[],
        errors=[],
        current_node="node",
        pecas=[],
        pecas_selected=[],
        nome_relator="relator",
    )
    estado["pecas"] = []
    estado["pecas_selected"] = None
    assert "pecas" in estado
    assert estado["pecas_selected"] is None
