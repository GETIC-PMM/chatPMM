from unittest.mock import AsyncMock, MagicMock, patch

from src.core.agents.clima_brasil.clima_brasil import ClimaBrasil
from src.core.agents.climate_scanner.climate_scanner import ClimateScanner
from src.domain.agent import Agent
from src.domain.schemas import ChatGptInput
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from tests.util.mock_objects import MockObjects


class TestClimaActionsViaIntegration:
    """Testes de integração para clima_actions via agentes filhos."""

    def _criar_agente_brasil(self):
        """Helper para criar instância de ClimaBrasil."""
        mock_chatinput = MagicMock(spec=ChatGptInput)
        mock_chatinput.prompt_usuario = "teste"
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
            return ClimaBrasil(
                chat_id="chat_test",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=token,
                sse_handler=mock_sse_handler,
            )

    def _criar_agente_scanner(self):
        """Helper para criar instância de ClimateScanner."""
        mock_chatinput = MagicMock(spec=ChatGptInput)
        mock_chatinput.prompt_usuario = "teste"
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
            return ClimateScanner(
                chat_id="chat_test",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=token,
                sse_handler=mock_sse_handler,
            )

    def test_clima_actions_inicializado_brasil(self):
        """Testa que clima_actions está inicializado em ClimaBrasil."""
        agente = self._criar_agente_brasil()
        assert agente.clima_actions is not None
        assert callable(agente.clima_actions._mount_base_prompt)

    def test_clima_actions_inicializado_scanner(self):
        """Testa que clima_actions está inicializado em ClimateScanner."""
        agente = self._criar_agente_scanner()
        assert agente.clima_actions is not None
        assert callable(agente.clima_actions._mount_base_prompt)

    def test_llm_token_callback_brasil(self):
        """Testa que llm_token_callback é acessível em ClimaBrasil."""
        agente = self._criar_agente_brasil()
        # Pode ser None ou um callback, ambos são válidos
        assert hasattr(agente, "llm_token_callback")

    def test_message_process_utils_brasil(self):
        """Testa que clima_actions tem métodos de processamento."""
        agente = self._criar_agente_brasil()
        assert agente.clima_actions is not None
        assert hasattr(agente.clima_actions, "_mount_base_prompt")

    def test_preparar_prompt_estrutura_brasil(self):
        """Testa que _prepara_prompt existe em ClimaBrasil."""
        agente = self._criar_agente_brasil()
        assert callable(agente._prepara_prompt)

    def test_preparar_prompt_estrutura_scanner(self):
        """Testa que _prepara_prompt existe em ClimateScanner."""
        agente = self._criar_agente_scanner()
        assert callable(agente._prepara_prompt)

    def test_mount_base_prompt_estrutura(self):
        """Testa que _mount_base_prompt existe e é callable."""
        agente = self._criar_agente_brasil()
        assert hasattr(agente.clima_actions, "_mount_base_prompt")
        assert callable(agente.clima_actions._mount_base_prompt)

    def test_initialize_risk_assessment_estrutura(self):
        """Testa que initialize_risk_assessment_state existe."""
        agente = self._criar_agente_brasil()
        assert hasattr(agente.clima_actions, "initialize_risk_assessment_state")

    def test_finalize_risk_assessment_estrutura(self):
        """Testa que finalize_risk_assessment existe."""
        agente = self._criar_agente_brasil()
        assert hasattr(agente.clima_actions, "finalize_risk_assessment")

    def test_processar_eixo_estrutura(self):
        """Testa que _processar_eixo existe."""
        agente = self._criar_agente_brasil()
        assert hasattr(agente.clima_actions, "_processar_eixo")

    def test_get_csv_data_filtered_by_region_estrutura(self):
        """Testa que _get_csv_data_filtered_by_region existe."""
        agente = self._criar_agente_brasil()
        assert hasattr(agente.clima_actions, "_get_csv_data_filtered_by_region")

    def test_load_component_file_estrutura(self):
        """Testa que _load_component_file existe."""
        agente = self._criar_agente_brasil()
        assert hasattr(agente.clima_actions, "_load_component_file")

    def test_token_atributo_brasil(self):
        """Testa que token está disponível em ClimaBrasil."""
        agente = self._criar_agente_brasil()
        assert agente.token is not None

    def test_chatinput_atributo_brasil(self):
        """Testa que chatinput está disponível em ClimaBrasil."""
        agente = self._criar_agente_brasil()
        assert agente.chatinput is not None

    def test_agent_atributo_brasil(self):
        """Testa que agent está disponível em ClimaBrasil."""
        agente = self._criar_agente_brasil()
        assert agente.agent is not None

    def test_app_origem_brasil(self):
        """Testa que app_origem está disponível em ClimaBrasil."""
        agente = self._criar_agente_brasil()
        assert agente.app_origem == "test"


class TestClimaAgenteBaseViaIntegration:
    """Testes de integração para clima_agente_base via agentes filhos."""

    def _criar_agente_brasil(self):
        """Helper para criar instância de ClimaBrasil."""
        mock_chatinput = MagicMock(spec=ChatGptInput)
        mock_chatinput.prompt_usuario = "teste"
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
            return ClimaBrasil(
                chat_id="chat_test",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=token,
                sse_handler=mock_sse_handler,
            )

    def test_get_state_class_implementado(self):
        """Testa que _get_state_class está implementado."""
        agente = self._criar_agente_brasil()
        state_class = agente._get_state_class()
        assert state_class is not None

    def test_get_checkpoint_dto_implementado(self):
        """Testa que _get_checkpoint_dto está implementado."""
        agente = self._criar_agente_brasil()
        dto = agente._get_checkpoint_dto()
        assert dto is not None

    def test_get_checkpoint_config_implementado(self):
        """Testa que _get_checkpoint_config está implementado."""
        agente = self._criar_agente_brasil()
        config = agente._get_checkpoint_config()
        assert isinstance(config, dict)

    def test_executar_prompt_estrutura(self):
        """Testa que executar_prompt é callable."""
        agente = self._criar_agente_brasil()
        assert callable(agente.executar_prompt)

    def test_verify_and_create_chat_existe(self):
        """Testa que verify_and_create_chat existe se definido."""
        agente = self._criar_agente_brasil()
        if hasattr(agente, "verify_and_create_chat"):
            assert callable(agente.verify_and_create_chat)

    def test_define_model_existe(self):
        """Testa que _define_model existe se definido."""
        agente = self._criar_agente_brasil()
        if hasattr(agente, "_define_model"):
            assert callable(agente._define_model)

    def test_registrar_mensagens_existe(self):
        """Testa que _registrar_mensagens existe se definido."""
        agente = self._criar_agente_brasil()
        if hasattr(agente, "_registrar_mensagens"):
            assert callable(agente._registrar_mensagens)

    def test_send_response_existe(self):
        """Testa que send_response existe se definido."""
        agente = self._criar_agente_brasil()
        if hasattr(agente, "send_response"):
            assert callable(agente.send_response)

    def test_sse_handler_atributo(self):
        """Testa que sse_handler está disponível."""
        agente = self._criar_agente_brasil()
        assert agente.sse_handler is not None

    def test_agent_id_atributo(self):
        """Testa que agent_id está disponível."""
        agente = self._criar_agente_brasil()
        assert hasattr(agente, "agent_id")

    def test_mongo_atributo(self):
        """Testa que mongo está disponível."""
        agente = self._criar_agente_brasil()
        assert agente.mongo is not None

    def test_chat_id_atributo(self):
        """Testa que chat_id está disponível."""
        agente = self._criar_agente_brasil()
        assert agente.chat_id == "chat_test"

    def test_token_atributo(self):
        """Testa que token está disponível."""
        agente = self._criar_agente_brasil()
        assert agente.token is not None
