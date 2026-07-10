import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio

from src.domain.enum.task_status_enum import TaskStatus
from src.exceptions import TaskCanceladaPorUsuarioException
from src.util.sagas.saga_maestro import SagaMaestro
from src.util.sagas.saga_step import SagaStep


class TestSagaMaestro:
    @pytest.fixture
    def chat_stop_mock(self):
        mock = MagicMock()
        mock.is_correlacao_id_cancelado = AsyncMock(return_value=False)
        mock.registra_task = AsyncMock()
        return mock

    @pytest.fixture
    def saga_maestro(self, chat_stop_mock):
        return SagaMaestro(correlacao_id="test_id", chat_stop=chat_stop_mock)

    @pytest_asyncio.fixture
    async def step_mock(self):
        step = MagicMock(spec=SagaStep)
        step.name = "test_step"
        step.status = TaskStatus.PENDING
        step.compensation = AsyncMock()
        step.start = MagicMock()
        step.task = asyncio.create_task(asyncio.sleep(0))
        step.compensate = AsyncMock()
        return step

    def test_deve_inicializar_corretamente(self, saga_maestro, chat_stop_mock):
        assert saga_maestro.correlacao_id == "test_id"
        assert saga_maestro.chat_stop == chat_stop_mock
        assert saga_maestro.steps == []

    @pytest.mark.asyncio
    async def test_add_step_deve_adicionar_passo_a_lista(self, saga_maestro, step_mock):
        await saga_maestro.add_step(step_mock)
        assert step_mock in saga_maestro.steps

    @pytest.mark.asyncio
    async def test_add_step_deve_lancar_value_error_se_passo_for_none(
        self, saga_maestro
    ):
        with pytest.raises(ValueError, match="O passo não pode ser None"):
            await saga_maestro.add_step(None)

    @pytest.mark.asyncio
    async def test_add_step_e_registra_chatstop_deve_adicionar_passo_e_registrar_task(
        self, saga_maestro, step_mock, chat_stop_mock
    ):
        await saga_maestro.add_step_e_registra_chatstop(step_mock)
        assert step_mock in saga_maestro.steps
        chat_stop_mock.registra_task.assert_called_once_with("test_id", step_mock.task)

    @pytest.mark.asyncio
    async def test_executa_e_registra_step_deve_iniciar_passo(
        self, saga_maestro, step_mock
    ):
        await saga_maestro.executa_e_registra_step(step_mock)
        step_mock.start.assert_called_once()
        assert step_mock in saga_maestro.steps

    @pytest.mark.asyncio
    async def test_executa_e_registra_step_deve_lancar_value_error_se_passo_for_none(
        self, saga_maestro
    ):
        with pytest.raises(ValueError, match="O passo da saga não pode ser None"):
            await saga_maestro.executa_e_registra_step(None)

    @pytest.mark.asyncio
    async def test_executa_e_registra_step_deve_lancar_excecao_se_cancelado(
        self, saga_maestro, step_mock, chat_stop_mock
    ):
        chat_stop_mock.is_correlacao_id_cancelado.return_value = True
        with pytest.raises(TaskCanceladaPorUsuarioException):
            await saga_maestro.executa_e_registra_step(step_mock)

    @pytest.mark.asyncio
    async def test_executa_e_registra_step_bloqueante_deve_retornar_resultado(
        self, saga_maestro, step_mock
    ):
        async def mock_coro():
            return "resultado"

        step_mock.start.return_value = asyncio.create_task(mock_coro())
        step_mock.result = "resultado"

        resultado = await saga_maestro.executa_e_registra_step_bloqueante(step_mock)

        step_mock.start.assert_called_once()
        assert step_mock in saga_maestro.steps
        assert resultado == "resultado"

    @pytest.mark.asyncio
    async def test_executa_e_registra_step_bloqueante_deve_lancar_value_error_se_passo_for_none(
        self, saga_maestro
    ):
        with pytest.raises(ValueError, match="O passo da saga não pode ser None"):
            await saga_maestro.executa_e_registra_step_bloqueante(None)

    @pytest.mark.asyncio
    async def test_compensate_deve_chamar_compensacao_para_passos_com_sucesso(
        self, saga_maestro
    ):
        step_sucesso = MagicMock(spec=SagaStep)
        step_sucesso.name = "sucesso"
        step_sucesso.status = TaskStatus.SUCCESS
        step_sucesso.compensation = AsyncMock()
        step_sucesso.compensate = AsyncMock()

        step_falha = MagicMock(spec=SagaStep)
        step_falha.name = "falha"
        step_falha.status = TaskStatus.FAILED
        step_falha.compensation = AsyncMock()
        step_falha.compensate = AsyncMock()

        await saga_maestro.add_step(step_sucesso)
        await saga_maestro.add_step(step_falha)

        await saga_maestro.compensate()

        step_sucesso.compensate.assert_called_once()
        step_falha.compensate.assert_not_called()

    @pytest.mark.asyncio
    async def test_executa_lista_toda_step_deve_compensar_em_caso_de_falha(
        self, saga_maestro, step_mock
    ):
        step_mock.start.side_effect = Exception("Falha no passo")
        await saga_maestro.add_step(step_mock)

        with patch.object(
            saga_maestro, "compensate", new_callable=AsyncMock
        ) as compensate_mock:
            with pytest.raises(Exception, match="A execução da saga 'test_id' falhou"):
                await saga_maestro.executa_lista_toda_step()
            compensate_mock.assert_called_once()

    @pytest.mark.asyncio
    async def test_executa_lista_toda_step_deve_relancar_task_cancelada(
        self, saga_maestro, step_mock, chat_stop_mock
    ):
        chat_stop_mock.is_correlacao_id_cancelado.return_value = True
        await saga_maestro.add_step(step_mock)

        with patch.object(
            saga_maestro, "compensate", new_callable=AsyncMock
        ) as compensate_mock:
            with pytest.raises(TaskCanceladaPorUsuarioException):
                await saga_maestro.executa_lista_toda_step()
            compensate_mock.assert_called_once()

    @pytest.mark.asyncio
    async def test_verificar_cancelamento_deve_lancar_excecao_se_cancelado(
        self, saga_maestro, chat_stop_mock
    ):
        chat_stop_mock.is_correlacao_id_cancelado.return_value = True
        with pytest.raises(TaskCanceladaPorUsuarioException):
            await saga_maestro.verificar_cancelamento("any_step")

    @pytest.mark.asyncio
    async def test_verificar_cancelamento_nao_deve_fazer_nada_se_nao_cancelado(
        self, saga_maestro, chat_stop_mock
    ):
        chat_stop_mock.is_correlacao_id_cancelado.return_value = False
        try:
            await saga_maestro.verificar_cancelamento("any_step")
        except TaskCanceladaPorUsuarioException:
            pytest.fail("TaskCanceladaPorUsuarioException foi lançada inesperadamente")
