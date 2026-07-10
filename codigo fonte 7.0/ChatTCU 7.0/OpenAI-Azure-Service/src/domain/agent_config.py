from typing import List, Optional

from pydantic import BaseModel


class AgentConfig(BaseModel):
    id: int | str | None = None
    labelAgente: str
    valueAgente: Optional[str] = None
    selected: Optional[bool] = False
    instrucoes: Optional[str] = None
    fewShopLearning: Optional[str] = None
    quebraGelo: List[str]
    autor: str
    descricao: str
    icon: Optional[str] = None
    dataCriacao: Optional[str] = None
    dataAtualizacao: Optional[str] = None
    stRemovido: Optional[bool] = None
    isAgentDefault: Optional[bool] = None
