from abc import abstractmethod

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from src.infrastructure.env import VERBOSE
from src.infrastructure.realtimeaudio.util_realtime import Bcolors


class BaseMiddleware(BaseHTTPMiddleware):
    def _debug(self, message: str, method=None):
        if not method:
            method = Bcolors.print_bold_blue

        if VERBOSE:
            method(message)

    @abstractmethod
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        pass
