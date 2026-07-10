"""Testes unitários simplificados para o módulo de criação genérica de índices."""

from unittest.mock import Mock

import pandas as pd
import pytest

from src.core.indice import CsvConfig, cria_indice_generico, read_csv_generic


class TestCsvConfig:
    """Testes para a classe CsvConfig."""

    def test_csv_config_default_values(self):
        """Testa se os valores padrão estão corretos."""
        config = CsvConfig()

        assert config.usecols is None
        assert config.chunksize == 1000
        assert config.dtypes is None
        assert config.delimiter == "|"

    def test_csv_config_custom_values(self):
        """Testa configuração com valores customizados."""
        config = CsvConfig(usecols=["col1", "col2"], chunksize=500, dtypes={"col1": "string", "col2": "int"}, delimiter=",")

        assert config.usecols == ["col1", "col2"]
        assert config.chunksize == 500
        assert config.dtypes == {"col1": "string", "col2": "int"}
        assert config.delimiter == ","


class TestCriaIndiceGenerico:
    """Testes funcionais básicos para a função cria_indice_generico."""

    def setup_method(self):
        """Configuração inicial para cada teste."""
        # Mock do ambiente
        self.ambiente = Mock()
        self.ambiente.searchservice = "test-search-service"
        self.ambiente.test_mode = False
        self.ambiente.url_jurisprudencia = "https://example.com/juris"

        # Mock das credenciais e cliente
        self.search_credential = Mock()
        self.index_client = Mock()

        # Mock das funções do índice
        self.create_index_func = Mock()
        self.populate_index_func = Mock()
        self.prepare_data_func = Mock()
        self.data_recovery_func = Mock()

        # Configuração básica do índice
        self.indice_config = {
            "index_name": "test_index",
            "span_name": "test_span",
            "create_index_func": self.create_index_func,
            "populate_index_func": self.populate_index_func,
            "prepare_data_func": self.prepare_data_func,
            "data_recovery_func": self.data_recovery_func,
            "url_attribute": "url_jurisprudencia",
            "log_prefix": "[TEST] ",
        }

    def test_cria_indice_generico_basic_functionality(self):
        """Testa funcionalidade básica sem patches complexos."""
        # Mock data recovery
        self.data_recovery_func.return_value = [["doc1"]]
        self.prepare_data_func.return_value = (["processed_doc1"], 1)

        # Execute function
        cria_indice_generico(self.ambiente, self.search_credential, self.index_client, self.indice_config)

        # Verify basic operations
        self.index_client.delete_index.assert_called_once_with("test_index")
        self.create_index_func.assert_called_once()
        self.data_recovery_func.assert_called_once_with("https://example.com/juris")
        self.prepare_data_func.assert_called_once()
        self.populate_index_func.assert_called_once()

    def test_cria_indice_generico_test_mode(self):
        """Testa modo de teste que limita processamento."""
        # Enable test mode
        self.ambiente.test_mode = True

        # Mock multiple chunks
        chunks = [["doc1"], ["doc2"], ["doc3"]]
        self.data_recovery_func.return_value = chunks
        self.prepare_data_func.side_effect = [
            (["processed_doc1"], 1),
            (["processed_doc2"], 2),
        ]

        # Execute function
        cria_indice_generico(self.ambiente, self.search_credential, self.index_client, self.indice_config)

        # Verify only 2 chunks were processed in test mode
        assert self.prepare_data_func.call_count == 2
        assert self.populate_index_func.call_count == 2

    def test_cria_indice_generico_empty_chunks(self):
        """Testa comportamento com dados vazios."""
        # Mock empty data
        self.data_recovery_func.return_value = []

        # Execute function
        cria_indice_generico(self.ambiente, self.search_credential, self.index_client, self.indice_config)

        # Verify index operations still occurred
        self.index_client.delete_index.assert_called_once()
        self.create_index_func.assert_called_once()
        # But no data processing
        self.prepare_data_func.assert_not_called()
        self.populate_index_func.assert_not_called()
