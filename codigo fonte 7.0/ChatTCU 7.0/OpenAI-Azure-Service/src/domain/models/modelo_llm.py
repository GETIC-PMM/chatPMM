from enum import Enum
from typing import Dict, Optional

from pydantic import BaseModel, Field


class ModeloTipoEnum(str, Enum):
    """Tipos de modelos"""

    LLM = "LLM"
    ASR = "ASR"
    VISION = "VISION"


class ModeloFornecedoraEnum(str, Enum):
    """Fornecedoras de modelos"""

    AZURE = "AZURE"
    AWS = "AWS"
    VERTEXAI = "VERTEXAI"
    OPENAI = "OPENAI"


class ModeloInputs(BaseModel):
    """Tipos de entrada suportados"""

    text: bool = False
    image: bool = False
    audio: bool = False
    video: bool = False


class ModeloOutputs(BaseModel):
    """Tipos de saída suportados"""

    text: bool = False
    image: bool = False
    audio: bool = False
    video: bool = False


class TokenizerConfig(BaseModel):
    """Configuração de tokenizador"""

    tokensPerName: int = -1
    tokenizerModel: str
    tokensPerMessage: int = 4


class PricingConfig(BaseModel):
    """Configuração de preço"""

    input: float
    output: float
    input_cached_tokens: Optional[float] = None
    output_reasoning_tokens: Optional[float] = None
    cache_read_input_tokens: Optional[float] = None
    cache_creation_input_tokens: Optional[float] = None
    tokenizer_config: Optional[TokenizerConfig] = None


class ModeloLLM(BaseModel):
    """Modelo de dados para LLM no CosmosDB"""

    # ID MongoDB
    id: Optional[str] = Field(None, alias="_id")

    # Identificadores
    model_key: str  # ex: "gpt-5.5-thinking"
    model_type: ModeloTipoEnum

    # Informações de exibição
    posicao: int
    display_name: str
    description: str = ""
    icon: str = ""

    # Informações técnicas
    deployment_name: str
    version: str
    responses_api_version: Optional[str] = None

    # Fornecedor e região
    fornecedora: ModeloFornecedoraEnum
    regiao: Optional[str] = None

    # Limites de tokens
    max_tokens: int
    max_words: int
    max_tokens_out: int
    max_reasoning_tokens: int = 0

    # Configuração do modelo
    tiktoken_modelo: str
    tiktoken_encodding: str

    # Capacidades
    stream_support: bool = True
    reasoning_support: bool = False
    output_reasoning: bool = False
    min_reasoning_effort: Optional[str] = None
    web_search_support: bool = False

    # Parâmetros
    min_temperatura: float = 0
    min_top_p: float = 1.0

    # Entrada/Saída
    inputs: ModeloInputs
    outputs: ModeloOutputs

    # Status
    disponivel: bool = True
    is_beta: bool = False
    legado: bool = False
    ativo: bool = True

    # Preço
    langfuse_pricing: Optional[Dict] = None

    class Config:
        populate_by_name = True


class ModeloLLMFiltros(BaseModel):
    """Filtros para busca de modelos"""

    fornecedora: Optional[ModeloFornecedoraEnum] = None
    model_type: Optional[ModeloTipoEnum] = None
    apenas_disponveis: bool = False
    apenas_ativos: bool = True
    apenas_legados: Optional[bool] = None
    pagina: int = 1
    por_pagina: int = 50
