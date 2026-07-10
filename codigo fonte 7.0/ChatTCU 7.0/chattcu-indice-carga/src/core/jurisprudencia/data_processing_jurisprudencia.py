# Funções de processamento de dados, split, limpeza, etc.
import logging

from src.config.logging_config import tracer
from src.services import trata_dados

logger = logging.getLogger(__name__)


def prepara_trechos(batch, juris, trechos, tipo_trecho, id_juris):
    with tracer.start_as_current_span("prepara_trechos_jurisprudencia") as span:
        for j, trecho in enumerate(trechos):
            batch.append(
                {
                    "id": f"{id_juris}_{tipo_trecho}{j}",
                    "id_jurisprudencia": f"{id_juris}",
                    "numacordao": juris["NUMACORDAO"],
                    "anoacordao": juris["ANOACORDAO"],
                    "colegiado": juris["COLEGIADO"],
                    "area": juris["AREA"],
                    "tema": juris["TEMA"],
                    "subtema": juris["SUBTEMA"],
                    "enunciado": juris["ENUNCIADO"],
                    "excerto": juris["EXCERTO"],
                    "trecho": trecho,
                    "numsumula": juris["NUMSUMULA"],
                    "datasessaoformatada": juris["DATASESSAOFORMATADA"],
                    "autortese": juris["AUTORTESE"],
                    "funcaoautortese": juris["FUNCAOAUTORTESE"],
                    "tipoprocesso": juris["TIPOPROCESSO"],
                    "tiporecurso": juris["TIPORECURSO"],
                    "indexacao": juris["INDEXACAO"],
                    "indexadoresconsolidados": juris["INDEXADORESCONSOLIDADOS"],
                    "paragrafolc": juris["PARAGRAFOLC"],
                    "referencialegal": juris["REFERENCIALEGAL"],
                    "publicacaoapresentacao": juris["PUBLICACAOAPRESENTACAO"],
                    "paradigmatico": juris["PARADIGMATICO"],
                    "linkPesquisaIntegrada": (
                        f"https://pesquisa.apps.tcu.gov.br/redireciona/jurisprudencia-selecionada/{juris['KEY']}"
                    ),
                }
            )
        # logger.info(f"{len(trechos)} trechos preparados para o batch (tipo: {tipo_trecho}).")
        span.add_event(f"{len(trechos)} trechos preparados para o batch (tipo: {tipo_trecho}).")


def prepara_dados(jurisprudencia, inicio, fim, qtd_trechos=0):
    with tracer.start_as_current_span("prepara_dados_jurusprudencia") as span:
        batch = []
        trechos = []  # Garante que a variável existe mesmo se não entrar no loop
        for _, juris in jurisprudencia.iloc[inicio:fim].iterrows():
            juris = juris.to_dict()
            for k, v in juris.items():
                if not isinstance(v, str):
                    juris[k] = str(v) if v is not None else ""
            id_juris = juris["KEY"][27:]
            trechos = trata_dados.split_text(juris["EXCERTO"])
            trechos_enunciados = trata_dados.split_text(juris["ENUNCIADO"])
            prepara_trechos(batch, juris, trechos_enunciados, "enunciado_", id_juris)
            prepara_trechos(batch, juris, trechos, "", id_juris)
            qtd_trechos += len(trechos) + len(trechos_enunciados)
        # logger.info(f"Batch preparado com {len(batch)} trechos. Total de trechos: {trechos}")
        span.add_event(f"Batch preparado com {len(batch)} trechos. Total de trechos: {trechos}")
        return batch, qtd_trechos
