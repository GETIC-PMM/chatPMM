# Necessário para asyncio.sleep()
import asyncio
import functools
import logging
import random
import time
import traceback
from typing import Any, Callable

from pymongo.errors import OperationFailure, WriteError

from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


def retry(
    max_tentativas=5,
    atraso_base_segundos=1,
    fator_exponencial=2,
    jitter_max_segundos=0.5,
    erros_retentaveis=(ConnectionError, TimeoutError, WriteError, OperationFailure),
) -> Callable:
    """
    Um decorador que aplica lógica de retentativa (retry logic) a uma função,
    funcionando tanto para funções síncronas quanto assíncronas.

    Args:
        max_tentativas (int): O número máximo de vezes que a função será tentada.
        atraso_base_segundos (int): O atraso inicial em segundos antes da primeira retentativa.
        fator_exponencial (int): O fator pelo qual o atraso será multiplicado a cada falha (ex: 2 para exponencial).
        jitter_max_segundos (float): O valor máximo de segundos aleatórios a serem adicionados ao atraso.
        erros_retentaveis (tuple): Uma tupla de tipos de exceção que devem ser retentados.
                                   Por padrão, retenta ConnectionError e TimeoutError.
    """

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            tentativa = 0
            while tentativa < max_tentativas:
                tentativa += 1
                try:
                    logger.info(
                        Bcolors.string_bold_blue(
                            f"[ASYNC] Executando '{func.__name__}' (tentativa {tentativa}/{max_tentativas})..."
                        )
                    )
                    # Await a função assíncrona
                    return await func(*args, **kwargs)

                except erros_retentaveis as e:
                    logger.warning(
                        Bcolors.string_with_bold_color(
                            Bcolors.WARNING,
                            f"[ASYNC] -> Erro temporário capturado: {e}",
                        )
                    )

                    if tentativa < max_tentativas:
                        atraso = atraso_base_segundos * (
                            fator_exponencial ** (tentativa - 1)
                        )
                        jitter = random.uniform(0, jitter_max_segundos)
                        atraso_total = atraso + jitter

                        logger.warning(
                            Bcolors.string_with_bold_color(
                                Bcolors.WARNING,
                                f"[ASYNC] -> Falha temporária. Aguardando {atraso_total:.2f} segundos antes da próxima tentativa...",
                            )
                        )
                        # Usamos asyncio.sleep para não bloquear o loop de eventos
                        await asyncio.sleep(atraso_total)
                    else:
                        logger.error(
                            Bcolors.string_bold_red(
                                f"[ASYNC] -> Todas as {max_tentativas} tentativas falharam para '{func.__name__}'. Desistindo."
                            )
                        )
                        raise

                except Exception as e:
                    traceback.print_exc()
                    logger.error(
                        Bcolors.string_bold_red(
                            f"[ASYNC] -> Erro permanente ou inesperado capturado para '{func.__name__}': {type(e)} => {e}."
                        )
                    )
                    logger.error(
                        Bcolors.string_bold_red(
                            "[ASYNC] -> Não será retentado, relançando o erro imediatamente."
                        )
                    )
                    raise e

            # Este ponto só seria alcançado se max_tentativas fosse 0 e a função não levantasse erro.
            # Ou se a lógica de retentativa falhasse em relançar o erro.
            raise RuntimeError(
                f"Erro inesperado na lógica de retentativa para '{func.__name__}'."
            )

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            tentativa = 0
            while tentativa < max_tentativas:
                tentativa += 1
                try:
                    logger.info(
                        Bcolors.string_bold_blue(
                            f"[SYNC] Executando '{func.__name__}' (tentativa {tentativa}/{max_tentativas})..."
                        )
                    )
                    # Chama a função síncrona diretamente
                    return func(*args, **kwargs)

                except erros_retentaveis as e:
                    logger.warning(
                        Bcolors.string_with_bold_color(
                            Bcolors.WARNING, f"[SYNC] -> Erro temporário capturado: {e}"
                        )
                    )

                    if tentativa < max_tentativas:
                        atraso = atraso_base_segundos * (
                            fator_exponencial ** (tentativa - 1)
                        )
                        jitter = random.uniform(0, jitter_max_segundos)
                        atraso_total = atraso + jitter

                        logger.warning(
                            f"[SYNC] -> Falha temporária. Aguardando {atraso_total:.2f} segundos antes da próxima tentativa..."
                        )
                        # Usamos time.sleep para funções síncronas
                        time.sleep(atraso_total)
                    else:
                        logger.error(
                            Bcolors.string_bold_red(
                                f"[SYNC] -> Todas as {max_tentativas} tentativas falharam para '{func.__name__}'. Desistindo."
                            )
                        )
                        raise

                except Exception as e:
                    traceback.print_exc()
                    logger.error(
                        Bcolors.string_bold_red(
                            f"[SYNC] -> Erro permanente ou inesperado capturado para '{func.__name__}': {type(e)} => {e}."
                        )
                    )
                    logger.error(
                        Bcolors.string_bold_red(
                            "[SYNC] -> Não será retentado, relançando o erro imediatamente."
                        )
                    )
                    raise

            raise RuntimeError(
                f"Erro inesperado na lógica de retentativa para '{func.__name__}'."
            )

        # Verifica se a função é assíncrona
        if asyncio.iscoroutinefunction(func):
            return async_wrapper

        return sync_wrapper

    return decorator
