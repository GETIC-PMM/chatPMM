from typing import List, Optional

from pydantic import BaseModel


class RespostaComunicacaoEtcu(BaseModel):
    codigo: int
    codigo_comunicacao: int
    data_hora_resposta: Optional[str] = None
    documentos: Optional[List[int]] = []
