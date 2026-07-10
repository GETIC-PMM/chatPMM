from typing import List, Optional, Union

from langchain_core.messages import HumanMessage, SystemMessage

from src.core.agents.prompts_agentes_voto import PROMPTS_CONFIG
from src.core.agents.vote_2_state import Vote2State
from src.domain.papel_enum import PapelEnum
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


class GenerateVoteTCENode:
    """
    Nó responsável pela Parte 2 do Voto: Razões de Decidir e Acórdão.
    Executado após aprovação do histórico.
    """

    def __init__(self, llm_handler: LLMHandler):
        self.llm_handler = llm_handler

    async def _add_response_message_to_chat(
        self,
        state: Vote2State,
        content_resp: str,
        vote_elastic: VoteElasticService,
        raciocionio_content: Optional[str] = None,
    ):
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
            vote_request = state["vote_request"]
            tipo_geracao = vote_request.tipo_geracao
            config_voto = PROMPTS_CONFIG.get(tipo_geracao, {}).get("voto")
            if not config_voto:
                raise Exception(
                    f"Configuração 'voto' não encontrada para o tipo: {tipo_geracao}"
                )

            Bcolors.print_bold_blue(
                "========== GenerateVoteTCENode (Parte 2: Mérito) =========="
            )
            await self.llm_handler.get_sse_handle().send_start_step(
                "Gerando o RAZÕES DE DECIDIR/ DECISÃO do voto.",
                node_name=self.__class__.__name__,
            )

            feedback_revisao = state.get("feedback_voto")
            texto_revisao_instrucao = ""

            if feedback_revisao:
                Bcolors.print_bold_red(f"⚠️ REVISÃO SOLICITADA: {feedback_revisao}")
                texto_revisao_instrucao = (
                    f"\n\n##################################################\n"
                    f"⚠️ INSTRUÇÃO DE CORREÇÃO (ATENÇÃO MÁXIMA) ⚠️\n"
                    f"O usuário REJEITOU a versão anterior deste Voto.\n"
                    f"Você deve reescrever o voto atendendo OBRIGATORIAMENTE ao seguinte pedido:\n"
                    f"USER FEEDBACK: '{feedback_revisao}'\n"
                    f"##################################################\n"
                )

            vote_elastic = VoteElasticService()
            vote_request = state["vote_request"]

            historico_aprovado = state.get("historico_voto", "")

            pecas_processadas = state.get("pecas", [])

            texto_instrucao = ""
            texto_parecer = ""
            tem_instrucao = False

            for peca in pecas_processadas:
                conteudo = peca.conteudo_peca

                if (
                    peca.tipo_documento_equivalente
                    == TipoDocumentoEquivalenteEnum.INSTRUCAO
                ):
                    tem_instrucao = True
                    texto_instrucao += (
                        f"\n\n>>> CONTEÚDO DA INSTRUÇÃO TÉCNICA (Peça {peca.numero_ordem_peca}) <<<\n"
                        f"{conteudo}\n"
                    )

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

            conteudo_pecas = (
                f"Seguem abaixo os conteúdos extraídos dos autos (incluindo metadados técnicos que você deve ignorar, focando no texto do documento).\n"
                f"{texto_instrucao}\n"
                f"--------------------------------------------------\n"
                f"{texto_parecer}"
            )

            prompt_input_final = (
                f"{texto_revisao_instrucao}"
                f"CONTEXTO DO PROCESSO - PARTE 1 (HISTÓRICO JÁ APROVADO):\n"
                f"O texto abaixo é o Relatório/Histórico que já foi gerado e validado. "
                f"Use-o como introdução e base factual para o seu Voto. NÃO O REESCREVA, apenas dê continuidade.\n"
                f"==================================================\n"
                f"{historico_aprovado}\n"
                f"==================================================\n\n"
                f"DADOS PARA ANÁLISE DE MÉRITO (PARTE 2):\n"
                f"Utilize os textos técnicos abaixo para fundamentar as Razões de Decidir:\n"
                f"{conteudo_pecas}"
            )

            messages = self._build_vote_prompt(prompt_input_final, config_voto)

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

            state["voto_merito"] = content_resp

            code_msg = await self._add_response_message_to_chat(
                state, content_resp, vote_elastic, reasoning_content
            )

            await self.llm_handler.get_sse_handle().send_metadata_as_done(
                {"code_msg": code_msg, "voto_merito": content_resp},
                self.__class__.__name__,
            )

            await self.llm_handler.get_sse_handle().send_end_step(
                "Voto de Mérito e Acórdão gerados com sucesso.",
                self.__class__.__name__,
            )

            return state

        except Exception as e:
            raise e

    def _build_vote_prompt(
        self, prompt_input: str, config_voto: dict
    ) -> List[Union[SystemMessage, HumanMessage]]:
        """
        Constrói o prompt contendo todas as regras de negócio, jurisprudência e estilo do TCU.
        """
        instrucao_controle_voto = """
                    # INSTRUÇÕES DE FINALIZAÇÃO E INTERAÇÃO (IMPORTANTE)

                    Ao terminar de escrever a seção de Razões de Decidir e o Acórdão/Decisão, você DEVE seguir estritamente este formato de saída:

                    1. Finalize o Voto com a frase de fecho ("Ante o exposto, VOTO...").
                    2. Pule duas linhas e escreva o separador.
                    3. Na linha seguinte, escreva a mensagem de interação final.

                    INCLUA EXATAMENTE O TEXTO A SEGUIR:


                    **📌 PRÓXIMOS PASSOS: Validação Final do Voto**

                    O Voto (incluindo as Razões de Decidir e a Proposta de Decisão/Acórdão) foi gerado acima.

                    * **Para Aprovar e Finalizar o Agente:** Digite **"Aprovar Voto"** ou **"Finalizar"**.
                    * **Para Corrigir/Regenerar:** Indique o que deve ser alterado (foco no mérito, fundamentação ou na decisão).
                """

        instrucao_sistema = config_voto.get("instrucao", "")
        instrucao_sistema += instrucao_controle_voto
        messages = [
            SystemMessage(content=instrucao_sistema),
            HumanMessage(content=prompt_input),
        ]

        return messages
