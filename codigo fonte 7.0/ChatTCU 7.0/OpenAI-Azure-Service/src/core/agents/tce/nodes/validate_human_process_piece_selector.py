import logging
import traceback
from http.client import INTERNAL_SERVER_ERROR
from typing import Any, Dict

from src.core.agents.vote_2_state import Vote2State
from src.exceptions import BusinessException
from src.infrastructure.lang_graph.utils.llm_streams_utils import LLMHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


class ValidateHumanProcessPieceSelector:
    """
    Nó condicional que verifica à peça de Intruçãoselecionada pelo utilizador.
    Caso a seleção seja válida, o nó próximo será executado.
    """

    def __init__(self, llm_handler: LLMHandler):
        self.llm_handler = llm_handler

    async def __call__(self, state: Vote2State) -> Dict[str, Any]:
        try:
            Bcolors.print_bold_red("==========validatehumanpeaceselector==========")
            await self.llm_handler.get_sse_handle().send_start_step(
                "Analisando a seleção do usuário, quanto à peça.",
                node_name=self.__class__.__name__,
            )

            if state["pecas_selected"] is not None and len(state["pecas_selected"]) > 0:
                return {**state, "fetch_content_etcu_node": "fetch_content_etcu_node"}
            else:
                await self.llm_handler.get_sse_handle().send_business_error(
                    """Ocorreu um erro ao analisar a resposta do usuário,
                       possivelmente não há peças relacionadas.""",
                    node_name=self.__class__.__name__,
                )

                return {**state, "error": "error"}

        except Exception as erro:
            logger.error(erro)
            traceback.print_exc()
            raise BusinessException(
                "Ocorreu um erro ao checar a resposta do usuário.",
                INTERNAL_SERVER_ERROR,
            ) from erro
