# Funções de processamento de dados, split, limpeza, etc.
import logging

import pandas as pd

from src.config.logging_config import tracer
from src.services import trata_dados

logger = logging.getLogger(__name__)


def prepara_trechos(batch, norma, trechos, tipo_trecho, item_id):
    with tracer.start_as_current_span("prepara_trechos_normas") as span:
        for j, trecho in enumerate(trechos):
            batch.append(
                {
                    "id": f"{item_id}_{tipo_trecho}_{j}",
                    "id_norma": f"{item_id}",
                    "key": f"{norma['KEY']}",
                    "tipo": f"{norma['TIPONORMA']}",
                    "titulo": f"{norma['TITULO']}",
                    "trecho": trecho,
                    "unidade_basica_autora": f"{norma['UNIDADEBASICAAUTORA']}",
                    "origem": f"{norma['ORIGEM']}",
                    "num_norma": f"{norma['NUMNORMA']}",
                    "ano_norma": f"{norma['ANONORMA']}",
                    "numero_processo": f"{norma['NUMEROPROCESSO']}",
                    "numero_processo_formatado": f"{norma['NUMEROPROCESSOFORMATADO']}",
                    "assunto": f"{norma['ASSUNTO']}",
                    "data_inicio_vigencia": f"{norma['DATAINICIOVIGENCIA']}",
                    "data_fim_vigencia": f"{norma['DATAFIMVIGENCIA']}",
                    "situacao": f"{norma['SITUACAO']}",
                    "link_btcu": f"{norma['LINKBTCU']}",
                    "arquivo_norma": f"{norma['ARQUIVONORMA']}",
                    "pagina_btcu": f"{norma['PAGINABTCU']}",
                    "tema": f"{norma['TEMA']}",
                    "tags_vce": f"{norma['TAGSVCE']}",
                    "norma_relacionada": f"{norma['NORMARELACIONADA']}",
                    "num_dou": f"{norma['NUMDOU']}",
                    "num_secao_dou": f"{norma['NUMSECAODOU']}",
                    "num_pagina_dou": f"{norma['NUMPAGINADOU']}",
                    "data_dou": f"{norma['DATADOU']}",
                    "infos_gerais": f"{norma['INFOSGERAIS']}",
                    "linkPesquisaIntegrada": f"https://pesquisa.apps.tcu.gov.br/redireciona/norma/{norma['KEY']}",
                    # "trechoVector": embeddings_openai.embed_query(trecho)
                }
            )
        # logger.info(f"{len(trechos)} trechos preparados para o batch (tipo: {tipo_trecho}).")
        span.add_event(f"{len(trechos)} trechos preparados para o batch (tipo: {tipo_trecho}).")


def prepara_dados(dados_normas, inicio, fim, trechos=0):
    with tracer.start_as_current_span("prepara_dados_normas") as span:
        batch = []
        for _, norma in dados_normas[inicio:fim].iterrows():
            valor = norma["DATAFIMVIGENCIA"]
            if (pd.isnull(valor) or len(str(valor).strip()) == 0) and norma["SITUACAO"] != "Revogada expressamente":
                texto_norma = trata_dados.remover_tags_html(norma["TEXTONORMA"])
                texto_anexo = trata_dados.remover_tags_html(norma["TEXTOANEXO"])
                id_ = norma["KEY"].split("-")[1]
                trechos_norma = trata_dados.split_text(texto_norma)
                trechos_anexo = trata_dados.split_text(texto_anexo)
                trechos += len(trechos_norma) + len(trechos_anexo)
                prepara_trechos(batch, norma, trechos_norma, "norma", id_)
                prepara_trechos(batch, norma, trechos_anexo, "anexo", id_)
            else:
                # logger.info(f"Norma {norma['KEY']} revogada.")
                if not pd.isnull(norma["DATAFIMVIGENCIA"]):
                    # print("Data de fim da vigência: ", norma["DATAFIMVIGENCIA"])
                    logger.info(f"Data de fim da vigência: {norma['DATAFIMVIGENCIA']}")
                logger.info(f"Situação: {norma['SITUACAO']}")
        # logger.info(f"Batch preparado com {len(batch)} trechos. Total de trechos: {trechos}")
        span.add_event(f"Batch preparado com {len(batch)} trechos. Total de trechos: {trechos}")
        return batch, trechos
