import asyncio
import logging
import uuid
from functools import wraps
from typing import Any, Callable

from fastapi import Request
from opentelemetry import trace

from src.conf.env import get_configs

configs = get_configs()
logger = logging.getLogger(__name__)


def langfuse() -> Callable:
    """
    Decorator para integrar com LangFuse, adicionando atributos de sessão e \
        usuário aos spans do OpenTelemetry.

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
        def _is_chattcu_origin(azp) -> bool:
            return azp in configs.AUTHORIZATED_FRONTENDS.get_list

        def _dicover_chattcu_frontend_origin(azp) -> str:
            if str(configs.AUTHORIZATED_FRONTENDS.CHATTCU_BROWSER) == azp:
                return "CHATTCU_BROWSER"

            if str(configs.AUTHORIZATED_FRONTENDS.CHATTCU_BROWSER_DEV) == azp:
                return "CHATTCU_BROWSER_DEV"

            if str(configs.AUTHORIZATED_FRONTENDS.MS_TEAMSAPP_WEB) == azp:
                return "MS_TEAMSAPP_WEB"

            if str(configs.AUTHORIZATED_FRONTENDS.MS_TEAMSAPP_MOBILE_DESK) == azp:
                return "MS_TEAMSAPP_MOBILE_DESK"

            return "DESCONHECIDO"

        def __config_span(span, request: Request):
            try:
                chattcu = False
                frontend = ""

                user_id = (
                    request.state.decoded_token.login
                    if hasattr(request.state.decoded_token, "login")
                    else "desconhecido"
                )
                azp = (
                    request.state.decoded_token.azp
                    if hasattr(request.state.decoded_token, "azp")
                    else None
                )

                if azp and _is_chattcu_origin(azp):
                    chattcu = True
                    frontend = _dicover_chattcu_frontend_origin(azp)

                session_id = str(uuid.uuid4())

                span.set_attribute("langfuse.user.id", user_id)

                if chattcu:
                    session_full_id = f"{frontend}-{session_id}"
                    span.set_attribute("langfuse.session.id", session_full_id)
                elif azp is not None:
                    session_full_id = f"origem-{azp}"
                    span.set_attribute("langfuse.session.id", session_full_id)
                else:
                    span.set_attribute("langfuse.session.id", "desconhecido")

            except Exception as e:
                logger.error(f"[LANGFUSE] Erro ao configurar span: {e}", exc_info=True)

        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            request_obj = None
            for arg in args:
                if isinstance(arg, Request):
                    request_obj = arg
                    break

            if not request_obj and "request" in kwargs:
                request_obj = kwargs["request"]

            if request_obj:
                __config_span(trace.get_current_span(), request_obj)

            result: Any = await func(*args, **kwargs)
            return result

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            request_obj = None
            for arg in args:
                if isinstance(arg, Request):
                    request_obj = arg
                    break

            if not request_obj and "request" in kwargs:
                request_obj = kwargs["request"]

            if request_obj:
                __config_span(trace.get_current_span(), request_obj)

            result: Any = func(*args, **kwargs)
            return result

        if asyncio.iscoroutinefunction(func):
            return async_wrapper

        return sync_wrapper

    return tracing
