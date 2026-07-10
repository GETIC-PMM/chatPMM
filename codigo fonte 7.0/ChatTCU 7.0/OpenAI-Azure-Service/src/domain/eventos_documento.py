from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from src.conf.env import get_configs

configs = get_configs()


class Evento(BaseModel):
    codigo: Optional[int]
    cod_tipo_evento: Optional[int]
    descr_tipo_evento: Optional[str]
    data_registro: datetime
    texto_formatado: Optional[str]
    texto_observacao: Optional[str]
    cod_usuario_registro: Optional[int]
    cod_unidade_registro: Optional[int]
    cod_sub_unidade_registro: Optional[int]
    cod_tipo_confidencialidade: Optional[int]
    cod_documento: Optional[int]


def evento_assembly(evento_documento, cod_documento) -> Evento:
    data_hora = evento_documento["dataRegistro"]
    if isinstance(data_hora, str):
        try:
            data_hora = datetime.strptime(data_hora, "%d-%m-%Y %H:%M:%S")
        except ValueError:
            try:
                data_hora = datetime.strptime(data_hora, "%d/%m/%Y %H:%M:%S")
            except ValueError:
                data_hora = datetime.fromisoformat(data_hora)
    return Evento(
        codigo=evento_documento["codigo"],
        cod_tipo_evento=evento_documento["codTipoEvento"],
        descr_tipo_evento=evento_documento["descrTipoEvento"],
        data_registro=data_hora,
        texto_formatado=evento_documento["textoFormatado"],
        texto_observacao=evento_documento["textoObservacao"],
        cod_usuario_registro=evento_documento["codUsuarioRegistro"],
        cod_unidade_registro=evento_documento["codUnidadeRegistro"],
        cod_sub_unidade_registro=evento_documento["codSubunidadeRegistro"],
        cod_tipo_confidencialidade=evento_documento["codTipoConfidencialidade"],
        cod_documento=cod_documento,
    )
