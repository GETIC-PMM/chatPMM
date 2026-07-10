from src.core.agents.acompanhamento_consolidado import ac_vote_workflow
from src.core.agents.consulta_consolidado import cc_vote_workflow
from src.core.agents.tce import tce_workflow
from src.core.agents.vote_execution_base import (
    VoteAgentConfig,
    execute_generic_vote_process,
)
from src.infrastructure.env import (
    COLLECTION_NAME_LANGGRAPH_AC_VOTO_CHECKPOINT_WRITE_IO,
    COLLECTION_NAME_LANGGRAPH_AC_VOTO_CHECKPOINTS,
    COLLECTION_NAME_LANGGRAPH_CC_VOTO_CHECKPOINT_WRITE_IO,
    COLLECTION_NAME_LANGGRAPH_CC_VOTO_CHECKPOINTS,
    COLLECTION_NAME_LANGGRAPH_TCE_VOTO_CHECKPOINT_WRITE_IO,
    COLLECTION_NAME_LANGGRAPH_TCE_VOTO_CHECKPOINTS,
)
from src.infrastructure.lang_graph.execution import vote_execution

CONSOLIDATED_AGENTS = {
    "TCE": VoteAgentConfig(
        workflow_builder=tce_workflow.build_tce_workflow,
        checkpoint_collection=COLLECTION_NAME_LANGGRAPH_TCE_VOTO_CHECKPOINTS,
        write_collection=COLLECTION_NAME_LANGGRAPH_TCE_VOTO_CHECKPOINT_WRITE_IO,
    ),
    "AC": VoteAgentConfig(
        workflow_builder=ac_vote_workflow.build_ac_workflow,
        checkpoint_collection=COLLECTION_NAME_LANGGRAPH_AC_VOTO_CHECKPOINTS,
        write_collection=COLLECTION_NAME_LANGGRAPH_AC_VOTO_CHECKPOINT_WRITE_IO,
    ),
    "CC": VoteAgentConfig(
        workflow_builder=cc_vote_workflow.build_ac_workflow,
        checkpoint_collection=COLLECTION_NAME_LANGGRAPH_CC_VOTO_CHECKPOINTS,
        write_collection=COLLECTION_NAME_LANGGRAPH_CC_VOTO_CHECKPOINT_WRITE_IO,
    ),
}


def get_agent_executor(tipo: str):
    """
    Retorna uma função executável.
    Se for um agente consolidado, retorna um wrapper para o executor base.
    Se for o agente padrão, retorna o do_vote_process dele.
    """
    if tipo in CONSOLIDATED_AGENTS:
        config = CONSOLIDATED_AGENTS[tipo]
        return lambda **kwargs: execute_generic_vote_process(config=config, **kwargs)

    # Retorna o vote_execution original (Minuta Voto/ Minuta Acordao / Minuta de Rejeicao)
    return vote_execution.do_vote_process
