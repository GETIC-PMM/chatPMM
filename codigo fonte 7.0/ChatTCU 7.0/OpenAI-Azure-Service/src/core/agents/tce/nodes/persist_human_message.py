import logging

from src.core.agents.vote_2_state import Vote2State
from src.domain.papel_enum import PapelEnum
from src.infrastructure.lang_graph.service.vote_elastic_service import (
    VoteElasticService,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


class PersistHumanMessageNode:
    def __init__(self, vote_elastic: VoteElasticService, user_prompt: str):
        """
        Intancia o elastic e como parâmetro a mensagem do usuário via -> prompt do usuário
        """
        self.vote_elastic = vote_elastic
        self.user_prompt = user_prompt

    async def __call__(self, state: Vote2State):
        logger.info(
            Bcolors.string_bold_green(
                "[PersistHumanMessage] Persistindo mensagem do usuário..."
            )
        )

        chat_id = state.get("chat_id")
        vote_request = state.get("vote_request")

        if not self.user_prompt:
            logger.warning("Nenhum 'user_prompt' fornecido para persistência.")
            return state

        try:
            await self.vote_elastic.add_message_to_chat(
                chat_id=chat_id,
                content=self.user_prompt,
                role=PapelEnum.USER,
                vote_request=vote_request,
            )
            logger.info(f"Mensagem persistida com sucesso no chat {chat_id}")

        except Exception as e:
            logger.error(f"Erro ao persistir mensagem humana: {e}")
        return state
