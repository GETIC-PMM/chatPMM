import logging
import time
import traceback
from dataclasses import dataclass
from typing import Any, Dict, Generator, Optional

import pandas as pd
from azure.search.documents import SearchClient
from azure.search.documents.indexes.models import (
    SearchIndex,
    SemanticConfiguration,
    SemanticField,
    SemanticPrioritizedFields,
    SemanticSearch,
)

from src.config.env import AmbienteConfig  # Added import
from src.config.logging_config import tracer
from src.services import azure_clients  # Added import
from src.services import utils  # Added import

logger = logging.getLogger(__name__)


@dataclass
class CsvConfig:
    """Configuração para leitura de arquivos CSV."""

    usecols: Optional[list] = None
    chunksize: int = 1000
    dtypes: Optional[Dict[str, Any]] = None
    delimiter: str = "|"


def read_csv_generic(url: str, config: CsvConfig) -> Generator[pd.DataFrame, None, None]:
    """
    Lê um arquivo CSV em chunks usando a configuração fornecida.

    Args:
        url: URL ou caminho do arquivo CSV
        config: Configuração de leitura do CSV

    Yields:
        DataFrame: Chunk do CSV lido
    """
    try:
        yield from pd.read_csv(
            url, delimiter=config.delimiter, usecols=config.usecols, chunksize=config.chunksize, dtype=config.dtypes
        )
    except Exception as e:
        logger.error(f"Erro ao ler CSV {url}: {e}")
        raise


def _create_and_setup_index(ambiente, search_credential, index_client, indice_config):
    """Cria ou recria o índice no Azure Search."""
    index_name = indice_config["index_name"]
    log_prefix = indice_config.get("log_prefix", "")

    # Apaga o índice se já existir
    index_client.delete_index(index_name)
    logger.info(f"{log_prefix}Índice '{index_name}' apagado, se existia.")

    # Cria ou recria o índice
    indice_config["create_index_func"](index_name, ambiente.searchservice, search_credential)
    logger.info(f"{log_prefix}Índice '{index_name}' criado/recriado.")


def _process_data_chunks(ambiente, search_credential, indice_config):
    """Processa e indexa os chunks de dados."""
    index_name = indice_config["index_name"]
    log_prefix = indice_config.get("log_prefix", "")
    url_attribute = indice_config.get("url_attribute", "url")

    trechos = 0
    chunk_count = 0  # para teste
    logger.info(f"AMBIENTE TESTE: {ambiente.test_mode}")
    url = getattr(ambiente, url_attribute)
    for chunk in indice_config["data_recovery_func"](url):
        dados, trechos = indice_config["prepare_data_func"](chunk, 0, len(chunk), trechos)
        indice_config["populate_index_func"](index_name, dados, ambiente.searchservice, search_credential)
        if ambiente.test_mode:
            chunk_count += 1  # para teste
            if chunk_count >= 2:  # para teste
                break  # para teste

    logger.info(f"{log_prefix}Trechos indexados: {trechos}")


def cria_indice_generico(ambiente, search_credential, index_client, indice_config):
    """
    Cria ou recria um índice no Azure Search e popula com dados.
    Args:
        ambiente: Ambiente de execução com atributos como searchservice e test_mode.
        search_credential: Credenciais para acessar o serviço de busca.
        index_client: Cliente do Azure Search para manipulação de índices.
        indice_config: Configurações do índice, incluindo nome, URL e funções de criação, recuperação e indexação.
    """
    with tracer.start_as_current_span(indice_config["span_name"]):
        _create_and_setup_index(ambiente, search_credential, index_client, indice_config)
        _process_data_chunks(ambiente, search_credential, indice_config)


def criar_ou_atualizar_indice_comum(index_client, index_name, fields, semantic_title_field_name, semantic_content_field_names):
    """
    Cria ou atualiza um índice de pesquisa com configuração semântica comum.

    Args:
        index_client: Cliente do Azure Search Index.
        index_name: Nome do índice.
        fields: Lista de campos do índice.
        semantic_title_field_name: Nome do campo de título para a configuração semântica.
        semantic_content_field_names: Lista de nomes de campos de conteúdo para a configuração semântica.
    """
    # Build prioritized fields
    title_field = SemanticField(field_name=semantic_title_field_name) if semantic_title_field_name else None
    content_fields = [SemanticField(field_name=name) for name in semantic_content_field_names]

    # Use nome específico para cada índice
    if index_name == "normas":
        semantic_config_name = "normas-semantic-config"
    elif index_name == "jurisprudencia_selecionada":
        semantic_config_name = "jurisprudencia_selecionada-semantic-config"
    else:
        semantic_config_name = f"{index_name}-semantic-config"

    semantic_config = SemanticConfiguration(
        name=semantic_config_name,
        prioritized_fields=SemanticPrioritizedFields(
            title_field=title_field,
            content_fields=content_fields,
        ),
    )

    index = SearchIndex(
        name=index_name,
        fields=fields,
        semantic_search=SemanticSearch(configurations=[semantic_config]),
    )

    with tracer.start_as_current_span(f"create_or_update_index_{index_name}") as span:
        result = index_client.create_or_update_index(index)
        logger.info(f"Índice '{result.name}' criado/atualizado com sucesso.")
        span.add_event(f"Índice '{result.name}' criado/atualizado.")
    return result


def criar_indice_com_configuracao_comum(index_client, index_name, fields, semantic_content_field_names):
    """
    Cria índice com configuração semântica padrão, removendo duplicação entre normas e jurisprudência.

    Args:
        index_client: Cliente do Azure Search Index.
        index_name: Nome do índice.
        fields: Lista de campos do índice.
        semantic_content_field_names: Lista de nomes de campos de conteúdo.
    """
    # Use the common function to create/update the index
    criar_ou_atualizar_indice_comum(index_client, index_name, fields, None, semantic_content_field_names)  # No title field


def inicializar_script(logger_name: str, span_name: str):
    """
    Realiza a inicialização comum para scripts de criação de índice.

    Args:
        logger_name: Nome do logger para o script.
        span_name: Nome do span para tracing.

    Returns:
        Tuple: (ambiente_config, search_credential, index_client, span)
    """
    start_time = time.time()
    ambiente = AmbienteConfig()
    # Corrigir uso do tracer: usar 'with ... as span:'
    with tracer.start_as_current_span("inicializar_script") as span:
        span.add_event(f"[{logger_name}] Início do script")
        logger.info(f"[{logger_name}] Iniciando o script...")
        utils.write_cron_log(f"[{logger_name}] Iniciando o script")
        search_credential, index_client = azure_clients.carrega_componentes_azure(ambiente)
        chattcu_object_id = ambiente.chattcu_object_id
        chattcu_client_secret = ambiente.chattcu_client_secret
        chattcu_base_url = ambiente.chattcu_base_url
    return chattcu_object_id, chattcu_client_secret, chattcu_base_url, ambiente, search_credential, index_client, span, start_time


def criar_search_client_comum(searchservice: str, index_name: str, search_credential: Any) -> SearchClient:
    """
    Cria uma instância comum do SearchClient.

    Args:
        searchservice: Nome do serviço de busca do Azure.
        index_name: Nome do índice.
        search_credential: Credencial de busca do Azure.

    Returns:
        SearchClient: Instância do cliente de busca.
    """
    return SearchClient(
        endpoint=f"https://{searchservice}.search.windows.net/",
        index_name=index_name,
        credential=search_credential,
    )


def processar_lote_documentos_comum(search_client, docs, desc, index_name=None):
    """
    Processa um lote de documentos para upload no Azure Search.

    Args:
        search_client: Cliente do Azure Search.
        docs: Lista de documentos para upload.
        desc: Descrição do lote para logging.
        index_name: Nome do índice (opcional, usado apenas para logging detalhado).

    Returns:
        int: Número de documentos processados com sucesso (para jurisprudência) ou None (para normas).
    """
    try:
        results = search_client.upload_documents(documents=docs)
        # Para jurisprudência, retorna contagem de sucessos
        if hasattr(results, "__iter__") and all(hasattr(r, "succeeded") for r in results):
            succeeded = sum(1 for r in results if r.succeeded)
            return succeeded
        # Para normas, apenas executa o upload sem retorno
        return None
    except Exception as e:
        if index_name:
            logger.error(f"Erro ao fazer upload de documentos {desc} para o índice '{index_name}': {e}")
        else:
            logger.error(f"Erro ao indexar {desc}: {e}")
        logger.error(f"Batch problemático {desc}: {docs}")
        logger.error(traceback.format_exc())
        if index_name:  # Para normas, re-raise a exceção
            raise
        return 0  # Para jurisprudência, retorna 0
