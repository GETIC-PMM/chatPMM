import asyncio
import logging
from typing import List, Optional

from src.domain.enum.task_status_enum import TaskStatus
from src.exceptions import TaskCanceladaPorUsuarioException
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.messaging.chatstop import ChatStop
from src.util.sagas.saga_step import SagaStep

logger = logging.getLogger(__name__)


class SagaMaestro:
    """
    Orquestra a execução de uma série de passos (SagaStep), gerenciando o fluxo de execução,
    cancelamento e compensação para garantir a consistência em operações distribuídas.
    Foi criado para manter o controle e dar um que seria mais próximo de uma transação 'atômica' para tarefas
    paralelas.
    """

    def __init__(
        self,
        correlacao_id: str,
        chat_stop: Optional[ChatStop] = None,
    ):
        """
        Args:
            correlacao_id: Identificador único para a correlação de todas as tasks da saga.
            chat_stop: Instância do ChatStop para gerenciar cancelamentos.
        """
        self.correlacao_id = correlacao_id
        self.chat_stop = chat_stop
        self.steps: List[SagaStep] = []

    async def executa_e_registra_step(self, step: SagaStep):
        """Inicia um passo e o registra para cancelamento."""
        try:
            if step is None:
                raise ValueError("O passo da saga não pode ser None")

            await self.verificar_cancelamento(step.name)
            logger.info(f"Iniciando passo da saga: {step.name} start()")

            # lança a execução do passo e não espera o resultado aqui, para permitir a execução paralela de outros passos
            step.start()
            if self.chat_stop:
                await self.add_step_e_registra_chatstop(step)

        except Exception as e:
            step_name = step.name if step else "Unknown"
            logger.error(
                f"Erro ao iniciar o passo '{step_name}' da saga '{self.correlacao_id}': {e}",
                exc_info=True,
            )
            raise

    async def executa_e_registra_step_bloqueante(self, step: SagaStep):
        """Inicia um passo e o registra para cancelamento. porém espera o retorno, para casos onde o passo seguinte depende do
        resultado.
        Bloqueante no sentido que não se pode soltá-lo para rodar em (background), quando o próximo passo depende do resultado
        deste passo, ou seja, tem uma dependência direta.
        """

        if step is None:
            raise ValueError("O passo da saga não pode ser None")

        await self.add_step(step)
        await self.verificar_cancelamento(step.name)
        logger.info(f"Iniciando passo da saga: {step.name} start()")

        # lança a execução do passo e não espera o resultado aqui, para permitir a execução paralela de outros passos
        task = step.start()
        if self.chat_stop:
            await self.chat_stop.registra_task(self.correlacao_id, task)

        await task
        return step.result

    async def executa_lista_toda_step(self):
        """
        Executa todos os passos da saga sequencialmente. Se qualquer passo falhar ou for
        cancelado, a execução é interrompida e a compensação é acionada.
        Para executar tudo de uma vez, poder servir ao outro caso específico, no AgenteCore
        vai criando o step e já vai lançando através do `executa_e_registra_step`
        """

        try:
            for step in self.steps:
                await self.verificar_cancelamento(step.name)
                await self.executa_e_registra_step(step)
        except (Exception, asyncio.CancelledError) as e:
            logger.error(
                f"Saga para '{self.correlacao_id}' falhou ou foi cancelada. Iniciando compensação.",
                exc_info=True,
            )
            await self.compensate()
            if isinstance(e, TaskCanceladaPorUsuarioException):
                raise
            raise Exception(f"A execução da saga '{self.correlacao_id}' falhou: {e}")

    async def add_step(self, step: SagaStep):
        """Adiciona um passo à saga. Este método pode ser chamado a qualquer momento antes ou durante a execução da saga.
        Para uma criação interna onde vc não quer levar o SagaMaestro para outras camadas, pode criar o step e já lançar
        a execução do step individualmente, porém que mantem na lista para posterior compensação.
        """

        if not step:
            raise ValueError("O passo não pode ser None")

        self.steps.append(step)

    async def add_step_e_registra_chatstop(self, step: SagaStep):
        """Adiciona um passo à saga e registra sua task para cancelamento no ChatStop, se disponível."""

        if not step:
            raise ValueError("O passo não pode ser None")

        await self.add_step(step)

        if self.chat_stop and step.task:
            await self.chat_stop.registra_task(self.correlacao_id, step.task)

    async def compensate(self):
        """
        Aciona a compensação para todos os passos que foram concluídos com sucesso,
        na ordem inversa de sua execução.
        """

        logger.warning(
            Bcolors.string_bold_orange(
                f"Iniciando processo de compensação(ões) para correlação: '{self.correlacao_id}'."
            )
        )
        for step in reversed(self.steps):
            Bcolors.print_bold_pink(
                f"Verificando passo: {step.name} para compensação. Status do passo: {step.status}"
            )

            # pega o passo e desfaz conforme o método de compensação conhecido pelo step.
            if step.status == TaskStatus.SUCCESS and step.compensation:
                logger.info(
                    Bcolors.string_bold_orange(f"Compensando passo: {step.name}")
                )
                await step.compensate()

    async def verificar_cancelamento(self, step_name: str):
        """Verifica se o cancelamento foi solicitado antes de iniciar um novo passo."""

        # aqui verifica se tem instancia de ChatStop, p/ deixar em aberto caso queira usar o orquestrador sem o
        # mecanismo de cancelamento, e caso queria implementar um outro mecanismo para acompanhamento...
        if self.chat_stop:
            is_cancelado = await self.chat_stop.is_correlacao_id_cancelado(
                self.correlacao_id
            )
            if is_cancelado:
                logger.warning(
                    Bcolors.string_bold_orange(
                        f"Cancelamento detectado para '{self.correlacao_id}' antes de iniciar o passo '{step_name}'."
                    )
                )
                raise TaskCanceladaPorUsuarioException(
                    f"Cancelamento detectado antes do passo '{step_name}'"
                )
