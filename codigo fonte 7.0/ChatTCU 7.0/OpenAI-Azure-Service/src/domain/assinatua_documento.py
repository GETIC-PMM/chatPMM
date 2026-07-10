from datetime import datetime

from pydantic import BaseModel

from src.conf.env import get_configs

configs = get_configs()


class Assinatura(BaseModel):
    id: int
    data_hora: datetime
    des_tipo_compromisso_assinatura: str
    desc_papel_signatario: str
    nome_signatario: str


def assinatura_assembly(assinatura_etcu) -> Assinatura:
    data_hora = assinatura_etcu["dataHora"]
    if isinstance(data_hora, str):
        try:
            data_hora = datetime.strptime(data_hora, "%d-%m-%Y %H:%M:%S")
        except ValueError:
            try:
                data_hora = datetime.strptime(data_hora, "%d/%m/%Y %H:%M:%S")
            except ValueError:
                data_hora = datetime.fromisoformat(data_hora)
    return Assinatura(
        id=assinatura_etcu["id"],
        data_hora=data_hora,
        des_tipo_compromisso_assinatura=assinatura_etcu["desTipoCompromissoAssinatura"],
        desc_papel_signatario=assinatura_etcu.get("nome_beneficiario", ""),
        nome_signatario=assinatura_etcu.get("nomeSignatario", ""),
    )
