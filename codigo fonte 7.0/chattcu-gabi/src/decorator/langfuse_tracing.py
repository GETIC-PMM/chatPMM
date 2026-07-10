import asyncio
import uuid
from functools import wraps
from typing import Any, Callable

from fastapi import Request
from opentelemetry import trace

from src.conf.env import get_configs
from src.infrastructure.env import VERBOSE
from src.util.util import Bcolors

configs = get_configs()


def langfuse() -> Callable:
    """
    Decorator para integrar com LangFuse, adicionando atributos de sessão \
        e usuário aos spans do OpenTelemetry.
    Obs: Este decorador é baseado no mesmo decorador existente no backend do ChatTCU.

    Usage:
        @langfuse()
        async def my_function(request: Request):
            ...
        or
        @langfuse()
        def my_function(request: Request):
            ...
    Returns:
        Callable: A função decorada com integração LangFuse.

    """

    def tracing(func: Callable) -> Callable:
        def _debug(message: str, color: Callable = Bcolors.print_bold_blue) -> None:
            if VERBOSE:
                color(message)

        def __config_span(span, request: Request):
            frontend = "PROCESSADOR_MIDIA_GABI"

            _debug("Iniciando LangFuse Decorator...")
            _debug("Extraindo ID da sessão...")

            session_id = str(uuid.uuid4())

            _debug(
                f"ID da sessão extraído: {frontend}-{session_id}",
                Bcolors.print_bold_green,
            )

            span.set_attribute("langfuse.session.id", f"{frontend}-{session_id}")
            span.set_attribute("langfuse.user.id", request.state.decoded_token.login)

        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            request_obj = None
            for arg in args:
                if isinstance(arg, Request):
                    request_obj = arg
                    break

            # Se não encontrou nos posicionais, procura nos nomeados
            if not request_obj and "request" in kwargs:
                request_obj = kwargs["request"]

            with trace.get_current_span() as span:
                __config_span(span, request_obj)

            result: Any = await func(*args, **kwargs)
            return result

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            request_obj = None
            for arg in args:
                if isinstance(arg, Request):
                    request_obj = arg
                    break

            # Se não encontrou nos posicionais, procura nos nomeados
            if not request_obj and "request" in kwargs:
                request_obj = kwargs["request"]

            with trace.get_current_span() as span:
                __config_span(span, request_obj)

            result: Any = func(*args, **kwargs)
            return result

        # Verifica se a função é assíncrona
        if asyncio.iscoroutinefunction(func):
            return async_wrapper

        return sync_wrapper

    return tracing
