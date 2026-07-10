import asyncio
from typing import Set
from unittest.mock import MagicMock

import pytest

from src.messaging.chatstop import ChatStop
from src.messaging.mensagem_chatstop_redis import MensagemChatStopRedis


class TestChatStop:
    """Testes unitários para a classe ChatStop."""

    @pytest.fixture
    def limpar_instancia_singleton(self):
        """Limpa a instância Singleton antes de cada teste."""
        ChatStop._instance = None
        yield
        ChatStop._instance = None

    @pytest.fixture
    def criar_chat_stop(self, limpar_instancia_singleton):
        """Cria uma instância de ChatStop."""
        return ChatStop()

    @pytest.fixture
    def criar_tarefa_fake(self):
        """Fixture que retorna uma função para criar tarefas fake."""

        async def _criar(nome_tarefa: str, tempo_espera: float = 5) -> asyncio.Task:
            async def corrotina_dummy():
                await asyncio.sleep(tempo_espera)

            tarefa = asyncio.create_task(corrotina_dummy(), name=nome_tarefa)
            return tarefa

        return _criar

    def test_eh_singleton(self, limpar_instancia_singleton):
        """Verifica se ChatStop mantém o padrão Singleton."""
        instancia_1 = ChatStop()
        instancia_2 = ChatStop()

        assert instancia_1 is instancia_2

    def test_inicializa_com_registry_vazio(self, criar_chat_stop):
        """Verifica se o registro de tarefas inicia vazio."""
        assert criar_chat_stop.tasks_registry == {}

    def test_inicializa_com_lock_corrotina(self, criar_chat_stop):
        """Verifica se o lock de corrotina é inicializado."""
        assert isinstance(criar_chat_stop.lock_coroutine, asyncio.Lock)

    @pytest.mark.asyncio
    async def test_registra_tarefa_unica(self, criar_chat_stop, criar_tarefa_fake):
        """Registra uma única tarefa e verifica o armazenamento."""
        id_correlacao = "correlacao-1"
        tarefa = await criar_tarefa_fake("tarefa-1", tempo_espera=0.1)

        await criar_chat_stop.registra_task(id_correlacao, tarefa)

        tarefas_registradas = criar_chat_stop.tasks_registry.get(id_correlacao)
        assert tarefas_registradas is not None
        assert tarefa in tarefas_registradas
        tarefa.cancel()

    @pytest.mark.asyncio
    async def test_registra_multiplas_tarefas_mesmo_id(
        self, criar_chat_stop, criar_tarefa_fake
    ):
        """Registra múltiplas tarefas com o mesmo ID de correlação."""
        id_correlacao = "correlacao-2"
        tarefa_1 = await criar_tarefa_fake("tarefa-1", tempo_espera=0.1)
        tarefa_2 = await criar_tarefa_fake("tarefa-2", tempo_espera=0.1)

        await criar_chat_stop.registra_task(id_correlacao, tarefa_1)
        await criar_chat_stop.registra_task(id_correlacao, tarefa_2)

        tarefas_registradas = criar_chat_stop.tasks_registry.get(id_correlacao)
        assert len(tarefas_registradas) == 2
        assert tarefa_1 in tarefas_registradas
        assert tarefa_2 in tarefas_registradas

        tarefa_1.cancel()
        tarefa_2.cancel()

    @pytest.mark.asyncio
    async def test_obtem_tarefas_por_id_correlacao_existente(
        self, criar_chat_stop, criar_tarefa_fake
    ):
        """Obtém tarefas registradas por ID de correlação existente."""
        id_correlacao = "correlacao-3"
        tarefa = await criar_tarefa_fake("tarefa-1", tempo_espera=0.1)

        await criar_chat_stop.registra_task(id_correlacao, tarefa)
        tarefas_obtidas = await criar_chat_stop._get_tasks_by_correlacao_id(
            id_correlacao
        )

        assert tarefas_obtidas is not None
        assert tarefa in tarefas_obtidas
        tarefa.cancel()

    @pytest.mark.asyncio
    async def test_obtem_tarefas_por_id_correlacao_inexistente(self, criar_chat_stop):
        """Obtém tarefas para ID de correlação que não existe."""
        tarefas_obtidas = await criar_chat_stop._get_tasks_by_correlacao_id(
            "id-inexistente"
        )

        assert tarefas_obtidas is None

    @pytest.mark.asyncio
    async def test_cancela_tarefa_por_id_correlacao(
        self, criar_chat_stop, criar_tarefa_fake
    ):
        """Cancela uma tarefa através do ID de correlação."""
        id_correlacao = "correlacao-4"
        tarefa = await criar_tarefa_fake("tarefa-1", tempo_espera=0.1)

        await criar_chat_stop.registra_task(id_correlacao, tarefa)
        mensagem = MagicMock(spec=MensagemChatStopRedis)
        mensagem.correlacao_chamada_id = id_correlacao

        await criar_chat_stop.cancela_task(mensagem)

        with pytest.raises(asyncio.CancelledError):
            await tarefa

    @pytest.mark.asyncio
    async def test_cancela_multiplas_tarefas_mesmo_id(
        self, criar_chat_stop, criar_tarefa_fake
    ):
        """Cancela múltiplas tarefas com o mesmo ID de correlação."""
        id_correlacao = "correlacao-5"
        tarefa_1 = await criar_tarefa_fake("tarefa-1", tempo_espera=0.1)
        tarefa_2 = await criar_tarefa_fake("tarefa-2", tempo_espera=0.1)

        await criar_chat_stop.registra_task(id_correlacao, tarefa_1)
        await criar_chat_stop.registra_task(id_correlacao, tarefa_2)

        mensagem = MagicMock(spec=MensagemChatStopRedis)
        mensagem.correlacao_chamada_id = id_correlacao

        await criar_chat_stop.cancela_task(mensagem)

        with pytest.raises(asyncio.CancelledError):
            await tarefa_1
        with pytest.raises(asyncio.CancelledError):
            await tarefa_2

    @pytest.mark.asyncio
    async def test_cancela_tarefa_id_inexistente(
        self, criar_chat_stop, criar_tarefa_fake
    ):
        """Tenta cancelar tarefa com ID que não existe (não lança exceção)."""
        id_correlacao = "correlacao-6"
        tarefa = await criar_tarefa_fake("tarefa-1", tempo_espera=0.1)

        await criar_chat_stop.registra_task(id_correlacao, tarefa)

        mensagem = MagicMock(spec=MensagemChatStopRedis)
        mensagem.correlacao_chamada_id = "id-inexistente"

        # Não deve lançar exceção
        await criar_chat_stop.cancela_task(mensagem)

        # Tarefa original ainda deve estar registrada
        tarefas = await criar_chat_stop._get_tasks_by_correlacao_id(id_correlacao)
        assert tarefas is not None
        tarefa.cancel()

    @pytest.mark.asyncio
    async def test_remove_id_correlacao_apos_cancelamento(
        self, criar_chat_stop, criar_tarefa_fake
    ):
        """Verifica se o ID de correlação é removido do registry após cancelamento."""
        id_correlacao = "correlacao-7"
        tarefa = await criar_tarefa_fake("tarefa-1", tempo_espera=0.1)

        await criar_chat_stop.registra_task(id_correlacao, tarefa)
        assert id_correlacao in criar_chat_stop.tasks_registry

        mensagem = MagicMock(spec=MensagemChatStopRedis)
        mensagem.correlacao_chamada_id = id_correlacao

        await criar_chat_stop.cancela_task(mensagem)

        assert id_correlacao not in criar_chat_stop.tasks_registry

    @pytest.mark.asyncio
    async def test_registry_usa_weakset(self, criar_chat_stop, criar_tarefa_fake):
        """Verifica se o registry usa Set para armazenar tarefas."""
        id_correlacao = "correlacao-8"
        tarefa = await criar_tarefa_fake("tarefa-1", tempo_espera=0.1)

        await criar_chat_stop.registra_task(id_correlacao, tarefa)

        tarefas_registradas = criar_chat_stop.tasks_registry[id_correlacao]
        assert isinstance(tarefas_registradas, Set)
        tarefa.cancel()

    @pytest.mark.asyncio
    async def test_thread_safety_singleton_creation(self, limpar_instancia_singleton):
        """Verifica thread-safety na criação do Singleton."""
        import threading

        instancias = []

        def criar_instancia():
            instancias.append(ChatStop())

        threads = [threading.Thread(target=criar_instancia) for _ in range(10)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        # Todas as instâncias devem ser a mesma
        assert all(instancia is instancias[0] for instancia in instancias)

    @pytest.mark.asyncio
    async def test_coroutine_safety_registro_concorrente(
        self, criar_chat_stop, criar_tarefa_fake
    ):
        """Verifica se o registro é seguro em operações concorrentes."""
        id_correlacao = "correlacao-9"

        tarefas = [
            await criar_tarefa_fake(f"tarefa-{i}", tempo_espera=0.01) for i in range(5)
        ]

        # Registra tarefas concorrentemente
        await asyncio.gather(
            *[
                criar_chat_stop.registra_task(id_correlacao, tarefa)
                for tarefa in tarefas
            ]
        )

        tarefas_registradas = await criar_chat_stop._get_tasks_by_correlacao_id(
            id_correlacao
        )
        assert len(tarefas_registradas) == 5

        for tarefa in tarefas:
            tarefa.cancel()
