from typing import Dict, Optional

from src.infrastructure.lang_graph.dto.vote_request import VoteRequestDTO


class VoteDTO(VoteRequestDTO):
    """
    Extensão de VoteRequestDTO para consultas consolidadas,
    incluindo instruções customizadas para montagem do histórico em blocos.
    """

    instrucoes_de_geracao_historico: Optional[Dict[str, Dict[str, Optional[str]]]] = (
        None
    )
