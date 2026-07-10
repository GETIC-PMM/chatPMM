import logging
import traceback
from http.client import INTERNAL_SERVER_ERROR

from src.exceptions import BusinessException
from src.infrastructure.lang_graph.state.vote_states import SumarizerState
from src.infrastructure.lang_graph.utils.llm_streams_utils import LLMHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


class CheckAnswerHumanDocsNode:
    """
    Nó condicional que verifica a resposta do usuário quanto as peças do processo.
    E encaminha para outro nó conforme a resposta, uma lista de peças desejadas.
    """

    def __init__(self, llm_handler: LLMHandler):
        self.llm_handler = llm_handler

    async def __call__(self, state: SumarizerState):
        try:
            Bcolors.print_bold_red("==========check_answer_human_docs==========")
            await self.llm_handler.get_sse_handle().send_start_step(
                "Analisando resposta do usuário, quanto às peças.",
                node_name=self.__class__.__name__,
            )

            if state["pecas_selected"] is not None and len(state["pecas_selected"]) > 0:
                return "fetch_content_parts"
            else:
                await self.llm_handler.get_sse_handle().send_business_error(
                    """Ocorreu um erro ao analisar a resposta do usuário,
                       possivelmente não há peças relacionadas.""",
                    node_name=self.__class__.__name__,
                )
                return "failure"

        except Exception as erro:
            logger.error(erro)
            traceback.print_exc()
            raise BusinessException(
                "Ocorreu um erro ao checar a resposta do usuário.",
                INTERNAL_SERVER_ERROR,
            ) from erro
