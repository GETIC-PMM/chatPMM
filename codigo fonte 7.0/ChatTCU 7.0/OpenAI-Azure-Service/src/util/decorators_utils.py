import inspect
import logging
import time
from functools import wraps

import psutil

logger = logging.getLogger(__name__)


def tempo_processamento(func):
    """
    Decorador que mede o tempo de execução de uma função.

    Ao executar a função decorada, registra no logger o tempo gasto,
    exibindo a mensagem: "Função 'nome_da_funcao' executada em X.XXXX segundos".

    Args:
        func (callable): Função a ser decorada.

    Returns:
        callable: Função decorada que mede e registra o tempo de execução.
    """

    @wraps(func)
    def wrapper(*args, **kwargs):
        inicio = time.time()
        resultado = func(*args, **kwargs)
        fim = time.time()
        logger.info(
            f"Função '{func.__name__}' executada em {fim - inicio:.4f} segundos"
        )
        return resultado

    return wrapper


def monitorar_memoria(func):
    """
    Decorador que monitora o uso de memória de uma função síncrona.

    Registra a memória inicial e final, exibindo o delta de uso.
    Mensagem: "Função 'nome' | Memória inicial: X.XX MB | Final: Y.YY MB | Delta: Z.ZZ MB"

    Args:
        func (callable): Função a ser decorada (síncrona).

    Returns:
        callable: Função decorada que monitora uso de memória.
    """

    @wraps(func)
    def wrapper(*args, **kwargs):
        process = psutil.Process()
        mem_inicial = process.memory_info().rss / 1024 / 1024
        resultado = func(*args, **kwargs)
        mem_final = process.memory_info().rss / 1024 / 1024
        delta = mem_final - mem_inicial
        logger.info(
            f"[MEMORY] -> Função '{func.__name__}' | Memória inicial: {mem_inicial:.2f} MB | "
            f"[MEMORY] -> Final: {mem_final:.2f} MB | Delta: {delta:+.2f} MB"
        )
        return resultado

    return wrapper


def monitorar_memoria_async(func):
    """
    Decorador que monitora o uso de memória de uma função assíncrona.

    Registra a memória inicial e final, exibindo o delta de uso.
    Mensagem: "Função 'nome' | Memória inicial: X.XX MB | Final: Y.YY MB | Delta: Z.ZZ MB"

    Args:
        func (callable): Função a ser decorada (assíncrona).

    Returns:
        callable: Função decorada que monitora uso de memória.
    """

    @wraps(func)
    async def wrapper(*args, **kwargs):
        process = psutil.Process()
        mem_inicial = process.memory_info().rss / 1024 / 1024
        resultado = await func(*args, **kwargs)
        mem_final = process.memory_info().rss / 1024 / 1024
        delta = mem_final - mem_inicial
        logger.info(
            f"[MEMORY] -> Função '{func.__name__}' | Memória inicial: {mem_inicial:.2f} MB | "
            f"Final: {mem_final:.2f} MB | Delta: {delta:+.2f} MB"
        )
        return resultado

    return wrapper


def monitorar_tempo_e_memoria(func):
    """
    Decorador que monitora tempo de execução e uso de memória.

    Funciona com ambas as funções síncronas e assíncronas.
    Mensagem: "Função 'nome' executada em X.XXXX s | Memória: Y.YY MB (inicial) → Z.ZZ MB (final) | Delta: W.WW MB"

    Args:
        func (callable): Função a ser decorada (síncrona ou assíncrona).

    Returns:
        callable: Função decorada que monitora tempo e memória.
    """
    if inspect.iscoroutinefunction(func):

        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            process = psutil.Process()
            mem_inicial = process.memory_info().rss / 1024 / 1024
            inicio = time.time()

            resultado = await func(*args, **kwargs)

            fim = time.time()
            mem_final = process.memory_info().rss / 1024 / 1024
            delta = mem_final - mem_inicial
            tempo_exec = fim - inicio

            logger.info(
                f"[MEMORY] -> Função '{func.__name__}' executada em {tempo_exec:.4f} s | "
                f"Memória: {mem_inicial:.2f} MB → {mem_final:.2f} MB | Delta: {delta:+.2f} MB"
            )
            return resultado

        return async_wrapper
    else:

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            process = psutil.Process()
            mem_inicial = process.memory_info().rss / 1024 / 1024
            inicio = time.time()

            resultado = func(*args, **kwargs)

            fim = time.time()
            mem_final = process.memory_info().rss / 1024 / 1024
            delta = mem_final - mem_inicial
            tempo_exec = fim - inicio

            logger.info(
                f"[MEMORY] -> Função '{func.__name__}' executada em {tempo_exec:.4f} s | "
                f"Memória: {mem_inicial:.2f} MB → {mem_final:.2f} MB | Delta: {delta:+.2f} MB"
            )
            return resultado

        return sync_wrapper
