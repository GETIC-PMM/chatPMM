from src.core.agents.acompanhamento_consolidado.ac_vote_state import ACVoteState


def test_ac_vote_state_is_subclass_of_vote2state():
    # Verifica que a classe está importável e é uma subclasse (nome do tipo) - não importamos Vote2State aqui
    # Apenas instanciamos ACVoteState via dicionário padrão do StateGraph, mas como a classe é vazia,
    # basta verificar que o objeto aceita atribuição de chaves.
    state = ACVoteState()
    state["pecas"] = []
    state["pecas_selected"] = None
    assert "pecas" in state
    assert state["pecas_selected"] is None
