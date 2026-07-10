from src.infrastructure.lang_graph.nodes.vote.fetch_processe_parts_node import (
    FetchProcessPartsNode,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors


async def process_no_checkpoint(graph, initial_state, config):
    """
    Executa o grafo do início, sem checkpoint.
    Itera sobre os estados emitidos e imprime logs.
    """
    async for state in graph.astream(initial_state, config, stream_mode="values"):
        Bcolors.print_bold_green(str(state))


async def process_fetch_process_parts(graph, config):
    """
    Executa o grafo a partir do nó FetchProcessPartsNode.
    """
    async for state in graph.astream(None, config, stream_mode="values"):
        Bcolors.print_bold_green(str(state))


async def process_failure():
    """
    Trata falha no grafo.
    """
    Bcolors.print_bold_green("FALHOU - FAZ ALGUMA COISA...")


async def process_other(graph, config):
    """
    Executa o grafo para outros nós, invocando a execução completa.
    """
    await graph.ainvoke(None, config=config)


async def handle_checkpoint(graph, checkpoint_from_db, nodes):
    """
    Decide como retomar a execução do grafo baseado no nó atual do checkpoint.
    """
    config = checkpoint_from_db.config
    current_state = await graph.aget_state(config)
    current_node = current_state.values.get("current_node", "")

    if current_node == FetchProcessPartsNode.__name__:
        await process_fetch_process_parts(graph, config)
    elif current_node == nodes.failure.__name__:
        await process_failure()
    else:
        await process_other(graph, config)
