# Arquivo de controle de custos por modelo
# Preços em USD por token
#
# Campos de custo:
# - input: custo por token de entrada
# - output: custo por token de saída
# - input_cached_tokens: custo por token de entrada em cache (prompt caching)
# - output_reasoning_tokens: custo por token de raciocínio (extended thinking)
#
# Referências:
# - OpenAI/Azure: https://azure.microsoft.com/en-us/pricing/details/cognitive-services/openai-service/
# - Anthropic/AWS Bedrock: https://aws.amazon.com/bedrock/pricing/
# - Google Vertex AI: https://cloud.google.com/vertex-ai/generative-ai/pricing
# - DeepSeek: https://aws.amazon.com/bedrock/pricing/

MODELS_PRICING = {
    # ========== AZURE OPENAI ==========
    "GPT-5.5 Thinking": {
        "model_name": "gpt-5.5",
        "fornecedora": "AZURE",
        "input": 0.000005,  # $5.00/1M tokens
        "output": 0.00003000,  # $30.00/1M tokens
        "input_cached_tokens": 0.0000005,  # $0.50/1M tokens
        "tokenizer_config": {
            "tokensPerName": -1,
            "tokenizerModel": "gpt-4o",
            "tokensPerMessage": 4,
        },
    },
    "GPT-5.4 Pro": {
        "model_name": "gpt-5.4-pro",
        "fornecedora": "AZURE",
        "input": 0.00000125,  # $1.25/1M tokens
        "output": 0.00001000,  # $10.00/1M tokens
        "input_cached_tokens": 0.00000013,  # $0.13/1M tokens
        "tokenizer_config": {
            "tokensPerName": -1,
            "tokenizerModel": "gpt-4o",
            "tokensPerMessage": 4,
        },
    },
    "GPT-5.4 Thinking": {
        "model_name": "gpt-5.4",
        "fornecedora": "AZURE",
        "input": 0.00000125,  # $1.25/1M tokens
        "output": 0.00001000,  # $10.00/1M tokens
        "input_cached_tokens": 0.00000013,  # $0.13/1M tokens
        "tokenizer_config": {
            "tokensPerName": -1,
            "tokenizerModel": "gpt-4o",
            "tokensPerMessage": 4,
        },
    },
    "GPT-5.3 Instant": {
        "model_name": "gpt-5.3-chat",
        "fornecedora": "AZURE",
        "input": 0.00000125,  # $1.25/1M tokens
        "output": 0.00001000,  # $10.00/1M tokens
        "input_cached_tokens": 0.00000013,  # $0.13/1M tokens
        "tokenizer_config": {
            "tokensPerName": -1,
            "tokenizerModel": "gpt-4o",
            "tokensPerMessage": 4,
        },
    },
    "GPT-5.2 Thinking": {
        "model_name": "gpt-5.2",
        "fornecedora": "AZURE",
        "input": 0.00000125,  # $1.25/1M tokens
        "output": 0.00001000,  # $10.00/1M tokens
        "input_cached_tokens": 0.00000013,  # $0.13/1M tokens
        "tokenizer_config": {
            "tokensPerName": -1,
            "tokenizerModel": "gpt-4o",
            "tokensPerMessage": 4,
        },
    },
    "GPT-5.2 Instant": {
        "model_name": "gpt-5.2-chat",
        "fornecedora": "AZURE",
        "input": 0.00000125,  # $1.25/1M tokens
        "output": 0.00001000,  # $10.00/1M tokens
        "input_cached_tokens": 0.00000013,  # $0.13/1M tokens
        "tokenizer_config": {
            "tokensPerName": -1,
            "tokenizerModel": "gpt-4o",
            "tokensPerMessage": 4,
        },
    },
    "GPT-5.1 Thinking": {
        "model_name": "gpt-5.1",
        "fornecedora": "AZURE",
        "input": 0.00000125,  # $1.25/1M tokens
        "output": 0.00001000,  # $10.00/1M tokens
        "input_cached_tokens": 0.00000013,  # $0.13/1M tokens
        "tokenizer_config": {
            "tokensPerName": -1,
            "tokenizerModel": "gpt-4o",
            "tokensPerMessage": 4,
        },
    },
    "GPT-5.1 Instant": {
        "model_name": "gpt-5.1-chat",
        "fornecedora": "AZURE",
        "input": 0.00000125,  # $1.25/1M tokens
        "output": 0.00001000,  # $10.00/1M tokens
        "input_cached_tokens": 0.00000013,  # $0.13/1M tokens
        "tokenizer_config": {
            "tokensPerName": -1,
            "tokenizerModel": "gpt-4o",
            "tokensPerMessage": 4,
        },
    },
    "GPT-5.1 Codex": {
        "model_name": "gpt-5.1-codex",
        "fornecedora": "AZURE",
        "input": 0.00000125,  # $1.25/1M tokens
        "output": 0.00001000,  # $10.00/1M tokens
        "input_cached_tokens": 0.00000013,  # $0.13/1M tokens
        "tokenizer_config": {
            "tokensPerName": -1,
            "tokenizerModel": "gpt-4o",
            "tokensPerMessage": 4,
        },
    },
    "GPT-5.1 Codex-Mini": {
        "model_name": "gpt-5.1-codex-mini",
        "fornecedora": "AZURE",
        "input": 0.00000125,  # $1.25/1M tokens
        "output": 0.00001000,  # $10.00/1M tokens
        "input_cached_tokens": 0.00000013,  # $0.13/1M tokens
        "tokenizer_config": {
            "tokensPerName": -1,
            "tokenizerModel": "gpt-4o",
            "tokensPerMessage": 4,
        },
    },
    "GPT-5 Thinking": {
        "model_name": "gpt-5",
        "fornecedora": "AZURE",
        "input": 0.00000125,  # $1.25/1M tokens
        "output": 0.00001000,  # $10.00/1M tokens
        "input_cached_tokens": 0.00000013,  # $0.13/1M tokens
        "tokenizer_config": {
            "tokensPerName": -1,
            "tokenizerModel": "gpt-4o",
            "tokensPerMessage": 4,
        },
    },
    "GPT-5 Instant": {
        "model_name": "gpt-5-chat",
        "fornecedora": "AZURE",
        "input": 0.00000125,  # $1.25/1M tokens
        "output": 0.00001000,  # $10.00/1M tokens
        "input_cached_tokens": 0.00000013,  # $0.13/1M tokens
        "tokenizer_config": {
            "tokensPerName": -1,
            "tokenizerModel": "gpt-4o",
            "tokensPerMessage": 4,
        },
    },
    "GPT-4.1": {
        "model_name": "gpt-4.1",
        "fornecedora": "AZURE",
        "input": 0.0000020,  # $2.00/1M tokens
        "output": 0.0000080,  # $8.00/1M tokens
        "input_cached_tokens": 0.0000005,  # $0.50/1M tokens
        "output_reasoning_tokens": 0,
        "tokenizer_config": {
            "tokensPerName": -1,
            "tokenizerModel": "gpt-4o",
            "tokensPerMessage": 4,
        },
    },
    "GPT-4o": {
        "model_name": "gpt-4o",
        "fornecedora": "AZURE",
        "input": 0.00000250,  # $2.50/1M tokens
        "output": 0.00001000,  # $10.00/1M tokens
        "input_cached_tokens": 0.00000125,  # $1.25/1M tokens
        "tokenizer_config": {
            "tokensPerName": -1,
            "tokenizerModel": "gpt-4o",
            "tokensPerMessage": 4,
        },
    },
    "o1": {
        "model_name": "o1",
        "fornecedora": "AZURE",
        "input": 0.0000150,  # $15.00/1M tokens
        "output": 0.0000600,  # $60.00/1M tokens
        "input_cached_tokens": 0.0000075,  # $7.50/1M tokens
        "tokenizer_config": {
            "tokensPerName": -1,
            "tokenizerModel": "gpt-4o",
            "tokensPerMessage": 4,
        },
    },
    "o3": {
        "model_name": "o3",
        "fornecedora": "AZURE",
        "input": 0.0000020,  # $2.00/1M tokens
        "output": 0.0000080,  # $8.00/1M tokens
        "input_cached_tokens": 0.0000005,  # $0.50/1M tokens
        "tokenizer_config": {
            "tokensPerName": -1,
            "tokenizerModel": "gpt-4o",
            "tokensPerMessage": 4,
        },
    },
    "o3 Deep Research": {
        "model_name": "o3-deep-research",
        "fornecedora": "AZURE",
        "input": 0.0000020,  # $2.00/1M tokens
        "output": 0.0000080,  # $8.00/1M tokens
        "input_cached_tokens": 0.0000005,  # $0.50/1M tokens
        "tokenizer_config": {
            "tokensPerName": -1,
            "tokenizerModel": "gpt-4o",
            "tokensPerMessage": 4,
        },
    },
    "o4-mini": {
        "model_name": "o4-mini",
        "fornecedora": "AZURE",
        "input": 0.00000110,  # $1.10/1M tokens
        "output": 0.00000440,  # $4.40/1M tokens
        "input_cached_tokens": 0.00000028,  # $0.28/1M tokens
        "tokenizer_config": {
            "tokensPerName": -1,
            "tokenizerModel": "gpt-4o",
            "tokensPerMessage": 4,
        },
    },
    # ========== AZURE (xAI) ==========
    "Grok-4": {
        "model_name": "grok-4",
        "fornecedora": "AZURE",
        "input": 0.00000125,  # $1.25/1M tokens
        "output": 0.00001000,  # $10.00/1M tokens
        "input_cached_tokens": 0.00000013,  # $0.13/1M tokens
    },
    "Grok-4 Fast": {
        "model_name": "grok-4-fast-reasoning",
        "fornecedora": "AZURE",
        "input": 0.00000125,  # $1.25/1M tokens
        "output": 0.00001000,  # $10.00/1M tokens
        "input_cached_tokens": 0.00000013,  # $0.13/1M tokens
    },
    "Grok-4 Fast Non-Reasoning": {
        "model_name": "grok-4-fast-non-reasoning",
        "fornecedora": "AZURE",
        "input": 0.00000125,  # $1.25/1M tokens
        "output": 0.00001000,  # $10.00/1M tokens
        "input_cached_tokens": 0.00000013,  # $0.13/1M tokens
    },
    # ========== AWS BEDROCK (ANTHROPIC) ==========
    "Claude 4.7 Opus": {
        "model_name": "us.anthropic.claude-opus-4-7",
        "fornecedora": "AWS",
        "input": 0.000005,  # $5.00/1M tokens
        "input_tokens": 0.000005,  # $5.00/1M tokens
        "output": 0.000015,  # $15.00/1M tokens
        "output_tokens": 0.000015,  # $15.00/1M tokens
        "cache_read_input_tokens": 0.0000005,  # $0.50/1M tokens
        "cache_creation_input_tokens": 0.00000625,  # $6.25/1M tokens
    },
    "Claude 4.6 Opus": {
        "model_name": "us.anthropic.claude-opus-4-6-v1",
        "fornecedora": "AWS",
        "input": 0.000015,  # $15.00/1M tokens
        "input_tokens": 0.000015,  # $15.00/1M tokens
        "output": 0.000075,  # $75.00/1M tokens
        "output_tokens": 0.000075,  # $75.00/1M tokens
        "cache_read_input_tokens": 0.0000015,  # $1.50/1M tokens
        "cache_creation_input_tokens": 0.00001875,  # $18.75/1M tokens
    },
    "Claude 4.5 Opus": {
        "model_name": "us.anthropic.claude-opus-4-5-20251101-v1:0",
        "fornecedora": "AWS",
        "input": 0.000015,  # $15.00/1M tokens
        "input_tokens": 0.000015,  # $15.00/1M tokens
        "output": 0.000075,  # $75.00/1M tokens
        "output_tokens": 0.000075,  # $75.00/1M tokens
        "cache_read_input_tokens": 0.0000015,  # $1.50/1M tokens
        "cache_creation_input_tokens": 0.00001875,  # $18.75/1M tokens
    },
    "Claude 4.6 Sonnet": {
        "model_name": "us.anthropic.claude-sonnet-4-6",
        "fornecedora": "AWS",
        "input": 0.00000330,  # $3.30/1M tokens
        "input_tokens": 0.00000330,  # $3.30/1M tokens
        "output": 0.00001650,  # $16.50/1M tokens
        "output_tokens": 0.00001650,  # $16.50/1M tokens
        "cache_read_input_tokens": 0.00000033,  # $0.33/1M tokens
        "cache_creation_input_tokens": 0.00004125,  # $41.25/1M tokens
    },
    "Claude 4.5 Sonnet": {
        "model_name": "us.anthropic.claude-sonnet-4-5-20250929-v1:0",
        "fornecedora": "AWS",
        "input": 0.00000330,  # $3.30/1M tokens
        "input_tokens": 0.00000330,  # $3.30/1M tokens
        "output": 0.00001650,  # $16.50/1M tokens
        "output_tokens": 0.00001650,  # $16.50/1M tokens
        "cache_read_input_tokens": 0.00000033,  # $0.33/1M tokens
        "cache_creation_input_tokens": 0.00004125,  # $41.25/1M tokens
    },
    "Claude 4.1 Opus": {
        "model_name": "us.anthropic.claude-opus-4-1-20250805-v1:0",
        "fornecedora": "AWS",
        "input": 0.000015,  # $15.00/1M tokens
        "input_tokens": 0.000015,  # $15.00/1M tokens
        "output": 0.000075,  # $75.00/1M tokens
        "output_tokens": 0.000075,  # $75.00/1M tokens
        "cache_read_input_tokens": 0.0000015,  # $1.50/1M tokens
        "cache_creation_input_tokens": 0.00001875,  # $18.75/1M tokens
    },
    "Claude 4 Sonnet": {
        "model_name": "us.anthropic.claude-sonnet-4-20250514-v1:0",
        "fornecedora": "AWS",
        "input": 0.00000330,  # $3.30/1M tokens
        "input_tokens": 0.00000330,  # $3.30/1M tokens
        "output": 0.00001650,  # $16.50/1M tokens
        "output_tokens": 0.00001650,  # $16.50/1M tokens
        "cache_read_input_tokens": 0.00000033,  # $0.33/1M tokens
        "cache_creation_input_tokens": 0.00004125,  # $41.25/1M tokens
    },
    "Claude 4 Opus": {
        "model_name": "us.anthropic.claude-opus-4-20250514-v1:0",
        "fornecedora": "AWS",
        "input": 0.000015,  # $15.00/1M tokens
        "input_tokens": 0.000015,  # $15.00/1M tokens
        "output": 0.000075,  # $75.00/1M tokens
        "output_tokens": 0.000075,  # $75.00/1M tokens
        "cache_read_input_tokens": 0.0000015,  # $1.50/1M tokens
        "cache_creation_input_tokens": 0.00001875,  # $18.75/1M tokens
    },
    "Claude 3.7 Sonnet": {
        "model_name": "us.anthropic.claude-3-7-sonnet-20250219-v1:0",
        "fornecedora": "AWS",
        "input": 0.00000330,  # $3.30/1M tokens
        "input_tokens": 0.00000330,  # $3.30/1M tokens
        "output": 0.00001650,  # $16.50/1M tokens
        "output_tokens": 0.00001650,  # $16.50/1M tokens
        "cache_read_input_tokens": 0.00000033,  # $0.33/1M tokens
        "cache_creation_input_tokens": 0.00004125,  # $41.25/1M tokens
    },
    # ========== AWS BEDROCK (DEEPSEEK) ==========
    "DeepSeek R1": {
        "model_name": "us.deepseek.r1-v1:0",
        "fornecedora": "AWS",
        "input": 0.00000135,  # $1.35/1M tokens
        "output": 0.00000540,  # $5.40/1M tokens
    },
    # ========== GOOGLE VERTEX AI ==========
    "Gemini 3.1 Pro": {
        "model_name": "gemini-3.1-pro-preview",
        "fornecedora": "VERTEXAI",
        "input": 0.000002,  # $2.00/1M tokens
        "output": 0.000012,  # $12.00/1M tokens
    },
    "Gemini 3 Pro": {
        "model_name": "gemini-3-pro-preview",
        "fornecedora": "VERTEXAI",
        "input": 0.000002,  # $2.00/1M tokens
        "output": 0.000012,  # $12.00/1M tokens
    },
    "Gemini 3 Flash": {
        "model_name": "gemini-3-flash-preview",
        "fornecedora": "VERTEXAI",
        "input": 0.0000005,  # $0.50/1M tokens
        "output": 0.000003,  # $3.00/1M tokens
    },
    "Gemini 3.1 Flash Lite": {
        "model_name": "gemini-3.1-flash-lite-preview",
        "fornecedora": "VERTEXAI",
        "input": 0.00000025,  # $0.25/1M tokens
        "output": 0.0000015,  # $1.50/1M tokens
    },
    "Gemini 2.5 Pro": {
        "model_name": "gemini-2.5-pro",
        "fornecedora": "VERTEXAI",
        "input": 0.00000125,  # $1.25/1M tokens
        "output": 0.00001000,  # $10.00/1M tokens
    },
    "Gemini 2.5 Flash": {
        "model_name": "gemini-2.5-flash",
        "fornecedora": "VERTEXAI",
        "input": 0.0000003,  # $0.30/1M tokens
        "output": 0.0000025,  # $2.50/1M tokens
    },
}


def get_model_pricing(display_name: str) -> dict | None:
    """
    Retorna os dados de pricing de um modelo pelo display name.

    Args:
        display_name: Nome de exibição do modelo (ex: "GPT-5.1 Instant")

    Returns:
        Dict com dados de pricing ou None se não encontrado
    """
    return MODELS_PRICING.get(display_name)


def get_model_pricing_by_deployment(model_name: str) -> dict | None:
    """
    Retorna os dados de pricing de um modelo pelo deployment name.

    Args:
        model_name: Nome do deployment (ex: "gpt-5.1-chat")

    Returns:
        Dict com dados de pricing ou None se não encontrado
    """
    for display_name, pricing in MODELS_PRICING.items():
        if pricing["model_name"] == model_name:
            return {"display_name": display_name, **pricing}
    return None


def calculate_cost(
    model_name: str,
    input_tokens: int = 0,
    output_tokens: int = 0,
    input_cached_tokens: int = 0,
    output_reasoning_tokens: int = 0,
    cache_creation_input_tokens: int = 0,
) -> float:
    """
    Calcula o custo total de uma chamada ao modelo.

    Args:
        model_name: Nome do deployment
        input_tokens: Quantidade de tokens de entrada
        output_tokens: Quantidade de tokens de saída
        input_cached_tokens: Quantidade de tokens de entrada em cache
        output_reasoning_tokens: Quantidade de tokens de raciocínio
        cache_creation_input_tokens: Quantidade de tokens para criação de cache (Anthropic)

    Returns:
        Custo total em USD
    """
    pricing = get_model_pricing_by_deployment(model_name)
    if not pricing:
        return 0.0

    cost = (input_tokens * pricing["input"]) + (output_tokens * pricing["output"])

    if input_cached_tokens and "input_cached_tokens" in pricing:
        cost += input_cached_tokens * pricing["input_cached_tokens"]

    # cache_read_input_tokens é o equivalente ao input_cached_tokens para modelos Anthropic
    if input_cached_tokens and "cache_read_input_tokens" in pricing:
        cost += input_cached_tokens * pricing["cache_read_input_tokens"]

    if output_reasoning_tokens and "output_reasoning_tokens" in pricing:
        cost += output_reasoning_tokens * pricing["output_reasoning_tokens"]

    if cache_creation_input_tokens and "cache_creation_input_tokens" in pricing:
        cost += cache_creation_input_tokens * pricing["cache_creation_input_tokens"]

    return cost
