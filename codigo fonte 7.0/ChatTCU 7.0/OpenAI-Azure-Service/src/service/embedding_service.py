import logging
import uuid
from typing import List, Optional, Union

from openai import AsyncAzureOpenAI

from src.conf.env import get_configs
from src.domain.embedding_schemas import EmbeddingOutput
from src.infrastructure.env import (
    MODELO_EMBEDDING_002,
    MODELO_EMBEDDING_3_LARGUE,
    MODELO_EMBEDDING_3_SMALL,
)
from src.infrastructure.roles import DESENVOLVEDOR

logger = logging.getLogger(__name__)
configs = get_configs()


class EmbeddingService:
    def __init__(self, usr_roles=None, login=None):
        self.usr_roles = usr_roles or []
        self.login = login
        self.api_key = configs.APIM_OPENAI_API_KEY.get_secret_value()
        self.api_base = configs.APIM_OPENAI_API_BASE
        self.available_models = [
            MODELO_EMBEDDING_002,
            MODELO_EMBEDDING_3_LARGUE,
            MODELO_EMBEDDING_3_SMALL,
        ]

    def get_available_models(self) -> List[str]:
        return self.available_models

    def _get_embeddings_client(self, model_name: str, execution_id: str):
        # Default API version
        api_version = "2023-05-15"
        deployment = model_name

        # Special case for text-embedding-3-large
        if model_name == MODELO_EMBEDDING_3_LARGUE:
            api_version = "2023-12-01-preview"

        embeddings_client = AsyncAzureOpenAI(
            api_version=api_version,
            azure_endpoint=self.api_base,
            azure_deployment=deployment,
            api_key=self.api_key,
            default_headers={
                "usuario": self.login if self.login else "",
                "desenvol": str(DESENVOLVEDOR in self.usr_roles).lower(),
                "execution_id": str(execution_id),
            },
        )

        return embeddings_client.embeddings

    async def create_embedding(
        self, text: Union[str, List[str]], model: Optional[str] = None
    ) -> EmbeddingOutput:
        execution_id = str(uuid.uuid4())
        model_name = model if model in self.available_models else MODELO_EMBEDDING_002

        logger.info(
            f">> {self.login} - Criando embedding usando o modelo: {model_name}"
        )

        embeddings_client = self._get_embeddings_client(model_name, execution_id)

        response = await embeddings_client.create(input=text, model=model_name)
        if isinstance(text, str):
            embedding_vector = response.data[0].embedding
            dimensoes = len(embedding_vector)
        else:
            embedding_vector = [item.embedding for item in response.data]
            dimensoes = len(embedding_vector[0]) if embedding_vector else 0

        return EmbeddingOutput(
            embedding=embedding_vector,
            modelo=model_name,
            texto=text,
            dimensoes=dimensoes,
        )
