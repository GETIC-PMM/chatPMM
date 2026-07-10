from dataclasses import dataclass, field
from typing import Optional


@dataclass
class AvaliacaoJuiz:
    """Pontuações e considerações fornecidas por um juiz LLM sobre um resumo gerado."""

    juiz: str
    entidade: int
    fidelidade: int
    relevancia: int
    concatenacao: int
    consideracoes: str

    @property
    def media(self) -> float:
        return (
            self.entidade + self.fidelidade + self.relevancia + self.concatenacao
        ) / 4


@dataclass
class ResultadoBenchmarkSumarizacao:
    """Resultado consolidado de uma rodada do benchmark de sumarização de peça de processo."""

    modelo: str
    janela_tokens: int
    percentual_janela: Optional[float]
    resumo_gerado: str
    avaliacao_juiz_1: AvaliacaoJuiz
    avaliacao_juiz_2: AvaliacaoJuiz
    consideracoes_vs_avaliacao_humana: str
    consideracoes_avaliacoes_sinteticas: str
    conclusao_final: str
    relatorio_markdown: str = field(default="")
