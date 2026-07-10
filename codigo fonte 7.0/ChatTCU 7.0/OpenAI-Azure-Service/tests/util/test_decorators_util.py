import time
from unittest import TestCase
from unittest.mock import patch

from src.util.decorators_utils import tempo_processamento


class TestTempoExecucao(TestCase):
    @patch("src.util.decorators_utils.logger")
    def logs_execution_time(self, mock_logger):
        @tempo_processamento
        def sample_function():
            time.sleep(0.1)
            return "done"

        result = sample_function()

        self.assertEqual(result, "done")
        mock_logger.info.assert_called_once()
        log_message = mock_logger.info.call_args[0][0]
        self.assertIn("Função 'sample_function' executada em", log_message)

    @patch("src.util.decorators_utils.logger")
    def handles_exceptions_gracefully(self, mock_logger):
        @tempo_processamento
        def failing_function():
            raise ValueError("Test exception")

        with self.assertRaises(ValueError):
            failing_function()

        mock_logger.info.assert_called_once()
        log_message = mock_logger.info.call_args[0][0]
        self.assertIn("Função 'failing_function' executada em", log_message)

    @patch("src.util.decorators_utils.logger")
    def works_with_functions_with_arguments(self, mock_logger):
        @tempo_processamento
        def add(a, b):
            return a + b

        result = add(3, 5)

        self.assertEqual(result, 8)
        mock_logger.info.assert_called_once()
        log_message = mock_logger.info.call_args[0][0]
        self.assertIn("Função 'add' executada em", log_message)
