import re

from overrides import override

from src.core.agents.clima.clima_base_agent_actions import ClimaBaseAgentActions
from src.core.agents.climate_scanner.climate_scanner_state import ClimateScannerState
from src.core.tools.pdf_processing_async import log_memory_usage


class ClimateScannerActions(ClimaBaseAgentActions):
    """
    Classe de actions para o agente Climate Scanner.
    Herda toda a funcionalidade consolidada de ClimaBaseAgentActions.
    Mantém compatibilidade retroativa com código que importa ClimateScannerActions.
    Define métodos específicos de Climate Scanner quando necessário.
    """

    def _extrair_nomes_evidencias(self, prompt: str) -> list[str]:
        """
        Extrai nomes de evidências do prompt original.
        Exemplo simples: captura strings que terminam com .pdf (case insensitive).
        Este método é específico do Climate Scanner.
        """
        nomes = re.findall(r"([^\s]+\.pdf)", prompt, re.IGNORECASE)
        return list(set(nomes))

    async def _call_llm(self, state: ClimateScannerState):
        """Sobrescreve o _call_llm adicionando log específico de memória."""
        log_memory_usage("*************CALL_LLM****************")
        return await super()._call_llm(state)

    @override
    async def _prepara_prompt(self):
        """Método específico de Climate Scanner para preparação de prompt."""
        self.msg = self.message_process_utils.create_mensagem(
            chat_id=self.chat_id,
            chatinput=self.chatinput,
            agent=self.agent,
            modelo=self.modelo,
            historico=self.historico,
        )
        self._acoes_ao_preparar_prompt(self.chatinput, self.agent)
        return self.msg
