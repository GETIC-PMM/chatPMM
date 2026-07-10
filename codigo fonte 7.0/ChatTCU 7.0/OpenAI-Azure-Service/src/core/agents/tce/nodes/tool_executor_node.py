from src.core.agents.tce.nodes.fetch_pecas_processo import ProcessoPecaTool
from src.core.agents.vote_2_state import Vote2State


class ToolExecutorWithStateNode:
    def __init__(self, tools_instance: ProcessoPecaTool):
        self.tools_instance = tools_instance

    async def __call__(self, state: Vote2State) -> Vote2State:
        numero_processo = state["vote_request"].prompt_usuario
        pecas = await self.tools_instance.fetch_pecas_processo(numero_processo)
        state["pecas_do_processo"] = pecas

        return state
