import asyncio
from functools import wraps
from logging import Logger
from time import perf_counter
from typing import Any, Callable

from src.infrastructure.realtimeaudio.util_realtime import Bcolors


def timer(logger: Logger) -> Callable:
    def get_time(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            start_time: float = perf_counter()
            result: Any = await func(*args, **kwargs)
            end_time: float = perf_counter()

            logger.info(
                Bcolors.OKPINK
                + f'Tempo total de execução da função "{func.__name__}()": {end_time - start_time:.3f} segundos!'
                + Bcolors.ENDC
            )
            return result

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            start_time: float = perf_counter()
            result: Any = func(*args, **kwargs)
            end_time: float = perf_counter()

            logger.info(
                Bcolors.OKPINK
                + f'Tempo total de execução da função "{func.__name__}()": {end_time - start_time:.3f} segundos!'
                + Bcolors.ENDC
            )
            return result

        # Verifica se a função é assíncrona
        if asyncio.iscoroutinefunction(func):
            return async_wrapper

        return sync_wrapper

    return get_time
