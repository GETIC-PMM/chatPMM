import asyncio
import logging
import threading
import traceback
from asyncio import Task

from src.exceptions import TaskCanceladaPorUsuarioException
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.messaging.cancelled_ids_registry import CancelledIdsRegistry
from src.messaging.mensagem_chatstop_redis import MensagemChatStopRedis

logger = logging.getLogger(__name__)


class ChatStop:
    """Gerenciar a parada do processamento do chat.

    A classe é responsável por registrar as tasks em execução e cancelar estas quando solicitado.
    Somente chame o método `registra_task` para registrar as tasks que devem ser canceladas.

    A classe **RedisClient** é responsável por utilizar esse Singleton para acionar o cancelamento das tasks
    quando receber uma mensagem de parada do chat.

    **ATENÇÃO**: por ele ser singleton ela pode ser chamada de qualquer parte do código, para registro,
    que ainda assim ele vai ter o mesmo registro de tasks e a mesma funcionalidade de cancelamento.

    Obs.: Esse código é thread-safe(para criação do Singleton) e corountine-safe (para registro e cancelamento de tasks)
    uma vez que o RedisClient roda em outra Thread.
    """

    _instance = None
    _lock_thread = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            with cls._lock_thread:
                if not cls._instance:
                    cls._instance = super(ChatStop, cls).__new__(cls)
                    cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        self.tasks_registry = {}
        self.lock_coroutine = asyncio.Lock()
        self._cancelled_ids = CancelledIdsRegistry()

    async def _get_tasks_by_correlacao_id(self, correlacao_id) -> set[Task] | None:
        """Procura lista de tasks pelo correlacao_id.

        **ATENÇÃO**: o chamador deve garantiro o LOCK.
        """
        tarefas_correlacionas_weak = self.tasks_registry.get(correlacao_id, None)

        return tarefas_correlacionas_weak

    async def _cancela_task_por_correlacao_chamada_id(
        self, correlacao_chamada_id: str
    ) -> None:
        """Cancela a task caso esteja em execução."""
        try:
            async with self.lock_coroutine:
                # marca como cancelado no registro com auto-limpeza
                self._cancelled_ids.add(correlacao_chamada_id)

                tasks_existentes = await self._get_tasks_by_correlacao_id(
                    correlacao_chamada_id
                )
                if tasks_existentes:
                    Bcolors.print_bold_pink(
                        f"Evento de Chat-Stop recebido para correlação chamada id: {correlacao_chamada_id}"
                    )
                    # cancela todas as tasks associadas a este id de correlação
                    for task in tasks_existentes:
                        Bcolors.print_bold_pink(
                            f"Nome task a ser cancelada: {task.get_name()}"
                        )
                        try:
                            task.cancel()
                            Bcolors.print_bold_green(
                                f"Nome task: {task.get_name()} cancelada com SUCESSO"
                            )
                        except asyncio.CancelledError:
                            Bcolors.print_bold_green(
                                f"Nome task: {task.get_name()} já estava cancelada."
                            )

                    logger.info(
                        Bcolors.string_bold_green(
                            f"Removendo do registry a chave de correlação: {correlacao_chamada_id} ."
                        )
                    )
                    # reforça a remoção da chave do registro de tarefas, mesmo que o WeakSet seja esvaziado.
                    self.tasks_registry.pop(correlacao_chamada_id, None)
                else:
                    logger.info(
                        Bcolors.string_bold_orange(
                            f"Nenhuma tarefa encontrada para o id de correlação {correlacao_chamada_id}."
                        )
                    )
        except Exception as e:
            traceback.print_exc()
            logger.error(
                f"Erro ao cancelar task com id de correlação {correlacao_chamada_id}: {e}"
            )

    async def registra_task(self, correlacao_chamada_id: str, task_nova: Task) -> None:
        """Registra uma task no registro de tarefas catalogadas"""
        try:
            async with self.lock_coroutine:
                # se já foi flagado com cancelado, cancela a task nova imediatamente
                if self._cancelled_ids.contains(correlacao_chamada_id):
                    logger.warning(
                        Bcolors.string_bold_orange(
                            f"Correlação {correlacao_chamada_id} já cancelada. "
                            f"Task {task_nova.get_name()} cancelada imediatamente."
                        )
                    )
                    task_nova.cancel()
                    return

                # verifico se ja existe uma task para o respectivo id de correlação.
                tasks_existentes = await self._get_tasks_by_correlacao_id(
                    correlacao_chamada_id
                )
                if tasks_existentes:
                    logger.info(
                        Bcolors.string_bold_orange(
                            (
                                f"\nTarefas[{len(tasks_existentes)}] registradas c/ id correlação:"
                                f"{correlacao_chamada_id}."
                                f"\nRegistrando nova tarefa nome: {task_nova.get_name()}."
                            )
                        )
                    )
                    tasks_existentes.add(task_nova)
                else:
                    self.tasks_registry[correlacao_chamada_id] = set([task_nova])
                    logger.info(
                        Bcolors.string_bold_orange(
                            (
                                f"""\nTarefas[0] registradas com o id correlação: {correlacao_chamada_id}."""
                                f"\nRegistrando nova tarefa nome: {task_nova.get_name()}."
                            )
                        )
                    )
        except Exception as e:
            traceback.print_exc()
            logger.error(
                f"Erro ao registrar task com id de correlação {correlacao_chamada_id}: {e}"
            )

    async def cancela_task(self, mensagem: MensagemChatStopRedis) -> None:
        """acionar a parada do processamento do chat.

        O cancelamento é feito por meio do `correlacao_chamada_id` que deve ser o nome da task(s) a ser cancelada.

        Esse método é chamado pela classe **RedisClient** quando recebe uma mensagem de parada do chat, e ele é responsável
        por cancelar automaticamente a task(s) correspondente(s) ao `correlacao_chamada_id` da mensagem recebida.
        O RedisClient possui a mesma Singleton do ChatStop.

        """
        try:
            await self._cancela_task_por_correlacao_chamada_id(
                mensagem.correlacao_chamada_id
            )
        except Exception as e:
            logger.error(e)

    async def is_correlacao_id_cancelado(self, correlacao_chamada_id: str) -> bool:
        """Verifica se o correlacao_chamada_id foi sinalizado para cancelamento."""

        async with self.lock_coroutine:
            return self._cancelled_ids.contains(correlacao_chamada_id)

    async def limpar_cancelamento(self, correlacao_chamada_id: str) -> None:
        """Remove explicitamente o flag de cancelamento.

        Deve ser chamado no finally do fluxo principal para garantir
        limpeza determinística, sem depender apenas do atingir o tamanho `MAX_SIZE` do `CancelledIdsRegistry`.
        """

        try:
            async with self.lock_coroutine:
                if self._cancelled_ids.contains(correlacao_chamada_id):
                    self._cancelled_ids.remove(correlacao_chamada_id)

                if correlacao_chamada_id in self.tasks_registry:
                    self.tasks_registry.pop(correlacao_chamada_id, None)
        except Exception as e:
            traceback.print_exc()
            logger.error(
                f"Erro ao limpar cancelamento para id de correlação {correlacao_chamada_id}: {e}"
            )

    async def checa_task_cancelada_por_usuario(
        self, tasks_to_check: list[Task]
    ) -> None:
        """Checa se alguma das tasks da lista de verificação foi cancelada.

        Se alguma task tiver sido cancelada, é lançada uma exceção do tipo `TaskCanceladaPorUsuarioException`
        com uma mensagem personalizada. Para que interrompa o fluxo vigente e permita o tratamento adequado da situação de
        cancelamento pelo usuário.
        """
        for task in tasks_to_check:
            if task.cancelled():
                Bcolors.print_bold_red(
                    f"Task {task.get_name()} foi cancelada pelo usuário. Lançando exceção de TaskCanceladaPorUsuarioException."
                )
                raise TaskCanceladaPorUsuarioException(
                    f"A task {task.get_name()} foi cancelada pelo usuário.", code=200
                )
