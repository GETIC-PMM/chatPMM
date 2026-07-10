from typing import List, Optional

from pydantic import BaseModel


class CienciaComunicacaoEtcu(BaseModel):
    codigo: int
    codigo_comunicacao: int
    data_hora_ciencia: Optional[str] = None
    tipo_ciencia: Optional[str] = None
    documentos: List[int] = []
