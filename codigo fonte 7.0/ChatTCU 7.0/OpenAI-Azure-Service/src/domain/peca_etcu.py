from datetime import datetime

from pydantic import BaseModel


class PecaEtcu(BaseModel):
    codigo: str
    numero_ordem_peca: int
    tipo_documento: str
    tipo_documento_equivalente: str
    assunto: str
    data_hora_juntada: datetime
    selecionado: bool = False

    @staticmethod
    def elastic_para_peca_etcu(dado) -> "PecaEtcu":
        if dado:
            peca_etcu = PecaEtcu(
                codigo=dado["codigo"],
                numero_ordem_peca=dado["numero_ordem_peca"],
                tipo_documento=dado["tipo_documento"],
                tipo_documento_equivalente=dado["tipo_documento_equivalente"],
                assunto=dado["assunto"],
                data_hora_juntada=dado["data_hora_juntada"],
                selecionado=dado["selecionado"],
            )
            return peca_etcu
        return None

    @staticmethod
    def elastic_para_peca_etcu_dict(dado):
        if dado:
            peca_etcu = {
                "codigo": dado["codigo"],
                "numero_ordem_peca": dado["numero_ordem_peca"],
                "tipo_documento": dado["tipo_documento"],
                "tipo_documento_equivalente": dado["tipo_documento_equivalente"],
                "assunto": dado["assunto"],
                "data_hora_juntada": dado["data_hora_juntada"],
                "selecionado": dado["selecionado"],
            }
            return peca_etcu
        return None

    @staticmethod
    def peca_etcu_para_dict(dado: "PecaEtcu"):
        if isinstance(dado, PecaEtcu):
            peca_etcu = {
                "codigo": dado.codigo,
                "numero_ordem_peca": dado.numero_ordem_peca,
                "tipo_documento": dado.tipo_documento,
                "tipo_documento_equivalente": dado.tipo_documento_equivalente,
                "assunto": dado.assunto,
                "data_hora_juntada": dado.data_hora_juntada.strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "selecionado": dado.selecionado,
            }
            return peca_etcu
        return None
