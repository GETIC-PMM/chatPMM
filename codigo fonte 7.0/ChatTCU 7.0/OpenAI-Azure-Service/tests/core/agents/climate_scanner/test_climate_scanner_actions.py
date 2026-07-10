from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.agents.climate_scanner.climate_scanner_actions import (
    ClimateScannerActions,
)
from src.core.agents.climate_scanner.climate_scanner_state import ClimateScannerState


class TestClimateScannerActions:
    """Testes para as ações do agente Climate Scanner."""

    def test_heranca_de_base_agent_actions(self):
        """Testa que ClimateScannerActions herda de ClimaBaseAgentActions."""
        from src.core.agents.clima.clima_base_agent_actions import ClimaBaseAgentActions

        assert issubclass(ClimateScannerActions, ClimaBaseAgentActions)

    def test_climate_scanner_actions_implementation(self):
        """Testa que ClimateScannerActions é um alias de ClimaBaseAgentActions."""
        from src.core.agents.clima.clima_base_agent_actions import ClimaBaseAgentActions

        assert ClimaBaseAgentActions in ClimateScannerActions.__bases__

    def test_climate_scanner_actions_docstring(self):
        """Testa que ClimateScannerActions possui documentação apropriada."""
        assert ClimateScannerActions.__doc__ is not None
        assert "Climate Scanner" in ClimateScannerActions.__doc__


class TestExtrairNomesEvidenciasMetodo:
    """Testes para o método _extrair_nomes_evidencias - extração de PDFs."""

    def test_extrai_um_pdf(self):
        """Testa extração de um PDF."""
        instance = MagicMock(spec=ClimateScannerActions)
        instance._extrair_nomes_evidencias = (
            ClimateScannerActions._extrair_nomes_evidencias.__get__(
                instance, ClimateScannerActions
            )
        )
        resultado = instance._extrair_nomes_evidencias("arquivo.pdf")
        assert "arquivo.pdf" in resultado

    def test_extrai_multiplos_pdfs(self):
        """Testa extração de múltiplos PDFs."""
        instance = MagicMock(spec=ClimateScannerActions)
        instance._extrair_nomes_evidencias = (
            ClimateScannerActions._extrair_nomes_evidencias.__get__(
                instance, ClimateScannerActions
            )
        )
        resultado = instance._extrair_nomes_evidencias("doc1.pdf doc2.pdf doc3.pdf")
        assert len(resultado) == 3

    def test_extrai_case_insensitive(self):
        """Testa case insensitive."""
        instance = MagicMock(spec=ClimateScannerActions)
        instance._extrair_nomes_evidencias = (
            ClimateScannerActions._extrair_nomes_evidencias.__get__(
                instance, ClimateScannerActions
            )
        )
        resultado = instance._extrair_nomes_evidencias("arquivo.PDF documento.Pdf")
        assert len(resultado) == 2

    def test_extrai_sem_pdfs(self):
        """Testa quando não há PDFs."""
        instance = MagicMock(spec=ClimateScannerActions)
        instance._extrair_nomes_evidencias = (
            ClimateScannerActions._extrair_nomes_evidencias.__get__(
                instance, ClimateScannerActions
            )
        )
        resultado = instance._extrair_nomes_evidencias("texto sem pdf")
        assert resultado == []

    def test_extrai_remove_duplicatas(self):
        """Testa remoção de duplicatas."""
        instance = MagicMock(spec=ClimateScannerActions)
        instance._extrair_nomes_evidencias = (
            ClimateScannerActions._extrair_nomes_evidencias.__get__(
                instance, ClimateScannerActions
            )
        )
        resultado = instance._extrair_nomes_evidencias("doc.pdf doc.pdf doc.pdf")
        assert len(resultado) == 1

    def test_extrai_com_espacos(self):
        """Testa com espaços."""
        instance = MagicMock(spec=ClimateScannerActions)
        instance._extrair_nomes_evidencias = (
            ClimateScannerActions._extrair_nomes_evidencias.__get__(
                instance, ClimateScannerActions
            )
        )
        resultado = instance._extrair_nomes_evidencias("   arquivo.pdf   ")
        assert "arquivo.pdf" in resultado

    def test_extrai_vazio(self):
        """Testa com string vazia."""
        instance = MagicMock(spec=ClimateScannerActions)
        instance._extrair_nomes_evidencias = (
            ClimateScannerActions._extrair_nomes_evidencias.__get__(
                instance, ClimateScannerActions
            )
        )
        resultado = instance._extrair_nomes_evidencias("")
        assert resultado == []

    def test_extrai_com_caminho_completo(self):
        """Testa PDF com caminho completo."""
        instance = MagicMock(spec=ClimateScannerActions)
        instance._extrair_nomes_evidencias = (
            ClimateScannerActions._extrair_nomes_evidencias.__get__(
                instance, ClimateScannerActions
            )
        )
        resultado = instance._extrair_nomes_evidencias("/path/to/arquivo.pdf")
        # O regex captura a string até .pdf (não apenas o nome)
        assert len(resultado) > 0 and any(".pdf" in r for r in resultado)


class TestCallLLMMetodo:
    """Testes para o método async _call_llm."""

    @pytest.mark.asyncio
    async def test_call_llm_chama_log_memory(self):
        """Testa que _call_llm chama log_memory_usage com mensagem específica."""
        instance = MagicMock(spec=ClimateScannerActions)

        with patch(
            "src.core.agents.climate_scanner.climate_scanner_actions.log_memory_usage"
        ) as mock_log:
            with patch(
                "src.core.agents.clima.clima_base_agent_actions.ClimaBaseAgentActions._call_llm",
                new_callable=AsyncMock,
                return_value={"status": "ok"},
            ):
                # Bind o método real
                instance._call_llm = ClimateScannerActions._call_llm.__get__(instance)

                estado = ClimateScannerState()
                resultado = await instance._call_llm(estado)

                # Verifica que log foi chamado com mensagem específica
                mock_log.assert_called_with("*************CALL_LLM****************")

    @pytest.mark.asyncio
    async def test_call_llm_retorna_resultado_super(self):
        """Testa que _call_llm retorna resultado do super._call_llm."""
        instance = MagicMock(spec=ClimateScannerActions)
        expected_result = {"status": "ok", "item": "test"}

        with patch(
            "src.core.agents.climate_scanner.climate_scanner_actions.log_memory_usage"
        ):
            with patch(
                "src.core.agents.clima.clima_base_agent_actions.ClimaBaseAgentActions._call_llm",
                new_callable=AsyncMock,
                return_value=expected_result,
            ):
                instance._call_llm = ClimateScannerActions._call_llm.__get__(instance)

                estado = ClimateScannerState()
                resultado = await instance._call_llm(estado)

                assert resultado == expected_result


class TestPreparaPromptMetodo:
    """Testes para o método async _prepara_prompt."""

    @pytest.mark.asyncio
    async def test_prepara_prompt_cria_mensagem(self):
        """Testa que _prepara_prompt cria mensagem."""
        instance = MagicMock(spec=ClimateScannerActions)

        mock_msg = MagicMock()
        instance.message_process_utils = MagicMock()
        instance.message_process_utils.create_mensagem = MagicMock(
            return_value=mock_msg
        )
        instance.chat_id = "chat_123"
        instance.chatinput = MagicMock()
        instance.agent = MagicMock()
        instance.modelo = "gpt-4"
        instance.historico = []
        instance._acoes_ao_preparar_prompt = MagicMock()

        instance._prepara_prompt = ClimateScannerActions._prepara_prompt.__get__(
            instance
        )

        resultado = await instance._prepara_prompt()

        instance.message_process_utils.create_mensagem.assert_called_once_with(
            chat_id="chat_123",
            chatinput=instance.chatinput,
            agent=instance.agent,
            modelo="gpt-4",
            historico=[],
        )
        assert instance.msg == mock_msg

    @pytest.mark.asyncio
    async def test_prepara_prompt_chama_acoes_ao_preparar(self):
        """Testa que _prepara_prompt chama _acoes_ao_preparar_prompt."""
        instance = MagicMock(spec=ClimateScannerActions)

        instance.message_process_utils = MagicMock()
        instance.message_process_utils.create_mensagem = MagicMock()
        instance.chat_id = "chat_123"
        instance.chatinput = MagicMock()
        instance.agent = MagicMock()
        instance.modelo = "gpt-4"
        instance.historico = []
        instance._acoes_ao_preparar_prompt = MagicMock()

        instance._prepara_prompt = ClimateScannerActions._prepara_prompt.__get__(
            instance
        )

        await instance._prepara_prompt()

        instance._acoes_ao_preparar_prompt.assert_called_once_with(
            instance.chatinput, instance.agent
        )

    @pytest.mark.asyncio
    async def test_prepara_prompt_retorna_msg(self):
        """Testa que _prepara_prompt retorna self.msg."""
        instance = MagicMock(spec=ClimateScannerActions)

        mock_msg = MagicMock()
        instance.message_process_utils = MagicMock()
        instance.message_process_utils.create_mensagem = MagicMock(
            return_value=mock_msg
        )
        instance.chat_id = "chat_123"
        instance.chatinput = MagicMock()
        instance.agent = MagicMock()
        instance.modelo = "gpt-4"
        instance.historico = []
        instance._acoes_ao_preparar_prompt = MagicMock()

        instance._prepara_prompt = ClimateScannerActions._prepara_prompt.__get__(
            instance
        )

        resultado = await instance._prepara_prompt()

        assert resultado == mock_msg
