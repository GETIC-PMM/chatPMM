from typing import List, Optional, Union

from langchain_core.messages import HumanMessage, SystemMessage

from src.core.agents.prompts_agentes_voto import PROMPTS_CONFIG
from src.core.agents.vote_2_state import Vote2State
from src.domain.papel_enum import PapelEnum
from src.exceptions import BusinessException
from src.infrastructure.lang_graph.dto.chunk_response import ChunkStatusTypeEnum
from src.infrastructure.lang_graph.dto.vote_request import (
    TipoDocumentoEquivalenteEnum,
)
from src.infrastructure.lang_graph.service.vote_elastic_service import (
    VoteElasticService,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import (
    LLMHandler,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors


class GenerateHistoryHILNode:
    """Nó HIL para geração do histórico do voto com interação do usuário."""

    def __init__(self, llm_handler: LLMHandler):
        self.llm_handler = llm_handler

    async def _add_response_message_to_chat(
        self,
        state: Vote2State,
        content_resp: str,
        vote_elastic: VoteElasticService,
        raciocionio_content: Optional[str] = None,
    ):
        """Adiciona a mensagem de resposta do voto ao chat."""

        code_msg = await vote_elastic.add_message_to_chat(
            chat_id=state["chat_id"],
            content=content_resp,
            role=PapelEnum.ASSISTANT,
            vote_request=state["vote_request"],
            raciocionio_content=raciocionio_content,
        )
        return code_msg

    async def __call__(self, state: Vote2State):
        try:
            Bcolors.print_bold_red("==========GenerateHistoryHILNode==========")
            await self.llm_handler.get_sse_handle().send_start_step(
                "Gerando o Histórico a partir das peças selecionadas.",
                node_name=self.__class__.__name__,
            )
            vote_elastic = VoteElasticService()
            vote_request = state["vote_request"]

            # 1. Recupera as peças do estado (agora populado pelo nó anterior)
            pecas_processadas = state.get("pecas", [])

            feedback_usuario = state.get("feedback_historico")
            if feedback_usuario:
                Bcolors.print_bold_green(
                    f"🔄 Regenerando Histórico com feedback: {feedback_usuario}"
                )

            texto_instrucao = ""
            texto_parecer = ""
            tem_instrucao = False

            for peca in pecas_processadas:
                conteudo = peca.conteudo_peca

                # Identifica Instrução
                if (
                    peca.tipo_documento_equivalente
                    == TipoDocumentoEquivalenteEnum.INSTRUCAO
                ):
                    tem_instrucao = True
                    texto_instrucao += (
                        f"\n\n>>> CONTEÚDO DA INSTRUÇÃO TÉCNICA (Peça {peca.numero_ordem_peca}) <<<\n"
                        f"{conteudo}\n"
                    )

                # Identifica Parecer (Pelo Enum ou String)
                elif (
                    (
                        peca.tipo_documento_equivalente
                        == TipoDocumentoEquivalenteEnum.PARECER
                    )
                    or ("Parecer" in peca.tipo_documento)
                    or ("Ministério Público" in peca.tipo_documento)
                ):
                    texto_parecer += (
                        f"\n\n>>> CONTEÚDO DO PARECER DO MINISTÉRIO PÚBLICO (Peça {peca.numero_ordem_peca}) <<<\n"
                        f"{conteudo}\n"
                    )

            if not tem_instrucao and not texto_instrucao:
                pass

            prompt_combinado = f"""
            Seguem abaixo os conteúdos extraídos dos autos.

            INSTRUÇÕES OBRIGATÓRIAS:
            - Ignore títulos, cabeçalhos ou identificadores de seção, mesmo que estejam numerados.
            - Considere como TÍTULO qualquer linha curta, nominal, que apenas descreva o tema da seção e
            NÃO contenha explicação, contexto ou desenvolvimento.
            - Considere como PARÁGRAFO apenas texto explicativo ou descritivo, com frases completas (normalmente contendo verbos).
            - Retorne SOMENTE os parágrafos explicativos.
            - Não reescreva, não resuma e não explique o que foi removido.
            - Não inclua títulos, enumerações ou cabeçalhos no resultado final.

            --------------------------------------------------
            {texto_instrucao}
            --------------------------------------------------
            {texto_parecer}
            """

            messages = self._build_final_prompt(
                prompt_combinado, feedback_usuario, state
            )

            (
                content_resp,
                reasoning_content,
                _,
                _,
            ) = await self.llm_handler.call_llm_response(
                messages=messages,
                _stream=vote_request.stream,
                node=self.__class__.__name__,
                status_node=ChunkStatusTypeEnum.STREAMING.value,
                permitir_truncamento=True,
            )
            state["historico_voto"] = content_resp

            code_msg = await self._add_response_message_to_chat(
                state, content_resp, vote_elastic, reasoning_content
            )

            await self.llm_handler.get_sse_handle().send_metadata_as_done(
                {"code_msg": code_msg, "historico_texto": content_resp},
                self.__class__.__name__,
            )
            msg_final = "Histórico gerado. Aguardando validação."
            if feedback_usuario:
                msg_final = (
                    "Histórico corrigido conforme solicitação. Aguardando validação."
                )

            await self.llm_handler.get_sse_handle().send_end_step(
                msg_final,
                self.__class__.__name__,
            )

            state["awaiting_human_feedback"] = True

            return state

        except BusinessException as be:
            if hasattr(self, "_handle_exception"):
                self._handle_exception(be)
            else:
                raise be

    def _build_final_prompt(
        self,
        prompt_pecas: str,
        feedback_usuario: Optional[str] = None,
        state: Vote2State = None,
    ) -> List[Union[SystemMessage, HumanMessage]]:
        tipo_geracao = state.get("vote_request").tipo_geracao
        config_historico = PROMPTS_CONFIG.get(tipo_geracao)["historico"]
        if not config_historico:
            raise BusinessException(
                f"Configuração de prompt não encontrada para o tipo: {state.get('vote_request').tipo_geracao}"
            )
        instrucao_geral = config_historico.get("instrucao", "")
        if tipo_geracao == "AC":
            instrucoes_proximos_passos = (
                "**📌 PRÓXIMOS PASSOS :**\n"
                "O Histórico foi gerado. Para uma análise de mérito precisa nas **Razões de Decidir**, "
                "o ideal é que você forneça agora:\n"
                "1. **Análise dos Achados**\n"
                "2. **Propostas de Deliberação**\n\n"
                "- **Se você enviar esses dados:** Eu os usarei para compor a decisão.\n"
                "- **Se desejar seguir sem enviá-los:** Basta dizer 'prosseguir' ou 'gerar voto'.\n"
                "- **Para corrigir o Histórico:** Indique o que deve ser alterado."
            )
        else:
            instrucoes_proximos_passos = (
                "**📌 PRÓXIMOS PASSOS :**\n"
                "O Histórico foi gerado acima.\n"
                "- **Para aprovar:** Me passe as orientações para a Parte 2 (Razões de Decidir).\n"
                "- **Para corrigir:** Indique o que deve ser alterado."
            )
        instrucao_controle = f"""
                    # INSTRUÇÕES DE FINALIZAÇÃO E INTERAÇÃO (IMPORTANTE)

                    Ao terminar de escrever o Histórico (ou a justificativa de que não é possível fazê-lo), você DEVE seguir estritamente este formato de saída:

                    1. Finalize o texto jurídico/técnico.
                    2. Pule duas linhas.
                    3. Na linha seguinte, escreva uma mensagem direta ao usuário (User-Facing Message) orientando os próximos passos.

                    CASO DE SUCESSO (Documentos Válidos):
                    A mensagem após o separador deve ser EXATAMENTE esta:
                    '{instrucoes_proximos_passos}'

                    CASO DE FALHA (Documentos Insuficientes/Placeholders):
                    Escreva um texto técnico explicando a insuficiência e, após o separador, a mensagem:
                    "**⚠️ ATENÇÃO:**
                    Não foi possível gerar o histórico com os documentos atuais.
                    Por favor, faça o upload das peças originais (Instrução e Parecer) e solicite a regeração."
                    """

        # --- LÓGICA DE INJEÇÃO DE FEEDBACK ---
        if feedback_usuario:
            adendo_revisao = (
                f"\n\n#####################################################\n"
                f"ATENÇÃO: MODO DE REVISÃO E CORREÇÃO ATIVADO\n"
                f"#####################################################\n"
                f"O usuário leu a versão anterior do histórico e solicitou a seguinte correção:\n"
                f"Usuário adicionou as seguintes informações: '{feedback_usuario}'\n\n"
                f"INSTRUÇÃO DE REVISÃO: Reescreva o histórico completo baseando-se nos textos originais fornecidos abaixo, "
                f"mas garantindo que a correção solicitada pelo usuário seja rigorosamente atendida. "
                f"Se ele corrigiu uma data, um valor ou um nome, use a informação dele como prioritária sobre o texto extraído.\n"
            )
            instrucao_geral += adendo_revisao + "\n\n"
        instrucao_geral += instrucao_controle

        messages = [
            SystemMessage(content=instrucao_geral),
            HumanMessage(content=prompt_pecas),
        ]

        return messages
