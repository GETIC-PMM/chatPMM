import asyncio
import inspect
import logging

from src.domain.enum.task_status_enum import TaskStatus

logger = logging.getLogger(__name__)


class SagaStep:
    """representa um passo individual em uma saga (saga-like no contxto de tarefa), encapsulando a execução de uma função e
    sua compensação opcional.

    Args:
        name: nome do passo, usado para identificação e logging.
        method_target: função ou coroutine a ser executada quando o passo for iniciado.
        target_params: argumentos a serem passados para a função method_target.
        compensation: função ou coroutine opcional a ser executada para compensar o passo em caso de falha ou cancelamento,
            ou seja desfazer alguma ação realizada pelo method_target, como por exemplo, excluir/reverter uma transaçã.
        compensation_params: argumentos a serem passados para a função de compensação.
    """

    def __init__(
        self,
        name: str,
        method_target,
        target_params: dict = None,
        compensation=None,
        compensation_params: dict = None,
    ):
        self.name = name
        self.method_target = method_target
        self.target_params = target_params or {}
        self.compensation = compensation
        self.compensation_params = compensation_params or {}

        self.status = TaskStatus.PENDING
        self.result = None
        self.error = None
        self.task = None

    def start(self):
        # inibe a criação múltipla da task.
        if self.task is not None:
            raise RuntimeError(f"Step {self.name} já foi iniciado")

        loop = asyncio.get_event_loop()
        self.task = loop.create_task(self._run(), name=self.name)
        return self.task

    async def _run(self):
        self.status = TaskStatus.RUNNING
        try:
            result = self.method_target(**self.target_params)

            if inspect.isawaitable(result):
                result = await result

            self.result = result
            self.status = TaskStatus.SUCCESS

        except asyncio.CancelledError:
            self.status = TaskStatus.CANCELLED
            raise

        except Exception as e:
            self.error = e
            self.status = TaskStatus.FAILED

    async def compensate(self):
        "função compensatória para desfazer ou mitigar colateral do passo."
        if not self.compensation:
            return

        try:
            result = self.compensation(**self.compensation_params)

            if inspect.isawaitable(result):
                await result

        except Exception as e:
            logger.error(f"[SagaStep] ERRO COMPENSANDO {self.name}: {e}", exc_info=True)
