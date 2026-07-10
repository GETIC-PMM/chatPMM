"""Testes para validações das configurações de modelos em src/infrastructure/env.py"""

import pytest

from src.infrastructure.env import MODELOS


class TestModelosConfig:
    """Testes para validar configurações de modelos"""

    def test_gpt_5_4_limites_tokens_atualizados(self):
        """
        Testa se os limites de tokens do modelo gpt-5.4-thinking foram atualizados corretamente.
        Commit: 73ce2a958cba6293beddcd0be91846ef2eefd535
        """
        modelo = MODELOS.get("gpt-5.4-thinking")
        assert modelo is not None, "Modelo gpt-5.4-thinking não encontrado em MODELOS"

        # Verifica os novos limites de tokens conforme commit 73ce2a9
        assert modelo["max_tokens"] == 1050000, (
            f"max_tokens esperado: 1050000, obtido: {modelo['max_tokens']}"
        )
        assert modelo["max_words"] == 680000, (
            f"max_words esperado: 680000, obtido: {modelo['max_words']}"
        )
        assert modelo["max_tokens_out"] == 128000, (
            f"max_tokens_out esperado: 128000, obtido: {modelo['max_tokens_out']}"
        )

        # Verifica outras propriedades importantes
        assert modelo["model_type"] == "LLM"
        assert modelo["deployment_name"] == "gpt-5.4"
        assert modelo["disponivel"] is True
        assert modelo["web_search_support"] is True
        assert modelo["reasoning_support"] is True

    def test_gpt_5_4_pro_limites_tokens_atualizados(self):
        """
        Testa se os limites de tokens do modelo gpt-5.4-pro foram atualizados corretamente.
        Commit: 73ce2a958cba6293beddcd0be91846ef2eefd535
        """
        modelo = MODELOS.get("gpt-5.4-pro")
        assert modelo is not None, "Modelo gpt-5.4-pro não encontrado em MODELOS"

        # Verifica os novos limites de tokens conforme commit 73ce2a9
        assert modelo["max_tokens"] == 1050000, (
            f"max_tokens esperado: 1050000, obtido: {modelo['max_tokens']}"
        )
        assert modelo["max_words"] == 680000, (
            f"max_words esperado: 680000, obtido: {modelo['max_words']}"
        )
        assert modelo["max_tokens_out"] == 128000, (
            f"max_tokens_out esperado: 128000, obtido: {modelo['max_tokens_out']}"
        )

        # Verifica outras propriedades importantes
        assert modelo["model_type"] == "LLM"
        assert modelo["deployment_name"] == "gpt-5.4-pro"
        assert modelo["disponivel"] is False  # Modelo configurado como indisponível
        assert modelo["web_search_support"] is True
        assert modelo["reasoning_support"] is True

    def test_claude_4_7_opus_configuracao_completa(self):
        """
        Testa se o modelo Claude 4.7 Opus foi adicionado com configurações corretas.
        Commit: eebfe380096d6085ecdbc9d5f2cb1b6249c8db7c
        """
        modelo = MODELOS.get("claude-4-7-opus")
        assert modelo is not None, "Modelo claude-4-7-opus não encontrado em MODELOS"

        # Verifica propriedades básicas
        assert modelo["model_type"] == "LLM"
        assert modelo["display_name"] == "Claude 4.7 Opus"
        assert modelo["deployment_name"] == "us.anthropic.claude-opus-4-7"
        assert modelo["version"] == ""
        assert modelo["responses_api_version"] is None

        # Verifica limites de tokens
        assert modelo["max_tokens"] == 200000, (
            f"max_tokens esperado: 200000, obtido: {modelo['max_tokens']}"
        )
        assert modelo["max_words"] == 95000, (
            f"max_words esperado: 95000, obtido: {modelo['max_words']}"
        )
        assert modelo["max_tokens_out"] == 128000, (
            f"max_tokens_out esperado: 128000, obtido: {modelo['max_tokens_out']}"
        )
        assert modelo["max_reasoning_tokens"] == 64000, (
            f"max_reasoning_tokens esperado: 64000, obtido: {modelo['max_reasoning_tokens']}"
        )

        # Verifica configurações do fornecedor
        assert modelo["fornecedora"] == "AWS"
        assert modelo["regiao"] == "us-east-1"

        # Verifica suporte a recursos
        assert modelo["stream_support"] is True
        assert modelo["reasoning_support"] is True
        assert modelo["output_reasoning"] is True
        assert modelo["disponivel"] is True
        assert modelo["is_beta"] is True
        assert modelo["legado"] is False

        # Verifica suporte a modalidades
        assert modelo["inputs"] == {
            "text": True,
            "image": True,
            "audio": False,
            "video": False,
        }
        assert modelo["outputs"] == {
            "text": True,
            "image": False,
            "audio": False,
            "video": False,
        }

        # Verifica web search
        assert modelo["web_search_support"] is False

        # Verifica preços do Langfuse
        assert "langfuse_pricing" in modelo
        pricing = modelo["langfuse_pricing"]
        assert pricing["input"] == 0.000015
        assert pricing["input_tokens"] == 0.000015
        assert pricing["output"] == 0.000075
        assert pricing["output_tokens"] == 0.000075
        assert pricing["cache_read_input_tokens"] == 0.0000015
        assert pricing["cache_creation_input_tokens"] == 0.00001875

        # Verifica encodding
        assert modelo["tiktoken_modelo"] == "gpt-4o-2024-08-06"
        assert modelo["tiktoken_encodding"] == "o200k_base"

    @pytest.mark.parametrize(
        "modelo_key,esperado_web_search",
        [
            ("gpt-5.4-thinking", True),
            ("gpt-5.4-pro", True),
            ("claude-4-7-opus", False),
        ],
    )
    def test_modelos_web_search_support(self, modelo_key, esperado_web_search):
        """
        Testa se os modelos têm o suporte a web search configurado corretamente.
        """
        modelo = MODELOS.get(modelo_key)
        assert modelo is not None, f"Modelo {modelo_key} não encontrado em MODELOS"
        assert modelo["web_search_support"] == esperado_web_search, (
            f"web_search_support esperado: {esperado_web_search}, "
            f"obtido: {modelo['web_search_support']} para modelo {modelo_key}"
        )

    @pytest.mark.parametrize(
        "modelo_key,esperado_reasoning_support,esperado_max_reasoning_tokens",
        [
            ("gpt-5.4-thinking", True, 0),
            ("gpt-5.4-pro", True, 0),
            ("claude-4-7-opus", True, 64000),
        ],
    )
    def test_modelos_reasoning_support(
        self, modelo_key, esperado_reasoning_support, esperado_max_reasoning_tokens
    ):
        """
        Testa se os modelos têm o suporte a raciocínio configurado corretamente.
        """
        modelo = MODELOS.get(modelo_key)
        assert modelo is not None, f"Modelo {modelo_key} não encontrado em MODELOS"

        assert modelo["reasoning_support"] == esperado_reasoning_support, (
            f"reasoning_support esperado: {esperado_reasoning_support}, "
            f"obtido: {modelo['reasoning_support']} para modelo {modelo_key}"
        )

        assert modelo["max_reasoning_tokens"] == esperado_max_reasoning_tokens, (
            f"max_reasoning_tokens esperado: {esperado_max_reasoning_tokens}, "
            f"obtido: {modelo['max_reasoning_tokens']} para modelo {modelo_key}"
        )

    def test_modelos_tem_estrutura_minima_necessaria(self):
        """
        Testa se os modelos modificados têm todos os campos obrigatórios necessários.
        """
        modelos_modificados = ["gpt-5.4-thinking", "gpt-5.4-pro", "claude-4-7-opus"]
        campos_obrigatorios = [
            "model_type",
            "display_name",
            "deployment_name",
            "version",
            "max_tokens",
            "max_words",
            "max_tokens_out",
            "tiktoken_modelo",
            "tiktoken_encodding",
            "fornecedora",
            "stream_support",
            "reasoning_support",
            "disponivel",
            "is_beta",
            "legado",
            "inputs",
            "outputs",
            "web_search_support",
            "langfuse_pricing",
        ]

        for modelo_key in modelos_modificados:
            modelo = MODELOS.get(modelo_key)
            assert modelo is not None, f"Modelo {modelo_key} não encontrado"

            for campo in campos_obrigatorios:
                assert campo in modelo, (
                    f"Campo obrigatório '{campo}' ausente no modelo {modelo_key}"
                )
