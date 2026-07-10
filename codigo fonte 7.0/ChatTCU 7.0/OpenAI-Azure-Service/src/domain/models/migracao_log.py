"""
Modelo para log de migrações executadas
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class MigracaoLog(BaseModel):
    """
    Registro de uma migração executada

    Campos:
    - script_index: versão e ordem (ex: "v1_001")
    - nome_arquivo: nome do arquivo JSON migrado (ex: "v1_001_criar_indices_modelos_llm.json")
    - data_hora: quando a migração foi executada
    - sucesso: True se migração completou sem erros
    - mensagem: descrição do resultado
    - tempo_execucao_ms: quanto tempo levou em milissegundos
    """

    script_index: str = Field(
        ..., description="Versão e ordem da migração (ex: v1_001)"
    )
    nome_arquivo: str = Field(..., description="Nome do arquivo JSON migrado")
    data_hora: datetime = Field(
        default_factory=datetime.utcnow, description="Data/hora da execução"
    )
    sucesso: bool = Field(..., description="Se a migração foi bem-sucedida")
    mensagem: str = Field(..., description="Descrição do resultado")
    tempo_execucao_ms: Optional[float] = Field(
        None, description="Tempo de execução em ms"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "script_index": "v1_001",
                "nome_arquivo": "v1_001_criar_indices_modelos_llm.json",
                "data_hora": "2026-05-06T09:45:36Z",
                "sucesso": True,
                "mensagem": "Índices criados com sucesso",
                "tempo_execucao_ms": 250.5,
            }
        }
