from typing import Optional

from src.domain.schemas import ChatGptInput


class EControleInput(ChatGptInput):
    acao_controle: Optional[str] = None
    top_k: Optional[int] = 5

    class Config:
        arbitrary_types_allowed = True
