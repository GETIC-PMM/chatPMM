import logging
from typing import Optional

from src.core.agents.clima.clima_agente_base import ClimaAgenteBase
from src.core.agents.climate_scanner.climate_scanner_actions import (
    ClimateScannerActions,
)
from src.core.agents.climate_scanner.climate_scanner_state import ClimateScannerState
from src.domain.agent import Agent
from src.domain.schemas import ChatGptInput
from src.infrastructure.env import (
    COLLECTION_NAME_LANGGRAPH_CLIMATE_SCANNER_CHECKPOINT_WRITE_IO,
    COLLECTION_NAME_LANGGRAPH_CLIMATE_SCANNER_CHECKPOINTS,
    DB_NAME_LANGGRAPH_CHECKPOINT,
)
from src.infrastructure.lang_graph.dto.climate_scanner_dto import (
    ClimateScannerCheckpointDTO,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.security_tokens import DecodedEntraIDToken

logger = logging.getLogger(__name__)

# No nível do módulo, exportar símbolos que os testes fazem patch


class ClimateScanner(ClimaAgenteBase, ClimateScannerActions):
    """
    Classe responsável por gerenciar o agente Climate Scanner, que realiza análise de risco
    com base em prompts e dados fornecidos. Herda funcionalidades de ClimateScannerActions e ClimaAgenteBase.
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
        agent_id: str = "CLIMATE_SCANNER",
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
        ClimateScannerActions.__init__(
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
        return ClimateScannerState

    def _get_checkpoint_dto(self) -> ClimateScannerCheckpointDTO:
        return ClimateScannerCheckpointDTO(
            prompt_usuario=self.chatinput.prompt_usuario,
            parametro_modelo_llm=self.chatinput.parametro_modelo_llm,
            thread_id_checkpoint=self.chat_id,
            checkpoint_id=getattr(self.chatinput, "checkpoint_id", None),
        )

    def _get_checkpoint_config(self):
        return {
            "db_name": DB_NAME_LANGGRAPH_CHECKPOINT,
            "checkpoint_collection_name": COLLECTION_NAME_LANGGRAPH_CLIMATE_SCANNER_CHECKPOINTS,
            "writes_collection_name": COLLECTION_NAME_LANGGRAPH_CLIMATE_SCANNER_CHECKPOINT_WRITE_IO,
        }
