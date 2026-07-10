import logging
import os

from azure.keyvault.secrets import SecretClient
from dotenv import load_dotenv

from src.services import utils
from src.services.auth import get_azure_credential

logger = logging.getLogger(__name__)

tracer = utils.get_tracer()

VAULT_URL_DEV = "https://kv-chattcu-dev.vault.azure.net/"
VAULT_URL_PROD = "https://kv-chattcu-prod.vault.azure.net"
SECRET_NAME_APPLICATIONINSIGHTS_CONNECTION_STRING = "APPLICATIONINSIGHTS-CONNECTION-STRING"
SECRET_NAME_AZURE_COSMOS_CONNECT_STR = "AZURE-COSMOS-CONNECT-STR"
SECRET_NAME_CHATTU_CLIENT_SECRET = "CHATTCU-INDICE-CARGA-CLIENT-SECRET"
SECRET_NAME_CHATTCU_INDICE_CARGA_CLIENT_ID = "CHATTCU-INDICE-CARGA-CLIENT-ID"
SECRET_NAME_URL_BASE_CHAT_TCU = "URL-BASE-CHAT-TCU"

SECRET_NAME_APIM_OPENAI_API_KEY = "APIM-OPENAI-API-KEY"
APIM_OPENAI_API_BASE_DEV_DEFAULT = "https://apim-tcu-ai-dev.azure-api.net"
APIM_OPENAI_API_BASE_PROD_DEFAULT = "https://apim-tcu-ai.azure-api.net"

# Variáveis de ambiente para configuração do Azure Search
SEARCHSERVICE_PROD = "srch-chattcu-eastus-002"
SEARCHSERVICE_DEV = "srch-chattcu-dev"

DEFAULT_API_VERSION = "2023-12-01-preview"
DEFAULT_ENDPOINT = "https://openai-tcu-dev-eastus-001.openai.azure.com/"

URL_NORMAS = "https://sites.tcu.gov.br/dados-abertos/normas/arquivos/norma.csv"
URL_JURISPRUDENCIA = (
    "https://sites.tcu.gov.br/dados-abertos/jurisprudencia/arquivos/jurisprudencia-selecionada/jurisprudencia-selecionada.csv"
)

default_cosmos_str = os.environ.get("AZURE_COSMOS_CONNECT_STR")

TEST_MODE = os.environ.get("TEST_MODE", "False")

ENV_LOCAL_PATH = os.path.join(os.getcwd(), ".env.local")

REQUEST_TEMPO_LEITURA_PADRAO_SEGUNDOS = 3600


# Carrega .env.local se existir
def load_env_local_if_exists():
    """
    Carrega o .env.local se existir no diretório atual.
    """
    if os.path.exists(ENV_LOCAL_PATH):
        # Não sobrescreve variáveis de ambiente já definidas (ex: durante testes)
        load_dotenv(dotenv_path=ENV_LOCAL_PATH, override=False)
        if tracer:
            with tracer.start_as_current_span("load_env_local_if_exists") as span:
                span.add_event("Variáveis do .env.local carregadas.")
    else:
        if tracer:
            with tracer.start_as_current_span("load_env_local_if_exists") as span:
                span.add_event(".env.local não encontrado. Variáveis de ambiente do sistema serão usadas.")


def get_profile():
    """Busca o valor da variável de ambiente PROFILE. Default: 'production'"""
    # NÃO chame load_env_local_if_exists() aqui para evitar cache e permitir monkeypatch funcionar corretamente em testes
    with tracer.start_as_current_span("get_profile") as span:
        profile = os.environ.get("PROFILE", "production").lower()
        # Normaliza "prod" para "production" para compatibilidade
        if profile == "prod":
            profile = "production"
        logger.info(f"PROFILE detectado: {profile}")
        span.add_event(f"PROFILE detectado: {profile}")
        return profile


# Função para carregar variáveis do .env.local se PROFILE=local
def load_env_if_local():
    with tracer.start_as_current_span("load_env_if_local") as span:
        if get_profile() == "local":
            load_dotenv(dotenv_path=os.path.join(os.getcwd(), ".env.local"), override=False)
            # logger.info("Variáveis do .env.local carregadas.")
            span.add_event("Variáveis do .env.local carregadas.")


def load_env_profile():
    """
    Carrega as variáveis de ambiente corretas de acordo com o PROFILE.
    Deve ser chamada uma única vez na inicialização da aplicação principal.
    """
    with tracer.start_as_current_span("load_env_profile") as span:
        profile = get_profile()
        if profile == "local":
            load_dotenv(dotenv_path=os.path.join(os.getcwd(), ".env.local"), override=False)
            # logger.info("Variáveis do .env.local carregadas.")
            span.add_event("Variáveis do .env.local carregadas.")
        else:
            # Carrega o .env padrão se existir (opcional)
            load_dotenv(override=False)
            # logger.info("Variáveis do .env padrão carregadas.")
            span.add_event("Variáveis do .env padrão carregadas.")


# Funções para obter variáveis de ambiente, priorizando .env.local se local
def get_search_service():
    with tracer.start_as_current_span("get_search_service") as span:
        profile = get_profile()
        if profile == "local":
            if "SEARCHSERVICE_DEV" in os.environ:
                value = os.environ["SEARCHSERVICE_DEV"]
            else:
                value = SEARCHSERVICE_DEV
            logger.info(f"Ambiente local: usando SEARCHSERVICE_DEV = {value}")
            span.add_event(f"SEARCHSERVICE_DEV usado: {value}")
        elif profile == "dev":
            value = SEARCHSERVICE_DEV
            logger.info(f"Ambiente dev: usando SEARCHSERVICE_DEV = {value}")
            span.add_event(f"SEARCHSERVICE_DEV usado: {value}")
        elif profile == "production":
            if "SEARCHSERVICE_PROD" in os.environ:
                value = os.environ["SEARCHSERVICE_PROD"]
            else:
                value = SEARCHSERVICE_PROD
            logger.info(f"Ambiente de produção: usando SEARCHSERVICE_PROD = {value}")
            span.add_event(f"SEARCHSERVICE_PROD usado: {value}")
        else:
            # fallback para prod se não reconhecer o profile
            value = SEARCHSERVICE_PROD
            logger.info(f"Ambiente não reconhecido ({profile}): usando SEARCHSERVICE_PROD = {value}")
            span.add_event(f"SEARCHSERVICE_PROD usado (fallback): {value}")
        return value


def get_api_version():
    with tracer.start_as_current_span("get_api_version") as span:
        load_env_local_if_exists()
        value = os.environ.get("API_VERSION", DEFAULT_API_VERSION)
        # logger.info(f"API_VERSION usado: {value}")
        span.add_event(f"API_VERSION usado: {value}")
        return value


def get_endpoint():
    with tracer.start_as_current_span("get_endpoint") as span:
        load_env_local_if_exists()
        value = os.environ.get("ENDPOINT", DEFAULT_ENDPOINT)
        # logger.info(f"ENDPOINT usado: {value}")
        span.add_event(f"ENDPOINT usado: {value}")
        return value


def get_url_normas():
    with tracer.start_as_current_span("get_url_normas") as span:
        load_env_local_if_exists()
        value = os.environ.get("URL_NORMAS", URL_NORMAS)
        # logger.info(f"URL_NORMAS usado: {value}")
        span.add_event(f"URL_NORMAS usado: {value}")
        return value


def get_url_jurisprudencia():
    with tracer.start_as_current_span("get_url_juris") as span:
        load_env_local_if_exists()
        value = os.environ.get("URL_JURISPRUDENCIA", URL_JURISPRUDENCIA)
        # logger.info(f"URL_JURISPRUDENCIA usado: {value}")
        span.add_event(f"URL_JURISPRUDENCIA usado: {value}")
        return value


def get_applicationinsights_connection_string():
    """
    Retorna a connection string do Application Insights.
    - Se local, retorna None.
    - Se dev, busca do Key Vault DEV.
    - Se prod, busca do Key Vault PROD.
    - Se falhar, apenas avisa nos logs (não trava o container).
    """
    with tracer.start_as_current_span("get_applicationinsights_connection_string") as span:
        # Garantir que .env.local seja carregado antes de decidir entre dev/prod
        load_env_local_if_exists()
        profile = get_profile()
        if profile == "local":
            span.add_event("Ambiente local: não retorna connection string do Application Insights.")
            return None
        try:
            secret_value = _get_secret_from_vault(SECRET_NAME_APPLICATIONINSIGHTS_CONNECTION_STRING)
            if secret_value:
                span.add_event("Connection string do Application Insights obtida do Key Vault.")
                return secret_value
            span.add_event("Application Insights Connection String não obtida. Continuando sem telemetria.")
            return None
        except Exception as e:
            span.record_exception(e)
            logger.warning(f"Não foi possível obter Application Insights Connection String do Key Vault: {e}")
            span.add_event("Application Insights Connection String não obtida. Continuando sem telemetria.")
            return None


def get_cosmos_connect_str():
    """
    Retorna a string de conexão do Cosmos DB.
    - Se houver no ambiente, usa essa variável.
    - Senão, busca do Key Vault baseado no profile.
    - Se falhar, apenas avisa nos logs (não trava o container).
    """
    with tracer.start_as_current_span("get_cosmos_connect_str") as span:
        load_env_local_if_exists()
        value = os.environ.get("AZURE_COSMOS_CONNECT_STR", default_cosmos_str)
        if value:
            span.add_event(f"Cosmos connect string obtida do ambiente: {value}")
            return value
        try:
            secret_value = _get_secret_from_vault(SECRET_NAME_AZURE_COSMOS_CONNECT_STR)
            if secret_value:
                span.add_event("String de conexão do Cosmos obtida do Key Vault.")
                return secret_value
            span.add_event("Cosmos DB Connection String não obtida. Continuando sem acesso ao banco.")
            return None
        except Exception as e:
            span.record_exception(e)
            logger.warning(f"Não foi possível obter Cosmos DB Connection String do Key Vault: {e}")
            span.add_event("Cosmos DB Connection String não obtida. Continuando sem acesso ao banco.")
            return None


def get_vault_url():
    """Retorna a URL do Key Vault baseado no perfil atual."""
    profile = get_profile()
    if profile == "production":
        return VAULT_URL_PROD
    # dev, local ou outros perfis usam o vault de dev
    return VAULT_URL_DEV


def _get_secret_from_vault(secret_name: str):
    """
    Busca um segredo genérico do Key Vault configurado pelo PROFILE.

    Retorna o valor do segredo ou None se não for possível obtê-lo.
    """
    try:
        load_env_local_if_exists()
        profile = get_profile()
        # Nota: não bloqueamos a busca no Key Vault para o perfil 'local' aqui,
        # porque alguns segredos (ex: Cosmos) devem poder ser retornados mesmo
        # em ambiente local quando não estão presentes nas variáveis de ambiente.
        logger.debug(f"Buscando segredo '{secret_name}' no Key Vault para profile '{profile}'")

        # Cache de clientes por vault URL para evitar recriação
        if not hasattr(_get_secret_from_vault, "_client_cache"):
            _get_secret_from_vault._client_cache = {}

        vault_url = get_vault_url()
        client = _get_secret_from_vault._client_cache.get(vault_url)

        if client is None:
            credential = get_azure_credential()
            client = SecretClient(vault_url=vault_url, credential=credential)
            _get_secret_from_vault._client_cache[vault_url] = client

        secret = client.get_secret(secret_name)
        logger.info(f"Key Vault acessado: {vault_url} - segredo '{secret_name}' obtido com sucesso")
        return secret.value
    except Exception as e:
        try:
            _vault = vault_url
        except UnboundLocalError:
            _vault = "(desconhecido)"
        logger.warning(f"Não foi possível obter segredo '{secret_name}' do Key Vault ({_vault}): {e}")
        return None


def get_chattcu_client_secret():
    """Retorna o segredo CHATTCU-INDICE-CARGA-CLIENT-SECRET do Key Vault (ou None)."""
    return _get_secret_from_vault(SECRET_NAME_CHATTU_CLIENT_SECRET)


def get_chattcu_object_id():
    """Retorna o segredo CHATTCU-INDICE-CARGA-OBJECT-ID do Key Vault (ou None)."""
    return _get_secret_from_vault(SECRET_NAME_CHATTCU_INDICE_CARGA_CLIENT_ID)


def get_chattcu_base_url():
    if get_profile() == "local":
        return os.environ.get(SECRET_NAME_URL_BASE_CHAT_TCU)
    return _get_secret_from_vault(SECRET_NAME_URL_BASE_CHAT_TCU)


def get_apim_openai_api_base():
    load_env_local_if_exists()
    profile = get_profile()

    # local pode ler do .env.local, se você quiser testar APIM localmente
    if profile == "local":
        return os.environ.get("APIM_OPENAI_API_BASE", APIM_OPENAI_API_BASE_DEV_DEFAULT)

    if profile == "dev":
        return os.environ.get("APIM_OPENAI_API_BASE", APIM_OPENAI_API_BASE_DEV_DEFAULT)

    # production
    return os.environ.get("APIM_OPENAI_API_BASE", APIM_OPENAI_API_BASE_PROD_DEFAULT)


def get_apim_openai_api_key():
    load_env_local_if_exists()
    profile = get_profile()

    # local: lê do [.env.local](http://_vscodecontentref_/3)
    if profile == "local":
        return os.environ.get("APIM_OPENAI_API_KEY")

    # dev/prod: busca no Key Vault correspondente ao profile
    return _get_secret_from_vault(SECRET_NAME_APIM_OPENAI_API_KEY)


class AmbienteConfig:
    """Configuração de ambiente para a aplicação."""

    def __init__(self):
        try:
            load_env_local_if_exists()
            self.searchservice = get_search_service()
            self.api_version = get_api_version()
            self.endpoint = get_endpoint()
            self.url_normas = get_url_normas()
            self.url_jurisprudencia = get_url_jurisprudencia()
            self.cosmos_connect_str = get_cosmos_connect_str()
            self.chattcu_object_id = get_chattcu_object_id()
            self.chattcu_client_secret = get_chattcu_client_secret()
            self.chattcu_base_url = get_chattcu_base_url()
            self.apim_openai_api_base = get_apim_openai_api_base()
            self.apim_openai_api_key = get_apim_openai_api_key()
            # Correção: converter string para boolean
            self.test_mode = os.environ.get("TEST_MODE", "False").lower() in ("true", "1", "yes", "on")
            logger.info("AmbienteConfig inicializado com sucesso")
        except Exception as e:
            logger.error(f"Erro durante inicialização do AmbienteConfig: {e}")
            # Define valores padrão para evitar falha total
            self.searchservice = SEARCHSERVICE_PROD
            self.api_version = DEFAULT_API_VERSION
            self.endpoint = DEFAULT_ENDPOINT
            self.url_normas = URL_NORMAS
            self.url_jurisprudencia = URL_JURISPRUDENCIA
            self.chattcu_object_id = SECRET_NAME_CHATTCU_INDICE_CARGA_CLIENT_ID
            self.chattcu_client_secret = SECRET_NAME_CHATTCU_INDICE_CARGA_CLIENT_ID
            self.chattcu_base_url = SECRET_NAME_URL_BASE_CHAT_TCU
            self.cosmos_connect_str = None
            self.test_mode = False
            logger.warning("AmbienteConfig inicializado com valores padrão devido a erro")

    def as_dict(self):
        """Retorna a configuração como dicionário."""
        return {
            "searchservice": self.searchservice,
            "api_version": self.api_version,
            "endpoint": self.endpoint,
            "url_normas": self.url_normas,
            "url_jurisprudencia": self.url_jurisprudencia,
            "cosmos_connect_str": self.cosmos_connect_str,
            "chattcu_object_id": self.chattcu_object_id,
            "chattcu_client_secret": self.chattcu_client_secret,
            "chattcu_base_url": self.chattcu_base_url,
            "apim_openai_api_base": self.apim_openai_api_base,
            "apim_openai_api_key_configured": bool(self.apim_openai_api_key),
            "test_mode": self.test_mode,
        }

    def __repr__(self):
        """Representação da configuração para debug/log."""
        return f"<AmbienteConfig {self.as_dict()}>"
