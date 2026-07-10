import os
from unittest import mock

import pytest

import src.config.env as env

IS_PROD = os.environ.get("PROFILE", "production").lower() != "local"


def test_load_env_local_if_exists(tmp_path, monkeypatch):
    # Cria um .env.local fake
    env_path = tmp_path / ".env.local"
    env_path.write_text("TEST_VAR=123\n")
    monkeypatch.setattr(env, "ENV_LOCAL_PATH", str(env_path))
    env.load_env_local_if_exists()
    assert os.environ.get("TEST_VAR") == "123"


def test_get_profile(monkeypatch):
    monkeypatch.setenv("PROFILE", "local")
    assert env.get_profile() == "local"
    monkeypatch.setenv("PROFILE", "production")
    assert env.get_profile() == "production"
    monkeypatch.delenv("PROFILE", raising=False)
    assert env.get_profile() == "production"


def test_load_env_if_local(monkeypatch):
    monkeypatch.setenv("PROFILE", "local")
    with mock.patch("src.config.env.load_dotenv") as m:
        env.load_env_if_local()
        m.assert_called()


def test_load_env_profile(monkeypatch):
    monkeypatch.setenv("PROFILE", "local")
    with mock.patch("src.config.env.load_dotenv") as m:
        env.load_env_profile()
        m.assert_called()
    monkeypatch.setenv("PROFILE", "production")
    with mock.patch("src.config.env.load_dotenv") as m:
        env.load_env_profile()
        m.assert_called()


def test_get_search_service(monkeypatch):
    # local: se existir SEARCHSERVICE_DEV no env, usa, senão fallback para SEARCHSERVICE_DEV
    monkeypatch.setenv("PROFILE", "local")
    monkeypatch.setenv("SEARCHSERVICE_DEV", "dev-svc")
    assert env.get_search_service() == "dev-svc"
    monkeypatch.delenv("SEARCHSERVICE_DEV", raising=False)
    assert env.get_search_service() == env.SEARCHSERVICE_DEV
    # dev: sempre SEARCHSERVICE_DEV
    monkeypatch.setenv("PROFILE", "dev")
    assert env.get_search_service() == env.SEARCHSERVICE_DEV
    # prod: sempre SEARCHSERVICE_PROD
    monkeypatch.setenv("PROFILE", "production")
    monkeypatch.setenv("SEARCHSERVICE_PROD", "prod-svc")
    assert env.get_search_service() == "prod-svc"
    monkeypatch.delenv("SEARCHSERVICE_PROD", raising=False)
    assert env.get_search_service() == env.SEARCHSERVICE_PROD


def test_get_api_version(monkeypatch):
    monkeypatch.setattr(env, "load_env_local_if_exists", lambda *args, **kwargs: None)
    monkeypatch.delenv("API_VERSION", raising=False)
    monkeypatch.setenv("API_VERSION", "2024-01-01")
    assert env.get_api_version() == "2024-01-01"
    monkeypatch.delenv("API_VERSION", raising=False)
    assert env.get_api_version() == env.DEFAULT_API_VERSION


def test_get_endpoint(monkeypatch):
    monkeypatch.setattr(env, "load_env_local_if_exists", lambda *args, **kwargs: None)
    monkeypatch.setenv("ENDPOINT", "https://custom-endpoint")
    assert env.get_endpoint() == "https://custom-endpoint"
    monkeypatch.delenv("ENDPOINT", raising=False)
    assert env.get_endpoint() == env.DEFAULT_ENDPOINT


def test_get_url_normas(monkeypatch):
    monkeypatch.setattr(env, "load_env_local_if_exists", lambda *args, **kwargs: None)
    monkeypatch.setenv("URL_NORMAS", "https://custom-normas")
    assert env.get_url_normas() == "https://custom-normas"
    monkeypatch.delenv("URL_NORMAS", raising=False)
    assert env.get_url_normas() == env.URL_NORMAS


def test_get_url_jurisprudencia(monkeypatch):
    monkeypatch.setattr(env, "load_env_local_if_exists", lambda *args, **kwargs: None)
    monkeypatch.setenv("URL_JURISPRUDENCIA", "https://custom-juris")
    assert env.get_url_jurisprudencia() == "https://custom-juris"
    monkeypatch.delenv("URL_JURISPRUDENCIA", raising=False)
    assert env.get_url_jurisprudencia() == env.URL_JURISPRUDENCIA


def test_get_applicationinsights_connection_string(monkeypatch):
    monkeypatch.setenv("PROFILE", "local")
    # Garantir que get_profile retorna 'local' para isolar o teste da env do runner
    monkeypatch.setattr(env, "get_profile", lambda: "local")
    assert env.get_applicationinsights_connection_string() is None
    monkeypatch.setenv("PROFILE", "production")
    monkeypatch.setattr(env, "get_profile", lambda: "production")
    with mock.patch("src.services.auth.get_azure_credential", return_value=mock.Mock()), mock.patch(
        "src.config.env.SecretClient"
    ) as m_client:
        m_client.return_value.get_secret.return_value.value = "conn-string"
        assert env.get_applicationinsights_connection_string() == "conn-string"
    # Limpar cache de clientes do Key Vault para que o próximo patch seja aplicado
    if hasattr(env._get_secret_from_vault, "_client_cache"):
        delattr(env._get_secret_from_vault, "_client_cache")
    with mock.patch("src.services.auth.get_azure_credential", return_value=mock.Mock()), mock.patch(
        "src.config.env.SecretClient", side_effect=Exception("fail")
    ):
        assert env.get_applicationinsights_connection_string() is None


def test_get_cosmos_connect_str(monkeypatch):
    # local: se existir AZURE_COSMOS_CONNECT_STR no env, usa, senão fallback para Key Vault DEV
    monkeypatch.setenv("PROFILE", "local")
    monkeypatch.setenv("AZURE_COSMOS_CONNECT_STR", "cosmos-str")
    assert env.get_cosmos_connect_str() == "cosmos-str"
    monkeypatch.delenv("AZURE_COSMOS_CONNECT_STR", raising=False)
    # o módulo carrega um default_cosmos_str no import; garantir que esteja limpo
    monkeypatch.setattr(env, "default_cosmos_str", None)
    with mock.patch("src.services.auth.get_azure_credential", return_value=mock.Mock()), mock.patch(
        "src.config.env.SecretClient"
    ) as m_client:
        m_client.return_value.get_secret.return_value.value = "vault-str-dev"
        assert env.get_cosmos_connect_str() == "vault-str-dev"
    # Limpar cache para que o next patch de SecretClient levante a exceção
    if hasattr(env._get_secret_from_vault, "_client_cache"):
        delattr(env._get_secret_from_vault, "_client_cache")
    with mock.patch("src.services.auth.get_azure_credential", return_value=mock.Mock()), mock.patch(
        "src.config.env.SecretClient", side_effect=Exception("fail")
    ):
        assert env.get_cosmos_connect_str() is None
    # dev: busca no Key Vault DEV
    monkeypatch.setenv("PROFILE", "dev")
    with mock.patch("src.services.auth.get_azure_credential", return_value=mock.Mock()), mock.patch(
        "src.config.env.SecretClient"
    ) as m_client:
        m_client.return_value.get_secret.return_value.value = "vault-str-dev"
        assert env.get_cosmos_connect_str() == "vault-str-dev"
    # prod: busca no Key Vault PROD
    monkeypatch.setenv("PROFILE", "production")
    # Limpar cache para forçar reconstrução do SecretClient com a URL do vault de produção
    if hasattr(env._get_secret_from_vault, "_client_cache"):
        delattr(env._get_secret_from_vault, "_client_cache")
    with mock.patch("src.services.auth.get_azure_credential", return_value=mock.Mock()), mock.patch(
        "src.config.env.SecretClient"
    ) as m_client:
        m_client.return_value.get_secret.return_value.value = "vault-str-prod"
        assert env.get_cosmos_connect_str() == "vault-str-prod"


def test_ambiente_config(monkeypatch):
    monkeypatch.setattr(env, "load_env_local_if_exists", lambda *args, **kwargs: None)
    # Garantir que o profile seja 'local' para que get_search_service use SEARCHSERVICE_DEV do ambiente
    monkeypatch.setenv("PROFILE", "local")
    monkeypatch.setenv("SEARCHSERVICE_DEV", "dev-svc")
    monkeypatch.setenv("API_VERSION", "2024-01-01")
    monkeypatch.setenv("ENDPOINT", "https://custom-endpoint")
    monkeypatch.setenv("URL_NORMAS", "https://custom-normas")
    monkeypatch.setenv("URL_JURISPRUDENCIA", "https://custom-juris")
    monkeypatch.setenv("AZURE_COSMOS_CONNECT_STR", "cosmos-str")
    config = env.AmbienteConfig()
    assert config.searchservice == "dev-svc"
    assert config.api_version == "2024-01-01"
    assert config.endpoint == "https://custom-endpoint"
    assert config.url_normas == "https://custom-normas"
    assert config.url_jurisprudencia == "https://custom-juris"
    assert config.cosmos_connect_str == "cosmos-str"


def test_get_chattcu_base_url_local(monkeypatch):
    monkeypatch.setenv("PROFILE", "local")
    monkeypatch.setenv(env.SECRET_NAME_URL_BASE_CHAT_TCU, "https://local.exemplo")
    assert env.get_chattcu_base_url() == "https://local.exemplo"


