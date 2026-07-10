import asyncio
import logging
import traceback
from typing import Any, Optional

from langchain.schema import LLMResult
from langchain_core.callbacks import AsyncCallbackHandler

from src.core.callbacks.chattcu_base_callback import ChatTCUBaseCallbackHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.service.quota_service import update_quota

logger = logging.getLogger(__name__)


class QuotaCallback(ChatTCUBaseCallbackHandler, AsyncCallbackHandler):
    def __init__(
        self, model: Any, login: Optional[str] = None, prompt: Optional[str] = None
    ):
        super().__init__()
        self.model = model
        self.prompt = prompt
        self.login = login

    def set_prompt(self, prompt):
        self.prompt = prompt

    def set_login(self, login: str):
        self.login = login

    async def _log_and_update_quota(self, resposta: str) -> None:
        if self.model and (
            "claude" in self.model["deployment_name"]
            or "deepseek" in self.model["deployment_name"]
            or "gemini" in self.model["deployment_name"]
        ):
            Bcolors.print_bold_pink(
                f"Atualizando quota para o modelo {self.model['deployment_name']} e login {self.login}"
            )
            try:
                await update_quota(
                    self.login,
                    self.prompt,
                    resposta,
                    self.model["deployment_name"],
                )
                logger.info("Enviada request de quota update")
            except Exception as erro:
                traceback.print_exc()
                logger.error(
                    f"Não foi possível enviar request de update para a API de Quotas: {erro}"
                )

    async def on_llm_end(self, response: LLMResult, **kwargs: Any) -> None:
        try:
            resposta = response.generations[0][0].text
            reasoning_content = self._extrair_reasoning(response)

            # se houver conteúdo de raciocínio, adicioná-lo à resposta para a atualização de quota
            if reasoning_content:
                resposta = reasoning_content + "\n" + resposta

            # se houver resposta, registrá-la e atualizar a quota
            if resposta and len(resposta.strip()) > 0:
                # executar a atualização de quota assincronamente em thread separado
                _ = asyncio.create_task(self._log_and_update_quota(resposta))

        except Exception as e:
            traceback.print_exc()
            logger.error(f"Erro ao processar on_llm_end: {e}")
