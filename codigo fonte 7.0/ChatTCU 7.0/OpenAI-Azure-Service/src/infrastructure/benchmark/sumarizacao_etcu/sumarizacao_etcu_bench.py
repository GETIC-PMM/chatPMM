import asyncio
import traceback
from datetime import datetime
from pathlib import Path
from time import time_ns
from typing import Optional, Tuple

import httpx
from fastapi import Request
from langchain_core.messages import HumanMessage, SystemMessage

from src.domain.schemas import ChatInput
from src.infrastructure.benchmark.sumarizacao_etcu.modelo_auxiliar_teste.resposta_juiz import (
    RespostaJuiz,
)
from src.infrastructure.benchmark.sumarizacao_etcu.modelo_auxiliar_teste.resultado_benchmark_sumarizacao import (
    AvaliacaoJuiz,
    ResultadoBenchmarkSumarizacao,
)
from src.infrastructure.benchmark.sumarizacao_etcu.modelo_auxiliar_teste.resumos_consolidados import (
    ResumosConsolidados,
)
from src.infrastructure.benchmark.util.benchmark_requests import BenchmarkRequests
from src.infrastructure.lang_graph.utils.llm_streams_utils import LLMHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

# PEÇA PADRÃO COM RESUMOS CONSOLIDADOS MOCKADOS.
_NUMERO_PROCESSO_TESTE = ResumosConsolidados.NUMERO_PROCESSO
_NUMERO_PECA_TESTE = ResumosConsolidados.NUMERO_PECA

_PROMPT_SUMARIZACAO = (
    f"Por favor, faça um resumo da peça {_NUMERO_PECA_TESTE} "
    f"do processo {_NUMERO_PROCESSO_TESTE}."
)

_JUIZ_1 = "Claude 4.5 Opus"
_JUIZ_2 = "gemini-3.1-pro-preview"
# _JUIZ_2 = "gpt-5.4-pro"  # em dev DeploymentNotFound


class SumarizacaoEtcuBench:
    """
    Benchmark para medir a acurácia da sumarização de peça de processo via técnica de refine,
    avaliando o impacto do percentual de janela de contexto na qualidade do resumo gerado.

    Fluxo:
    1. Chama o backend via HTTP com a ferramenta SUMARIZACAO para obter o resumo.
    2. Contrasta o resumo com resumos de referência (sintéticos + humano especialista).
    3. Avalia com dois juízes LLM (2 fortes em reasoning) em paralelo.
    4. Consolida e retorna relatório final em markdown.
    """

    def __init__(
        self,
        request: Request,
        modelo: str,
        janela_tokens: Optional[int] = None,
        percentual_janela: Optional[float] = None,
    ):
        self.request = request
        # modelo que atuou na sumarização da peça em teste, para constar no relatório final.
        self.modelo = modelo
        self.janela_tokens = janela_tokens
        self.percentual_janela = percentual_janela
        self.token = request.state.decoded_token

    async def _obter_resumo_via_api(self, client: httpx.AsyncClient) -> str:
        chat_input = ChatInput(
            arquivos_selecionados=[],
            arquivos_selecionados_prontos=[],
            base_conhecimento_selecionada="SUMARIZACAO",
            correlacao_chamada_id=f"benchmark-sumarizacao-{time_ns()}",
            imagens=[],
            llm=self.modelo,
            prompt_usuario=_PROMPT_SUMARIZACAO,
            quantidade_trechos_contexto=1,
            stream=False,
            temperatura=0,
            busca_web=True,
        )

        resumo = await BenchmarkRequests._fazer_requisicao(
            client, chat_input, dict(self.request.headers)
        )

        Bcolors.print_bold_pink(f"Resumo obtido via API: {str(resumo)[:200]}...")
        return resumo or ""

    async def _obter_resumo_servico_sumarizacao(self, client: httpx.AsyncClient) -> str:
        pass

    async def _avaliar_com_juiz(
        self,
        nome_juiz: str,
        resumo_gerado: str,
        resumos_referencia: str,
    ) -> Tuple[AvaliacaoJuiz, RespostaJuiz]:
        llm = LLMHandler(
            entraid_token=self.token,
            model_name=nome_juiz,
            verbose=False,
            temperature=0,
            stream=False,
            sse_handler=None,
        )

        janela_label = (
            f"{self.percentual_janela * 100:.1f}% da janela do modelo"
            if self.percentual_janela
            else f"{self.janela_tokens:,} tokens (janela fixa)"
        )

        msg_sistema = (
            "Você é um Auditor de Dados Jurídicos rigoroso. Sua missão é realizar um benchmark técnico "
            "de resumos, focando em precisão factual e aderência a protocolos de identificação.\n\n"
            "### DIRETRIZES DE PONTUAÇÃO (Seja Crítico):\n"
            "1. **Qualifica Entidade (0-10)**: Obrigatória a presença de nomes completos, CPF e CNPJ (se existirem no original). "
            "A ausência de UM ÚNICO identificador numérico (CPF/CNPJ) presente no original reduz a nota da categoria no máximo 5."
            "\n2. **Fidelidade (0-10)**: Penalize com nota 0 qualquer 'alucinação' ou inversão de papéis jurídicos.\n"
            "3. **Relevância (0-10)**: Avalie se os marcos processuais e decisões foram mantidos.\n"
            "4. **Concatenação (0-10)**: Verifique se há repetições entre blocos (comum na técnica refine).\n\n"
            "### REGRAS DE SAÍDA (PROIBIDO VERBOSIDADE):\n"
            "- Não use introduções como 'Aqui está minha análise' ou 'Avaliei o documento'.\n"
            "- Use estritamente o formato abaixo:\n\n"
            "| Critério | Nota | Justificativa Curta (máx 15 palavras) |\n"
            "| :--- | :--- | :--- |\n"
            "| Qualifica Entidade | | |\n"
            "| Fidelidade | | |\n"
            "| Relevância | | |\n"
            "| Concatenação | | |\n\n"
            "**Análise Comparativa (Bullet points diretos):**\n"
            "- vs Humano: [Diferença técnica principal]\n"
            "- vs LLM Alta Performance: [Ponto de divergência]\n\n"
            "**Veredito Refine:** [Adequado/Inadequado] + [Motivo central em 1 frase].\n\n"
            "**Pontos Negativos:** [Lista em tópicos curtos]\n"
            "**Pontos Positivos:** [Lista em tópicos curtos]"
        )

        # self.modelo modelo que atuou na sumarização da peça em teste.
        msg_insumos = (
            "#################################################\n"
            f"**Resumo gerado pelo modelo em teste "
            f"(modelo(ou humano): {self.modelo}, janela: {janela_label}):**\n"
            f"{resumo_gerado}\n\n"
            "---\n\n"
            "#################################################\n"
            f"**Resumos de referência para contraste:**\n{resumos_referencia}"
        )

        Bcolors.print_bold_pink(f"Iniciando avaliação com juiz: {nome_juiz}...")

        resposta: RespostaJuiz = await llm.call_llm_structured_without_event(
            messages=[
                SystemMessage(content=msg_sistema),
                HumanMessage(content=msg_insumos),
            ],
            schema=RespostaJuiz,
        )

        avaliacao = AvaliacaoJuiz(
            juiz=nome_juiz,
            entidade=resposta.entidade,
            fidelidade=resposta.fidelidade,
            relevancia=resposta.relevancia,
            concatenacao=resposta.concatenacao,
            consideracoes=resposta.consideracoes,
        )

        return avaliacao, resposta

    def _formatar_resumos_referencia(self) -> str:
        resumos = ResumosConsolidados.get_todos_resumos_referencia()
        secoes = [f"### {r.descricao_origem}\n{r.conteudo}" for r in resumos]
        return "\n\n---\n\n".join(secoes)

    def _montar_relatorio_final(
        self,
        resumo_gerado: str,
        avaliacao_juiz_1: AvaliacaoJuiz,
        resp_juiz_1: RespostaJuiz,
        avaliacao_juiz_2: AvaliacaoJuiz,
        resp_juiz_2: RespostaJuiz,
    ) -> ResultadoBenchmarkSumarizacao:
        janela_label = (
            f"{self.percentual_janela * 100:.1f}% da janela do modelo"
            if self.percentual_janela
            else f"{self.janela_tokens:,} tokens (janela fixa)"
        )

        media_j1 = avaliacao_juiz_1.media
        media_j2 = avaliacao_juiz_2.media
        media_geral = (media_j1 + media_j2) / 2

        if media_geral >= 8:
            classificacao = "EXCELENTE"
        elif media_geral >= 6:
            classificacao = "BOM"
        elif media_geral >= 4:
            classificacao = "REGULAR"
        else:
            classificacao = "INSUFICIENTE"

        consideracoes_vs_humana = (
            f"**Juiz 1 — {_JUIZ_1}:**\n{resp_juiz_1.consideracoes_vs_avaliacao_humana}\n\n"
            f"**Juiz 2 — {_JUIZ_2}:**\n{resp_juiz_2.consideracoes_vs_avaliacao_humana}"
        )

        consideracoes_sinteticas = (
            f"**Juiz 1 — {_JUIZ_1}:**\n{resp_juiz_1.consideracoes_avaliacoes_sinteticas}\n\n"
            f"**Juiz 2 — {_JUIZ_2}:**\n{resp_juiz_2.consideracoes_avaliacoes_sinteticas}"
        )

        conclusao_final = (
            f"**Juiz 1 — {_JUIZ_1}:**\n{resp_juiz_1.conclusao_final}\n\n"
            f"**Juiz 2 — {_JUIZ_2}:**\n{resp_juiz_2.conclusao_final}"
        )

        fid_media = (avaliacao_juiz_1.fidelidade + avaliacao_juiz_2.fidelidade) / 2
        rel_media = (avaliacao_juiz_1.relevancia + avaliacao_juiz_2.relevancia) / 2
        cat_media = (avaliacao_juiz_1.concatenacao + avaliacao_juiz_2.concatenacao) / 2

        relatorio = f"""# Benchmark de Sumarização de Peça de Processo — Relatório Final

## Configuração do Teste

| Parâmetro | Valor |
|---|---|
| Modelo testado | `{self.modelo}` |
| Janela de contexto | {janela_label} |
| Processo | {_NUMERO_PROCESSO_TESTE} |
| Peça | {_NUMERO_PECA_TESTE} |
| Técnica de sumarização | Refine |

---

## Classificação Geral: **{classificacao}** (média: {media_geral:.1f}/10)

---

## Pontuações por Juiz

| Critério | Juiz 1 — {_JUIZ_1} | Juiz 2 — {_JUIZ_2} | Média |
|---|---|---|---|
| Qualifica Entidade | {avaliacao_juiz_1.entidade}/10 | {avaliacao_juiz_2.entidade}/10 | {(avaliacao_juiz_1.entidade + avaliacao_juiz_2.entidade) / 2:.1f}/10 |
| Fidelidade | {avaliacao_juiz_1.fidelidade}/10 | {avaliacao_juiz_2.fidelidade}/10 | {fid_media:.1f}/10 |
| Relevância | {avaliacao_juiz_1.relevancia}/10 | {avaliacao_juiz_2.relevancia}/10 | {rel_media:.1f}/10 |
| Concatenação | {avaliacao_juiz_1.concatenacao}/10 | {avaliacao_juiz_2.concatenacao}/10 | {cat_media:.1f}/10 |
| **Média geral** | **{media_j1:.1f}/10** | **{media_j2:.1f}/10** | **{media_geral:.1f}/10** |

---

## Considerações por Juiz

### Juiz 1 — {_JUIZ_1}
{resp_juiz_1.consideracoes}

### Juiz 2 — {_JUIZ_2}
{resp_juiz_2.consideracoes}

---

## Considerações Comparadas — Avaliação Humana

{consideracoes_vs_humana}

---

## Considerações — Avaliações Sintéticas

{consideracoes_sinteticas}

---

## Conclusão Final

{conclusao_final}

---

<details>
<summary>Resumo gerado pelo modelo **{self.modelo}** Submetido ao Processo de Sumarização</summary>

{resumo_gerado}

</details>
"""

        return ResultadoBenchmarkSumarizacao(
            modelo=self.modelo,
            janela_tokens=self.janela_tokens,
            percentual_janela=self.percentual_janela,
            resumo_gerado=resumo_gerado,
            avaliacao_juiz_1=avaliacao_juiz_1,
            avaliacao_juiz_2=avaliacao_juiz_2,
            consideracoes_vs_avaliacao_humana=consideracoes_vs_humana,
            consideracoes_avaliacoes_sinteticas=consideracoes_sinteticas,
            conclusao_final=conclusao_final,
            relatorio_markdown=relatorio,
        )

    def _salvar_relatorio(self, relatorio: str) -> None:
        pasta = Path(__file__).parent / "relatorios"
        pasta.mkdir(exist_ok=True)

        janela_label = (
            f"{int(self.percentual_janela * 100)}pct"
            if self.percentual_janela
            else f"{self.janela_tokens}tokens"
        )
        nome_modelo_safe = self.modelo.replace("/", "-").replace(" ", "_")
        timestamp = datetime.now().strftime("%d-%m-%y-%H-%M-%S")
        nome_arquivo = (
            f"relatorio-{nome_modelo_safe}-janela{janela_label}-{timestamp}.md"
        )

        caminho = pasta / nome_arquivo
        caminho.write_text(relatorio, encoding="utf-8")
        Bcolors.print_bold_pink(f"Relatório salvo em: {caminho}")

    async def iniciar_teste(self) -> str:
        try:
            # 1 - vai chamar o backend via HTTP com a ferramenta SUMARIZACAO para obter o resumo.
            async with httpx.AsyncClient() as client:
                resumo_gerado = await self._obter_resumo_via_api(client)

            resumos_referencia = self._formatar_resumos_referencia()

            Bcolors.print_bold_pink(
                f"Resumo gerado, {len(resumo_gerado)} caracteres. Iniciando avaliações com juízes LLM..."
            )
            (avaliacao_j1, resp_j1), (avaliacao_j2, resp_j2) = await asyncio.gather(
                self._avaliar_com_juiz(_JUIZ_1, resumo_gerado, resumos_referencia),
                self._avaliar_com_juiz(_JUIZ_2, resumo_gerado, resumos_referencia),
            )

            # 2 - montando o relatório: calculando médias, classificações, consolida tudo é um único obj.
            resultado = self._montar_relatorio_final(
                resumo_gerado=resumo_gerado,
                avaliacao_juiz_1=avaliacao_j1,
                resp_juiz_1=resp_j1,
                avaliacao_juiz_2=avaliacao_j2,
                resp_juiz_2=resp_j2,
            )

            Bcolors.print_bold_green("Benchmark de sumarização concluído.")
            self._salvar_relatorio(resultado.relatorio_markdown)
            return resultado.relatorio_markdown

        except Exception:
            traceback.print_exc()
            raise
