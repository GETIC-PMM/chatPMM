import base64
import os

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from traceloop.sdk import Traceloop

from src.conf.env import get_configs

configs = get_configs()

EXCLUDE_PROFILES = ["test", "aceite", "local"]


def ativar_tracing():
    if configs.PROFILE not in EXCLUDE_PROFILES:
        os.environ["LANGFUSE_PUBLIC_KEY"] = configs.LANGFUSE_PUBLIC_KEY
        os.environ["LANGFUSE_SECRET_KEY"] = configs.LANGFUSE_SECRET_KEY
        os.environ["LANGFUSE_HOST"] = configs.LANGFUSE_HOST

        LANGFUSE_AUTH = base64.b64encode(
            f"{os.environ.get('LANGFUSE_PUBLIC_KEY')}:{os.environ.get('LANGFUSE_SECRET_KEY')}".encode()
        ).decode()
        os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"] = (
            os.environ.get("LANGFUSE_HOST") + "/api/public/otel"
        )
        os.environ["OTEL_EXPORTER_OTLP_HEADERS"] = (
            f"Authorization=Basic {LANGFUSE_AUTH}"
        )
        trace_provider = TracerProvider()
        exporter = OTLPSpanExporter()
        span_processor = BatchSpanProcessor(
            exporter,
            max_queue_size=100_000,
            schedule_delay_millis=10_000,
            max_export_batch_size=8192,
        )
        trace_provider.add_span_processor(span_processor)
        trace.set_tracer_provider(trace_provider)
        tracer = trace.get_tracer(__name__)

        Traceloop.init(
            disable_batch=False,
            api_endpoint=os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT"),
            headers=os.environ.get(f"Authorization=Basic {LANGFUSE_AUTH}"),
            processor=span_processor,
        )
