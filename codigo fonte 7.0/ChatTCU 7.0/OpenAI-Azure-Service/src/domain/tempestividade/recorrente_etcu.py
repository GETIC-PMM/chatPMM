from typing import Optional

from pydantic import BaseModel


class RecorrenteEtcu(BaseModel):
    """É o mesmo que a pessoa que interpõe o recurso, porém NÃO é o ADVOGADO"""

    codigo: Optional[int] = 0
    nome: Optional[str] = ""
