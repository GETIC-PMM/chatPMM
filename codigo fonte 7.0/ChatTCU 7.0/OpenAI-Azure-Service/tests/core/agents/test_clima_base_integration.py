from unittest.mock import AsyncMock, MagicMock, patch

from src.core.agents.clima_brasil.clima_brasil import ClimaBrasil
from src.core.agents.clima_brasil.clima_brasil_state import ClimaBrasilState
from src.core.agents.climate_scanner.climate_scanner import ClimateScanner
from src.core.agents.climate_scanner.climate_scanner_state import ClimateScannerState
from src.domain.agent import Agent
from src.domain.schemas import ChatGptInput
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from tests.util.mock_objects import MockObjects


class TestClimaBaseAgentActionsViaIntegration:
    """Testes de integração para clima_base_agent_actions via ClimaBrasil e ClimateScanner."""

    def _criar_brasil(self):
        """Helper para criar instância de ClimaBrasil."""
        mock_chatinput = MagicMock(spec=ChatGptInput)
        mock_chatinput.prompt_usuario = "teste"
        mock_chatinput.parametro_modelo_llm = "gpt-4"
        mock_chatinput.checkpoint_id = None
        mock_chatinput.correlacao_chamada_id = None

        mock_agent = MagicMock(spec=Agent)
        mock_sse_handler = MagicMock(spec=EventSseStreamHandler)
        mock_sse_handler.send_start_step = AsyncMock()
        mock_sse_handler.send_event = AsyncMock()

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

    def _criar_scanner(self):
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

    # Testes de _fix_current_item_in_state
    def test_fix_current_item_brasil_basico(self):
        """Testa _fix_current_item_in_state em ClimaBrasil."""
        agente = self._criar_brasil()
        estado = ClimaBrasilState(
            item_to_process=["item1"],
            item_processed=[],
            current_item=None,
        )

        resultado = agente._fix_current_item_in_state(estado)
        assert resultado.chat_id == "chat_test"

    def test_fix_current_item_scanner_basico(self):
        """Testa _fix_current_item_in_state em ClimateScanner."""
        agente = self._criar_scanner()
        estado = ClimateScannerState(
            item_to_process=["item1"],
            item_processed=[],
            current_item=None,
        )

        resultado = agente._fix_current_item_in_state(estado)
        assert resultado.chat_id == "chat_test"

    def test_fix_current_item_com_processados(self):
        """Testa _fix_current_item com itens processados."""
        agente = self._criar_brasil()
        estado = ClimaBrasilState(
            item_to_process=["item2"],
            item_processed=["item1"],
            current_item="item1",
        )

        resultado = agente._fix_current_item_in_state(estado)
        assert isinstance(resultado, ClimaBrasilState)

    def test_fix_current_item_vazio(self):
        """Testa _fix_current_item com listas vazias."""
        agente = self._criar_brasil()
        estado = ClimaBrasilState(
            item_to_process=[],
            item_processed=[],
            current_item=None,
        )

        resultado = agente._fix_current_item_in_state(estado)
        assert resultado.chat_id == "chat_test"

    def test_fix_current_item_com_multiplos_componentes(self):
        """Testa _fix_current_item com componentes e eixos."""
        agente = self._criar_brasil()
        estado = ClimaBrasilState(
            axis_to_process=["A", "B"],
            axis_processed=[],
            componente_to_process=["A1"],
            component_processed=[],
            item_to_process=["A1_1"],
            item_processed=[],
            current_item="A1_1",
        )

        resultado = agente._fix_current_item_in_state(estado)
        assert resultado.chat_id == "chat_test"

    # Testes de goto_axis_to_analyse_or_end
    def test_goto_axis_com_proximo_eixo(self):
        """Testa goto_axis_to_analyse_or_end com próximo eixo."""
        agente = self._criar_brasil()
        estado = ClimaBrasilState(
            axis_to_process=["A", "B"],
            axis_processed=[],
        )

        resultado = agente.goto_axis_to_analyse_or_end(estado)
        assert isinstance(resultado, str)

    def test_goto_axis_sem_proximos(self):
        """Testa goto_axis_to_analyse_or_end sem próximos eixos."""
        agente = self._criar_brasil()
        estado = ClimaBrasilState(
            axis_to_process=[],
            axis_processed=["A", "B"],
        )

        resultado = agente.goto_axis_to_analyse_or_end(estado)
        assert isinstance(resultado, str)

    # Testes de goto_new_item
    def test_goto_new_item_com_itens(self):
        """Testa goto_new_item com itens para processar."""
        agente = self._criar_brasil()
        estado = ClimaBrasilState(
            item_to_process=["item1", "item2"],
            item_processed=[],
            current_item="item1",
        )

        resultado = agente.goto_new_item(estado)
        assert resultado is not None

    def test_goto_new_item_sem_itens(self):
        """Testa goto_new_item sem itens."""
        agente = self._criar_brasil()
        estado = ClimaBrasilState(
            item_to_process=[],
            item_processed=["item1"],
            current_item=None,
        )

        resultado = agente.goto_new_item(estado)
        assert resultado is not None

    # Testes de atributos
    def test_summarize_handler_existe(self):
        """Testa que summarize_handler está inicializado."""
        agente = self._criar_brasil()
        assert agente.summarize_handler is not None

    def test_clima_actions_existe(self):
        """Testa que clima_actions está inicializado."""
        agente = self._criar_brasil()
        assert agente.clima_actions is not None

    def test_mongo_atributo_brasil(self):
        """Testa que mongo está disponível em ClimaBrasil."""
        agente = self._criar_brasil()
        assert agente.mongo is not None

    def test_azb_atributo_brasil(self):
        """Testa que azb está disponível em ClimaBrasil."""
        agente = self._criar_brasil()
        assert agente.azb is not None

    def test_mongo_atributo_scanner(self):
        """Testa que mongo está disponível em ClimateScanner."""
        agente = self._criar_scanner()
        assert agente.mongo is not None

    def test_azb_atributo_scanner(self):
        """Testa que azb está disponível em ClimateScanner."""
        agente = self._criar_scanner()
        assert agente.azb is not None
