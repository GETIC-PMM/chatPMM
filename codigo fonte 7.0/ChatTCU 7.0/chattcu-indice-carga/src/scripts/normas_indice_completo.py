import gc
import logging

import pandas as pd
from tqdm import tqdm

from src.config.logging_config import tracer
from src.core.indice import CsvConfig, cria_indice_generico, inicializar_script, read_csv_generic
from src.core.normas import data_processing_normas, index_normas, vectorization_normas
from src.services import cosmos_service, utils

logger = logging.getLogger(__name__)

# Variáveis globais
LENGTH_SMALL = 1536
LENGTH_LARGE = 3072
LOGGER_NAME = "NORMAS"
INDEX_SEARCH_NAME = "normas"
VALUE_COSMOS_NAME = "NORMA"


def recupera_dados_normas(url, chunksize=300):
    """
    Lê o CSV em chunks, filtra e processa cada chunk, minimizando uso de memória.
    Usa apenas as colunas necessárias e define tipos para otimizar RAM.
    """
    with tracer.start_as_current_span("recupera_dados_normas") as span:
        usecols = [
            "KEY",
            "UNIDADEBASICAAUTORA",
            "ORIGEM",
            "NUMNORMA",
            "ANONORMA",
            "TIPONORMA",
            "NUMEROPROCESSO",
            "NUMEROPROCESSOFORMATADO",
            "TITULO",
            "ASSUNTO",
            "TEXTONORMA",
            "DATAINICIOVIGENCIA",
            "DATAFIMVIGENCIA",
            "SITUACAO",
            "LINKBTCU",
            "TEXTOANEXO",
            "ARQUIVONORMA",
            "PAGINABTCU",
            "TEMA",
            "TAGSVCE",
            "NORMARELACIONADA",
            "NUMDOU",
            "NUMSECAODOU",
            "NUMPAGINADOU",
            "DATADOU",
            "INFOSGERAIS",
        ]
        dtypes = {col: "string" for col in usecols}
        # Ajuste tipos se necessário (exemplo: ANONORMA pode ser Int32)
        if "ANONORMA" in dtypes:
            dtypes["ANONORMA"] = "Int32"
        chunk_iter = pd.read_csv(
            url, delimiter="|", header=0, chunksize=chunksize, usecols=usecols, dtype=dtypes, low_memory=False
        )
        for chunk in chunk_iter:
            filtered = chunk[(chunk["UNIDADEBASICAAUTORA"] == "[SEGECEX]") | (chunk["UNIDADEBASICAAUTORA"] == "[TCU]")]
            if not filtered.empty:
                filtered = filtered.fillna("")
                yield filtered
            del chunk
            del filtered
            import gc

            gc.collect()


def indexa_normas_main(dados_normas_recuperado, searchservice, search_credential):
    with tracer.start_as_current_span("indexa_normas_main"):
        # Tamanho do lote para indexação
        k = 300
        # Índice inicial do lote
        inicio = 0
        # Índice final do lote
        fim = inicio + k
        # Total de registros a serem indexados
        total = len(dados_normas_recuperado)
        # Preenche valores nulos com string vazia
        dados_normas_recuperado = dados_normas_recuperado.fillna("")
        # Contador de trechos indexados
        trechos = 0

        logger.info("Iniciando...")

        # Loop para processar e indexar os dados em lotes
        while fim < total:
            # logger.info(f"Processando lote: {inicio} a {fim}")

            # Prepara os dados do lote
            dados, trechos = data_processing_normas.prepara_dados(dados_normas_recuperado, inicio, fim, trechos)
            # logger.info('Dados preparados.')

            # Indexa o lote no Azure Search
            index_normas.popula_indice_normas(INDEX_SEARCH_NAME, dados, searchservice, search_credential)
            # Atualiza o início para o próximo lote
            inicio = fim
            # Atualiza o fim para o próximo lote
            fim = fim + k

        # Processa o restante dos dados que não completam um lote inteiro
        if inicio < total:
            # logger.info(f"Processando lote final: {inicio} a {total}")
            # Prepara os dados restantes
            dados, trechos = data_processing_normas.prepara_dados(dados_normas_recuperado, inicio, total, trechos)
            # Indexa os dados restantes
            index_normas.popula_indice_normas(INDEX_SEARCH_NAME, dados, searchservice, search_credential)

        return trechos


# Cria vetores para o índice de normas (Inativa)
def cria_vetores_main(searchservice, search_credential):
    with tracer.start_as_current_span("cria_vetores_main"):
        k = 500
        # k=1
        # inicio = 0
        inicio = 20000
        # for i in tqdm(range(100)):
        for _ in tqdm(range(100)):
            fim = inicio + k
            logger.info(f"Processando vetores: {inicio} a {fim}")
            search_config = {"searchservice": searchservice, "search_credential": search_credential}
            sections = vectorization_normas.create_sections_vector(INDEX_SEARCH_NAME, search_config, inicio=inicio, k=k)
            index_normas.popula_indice_vector(sections, INDEX_SEARCH_NAME, searchservice, search_credential)
            inicio = fim


# Para normas
def cria_indice_main_normas(ambiente, search_credential, index_client):
    """
    Cria o índice de normas no Azure Search.
    """
    with tracer.start_as_current_span("cria_indice_main_normas"):
        indice_config = {
            "index_name": INDEX_SEARCH_NAME,
            "span_name": "cria_indice_main_normas",
            "create_index_func": index_normas.cria_index_normas,
            "populate_index_func": index_normas.popula_indice_normas,
            "prepare_data_func": data_processing_normas.prepara_dados,
            "data_recovery_func": recupera_dados_normas,
            "url_attribute": "url_normas",
            "log_prefix": "[NORMAS] ",
        }
        return cria_indice_generico(
            ambiente=ambiente, search_credential=search_credential, index_client=index_client, indice_config=indice_config
        )


def main():
    # Use common initialization function
    _, _, _,ambiente, search_credential, index_client, span, start_time = inicializar_script(LOGGER_NAME, "main_normas")

    with span:
        logger.info(f"data {utils.ultima_modificacao_arquivo(ambiente.url_normas)}")
        # Função para criar o índice
        cria_indice_main_normas(ambiente, search_credential, index_client)

        # Atualiza a data de atualização do agente no Cosmos DB
        cosmos_service.acao_atualiza_cosmos(
            ambiente=ambiente,
            value_cosmos_name=VALUE_COSMOS_NAME,
            data_atualizacao=utils.ultima_modificacao_arquivo(ambiente.url_normas),
        )

        span.add_event(f"[{LOGGER_NAME}] Ação de atualização no Cosmos DB concluída")

        utils.tempo_execucao(start_time, LOGGER_NAME)


if __name__ == "__main__":
    main()
