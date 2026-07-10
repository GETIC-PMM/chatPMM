import logging
from typing import Any, Dict, List

from cachetools import TTLCache
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import BaseMessage
from langchain_core.outputs import LLMResult
from opentelemetry import trace

from src.domain.schemas import ChatTokenResponse
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


token_cache = TTLCache(maxsize=1000, ttl=60)
token_cache_count = TTLCache(maxsize=1000, ttl=60)


class TokenStatsCallback(BaseCallbackHandler):
    def __init__(self, verbose, modelo, chave):
        super().__init__()
        self._modelo: dict[str, str | int] = modelo
        self._tokens: ChatTokenResponse = ChatTokenResponse()
        self._chave = chave
        self._verbose = verbose

    def _set_gen_ai_attributes(self) -> None:
        """Seta os atributos gen_ai.* no span atual."""
        deployment = self._modelo.get("deployment_name", "unknown")
        try:
            current_span = trace.get_current_span()
            if current_span and current_span.is_recording():
                current_span.set_attribute("gen_ai.request.model", deployment)
                current_span.set_attribute("gen_ai.response.model", deployment)
        except Exception:
            # Ignora erros de tracing para não impactar o fluxo principal
            pass

    def on_llm_start(
        self, serialized: Dict[str, Any], prompts: List[str], **kwargs: Any
    ) -> None:
        """Chamado quando um LLM padrão inicia (ex: completion models)."""
        self._set_gen_ai_attributes()

    def on_chat_model_start(
        self,
        serialized: Dict[str, Any],
        messages: List[List[BaseMessage]],
        **kwargs: Any,
    ) -> None:
        """Chamado quando um Chat Model inicia (ex: ChatBedrockConverse, AzureChatOpenAI)."""
        self._set_gen_ai_attributes()

    def on_llm_end(self, response: LLMResult, **kwargs):
        self._extrair_contator_tokens(response)

    def _extrair_contator_tokens(self, response: LLMResult):
        logger.info(Bcolors.string_bold_blue(">> Extraindo tokens do LLMResult..."))

        fornecedora = self._modelo["fornecedora"]
        self._tokens = ChatTokenResponse()

        if fornecedora in ["AWS"]:
            usages = [
                item.message.usage_metadata
                for generation in response.generations
                for item in generation
                if item.message.usage_metadata is not None
            ]
            for usage in usages:
                self._tokens.completion_tokens += usage.get("input_tokens", 0)
                self._tokens.prompt_tokens += usage.get("output_tokens", 0)
                self._tokens.total_tokens += usage.get("total_tokens", 0)

        if fornecedora in ["VERTEXAI"]:
            usages = [
                item.message.usage_metadata
                for generation in response.generations
                for item in generation
                if item.message.usage_metadata is not None
            ]
            for usage in usages:
                self._tokens.completion_tokens += usage.get("input_tokens", 0)
                self._tokens.prompt_tokens += usage.get("output_tokens", 0)
                self._tokens.total_tokens += usage.get("total_tokens", 0)
                self._tokens.reasoning_tokens += usage.get(
                    "output_token_details", {}
                ).get("reasoning", 0)

        if (
            fornecedora in ["AZURE"] and response
            # and response.llm_output
            # and "token_usage" in response.llm_output
        ):
            tok = (
                response.llm_output.get("token_usage", {})
                if response.llm_output
                else None
            )

            if not tok:
                logger.info(
                    Bcolors.string_bold_red(
                        ">> token_usage não encontrado em llm_output, tentando extrair do message..."
                    )
                )

                msg = (
                    response.generations[0][0].message
                    if response
                    and response.generations
                    and len(response.generations) > 0
                    and len(response.generations[0]) > 0
                    else None
                )

                tok = getattr(msg, "token_usage", {})

            self._tokens = ChatTokenResponse(
                completion_tokens=tok.get("completion_tokens", 0),
                prompt_tokens=tok.get("prompt_tokens", 0),
                total_tokens=tok.get("total_tokens", 0),
                reasoning_tokens=tok.get("completion_tokens_details", {}).get(
                    "reasoning_tokens", 0
                ),
            )

        tc = token_cache.setdefault(self._chave, ChatTokenResponse())
        tc.completion_tokens += self._tokens.completion_tokens
        tc.prompt_tokens += self._tokens.prompt_tokens
        tc.total_tokens += self._tokens.total_tokens
        tc.reasoning_tokens += self._tokens.reasoning_tokens
        token_cache[self._chave] = tc

        token_cache_count[self._chave] = (
            token_cache_count.setdefault(self._chave, 0) + 1
        )

        if self._verbose:
            logger.info(Bcolors.string_bold_green(">> Tokens extraídos <<"))
            logger.info(Bcolors.string_bold_blue(f"{self._tokens}"))
            logger.info(Bcolors.string_bold_green(">> Tokens acomulados <<"))
            logger.info(
                Bcolors.string_bold_blue(
                    f"TC: {self._chave} ({token_cache_count.get(self._chave, 0)})-> {tc}"
                )
            )

    def get_tokens(self) -> ChatTokenResponse:
        return token_cache.get(self._chave)

    def get_chave(self) -> str:
        return self._chave
