from http.client import INTERNAL_SERVER_ERROR
from typing import List, Optional

from pydantic import BaseModel

from src.domain.tempestividade.recorrente_etcu import RecorrenteEtcu
from src.exceptions import BusinessException


class RecursoEtcu(BaseModel):
    """
    Recursos associados a um processo.

    Args:
        BaseModel (_type_): _description_
        recorrentes (List[RecorrenteEtcu]): São as pessoas físicas/jurídicas/órgãos, que não Advogado.
        data_hora_interposicao (Optional[str]): Data e hora da interposição do recurso, é a data válida de entrada.

    """

    codigo_recurso: Optional[int] = 0
    codigo_tipo_recurso: Optional[int] = 0
    tipo_recurso: Optional[str] = ""
    codigo_apreciacao_recorrida: Optional[int] = 0
    codigo_situacao: Optional[int] = 0
    situacao: Optional[str] = ""
    tem_representante_interpondo: Optional[bool] = False
    data_hora_interposicao: Optional[str] = None
    relator: Optional[str] = ""
    documentos: List[int] = []
    numero: Optional[int] = 0
    recorrentes: List[RecorrenteEtcu] = []

    @staticmethod
    def recurso_etcu_assembly(recurso_externo) -> "RecursoEtcu":
        try:
            return RecursoEtcu(
                codigo_recurso=recurso_externo.get("codigoRecurso", 0),
                codigo_tipo_recurso=recurso_externo.get("codigoTipoRecurso", 0),
                tipo_recurso=recurso_externo.get("tipoRecurso", ""),
                codigo_apreciacao_recorrida=recurso_externo.get(
                    "codigoApreciacaoRecorrida", 0
                ),
                codigo_situacao=recurso_externo.get("codigoSituacao", 0),
                situacao=recurso_externo.get("situacao", ""),
                tem_representante_interpondo=recurso_externo.get(
                    "temRepresentanteInterpondo", False
                ),
                data_hora_interposicao=recurso_externo.get(
                    "dataHoraInterposicao", None
                ),
                relator=recurso_externo.get("relator", ""),
                documentos=recurso_externo.get("documentos", []),
                numero=recurso_externo.get("numero", 0),
                recorrentes=[
                    RecorrenteEtcu(**recorrente)
                    for recorrente in recurso_externo.get("recorrentes", [])
                    if recorrente is not None
                ],
            )

        except Exception as e:
            raise BusinessException(
                f"Erro ao montar Recurso ETCU: {e}", code=INTERNAL_SERVER_ERROR
            ) from e
