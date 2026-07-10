import logging
from http.client import INTERNAL_SERVER_ERROR

from src.core.agents.vote_2_state import Vote2State
from src.domain.papel_enum import PapelEnum
from src.exceptions import BusinessException
from src.infrastructure.lang_graph.service.vote_elastic_service import (
    VoteElasticService,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


class ManageChatStatusNode:
    """
    Gerencia o status do chat: verifica se existe um chat_id,
    usa o existente ou cria um.
    """

    def __init__(self, vote_elastic: VoteElasticService):
        self.vote_elastic = vote_elastic

    async def __call__(self, state: Vote2State) -> Vote2State:
        state["current_node"] = "manage_chat_status"
        Bcolors.print_bold_red("==========Manage Chat Status==========")
        if "chat_id" in state and state["chat_id"]:
            chat_id = state["chat_id"]
            title = state.get("chat_title")

            logger.info(f"Usando chat existente: {chat_id}")

            if state.get("vote_request"):
                try:
                    await self.vote_elastic.add_message_to_chat(
                        chat_id=chat_id,
                        # Mensagem de sistema para contexto
                        content="Informe o número do processo:",
                        role=PapelEnum.SYSTEM,
                        vote_request=state["vote_request"],
                    )
                except Exception as e:
                    logger.error(
                        f"Erro ao adicionar mensagem ao chat existente {chat_id}: {e}"
                    )

        else:
            try:
                chat_id, title = await self.vote_elastic.create_vote_chat(
                    state["vote_request"], state["token"], state["app_origem"]
                )

                logger.info(f"Novo Chat ID criado: {chat_id} Título: {title}")

                state["chat_id"] = chat_id
                state["chat_title"] = title

            except BusinessException as be:
                raise be
            except Exception as e:
                logger.error(f"Erro ao criar novo chat: {e}")
                raise BusinessException(
                    message="Impossibilidade de criar o chat para o processo.",
                    code=INTERNAL_SERVER_ERROR,
                ) from e

        await self.vote_elastic.add_message_to_chat(
            chat_id=chat_id,
            content=state["vote_request"].prompt_usuario,
            role=PapelEnum.USER,
            vote_request=state["vote_request"],
        )
        logger.info(f"Mensagem inicial/troca processo adicionada ao chat: {chat_id}")

        return state
