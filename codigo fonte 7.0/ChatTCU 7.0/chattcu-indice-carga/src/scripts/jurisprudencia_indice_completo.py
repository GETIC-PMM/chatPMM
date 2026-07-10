import gc
import logging

import pandas as pd

import src.core.jurisprudencia.data_processing_jurisprudencia as data_processing_juris
import src.core.jurisprudencia.index_jurisprudencia as index_juris
from src.config.logging_config import tracer
from src.core.indice import CsvConfig, cria_indice_generico, inicializar_script, read_csv_generic
from src.services import cosmos_service, utils

logger = logging.getLogger(__name__)

# Variáveis globais da aplicação
LENGTH_SMALL = 1536
LENGTH_LARGE = 3072
LOGGER_NAME = "JURISPRUDENCIA"
INDEX_SEARCH_NAME = "jurisprudencia_selecionada"
VALUE_COSMOS_NAME = "JURISPRUDENCIA"


# def recupera_dados_jurisprudencia(url, chunksize=200):
#     """
#     Lê o CSV em chunks, filtra e processa cada chunk, minimizando uso de memória.
#     Usa apenas as colunas necessárias e define tipos para otimizar RAM.
#     """
#     with tracer.start_as_current_span("recupera_dados_jurisprudencia"):
#         # Diagnóstico: mostra as colunas reais do CSV antes de tentar ler em chunks
#         colunas_csv = pd.read_csv(url, delimiter="|", header=0, nrows=0).columns.tolist()

#         usecols = colunas_csv  # Usa todas as colunas presentes
#         dtypes = {col: "string" for col in usecols}

#         csv_config = CsvConfig(usecols=usecols, chunksize=chunksize, dtypes=dtypes)

#         for chunk in read_csv_generic(url, csv_config):
#             chunk = chunk.fillna("")
#             # logger.info(f"Dimensão do chunk: {chunk.shape}")
#             yield chunk
#             del chunk
#             gc.collect()


def recupera_dados_jurisprudencia(url, chunksize=200):
    """
    Lê o CSV em chunks, filtra e processa cada chunk, minimizando uso de memória.
    Usa apenas as colunas necessárias e define tipos para otimizar RAM.
    """
    with tracer.start_as_current_span("recupera_dados_jurisprudencia") as span:
        # Diagnóstico: mostra as colunas reais do CSV antes de tentar ler em chunks
        colunas_csv = pd.read_csv(url, delimiter="|", header=0, nrows=0).columns.tolist()

        usecols = colunas_csv  # Usa todas as colunas presentes
        dtypes = {col: "string" for col in usecols}
        chunk_iter = pd.read_csv(
            url, delimiter="|", header=0, chunksize=chunksize, usecols=usecols, dtype=dtypes, low_memory=False
        )
        for chunk in chunk_iter:
            chunk = chunk.fillna("")
            # logger.info(f"Dimensão do chunk: {chunk.shape}")
            yield chunk
            del chunk
            import gc

            gc.collect()


def indexa_jurisprudencia_main(dados_jurisprudencia_recuperado, searchservice, search_credential):
    with tracer.start_as_current_span("indexa_jurisprudencia_main"):
        # Tamanho do lote para indexação
        k = 300
        # Índice inicial do lote
        inicio = 0
        # Índice final do lote
        fim = inicio + k
        # Total de registros a serem indexados
        total = len(dados_jurisprudencia_recuperado)
        # Preenche valores nulos com string vazia
        dados_jurisprudencia_recuperado = dados_jurisprudencia_recuperado.fillna("")
        # Contador de trechos indexados
        trechos = 0

        logger.info("Iniciando...")

        # Loop para processar e indexar os dados em lotes
        while fim < total:
            # logger.info(f"Processando lote: {inicio} a {fim}")

            # Prepara os dados do lote
            dados, trechos = data_processing_juris.prepara_dados(dados_jurisprudencia_recuperado, inicio, fim, trechos)
            # logger.info('Dados preparados.')

            # Indexa o lote no Azure Search
            index_juris.popula_indice_jurisprudencia(INDEX_SEARCH_NAME, dados, searchservice, search_credential)
            # Atualiza o início para o próximo lote
            inicio = fim
            # Atualiza o fim para o próximo lote
            fim = fim + k

        # Processa o restante dos dados que não completam um lote inteiro
        if inicio < total:
            # logger.info(f"Processando lote final: {inicio} a {total}")
            # Prepara os dados restantes
            dados, trechos = data_processing_juris.prepara_dados(dados_jurisprudencia_recuperado, inicio, total, trechos)
            # Indexa os dados restantes
            index_juris.popula_indice_jurisprudencia(INDEX_SEARCH_NAME, dados, searchservice, search_credential)

        return trechos


# def cria_indice_main(ambiente, search_credential, index_client):
#     """
#     Cria o índice no Azure Search se não existir.
#     """
#     with tracer.start_as_current_span("cria_indice_main"):
#         # Apaga o índice se já existir
#         index_client.delete_index(INDEX_SEARCH_NAME)
#         logger.info(f"Índice '{INDEX_SEARCH_NAME}' apagado, se existia.")

#         # Cria ou recria o índice
#         index_juris.cria_index_jurisprudencia(INDEX_SEARCH_NAME, ambiente.searchservice, search_credential)
#         logger.info(f"Índice '{INDEX_SEARCH_NAME}' criado/recriado.")

#         # Baixa e filtra os dados e já indexa chunk a chunk
#         trechos = 0
#         chunk_count = 0  # para teste
#         for chunk in recupera_dados_jurisprudencia(ambiente.url_jurisprudencia):
#             dados, trechos = data_processing_juris.prepara_dados(chunk, 0, len(chunk), trechos)
#             index_juris.popula_indice_jurisprudencia(INDEX_SEARCH_NAME, dados, ambiente.searchservice, search_credential)
#             if ambiente.test_mode:
#                 chunk_count += 1  # para teste
#                 if chunk_count >= 2:  # para teste
#                     break  # para teste
#         logger.info(f"Trechos indexados: {trechos}")


def cria_indice_main_jurisprudencia(ambiente, search_credential, index_client):
    """
    Cria o índice de jurisprudência no Azure Search.
    """
    with tracer.start_as_current_span("cria_indice_main_jurisprudencia"):
        indice_config = {
            "index_name": INDEX_SEARCH_NAME,
            "span_name": "cria_indice_main_jurisprudencia",
            "create_index_func": index_juris.cria_index_jurisprudencia,
            "populate_index_func": index_juris.popula_indice_jurisprudencia,
            "prepare_data_func": data_processing_juris.prepara_dados,
            "data_recovery_func": recupera_dados_jurisprudencia,
            "url_attribute": "url_jurisprudencia",
            "log_prefix": "[JURISPRUDENCIA] ",
        }
        return cria_indice_generico(
            ambiente=ambiente, search_credential=search_credential, index_client=index_client, indice_config=indice_config
        )


def main():
    # Use common initialization function
    _, _, _,ambiente, search_credential, index_client, span, start_time = inicializar_script(LOGGER_NAME, "main_jurisprudencia")

    with span:
        logger.info(f"data {utils.ultima_modificacao_arquivo(ambiente.url_jurisprudencia)}")
        # Função para criar o índice
        cria_indice_main_jurisprudencia(ambiente, search_credential, index_client)

        # Atualiza a data de atualização do agente no Cosmos DB
        cosmos_service.acao_atualiza_cosmos(
            ambiente=ambiente,
            value_cosmos_name=VALUE_COSMOS_NAME,
            data_atualizacao=utils.ultima_modificacao_arquivo(ambiente.url_jurisprudencia),
        )

        span.add_event(f"[{LOGGER_NAME}] Ação de atualização no Cosmos DB concluída")

        utils.tempo_execucao(start_time, LOGGER_NAME)


if __name__ == "__main__":
    main()
