import ast
import logging
import time
import traceback
from typing import Optional

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from openai import RateLimitError

from src.core.agents.gabi.gabi_actions import GabiActions
from src.core.agents.gabi.gabi_state import GabiState
from src.domain.agent import Agent
from src.domain.llm.base.llm_base_elasticsearch import LLMBaseElasticSearch
from src.domain.mensagem import WebSearchMetadata
from src.domain.schemas import ChatGptInput
from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkResponseDTO,
    ChunkResponseTypeEnum,
    ChunkStatusTypeEnum,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedEntraIDToken

logger = logging.getLogger(__name__)


class Gabi(GabiActions):
    def __init__(
        self,
        chat_id: Optional[str],
        chatinput: ChatGptInput,
        agent: Agent,
        app_origem: str,
        token: DecodedEntraIDToken,
        sse_handler: EventSseStreamHandler,
        client_app_header: str = "chat-tcu-playground",
        agent_id: str = "GABI",
        **kwargs,
    ):
        super().__init__(
            chat_id,
            chatinput,
            agent,
            app_origem,
            token,
            sse_handler,
            client_app_header,
            agent_id,
            **kwargs,
        )
        self.llm = None
        self.draw_graph = False
        self.graph = None

    async def __build_graph(self):
        """
        Constrói o grafo de estados do agente
        """
        logger.info("Construindo o grafo de estados do agente Gabi...")

        builder = StateGraph(GabiState)
        memory = MemorySaver()

        builder.add_node("Get_Transcription", self.get_transcription)
        builder.add_node("Proces_transcricao", self.processa_transcricao)
        builder.add_node("Gerar_Ata", self.gerar_ata)
        # builder.add_node("Check", self.check)
        builder.add_node("Q&A", self.qa)

        builder.add_conditional_edges(
            START,
            self.check,
            {
                "Q&A": "Q&A",
                "Get_Transcription": "Get_Transcription",
            },
        )
        builder.add_edge("Get_Transcription", "Proces_transcricao")
        builder.add_edge("Proces_transcricao", "Gerar_Ata")
        builder.add_edge("Gerar_Ata", END)
        builder.add_edge("Q&A", END)

        self.graph = builder.compile(checkpointer=memory)

        if self.draw_graph:
            with open("graph.png", "wb") as img:
                img.write(self.graph.get_graph(xray=True).draw_mermaid_png())

    async def config_graph(self):
        # deixei o thread_id como o chatid por hj não termos multiplas threads dentro de um mesmo chat hj
        config_graph = {
            "configurable": {"thread_id": self.chat_id if self.chat_id else "1"},
        }

        type_content = self.chatinput.prompt_usuario.lower()

        Bcolors.print_bold_green(type_content)

        state = {
            "type_content": type_content,
            "transcription": None,
            "summary": None,
            "original_midia_name": None,
            "report_filename": None,
            "additional_data": None,
            "messages": self.historico
            + [HumanMessage(content=self.chatinput.prompt_usuario)],
        }

        return state, config_graph

    async def send_response(self, titulo):
        Bcolors.print_bold_green("INÍCIO DO PROCESSO")

        logger.info(
            f">> {self.token.login} - Enviando o prompt e solicitando a resposta por streaming"
        )

        inicio = time.time()

        self.llm = self._get_llm(
            arg_model=self.chatinput.parametro_modelo_llm,
            arg_websearch=self.chatinput.busca_web,
            arg_raciocinio=self.chatinput.raciocinio,
        )
        self.llm.callbacks = [cb for cb in self.llm.callbacks if cb != self.callback]

        await self.__build_graph()

        if not self.historico:
            self.historico = [self.system_msg]
        else:
            self.historico.append(self.system_msg)

        self.msg.arquivos_busca = "Gabi"

        await self.get_response_by_streaming(self.chatinput, titulo)

        logger.info(f"## Tempo total da resposta LLM: {(time.time() - inicio)}")

        Bcolors.print_bold_green("FIM DO PROCESSO")

    async def get_response_by_streaming(self, chatinput: ChatGptInput, titulo: str):
        logger.info(
            f">> {self.token.login} - Enviando o prompt e solicitando a resposta por streaming"
        )

        await self.sse_handler.send_metadata_as_done(
            {"chat_id": self.chat_id, "chat_titulo": titulo},
            self.__class__.__name__,
        )

        state, config_graph = await self.config_graph()

        Bcolors.print_bold_green(str(state))

        acumulado = ""
        web_search_metadados = None

        try:
            async for node in self.graph.astream(state, config_graph):
                if "Gerar_Ata" in node:
                    state = node["Gerar_Ata"]

                    if "messages" in state:
                        message = state["messages"][-1]

                        if isinstance(message, AIMessage):
                            acumulado += message.content
                            web_search_metadados = (
                                WebSearchMetadata.model_validate(
                                    message.response_metadata.get("web_search_metadata")
                                )
                                if hasattr(message, "response_metadata")
                                and message.response_metadata
                                and "web_search_metadata" in message.response_metadata
                                else None
                            )

                            resp = ChunkResponseDTO(
                                type_msg=ChunkResponseTypeEnum.CHAT_CONTENT.value,
                                node_name=self.__class__.__name__,
                                status_node=ChunkStatusTypeEnum.STREAMING.value,
                                content=str(message.content),
                            )

                            await self.sse_handler.send_event(resp)

                    if "report_filename" in state and state["report_filename"]:
                        self.msg2.codigo += "_ata"

                    await self.sse_handler.send_metadata_as_done(
                        {
                            "codigo_prompt": self.msg1.codigo,
                            "codigo_response": self.msg2.codigo,
                            "arquivos_busca": self.msg.arquivos_busca,
                            "report_filename": (
                                state["report_filename"]
                                if "report_filename" in state
                                else None
                            ),
                            "message_with_report": self.msg2.codigo,
                        },
                        self.__class__.__name__,
                    )

                elif "Q&A" in node:
                    state = node["Q&A"]

                    if "messages" in state:
                        message = state["messages"][-1]

                        if isinstance(message, AIMessage):
                            web_search_metadados = (
                                WebSearchMetadata.model_validate(
                                    message.response_metadata.get("web_search_metadata")
                                )
                                if hasattr(message, "response_metadata")
                                and message.response_metadata
                                and "web_search_metadata" in message.response_metadata
                                else None
                            )

                            if isinstance(message.content, str):
                                acumulado += str(message.content)
                            else:
                                acumulado += message.content[0]["text"]

                    await self.sse_handler.send_metadata_as_done(
                        {
                            "codigo_prompt": self.msg1.codigo,
                            "codigo_response": self.msg2.codigo,
                            "arquivos_busca": self.msg.arquivos_busca,
                            "stream_finalizado": True,
                        },
                        self.__class__.__name__,
                    )

            self.msg2.arquivos_busca = "Gabi"
            self.msg2.conteudo = acumulado
            self.msg2.web_search_metadados = web_search_metadados

            await LLMBaseElasticSearch.adicionar_mensagens(
                self.chat_id, [self.msg, self.msg1, self.msg2]
            )
        except RateLimitError as error:
            error_message = error.message.replace("Error code: 429 - ", "")
            error_message = ast.literal_eval(error_message)

            logger.error(error_message["message"])

            await self.sse_handler.send_business_error(
                f"Erro durante a transmissão: {error_message['message']}",
                self.__class__.__name__,
            )
        except Exception as error:
            traceback.print_exc()

            await self.sse_handler.send_business_error(
                f"Erro durante a transmissão: {error}",
                self.__class__.__name__,
            )
        finally:
            await self.sse_handler.send_stop_stream()

    async def _get_response(self, chatinput: ChatGptInput):
        logger.info(
            f">> {self.token.login} - Enviando o prompt e solicitando a resposta por streaming"
        )

        state, config_graph = await self.config_graph()

        try:
            acumulado = ""
            web_search_metadados = None
            messages = await self.graph.ainvoke(
                state,
                config_graph,
            )

            for message in messages["messages"]:
                if isinstance(message, AIMessage):
                    web_search_metadados = (
                        WebSearchMetadata.model_validate(
                            message.response_metadata.get("web_search_metadata")
                        )
                        if hasattr(message, "response_metadata")
                        and message.response_metadata
                        and "web_search_metadata" in message.response_metadata
                        else None
                    )

                    acumulado += message.content
                message.pretty_print()

            self.msg2.conteudo = acumulado
            self.msg2.web_search_metadados = web_search_metadados

            await LLMBaseElasticSearch.adicionar_mensagens(
                self.chat_id, [self.msg, self.msg1, self.msg2]
            )

            return acumulado
        except RateLimitError as error:
            error_message = error.message.replace("Error code: 429 - ", "")
            error_message = ast.literal_eval(error_message)

            logger.error(error_message["message"])
        except Exception:
            traceback.print_exc()
