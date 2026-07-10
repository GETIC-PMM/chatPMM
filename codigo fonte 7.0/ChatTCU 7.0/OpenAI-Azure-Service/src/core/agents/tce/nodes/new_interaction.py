import logging
from typing import List, Literal, Optional, Union

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field

from src.core.agents.vote_2_state import Vote2State
from src.infrastructure.lang_graph.utils.llm_streams_utils import (
    LLMHandler,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


class DecisaoInteracaoUsuario(BaseModel):
    """
    Classifica a intenção do usuário após a leitura do Histórico Processual.
    """

    acao: Literal["APROVAR", "REVISAR"] = Field(
        ...,
        description="Defina 'APROVAR' se o usuário concordar. Defina 'REVISAR' se o usuário pedir mudanças.",
    )
    feedback_revisao: Optional[str] = Field(
        None,
        description="Se REVISAR, extraia o que deve ser corrigido. Se APROVAR, null.",
    )
    dados_ac_enviados: Optional[str] = Field(
        None,
        description="Texto contendo achados e propostas, caso o usuário os tenha fornecido neste input.",
    )


class NovaInteracao:
    def __init__(self, llm_handler: LLMHandler, user_prompt: str):
        self.llm_handler = llm_handler
        self.user_prompt = user_prompt
        self.parser = JsonOutputParser(pydantic_object=DecisaoInteracaoUsuario)

    async def __call__(self, state: Vote2State):
        logger.info(
            Bcolors.string_bold_red(
                "🔄 [NovaInteracao] Analisando feedback do usuário..."
            )
        )

        last_user_input = self.user_prompt

        if not last_user_input:
            logger.warning("Nenhum input. Assumindo intenção deve gerar Voto.")
            return {"next_step": "agent"}

        logger.info(f"📥 Input Capturado: '{last_user_input}'")

        llm_messages = self._build_classification_prompt(last_user_input, state)

        try:
            response = await self.llm_handler.llm.ainvoke(llm_messages)

            decisao_dict = self.parser.parse(response.content)
            decisao = DecisaoInteracaoUsuario(**decisao_dict)

            logger.info(Bcolors.string_bold_green(f"🎯 Decisão Tomada: {decisao.acao}"))

            updates = {"next_step": decisao.acao}

            if decisao.acao == "REVISAR":
                logger.info(f"📝 Feedback capturado: {decisao.feedback_revisao}")
                updates["feedback_historico"] = decisao.feedback_revisao
            else:
                updates["feedback_historico"] = None
                if (
                    state["vote_request"].tipo_geracao == "AC"
                    and decisao.dados_ac_enviados
                ):
                    logger.info(
                        "✅ Dados técnicos (Achados/Propostas) detectados e armazenados."
                    )
                    updates["orientacoes_voto_ac"] = decisao.dados_ac_enviados

            return updates

        except Exception as e:
            logger.error(f"Erro ao classificar intenção: {e}")
            return {"next_step": "agent", "feedback_historico": None}

    def _build_classification_prompt(
        self, user_input: str, state: Vote2State
    ) -> List[Union[SystemMessage, HumanMessage]]:
        """
        Constrói o prompt de classificação de intenção, capaz de distinguir entre
        aprovação final e solicitações de alteração/enriquecimento do Histórico.
        """
        format_instructions = self.parser.get_format_instructions()
        contexto_ac = ""
        if state["vote_request"].tipo_geracao == "AC":
            contexto_ac = """
                    OBSERVAÇÃO PARA VOTO AC:
                    O usuário pode enviar 'Análise dos Achados' e 'Propostas'.
                    - Se ele enviar esses dados, considere como 'APROVAR' (avançar) e extraia todo o conteúdo técnico para o campo 'dados_ac_enviados'.
                    - Se ele disser apenas para seguir/prosseguir sem enviar dados, também classifique como 'APROVAR'.
                    """
        system_prompt_content = (
            "Você é o 'Cérebro Decisor' de um Assistente Jurídico do TCU (Tribunal de Contas da União). "
            "O contexto atual é: O sistema acabou de gerar a 'Parte 1: Histórico' de um voto.\n\n"
            "SUA MISSÃO:\n"
            "Analise a entrada do usuário e classifique a intenção em uma de duas categorias exatas: 'APROVAR' ou 'REVISAR'.\n"
            "Você deve ser capaz de distinguir se o usuário está satisfeito e quer ir para o futuro (Voto) ou se ele quer mexer no presente (Histórico).\n\n"
            f"{contexto_ac}"
            "DIRETRIZES DE CLASSIFICAÇÃO:\n\n"
            "1. CATEGORIA 'REVISAR' (Fluxo de Edição/Correção/Enriquecimento):\n"
            "   Classifique como REVISAR se o usuário:\n"
            "   - Apontar erros factuais (ex: 'A data da citação está errada', 'O nome do responsável é Y').\n"
            "   - Solicitar alterações de estilo ou tom (ex: 'Seja mais formal', 'Resuma o bloco 3').\n"
            "   - **FORNECER NOVOS DADOS**: Se o usuário colar um trecho de texto, um número de acórdão, ou uma informação nova e pedir para incluir ou considerar isso (ex: 'Adicione que ele foi revel', 'Use esta informação sobre a fase interna: ...').\n"
            "   - Fizer perguntas sobre o texto gerado (ex: 'Você tem certeza desse valor?').\n"
            "   - Der comandos mistos que exigem edição antes de prosseguir (ex: 'Adicione o CPF dele e depois pode seguir').\n\n"
            "2. CATEGORIA 'APROVAR' (Fluxo de Avanço):\n"
            "   Classifique como APROVAR se, E SOMENTE SE, o usuário:\n"
            "   - Confirmar explicitamente que o texto está bom (ex: 'Ok', 'Perfeito', 'Excelente').\n"
            "   - Solicitar o início da próxima etapa sem pedir alterações prévias (ex: 'Vá para o Voto', 'Faça a análise de mérito', 'Prossiga', 'Pode estruturar a segunda parte').\n"
            "   - Der instruções que se referem exclusivamente ao FUTURO (ex: 'No Voto, quero que você julgue irregular'). Isso indica que o Histórico (passado) está aceito.\n\n"
            "FORMATO DE RESPOSTA:\n"
            f"{format_instructions}\n"
            "Responda APENAS com o JSON válido. Não inclua markdown (```json), explicações ou texto extra."
        )

        return [
            SystemMessage(content=system_prompt_content),
            HumanMessage(content=user_input),
        ]
