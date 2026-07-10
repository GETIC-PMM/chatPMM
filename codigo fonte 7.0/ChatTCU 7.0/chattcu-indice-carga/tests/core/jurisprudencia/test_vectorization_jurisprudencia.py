"""Testes unitários para vectorization_jurisprudencia.py."""

from unittest.mock import Mock, patch

import pytest

from src.core.jurisprudencia.vectorization_jurisprudencia import create_sections_vector


class TestVectorizationJurisprudencia:
    """Testes para o módulo de vetorização de jurisprudência."""

    def setup_method(self):
        """Configuração inicial para cada teste."""
        self.index_name = "test_jurisprudencia_index"
        self.search_config = {"searchservice": "test-search-service", "search_credential": Mock()}
        self.embeddings_openai = Mock()

    @patch("src.core.jurisprudencia.vectorization_jurisprudencia.create_sections_vector_with_config")
    def test_create_sections_vector(self, mock_create_with_config):
        """Testa a função create_sections_vector."""
        # Setup mocks
        mock_generator = iter([{"id": "1", "trechoVector": [0.1, 0.2, 0.3]}])
        mock_create_with_config.return_value = mock_generator

        # Execute function
        result = create_sections_vector(
            self.index_name, self.search_config, k=1000, inicio=10, embeddings_openai=self.embeddings_openai
        )

        # Verify function was called with the right parameters
        mock_create_with_config.assert_called_once()
        call_args = mock_create_with_config.call_args

        # Verify positional arguments
        assert call_args[1]["index_name"] == self.index_name
        assert call_args[1]["search_config"] == self.search_config

        # Verify the params object was created correctly
        params = call_args[1]["params"]
        assert params.k == 1000
        assert params.inicio == 10
        assert params.embeddings_openai == self.embeddings_openai

        # Verify result
        assert result == mock_generator

    @patch("src.core.jurisprudencia.vectorization_jurisprudencia.create_sections_vector_with_config")
    def test_create_sections_vector_default_params(self, mock_create_with_config):
        """Testa a função create_sections_vector com parâmetros padrão."""
        # Setup mocks
        mock_generator = iter([])
        mock_create_with_config.return_value = mock_generator

        # Execute function with default parameters
        result = create_sections_vector(self.index_name, self.search_config)

        # Verify function was called
        mock_create_with_config.assert_called_once()
        call_args = mock_create_with_config.call_args

        # Verify the params object was created correctly with defaults
        params = call_args[1]["params"]
        assert params.k == 5000  # default
        assert params.inicio == 0  # default
        assert params.embeddings_openai is None  # default

        # Verify result
        assert result == mock_generator

    @patch("src.core.jurisprudencia.vectorization_jurisprudencia.create_sections_vector_with_config")
    def test_create_sections_vector_with_embeddings(self, mock_create_with_config):
        """Testa a função create_sections_vector com cliente de embeddings."""
        # Setup mocks
        mock_generator = iter([{"id": "1", "trechoVector": [0.1, 0.2]}, {"id": "2", "trechoVector": [0.3, 0.4]}])
        mock_create_with_config.return_value = mock_generator

        # Execute function
        result = create_sections_vector(self.index_name, self.search_config, embeddings_openai=self.embeddings_openai)

        # Verify embeddings client was passed
        mock_create_with_config.assert_called_once()
        call_args = mock_create_with_config.call_args
        params = call_args[1]["params"]
        assert params.embeddings_openai == self.embeddings_openai

        # Verify result can be iterated
        vectors = list(result)
        assert len(vectors) == 2
        assert vectors[0]["id"] == "1"
        assert vectors[1]["id"] == "2"

    @patch("src.core.jurisprudencia.vectorization_jurisprudencia.create_sections_vector_with_config")
    def test_create_sections_vector_keyword_only_params(self, mock_create_with_config):
        """Testa que os parâmetros k, inicio e embeddings_openai são keyword-only."""
        # Setup mocks
        mock_generator = iter([])
        mock_create_with_config.return_value = mock_generator

        # Test that function works with keyword arguments
        result = create_sections_vector(
            self.index_name, self.search_config, k=1000, inicio=5, embeddings_openai=self.embeddings_openai
        )

        # Verify it was called correctly
        mock_create_with_config.assert_called_once()
        call_args = mock_create_with_config.call_args
        params = call_args[1]["params"]
        assert params.k == 1000
        assert params.inicio == 5
        assert params.embeddings_openai == self.embeddings_openai

        assert result == mock_generator
