import json
import logging
import time
from typing import Any, List

from langchain.callbacks import AsyncIteratorCallbackHandler
from langchain.schema import LLMResult
from langchain_core.outputs import ChatGenerationChunk, GenerationChunk

from src.core.callbacks.chattcu_base_callback import ChatTCUBaseCallbackHandler
from src.domain.llm.util.util import filtrar_trechos_utilizados
from src.domain.mensagem import Mensagem, WebSearchMetadata
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


class ChatAsyncIteratorCallbackHandler(
    ChatTCUBaseCallbackHandler, AsyncIteratorCallbackHandler
):
    def __init__(self, chat_id: str, msg: List[Mensagem], acao, model: Any):
        super().__init__()

        self.chat_id = chat_id
        self.msg = msg
        self.acao = acao
        self.acumulado = ""
        self.acumuladochunk = []
        self.msg_sistema = self.msg[0]
        self.msg_resposta = self.msg[len(self.msg) - 1]
        self.inicio = time.time()
        self.is_tool_call = None
        self.is_with_tools = None
        self.model = model
        self.prompt = None
        self.call_count = 0
        self.accumulated_reasoning = ""
        self.reasoning_finalizado = False
        self.persistido = False

    def set_prompt(self, prompt):
        self.prompt = prompt

    async def on_llm_start(self, *args, **kwargs) -> None:
        logger.info(f"## LLM iniciado com modelo {self.model['deployment_name']} ##")
        await super().on_llm_start(*args, **kwargs)

    async def on_llm_new_token(
        self,
        token: str,
        chunk: GenerationChunk | ChatGenerationChunk | None = None,
        **kwargs: Any,
    ) -> None:
        token = self._processar_token(token)
        self.acumulado += token

        reasoning_content = self._processar_chunk(chunk)

        self._atualizar_trechos_utilizados()

        if reasoning_content:
            token = json.dumps({"raciocinio": reasoning_content})

        await super().on_llm_new_token(token, **kwargs)

    def _processar_token(self, token: str) -> str:
        if isinstance(token, List) and len(token) > 0 and "text" in token[0]:
            return token[0]["text"]

        if isinstance(token, List):
            return ""

        return token

    def _processar_chunk(self, chunk):
        if not chunk:
            return None

        self.acumuladochunk.append(chunk)

        reasoning_content = None
        if isinstance(chunk, ChatGenerationChunk):
            if isinstance(chunk.message.content, list):
                reasoning_content = self._extrair_reasoning_content(
                    chunk.message.content
                )

            self._atualizar_reasoning(reasoning_content)
        else:
            logger.info(f"Token (sem reasoning): {self.acumulado}")

        return reasoning_content

    def _atualizar_reasoning(self, reasoning_content):
        if reasoning_content:
            self.accumulated_reasoning += reasoning_content
            self.msg_resposta.raciocinio = reasoning_content
            self.reasoning_finalizado = False
        elif not self.reasoning_finalizado:
            self.reasoning_finalizado = True

    def _atualizar_trechos_utilizados(self):
        arquivos_busca = self.msg_sistema.arquivos_busca
        trechos_utilizados = []

        if arquivos_busca in (
            "Jurisprudência Selecionada",
            "Arquivos",
            "Normativos do TCU",
            "Agp RUDI",
            "Agp Conecta",
        ):
            trechos_utilizados = filtrar_trechos_utilizados(
                self.msg_sistema.trechos, self.acumulado
            )
        elif self.msg_sistema.trechos:
            trechos_utilizados = self.msg_sistema.trechos

        self.msg_resposta.trechos = trechos_utilizados
        self.msg_resposta.arquivos_busca = arquivos_busca

    async def on_llm_end(self, response: LLMResult, **kwargs: Any) -> None:
        logger.info(Bcolors.string_bold_green("## Callback - LLM finalizado ##"))

        reasoning_content = self._extrair_reasoning(response)

        if reasoning_content:
            self.msg_resposta.raciocinio = reasoning_content

        resposta = response.generations[0][0].text

        # caso seja um structured output, a resposta real estará nos argumentos da função ApiResponse
        if (
            not resposta
            and hasattr(response.generations[0][0], "message")
            and response.generations[0][0].message
        ):
            msg = response.generations[0][0].message

            if hasattr(msg, "additional_kwargs") and msg.additional_kwargs:
                msg_kwargs = msg.additional_kwargs
                if (
                    "function_call" in msg_kwargs
                    and "name" in msg_kwargs["function_call"]
                    and "ApiResponse" == msg_kwargs["function_call"]["name"]
                ):
                    resposta = msg_kwargs["function_call"]["arguments"]

        web_search_metadados = (
            response.generations[0][0].message.response_metadata["web_search_metadata"]
            if hasattr(response.generations[0][0], "message")
            and response.generations[0][0].message
            and hasattr(response.generations[0][0].message, "response_metadata")
            and response.generations[0][0].message.response_metadata
            and "web_search_metadata"
            in response.generations[0][0].message.response_metadata
            else None
        )

        razao_parada = await self._get_stop_reason(response)

        await self._processar_resposta(
            resposta,
            razao_parada,
            reasoning_content,
            (
                WebSearchMetadata.model_validate(web_search_metadados)
                if web_search_metadados
                else None
            ),
        )

    async def _processar_resposta(
        self,
        resposta: str,
        razao_parada: str,
        reasoning_content: str | None,
        web_search_metadados: WebSearchMetadata | None = None,
    ) -> None:
        Bcolors.print_color(Bcolors.WARNING, f">> Razão de parada: {razao_parada}")

        if resposta and len(resposta.strip()) > 0:
            if razao_parada and razao_parada.lower() in ["end_turn", "stop"]:
                await self._handle_resposta(
                    self.acumulado if self.acumulado else resposta,
                    reasoning_content,
                    web_search_metadados,
                )
        else:
            self.inicio = time.time()

    async def _handle_resposta(
        self,
        resposta: str,
        raciocinio: str | None,
        web_search_metadados: WebSearchMetadata | None = None,
    ) -> None:
        logger.info(
            Bcolors.string_bold_green("## Executando rotinas de finalização ##")
        )

        self.msg_resposta.conteudo = resposta
        self.msg_resposta.web_search_metadados = web_search_metadados

        if raciocinio:
            self.msg_resposta.raciocinio = raciocinio

        arquivos_busca = self.msg_sistema.arquivos_busca
        trechos_utilizados = self._update_trechos_utilizados(arquivos_busca, resposta)

        self.msg_resposta.trechos = trechos_utilizados
        self.msg_resposta.arquivos_busca = arquivos_busca
        self.msg_resposta.data_atualizacao_base_conhecimento = (
            self.msg_sistema.data_atualizacao_base_conhecimento
        )

        if self.acao and not self.persistido:
            await self.acao(self.chat_id, self.msg)
            self.persistido = True

    def _update_trechos_utilizados(self, arquivos_busca: str, resposta: str) -> List:
        if arquivos_busca in (
            "Jurisprudência Selecionada",
            "Arquivos",
            "Normativos do TCU",
            "Agp RUDI",
            "Agp Conecta",
        ):
            return filtrar_trechos_utilizados(self.msg_sistema.trechos, resposta)

        if self.msg_sistema.trechos:
            return self.msg_sistema.trechos

        return []
