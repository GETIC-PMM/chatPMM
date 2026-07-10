from src.infrastructure.realtimeaudio.util_realtime import Bcolors


class ErrorNode:
    def failure(self, state):
        Bcolors.print_bold_red("==========failure==========")

        state["current_node"] = "error"

        if "errors" not in state or state["errors"] is None:
            state["errors"] = []

        state["errors"].append(
            "Ocorreu uma falha no processamento do grafo de execução."
        )

        return state
