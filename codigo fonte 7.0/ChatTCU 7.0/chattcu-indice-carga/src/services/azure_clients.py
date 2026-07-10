import logging
import os
import uuid

from azure.identity import get_bearer_token_provider
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from langchain_openai import AzureOpenAIEmbeddings
from openai import APIStatusError

from src.config.env import get_apim_openai_api_base, get_apim_openai_api_key, get_profile
from src.config.logging_config import tracer
from src.services.auth import get_azure_credential

logger = logging.getLogger(__name__)


def _get_api_version_and_deployment(profile: str, index_name: str = None):
    """
    Retorna api-version e deployment conforme o profile e index_name.

    Replica a lógica do outro app: cada índice pode ter combinação específica.
    """
    if profile == "local":
        # Local: use versão padrão 2023-12-01-preview com text-embedding-3-large
        return "2023-12-01-preview", "text-embedding-3-large"

    # Dev/Prod via APIM: normalizar versão por índice
    # Padrão: 2024-06-01 para APIM
    default_api_version = "2024-06-01"
    default_deployment = "text-embedding-3-large"

    # Se index_name for fornecido, pode fazer override específico
    # Por enquanto, padrão único para todos os índices APIM
    return default_api_version, default_deployment


def configura_embeddings(api_version, endpoint, index_name: str = None):
    """
    Configura AzureOpenAIEmbeddings com suporte a APIM (dev/prod) e AAD (local).

    Args:
        api_version: versão da API (pode ser sobrescrita por profile/index_name)
        endpoint: endpoint (pode ser sobrescrita por profile)
        index_name: nome do índice (para lógica condicional por índice)
    """
    with tracer.start_as_current_span("configura_embeddings") as span:
        search_credential = get_azure_credential(exclude_interactive_browser_credential=False)
        profile = get_profile()

        # Determina api-version e deployment conforme profile/index
        resolved_api_version, deployment = _get_api_version_and_deployment(profile, index_name)

        logger.info("Profile=%s, index=%s => api_version=%s deployment=%s", profile, index_name, resolved_api_version, deployment)

        # LOCAL: mantém comportamento atual (AAD)
        if profile == "local":
            scope = "https://cognitiveservices.azure.com/.default"
            token_provider = get_bearer_token_provider(search_credential, scope)
            embeddings_openai = AzureOpenAIEmbeddings(
                openai_api_version=resolved_api_version,
                azure_endpoint=endpoint,
                deployment=deployment,
                azure_ad_token_provider=token_provider,
                max_retries=2,
                request_timeout=30,
            )
            logger.info(
                "Embeddings via AAD (local). endpoint=%s api_version=%s deployment=%s", endpoint, resolved_api_version, deployment
            )
            span.add_event(f"Embeddings AAD: {endpoint}")
            return embeddings_openai, search_credential

        # DEV/PROD: APIM + API KEY
        apim_base = get_apim_openai_api_base()
        apim_key = get_apim_openai_api_key()
        if not apim_base or not apim_key:
            raise RuntimeError(
                "APIM OpenAI não configurado para profile não-local. "
                "Verifique APIM_OPENAI_API_BASE e segredo APIM-OPENAI-API-KEY."
            )

        # Headers obrigatórios para APIM (replicam app que funciona)
        default_headers = {
            "usuario": os.environ.get("APIM_USUARIO", f"indice-carga-{index_name or 'default'}"),
            "desenvol": str(profile == "dev").lower(),
            "execution_id": str(uuid.uuid4()),
        }

        embeddings_openai = AzureOpenAIEmbeddings(
            openai_api_version=resolved_api_version,
            azure_endpoint=apim_base,
            deployment=deployment,
            api_key=apim_key,
            default_headers=default_headers,
            max_retries=2,
            request_timeout=30,
        )

        # Health check para falhar no início se APIM/backend inválido
        try:
            logger.info("Executando health check APIM...")
            embeddings_openai.embed_query("healthcheck")
            logger.info(
                "Embeddings via APIM OK. profile=%s base=%s api_version=%s deployment=%s",
                profile,
                apim_base,
                resolved_api_version,
                deployment,
            )
            span.add_event(f"Embeddings APIM OK: {apim_base}")
        except APIStatusError as e:
            status_code = getattr(e, "status_code", None)
            message = getattr(e, "message", str(e))
            logger.error("APIM retornou erro no health check. status=%s message=%s", status_code, message)
            span.record_exception(e)
            raise RuntimeError(
                f"APIM health check falhou com status {status_code}. "
                f"Verifique configuração de api-version ({resolved_api_version}), "
                f"deployment ({deployment}), headers e APIM policies."
            ) from e
        except Exception as e:
            logger.exception("Falha no health check APIM de embeddings: %s", e)
            span.record_exception(e)
            raise

        return embeddings_openai, search_credential


def metricas_indice_azure_search(searchservice, search_credential, index_client, index_name):
    with tracer.start_as_current_span("metricas_indice_azure_search") as span:
        try:
            index = index_client.get_index(index_name)
            field_count = len(index.fields) if hasattr(index, "fields") else None
            search_client = SearchClient(
                endpoint=f"https://{searchservice}.search.windows.net/",
                index_name=index_name,
                credential=search_credential,
            )
            document_count = search_client.get_document_count()
            logger.info(f"Métricas do índice '{index_name}':")
            logger.info(f"- Número de documentos: {document_count}")
            logger.info(f"- Número de campos: {field_count}")
            span.add_event(f"Métricas coletadas: docs={document_count}, campos={field_count}")
            return {"document_count": document_count, "field_count": field_count}
        except Exception as e:
            logger.error(f"Erro ao obter métricas do índice '{index_name}': {e}")
            span.record_exception(e)
            return None


def cria_index_client(searchservice, search_credential):
    """Função adaptada para lidar com limitações de permissão"""
    try:
        index_client = SearchIndexClient(endpoint=f"https://{searchservice}.search.windows.net/", credential=search_credential)
        return index_client
    except Exception as e:
        logger.error(f"Erro ao criar o índice client: {e}")
        return None


def carrega_componentes_azure(ambiente):
    """
    Carrega e verifica os componentes do Azure necessários para o script.
    """
    with tracer.start_as_current_span("carrega_componentes_azure") as span:
        _, search_credential = configura_embeddings(ambiente.api_version, ambiente.endpoint)
        span.add_event("Embeddings e credencial criados")

        index_client = cria_index_client(ambiente.searchservice, search_credential)
        span.add_event("Conexão com Azure Search verificada")

        if index_client is None:
            logger.error("Não foi possível conectar ao Azure Search. index_client é None.")
            return None

        span.add_event("Componentes do Azure verificados")
        return search_credential, index_client
