import os
import time
import uuid
from unittest.mock import MagicMock, mock_open, patch

import pytest
from hypothesis import HealthCheck, assume, given, settings
from hypothesis import strategies as st
from pydantic import SecretStr
from pydantic_core import ValidationError

from src.conf.env import (
    AuthorizatedAudiences,
    AuthorizatedFrontends,
    PyJWTConfigs,
    cache_estah_ativo_e_valido,
    cache_file_eh_valido,
)


@st.composite
def fake_not_valid_AuthorizatedAudiences(draw: st.DrawFn):
    def is_valid_uuid(val):
        try:
            uuid.UUID(val)
            return True
        except:
            return False

    data = [
        draw(st.one_of(st.text(), st.uuids(allow_nil=True).map(str), st.none()))
        for _ in range(4)
    ]
    assume(not all(is_valid_uuid(value) for value in data))
    return {
        "chattcu": data[0],
        "chattcu-dev": data[1],
        "chattcu-teamsapp": data[2],
        "chattcu-teamsapp-dev": data[3],
    }


@given(fake_not_valid_AuthorizatedAudiences())
@settings(suppress_health_check=[HealthCheck.too_slow])
def test_AuthorizatedAudiences_quando_input_eh_invalido(input):
    with pytest.raises(ValidationError):
        AuthorizatedAudiences.model_validate(input)


@st.composite
def fake_valid_AuthorizatedAudiences(draw: st.DrawFn):
    input = {
        "chattcu": draw(st.uuids().map(str)),
        "chattcu-dev": draw(st.uuids().map(str)),
        "chattcu-teamsapp": draw(st.uuids().map(str)),
        "chattcu-teamsapp-dev": draw(st.uuids().map(str)),
    }
    for i in range(2):
        fake_uuid_audience = draw(st.one_of(st.uuids().map(str), st.none()))
        if i == 1 and fake_uuid_audience:
            input["chattcu-teamsapp-homol"] = fake_uuid_audience
        if i == 2 and fake_uuid_audience:
            input["chattcu-teamsapp-local"] = fake_uuid_audience

    return input


@given(fake_valid_AuthorizatedAudiences())
def test_AuthorizatedAudiences_quando_input_eh_valido(input):
    authorized_audiences = AuthorizatedAudiences.model_validate(input)
    assert authorized_audiences.LIST_OF_AUTHORIZATED_AUDIENCES == list(input.values())


@st.composite
def fake_valid_PyJWTConfigs(draw: st.DrawFn):
    input = {
        "jwks_url": draw(st.text(min_size=1)),
        "algorithms": draw(
            st.lists(
                st.text(min_size=1),
                min_size=1,
                max_size=5,
            )
        ),
        "options": {
            "verify_exp": draw(st.booleans()),
            "verify_signature": draw(st.booleans()),
            "verify_aud": draw(st.booleans()),
        },
        "authorized_audiencies": draw(fake_valid_AuthorizatedAudiences()),
    }
    return input


@given(fake_valid_PyJWTConfigs())
def test_PyJWTConfigs_quando_input_eh_valido(input):
    """Testa se PyJWTConfigs valida e processa entrada válida corretamente."""
    authorized_audiences = PyJWTConfigs.model_validate(input)
    assert authorized_audiences.audience == list(
        input["authorized_audiencies"].values()
    )


# ============================================================================
# Testes para AuthorizatedFrontends
# ============================================================================


@st.composite
def fake_valid_AuthorizatedFrontends(draw: st.DrawFn):
    """Gera dados válidos para AuthorizatedFrontends."""
    return {
        "chattcu-browser": draw(st.uuids().map(str)),
        "chattcu-browser-dev": draw(st.uuids().map(str)),
        "ms-teamsapp-mobile-desk": draw(st.uuids().map(str)),
        "ms-teamsapp-web": draw(st.uuids().map(str)),
        "n8n-workflow-chattcu": draw(st.uuids().map(str)),
        "labcontas-assist-user": draw(st.uuids().map(str)),
    }


@given(fake_valid_AuthorizatedFrontends())
def test_AuthorizatedFrontends_quando_input_eh_valido(input):
    """Testa se AuthorizatedFrontends valida e processa entrada válida."""
    frontends = AuthorizatedFrontends.model_validate(input)
    assert frontends.CHATTCU_BROWSER == uuid.UUID(input["chattcu-browser"])
    assert frontends.CHATTCU_BROWSER_DEV == uuid.UUID(input["chattcu-browser-dev"])
    assert frontends.MS_TEAMSAPP_MOBILE_DESK == uuid.UUID(
        input["ms-teamsapp-mobile-desk"]
    )
    assert frontends.MS_TEAMSAPP_WEB == uuid.UUID(input["ms-teamsapp-web"])
    assert frontends.N8N_WORKFLOW_CHATTCU == uuid.UUID(input["n8n-workflow-chattcu"])
    assert frontends.LABCONTAS_ASSIST_USER == uuid.UUID(input["labcontas-assist-user"])
    assert len(frontends.get_list) == 6
    assert all(isinstance(v, str) for v in frontends.get_list)


@st.composite
def fake_invalid_AuthorizatedFrontends(draw: st.DrawFn):
    """Gera dados inválidos para AuthorizatedFrontends."""

    def is_valid_uuid(val):
        try:
            uuid.UUID(val)
            return True
        except (ValueError, TypeError, AttributeError):
            return False

    data = [
        draw(st.one_of(st.text(), st.uuids(allow_nil=True).map(str), st.none()))
        for _ in range(6)
    ]
    assume(not all(is_valid_uuid(value) for value in data))
    return {
        "chattcu-browser": data[0],
        "chattcu-browser-dev": data[1],
        "ms-teamsapp-mobile-desk": data[2],
        "ms-teamsapp-web": data[3],
        "n8n-workflow-chattcu": data[4],
        "labcontas-assist-user": data[5],
    }


@given(fake_invalid_AuthorizatedFrontends())
@settings(suppress_health_check=[HealthCheck.too_slow])
def test_AuthorizatedFrontends_quando_input_eh_invalido(input):
    """Testa se AuthorizatedFrontends rejeita entrada inválida."""
    with pytest.raises(ValidationError):
        AuthorizatedFrontends.model_validate(input)


# ============================================================================
# Testes para funções de cache
# ============================================================================


def test_cache_estah_ativo_quando_profile_eh_local():
    """Testa se cache está ativo quando PROFILE é 'local'."""
    with patch.dict(os.environ, {"PROFILE": "local"}):
        # Reimportar para pegar nova variável de ambiente
        from importlib import reload

        from src.conf import env as env_module

        reload(env_module)
        assert env_module.cache_estah_ativo() is True


def test_cache_estah_ativo_quando_profile_nao_eh_local():
    """Testa se cache não está ativo quando PROFILE não é 'local'."""
    with patch.dict(os.environ, {"PROFILE": "test"}):
        from importlib import reload

        from src.conf import env as env_module

        reload(env_module)
        assert env_module.cache_estah_ativo() is False


def test_cache_file_eh_valido_quando_arquivo_nao_existe():
    """Testa se retorna False quando arquivo de cache não existe."""
    with patch("os.path.exists", return_value=False):
        assert cache_file_eh_valido("fake_cache.txt") is False


def test_cache_file_eh_valido_quando_arquivo_eh_recente():
    """Testa se retorna True quando arquivo de cache é recente (< 12 horas)."""
    current_time = time.time()
    modified_time = current_time - (10 * 3600)  # 10 horas atrás

    with (
        patch("os.path.exists", return_value=True),
        patch("os.path.getmtime", return_value=modified_time),
        patch("time.time", return_value=current_time),
    ):
        assert cache_file_eh_valido("fake_cache.txt", elapsed_time_hours=12) is True


def test_cache_file_eh_valido_quando_arquivo_eh_antigo():
    """Testa se retorna False e remove arquivo quando cache é antigo (> 12 horas)."""
    current_time = time.time()
    modified_time = current_time - (15 * 3600)  # 15 horas atrás

    with (
        patch("os.path.exists", return_value=True),
        patch("os.path.getmtime", return_value=modified_time),
        patch("time.time", return_value=current_time),
        patch("os.remove") as mock_remove,
    ):
        assert cache_file_eh_valido("fake_cache.txt", elapsed_time_hours=12) is False
        mock_remove.assert_called_once_with("fake_cache.txt")


def test_cache_estah_ativo_e_valido_quando_ambos_verdadeiros():
    """Testa se retorna True quando cache está ativo e arquivo é válido."""
    with (
        patch("src.conf.env.cache_estah_ativo", return_value=True),
        patch("src.conf.env.cache_file_eh_valido", return_value=True),
    ):
        assert cache_estah_ativo_e_valido() is True


def test_cache_estah_ativo_e_valido_quando_cache_inativo():
    """Testa se retorna False quando cache não está ativo."""
    with patch("src.conf.env.cache_estah_ativo", return_value=False):
        assert cache_estah_ativo_e_valido() is False


def test_cache_estah_ativo_e_valido_quando_arquivo_invalido():
    """Testa se retorna False quando cache está ativo mas arquivo é inválido."""
    with (
        patch("src.conf.env.cache_estah_ativo", return_value=True),
        patch("src.conf.env.cache_file_eh_valido", return_value=False),
    ):
        assert cache_estah_ativo_e_valido() is False


# ============================================================================
# Testes para get_configs
# ============================================================================


def test_get_configs_sem_cache():
    """Testa se get_configs retorna configurações quando cache não está ativo."""
    with (
        patch("src.conf.env.cache_estah_ativo", return_value=False),
        patch("src.conf.env._Configs") as mock_configs,
    ):
        from src.conf.env import get_configs

        # Limpar cache do lru_cache
        get_configs.cache_clear()

        result = get_configs()
        mock_configs.assert_called_once()
        assert result == mock_configs.return_value


def test_get_configs_com_cache_valido():
    """Testa se get_configs usa cache quando disponível e válido."""
    with (
        patch("src.conf.env.cache_estah_ativo", return_value=True),
        patch("src.conf.env.cache_file_eh_valido", return_value=True),
        patch("src.conf.env._Configs") as mock_configs,
        patch("src.conf.env.__escrever_arquivo_cache") as mock_escrever,
    ):
        from src.conf.env import get_configs

        get_configs.cache_clear()

        result = get_configs()
        mock_configs.assert_called_once()
        mock_escrever.assert_not_called()
        assert result == mock_configs.return_value


def test_get_configs_com_cache_invalido():
    """Testa se get_configs escreve cache quando cache está ativo mas inválido."""
    with (
        patch("src.conf.env.cache_estah_ativo", return_value=True),
        patch("src.conf.env.cache_file_eh_valido", return_value=False),
        patch("src.conf.env._Configs") as mock_configs,
        patch("src.conf.env.__escrever_arquivo_cache") as mock_escrever,
    ):
        from src.conf.env import get_configs

        get_configs.cache_clear()

        result = get_configs()
        mock_configs.assert_called_once()
        mock_escrever.assert_called_once()
        assert result == mock_configs.return_value


# ============================================================================
# Testes para _get_credential
# ============================================================================


def test_get_credential_quando_profile_prod_sem_token_file():
    """Testa se retorna DefaultAzureCredential quando não há arquivo de token."""
    with (
        patch("os.path.isfile", return_value=False),
        patch("src.conf.env.DefaultAzureCredential") as mock_credential,
    ):
        from src.conf.env import _get_credential

        result = _get_credential("prod")
        mock_credential.assert_called_once()
        assert result == mock_credential.return_value


def test_get_credential_quando_profile_nao_eh_prod():
    """Testa se retorna DefaultAzureCredential quando profile não é 'prod'."""
    with patch("src.conf.env.DefaultAzureCredential") as mock_credential:
        from src.conf.env import _get_credential

        result = _get_credential("develop")
        mock_credential.assert_called_once()
        assert result == mock_credential.return_value


def test_get_credential_quando_profile_prod_com_token_file_com_erro():
    """Testa se sai com sys.exit(1) quando há erro ao ler token do Vault."""
    token_content = "fake-jwt-token"

    mock_file = mock_open(read_data=token_content)
    mock_hv_client = MagicMock()
    mock_hv_client.secrets.kv.read_secret_version.side_effect = Exception("Vault error")

    with (
        patch("os.path.isfile", return_value=True),
        patch("builtins.open", mock_file),
        patch("src.conf.env.hvac.Client", return_value=mock_hv_client),
        patch("src.conf.env.Kubernetes") as mock_k8s,
        pytest.raises(SystemExit) as exc_info,
    ):
        from src.conf.env import _get_credential

        _get_credential("prod")

    assert exc_info.value.code == 1


def test_get_credential_quando_profile_prod_com_token_file_sucesso():
    """Testa se configura variáveis de ambiente corretamente ao ler do Vault."""
    token_content = "fake-jwt-token"
    vault_response = {
        "data": {
            "data": {
                "AZURE_TENANT_ID": "tenant-123",
                "AZURE_CLIENT_ID": "client-456",
                "AZURE_CLIENT_SECRET": "secret-789",
            }
        }
    }

    mock_file = mock_open(read_data=token_content)
    mock_hv_client = MagicMock()
    mock_hv_client.secrets.kv.read_secret_version.return_value = vault_response

    with (
        patch("os.path.isfile", return_value=True),
        patch("builtins.open", mock_file),
        patch("src.conf.env.hvac.Client", return_value=mock_hv_client),
        patch("src.conf.env.Kubernetes") as mock_k8s,
        patch("src.conf.env.DefaultAzureCredential") as mock_credential,
        patch.dict(os.environ, {}, clear=True),
    ):
        from src.conf.env import _get_credential

        result = _get_credential("prod")

        mock_k8s.assert_called_once()
        mock_hv_client.secrets.kv.read_secret_version.assert_called_once_with(
            path="NIA/chattcu/prod"
        )
        assert os.environ.get("AZURE_TENANT_ID") == "tenant-123"
        assert os.environ.get("AZURE_CLIENT_ID") == "client-456"
        assert os.environ.get("AZURE_CLIENT_SECRET") == "secret-789"
        mock_credential.assert_called_once()
        assert result == mock_credential.return_value


# ============================================================================
# Testes para __escrever_arquivo_cache
# ============================================================================


def test_escrever_arquivo_cache_com_valores_simples():
    """Testa se __escrever_arquivo_cache escreve corretamente valores simples."""
    mock_configs = MagicMock()
    mock_configs.model_dump.return_value = {
        "CAMPO1": "valor1",
        "CAMPO2": 123,
        "CAMPO3": True,
    }

    mock_file = mock_open()
    with patch("builtins.open", mock_file), patch("os.chmod") as mock_chmod:
        from src.conf.env import __escrever_arquivo_cache

        __escrever_arquivo_cache(mock_configs, {})

        mock_file.assert_called_once_with(".env.local.cached", "a", encoding="utf-8")
        handle = mock_file()

        # Verificar se escreveu para cada campo (cada campo gera 1 write)
        assert handle.write.call_count == 3

        # Verificar chmod foi chamado
        mock_chmod.assert_called_once_with(".env.local.cached", 0o600)


def test_escrever_arquivo_cache_com_secretstr():
    """Testa se __escrever_arquivo_cache processa SecretStr corretamente."""
    mock_configs = MagicMock()
    mock_secret = SecretStr("senha_secreta")
    mock_configs.model_dump.return_value = {
        "API_KEY": mock_secret,
        "NORMAL_FIELD": "valor_normal",
    }

    mock_file = mock_open()
    with patch("builtins.open", mock_file), patch("os.chmod"):
        from src.conf.env import __escrever_arquivo_cache

        __escrever_arquivo_cache(mock_configs, {})

        handle = mock_file()
        # Verificar que write foi chamado
        assert handle.write.call_count > 0


def test_escrever_arquivo_cache_com_campos_excluidos():
    """Testa se __escrever_arquivo_cache exclui campos especificados."""
    mock_configs = MagicMock()
    mock_configs.model_dump.return_value = {
        "CAMPO_INCLUIDO": "valor1",
        "CAMPO_EXCLUIDO": "valor2",
    }

    campos_excluidos = {"CAMPO_EXCLUIDO": True}

    mock_file = mock_open()
    with patch("builtins.open", mock_file), patch("os.chmod"):
        from src.conf.env import __escrever_arquivo_cache

        __escrever_arquivo_cache(mock_configs, campos_excluidos)

        # Model_dump deve ser chamado com exclude
        mock_configs.model_dump.assert_called_once_with(exclude=campos_excluidos)


def test_escrever_arquivo_cache_com_valores_complexos():
    """Testa se __escrever_arquivo_cache serializa valores complexos com JSON."""
    mock_configs = MagicMock()
    mock_configs.model_dump.return_value = {
        "LISTA": ["item1", "item2"],
        "DICT": {"key": "value"},
    }

    mock_file = mock_open()
    with patch("builtins.open", mock_file), patch("os.chmod"):
        from src.conf.env import __escrever_arquivo_cache

        __escrever_arquivo_cache(mock_configs, {})

        handle = mock_file()
        # Verificar que escreveu as chaves
        calls = handle.write.call_args_list
        written_text = "".join(str(call[0][0]) for call in calls)

        # Verificar que as chaves estão presentes
        assert "LISTA" in written_text
        assert "DICT" in written_text


# ============================================================================
# Testes para settings_customise_sources da classe _Configs
# ============================================================================


def test_configs_settings_customise_sources_profile_test():
    """Testa se settings_customise_sources retorna sources corretas para profile 'test'."""
    with patch.dict(os.environ, {"PROFILE": "test"}):
        from importlib import reload

        from src.conf import env as env_module

        reload(env_module)

        mock_init = MagicMock()
        mock_env = MagicMock()
        mock_dotenv = MagicMock()
        mock_file_secret = MagicMock()

        result = env_module._Configs.settings_customise_sources(
            env_module._Configs, mock_init, mock_env, mock_dotenv, mock_file_secret
        )

        # Para profile test, deve retornar apenas as 4 sources básicas
        assert len(result) == 4
        assert result == (mock_init, mock_env, mock_dotenv, mock_file_secret)
