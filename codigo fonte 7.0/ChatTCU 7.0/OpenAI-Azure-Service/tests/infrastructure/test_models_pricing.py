"""
Testes para o módulo de pricing de modelos de IA.

Testa as funções de recuperação de preços e cálculo de custos
para diferentes provedores (Azure, AWS, VertexAI).
"""

import pytest

from src.infrastructure.models_pricing import (
    MODELS_PRICING,
    calculate_cost,
    get_model_pricing,
    get_model_pricing_by_deployment,
)


class TestGetModelPricing:
    """Testes para a função get_model_pricing."""

    def test_deve_retornar_pricing_para_modelo_azure_existente(self):
        """Deve retornar dados de pricing quando o display name existe no dicionário."""
        result = get_model_pricing("GPT-4o")

        assert result is not None
        assert result["model_name"] == "gpt-4o"
        assert result["fornecedora"] == "AZURE"
        assert "input" in result
        assert "output" in result

    def test_deve_retornar_pricing_para_modelo_aws_existente(self):
        """Deve retornar dados de pricing para modelos Anthropic no AWS Bedrock."""
        result = get_model_pricing("Claude 4.6 Sonnet")

        assert result is not None
        assert result["model_name"] == "us.anthropic.claude-sonnet-4-6"
        assert result["fornecedora"] == "AWS"
        assert "input" in result
        assert "output" in result

    def test_deve_retornar_pricing_para_modelo_vertexai_existente(self):
        """Deve retornar dados de pricing para modelos Gemini no VertexAI."""
        result = get_model_pricing("Gemini 2.5 Pro")

        assert result is not None
        assert result["model_name"] == "gemini-2.5-pro"
        assert result["fornecedora"] == "VERTEXAI"

    def test_deve_retornar_none_para_modelo_inexistente(self):
        """Deve retornar None quando o display name não existe no dicionário."""
        result = get_model_pricing("ModeloInexistente")

        assert result is None

    def test_deve_incluir_tokenizer_config_quando_presente(self):
        """Deve incluir configuração de tokenizer quando disponível."""
        result = get_model_pricing("GPT-4o")

        assert "tokenizer_config" in result
        assert result["tokenizer_config"]["tokenizerModel"] == "gpt-4o"
        assert result["tokenizer_config"]["tokensPerMessage"] == 4


class TestGetModelPricingByDeployment:
    """Testes para a função get_model_pricing_by_deployment."""

    def test_deve_retornar_pricing_pelo_deployment_name(self):
        """Deve encontrar o modelo pelo nome de deployment e retornar seus dados."""
        result = get_model_pricing_by_deployment("gpt-4o")

        assert result is not None
        assert result["display_name"] == "GPT-4o"
        assert result["model_name"] == "gpt-4o"
        assert result["fornecedora"] == "AZURE"

    def test_deve_retornar_pricing_para_deployment_anthropic(self):
        """Deve encontrar modelo Anthropic pelo nome completo de deployment."""
        result = get_model_pricing_by_deployment("us.anthropic.claude-sonnet-4-6")

        assert result is not None
        assert result["display_name"] == "Claude 4.6 Sonnet"
        assert result["fornecedora"] == "AWS"

    def test_deve_retornar_pricing_para_deployment_gemini(self):
        """Deve encontrar modelo Gemini pelo nome de deployment."""
        result = get_model_pricing_by_deployment("gemini-2.5-flash")

        assert result is not None
        assert result["display_name"] == "Gemini 2.5 Flash"
        assert result["fornecedora"] == "VERTEXAI"

    def test_deve_retornar_none_para_deployment_inexistente(self):
        """Deve retornar None quando o deployment name não existe."""
        result = get_model_pricing_by_deployment("deployment-inexistente")

        assert result is None

    def test_deve_incluir_display_name_no_resultado(self):
        """Deve adicionar o display_name ao dicionário retornado."""
        result = get_model_pricing_by_deployment("gpt-5.1-chat")

        assert "display_name" in result
        assert result["display_name"] == "GPT-5.1 Instant"


class TestCalculateCost:
    """Testes para a função calculate_cost."""

    def test_deve_calcular_custo_basico_input_output(self):
        """Deve calcular corretamente o custo com tokens de entrada e saída."""
        # GPT-4o: input=0.0000025, output=0.000010
        cost = calculate_cost("gpt-4o", input_tokens=1000, output_tokens=500)

        expected = (1000 * 0.00000250) + (500 * 0.00001000)
        assert cost == pytest.approx(expected)

    def test_deve_calcular_custo_com_cached_tokens_azure(self):
        """Deve incluir tokens em cache no cálculo para modelos Azure."""
        # GPT-4o: input_cached_tokens=0.00000125
        cost = calculate_cost(
            "gpt-4o", input_tokens=1000, output_tokens=500, input_cached_tokens=2000
        )

        expected = (1000 * 0.00000250) + (500 * 0.00001000) + (2000 * 0.00000125)
        assert cost == pytest.approx(expected)

    def test_deve_calcular_custo_com_cache_read_anthropic(self):
        """Deve usar cache_read_input_tokens para modelos Anthropic."""
        # Claude 4.6 Sonnet: cache_read_input_tokens=0.00000033
        cost = calculate_cost(
            "us.anthropic.claude-sonnet-4-6",
            input_tokens=1000,
            output_tokens=500,
            input_cached_tokens=3000,
        )

        expected = (1000 * 0.00000330) + (500 * 0.00001650) + (3000 * 0.00000033)
        assert cost == pytest.approx(expected)

    def test_deve_calcular_custo_com_cache_creation_anthropic(self):
        """Deve incluir cache_creation_input_tokens no cálculo para Anthropic."""
        cost = calculate_cost(
            "us.anthropic.claude-sonnet-4-6",
            input_tokens=1000,
            output_tokens=500,
            cache_creation_input_tokens=5000,
        )

        expected = (1000 * 0.00000330) + (500 * 0.00001650) + (5000 * 0.00004125)
        assert cost == pytest.approx(expected)

    def test_deve_calcular_custo_com_reasoning_tokens(self):
        """Deve incluir output_reasoning_tokens no cálculo quando disponível."""
        # GPT-4.1: output_reasoning_tokens=0
        cost = calculate_cost(
            "gpt-4.1",
            input_tokens=1000,
            output_tokens=500,
            output_reasoning_tokens=200,
        )

        # output_reasoning_tokens está definido como 0, então não adiciona custo
        expected = (1000 * 0.0000020) + (500 * 0.0000080) + (200 * 0)
        assert cost == pytest.approx(expected)

    def test_deve_retornar_zero_para_modelo_inexistente(self):
        """Deve retornar 0.0 quando o modelo não existe na tabela de preços."""
        cost = calculate_cost(
            "modelo-inexistente", input_tokens=1000, output_tokens=500
        )

        assert cost == 0.0

    def test_deve_calcular_custo_apenas_com_input_tokens(self):
        """Deve calcular corretamente quando apenas input tokens são fornecidos."""
        cost = calculate_cost("gpt-4o", input_tokens=1000)

        expected = 1000 * 0.00000250
        assert cost == pytest.approx(expected)

    def test_deve_calcular_custo_apenas_com_output_tokens(self):
        """Deve calcular corretamente quando apenas output tokens são fornecidos."""
        cost = calculate_cost("gpt-4o", output_tokens=500)

        expected = 500 * 0.00001000
        assert cost == pytest.approx(expected)

    def test_deve_retornar_zero_sem_tokens(self):
        """Deve retornar 0.0 quando nenhum token é fornecido."""
        cost = calculate_cost("gpt-4o")

        assert cost == 0.0

    def test_deve_ignorar_cached_tokens_quando_nao_suportado(self):
        """Deve ignorar input_cached_tokens se o modelo não suporta cache."""
        # DeepSeek R1 não tem campos de cache
        cost = calculate_cost(
            "us.deepseek.r1-v1:0",
            input_tokens=1000,
            output_tokens=500,
            input_cached_tokens=2000,
        )

        # Não deve incluir cached tokens no cálculo
        expected = (1000 * 0.00000135) + (500 * 0.00000540)
        assert cost == pytest.approx(expected)

    def test_deve_calcular_custo_completo_com_todos_parametros(self):
        """Deve calcular corretamente quando todos os tipos de tokens são fornecidos."""
        cost = calculate_cost(
            "us.anthropic.claude-sonnet-4-6",
            input_tokens=1000,
            output_tokens=500,
            input_cached_tokens=2000,
            cache_creation_input_tokens=3000,
        )

        expected = (
            (1000 * 0.00000330)
            + (500 * 0.00001650)
            + (2000 * 0.00000033)
            + (3000 * 0.00004125)
        )
        assert cost == pytest.approx(expected)


class TestModelsPricingStructure:
    """Testes de validação da estrutura do dicionário MODELS_PRICING."""

    def test_deve_conter_modelos_azure(self):
        """Deve conter modelos Azure OpenAI no dicionário."""
        azure_models = [
            k for k, v in MODELS_PRICING.items() if v["fornecedora"] == "AZURE"
        ]
        assert len(azure_models) > 0
        assert "GPT-4o" in azure_models

    def test_deve_conter_modelos_aws(self):
        """Deve conter modelos AWS Bedrock (Anthropic) no dicionário."""
        aws_models = [k for k, v in MODELS_PRICING.items() if v["fornecedora"] == "AWS"]
        assert len(aws_models) > 0
        assert "Claude 4.6 Sonnet" in aws_models

    def test_deve_conter_modelos_vertexai(self):
        """Deve conter modelos Google VertexAI no dicionário."""
        vertexai_models = [
            k for k, v in MODELS_PRICING.items() if v["fornecedora"] == "VERTEXAI"
        ]
        assert len(vertexai_models) > 0
        assert "Gemini 2.5 Pro" in vertexai_models

    def test_todos_modelos_devem_ter_campos_obrigatorios(self):
        """Todos os modelos devem ter model_name, fornecedora, input e output."""
        for display_name, pricing in MODELS_PRICING.items():
            assert "model_name" in pricing, f"{display_name} sem model_name"
            assert "fornecedora" in pricing, f"{display_name} sem fornecedora"
            assert "input" in pricing, f"{display_name} sem input"
            assert "output" in pricing, f"{display_name} sem output"

    def test_precos_devem_ser_numericos_positivos(self):
        """Todos os valores de preço devem ser números positivos."""
        for display_name, pricing in MODELS_PRICING.items():
            assert pricing["input"] >= 0, f"{display_name} input negativo"
            assert pricing["output"] >= 0, f"{display_name} output negativo"

            if "input_cached_tokens" in pricing:
                assert pricing["input_cached_tokens"] >= 0, (
                    f"{display_name} input_cached_tokens negativo"
                )
