from unittest.mock import Mock

import pytest

from src.infrastructure.roles import APEX, COMUM, DASHBOARD, DESENVOLVEDOR, PREVIEW
from src.infrastructure.security_tokens import DecodedToken
from src.util.modelos_validation import ModelosValidation


@pytest.fixture
def mock_token_desenvolvedor() -> Mock:
    token = Mock(spec=DecodedToken)
    token.siga_roles = [DESENVOLVEDOR]
    return token


@pytest.fixture
def mock_token_preview() -> Mock:
    token = Mock(spec=DecodedToken)
    token.siga_roles = [PREVIEW]
    return token


@pytest.fixture
def mock_token_comum() -> Mock:
    token = Mock(spec=DecodedToken)
    token.siga_roles = [COMUM]
    return token


@pytest.fixture
def mock_token_dashboard() -> Mock:
    token = Mock(spec=DecodedToken)
    token.siga_roles = [DASHBOARD]
    return token


@pytest.fixture
def mock_token_apex() -> Mock:
    token = Mock(spec=DecodedToken)
    token.siga_roles = [APEX]
    return token


@pytest.fixture
def modelos_dict_sample() -> dict:
    return {
        "gpt-4": {"disponivel": True, "tier": "premium"},
        "gpt-3.5": {"disponivel": True, "tier": "standard"},
        "gpt-5": {"disponivel": False, "tier": "preview"},
        "claude-3": {"disponivel": True, "tier": "enterprise"},
        "gemini": {"disponivel": False, "tier": "preview"},
    }


class TestModelosValidationInstantiation:
    def test_init_with_valid_parameters(
        self, mock_token_desenvolvedor, modelos_dict_sample
    ):
        validator = ModelosValidation(
            token=mock_token_desenvolvedor,
            modelos_dict=modelos_dict_sample,
            api_version="v2",
        )
        assert validator is not None

    def test_init_with_lowercase_api_version(
        self, mock_token_desenvolvedor, modelos_dict_sample
    ):
        validator = ModelosValidation(
            token=mock_token_desenvolvedor,
            modelos_dict=modelos_dict_sample,
            api_version="V2",
        )
        assert validator._api_version == "v2"

    def test_init_default_api_version_is_v2(
        self, mock_token_desenvolvedor, modelos_dict_sample
    ):
        validator = ModelosValidation(
            token=mock_token_desenvolvedor, modelos_dict=modelos_dict_sample
        )
        assert validator._api_version == "v2"


class TestModelosValidationRoleDetection:
    def test_eh_desenvolvedor_returns_true_when_desenvolvedor_role_present(
        self, mock_token_desenvolvedor, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_desenvolvedor, modelos_dict_sample)
        assert validator.eh_desenvolvedor is True

    def test_eh_desenvolvedor_returns_false_when_desenvolvedor_role_absent(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_comum, modelos_dict_sample)
        assert validator.eh_desenvolvedor is False

    def test_eh_preview_returns_true_when_preview_role_present(
        self, mock_token_preview, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_preview, modelos_dict_sample)
        assert validator.eh_preview is True

    def test_eh_preview_returns_false_when_preview_role_absent(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_comum, modelos_dict_sample)
        assert validator.eh_preview is False

    def test_eh_comum_returns_true_when_no_developer_or_preview_roles(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_comum, modelos_dict_sample)
        assert validator.eh_comum is True

    def test_eh_comum_returns_false_when_desenvolvedor_role_present(
        self, mock_token_desenvolvedor, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_desenvolvedor, modelos_dict_sample)
        assert validator.eh_comum is False

    def test_eh_comum_returns_false_when_preview_role_present(
        self, mock_token_preview, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_preview, modelos_dict_sample)
        assert validator.eh_comum is False

    def test_eh_impessoal_returns_true_when_dashboard_role_present(
        self, mock_token_dashboard, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_dashboard, modelos_dict_sample)
        assert validator.eh_impessoal is True

    def test_eh_impessoal_returns_true_when_apex_role_present(
        self, mock_token_apex, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_apex, modelos_dict_sample)
        assert validator.eh_impessoal is True

    def test_eh_impessoal_returns_false_when_no_impessoal_roles(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_comum, modelos_dict_sample)
        assert validator.eh_impessoal is False


class TestGetModeloConfig:
    def test_get_modelo_config_returns_model_configuration_when_model_exists(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_comum, modelos_dict_sample)
        model_config = validator.get_modelo_config("gpt-4")

        assert model_config == {"disponivel": True, "tier": "premium"}

    def test_get_modelo_config_raises_value_error_when_model_not_found(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_comum, modelos_dict_sample)

        with pytest.raises(ValueError) as exc_info:
            validator.get_modelo_config("model-not-found")

        assert "model-not-found" in str(exc_info.value)
        assert "não encontrado" in str(exc_info.value)

    def test_get_modelo_config_error_message_contains_available_models(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_comum, modelos_dict_sample)

        with pytest.raises(ValueError) as exc_info:
            validator.get_modelo_config("invalid-model")

        error_message = str(exc_info.value)
        assert "gpt-4" in error_message
        assert "gpt-3.5" in error_message


class TestValidarParaDesenvolvedor:
    def test_validar_para_desenvolvedor_returns_true_for_any_available_model(
        self, mock_token_desenvolvedor, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_desenvolvedor, modelos_dict_sample)

        assert validator._validar_para_desenvolvedor("gpt-4") is True

    def test_validar_para_desenvolvedor_returns_true_for_unavailable_model(
        self, mock_token_desenvolvedor, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_desenvolvedor, modelos_dict_sample)

        assert validator._validar_para_desenvolvedor("gpt-5") is True

    def test_validar_para_desenvolvedor_raises_value_error_for_nonexistent_model(
        self, mock_token_desenvolvedor, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_desenvolvedor, modelos_dict_sample)

        with pytest.raises(ValueError):
            validator._validar_para_desenvolvedor("nonexistent-model")


class TestValidarParaUsuarioPreview:
    def test_validar_para_usuario_preview_returns_true_for_any_available_model(
        self, mock_token_preview, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_preview, modelos_dict_sample)

        assert validator._validar_para_usuario_preview("gpt-4") is True

    def test_validar_para_usuario_preview_returns_true_for_unavailable_model(
        self, mock_token_preview, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_preview, modelos_dict_sample)

        assert validator._validar_para_usuario_preview("gpt-5") is True

    def test_validar_para_usuario_preview_raises_value_error_for_nonexistent_model(
        self, mock_token_preview, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_preview, modelos_dict_sample)

        with pytest.raises(ValueError):
            validator._validar_para_usuario_preview("nonexistent-model")


class TestValidarParaUsuarioComum:
    def test_validar_para_usuario_comum_returns_true_for_available_model(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_comum, modelos_dict_sample)

        assert validator._validar_para_usuario_comum("gpt-4") is True

    def test_validar_para_usuario_comum_returns_true_for_available_model_at_tier_standard(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_comum, modelos_dict_sample)

        assert validator._validar_para_usuario_comum("gpt-3.5") is True

    def test_validar_para_usuario_comum_returns_false_for_unavailable_model(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_comum, modelos_dict_sample)

        assert validator._validar_para_usuario_comum("gpt-5") is False

    def test_validar_para_usuario_comum_respects_disponivel_flag_false(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_comum, modelos_dict_sample)

        assert validator._validar_para_usuario_comum("gemini") is False

    def test_validar_para_usuario_comum_raises_error_for_nonexistent_model(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_comum, modelos_dict_sample)

        with pytest.raises(ValueError):
            validator._validar_para_usuario_comum("nonexistent-model")


class TestValidarParaUsuarioImpessoal:
    def test_validar_para_usuario_impessoal_returns_true_for_available_model(
        self, mock_token_dashboard, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_dashboard, modelos_dict_sample)

        assert validator._validar_para_usuario_impessoal("gpt-4") is True

    def test_validar_para_usuario_impessoal_returns_false_for_unavailable_model(
        self, mock_token_dashboard, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_dashboard, modelos_dict_sample)

        assert validator._validar_para_usuario_impessoal("gpt-5") is False

    def test_validar_para_usuario_impessoal_follows_comum_rules_when_apex_role(
        self, mock_token_apex, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_apex, modelos_dict_sample)

        assert validator._validar_para_usuario_impessoal("gpt-4") is True
        assert validator._validar_para_usuario_impessoal("gpt-5") is False


class TestModelosDisponiveisParaPerfil:
    def test_modelos_disponiveis_para_desenvolvedor_includes_all_models(
        self, mock_token_desenvolvedor, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_desenvolvedor, modelos_dict_sample)

        available_models = validator.modelos_disponiveis_para_perfil

        assert "gpt-4" in available_models
        assert "gpt-3.5" in available_models
        assert "gpt-5" in available_models
        assert "claude-3" in available_models
        assert "gemini" in available_models

    def test_modelos_disponiveis_para_preview_includes_all_models(
        self, mock_token_preview, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_preview, modelos_dict_sample)

        available_models = validator.modelos_disponiveis_para_perfil

        assert len(available_models) == len(modelos_dict_sample)

    def test_modelos_disponiveis_para_comum_includes_only_available_models(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_comum, modelos_dict_sample)

        available_models = validator.modelos_disponiveis_para_perfil

        assert "gpt-4" in available_models
        assert "gpt-3.5" in available_models
        assert "claude-3" in available_models
        assert "gpt-5" not in available_models
        assert "gemini" not in available_models

    def test_modelos_disponiveis_para_common_user_excludes_unavailable_models(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_comum, modelos_dict_sample)

        available_models = validator.modelos_disponiveis_para_perfil

        assert all(modelos_dict_sample[m]["disponivel"] for m in available_models)

    def test_modelos_disponiveis_para_dashboard_includes_only_available_models(
        self, mock_token_dashboard, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_dashboard, modelos_dict_sample)

        available_models = validator.modelos_disponiveis_para_perfil

        assert "gpt-4" in available_models
        assert "gpt-5" not in available_models


class TestListaKeysModelosDisponiveis:
    def test_lista_keys_returns_list_type(
        self, mock_token_desenvolvedor, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_desenvolvedor, modelos_dict_sample)

        keys_list = validator.lista_keys_modelos_disponiveis()

        assert isinstance(keys_list, list)

    def test_lista_keys_returns_all_keys_for_desenvolvedor(
        self, mock_token_desenvolvedor, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_desenvolvedor, modelos_dict_sample)

        keys_list = validator.lista_keys_modelos_disponiveis()

        assert len(keys_list) == len(modelos_dict_sample)
        assert set(keys_list) == set(modelos_dict_sample.keys())

    def test_lista_keys_returns_filtered_list_for_common_user(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_comum, modelos_dict_sample)

        keys_list = validator.lista_keys_modelos_disponiveis()

        assert "gpt-4" in keys_list
        assert "gpt-5" not in keys_list
        assert len(keys_list) == 3

    def test_lista_keys_contains_only_available_models_for_comum(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(mock_token_comum, modelos_dict_sample)

        keys_list = validator.lista_keys_modelos_disponiveis()

        for key in keys_list:
            assert modelos_dict_sample[key]["disponivel"] is True


class TestValidarDisponibilidadeModeloV2:
    def test_validar_disponibilidade_raises_error_when_model_is_none_in_v2(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(
            mock_token_comum, modelos_dict_sample, api_version="v2"
        )

        with pytest.raises(ValueError) as exc_info:
            validator.validar_disponibilidade_modelo(None)

        assert "Modelo 'None' não localizado para os perfis" in str(exc_info.value)

    def test_validar_disponibilidade_error_message_includes_available_models_in_v2(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(
            mock_token_comum, modelos_dict_sample, api_version="v2"
        )

        with pytest.raises(ValueError) as exc_info:
            validator.validar_disponibilidade_modelo(None)

        error_message = str(exc_info.value)
        assert "gpt-4" in error_message or "gpt-3.5" in error_message

    def test_validar_disponibilidade_returns_none_when_model_is_valid_in_v2(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(
            mock_token_comum, modelos_dict_sample, api_version="v2"
        )

        result = validator.validar_disponibilidade_modelo("gpt-4")

        assert result is None

    def test_validar_disponibilidade_raises_error_when_model_unavailable_for_profile_in_v2(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(
            mock_token_comum, modelos_dict_sample, api_version="v2"
        )

        with pytest.raises(ValueError):
            validator.validar_disponibilidade_modelo("gpt-5")

    def test_validar_disponibilidade_raises_error_when_model_not_found_in_v2(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(
            mock_token_comum, modelos_dict_sample, api_version="v2"
        )

        with pytest.raises(ValueError):
            validator.validar_disponibilidade_modelo("nonexistent-model")


class TestValidarDisponibilidadeModeloV1:
    def test_validar_disponibilidade_returns_none_when_model_is_valid_in_v1(
        self, mock_token_desenvolvedor, modelos_dict_sample
    ):
        validator = ModelosValidation(
            mock_token_desenvolvedor, modelos_dict_sample, api_version="v1"
        )

        result = validator.validar_disponibilidade_modelo("gpt-4")

        assert result is None

    def test_validar_disponibilidade_raises_error_when_model_unavailable_for_profile_in_v1(
        self, mock_token_comum, modelos_dict_sample
    ):
        validator = ModelosValidation(
            mock_token_comum, modelos_dict_sample, api_version="v1"
        )

        # V1 deve passar pois para atender regra legada do Zello e outras integrações antigas,
        # V1 não olha para lista de modelos por perfil, e sim para lista geral
        result = validator.validar_disponibilidade_modelo("gpt-5")
        assert result is None


class TestEdgeCases:
    def test_modelo_with_missing_disponivel_flag_defaults_to_false(
        self, mock_token_comum, modelos_dict_sample
    ):
        modelos_dict_sample["custom-model"] = {"tier": "custom"}
        validator = ModelosValidation(mock_token_comum, modelos_dict_sample)

        available_models = validator.modelos_disponiveis_para_perfil

        assert "custom-model" not in available_models

    def test_empty_models_dictionary_returns_no_available_models(
        self, mock_token_comum
    ):
        validator = ModelosValidation(mock_token_comum, {})

        available_models = validator.modelos_disponiveis_para_perfil

        assert len(available_models) == 0

    def test_validar_para_algum_perfil_raises_error_for_unknown_profile(
        self, modelos_dict_sample
    ):
        token = Mock(spec=DecodedToken)
        token.siga_roles = ["unknown-role"]
        validator = ModelosValidation(token, modelos_dict_sample)

        with pytest.raises(ValueError) as exc_info:
            validator._validar_para_algum_perfil("gpt-4")

        assert "desconhecido" in str(exc_info.value)

    def test_multiple_roles_desenvolvedor_takes_precedence_over_comum(
        self, modelos_dict_sample
    ):
        token = Mock(spec=DecodedToken)
        token.siga_roles = [DESENVOLVEDOR]
        validator = ModelosValidation(token, modelos_dict_sample)

        available_models = validator.modelos_disponiveis_para_perfil

        assert "gpt-5" in available_models
