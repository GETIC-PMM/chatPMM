from typing import Any, Dict, List, Optional

from pydantic import Field

from src.core.agents.tce.state.tce_vote_dto import VoteDTO
from src.infrastructure.lang_graph.state.vote_states import SumarizerState


class Vote2State(SumarizerState, total=False):
    """
    Extensão do SumarizerState para abstração dos Votos com Human in the loop.
    """

    vote_request: VoteDTO
    numero_processo: str
    pecas_do_processo: List[Dict[str, Any]] = Field(default_factory=list)
    chat_title: str
    conteudo_peca: Any = None
    historico_voto: Optional[str] = None
    voto_merito: Optional[str] = None

    next_step: Optional[str] = None
    feedback_historico: Optional[str] = None
    awaiting_human_feedback: bool = False
    orientacoes_voto_ac: Optional[str]
