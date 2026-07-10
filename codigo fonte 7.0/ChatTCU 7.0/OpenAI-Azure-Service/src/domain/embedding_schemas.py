from typing import List, Optional, Union

from pydantic import BaseModel, Field


class EmbeddingInput(BaseModel):
    texto: Union[str, List[str]] = Field(
        ..., description="Texto(s) para fazer o embedding"
    )
    modelo: Optional[str] = Field(None, description="Modelo usado no embedding")


class EmbeddingOutput(BaseModel):
    embedding: Union[List[float], List[List[float]]] = Field(
        ..., description="Vector criado"
    )
    modelo: str = Field(..., description="modelo usado no embedding")
    texto: Union[str, List[str]] = Field(..., description="texto(s) usado no embedding")
    dimensoes: int = Field(..., description="Número de dimensões do vetor")


class EmbeddingModelsOutput(BaseModel):
    modelos: List[str] = Field(..., description="Lista de modelos disponíveis")
