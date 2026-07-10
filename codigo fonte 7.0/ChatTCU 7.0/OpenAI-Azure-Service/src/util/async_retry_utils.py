import asyncio
import logging
from typing import Any

logger = logging.getLogger(__name__)


async def asyncio_com_retry(
    tarefas: list[Any],
    max_tentativas: int = 3,
    delay_inicial: int | float = 1,
    delay_exponencial: bool = True,
    retornar_excecoes: bool = True,
) -> list[Any]:
    """
    Executa múltiplas corrotinas de forma concorrente com retry automático.

    Encapsula asyncio.gather com lógica de retry para cada tarefa.
    Se uma tarefa falhar, será retentada até max_tentativas vezes.

    Args:
        tarefas: Lista de corrotinas a executar
        max_tentativas: Número máximo de tentativas por tarefa (padrão: 3)
        delay_inicial: Delay inicial entre tentativas em segundos (padrão: 1)
        delay_exponencial: Se True, incrementa o delay exponencialmente 2^tentativa (padrão: True)
        retornar_excecoes: Se True, retorna exceções como valores em vez de lançá-las (padrão: True)

    Returns:
        Lista com resultados ou exceções
    """
    tarefas_com_retry = [
        __executar_tarefa_com_retry(
            tarefa,
            max_tentativas,
            delay_inicial,
            delay_exponencial,
            retornar_excecoes,
        )
        for tarefa in tarefas
    ]
    resultados = list(await asyncio.gather(*tarefas_com_retry, return_exceptions=False))

    return resultados


async def __executar_tarefa_com_retry(
    corrotina: Any,
    max_tentativas: int,
    delay_inicial: int | float,
    delay_exponencial: bool,
    retornar_excecoes: bool,
) -> Any:
    """Executa uma corrotina com retry automático."""
    ultima_excecao: Exception | None = None

    for tentativa in range(max_tentativas):
        try:
            return await corrotina
        except Exception as erro:
            ultima_excecao = erro

            if tentativa >= max_tentativas - 1:
                logger.error(f"Tarefa falhou após {max_tentativas} tentativas: {erro}")
                if retornar_excecoes:
                    return erro
                raise

            delay = delay_inicial
            if delay_exponencial:
                delay = delay_inicial * (2**tentativa)

            logger.warning(
                f"Erro na tentativa {tentativa + 1}/{max_tentativas}. "
                f"Aguardando {delay}s antes de retentar: {erro}"
            )
            await asyncio.sleep(delay)

    return ultima_excecao
