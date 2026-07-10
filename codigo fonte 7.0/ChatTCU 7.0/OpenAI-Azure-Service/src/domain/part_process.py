from pydantic import BaseModel


class PartProcess(BaseModel):
    codigo: int
    numero_ordem_peca: int
    tipo_documento: str
    tipo_documento_equivalente: str
    assunto: str
    data_hora_juntada: str
