import json
import logging
from typing import List, Union

from langchain_core.messages import HumanMessage

from src.infrastructure.lang_graph.dto.vote_request import PecaVotoSelectedDTO
from src.infrastructure.lang_graph.state.vote_states import SumarizerState
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


class AvailFeedbackDocsNode:
    """Nó criado para amarração do nó condicional CheckAnswerHumanDocsNode."""

    def __init__(self, new_prompt: str):
        self.new_prompt = new_prompt

    def __call__(self, state: SumarizerState):
        state["messages"].append(HumanMessage(self.new_prompt))
        state["vote_request"].prompt_usuario = self.new_prompt
        Bcolors.print_bold_red("==========AvailFeedbackDocsNode==========")
        Bcolors.print_bold_blue(f"Novo prompt: {self.new_prompt}")
        # Bcolors.print_bold_blue(str(state["messages"][-1]))

        # adicionar as peças selecionadas ao estado
        pecas_selected = self.convert_jsonstr_to_peca_votos_selected(self.new_prompt)
        state["pecas_selected"] = pecas_selected

        return state

    @staticmethod
    def convert_jsonstr_to_peca_votos_selected(
        json_str: str,
    ) -> Union[PecaVotoSelectedDTO, List[PecaVotoSelectedDTO]]:
        data = json.loads(json_str)

        if isinstance(data, list) and all(isinstance(item, dict) for item in data):
            return [PecaVotoSelectedDTO(**item) for item in data]
        elif isinstance(data, dict):
            return [PecaVotoSelectedDTO(**data)]
        else:
            raise ValueError("Formato JSON inválido")
