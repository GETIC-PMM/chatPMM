from src.core.agents.tce.tce_vote_state import TCEVoteState


def test_tce_vote_state_aceita_campos_personalizados():
    estado = TCEVoteState(chat_id="c1", agent_id="a1")
    estado["novo_campo"] = "valor"
    assert estado["chat_id"] == "c1"
    assert estado["novo_campo"] == "valor"
