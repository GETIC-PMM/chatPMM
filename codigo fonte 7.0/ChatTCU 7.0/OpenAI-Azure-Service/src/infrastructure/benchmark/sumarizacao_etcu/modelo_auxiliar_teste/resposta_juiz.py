from pydantic import BaseModel, Field


class RespostaJuiz(BaseModel):
    entidade: int = Field(
        ..., ge=0, le=10, description="Descrição de entidades relacionadas ao processo"
    )
    fidelidade: int = Field(
        ..., ge=0, le=10, description="Fidelidade ao conteúdo original: 0 a 10"
    )
    relevancia: int = Field(
        ..., ge=0, le=10, description="Relevância dos pontos destacados: 0 a 10"
    )
    concatenacao: int = Field(
        ...,
        ge=0,
        le=10,
        description="Coerência e concatenação das seções refinadas: 0 a 10",
    )
    consideracoes: str = Field(..., description="Considerações gerais sobre o resumo")
    consideracoes_vs_avaliacao_humana: str = Field(
        ...,
        description="Comparação do resumo avaliado com o resumo do especialista humano",
    )
    consideracoes_avaliacoes_sinteticas: str = Field(
        ...,
        description="Comparação do resumo avaliado com os resumos sintéticos de LLMs de alto raciocínio",
    )
    conclusao_final: str = Field(
        ...,
        description="Conclusão sobre a qualidade do resumo gerado pela técnica de refine com a janela testada",
    )
