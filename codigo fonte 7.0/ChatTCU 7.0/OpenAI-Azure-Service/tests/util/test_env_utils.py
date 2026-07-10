from unittest.mock import patch

import pytest

from src.util.env_utils import (
    ETipoModelo,
    get_janela_dinamica_contexto,
    retornar_modelo_padrao,
)


@pytest.mark.parametrize(
    "tipo_modelo, chave_env",
    [
        (ETipoModelo.GERAL, "MODELO_PADRAO"),
        (ETipoModelo.EXTRATOR_DOCUMENTOS, "MODELO_DOCUMENTOS"),
        (ETipoModelo.FILTROS, "MODELO_PADRAO_FILTROS"),
    ],
)
@patch("src.util.env_utils.env")
def retorna_nome_deployment_corretamente(mock_env, tipo_modelo, chave_env):
    mock_env.MODELOS = {
        "MODELO_PADRAO": {"deployment_name": "modelo_geral"},
        "MODELO_DOCUMENTOS": {"deployment_name": "modelo_documentos"},
        "MODELO_PADRAO_FILTROS": {"deployment_name": "modelo_filtros"},
    }
    mock_env.MODELO_PADRAO = "MODELO_PADRAO"
    mock_env.MODELO_EXTRATOR_DOCUMENTOS = "MODELO_DOCUMENTOS"
    mock_env.MODELO_PADRAO_FILTROS = "MODELO_PADRAO_FILTROS"

    resultado = retornar_modelo_padrao(tipo_modelo)

    assert resultado == mock_env.MODELOS[chave_env]["deployment_name"]


@patch("src.util.env_utils.env")
def levanta_excecao_para_tipo_modelo_invalido(mock_env):
    """Garante que um ValueError é lançado quando um tipo de modelo inválido é passado."""
    mock_env.MODELOS = {
        "MODELO_PADRAO": {"deployment_name": "modelo_geral"},
        "MODELO_DOCUMENTOS": {"deployment_name": "modelo_documentos"},
        "MODELO_PADRAO_FILTROS": {"deployment_name": "modelo_filtros"},
    }
    mock_env.MODELO_PADRAO = "MODELO_PADRAO"
    mock_env.MODELO_EXTRATOR_DOCUMENTOS = "MODELO_DOCUMENTOS"
    mock_env.MODELO_PADRAO_FILTROS = "MODELO_PADRAO_FILTROS"

    with pytest.raises(ValueError):
        # Passando um valor que não pertence ao enum ETipoModelo para forçar o erro
        retornar_modelo_padrao("TIPO_INVALIDO")


@patch("src.util.env_utils.env")
def retorna_modelo_padrao_quando_tipo_geral(mock_env):
    """Garante retorno correto quando o tipo é GERAL."""
    mock_env.MODELOS = {
        "MODELO_PADRAO": {"deployment_name": "modelo_geral"},
    }
    mock_env.MODELO_PADRAO = "MODELO_PADRAO"

    resultado = retornar_modelo_padrao(ETipoModelo.GERAL)

    assert resultado == "modelo_geral"


@patch("src.util.env_utils.env")
def retorna_modelo_padrao_quando_tipo_documentos(mock_env):
    """Garante retorno correto quando o tipo é DOC."""
    mock_env.MODELOS = {
        "MODELO_DOCUMENTOS": {"deployment_name": "modelo_documentos"},
    }
    mock_env.MODELO_EXTRATOR_DOCUMENTOS = "MODELO_DOCUMENTOS"

    resultado = retornar_modelo_padrao(ETipoModelo.EXTRATOR_DOCUMENTOS)

    assert resultado == "modelo_documentos"


# testes para get_janela_dinamica_contexto
@patch("src.util.env_utils.env")
@patch("src.util.env_utils.logger")
def test_get_janela_dinamica_contexto_calcula_corretamente(mock_logger, mock_env):
    """Garante que janela dinâmica é calculada corretamente com max_tokens válido."""
    mock_env.PERCENTUAL_JANELA_DINAMICA = 0.5
    modelo = {"max_tokens": 200_000, "deployment_name": "gpt-4"}

    resultado = get_janela_dinamica_contexto(modelo)

    assert resultado == 100_000
    mock_logger.info.assert_called_once()


@patch("src.util.env_utils.env")
@patch("src.util.env_utils.logger")
def test_get_janela_dinamica_contexto_usa_valor_padrao(mock_logger, mock_env):
    """Garante que usa valor padrão (100_000) quando max_tokens não está em modelo."""
    mock_env.PERCENTUAL_JANELA_DINAMICA = 0.8
    modelo = {"deployment_name": "gpt-4"}

    resultado = get_janela_dinamica_contexto(modelo)

    assert resultado == 80_000
    mock_logger.info.assert_called_once()


@patch("src.util.env_utils.env")
@patch("src.util.env_utils.logger")
def test_get_janela_dinamica_contexto_com_diferentes_percentuais(mock_logger, mock_env):
    """Garante cálculo correto com diferentes percentuais."""
    mock_env.PERCENTUAL_JANELA_DINAMICA = 0.7
    modelo = {"max_tokens": 100_000, "deployment_name": "modelo-teste"}

    resultado = get_janela_dinamica_contexto(modelo)

    assert resultado == 70_000
    mock_logger.info.assert_called_once()


@patch("src.util.env_utils.env")
@patch("src.util.env_utils.logger")
def test_get_janela_dinamica_contexto_logging_sucesso(mock_logger, mock_env):
    """Garante que logging correto é realizado em caso de sucesso."""
    mock_env.PERCENTUAL_JANELA_DINAMICA = 0.5
    modelo = {"max_tokens": 200_000, "deployment_name": "gpt-4-turbo"}

    get_janela_dinamica_contexto(modelo)

    mock_logger.info.assert_called_once()
    info_call_args = mock_logger.info.call_args[0][0]
    assert "100000" in info_call_args
    assert "gpt-4-turbo" in info_call_args


@patch("src.util.env_utils.env")
@patch("src.util.env_utils.logger")
def test_get_janela_dinamica_contexto_trata_excecao(mock_logger, mock_env):
    """Garante que exceção durante cálculo retorna valor padrão 100_000."""
    mock_env.PERCENTUAL_JANELA_DINAMICA = None  # Isso causará um erro no cálculo

    modelo = {"max_tokens": 200_000, "deployment_name": "modelo-erro"}

    resultado = get_janela_dinamica_contexto(modelo)

    assert resultado == 100_000
    mock_logger.error.assert_called_once()


@patch("src.util.env_utils.env")
@patch("src.util.env_utils.logger")
def test_get_janela_dinamica_contexto_logging_erro(mock_logger, mock_env):
    """Garante que logging de erro é realizado quando exceção ocorre."""
    mock_env.PERCENTUAL_JANELA_DINAMICA = "invalido"  # Tipo inválido

    modelo = {"max_tokens": 100_000, "deployment_name": "gpt-4"}

    get_janela_dinamica_contexto(modelo)

    mock_logger.error.assert_called_once()
    error_call_args = mock_logger.error.call_args[0][0]
    assert "gpt-4" in error_call_args
    assert "Erro ao calcular" in error_call_args


@patch("src.util.env_utils.env")
@patch("src.util.env_utils.logger")
def test_get_janela_dinamica_contexto_deployment_name_vazio(mock_logger, mock_env):
    """Garante que funciona quando deployment_name não está presente."""
    mock_env.PERCENTUAL_JANELA_DINAMICA = 0.5
    modelo = {"max_tokens": 150_000}

    resultado = get_janela_dinamica_contexto(modelo)

    assert resultado == 75_000
    mock_logger.info.assert_called_once()


@patch("src.util.env_utils.env")
@patch("src.util.env_utils.logger")
def test_get_janela_dinamica_contexto_modelo_vazio(mock_logger, mock_env):
    """Garante comportamento com dicionário vazio (usa valores padrão)."""
    mock_env.PERCENTUAL_JANELA_DINAMICA = 0.25
    modelo = {}

    resultado = get_janela_dinamica_contexto(modelo)

    assert resultado == 25_000
    mock_logger.info.assert_called_once()


@pytest.mark.parametrize(
    "max_tokens,percentual,esperado",
    [
        (50_000, 0.6, 30_000),
        (300_000, 0.4, 120_000),
        (1_000_000, 0.1, 100_000),
        (200_000, 0.75, 150_000),
    ],
)
@patch("src.util.env_utils.env")
@patch("src.util.env_utils.logger")
def test_get_janela_dinamica_contexto_parametrizado(
    mock_logger, mock_env, max_tokens, percentual, esperado
):
    """Testa múltiplas combinações de max_tokens e percentuais."""
    mock_env.PERCENTUAL_JANELA_DINAMICA = percentual
    modelo = {"max_tokens": max_tokens, "deployment_name": "modelo-test"}

    resultado = get_janela_dinamica_contexto(modelo)

    assert resultado == esperado
