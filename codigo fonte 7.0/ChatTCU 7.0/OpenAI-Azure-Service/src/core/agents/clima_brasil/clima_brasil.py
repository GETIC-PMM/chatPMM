import logging
from typing import Optional

from src.core.agents.clima.clima_agente_base import ClimaAgenteBase
from src.core.agents.clima_brasil.clima_brasil_actions import ClimaBrasilActions
from src.core.agents.clima_brasil.clima_brasil_state import ClimaBrasilState
from src.domain.agent import Agent
from src.domain.schemas import ChatGptInput
from src.infrastructure.env import (
    COLLECTION_NAME_LANGGRAPH_CLIMA_BRASIL_CHECKPOINT_WRITE_IO,
    COLLECTION_NAME_LANGGRAPH_CLIMA_BRASIL_CHECKPOINTS,
    DB_NAME_LANGGRAPH_CHECKPOINT,
)
from src.infrastructure.lang_graph.dto.clima_brasil_dto import ClimaBrasilCheckpointDTO
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.security_tokens import DecodedEntraIDToken

logger = logging.getLogger(__name__)


class ClimaBrasil(ClimaAgenteBase, ClimaBrasilActions):
    """
    Classe responsável por gerenciar o agente Clima Brasil, que realiza análise de risco
    com base em prompts e dados fornecidos. Herda funcionalidades de ClimaBrasilActions e ClimaAgenteBase.
    """

    def __init__(
        self,
        chat_id: Optional[str],
        chatinput: ChatGptInput,
        agent: Agent,
        app_origem: str,
        token: DecodedEntraIDToken,
        sse_handler: EventSseStreamHandler,
        client_app_header: str = "chat-tcu-playground",
        agent_id: str = "CLIMA_BRASIL",
        **kwargs,
    ):
        ClimaAgenteBase.__init__(
            self,
            chat_id,
            chatinput,
            agent,
            app_origem,
            token,
            sse_handler,
            client_app_header,
            agent_id,
            **kwargs,
        )
        ClimaBrasilActions.__init__(
            self,
            chat_id,
            chatinput,
            agent,
            app_origem,
            token,
            sse_handler,
            client_app_header,
            agent_id,
            **kwargs,
        )

    def _get_state_class(self):
        return ClimaBrasilState

    def _get_checkpoint_dto(self) -> ClimaBrasilCheckpointDTO:
        return ClimaBrasilCheckpointDTO(
            prompt_usuario=self.chatinput.prompt_usuario,
            parametro_modelo_llm=self.chatinput.parametro_modelo_llm,
            thread_id_checkpoint=self.chat_id,
            checkpoint_id=getattr(self.chatinput, "checkpoint_id", None),
        )

    def _get_checkpoint_config(self):
        return {
            "db_name": DB_NAME_LANGGRAPH_CHECKPOINT,
            "checkpoint_collection_name": COLLECTION_NAME_LANGGRAPH_CLIMA_BRASIL_CHECKPOINTS,
            "writes_collection_name": COLLECTION_NAME_LANGGRAPH_CLIMA_BRASIL_CHECKPOINT_WRITE_IO,
        }
