from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class Categoria(BaseModel):
    id: Optional[int | str] = None
    nome: str
    descricao: Optional[str] = None


class Agente(BaseModel):
    id: Optional[int | str] = None
    autor: Optional[str] = None
    label: str
    value: Optional[str] = None
    selected: bool = False
    quebra_gelo: List[str]
    descricao: str
    icon: Optional[str] = None
    data_criacao: Optional[str] = None
    instrucoes: Optional[str] = None
    categoria: Optional[Categoria] = None
    prompts: Optional[List[Dict[str, Any]]] = None


class TotalAgentesPorCategoria(BaseModel):
    total: int
    categoria: str
