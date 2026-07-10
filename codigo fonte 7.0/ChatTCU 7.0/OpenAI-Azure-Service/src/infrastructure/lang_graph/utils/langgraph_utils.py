import uuid

from langgraph.checkpoint.mongodb.aio import AsyncMongoDBSaver

from src.domain.schemas import ChatGptInput


async def get_checkpoint_and_config(
    chatgpt_input: ChatGptInput, checkpointer: AsyncMongoDBSaver
):
    """
    Recupera o checkpoint e a thread_config do banco de dados
        Se tem somente thread_id recupera o último checkpoint
        Se tem thread_id e checkpoint_id recupera o checkpoint específico
        Caso não tenha thread_id, cria um novo com uuid
    """

    thread_config = {
        "configurable": {
            "thread_id": chatgpt_input.thread_id_checkpoint,
            "checkpoint_id": None,
        }
    }

    checkpoint_from_db = None
    if chatgpt_input.thread_id_checkpoint:
        thread_config["configurable"]["thread_id"] = chatgpt_input.thread_id_checkpoint
        thread_config["configurable"]["checkpoint_id"] = (
            chatgpt_input.checkpoint_id if chatgpt_input.checkpoint_id else None
        )
        checkpoint_from_db = await checkpointer.aget_tuple(config=thread_config)
    else:
        # TODO: trocar por uuid 6 ou 7 depois...
        chatgpt_input.thread_id_checkpoint = str(uuid.uuid4())
        thread_config["configurable"]["thread_id"] = chatgpt_input.thread_id_checkpoint

    return thread_config, checkpoint_from_db
