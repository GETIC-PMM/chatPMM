import logging
from typing import List, Literal, Optional, Union

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field

from src.core.agents.vote_2_state import Vote2State
from src.infrastructure.lang_graph.utils.llm_streams_utils import LLMHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


class DecisaoInteracaoVoto(BaseModel):
    """
    Classifica a intenção do usuário após a geração do Voto de Mérito.
    """

    acao: Literal["APROVAR_FINAL", "REVISAR_VOTO"] = Field(
        ...,
        description="Defina 'APROVAR_FINAL' se o usuário concordar com o texto, multa e decisão. Defina 'REVISAR_VOTO' se houver pedidos de alteração.",
    )
    feedback_revisao: Optional[str] = Field(
        None,
        description="Se REVISAR_VOTO, extraia exatamente o que deve ser alterado (ex: 'diminuir a multa', 'mudar fundamento'). Se APROVAR_FINAL, null.",
    )


class NovaInteracaoVoto:
    def __init__(self, llm_handler: LLMHandler, user_prompt: str):
        self.llm_handler = llm_handler
        self.user_prompt_atual = user_prompt
        self.parser = JsonOutputParser(pydantic_object=DecisaoInteracaoVoto)

    async def __call__(self, state: Vote2State):
        logger.info(
            Bcolors.string_bold_blue(
                "⚖️ [NovaInteracaoVoto] Analisando validação do usuário sobre o Voto..."
            )
        )
        tipo_geracao = state["vote_request"].tipo_geracao
        user_input = self.user_prompt_atual

        if not user_input:
            logger.warning("Nenhum input fornecido no request para análise de voto.")
            return {"next_step": "error"}

        logger.info(f"📥 Input Capturado do Request: '{user_input}'")

        llm_messages = self._build_classification_prompt(user_input, tipo_geracao)

        try:
            response = await self.llm_handler.llm.ainvoke(llm_messages)

            decisao_dict = self.parser.parse(response.content)
            decisao = DecisaoInteracaoVoto(**decisao_dict)

            logger.info(
                Bcolors.string_bold_green(f"🎯 Decisão de Voto: {decisao.acao}")
            )

            updates = {"next_step": decisao.acao}

            if decisao.acao == "REVISAR_VOTO":
                logger.info(
                    f"📝 Feedback de Mérito capturado: {decisao.feedback_revisao}"
                )
                updates["feedback_voto"] = decisao.feedback_revisao
            else:
                updates["feedback_voto"] = None

            return updates

        except Exception as e:
            logger.error(f"Erro ao classificar intenção no voto: {e}")
            return {"next_step": "error", "feedback_voto": None}

    def _build_classification_prompt(
        self, user_input: str, tipo_geracao: str
    ) -> List[Union[SystemMessage, HumanMessage]]:
        """
        Constrói o prompt de classificação para a fase de Voto, distinguindo entre
        concordância com o julgamento e solicitações de alteração de mérito/dosimetria.
        """
        format_instructions = self.parser.get_format_instructions()

        if tipo_geracao == "AC":
            diretrizes_especificas = """
                        ### DIRETRIZES PARA PROCESSO DE ACOMPANHAMENTO (AC):
                        Neste tipo de processo (AC), o foco é a fiscalização e o monitoramento.
                        1. CATEGORIA 'REVISAR_VOTO':
                           Classifique assim se o usuário pedir para:
                           - **Alterar Achados**: Mudar a interpretação técnica de um dado ou indicador.
                           - **Ajustar Deliberações**: Mudar uma 'Recomendação' para 'Determinação' (ou vice-versa), alterar prazos para o gestor cumprir ou suprimir monitoramentos.
                           - **Ponderações de Mérito**: Se o usuário discordar da conclusão sobre a eficácia da política pública ou gestão fiscal.
                        """
        else:
            diretrizes_especificas = """
                        ### DIRETRIZES PARA PROCESSO DE TCE:
                        "DIRETRIZES DE CLASSIFICAÇÃO:\n\n"
                        "1. CATEGORIA 'REVISAR_VOTO' (Fluxo de Ajuste Jurídico e Redacional):\n"
                        "   Classifique assim se o usuário solicitar QUALQUER alteração:\n"
                        "   - **Alteração de Mérito/Tese**: Pedidos para mudar o resultado (ex: 'Julgue regular com ressalvas', 'Acolha a defesa', 'Siga o MP e não a UT').\n"
                        "   - **Ajuste de Sanções/Dosimetria**: Pedidos sobre multas e débitos (ex: 'Retire o débito', 'Aumente a multa para o máximo', 'Não houve erro grosseiro', 'Reduza o valor por causa da atenuante X').\n"
                        "   - **Correção de Preliminares**: Ajustes sobre prescrição ou nulidades (ex: 'Reconheça a prescrição', 'A data do marco interruptivo está errada').\n"
                        "   - **Injeção de Argumentos**: Se o usuário fornecer um novo parágrafo de fundamentação ou jurisprudência (ex: 'Adicione que a boa-fé foi demonstrada conforme o Acórdão X...').\n"
                        "   - **Refinamento Textual**: Melhorias de estilo (ex: 'Seja mais duro na conclusão', 'Resuma a parte da revelia').\n\n"
                                """
        system_prompt_content = f"""Você é o 'Cérebro Decisor' da Fase de Julgamento de um Assistente Jurídico do TCU. "
            "O contexto atual é: O sistema gerou a 'Minuta de Voto (Fundamentação e Dispositivo)'.\n\n"
            "SUA MISSÃO:\n"
            "Classifique a intenção do usuário em 'APROVAR_FINAL' ou 'REVISAR_VOTO'. "
            {diretrizes_especificas}

            "2. CATEGORIA 'APROVAR_FINAL' (Fluxo de Encerramento):\n"
            "   Classifique assim se, E SOMENTE SE, o usuário:\n"
            "   - Concordar integralmente com o texto e o mérito (ex: 'Voto perfeito', 'De acordo', 'Sem reparos').\n"
            "   - Solicitar a geração do artefato final/seguinte sem pedir mudanças (ex: 'Gere o Acórdão', 'Pode fechar o processo', 'Finalize').\n"
            "   - Indicar que a decisão está correta (ex: 'É isso mesmo, mantenha a condenação').\n\n"
            "FORMATO DE RESPOSTA:\n"
            f"{format_instructions}\n"
            "Responda APENAS com o JSON válido, sem markdown ou explicações."""

        return [
            SystemMessage(content=system_prompt_content),
            HumanMessage(content=user_input),
        ]
