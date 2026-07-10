"""Testes unitários para o módulo de vetorização genérica."""

from unittest.mock import MagicMock, Mock, patch

import pytest
from azure.search.documents import SearchClient

from src.core.vectorization import (
    VectorizationConfig,
    create_jurisprudencia_vectorization_config,
    create_normas_vectorization_config,
    create_sections_vector_generic,
)


class TestVectorizationConfig:
    """Testes para a classe VectorizationConfig."""

    def test_vectorization_config_default_values(self):
        """Testa se os valores padrão estão corretos."""
        config = VectorizationConfig(index_name="test_index")

        assert config.index_name == "test_index"
        assert config.span_name == "create_sections_vector"
        assert config.vector_field == "trechoVector"
        assert config.content_field == "trecho"
        assert config.id_field == "id"
        assert config.log_prefix == ""

    def test_vectorization_config_custom_values(self):
        """Testa configuração com valores customizados."""
        config = VectorizationConfig(
            index_name="custom_index",
            span_name="custom_span",
            vector_field="customVector",
            content_field="content",
            id_field="document_id",
            log_prefix="[CUSTOM] ",
        )

        assert config.index_name == "custom_index"
        assert config.span_name == "custom_span"
        assert config.vector_field == "customVector"
        assert config.content_field == "content"
        assert config.id_field == "document_id"
        assert config.log_prefix == "[CUSTOM] "


class TestCreateSectionsVectorGeneric:
    """Testes para a função create_sections_vector_generic."""

    def setup_method(self):
        """Configuração inicial para cada teste."""
        self.search_config = {"searchservice": "test-service", "search_credential": Mock()}
        self.config = VectorizationConfig(index_name="test_index", span_name="test_span", log_prefix="[TEST] ")
        self.embeddings_openai = Mock()

    @patch("src.core.vectorization.SearchClient")
    @patch("src.core.vectorization.tracer")
    def test_create_sections_vector_generic_empty_vector(self, mock_tracer, mock_search_client):
        """Testa criação de vetores para documentos sem vetor preenchido."""
        # Setup mocks
        mock_span = Mock()
        mock_tracer.start_as_current_span.return_value.__enter__.return_value = mock_span

        mock_client_instance = Mock()
        mock_search_client.return_value = mock_client_instance

        # Mock search results
        mock_result = {"id": "doc1", "trecho": "Texto de exemplo", "trechoVector": []}  # Vetor vazio
        mock_client_instance.search.return_value = [mock_result]

        # Mock embeddings
        test_vector = [0.1, 0.2, 0.3]
        self.embeddings_openai.embed_query.return_value = test_vector

        # Execute function
        results = list(
            create_sections_vector_generic(
                search_config=self.search_config, config=self.config, k=1000, inicio=0, embeddings_openai=self.embeddings_openai
            )
        )

        # Assertions
        assert len(results) == 1
        assert results[0]["id"] == "doc1"
        assert results[0]["trechoVector"] == test_vector

        # Verify SearchClient was created correctly
        mock_search_client.assert_called_once_with(
            endpoint="https://test-service.search.windows.net",
            index_name="test_index",
            credential=self.search_config["search_credential"],
        )

        # Verify search was called with correct parameters
        mock_client_instance.search.assert_called_once_with(search_text="*", top=1000, skip=0)

        # Verify embeddings was called
        self.embeddings_openai.embed_query.assert_called_once_with("Texto de exemplo")

    @patch("src.core.vectorization.SearchClient")
    @patch("src.core.vectorization.tracer")
    def test_create_sections_vector_generic_existing_vector(self, mock_tracer, mock_search_client):
        """Testa comportamento com documentos que já possuem vetor."""
        # Setup mocks
        mock_span = Mock()
        mock_tracer.start_as_current_span.return_value.__enter__.return_value = mock_span

        mock_client_instance = Mock()
        mock_search_client.return_value = mock_client_instance

        # Mock search results with existing vector
        mock_result = {"id": "doc1", "trecho": "Texto de exemplo", "trechoVector": [0.1, 0.2, 0.3]}  # Vetor já preenchido
        mock_client_instance.search.return_value = [mock_result]

        # Execute function
        results = list(
            create_sections_vector_generic(
                search_config=self.search_config, config=self.config, embeddings_openai=self.embeddings_openai
            )
        )

        # Assertions - não deve retornar nenhum resultado pois o vetor já existe
        assert len(results) == 0

        # Verify embeddings was NOT called
        self.embeddings_openai.embed_query.assert_not_called()

    @patch("src.core.vectorization.SearchClient")
    @patch("src.core.vectorization.tracer")
    @patch("src.core.vectorization.logger")
    def test_create_sections_vector_generic_embedding_error(self, mock_logger, mock_tracer, mock_search_client):
        """Testa tratamento de erro na criação de embeddings."""
        # Setup mocks
        mock_span = Mock()
        mock_tracer.start_as_current_span.return_value.__enter__.return_value = mock_span

        mock_client_instance = Mock()
        mock_search_client.return_value = mock_client_instance

        # Mock search results
        mock_result = {"id": "doc1", "trecho": "Texto de exemplo", "trechoVector": []}
        mock_client_instance.search.return_value = [mock_result]

        # Mock embeddings error
        test_error = Exception("Erro no embedding")
        self.embeddings_openai.embed_query.side_effect = test_error

        # Execute function
        results = list(
            create_sections_vector_generic(
                search_config=self.search_config, config=self.config, embeddings_openai=self.embeddings_openai
            )
        )

        # Assertions - não deve retornar resultados devido ao erro
        assert len(results) == 0

        # Verify error was logged
        mock_logger.error.assert_called_once()
        mock_span.record_exception.assert_called_once_with(test_error)

    @patch("src.core.vectorization.SearchClient")
    @patch("src.core.vectorization.tracer")
    def test_create_sections_vector_generic_custom_fields(self, mock_tracer, mock_search_client):
        """Testa função com campos customizados."""
        # Setup config with custom fields
        custom_config = VectorizationConfig(
            index_name="test_index", vector_field="customVector", content_field="customContent", id_field="customId"
        )

        # Setup mocks
        mock_span = Mock()
        mock_tracer.start_as_current_span.return_value.__enter__.return_value = mock_span

        mock_client_instance = Mock()
        mock_search_client.return_value = mock_client_instance

        # Mock search results with custom fields
        mock_result = {"customId": "doc1", "customContent": "Texto customizado", "customVector": []}
        mock_client_instance.search.return_value = [mock_result]

        # Mock embeddings
        test_vector = [0.4, 0.5, 0.6]
        self.embeddings_openai.embed_query.return_value = test_vector

        # Execute function
        results = list(
            create_sections_vector_generic(
                search_config=self.search_config, config=custom_config, embeddings_openai=self.embeddings_openai
            )
        )

        # Assertions
        assert len(results) == 1
        assert results[0]["customId"] == "doc1"
        assert results[0]["customVector"] == test_vector

        # Verify embeddings was called with custom content field
        self.embeddings_openai.embed_query.assert_called_once_with("Texto customizado")


class TestConfigurationHelpers:
    """Testes para as funções helper de configuração."""

    def test_create_jurisprudencia_vectorization_config(self):
        """Testa criação de configuração para jurisprudência."""
        config = create_jurisprudencia_vectorization_config("juris_index")

        assert config.index_name == "juris_index"
        assert config.span_name == "create_sections_vector_jurisprudencia"
        assert config.log_prefix == "[JURISPRUDENCIA] "
        assert config.vector_field == "trechoVector"
        assert config.content_field == "trecho"
        assert config.id_field == "id"

    def test_create_normas_vectorization_config(self):
        """Testa criação de configuração para normas."""
        config = create_normas_vectorization_config("normas_index")

        assert config.index_name == "normas_index"
        assert config.span_name == "create_sections_vector_normas"
        assert config.log_prefix == "[NORMAS] "
        assert config.vector_field == "trechoVector"
        assert config.content_field == "trecho"
        assert config.id_field == "id"


@patch("src.core.vectorization.tqdm")
@patch("src.core.vectorization.SearchClient")
@patch("src.core.vectorization.tracer")
def test_create_sections_vector_generic_integration(mock_tracer, mock_search_client, mock_tqdm):
    """Teste de integração com múltiplos documentos."""
    # Setup
    search_config = {"searchservice": "test-service", "search_credential": Mock()}
    config = VectorizationConfig(index_name="test_index")
    embeddings_openai = Mock()

    # Setup mocks
    mock_span = Mock()
    mock_tracer.start_as_current_span.return_value.__enter__.return_value = mock_span

    mock_client_instance = Mock()
    mock_search_client.return_value = mock_client_instance

    # Mock tqdm to return the iterable as-is
    mock_tqdm.side_effect = lambda x: x

    # Mock search results with mixed scenarios
    mock_results = [
        {"id": "doc1", "trecho": "Texto 1", "trechoVector": []},  # Sem vetor
        {"id": "doc2", "trecho": "Texto 2", "trechoVector": [0.1]},  # Com vetor
        {"id": "doc3", "trecho": "Texto 3", "trechoVector": []},  # Sem vetor
    ]
    mock_client_instance.search.return_value = mock_results

    # Mock embeddings
    embeddings_openai.embed_query.side_effect = [[0.1, 0.2], [0.3, 0.4]]

    # Execute function
    results = list(
        create_sections_vector_generic(
            search_config=search_config, config=config, k=100, inicio=10, embeddings_openai=embeddings_openai
        )
    )

    # Assertions
    assert len(results) == 2  # Apenas doc1 e doc3 devem ter vetores criados
    assert results[0]["id"] == "doc1"
    assert results[0]["trechoVector"] == [0.1, 0.2]
    assert results[1]["id"] == "doc3"
    assert results[1]["trechoVector"] == [0.3, 0.4]

    # Verify search parameters
    mock_client_instance.search.assert_called_once_with(search_text="*", top=100, skip=10)

    # Verify embeddings was called twice (for doc1 and doc3)
    assert embeddings_openai.embed_query.call_count == 2
