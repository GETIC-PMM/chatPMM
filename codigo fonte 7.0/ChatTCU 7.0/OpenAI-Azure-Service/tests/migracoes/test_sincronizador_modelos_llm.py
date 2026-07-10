"""Testes para sincronização de modelos LLM do banco para memória"""

from unittest.mock import patch

from src.migracoes.sincronizador_modelos_llm import (
    _converter_documento_para_env_format,
    listar_modelos_em_memoria,
    obter_modelo_por_chave,
)


class TestConverterDocumentoParaEnvFormat:
    """Testa conversão de documento MongoDB para formato env.MODELOS"""

    def test_converte_documento_simples(self):
        """Testa conversão de documento básico sem enums"""
        doc = {
            "model_key": "gpt-4o",
            "display_name": "GPT-4o",
            "deployment_name": "gpt4o-deploy",
            "max_tokens": 4096,
            "fornecedora": "openai",
        }

        resultado = _converter_documento_para_env_format(doc)

        assert resultado["model_key"] == "gpt-4o"
        assert resultado["display_name"] == "GPT-4o"
        assert resultado["max_tokens"] == 4096

    def test_remove_campos_nao_permitidos(self):
        """Testa se campos não definidos em ModeloLLM são removidos"""
        doc = {
            "model_key": "gpt-4o",
            "display_name": "GPT-4o",
            "deployment_name": "gpt4o-deploy",
            "max_tokens": 4096,
            "campo_invalido": "deve_ser_removido",
            "_id": "deve_ser_removido",
        }

        resultado = _converter_documento_para_env_format(doc)

        assert "campo_invalido" not in resultado
        assert "_id" not in resultado
        assert "model_key" in resultado

    def test_converte_enum_para_string(self):
        """Testa se enums são convertidos para string"""
        from enum import Enum

        class MockEnum(Enum):
            VALOR = "valor_string"

        doc = {
            "model_key": "gpt-4o",
            "display_name": "GPT-4o",
            "deployment_name": "gpt4o-deploy",
            "max_tokens": 4096,
            "model_type": MockEnum.VALOR,
        }

        resultado = _converter_documento_para_env_format(doc)

        assert resultado["model_type"] == "valor_string"

    def test_preserva_nulos_e_valores_falsos(self):
        """Testa se valores nulos e falsos são preservados"""
        doc = {
            "model_key": "gpt-4o",
            "display_name": "GPT-4o",
            "deployment_name": "gpt4o-deploy",
            "max_tokens": 0,
            "ativo": False,
        }

        resultado = _converter_documento_para_env_format(doc)

        assert resultado["max_tokens"] == 0
        assert resultado["ativo"] is False


class TestObtarModeloPorChave:
    """Testa busca de modelo por chave no cache em memória"""

    def test_obtem_modelo_existente(self):
        """Testa se obtém modelo existente do cache"""
        with patch.dict(
            "src.infrastructure.env.MODELOS",
            {"gpt-4o": {"display_name": "GPT-4o"}},
        ):
            resultado = obter_modelo_por_chave("gpt-4o")

            assert resultado is not None
            assert resultado["display_name"] == "GPT-4o"

    def test_retorna_none_para_modelo_inexistente(self):
        """Testa se retorna None quando modelo não existe"""
        with patch.dict("src.infrastructure.env.MODELOS", {}, clear=True):
            resultado = obter_modelo_por_chave("modelo-inexistente")

            assert resultado is None

    def test_retorna_none_para_chave_vazia(self):
        """Testa se retorna None para chave vazia"""
        with patch.dict("src.infrastructure.env.MODELOS", {}, clear=True):
            resultado = obter_modelo_por_chave("")

            assert resultado is None


class TestListarModelosEmMemoria:
    """Testa listagem de todos os modelos em memória"""

    def test_lista_todos_modelos(self):
        """Testa se lista todos os modelos em memória"""
        with patch.dict(
            "src.infrastructure.env.MODELOS",
            {
                "gpt-4o": {"display_name": "GPT-4o"},
                "claude-opus": {"display_name": "Claude Opus"},
            },
            clear=True,
        ):
            resultado = listar_modelos_em_memoria()

            assert len(resultado) == 2
            assert "gpt-4o" in resultado
            assert "claude-opus" in resultado

    def test_retorna_dict_vazio_se_sem_modelos(self):
        """Testa se retorna dict vazio quando não há modelos"""
        with patch.dict("src.infrastructure.env.MODELOS", {}, clear=True):
            resultado = listar_modelos_em_memoria()

            assert resultado == {}
