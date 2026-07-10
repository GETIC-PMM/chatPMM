import asyncio
import time
from functools import wraps
from logging import Logger
from time import perf_counter, sleep
from typing import Any, Callable, Coroutine


def timer(logger: Logger) -> Callable:
    def get_time(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            start_time: float = perf_counter()
            result: Any = await func(*args, **kwargs)
            end_time: float = perf_counter()

            logger.info(
                f'Tempo total de execução da função "{func.__name__}()": {end_time - start_time:.3f} segundos!'
            )
            return result

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            start_time: float = perf_counter()
            result: Any = func(*args, **kwargs)
            end_time: float = perf_counter()

            logger.info(
                f'Tempo total de execução da função "{func.__name__}()": {end_time - start_time:.3f} segundos!'
            )
            return result

        # Verifica se a função é assíncrona
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    return get_time
