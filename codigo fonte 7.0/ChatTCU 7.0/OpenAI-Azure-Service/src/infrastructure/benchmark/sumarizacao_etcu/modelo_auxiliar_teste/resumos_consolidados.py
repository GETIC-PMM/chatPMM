import json
from dataclasses import dataclass
from pathlib import Path
from typing import List

from src.infrastructure.realtimeaudio.util_realtime import Bcolors


@dataclass
class ResumoConsolidado:
    """Representa um resumo de referência usado como base de comparação no benchmark."""

    origem: str
    descricao_origem: str
    conteudo: str
    qtd_tokens_entrada: int
    tempo_decorrido: float


class ResumosConsolidados:
    """
    Stubs de resumos de referência para o documento alvo de teste:
      - Processo: 00434420138
      - Peça: 1

    Contém dois tipos de referências:
    1. Resumos sintéticos: gerados por LLMs estado da arte com alto esforço de raciocínio.
    2. Resumo humano: elaborado e aceito por especialista da área.

    Substitua os campos `conteudo` com os textos reais ao preparar o benchmark.
    """

    NUMERO_PROCESSO = "00434420138"
    NUMERO_PECA = "1"

    @staticmethod
    def _load_entries() -> list:
        _json_path = Path(__file__).parent.parent / "stubs" / "resumos_mocked.json"
        with _json_path.open(encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def _extract_conteudo(resumo_raw) -> str:
        if isinstance(resumo_raw, list):
            return "".join(
                bloco["text"] for bloco in resumo_raw if bloco.get("type") == "text"
            )
        return resumo_raw

    @classmethod
    def get_resumos_sinteticos(cls) -> List[ResumoConsolidado]:
        """
        Resumos pré-processados gerados por LLMs de alta capacidade de raciocínio.
        Utilizados como baseline sintético para contraste LLM-as-Judge.
        """

        resumos: List[ResumoConsolidado] = []
        for entry in cls._load_entries():
            modelo = entry["modelo"]
            resumos.append(
                ResumoConsolidado(
                    origem=modelo,
                    descricao_origem=f"Resumo gerado por LLM (Raciocínio de Alto Esforço): {modelo}.",
                    conteudo=cls._extract_conteudo(entry["resumo"]),
                    qtd_tokens_entrada=entry["quantidade_tokens_entrada"],
                    tempo_decorrido=entry["tempo_decorrido"],
                )
            )
            Bcolors.string_bold_blue(
                f"Carregado resumo de {modelo} com {len(resumos[-1].conteudo)} caracteres."
            )
        return resumos

    @classmethod
    def get_resumo_humano(cls) -> List[ResumoConsolidado]:
        """
        Resumo elaborado e validado por especialista humano.
        Utilizado como padrão-ouro para comparação de fidelidade e relevância.
        """
        resumos: List[ResumoConsolidado] = []
        for entry in cls._load_entries():
            if entry["modelo"] == "especialista-humano":
                resumos.append(
                    ResumoConsolidado(
                        origem="especialista-humano",
                        descricao_origem="Resumo aceito por especialista humano da área",
                        conteudo=cls._extract_conteudo(entry["resumo"]),
                        qtd_tokens_entrada=entry["quantidade_tokens_entrada"],
                        tempo_decorrido=entry["tempo_decorrido"],
                    )
                )
                Bcolors.string_bold_blue(
                    f"Carregado resumo humano com {len(resumos[-1].conteudo)} caracteres."
                )
        return resumos

    @classmethod
    def get_todos_resumos_referencia(cls) -> List[ResumoConsolidado]:
        """Retorna todos os resumos de referência (sintéticos + humano)."""
        sinteticos = cls.get_resumos_sinteticos() or []
        humanos = cls.get_resumo_humano() or []
        return sinteticos + humanos
