from datetime import datetime
from http.client import INTERNAL_SERVER_ERROR
from typing import Optional

from pydantic import BaseModel

from src.exceptions import BusinessException


class AcordaoEtcu(BaseModel):
    numero: Optional[int]
    codigo_apreciacao: Optional[int]
    ano: Optional[int]
    codigo_documento: Optional[int]
    colegiado: Optional[str]
    relator: Optional[str]
    data_sessao: Optional[datetime]
    grupo_acordao: Optional[str]
    relacao_unitario: Optional[str]
    numero_formatado: Optional[str]
    numero_ata: Optional[str]
    # esse campo não retorna da API, é auxiliar
    data_publicacao_sistema: Optional[datetime] = None

    @staticmethod
    def acordao_assembly(acordao_externo) -> "AcordaoEtcu":
        """
        Monta um objeto AcordaoEtcu a partir de um JSON externo.
        """
        try:
            return AcordaoEtcu(
                numero=(
                    int(acordao_externo["numero"])
                    if acordao_externo.get("numero")
                    else None
                ),
                codigo_apreciacao=(
                    int(acordao_externo["codigoApreciacao"])
                    if acordao_externo.get("codigoApreciacao")
                    else None
                ),
                ano=int(acordao_externo["ano"]) if acordao_externo.get("ano") else None,
                codigo_documento=(
                    int(acordao_externo["codigoDocumento"])
                    if acordao_externo.get("codigoDocumento")
                    else None
                ),
                colegiado=acordao_externo.get("colegiado", ""),
                relator=acordao_externo.get("relator", ""),
                data_sessao=acordao_externo["dataSessao"],
                grupo_acordao=acordao_externo.get("grupoAcordao", ""),
                relacao_unitario=acordao_externo.get("relacaoUnitario", ""),
                numero_formatado=acordao_externo.get("numeroFormatado", ""),
                numero_ata=acordao_externo.get("numeroAta", ""),
            )
        except Exception as e:
            raise BusinessException(
                f"Erro ao montar Acordão ETCU: {e}", code=INTERNAL_SERVER_ERROR
            ) from e
