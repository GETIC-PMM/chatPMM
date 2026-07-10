import logging

from azure.identity import DefaultAzureCredential

logger = logging.getLogger(__name__)


def get_azure_credential(**kwargs):
    """Retorna uma instância de Azure credential (DefaultAzureCredential).

    - Sem kwargs: retorna um DefaultAzureCredential cacheado.
    - Com kwargs: cria uma nova instância (não cacheada) usando os kwargs fornecidos.
    """
    if not kwargs:
        if not hasattr(get_azure_credential, "_cached"):
            try:
                get_azure_credential._cached = DefaultAzureCredential()
                logger.info("Azure credential inicializada (DefaultAzureCredential)")
            except Exception as e:
                logger.warning(f"Falha ao inicializar DefaultAzureCredential: {e}")
                get_azure_credential._cached = None
        return get_azure_credential._cached

    # Se houver parâmetros, não cacheie pois comportamento pode variar
    try:
        cred = DefaultAzureCredential(**kwargs)
        logger.info("Azure credential criada com parâmetros: %s", kwargs)
        return cred
    except Exception as e:
        logger.warning(f"Falha ao inicializar DefaultAzureCredential com kwargs {kwargs}: {e}")
        return None
