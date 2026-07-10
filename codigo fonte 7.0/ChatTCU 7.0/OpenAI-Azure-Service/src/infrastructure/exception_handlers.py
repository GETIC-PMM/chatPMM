import asyncio
import logging
import traceback
from concurrent.futures import CancelledError

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from src.exceptions import (
    BusinessException,
    ElasticException,
    MongoException,
    QuotaException,
    ServiceException,
    TaskCanceladaPorUsuarioException,
)
from src.exceptions.clima_exception import ClimaException
from src.exceptions.tic_exception import TicException

logger = logging.getLogger(__name__)


def _json_error(status_code: int, mensagem: str) -> JSONResponse:
    return JSONResponse(
        content={"status": status_code, "mensagem": mensagem},
        status_code=status_code,
    )


def registrar_exception_handlers(app: FastAPI) -> None:
    """Registra handlers globais de exceção na aplicação FastAPI.
    Possibilita que os controlladores não tenha mais que se preocupar com tratamento de exceções,
    deixando isso centralizado e padronizado.

    Basta adicionar novas exceções aqui para que sejam tratadas globalmente, sem necessidade de alterar os controladores.

    Unica exceção é para o Tratamento via SSE, onde se faz necessário uma abordagem mais elaborada para o tratamento.
    """

    @app.exception_handler(asyncio.TimeoutError)
    async def timeout_handler(request: Request, exc: asyncio.TimeoutError):
        logger.error(f"Erro processando a TimeoutError: {exc}, url: {request.url}")
        return _json_error(
            status.HTTP_408_REQUEST_TIMEOUT,
            "Estamos enfrentando temporariamente problema de conexão com o modelo selecionado. "
            "Estamos trabalhando para restabelecer o serviço.",
        )

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError):
        logger.error(f"Erro de valor: {exc}, url: {request.url}")
        return _json_error(
            status.HTTP_400_BAD_REQUEST,
            f"Erro de valor: {exc}",
        )

    @app.exception_handler(CancelledError)
    async def cancelled_handler(request: Request, exc: CancelledError):
        logger.warning(
            f"Cancelamento da atual chamada efetuada por evento: {exc}, url: {request.url}"
        )
        return _json_error(
            status.HTTP_408_REQUEST_TIMEOUT,
            f"Cancelamento da atual chamada efetuada por evento: {exc}",
        )

    @app.exception_handler(TaskCanceladaPorUsuarioException)
    async def task_cancelada_handler(
        request: Request, exc: TaskCanceladaPorUsuarioException
    ):
        logger.warning(f"Tarefa cancelada pelo usuário: {exc}, url: {request.url}")
        return _json_error(
            status.HTTP_412_PRECONDITION_FAILED,
            f"Operação cancelada pelo usuário: {exc}",
        )

    @app.exception_handler(BusinessException)
    async def business_handler(request: Request, exc: BusinessException):
        logger.error(f"Erro negocial: {exc}, url: {request.url}")
        return _json_error(
            exc.code,
            f"Erro: {exc}",
        )

    @app.exception_handler(QuotaException)
    async def quota_handler(request: Request, exc: QuotaException):
        logger.error(f"Erro de quota: {exc}, url: {request.url}")
        return _json_error(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"Erro de quota: {exc}",
        )

    @app.exception_handler(ServiceException)
    async def service_handler(request: Request, exc: ServiceException):
        logger.error(f"Erro de serviço: {exc}, url: {request.url}")
        return _json_error(
            status.HTTP_502_BAD_GATEWAY,
            f"Erro de serviço externo: {exc}",
        )

    @app.exception_handler(MongoException)
    async def mongo_handler(request: Request, exc: MongoException):
        logger.error(f"Erro de banco de dados: {exc}, url: {request.url}")
        return _json_error(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Erro temporário de banco de dados. Tente novamente em alguns instantes.",
        )

    @app.exception_handler(ElasticException)
    async def elastic_handler(request: Request, exc: ElasticException):
        logger.error(f"Erro no Elasticsearch: {exc}, url: {request.url}")
        return _json_error(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Erro temporário no serviço de busca. Tente novamente em alguns instantes.",
        )

    @app.exception_handler(ClimaException)
    async def clima_handler(request: Request, exc: ClimaException):
        logger.error(f"Erro no agente CLIMA: {exc}, url: {request.url}")
        return _json_error(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            f"Erro no agente CLIMA: {exc}",
        )

    @app.exception_handler(TicException)
    async def tic_handler(request: Request, exc: TicException):
        logger.error(f"Erro no agente TIC: {exc}, url: {request.url}")
        return _json_error(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            f"Erro no agente TIC: {exc}",
        )

    @app.exception_handler(Exception)
    async def generic_handler(request: Request, exc: Exception):
        logger.error(f"Erro interno não tratado: {exc}, url: {request.url}")
        traceback.print_exc()
        return _json_error(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "Erro interno inesperado. Tente novamente mais tarde.",
        )
