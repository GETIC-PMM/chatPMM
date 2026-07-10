from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from openai import RateLimitError

from src.core.agents.clima_brasil.clima_brasil import ClimaBrasil
from src.core.agents.clima_brasil.clima_brasil_state import ClimaBrasilState
from src.domain.agent import Agent
from src.domain.schemas import ChatGptInput
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from tests.util.mock_objects import MockObjects


class TestClimaAgenteBase100Percent:
    """Testes para cobertura 100% de clima_agente_base.py via ClimaBrasil."""

    def _criar_agente(self):
        """Helper para criar instância de ClimaBrasil."""
        mock_chatinput = MagicMock(spec=ChatGptInput)
        mock_chatinput.prompt_usuario = "Brasil"
        mock_chatinput.parametro_modelo_llm = "gpt-4"
        mock_chatinput.checkpoint_id = None
        mock_chatinput.correlacao_chamada_id = None

        mock_agent = MagicMock(spec=Agent)
        mock_sse_handler = MagicMock(spec=EventSseStreamHandler)
        mock_sse_handler.send_start_step = AsyncMock()
        mock_sse_handler.send_event = AsyncMock()
        mock_sse_handler.send_metadata_as_done = AsyncMock()
        mock_sse_handler.send_stop_stream = AsyncMock()
        mock_sse_handler.send_end_step = AsyncMock()

        token = MockObjects.mock_token

        with (
            patch("src.domain.llm.base.llm_base.LLMBase.__init__", return_value=None),
            patch("src.domain.agent_core.AgentCore._prepara_prompt", new=AsyncMock()),
        ):
            return ClimaBrasil(
                chat_id="chat_test",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=token,
                sse_handler=mock_sse_handler,
            )

    # Testes de __init__
    def test_init_atributos_obrigatorios(self):
        """Testa inicialização com atributos obrigatórios."""
        agente = self._criar_agente()
        assert agente.chat_id == "chat_test"
        assert agente.agent_id == "CLIMA_BRASIL"
        assert agente.client_app_header == "chat-tcu-playground"
        assert agente.draw_graph is False
        assert agente.graph is None
        assert agente.llm is None
        assert agente.llm_token_callback is None

    def test_init_com_kwargs(self):
        """Testa inicialização com kwargs customizados."""
        agente = self._criar_agente()
        assert hasattr(agente, "kwargs")
        assert isinstance(agente.kwargs, dict)

    # Testes de métodos abstratos
    def test_get_state_class_implementado(self):
        """Testa que _get_state_class retorna ClimaBrasilState."""
        agente = self._criar_agente()
        state_class = agente._get_state_class()
        assert state_class == ClimaBrasilState

    def test_get_checkpoint_dto_implementado(self):
        """Testa que _get_checkpoint_dto retorna DTO válido."""
        agente = self._criar_agente()
        dto = agente._get_checkpoint_dto()
        assert dto is not None

    def test_get_checkpoint_config_implementado(self):
        """Testa que _get_checkpoint_config retorna dict com chaves obrigatórias."""
        agente = self._criar_agente()
        config = agente._get_checkpoint_config()
        assert isinstance(config, dict)
        assert "db_name" in config
        assert "checkpoint_collection_name" in config
        assert "writes_collection_name" in config

    # Testes de config_graph
    @pytest.mark.asyncio
    async def test_config_graph_com_chat_id(self):
        """Testa config_graph com chat_id definido."""
        agente = self._criar_agente()
        state, config_graph = await agente.config_graph()

        assert isinstance(state, dict)
        assert isinstance(config_graph, dict)
        assert state["chat_id"] == "chat_test"
        assert state["usuario"] == agente.token.login
        assert state["id_agente"] == "CLIMA_BRASIL"
        assert config_graph["configurable"]["thread_id"] == "chat_test"
        assert config_graph["recursion_limit"] == 1000

    @pytest.mark.asyncio
    async def test_config_graph_sem_chat_id(self):
        """Testa config_graph sem chat_id (gera UUID)."""
        mock_chatinput = MagicMock(spec=ChatGptInput)
        mock_chatinput.prompt_usuario = "Brasil"
        mock_chatinput.parametro_modelo_llm = "gpt-4"
        mock_chatinput.checkpoint_id = None
        mock_chatinput.correlacao_chamada_id = None

        mock_agent = MagicMock(spec=Agent)
        mock_sse_handler = MagicMock(spec=EventSseStreamHandler)
        mock_sse_handler.send_start_step = AsyncMock()

        token = MockObjects.mock_token

        with (
            patch("src.domain.llm.base.llm_base.LLMBase.__init__", return_value=None),
            patch("src.domain.agent_core.AgentCore._prepara_prompt", new=AsyncMock()),
        ):
            agente = ClimaBrasil(
                chat_id=None,
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=token,
                sse_handler=mock_sse_handler,
            )

            state, config_graph = await agente.config_graph()

            assert state["chat_id"] is None
            assert "thread_id" in config_graph["configurable"]

    @pytest.mark.asyncio
    async def test_config_graph_com_historico(self):
        """Testa config_graph quando historico está definido."""
        agente = self._criar_agente()
        agente.historico = [{"role": "user", "content": "teste"}]

        state, config_graph = await agente.config_graph()

        assert state["messages"] == agente.historico

    @pytest.mark.asyncio
    async def test_config_graph_estado_estrutura(self):
        """Testa estrutura completa do estado retornado."""
        agente = self._criar_agente()
        state, _ = await agente.config_graph()

        # Valida chaves obrigatórias do estado
        assert "type_content" in state
        assert "oracle_connection" in state
        assert "csv_file" in state
        assert "base_prompt" in state
        assert "current_prompt" in state
        assert "unprocessed_evidences_by_code" in state
        assert "unprocessed_evidences_by_link" in state
        assert "messages" in state
        assert "usuario" in state
        assert "id_agente" in state
        assert "current_region" in state
        assert "chat_id" in state

    # Testes de _build_graph
    @pytest.mark.asyncio
    async def test_build_graph_estrutura(self):
        """Testa que _build_graph constrói o grafo corretamente."""
        agente = self._criar_agente()
        mock_checkpointer = MagicMock()

        await agente._build_graph(mock_checkpointer)

        assert agente.graph is not None

    @pytest.mark.asyncio
    async def test_build_graph_com_draw_graph_false(self):
        """Testa _build_graph sem desenhar grafo."""
        agente = self._criar_agente()
        agente.draw_graph = False
        mock_checkpointer = MagicMock()

        await agente._build_graph(mock_checkpointer)

        assert agente.graph is not None

    # Testes de _prepara_prompt
    @pytest.mark.asyncio
    async def test_prepara_prompt_com_message_process_utils(self):
        """Testa _prepara_prompt quando message_process_utils está disponível."""
        agente = self._criar_agente()
        agente.message_process_utils = MagicMock()
        agente.message_process_utils.create_mensagem = MagicMock(
            return_value=MagicMock()
        )
        agente.modelo = "gpt-4"
        agente.historico = []
        agente._acoes_ao_preparar_prompt = MagicMock()

        resultado = await agente._prepara_prompt()

        agente.message_process_utils.create_mensagem.assert_called_once()
        agente._acoes_ao_preparar_prompt.assert_called_once()
        assert resultado is not None

    # Testes de get_response_by_streaming - estrutura e branches
    @pytest.mark.asyncio
    async def test_get_response_by_streaming_com_state_config(self):
        """Testa get_response_by_streaming com state e config fornecidos."""
        agente = self._criar_agente()
        state = {"type": "test"}
        config_graph = {"configurable": {"thread_id": "test"}}

        async def mock_astream(*args, **kwargs):
            return iter([])

        agente.graph = MagicMock()
        agente.graph.astream = mock_astream

        await agente.get_response_by_streaming(
            agente.chatinput, "Chat", state=state, config_graph=config_graph
        )

        agente.sse_handler.send_metadata_as_done.assert_called_once()
        agente.sse_handler.send_stop_stream.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_response_by_streaming_sem_state_config(self):
        """Testa get_response_by_streaming sem state e config."""
        agente = self._criar_agente()

        async def mock_astream(*args, **kwargs):
            return iter([])

        agente.graph = MagicMock()
        agente.graph.astream = mock_astream

        await agente.get_response_by_streaming(agente.chatinput, "Chat")

        agente.sse_handler.send_metadata_as_done.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_response_by_streaming_dict_message(self):
        """Testa streaming com mensagem como dict."""
        agente = self._criar_agente()

        async def mock_astream(state, config):
            yield {"Call_LLM": {"messages": [{"content": "resposta teste"}]}}

        agente.graph = MagicMock()
        agente.graph.astream = mock_astream

        await agente.get_response_by_streaming(agente.chatinput, "Chat")

        agente.sse_handler.send_event.assert_called()

    @pytest.mark.asyncio
    async def test_get_response_by_streaming_object_message(self):
        """Testa streaming com mensagem como objeto."""
        agente = self._criar_agente()

        mock_message = MagicMock()
        mock_message.content = "resposta teste"

        async def mock_astream(state, config):
            yield {"Call_LLM": {"messages": [mock_message]}}

        agente.graph = MagicMock()
        agente.graph.astream = mock_astream

        await agente.get_response_by_streaming(agente.chatinput, "Chat")

        agente.sse_handler.send_event.assert_called()

    @pytest.mark.asyncio
    async def test_get_response_by_streaming_com_historico(self):
        """Testa streaming atualizando historico."""
        agente = self._criar_agente()
        agente.historico = []

        async def mock_astream(state, config):
            yield {"Call_LLM": {"messages": [{"content": "resposta"}]}}

        agente.graph = MagicMock()
        agente.graph.astream = mock_astream

        await agente.get_response_by_streaming(agente.chatinput, "Chat")

        assert len(agente.historico) > 0

    # Testes de tratamento de erros
    @pytest.mark.asyncio
    async def test_get_response_by_streaming_rate_limit_error(self):
        """Testa tratamento de RateLimitError."""
        agente = self._criar_agente()

        async def mock_astream(state, config):
            error = RateLimitError("Error code: 429 - {'message': 'rate limited'}")
            raise error

        agente.graph = MagicMock()
        agente.graph.astream = mock_astream

        await agente.get_response_by_streaming(agente.chatinput, "Chat")

        agente.sse_handler.send_end_step.assert_called()
        agente.sse_handler.send_stop_stream.assert_called()

    @pytest.mark.asyncio
    async def test_get_response_by_streaming_generic_error(self):
        """Testa tratamento de erro genérico."""
        agente = self._criar_agente()

        async def mock_astream(state, config):
            raise Exception("Erro genérico")

        agente.graph = MagicMock()
        agente.graph.astream = mock_astream

        await agente.get_response_by_streaming(agente.chatinput, "Chat")

        agente.sse_handler.send_end_step.assert_called()
        agente.sse_handler.send_stop_stream.assert_called()

    # Testes de métodos passthrough (delegação)
    def test_inicializacao_atributos_basicos(self):
        """Testa que todos os atributos básicos são inicializados."""
        agente = self._criar_agente()

        assert agente.chat_id is not None
        assert agente.chatinput is not None
        assert agente.agent is not None
        assert agente.app_origem == "test"
        assert agente.token is not None
        assert agente.sse_handler is not None

    def test_propriedades_herdadas(self):
        """Testa propriedades herdadas do objeto."""
        agente = self._criar_agente()

        assert hasattr(agente, "_get_state_class")
        assert hasattr(agente, "_get_checkpoint_dto")
        assert hasattr(agente, "_get_checkpoint_config")
        assert hasattr(agente, "_build_graph")
        assert hasattr(agente, "config_graph")
        assert hasattr(agente, "send_response")
        assert hasattr(agente, "get_response_by_streaming")
        assert hasattr(agente, "_prepara_prompt")
