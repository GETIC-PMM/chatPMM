import asyncio
import functools
import logging
import traceback
from concurrent.futures import CancelledError
from typing import Callable

from fastapi import status
from fastapi.responses import JSONResponse

from src.exceptions import BusinessException, QuotaException

logger = logging.getLogger(__name__)

_DEFAULT_HANDLERS: dict[type, tuple[int, str, str]] = {
    asyncio.TimeoutError: (
        status.HTTP_408_REQUEST_TIMEOUT,
        "Estamos enfrentando temporariamente problema de conexão com o modelo selecionado. "
        "Estamos trabalhando para restabelecer o serviço.",
        "error",
    ),
    CancelledError: (
        status.HTTP_408_REQUEST_TIMEOUT,
        "Cancelamento da atual chamada efetuada pelo por evento! {exc}",
        "warning",
    ),
    BusinessException: (
        status.HTTP_400_BAD_REQUEST,
        "Erro negocial: {exc}",
        "error",
    ),
    QuotaException: (
        status.HTTP_429_TOO_MANY_REQUESTS,
        "Erro de quota: {exc}",
        "error",
    ),
}

_DEFAULT_FALLBACK = (500, "Erro interno: {exc}", "error")


def _build_response(exc: Exception, exception_map: dict) -> JSONResponse:
    status_code, msg_template, log_level = exception_map.get(
        type(exc), _DEFAULT_FALLBACK
    )
    mensagem = (
        msg_template.format(exc=str(exc)) if "{exc}" in msg_template else msg_template
    )

    getattr(logger, log_level)(mensagem)
    return JSONResponse(
        content={"status": status_code, "mensagem": mensagem},
        status_code=status_code,
    )


def handle_exceptions_json(
    extra_handlers: dict[type, tuple[int, str, str]] | None = None,
) -> Callable:
    """
    Decorador que captura exceções conhecidas e retorna JSONResponse padronizado.

    Sempre usar depois do @app.post/get/... para garantir que as exceções sejam capturadas e tratadas corretamente.

    Foi feito dessa forma com decoração pois adicionar o tratamento no handle global pode colidir com o intercambiamento
    dinâmico entre JSON e EventStream, onde o tratamento de exceção é diferente,
    e pode gerar confusão ou erros caso o tratamento.

    Uso:
        @handle_exceptions_json()
        async def meu_endpoint(request):
            ...

        Com handlers customizados adicionais:
        @handle_exceptions_json(extra_handlers={
            ValueError: (400, "Valor inválido: {exc}", "warning"),
        })
        async def outro_endpoint(request):
            ...

    Exceções tratadas por padrão:
        - asyncio.TimeoutError  -> 408
        - CancelledError        -> 408
        - BusinessException     -> 400
        - QuotaException        -> 429
        - Exception (genérica)  -> 500
    """
    exception_map = {**_DEFAULT_HANDLERS}
    if extra_handlers:
        exception_map.update(extra_handlers)

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except tuple(exception_map.keys()) as e:
                return _build_response(e, exception_map)
            except Exception as e:
                traceback.print_exc()
                return _build_response(e, exception_map)

        return wrapper

    return decorator
