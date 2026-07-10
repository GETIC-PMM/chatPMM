import base64
import logging
from typing import Sequence

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    SpanExporter,
    SpanExportResult,
)
from traceloop.sdk import Traceloop

from src.conf.env import get_configs
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

configs = get_configs()
logger = logging.getLogger(__name__)

EXCLUDE_PROFILES = ["test", "aceite", "local"]


class GenAiModelFixExporter(SpanExporter):
    """
    Exporter wrapper que corrige os atributos gen_ai.request.model e
    gen_ai.response.model quando eles estão como 'unknown' antes de exportar.

    Usa o ls_model_name já presente nos atributos do Traceloop.
    """

    def __init__(self, wrapped_exporter: SpanExporter):
        self._wrapped_exporter = wrapped_exporter

    def _fix_span_attributes(self, span: ReadableSpan) -> ReadableSpan:
        """Cria uma cópia do span com atributos corrigidos se necessário."""
        if not span.attributes:
            return span

        gen_ai_model = span.attributes.get("gen_ai.request.model")
        if gen_ai_model != "unknown":
            return span

        ls_model_name = span.attributes.get(
            "traceloop.association.properties.ls_model_name"
        )
        if not ls_model_name:
            return span

        # Cria novo dict de atributos com valores corrigidos
        new_attributes = dict(span.attributes)
        new_attributes["gen_ai.request.model"] = ls_model_name
        new_attributes["gen_ai.response.model"] = ls_model_name

        # Cria nova instância de ReadableSpan com atributos corrigidos
        # Usamos tipos.MappingProxyType para manter imutabilidade
        from types import MappingProxyType

        # Acessa os atributos internos do span para criar cópia
        try:
            # Substitui o _attributes do span (hack, mas funciona)
            object.__setattr__(span, "_attributes", MappingProxyType(new_attributes))
        except Exception:
            pass

        return span

    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        """Corrige os spans e delega para o exporter original."""
        fixed_spans = []
        for span in spans:
            try:
                fixed_spans.append(self._fix_span_attributes(span))
            except Exception:
                fixed_spans.append(span)

        return self._wrapped_exporter.export(fixed_spans)

    def shutdown(self) -> None:
        """Delegate shutdown."""
        self._wrapped_exporter.shutdown()

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        """Delegate force_flush."""
        return self._wrapped_exporter.force_flush(timeout_millis)


def ativar_tracing():
    """
    Inicializa o sistema de tracing com Langfuse via OpenTelemetry.
    Configura o TracerProvider e Traceloop para enviar traces ao Langfuse.
    """

    if configs.PROFILE not in EXCLUDE_PROFILES:
        try:
            # Codifica credenciais para autenticação Basic no OTLP
            langfuse_auth = base64.b64encode(
                f"{configs.LANGFUSE_PUBLIC_KEY}:{configs.LANGFUSE_SECRET_KEY}".encode()
            ).decode()

            otel_endpoint = configs.LANGFUSE_HOST + "/api/public/otel/v1/traces"

            # Reaproveita o TracerProvider já instalado pela autoinstrumentação.
            provider = trace.get_tracer_provider()

            # Fallback para execução sem agent (ex.: PROFILE=dev e sem injeção do OTel
            # Agent):  get_tracer_provider() devolve um ProxyTracerProvider no-op, que
            # não tem add_span_processor. Nesse caso criamos um SDK provider do zero.
            if not hasattr(provider, "add_span_processor"):
                provider = TracerProvider()
                trace.set_tracer_provider(provider)

            base_exporter = OTLPSpanExporter(
                endpoint=otel_endpoint,
                headers={"Authorization": f"Basic {langfuse_auth}"},
            )
            exporter = GenAiModelFixExporter(base_exporter)
            span_processor = BatchSpanProcessor(
                exporter,
                max_queue_size=100_000,
                schedule_delay_millis=10_000,
                max_export_batch_size=8192,
            )

            Traceloop.init(
                disable_batch=False,
                processor=span_processor,
            )

            logger.info(
                Bcolors.string_bold_orange(
                    f"[LANGFUSE] Tracing ativado -> {configs.LANGFUSE_HOST}"
                )
            )

        except Exception as e:
            logger.error(f"[LANGFUSE] Erro ao inicializar tracing: {e}", exc_info=True)
    else:
        logger.info(f"[LANGFUSE] Tracing desabilitado para perfil '{configs.PROFILE}'")

        print("\n" + Bcolors.string_bold_orange("=" * 80))
        print(
            Bcolors.string_bold_orange(
                f"⏭️  [LANGFUSE] TRACING DESABILITADO (perfil: {configs.PROFILE})"
            )
        )
        print(Bcolors.string_bold_orange("=" * 80) + "\n")
