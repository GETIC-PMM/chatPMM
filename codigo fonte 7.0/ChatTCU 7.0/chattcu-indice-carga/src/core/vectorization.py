"""Funções genéricas de vetorização e embeddings."""

import logging
from dataclasses import dataclass
from typing import Any, Dict, Generator, Optional

from azure.search.documents import SearchClient
from tqdm import tqdm

from src.config.logging_config import tracer

logger = logging.getLogger(__name__)


@dataclass
class VectorizationConfig:
    """Configuração para vetorização de índices."""

    index_name: str
    span_name: str = "create_sections_vector"
    vector_field: str = "trechoVector"
    content_field: str = "trecho"
    id_field: str = "id"
    log_prefix: str = ""


@dataclass
class VectorizationParams:
    """Parâmetros para a função de vetorização."""

    k: int = 5000
    inicio: int = 0
    embeddings_openai: Optional[Any] = None


def create_sections_vector_generic(
    search_config: Dict[str, Any],
    config: VectorizationConfig,
    *,
    k: int = 5000,
    inicio: int = 0,
    embeddings_openai: Optional[Any] = None,
) -> Generator[Dict[str, Any], None, None]:
    """
    Função genérica para criar vetores para trechos de documentos.

    Args:
        search_config: Dict com 'searchservice' e 'search_credential'
        config: Configuração específica da vetorização
        k: Número máximo de resultados
        inicio: Posição inicial para busca
        embeddings_openai: Cliente de embeddings OpenAI

    Yields:
        Dict com id e vetor criado
    """
    searchservice = search_config["searchservice"]
    search_credential = search_config["search_credential"]

    with tracer.start_as_current_span(config.span_name) as span:
        logger.info(
            f"{config.log_prefix}Iniciando vetorização dos trechos do índice " f"'{config.index_name}' (inicio={inicio}, k={k})"
        )

        search_text = "*"
        # Cria o cliente de busca
        search_client = SearchClient(
            endpoint=f"https://{searchservice}.search.windows.net",
            index_name=config.index_name,
            credential=search_credential,
        )

        # Faz a busca no índice
        results = search_client.search(search_text=search_text, top=k, skip=inicio)

        # Cria os vetores para os trechos
        for _, result in tqdm(enumerate(results)):
            # Verifica se o vetor já foi preenchido
            if len(result[config.vector_field]) == 0:
                logger.info(f"{config.log_prefix}A preencher vetor para id={result[config.id_field]}")
                print("A preencher...")

                # Cria o vetor para o trecho
                try:
                    trecho_vector = embeddings_openai.embed_query(result[config.content_field])
                    logger.info(f"{config.log_prefix}Vetor criado para id={result[config.id_field]}")
                    span.add_event(f"Vetor criado para id={result[config.id_field]}")
                    yield {config.id_field: result[config.id_field], config.vector_field: trecho_vector}
                except Exception as e:
                    logger.error(f"{config.log_prefix}Erro ao criar vetor para id={result[config.id_field]}: {e}")
                    span.record_exception(e)
            else:
                logger.info(f"{config.log_prefix}Vetor já preenchido para id={result[config.id_field]}")
                print("Vetor já preenchido.")


def create_jurisprudencia_vectorization_config(index_name: str) -> VectorizationConfig:
    """Cria configuração para vetorização de jurisprudência."""
    return VectorizationConfig(
        index_name=index_name,
        span_name="create_sections_vector_jurisprudencia",
        log_prefix="[JURISPRUDENCIA] ",
    )


def create_normas_vectorization_config(index_name: str) -> VectorizationConfig:
    """Cria configuração para vetorização de normas."""
    return VectorizationConfig(
        index_name=index_name,
        span_name="create_sections_vector_normas",
        log_prefix="[NORMAS] ",
    )


def create_sections_vector_with_config(
    index_name: str,
    search_config: Dict[str, Any],
    config_factory,
    *,
    params: Optional[VectorizationParams] = None,
) -> Generator[Dict[str, Any], None, None]:
    """
    Função comum para criar vetores com configuração específica.

    Args:
        index_name: Nome do índice
        search_config: Dict com 'searchservice' e 'search_credential'
        config_factory: Função que cria a configuração específica
        params: Parâmetros de vetorização (k, inicio, embeddings_openai)

    Yields:
        Dict com id e vetor criado
    """
    if params is None:
        params = VectorizationParams()

    config = config_factory(index_name)
    return create_sections_vector_generic(
        search_config=search_config,
        config=config,
        k=params.k,
        inicio=params.inicio,
        embeddings_openai=params.embeddings_openai,
    )
