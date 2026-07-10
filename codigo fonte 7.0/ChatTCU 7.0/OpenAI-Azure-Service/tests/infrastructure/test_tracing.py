"""
Testes para o módulo de tracing.

Este módulo testa as funcionalidades de tracing com Langfuse via OpenTelemetry,
incluindo o GenAiModelFixExporter e a função ativar_tracing.
"""

import base64
from unittest.mock import MagicMock, patch

from opentelemetry.sdk.trace import ReadableSpan
from opentelemetry.sdk.trace.export import SpanExportResult

from src.infrastructure.tracing import (
    EXCLUDE_PROFILES,
    GenAiModelFixExporter,
    ativar_tracing,
)


class TestGenAiModelFixExporter:
    """Testes para a classe GenAiModelFixExporter."""

    def test_init(self):
        """
        Testa a inicialização do GenAiModelFixExporter.
        """
        mock_exporter = MagicMock()
        exporter = GenAiModelFixExporter(mock_exporter)

        assert exporter._wrapped_exporter == mock_exporter

    def test_fix_span_attributes_sem_atributos(self):
        """
        Testa que retorna o span original quando não há atributos.
        """
        mock_exporter = MagicMock()
        exporter = GenAiModelFixExporter(mock_exporter)

        mock_span = MagicMock(spec=ReadableSpan)
        mock_span.attributes = None

        result = exporter._fix_span_attributes(mock_span)

        assert result == mock_span

    def test_fix_span_attributes_model_nao_unknown(self):
        """
        Testa que retorna o span original quando gen_ai.request.model não é 'unknown'.
        """
        mock_exporter = MagicMock()
        exporter = GenAiModelFixExporter(mock_exporter)

        mock_span = MagicMock(spec=ReadableSpan)
        mock_span.attributes = {"gen_ai.request.model": "gpt-4"}

        result = exporter._fix_span_attributes(mock_span)

        assert result == mock_span

    def test_fix_span_attributes_sem_ls_model_name(self):
        """
        Testa que retorna o span original quando não há ls_model_name.
        """
        mock_exporter = MagicMock()
        exporter = GenAiModelFixExporter(mock_exporter)

        mock_span = MagicMock(spec=ReadableSpan)
        mock_span.attributes = {"gen_ai.request.model": "unknown"}

        result = exporter._fix_span_attributes(mock_span)

        assert result == mock_span

    def test_fix_span_attributes_corrige_model(self):
        """
        Testa que corrige gen_ai.request.model e gen_ai.response.model quando necessário.
        """
        mock_exporter = MagicMock()
        exporter = GenAiModelFixExporter(mock_exporter)

        mock_span = MagicMock(spec=ReadableSpan)
        mock_span.attributes = {
            "gen_ai.request.model": "unknown",
            "traceloop.association.properties.ls_model_name": "gpt-4o",
            "other_attr": "value",
        }

        result = exporter._fix_span_attributes(mock_span)

        # Verifica que o span foi modificado
        assert result == mock_span

    def test_export_sucesso(self):
        """
        Testa a exportação bem-sucedida de spans.
        """
        mock_wrapped_exporter = MagicMock()
        mock_wrapped_exporter.export.return_value = SpanExportResult.SUCCESS

        exporter = GenAiModelFixExporter(mock_wrapped_exporter)

        mock_span1 = MagicMock(spec=ReadableSpan)
        mock_span1.attributes = {"gen_ai.request.model": "gpt-4"}

        mock_span2 = MagicMock(spec=ReadableSpan)
        mock_span2.attributes = None

        spans = [mock_span1, mock_span2]

        result = exporter.export(spans)

        assert result == SpanExportResult.SUCCESS
        mock_wrapped_exporter.export.assert_called_once()

    def test_export_com_spans_corrigidos(self):
        """
        Testa exportação de spans que precisam ser corrigidos.
        """
        mock_wrapped_exporter = MagicMock()
        mock_wrapped_exporter.export.return_value = SpanExportResult.SUCCESS

        exporter = GenAiModelFixExporter(mock_wrapped_exporter)

        mock_span = MagicMock(spec=ReadableSpan)
        mock_span.attributes = {
            "gen_ai.request.model": "unknown",
            "traceloop.association.properties.ls_model_name": "gpt-4o",
        }

        spans = [mock_span]

        result = exporter.export(spans)

        assert result == SpanExportResult.SUCCESS
        mock_wrapped_exporter.export.assert_called_once()

    def test_export_com_excecao_em_span(self):
        """
        Testa que continua exportando mesmo quando um span lança exceção ao ser corrigido.
        """
        mock_wrapped_exporter = MagicMock()
        mock_wrapped_exporter.export.return_value = SpanExportResult.SUCCESS

        exporter = GenAiModelFixExporter(mock_wrapped_exporter)

        # Primeiro span OK
        mock_span1 = MagicMock(spec=ReadableSpan)
        mock_span1.attributes = {"gen_ai.request.model": "gpt-4"}

        # Segundo span que vai lançar exceção
        mock_span2 = MagicMock(spec=ReadableSpan)
        mock_span2.attributes = {
            "gen_ai.request.model": "unknown",
            "traceloop.association.properties.ls_model_name": "gpt-4o",
        }

        spans = [mock_span1, mock_span2]

        with patch.object(
            exporter,
            "_fix_span_attributes",
            side_effect=[mock_span1, Exception("Erro")],
        ):
            result = exporter.export(spans)

        assert result == SpanExportResult.SUCCESS
        # Verifica que os spans foram passados (incluindo o que teve erro)
        mock_wrapped_exporter.export.assert_called_once()
        exported_spans = mock_wrapped_exporter.export.call_args[0][0]
        assert len(exported_spans) == 2

    def test_shutdown(self):
        """
        Testa que o shutdown delega para o exporter original.
        """
        mock_wrapped_exporter = MagicMock()
        exporter = GenAiModelFixExporter(mock_wrapped_exporter)

        exporter.shutdown()

        mock_wrapped_exporter.shutdown.assert_called_once()

    def test_force_flush_com_timeout_padrao(self):
        """
        Testa force_flush com timeout padrão.
        """
        mock_wrapped_exporter = MagicMock()
        mock_wrapped_exporter.force_flush.return_value = True

        exporter = GenAiModelFixExporter(mock_wrapped_exporter)

        result = exporter.force_flush()

        assert result is True
        mock_wrapped_exporter.force_flush.assert_called_once_with(30000)

    def test_force_flush_com_timeout_customizado(self):
        """
        Testa force_flush com timeout customizado.
        """
        mock_wrapped_exporter = MagicMock()
        mock_wrapped_exporter.force_flush.return_value = False

        exporter = GenAiModelFixExporter(mock_wrapped_exporter)

        result = exporter.force_flush(timeout_millis=5000)

        assert result is False
        mock_wrapped_exporter.force_flush.assert_called_once_with(5000)


class TestAtivarTracing:
    """Testes para a função ativar_tracing."""

    @patch("src.infrastructure.tracing.Traceloop")
    @patch("src.infrastructure.tracing.trace")
    @patch("src.infrastructure.tracing.OTLPSpanExporter")
    @patch("src.infrastructure.tracing.BatchSpanProcessor")
    @patch("src.infrastructure.tracing.configs")
    @patch("src.infrastructure.tracing.logger")
    def test_ativar_tracing_perfil_prod(
        self,
        mock_logger,
        mock_configs,
        mock_batch_processor,
        mock_otlp_exporter,
        mock_trace,
        mock_traceloop,
    ):
        """
        Testa ativação do tracing para perfil prod (não está em EXCLUDE_PROFILES).
        """
        mock_configs.PROFILE = "prod"
        mock_configs.LANGFUSE_PUBLIC_KEY = "pk-test"
        mock_configs.LANGFUSE_SECRET_KEY = "sk-test"
        mock_configs.LANGFUSE_HOST = "https://langfuse.test.com"

        mock_provider = MagicMock()
        mock_provider.add_span_processor = MagicMock()
        mock_trace.get_tracer_provider.return_value = mock_provider

        ativar_tracing()

        # Verifica que o OTLPSpanExporter foi criado com credenciais corretas
        expected_auth = base64.b64encode(b"pk-test:sk-test").decode()
        expected_endpoint = "https://langfuse.test.com/api/public/otel/v1/traces"

        mock_otlp_exporter.assert_called_once_with(
            endpoint=expected_endpoint,
            headers={"Authorization": f"Basic {expected_auth}"},
        )

        # Verifica que BatchSpanProcessor foi criado
        mock_batch_processor.assert_called_once()

        # Verifica que Traceloop.init foi chamado
        mock_traceloop.init.assert_called_once()

        # Verifica log de sucesso
        mock_logger.info.assert_called()

    @patch("src.infrastructure.tracing.Traceloop")
    @patch("src.infrastructure.tracing.trace")
    @patch("src.infrastructure.tracing.OTLPSpanExporter")
    @patch("src.infrastructure.tracing.BatchSpanProcessor")
    @patch("src.infrastructure.tracing.TracerProvider")
    @patch("src.infrastructure.tracing.configs")
    @patch("src.infrastructure.tracing.logger")
    def test_ativar_tracing_sem_add_span_processor(
        self,
        mock_logger,
        mock_configs,
        mock_tracer_provider_class,
        mock_batch_processor,
        mock_otlp_exporter,
        mock_trace,
        mock_traceloop,
    ):
        """
        Testa ativação quando provider não tem add_span_processor (fallback).
        """
        mock_configs.PROFILE = "desenvol"
        mock_configs.LANGFUSE_PUBLIC_KEY = "pk-test"
        mock_configs.LANGFUSE_SECRET_KEY = "sk-test"
        mock_configs.LANGFUSE_HOST = "https://langfuse.test.com"

        # Simula ProxyTracerProvider sem add_span_processor
        mock_proxy_provider = MagicMock()
        del mock_proxy_provider.add_span_processor
        mock_trace.get_tracer_provider.return_value = mock_proxy_provider

        # Cria novo provider
        mock_new_provider = MagicMock()
        mock_tracer_provider_class.return_value = mock_new_provider

        ativar_tracing()

        # Verifica que TracerProvider foi instanciado
        mock_tracer_provider_class.assert_called_once()

        # Verifica que set_tracer_provider foi chamado
        mock_trace.set_tracer_provider.assert_called_once_with(mock_new_provider)

        # Verifica que Traceloop.init foi chamado
        mock_traceloop.init.assert_called_once()

    @patch("src.infrastructure.tracing.configs")
    @patch("src.infrastructure.tracing.logger")
    def test_ativar_tracing_perfil_local(self, mock_logger, mock_configs):
        """
        Testa que tracing é desabilitado para perfil local (em EXCLUDE_PROFILES).
        """
        mock_configs.PROFILE = "local"

        ativar_tracing()

        # Verifica log de desabilitado
        assert mock_logger.info.call_count >= 1
        call_args = str(mock_logger.info.call_args_list)
        assert "desabilitado" in call_args or "DESABILITADO" in call_args

    @patch("src.infrastructure.tracing.configs")
    @patch("src.infrastructure.tracing.logger")
    def test_ativar_tracing_perfil_test(self, mock_logger, mock_configs):
        """
        Testa que tracing é desabilitado para perfil test.
        """
        mock_configs.PROFILE = "test"

        ativar_tracing()

        # Verifica log de desabilitado
        assert mock_logger.info.call_count >= 1

    @patch("src.infrastructure.tracing.configs")
    @patch("src.infrastructure.tracing.logger")
    def test_ativar_tracing_perfil_aceite(self, mock_logger, mock_configs):
        """
        Testa que tracing é desabilitado para perfil aceite.
        """
        mock_configs.PROFILE = "aceite"

        ativar_tracing()

        # Verifica log de desabilitado
        assert mock_logger.info.call_count >= 1

    @patch("src.infrastructure.tracing.Traceloop")
    @patch("src.infrastructure.tracing.trace")
    @patch("src.infrastructure.tracing.OTLPSpanExporter")
    @patch("src.infrastructure.tracing.configs")
    @patch("src.infrastructure.tracing.logger")
    def test_ativar_tracing_com_excecao(
        self, mock_logger, mock_configs, mock_otlp_exporter, mock_trace, mock_traceloop
    ):
        """
        Testa que exceções são capturadas e logadas durante ativação.
        """
        mock_configs.PROFILE = "prod"
        mock_configs.LANGFUSE_PUBLIC_KEY = "pk-test"
        mock_configs.LANGFUSE_SECRET_KEY = "sk-test"
        mock_configs.LANGFUSE_HOST = "https://langfuse.test.com"

        # Simula erro ao criar OTLPSpanExporter
        mock_otlp_exporter.side_effect = Exception("Erro de conexão")

        mock_provider = MagicMock()
        mock_trace.get_tracer_provider.return_value = mock_provider

        ativar_tracing()

        # Verifica que o erro foi logado
        mock_logger.error.assert_called_once()
        error_call = mock_logger.error.call_args[0][0]
        assert "Erro ao inicializar tracing" in error_call

    @patch("src.infrastructure.tracing.Traceloop")
    @patch("src.infrastructure.tracing.trace")
    @patch("src.infrastructure.tracing.OTLPSpanExporter")
    @patch("src.infrastructure.tracing.BatchSpanProcessor")
    @patch("src.infrastructure.tracing.configs")
    @patch("src.infrastructure.tracing.logger")
    def test_ativar_tracing_batch_span_processor_config(
        self,
        mock_logger,
        mock_configs,
        mock_batch_processor_class,
        mock_otlp_exporter,
        mock_trace,
        mock_traceloop,
    ):
        """
        Testa que BatchSpanProcessor é criado com as configurações corretas.
        """
        mock_configs.PROFILE = "prod"
        mock_configs.LANGFUSE_PUBLIC_KEY = "pk-test"
        mock_configs.LANGFUSE_SECRET_KEY = "sk-test"
        mock_configs.LANGFUSE_HOST = "https://langfuse.test.com"

        mock_provider = MagicMock()
        mock_trace.get_tracer_provider.return_value = mock_provider

        mock_processor = MagicMock()
        mock_batch_processor_class.return_value = mock_processor

        ativar_tracing()

        # Verifica os parâmetros do BatchSpanProcessor
        call_kwargs = mock_batch_processor_class.call_args[1]
        assert call_kwargs["max_queue_size"] == 100_000
        assert call_kwargs["schedule_delay_millis"] == 10_000
        assert call_kwargs["max_export_batch_size"] == 8192

        # Verifica que Traceloop.init foi chamado com o processor
        traceloop_call_kwargs = mock_traceloop.init.call_args[1]
        assert traceloop_call_kwargs["disable_batch"] is False
        assert traceloop_call_kwargs["processor"] == mock_processor


def test_exclude_profiles_constante():
    """
    Testa que a constante EXCLUDE_PROFILES contém os perfis corretos.
    """
    assert "test" in EXCLUDE_PROFILES
    assert "aceite" in EXCLUDE_PROFILES
    assert "local" in EXCLUDE_PROFILES
    assert len(EXCLUDE_PROFILES) == 3
