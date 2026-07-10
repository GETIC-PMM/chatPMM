from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.domain.embedding_schemas import EmbeddingOutput
from src.infrastructure.env import (
    MODELO_EMBEDDING_002,
    MODELO_EMBEDDING_3_LARGUE,
    MODELO_EMBEDDING_3_SMALL,
)
from src.service.embedding_service import EmbeddingService


class TestEmbeddingService:
    def setup_method(self):
        self.service = EmbeddingService(usr_roles=["ADMIN"], login="usuario_teste")

    def test_get_available_models(self):
        expected_models = [
            MODELO_EMBEDDING_002,
            MODELO_EMBEDDING_3_LARGUE,
            MODELO_EMBEDDING_3_SMALL,
        ]
        assert self.service.get_available_models() == expected_models

    @patch("src.service.embedding_service.AsyncAzureOpenAI")
    def test__get_embeddings_client_sets_correct_headers(self, mock_openai):
        execution_id = "1234"
        client_mock = MagicMock()
        mock_openai.return_value = client_mock

        embeddings = self.service._get_embeddings_client(
            MODELO_EMBEDDING_002, execution_id
        )

        mock_openai.assert_called_once_with(
            api_version="2023-05-15",
            azure_endpoint=self.service.api_base,
            azure_deployment=MODELO_EMBEDDING_002,
            api_key=self.service.api_key,
            default_headers={
                "usuario": "usuario_teste",
                "desenvol": "false",
                "execution_id": execution_id,
            },
        )
        assert embeddings == client_mock.embeddings

    @pytest.mark.asyncio
    @patch("src.service.embedding_service.AsyncAzureOpenAI")
    async def test_create_embedding_success(self, mock_openai):
        # Arrange
        fake_embedding = [0.1, 0.2, 0.3]
        text = "Texto de teste"

        mock_response = MagicMock()
        mock_response.data = [MagicMock(embedding=fake_embedding)]

        embeddings_mock = AsyncMock()
        embeddings_mock.create.return_value = mock_response

        mock_client_instance = MagicMock()
        mock_client_instance.embeddings = embeddings_mock
        mock_openai.return_value = mock_client_instance

        # Act
        result = await self.service.create_embedding(text)

        # Assert
        assert isinstance(result, EmbeddingOutput)
        assert result.embedding == fake_embedding
        assert result.modelo == MODELO_EMBEDDING_002
        assert result.texto == text
        assert result.dimensoes == len(fake_embedding)

        embeddings_mock.create.assert_awaited_once_with(
            input=text, model=MODELO_EMBEDDING_002
        )
