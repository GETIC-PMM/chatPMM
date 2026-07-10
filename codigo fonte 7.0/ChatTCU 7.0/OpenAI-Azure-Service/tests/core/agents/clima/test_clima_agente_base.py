from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.agents.clima.clima_agente_base import ClimaAgenteBase
from src.core.agents.clima_brasil.clima_brasil import ClimaBrasil
from src.domain.agent import Agent
from src.domain.schemas import ChatGptInput
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from tests.util.mock_objects import MockObjects


@pytest.fixture
def mock_chatinput():
    """Cria um mock de ChatGptInput para testes."""
    chatinput = MagicMock(spec=ChatGptInput)
    chatinput.prompt_usuario = "Iniciar análise de risco"
    chatinput.parametro_modelo_llm = "gpt-4"
    chatinput.stream = True
    chatinput.correlacao_chamada_id = None
    return chatinput


@pytest.fixture
def mock_agent():
    """Cria um mock de Agent para testes."""
    agent = MagicMock(spec=Agent)
    agent.id = "CLIMA_BASE_001"
    return agent


@pytest.fixture
def mock_sse_handler():
    """Cria um mock de EventSseStreamHandler para testes."""
    handler = MagicMock(spec=EventSseStreamHandler)
    handler.send_start_step = AsyncMock()
    handler.send_event = AsyncMock()
    handler.send_stop_stream = AsyncMock()
    return handler


class TestClimaAgenteBase:
    """Testes para a classe base abstrata do agente Clima."""

    def test_inicializacao_base_agent(
        self, mock_chatinput, mock_agent, mock_sse_handler
    ):
        """Testa inicialização básica do agente Clima."""
        token = MockObjects.mock_token

        with patch("src.domain.llm.base.llm_base.LLMBase.__init__", return_value=None):
            agente_base = ClimaAgenteBase(
                chat_id="chat_123",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test_app",
                token=token,
                sse_handler=mock_sse_handler,
                client_app_header="test-client",
                agent_id="CLIMA_AGENTE",
            )

            assert agente_base.chat_id == "chat_123"
            assert agente_base.agent_id == "CLIMA_AGENTE"
            assert agente_base.app_origem == "test_app"
            assert agente_base.token == token
            assert agente_base.sse_handler == mock_sse_handler
            assert agente_base.llm is None
            assert agente_base.graph is None

    def test_get_state_class_nao_implementado(
        self, mock_chatinput, mock_agent, mock_sse_handler
    ):
        """Testa que _get_state_class deve ser implementado por subclasses."""
        token = MockObjects.mock_token

        with patch("src.domain.llm.base.llm_base.LLMBase.__init__", return_value=None):
            agente_base = ClimaAgenteBase(
                chat_id="chat_123",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test_app",
                token=token,
                sse_handler=mock_sse_handler,
                agent_id="CLIMA_AGENTE",
            )

            with pytest.raises(NotImplementedError):
                agente_base._get_state_class()

    def test_get_checkpoint_dto_nao_implementado(
        self, mock_chatinput, mock_agent, mock_sse_handler
    ):
        """Testa que _get_checkpoint_dto deve ser implementado por subclasses."""
        token = MockObjects.mock_token

        with patch("src.domain.llm.base.llm_base.LLMBase.__init__", return_value=None):
            agente_base = ClimaAgenteBase(
                chat_id="chat_123",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test_app",
                token=token,
                sse_handler=mock_sse_handler,
                agent_id="CLIMA_AGENTE",
            )

            with pytest.raises(NotImplementedError):
                agente_base._get_checkpoint_dto()

    def test_get_checkpoint_config_nao_implementado(
        self, mock_chatinput, mock_agent, mock_sse_handler
    ):
        """Testa que _get_checkpoint_config deve ser implementado por subclasses."""
        token = MockObjects.mock_token

        with patch("src.domain.llm.base.llm_base.LLMBase.__init__", return_value=None):
            agente_base = ClimaAgenteBase(
                chat_id="chat_123",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test_app",
                token=token,
                sse_handler=mock_sse_handler,
                agent_id="CLIMA_AGENTE",
            )

            with pytest.raises(NotImplementedError):
                agente_base._get_checkpoint_config()

    def test_configuracao_parametros_customizados(
        self, mock_chatinput, mock_agent, mock_sse_handler
    ):
        """Testa configuração com parâmetros customizados."""
        token = MockObjects.mock_token

        with patch("src.domain.llm.base.llm_base.LLMBase.__init__", return_value=None):
            agente_base = ClimaAgenteBase(
                chat_id="chat_456",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="producao",
                token=token,
                sse_handler=mock_sse_handler,
                client_app_header="custom-header",
                agent_id="CUSTOM_AGENT",
                parametro_extra="valor_extra",
            )

            assert agente_base.client_app_header == "custom-header"
            assert agente_base.agent_id == "CUSTOM_AGENT"
            assert agente_base.kwargs["parametro_extra"] == "valor_extra"

    def test_propriedades_inicializadas_corretamente(
        self, mock_chatinput, mock_agent, mock_sse_handler
    ):
        """Testa que todas as propriedades são inicializadas corretamente."""
        token = MockObjects.mock_token

        with patch("src.domain.llm.base.llm_base.LLMBase.__init__", return_value=None):
            agente_base = ClimaAgenteBase(
                chat_id="chat_789",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test_app",
                token=token,
                sse_handler=mock_sse_handler,
            )

            assert agente_base.llm is None
            assert agente_base.llm_token_callback is None
            assert agente_base.draw_graph is False
            assert agente_base.graph is None


# Helper para criar instância de ClimaBrasil com mocks mínimos
def criar_agente_exemplo(chat_id: str = "chat_test"):
    """Cria uma instância de ClimaBrasil com os mocks necessários para os testes.

    Retorna:
        ClimaBrasil: instância pronta para uso em testes assíncronos.
    """
    mock_chatinput = MagicMock(spec=ChatGptInput)
    mock_chatinput.prompt_usuario = "Brasil"
    mock_chatinput.parametro_modelo_llm = "gpt-4"
    mock_chatinput.checkpoint_id = None
    mock_chatinput.imagens = []  # garantir atributo esperado por _registrar_mensagens
    mock_chatinput.correlacao_chamada_id = None

    mock_agent = MagicMock(spec=Agent)
    mock_agent.id = "CLIMA_BASE_001"
    mock_agent.msg_sistema = None  # atributo acessado por message utils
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
        agente = ClimaBrasil(
            chat_id=chat_id,
            chatinput=mock_chatinput,
            agent=mock_agent,
            app_origem="test",
            token=token,
            sse_handler=mock_sse_handler,
        )
        # Evitar chamada externa ao buscar chat por padrão
        agente.verify_and_create_chat = AsyncMock(return_value="Chat")
    return agente


@pytest.mark.asyncio
async def test_config_graph_retornos_e_estrutura():
    """Verifica retorno e estrutura de 'state' e 'config_graph' gerados por config_graph()."""
    agente = criar_agente_exemplo("chat_123")

    state, config_graph = await agente.config_graph()

    assert isinstance(state, dict)
    assert isinstance(config_graph, dict)
    assert state["chat_id"] == "chat_123"
    assert config_graph["recursion_limit"] == 1000
    assert state["usuario"] == agente.token.login


@pytest.mark.asyncio
async def test_prepara_prompt_sem_message_process_utils_retorna_none():
    """Se 'message_process_utils' não estiver definido, _prepara_prompt deve retornar None."""
    agente = criar_agente_exemplo()

    # Não define message_process_utils e neutraliza a ação adicional que exige 'modelo'
    if hasattr(agente, "_acoes_ao_preparar_prompt"):
        # substituir por uma função noop para evitar dependências de 'modelo' durante o teste
        agente._acoes_ao_preparar_prompt = lambda *args, **kwargs: None

    resultado = await agente._prepara_prompt()

    assert resultado is None


@pytest.mark.asyncio
async def test_prepara_prompt_chama_create_e_acoes_quando_existem():
    """Quando 'message_process_utils' e '_acoes_ao_preparar_prompt' existem, ambos são chamados."""
    agente = criar_agente_exemplo()

    agente.message_process_utils = MagicMock()
    agente.message_process_utils.create_mensagem = MagicMock(return_value=MagicMock())
    agente.modelo = "gpt-4"
    agente.historico = []
    agente._acoes_ao_preparar_prompt = MagicMock()

    resultado = await agente._prepara_prompt()

    agente.message_process_utils.create_mensagem.assert_called_once()
    agente._acoes_ao_preparar_prompt.assert_called_once_with(
        agente.chatinput, agente.agent
    )
    assert resultado is not None


@pytest.mark.asyncio
async def test_executar_prompt_delega_e_chama_callbacks():
    """Verifica que executar_prompt delega corretamente e chama os callbacks opcionais."""
    agente = criar_agente_exemplo()

    agente.verify_and_create_chat = AsyncMock(return_value="Meu Chat")
    agente._prepara_prompt = AsyncMock()
    agente.send_response = AsyncMock(return_value=None)
    # garantir que o registrar de mensagens não execute a implementação real
    agente._registrar_mensagens = AsyncMock()

    await agente.executar_prompt()

    agente.verify_and_create_chat.assert_called_once()
    agente._prepara_prompt.assert_called_once()
    agente.send_response.assert_called_once()


@pytest.mark.asyncio
async def test_executar_prompt_chama_define_model_e_registrar_mensagens_quando_presentes():
    """Se '_define_model' e '_registrar_mensagens' estiverem presentes, devem ser invocados."""
    agente = criar_agente_exemplo()

    agente._define_model = MagicMock()
    agente._registrar_mensagens = AsyncMock()
    agente._prepara_prompt = AsyncMock()
    agente.send_response = AsyncMock(return_value=None)

    await agente.executar_prompt()

    agente._define_model.assert_called_once_with(
        arg_model=agente.chatinput.parametro_modelo_llm
    )
    agente._registrar_mensagens.assert_called_once()
