from langgraph.checkpoint.mongodb.aio import AsyncMongoDBSaver

from src.conf.env import get_configs

configs = get_configs()


class MongoDBCheckpointManager:
    def __init__(
        self,
        checkpoint_collection_name: str,
        writes_collection_name: str,
        db_name: str = None,
        conn_string: str = None,
    ):
        self.conn_string = (
            conn_string or configs.AZURE_COSMOS_CONNECT_STR.get_secret_value()
        )
        self.db_name = db_name
        self.checkpoint_collection_name = checkpoint_collection_name
        self.writes_collection_name = writes_collection_name

    async def run_with_checkpointer(self, func, *args, **kwargs):
        async with AsyncMongoDBSaver.from_conn_string(
            conn_string=self.conn_string,
            db_name=self.db_name,
            checkpoint_collection_name=self.checkpoint_collection_name,
            writes_collection_name=self.writes_collection_name,
        ) as checkpointer:
            return await func(checkpointer, *args, **kwargs)
