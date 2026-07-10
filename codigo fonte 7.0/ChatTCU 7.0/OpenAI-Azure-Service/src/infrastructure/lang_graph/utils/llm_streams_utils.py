import asyncio
import json
import logging
import traceback
from asyncio import Queue
from http.client import BAD_REQUEST
from typing import AsyncGenerator, List, Optional, Type, Union

import tiktoken
from fastapi.responses import JSONResponse, StreamingResponse
from langchain.schema import BaseMessage, HumanMessage, SystemMessage
from langchain_aws import ChatBedrockConverse
from langchain_community.callbacks import OpenAICallbackHandler
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessageChunk
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from opentelemetry import trace
from pydantic import BaseModel

from src.conf.env import get_configs
from src.core.llm.model_factory import ModelFactory
from src.decorator.timer import timer
from src.domain.llm.base.llm_base_utils import LLMBaseUtils
from src.domain.llm.util.util import (
    filtrar_trechos_utilizados,
    preenche_imagens_b64_trecho_em_lote,
)
from src.domain.mensagem import WebSearchMetadata
from src.domain.schemas import ChatTokenResponse
from src.domain.trecho import Trecho
from src.exceptions import BusinessException
from src.infrastructure.env import MODELOS
from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkResponseDTO,
    ChunkResponseTypeEnum,
    ChunkStatusTypeEnum,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedToken
from src.util.format_utils import format_message_content

configs = get_configs()
logger = logging.getLogger(__name__)


class EventSseStreamHandler:
    """
    Classe para gerenciar a fila de eventos e enviar para o cliente por SSE.

    Essa classe mantém uma *fila de eventos assíncronos*, que são inseridos por diferentes
    fontes unificados na presente fila e enviado para o cliente por meio de um StreamingResponse.

    Pode ser usada dentro do seu contexto de operação e injetada nos objetos ou funções que
    necessitam do gerenciamento dos eventos assíncronos.

    Em 28-05-2025 foi criado a possibilidade de retorno de JSON completo card 3014:
    onde se o cliente solicitar o tipo de conteúdo **application/json**, lhe será fornecidda uma lista
    ao final da execução

    Obs.: **A responsabilidade de encerramento do SSE é do utilizador da classe** (quem a instanciou)
          que deve chamar o método **send_stop_stream** para encerrar a conexão, caso não o faça
          a conexão ficará aberta indefinidamente e pode gerar **leaks de memória**.
    """

    END_OF_STREAM = "==|end-stream-sse|=="

    def __init__(
        self,
        is_accept_applicationjson: Optional[bool] = False,
        include_steps: Optional[bool] = False,
    ):
        self.event_queue = Queue()
        self.event_queue_full_json = Queue()
        self.is_accept_applicationjson = is_accept_applicationjson
        self.include_steps = include_steps

    async def send_event(
        self,
        message: dict | ChunkResponseDTO,
    ) -> bool | JSONResponse:
        """Envia novas mensagens a fila de eventos.

        Args:
            **message (dict)**: Mensagem a ser enviada.
        """

        try:
            if self.is_accept_applicationjson:
                await self.event_queue_full_json.put(message)
            else:
                await self.event_queue.put(message)
            return True
        except Exception as e:
            logger.error(f"Erro ao enviar evento SSE: {e}")
            return False

    async def send_chunk(self, type_msg, status, content, node_name):
        """Monta um chunk para o método send_event enviar por  SSE com os parâmetros fornecidos."""

        chunk = ChunkResponseDTO(
            type_msg=type_msg,
            status_node=status,
            node_name=node_name,
            content=content,
        )
        await self.send_event(chunk)

    async def send_stop_stream(self) -> bool:
        """Envia mensagem de encerrar a conexão SSE"""

        try:
            await self.event_queue.put(self.END_OF_STREAM)
            return True
        except Exception as e:
            logger.error(f"Erro ao enviar STOP evento SSE: {e}")
            return False

    async def send_stream_to_client(
        self,
        task: Optional[asyncio.Task] = None,
    ) -> Union[StreamingResponse, JSONResponse]:
        """
        Cria um **StreamingResponse** para enviar os dados pelo **SSE** ou um **JSONResponse**
        caso o cliente tenha solicitado **application/json**.

        **Fluxo application/json**: aguarda a task, coleta todos os eventos e retorna de uma vez.
        Se a task falhar, retorna JSONResponse(500) com o erro.

        **Fluxo text/event-stream (SSE)**: retorna StreamingResponse imediatamente.
        A task é monitorada por ``_safe_task_wrapper`` em background; se falhar, o erro é
        enviado pela fila SSE e o stream é encerrado corretamente.

        Args:
            task (Optional[asyncio.Task]): Tarefa assíncrona que produz os eventos (card 3014).
        """

        # fluxo JSON: aguarda a task, coleta tudo, retorna de uma vez
        # tratamento de exceção para application/json é o global do fastapi
        if self.is_accept_applicationjson and task is not None:
            await task

            lista = await self.get_event_queue_full_json()
            return JSONResponse(
                status_code=200,
                content=lista,
            )

        # fluxo SSE: retorna StreamingResponse imediatamente
        # envelopa a 1º task com uma secundário e observa; se falhar, _safe_task_wrapper
        # envia o erro pela fila e chama send_stop_stream()
        if task is not None:
            asyncio.create_task(self._safe_task_wrapper(task))

        return StreamingResponse(
            self._event_stream(),
            media_type="text/event-stream",
            headers={
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            },
        )

    async def _safe_task_wrapper(self, task: asyncio.Task):
        """Monitora a task em background. Se falhar, envia erro pela fila SSE e encerra o stream. Task observadora."""

        try:
            await task
        except Exception as e:
            logger.error(f"Erro na tarefa: {e}")
            traceback.print_exc()
            await self.send_business_error(
                f"{str(e)}",
                "send_stream_to_client",
            )
            await self.send_stop_stream()

    async def _event_stream(self) -> AsyncGenerator[str, None]:
        """
        Gerador assíncrono que escuta eventos na fila e os envia como gerador no retorno p/ SSE
            Obs.: se é **application/json**, o final do do grafo envia todos o jsons remanescentes.
            pois os jsons não podem ser enviados via **StreamedContentResponse** em partes pois cairia na mesma implementação
            complexa e ineficiente existente antes no frontend. O correto para consumir enventos é por text-eventstream.
        """
        while True:
            data = await self.event_queue.get()
            if data == self.END_OF_STREAM:
                Bcolors.print_bold_green("========|Fim do stream|========")
                break

            if (
                isinstance(data, ChunkResponseDTO)
                and not self.is_accept_applicationjson
            ):
                # Pula o envio de mensagens de STEPS se include_steps for False
                if (
                    not self.include_steps
                    and data.type_msg == ChunkResponseTypeEnum.STEPS.value
                ):
                    continue

                data = data.model_dump()
                yield f"data: {json.dumps(data)}\n\n"

    async def get_event_queue_full_json(self):
        """Retorna a fila de eventos JSON completa."""
        full_final_list: List[ChunkResponseDTO] = []

        while not self.event_queue_full_json.empty():
            data = await self.event_queue_full_json.get()
            full_final_list.append(data)

        result = [
            item.model_dump()
            for item in full_final_list
            # Pula o envio de mensagens de STEPS se include_steps for False
            if item.type_msg != ChunkResponseTypeEnum.STEPS.value or self.include_steps
        ]

        return result

    async def send_chatcontent_processing(self, message: str, node_name: str):
        "Facilitador para dimuir verbosidade nos nós, envia conteúdo de chat em processamento"

        await self.send_chunk(
            ChunkResponseTypeEnum.CHAT_CONTENT.value,
            ChunkStatusTypeEnum.PROCESSING.value,
            message,
            node_name,
        )

    async def send_start_step(self, message: str, node_name: str):
        """Facilitador Envia a mensagem inicial para STEP"""

        await self.send_chunk(
            ChunkResponseTypeEnum.STEPS.value,
            ChunkStatusTypeEnum.BEGIN.value,
            message,
            node_name,
        )

    async def send_founded_step(self, message: str, node_name: str):
        """Facilitador Envia a mensagem inicial para STEP"""

        await self.send_chunk(
            ChunkResponseTypeEnum.STEPS.value,
            ChunkStatusTypeEnum.FOUNDED.value,
            message,
            node_name,
        )

    async def send_end_step(self, message: str, node_name: str):
        """Facilitador Envia a mensagem final para STEP"""

        await self.send_chunk(
            ChunkResponseTypeEnum.STEPS.value,
            ChunkStatusTypeEnum.DONE.value,
            message,
            node_name,
        )

    async def send_metadata_as_done(self, obj_to_send: dict, node_name: str):
        """Um facilitador que envia a mensagem final para METADATA"""
        # Bcolors.print_bold_blue(f"Enviando METADATA: {obj_to_send}")
        await self.send_chunk(
            ChunkResponseTypeEnum.METADATA.value,
            ChunkStatusTypeEnum.DONE.value,
            json.dumps(
                obj_to_send,
                default=str,
            ),
            node_name,
        )

    async def send_business_error(self, message: str, node_name: str):
        """Facilitador para enviar mensagens de ERROR de negócio"""

        await self.send_chunk(
            ChunkResponseTypeEnum.MESSAGE.value,
            ChunkStatusTypeEnum.ERROR.value,
            message,
            node_name,
        )

    async def send_business_warning(self, message: str, node_name: str):
        """Facilitador para enviar mensagens de WARN de negócio"""

        await self.send_chunk(
            ChunkResponseTypeEnum.MESSAGE.value,
            ChunkStatusTypeEnum.WARNING.value,
            message,
            node_name,
        )


class LLMHandler:
    """Classe que manipula o LLM e que conforme resposta publica na fila eventos para o SSE."""

    def __init__(
        self,
        entraid_token: DecodedToken,
        model_name: str,
        verbose: bool = False,
        temperature: int = 0,
        stream: bool = True,
        sse_handler: EventSseStreamHandler = None,
    ):
        """Inicializa a instância de LLM de acordo com a assinatura."""

        self.modelo = MODELOS[model_name]
        self.callback = OpenAICallbackHandler()
        self.llm = ModelFactory.get_model(
            token=entraid_token,
            api_base=configs.APIM_OPENAI_API_BASE,
            api_key=configs.APIM_OPENAI_API_KEY.get_secret_value(),
            api_type=configs.OPENAI_API_TYPE,
            callbacks=[self.callback],
            model=self.modelo,
            stream=stream,
            verbose=verbose,
            temperature=temperature,
            max_tokens=self.modelo.get("max_tokens"),
            max_tokens_out=self.modelo.get("max_tokens_out"),
        )
        self.sse_handler = sse_handler
        self.stream = stream
        try:
            self.encoding = tiktoken.encoding_for_model(self.modelo["tiktoken_modelo"])
        except KeyError:
            self.encoding = tiktoken.get_encoding(self.modelo["tiktoken_encodding"])

        # self.tokenizer = LLMBaseUtils._get_tokenizer(self.modelo, self.encoding)
        self.tokenizer = LLMBaseUtils()

    async def call_llm_response(
        self,
        messages: List[Union[SystemMessage, HumanMessage]],
        node: str,
        status_node: str = None,
        _stream: bool = None,
        permitir_truncamento: Optional[bool] = False,
    ) -> str:
        """Itera sobre a resposta do LLM e gera eventos SSE formatados.

        - Retorna o lançamento de eventos para o SSE.
        - Retorna a resposta do LLM em formato de string.
        """

        absolute_stream = _stream if _stream is not None else self.stream
        full_content = ""
        output_parser = StrOutputParser()

        system_message = messages[0].content
        human_message = messages[1].content

        final_prompt = self._do_truncate_prompt(
            system_message=system_message,
            prompt=human_message,
            permitir_truncamento=permitir_truncamento,
        )

        messages[1].content = final_prompt

        return await self.send(
            absolute_stream=absolute_stream,
            sse_handler=self.sse_handler,
            llm=self.llm,
            messages=messages,
            node_name=node,
            status_node=status_node,
            output_parser=output_parser,
        )

    @classmethod
    async def send_used_chunks(
        cls,
        sse_handler: EventSseStreamHandler,
        trechos: Optional[List[Trecho]],
        full_content: str,
        node_name: str,
    ):
        """Envia os trechos utilizados para o SSE."""
        trechos_utilizados = None

        if trechos:
            trechos_utilizados = filtrar_trechos_utilizados(trechos, full_content)

            await sse_handler.send_metadata_as_done(
                {
                    "trechos_utilizados": [
                        trecho.model_dump() for trecho in trechos_utilizados
                    ]
                },
                (node_name if node_name else cls.send.__name__),
            )

        return trechos_utilizados

    @classmethod
    @timer(logger)
    async def send(
        cls,
        absolute_stream: bool,
        sse_handler: EventSseStreamHandler,
        llm: BaseChatModel,
        messages: List[BaseMessage],
        node_name: str,
        status_node: str = None,
        output_parser: StrOutputParser = StrOutputParser(),
        trechos: Optional[List[Trecho]] = None,
        **kwargs,
    ):
        if absolute_stream:
            return await cls._send_streaming(
                sse_handler,
                llm,
                messages,
                node_name,
                status_node,
                output_parser,
                trechos,
                **kwargs,
            )

        return await cls._send_full_response(
            sse_handler,
            llm,
            messages,
            node_name,
            status_node,
            output_parser,
            trechos,
            **kwargs,
        )

    @classmethod
    async def _add_prompt_to_callback(cls, llm, messages):
        Bcolors.print_bold_blue("Adicionando prompt ao callback de quota...")

        list_messages_tuples = []

        for m in messages:
            m.content = format_message_content(m.content)

            list_messages_tuples.append((m.type, m.content))

        # transforma os messages em um prompt_template para converte-lo em string associar ao callback de quota
        prompt_template = ChatPromptTemplate.from_messages(list_messages_tuples)

        prompt_str = prompt_template.format()

        if getattr(llm, "callbacks", None):
            for cb in llm.callbacks:
                if hasattr(cb, "set_prompt"):
                    cb.set_prompt(prompt_str)
        else:
            Bcolors.print_bold_red(
                "Nenhum callback encontrado para atualização da quota."
            )

    @classmethod
    async def _send_websearch_metadata(cls, chunk, node_name, sse_handler):
        web_search_metadados = (
            chunk.response_metadata.get("web_search_metadata")
            if hasattr(chunk, "response_metadata")
            and chunk.response_metadata
            and "web_search_metadata" in chunk.response_metadata
            else None
        )

        if web_search_metadados:
            await sse_handler.send_metadata_as_done(
                {
                    "web_search_metadados": WebSearchMetadata.model_validate(
                        web_search_metadados
                    ).model_dump()
                },
                node_name,
            )

    @classmethod
    def _get_model_name(cls, llm):
        return (
            getattr(llm, "model_name", None)
            or getattr(llm, "model", None)
            or getattr(llm, "deployment_name", None)
        )

    @classmethod
    def _ajust_trace(cls, model_name):
        # Seta atributos gen_ai no span atual para o Langfuse capturar corretamente
        if model_name:
            try:
                current_span = trace.get_current_span()
                if current_span and current_span.is_recording():
                    current_span.set_attribute("gen_ai.request.model", model_name)
                    current_span.set_attribute("gen_ai.response.model", model_name)
            except Exception:
                # Ignora erros de tracing para não impactar o fluxo principal
                pass

    @classmethod
    def _extract_token_usage(
        cls, response: Union[BaseMessage, AIMessageChunk]
    ) -> Optional[ChatTokenResponse]:
        """Extrai o uso de tokens da mensagem do LLM."""
        if not response:
            return None

        usage = None
        # 1. Tenta usage_metadata (Padrão LangChain para Bedrock, VertexAI, OpenAI novo)
        if hasattr(response, "usage_metadata") and response.usage_metadata:
            u = response.usage_metadata
            usage = ChatTokenResponse(
                prompt_tokens=u.get("input_tokens", 0),
                completion_tokens=u.get("output_tokens", 0),
                total_tokens=u.get("total_tokens", 0),
                reasoning_tokens=u.get("output_token_details", {}).get("reasoning", 0),
            )

        # 2. Tenta response_metadata (Padrão AzureTCU ou Legado)
        if (
            not usage
            and hasattr(response, "response_metadata")
            and response.response_metadata
        ):
            tok = response.response_metadata.get("token_usage")
            if tok:
                usage = ChatTokenResponse(
                    prompt_tokens=tok.get("prompt_tokens", 0),
                    completion_tokens=tok.get("completion_tokens", 0),
                    total_tokens=tok.get("total_tokens", 0),
                    reasoning_tokens=tok.get("completion_tokens_details", {}).get(
                        "reasoning_tokens", 0
                    ),
                )

        # 3. Tenta additional_kwargs
        if not usage and response.additional_kwargs:
            tok = response.additional_kwargs.get("token_usage")
            if tok:
                usage = ChatTokenResponse(
                    prompt_tokens=tok.get("prompt_tokens", 0),
                    completion_tokens=tok.get("completion_tokens", 0),
                    total_tokens=tok.get("total_tokens", 0),
                    reasoning_tokens=tok.get("completion_tokens_details", {}).get(
                        "reasoning_tokens", 0
                    ),
                )

        return usage

    @classmethod
    async def _send_token_usage_metadata(
        cls,
        sse_handler: EventSseStreamHandler,
        tokens: ChatTokenResponse,
        node_name: str,
    ):
        """Envia os tokens de uso para o SSE."""
        if tokens and sse_handler:
            # Bcolors.print_bold_blue(f"Enviando Token Usage Metadata: {tokens}")
            await sse_handler.send_metadata_as_done(
                {"token_usage": tokens.model_dump()}, node_name
            )

    @classmethod
    async def _send_streaming(
        cls,
        sse_handler,
        llm: BaseChatModel,
        messages,
        node_name,
        status_node,
        output_parser,
        trechos,
        **kwargs,
    ):
        full_content = ""
        full_reasoning_content = ""
        trechos_utilizados = None

        # transforma os messages em um prompt_template para converte-lo em
        # string associar ao callback de quota
        await cls._add_prompt_to_callback(llm, messages)

        # Captura model_name para posterior cálculo de tokens no Langfuse
        model_name = cls._get_model_name(llm)

        if kwargs.get("output_schema", None) is not None:
            llm = llm.with_structured_output(
                kwargs.get("output_schema"),
                method="function_calling",
            )

        structured_output = False
        full_response = AIMessageChunk(content="")

        async for chunk in llm.astream(messages):
            content = ""

            if isinstance(chunk, BaseModel) and hasattr(chunk, "result"):
                final_text_content = chunk.model_dump_json()
                full_content += final_text_content

                # impossibilidade de obter o conteúdo de raciocínio,
                # pois o resp está estruturado em um schema definido pelo usuário.
                chunk_content = ""
                reasoning_content = ""
                structured_output = True
            else:
                content = chunk.content
                # se o content for uma lista e o full_response.content estiver vazio, inicializa como lista
                if isinstance(content, list) and full_response.content == "":
                    full_response.content = []

                chunk_content, reasoning_content, final_text_content = (
                    cls._parse_chunk_content(chunk.content)
                )

            if not structured_output:
                await cls._send_chunk_events(
                    sse_handler,
                    chunk_content,
                    reasoning_content,
                    final_text_content,
                    node_name,
                    status_node,
                )

                normalized_content = await output_parser.aparse(chunk_content)
                full_content += (
                    normalized_content if isinstance(normalized_content, str) else ""
                )

                if isinstance(chunk, AIMessageChunk):
                    full_response += chunk
                else:
                    full_response = chunk

            await cls._send_websearch_metadata(chunk, node_name, sse_handler)

            trechos_utilizados = await cls.send_used_chunks(
                sse_handler=sse_handler,
                trechos=trechos,
                full_content=full_content,
                node_name=node_name,
            )

            if reasoning_content:
                full_reasoning_content += str(reasoning_content)

        # Extrai e envia tokens de uso
        tokens = cls._extract_token_usage(full_response)
        if tokens:
            await cls._send_token_usage_metadata(sse_handler, tokens, node_name)

        if structured_output:
            full_response.content = final_text_content
            full_content = final_text_content
            await cls._send_chunk_events(
                sse_handler,
                chunk_content,
                reasoning_content,
                final_text_content,
                node_name,
                status_node,
            )

        cls._ajust_trace(model_name)

        return full_content, full_reasoning_content, trechos_utilizados, full_response

    @classmethod
    async def _send_full_response(
        cls,
        sse_handler,
        llm,
        messages,
        node_name,
        status_node,
        output_parser,
        trechos,
        **kwargs,
    ):
        # transforma os messages em um prompt_template para converte-lo em string associar ao callback de quota
        await cls._add_prompt_to_callback(llm, messages)

        # Captura model_name para posterior cálculo de tokens no Langfuse
        model_name = cls._get_model_name(llm)

        schema = kwargs.get("output_schema", None)

        if schema is not None:
            llm = llm.with_structured_output(
                schema,
                method="function_calling",
            )

        resp = await llm.ainvoke(messages)

        # Seta atributos gen_ai no span atual para o Langfuse capturar corretamente
        cls._ajust_trace(model_name)

        # Extrai e envia tokens de uso
        tokens = cls._extract_token_usage(resp)
        if tokens:
            await cls._send_token_usage_metadata(sse_handler, tokens, node_name)

        content = ""
        if isinstance(resp, BaseModel) and hasattr(resp, "result"):
            final_text_content = resp.model_dump_json()

            # impossibilidade de obter o conteúdo de raciocínio,
            # pois o resp está estruturado em um schema definido pelo usuário.
            chunk_content = ""
            reasoning_content = ""
        else:
            content = resp.content
            chunk_content, reasoning_content, final_text_content = (
                cls._parse_chunk_content(content)
            )

        await cls._send_chunk_events(
            sse_handler,
            chunk_content,
            reasoning_content,
            final_text_content,
            node_name,
            status_node,
            full_response=True,
        )

        await cls._send_websearch_metadata(resp, node_name, sse_handler)

        trechos_utilizados = await cls.send_used_chunks(
            sse_handler=sse_handler,
            trechos=trechos,
            full_content=content,
            node_name=node_name,
        )

        # após a iteração do stream, realiza o envio final dos trechos com as imagens atachadas em b64
        # após decisão
        # await cls._preparo_e_envio_final_trechos_com_imagens(
        #     sse_handler=sse_handler,
        #     trechos_utilizados=trechos_utilizados,
        #     full_content=(final_text_content or resp.content),
        #     node_name=node_name,
        # )

        return (
            str(final_text_content or resp.content),
            reasoning_content,
            trechos_utilizados,
            resp,
        )

    @staticmethod
    def _parse_chunk_content(content):
        reasoning_content = ""
        final_text_content = ""
        chunk_content = "" if isinstance(content, list) else content
        texto = []

        if isinstance(content, list):
            for item in content:
                if isinstance(item, dict):
                    type_content = item.get("type", "")

                    if type_content == "reasoning_content":
                        reasoning_content += item.get("reasoning_content", {}).get(
                            "text", ""
                        )

                    if type_content == "thinking":
                        reasoning_content += "\n" + item.get("thinking", "")

                    if type_content == "text":
                        text_content = item.get("text", {})
                        chunk = (
                            text_content.get("text", "")
                            if isinstance(text_content, dict)
                            else text_content
                        )
                        final_text_content += chunk
                        texto.append(chunk)

                elif isinstance(item, str):
                    final_text_content += item
                    texto.append(item)

            if texto:
                chunk_content = "".join(texto)

        return chunk_content, reasoning_content, final_text_content

    @classmethod
    async def _preparo_e_envio_final_trechos_com_imagens(
        cls, sse_handler, trechos_utilizados: List[Trecho], full_content, node_name
    ):
        """
        Trabalha após o stream os trecho com as imagens convertidas em base64, evitando assim
        iteração dispendiosa dentro do stream, o que seria inviável, pois tem q consumir do blob e fazer cast
        """
        if not trechos_utilizados or len(trechos_utilizados) == 0:
            return

        await preenche_imagens_b64_trecho_em_lote(trechos_utilizados)

        # manda pro cliente
        trechos_utilizados = await cls.send_used_chunks(
            sse_handler=sse_handler,
            trechos=trechos_utilizados,
            full_content=full_content,
            node_name=node_name,
        )

    @staticmethod
    async def _send_chunk_events(
        sse_handler,
        chunk_content,
        reasoning_content,
        final_text_content,
        node_name,
        status_node,
        full_response=False,
    ):
        # Bcolors.print_bold_blue("MANDANDO CHUNKS PARA SSE...")
        status = (
            ChunkStatusTypeEnum.FULL_RESPONSE.value
            if full_response
            else ChunkStatusTypeEnum.STREAMING.value
        )

        if reasoning_content:
            await sse_handler.send_event(
                ChunkResponseDTO(
                    type_msg=ChunkResponseTypeEnum.CHAT_REASONING.value,
                    node_name=node_name,
                    status_node=status,
                    content=str(reasoning_content),
                )
            )

        if final_text_content:
            await sse_handler.send_event(
                ChunkResponseDTO(
                    type_msg=ChunkResponseTypeEnum.CHAT_CONTENT.value,
                    node_name=node_name,
                    status_node=status,
                    content=str(final_text_content),
                )
            )
        elif chunk_content and not reasoning_content:
            await sse_handler.send_event(
                ChunkResponseDTO(
                    type_msg=ChunkResponseTypeEnum.CHAT_CONTENT.value,
                    node_name=node_name,
                    status_node=status,
                    content=str(chunk_content),
                )
            )

    def _do_truncate_prompt(self, system_message, prompt, permitir_truncamento=True):
        if not isinstance(system_message, str):
            raise BusinessException(
                "Mensagem de sistema necessita de ser uma string", code=BAD_REQUEST
            )
        if not isinstance(prompt, str):
            raise BusinessException(
                "Mensagem do prompt necessita de ser uma string", code=BAD_REQUEST
            )

        final_prompt = self.tokenizer.truncar_prompt(
            prompt=prompt,
            msg_sistema=system_message,
            encoding=self.encoding,
            max_tokens=self.modelo.get("max_tokens"),
            min_espaco_tokens_resposta=self.modelo.get("max_tokens_out"),
            llm_model=self.modelo,
            top_documentos=0,
            use_truncation=permitir_truncamento,
        )

        return final_prompt

    async def call_llm_structured_without_event(
        self,
        messages: List[Union[SystemMessage, HumanMessage]],
        schema: Optional[Type[BaseModel]] = None,
    ):
        """Faz uma iteração simples ainvoke com o LLM e retorna a resposta sem eventos."""

        # transforma os messages em um prompt_template para convertê-lo em 'string' associar ao callback de quota
        await self._add_prompt_to_callback(self.llm, messages)

        if schema is None:
            resp = await self.llm.ainvoke(messages)
            return resp

        # with_structured_output força tool_choice, incompatível com thinking em modelos Bedrock.
        # remove thinking apenas para esta chamada, sem alterar o estado do LLM original.
        llm_for_structured = self.llm
        if isinstance(self.llm, ChatBedrockConverse):
            existing_fields = (
                getattr(self.llm, "additional_model_request_fields", {}) or {}
            )
            if "thinking" in existing_fields:
                fields_without_thinking = {
                    k: v for k, v in existing_fields.items() if k != "thinking"
                }
                llm_for_structured = self.llm.model_copy(
                    update={"additional_model_request_fields": fields_without_thinking}
                )
        with_structured = llm_for_structured.with_structured_output(schema)
        resp = await with_structured.ainvoke(messages)
        return resp

    # async def call_llm_structured_with_pdffile_without_event(
    #     self,
    #     messages: List[Union[SystemMessage, HumanMessage]],
    #     pdf_bytes: bytes,
    #     schema: Optional[Type[BaseModel]] = None,
    # ):
    #     """Semelhante a call_llm_structured_without_event, mas anexa um PDF ao HumanMessage antes de invocar o LLM.
    #     Obs.: alguns modelos da anthropic impuseram limite de página, foi o caso do opus4-6 hospedado bedrock..."""

    #     pdf_b64 = base64.b64encode(pdf_bytes).decode("utf-8")

    #     augmented_messages: List[Union[SystemMessage, HumanMessage]] = []
    #     for msg in messages:
    #         if isinstance(msg, HumanMessage):
    #             text_content = msg.content if isinstance(msg.content, str) else ""
    #             augmented_messages.append(
    #                 HumanMessage(
    #                     content=[
    #                         {"type": "text", "text": text_content},
    #                         {
    #                             "type": "file",
    #                             "source_type": "base64",
    #                             "mime_type": "application/pdf",
    #                             "data": pdf_b64,
    #                             "name": "documento",
    #                         },
    #                     ]
    #                 )
    #             )
    #         else:
    #             augmented_messages.append(msg)

    #     await self._add_prompt_to_callback(self.llm, augmented_messages)

    #     if schema is None:
    #         resp = await self.llm.ainvoke(augmented_messages)
    #         return resp
    #     else:
    #         with_structured = self.llm.with_structured_output(schema)
    #         resp = await with_structured.ainvoke(augmented_messages)
    #         return resp

    def get_sse_handle(self) -> EventSseStreamHandler:
        return self.sse_handler

    def get_is_accept_requested_applicationjson(self) -> str:
        """Retorna o tipo de Accept solicitado pelo cliente."""
        return self.sse_handler.is_accept_applicationjson


def build_msgs_sys_user_prompt(
    content_system: str, content_human: str
) -> List[Union[SystemMessage, HumanMessage]]:
    "só um facilitador para criar pares de mensagens de sistema e usuário"

    messages = [
        SystemMessage(content=content_system),
        HumanMessage(
            content=content_human,
        ),
    ]

    return messages
