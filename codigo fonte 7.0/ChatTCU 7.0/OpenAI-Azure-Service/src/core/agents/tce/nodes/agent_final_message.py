import logging

from langchain_core.messages import SystemMessage

from src.core.agents.vote_2_state import Vote2State
from src.domain.papel_enum import PapelEnum
from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkResponseTypeEnum,
    ChunkStatusTypeEnum,
)
from src.infrastructure.lang_graph.service.vote_elastic_service import (
    VoteElasticService,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import LLMHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


class AgentFinalMessage:
    def __init__(self, llm_handler: LLMHandler):
        self.llm_handler = llm_handler
        self.node_name = self.__class__.__name__

    async def _add_response_message_to_chat(
        self,
        state: Vote2State,
        content_resp: str,
        vote_elastic: VoteElasticService,
    ):
        """Salva a mensagem final no histórico do chat (Elasticsearch)."""
        code_msg = await vote_elastic.add_message_to_chat(
            chat_id=state["chat_id"],
            content=content_resp,
            role=PapelEnum.ASSISTANT,
            vote_request=state["vote_request"],
            raciocionio_content=None,
        )
        return code_msg

    async def __call__(self, state: Vote2State):
        try:
            Bcolors.print_bold_blue(
                "========== FinalMessageNode (Encerrando Agente) =========="
            )
            await self.llm_handler.get_sse_handle().send_start_step(
                "Finalizando o Agente TCE.",
                node_name=self.__class__.__name__,
            )
            sse_handler = self.llm_handler.get_sse_handle()

            final_msg_content = (
                "✅ A solicitação de Voto (incluindo todas as revisões) foi **APROVADA E FINALIZADA**.\n\n"
                "O assistente jurídico encerrou a interação e a minuta final está disponível no histórico do chat."
            )

            await sse_handler.send_chunk(
                ChunkResponseTypeEnum.CHAT_CONTENT.value,
                ChunkStatusTypeEnum.FULL_RESPONSE.value,
                final_msg_content,
                self.node_name,
            )

            vote_elastic = VoteElasticService()
            code_msg = await self._add_response_message_to_chat(
                state, final_msg_content, vote_elastic
            )

            await sse_handler.send_metadata_as_done(
                {
                    "code_msg": code_msg,
                    "status_final_agente": "COMPLETED_FINAL_VOTE",
                    "desabilitar_input": True,
                },
                self.node_name,
            )
            await sse_handler.send_end_step(
                "Agente de Consulta ao Voto finalizado com sucesso.", self.node_name
            )
            await sse_handler.send_stop_stream()

            final_message = SystemMessage(content=final_msg_content)
            updated_messages = state.get("messages", []) + [final_message]

            return {"messages": updated_messages}

        except Exception as e:
            logger.error(f"Erro no FinalMessageNode: {e}")
            await sse_handler.send_stop_stream()
            return state
