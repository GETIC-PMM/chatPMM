import ast
import gc
import logging
import time
import traceback
import uuid
from typing import Optional

from langgraph.checkpoint.mongodb import AsyncMongoDBSaver
from langgraph.graph import END, StateGraph
from openai import RateLimitError

from src.core.tools.pdf_processing_async import log_memory_usage
from src.domain.agent import Agent
from src.domain.llm.base.llm_base_elasticsearch import LLMBaseElasticSearch
from src.domain.llm.base.llm_base_utils import LLMBaseUtils
from src.domain.schemas import ChatGptInput
from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkResponseDTO,
    ChunkResponseTypeEnum,
    ChunkStatusTypeEnum,
)
from src.infrastructure.lang_graph.utils.langgraph_utils import (
    get_checkpoint_and_config,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedEntraIDToken, configs
from src.util.decorators_utils import tempo_processamento

logger = logging.getLogger(__name__)


class ClimaAgenteBase:
    """
    Classe base abstrata para agentes de clima (ClimaBrasil e ClimateScanner).
    Consolida toda lógica comum de construção de grafo, checkpoint, streaming e execução.

    Subclasses devem implementar:
    - _get_state_class(): retorna a classe de estado específica (ClimaBrasilState ou ClimateScannerState)
    - _get_checkpoint_dto(): retorna o DTO de checkpoint específico
    - _get_checkpoint_config(): retorna configuração de checkpoint (db_name, collection_names)
    """

    def __init__(
        self,
        chat_id: Optional[str],
        chatinput: ChatGptInput,
        agent: Agent,
        app_origem: str,
        token: DecodedEntraIDToken,
        sse_handler: EventSseStreamHandler,
        client_app_header: str = "chat-tcu-playground",
        agent_id: str = "CLIMA_AGENTE",
        **kwargs,
    ):
        self.chat_id = chat_id
        self.chatinput = chatinput
        self.agent = agent
        self.app_origem = app_origem
        self.token = token
        self.sse_handler = sse_handler
        self.client_app_header = client_app_header
        self.agent_id = agent_id
        self.kwargs = kwargs

        self.llm = None
        self.llm_token_callback = None
        self.draw_graph = False
        self.graph = None

    def _get_state_class(self):
        """Retorna a classe de estado específica. Deve ser implementada pelas subclasses."""
        raise NotImplementedError("Subclasses devem implementar _get_state_class()")

    def _get_checkpoint_dto(self):
        """Retorna o DTO de checkpoint específico. Deve ser implementada pelas subclasses."""
        raise NotImplementedError("Subclasses devem implementar _get_checkpoint_dto()")

    def _get_checkpoint_config(self):
        """
        Retorna configuração de checkpoint (db_name, collections).
        Deve ser implementada pelas subclasses.
        Retorna dict com: db_name, checkpoint_collection_name, writes_collection_name
        """
        raise NotImplementedError(
            "Subclasses devem implementar _get_checkpoint_config()"
        )

    async def _build_graph(self, checkpointer):
        """
        Constrói o grafo de estados do agente de clima.
        Usa a classe de estado retornada por _get_state_class().
        """
        state_class = self._get_state_class()
        logger.info(f"Construindo o grafo de estados do agente {self.agent_id}...")

        builder = StateGraph(state_class)
        builder.add_node("Mount_Base_Prompt", self._mount_base_prompt)
        builder.add_node("Init_Risk_Assessment", self.initialize_risk_assessment_state)
        builder.add_node("Get_CountryFromCSV", self._get_csv_data_filtered)
        builder.add_node(
            "Axis_to_Analyse", self._load_jsons_and_create_processing_lists
        )
        builder.add_node("Process_Axis", self._processar_eixo)
        builder.add_node("Add_CSV_Data_on_Prompt", self._montar_evidencias_no_prompt)
        builder.add_node("Call_LLM", self._call_llm)
        builder.add_node("Finalize_Risk_Assessment", self.finalize_risk_assessment)

        builder.add_edge("Mount_Base_Prompt", "Init_Risk_Assessment")
        builder.add_edge("Init_Risk_Assessment", "Get_CountryFromCSV")
        builder.add_conditional_edges(
            source="Get_CountryFromCSV",
            path=self.goto_axis_to_analyse_or_end,
        )
        builder.add_edge("Axis_to_Analyse", "Process_Axis")
        builder.add_edge("Process_Axis", "Add_CSV_Data_on_Prompt")
        builder.add_edge("Add_CSV_Data_on_Prompt", "Call_LLM")
        builder.add_conditional_edges(
            source="Call_LLM",
            path=self.goto_new_item,
        )
        builder.add_edge("Finalize_Risk_Assessment", END)
        builder.set_entry_point("Mount_Base_Prompt")

        self.graph = builder.compile(checkpointer=checkpointer)

        if self.draw_graph:
            with open(f"{self.agent_id}_graph.png", "wb") as img:
                img.write(self.graph.get_graph(xray=True).draw_mermaid_png())

    async def config_graph(self):
        """Configura o estado inicial e configuração do grafo."""
        config_graph = {
            "configurable": {
                "thread_id": self.chat_id if self.chat_id else str(uuid.uuid4()),
            },
            "recursion_limit": 1000,
        }
        logger.info(f"Configuração do grafo usada: {config_graph}")

        country_to_analyse = self.chatinput.prompt_usuario.lower()
        Bcolors.print_bold_green(country_to_analyse)

        state = {
            "type_content": country_to_analyse,
            "oracle_connection": None,
            "csv_file": None,
            "base_prompt": None,
            "current_prompt": None,
            "unprocessed_evidences_by_code": [],
            "unprocessed_evidences_by_link": [],
            "messages": (
                self.historico if hasattr(self, "historico") and self.historico else []
            ),
            "usuario": self.token.login,
            "id_agente": self.agent_id,
            "current_region": self.chatinput.prompt_usuario.lower(),
            "chat_id": self.chat_id,
        }

        return state, config_graph

    async def send_response(self, titulo):
        """Envia resposta processando o grafo de estados com checkpoint."""
        Bcolors.print_bold_green("INÍCIO DO PROCESSO")
        logger.info(
            f">> {self.token.login} - Enviando o prompt e solicitando a resposta por streaming"
        )
        inicio = time.time()

        self.llm = self._get_llm(arg_model=self.chatinput.parametro_modelo_llm)
        self.llm.thinking_budget = None
        self.llm.include_thoughts = False

        # Remove o callback responsável pelo streaming antigo
        if hasattr(self, "callback"):
            self.llm.callbacks = [
                cb for cb in self.llm.callbacks if cb != self.callback
            ]

        self.llm_token_callback = LLMBaseUtils._retornar_callback_contador_tokens(
            self.llm.callbacks
        )

        checkpoint_config = self._get_checkpoint_config()

        async with AsyncMongoDBSaver.from_conn_string(
            conn_string=configs.AZURE_COSMOS_CONNECT_STR.get_secret_value(),
            db_name=checkpoint_config["db_name"],
            checkpoint_collection_name=checkpoint_config["checkpoint_collection_name"],
            writes_collection_name=checkpoint_config["writes_collection_name"],
        ) as checkpointer:
            checkpoint_dto = self._get_checkpoint_dto()
            _, checkpoint_from_db = await get_checkpoint_and_config(
                checkpoint_dto, checkpointer
            )
            await self._build_graph(checkpointer)

            if checkpoint_from_db is None:
                state, config_graph = await self.config_graph()
            else:
                state = checkpoint_from_db[0]
                config_graph = {
                    "configurable": {
                        "thread_id": (
                            self.chat_id if self.chat_id else str(uuid.uuid4())
                        ),
                    },
                    "recursion_limit": 1000,
                }

            await self.get_response_by_streaming(
                self.chatinput, titulo, state=state, config_graph=config_graph
            )

            logger.info(f"## Tempo total da resposta LLM: {(time.time() - inicio)}")
            Bcolors.print_bold_green("FIM DO PROCESSO")

    @tempo_processamento
    async def get_response_by_streaming(
        self, chatinput: ChatGptInput, titulo: str, state=None, config_graph=None
    ):
        """Processa streaming de resposta do grafo."""
        logger.info(
            f">> {self.token.login} - Enviando o prompt e solicitando a resposta por streaming de {self.agent_id}"
        )

        await self.sse_handler.send_metadata_as_done(
            {"chat_id": self.chat_id, "chat_titulo": titulo},
            self.__class__.__name__,
        )

        if state is None or config_graph is None:
            state, config_graph = await self.config_graph()

        logger.info(f"Configuração do grafo usada: {config_graph}")
        Bcolors.print_bold_green(str(state))

        acumulado = ""

        try:
            async for node in self.graph.astream(state, config_graph):
                if "Call_LLM" in node:
                    state = node["Call_LLM"]
                    if "messages" in state:
                        if hasattr(self, "historico"):
                            self.historico = state["messages"]
                        message = state["messages"][-1]
                        if isinstance(message, dict):
                            content = message.get("content", "")
                        else:
                            content = getattr(message, "content", "")

                        acumulado += content

                        resp = ChunkResponseDTO(
                            type_msg=ChunkResponseTypeEnum.CHAT_CONTENT.value,
                            node_name=self.__class__.__name__,
                            status_node=ChunkStatusTypeEnum.STREAMING.value,
                            content=content,
                        )
                        log_memory_usage(f"BEFORE GC COLLECT ON {self.agent_id}")
                        gc.collect()
                        log_memory_usage(f"AFTER GC COLLECT ON {self.agent_id}")
                        await self.sse_handler.send_event(resp)

            if hasattr(self, "msg2"):
                self.msg2.conteudo = acumulado
            if hasattr(self, "msg") and hasattr(self, "msg1") and hasattr(self, "msg2"):
                await LLMBaseElasticSearch.adicionar_mensagens(
                    self.chat_id, [self.msg, self.msg1, self.msg2]
                )

        except RateLimitError as error:
            traceback.print_exc()
            error_message = error.message.replace("Error code: 429 - ", "")
            error_message = ast.literal_eval(error_message)

            logger.error(error_message["message"])

            await self.sse_handler.send_end_step(
                f"Erro durante a transmissão: error code 429 - {error_message['message']}",
                self.__class__.__name__,
            )

        except Exception as error:
            traceback.print_exc()

            await self.sse_handler.send_end_step(
                f"Erro durante a transmissão: {error}",
                self.__class__.__name__,
            )

        finally:
            await self.sse_handler.send_stop_stream()

    async def _prepara_prompt(self):
        """Prepara o prompt do agente. Deve ser sobrescrito se necessário."""
        if hasattr(self, "message_process_utils"):
            self.msg = self.message_process_utils.create_mensagem(
                chat_id=self.chat_id,
                chatinput=self.chatinput,
                agent=self.agent,
                modelo=self.modelo if hasattr(self, "modelo") else None,
                historico=self.historico if hasattr(self, "historico") else None,
            )
        if hasattr(self, "_acoes_ao_preparar_prompt"):
            self._acoes_ao_preparar_prompt(self.chatinput, self.agent)
        return self.msg if hasattr(self, "msg") else None

    async def executar_prompt(self):
        """Executa o prompt do agente de clima."""
        Bcolors.print_bold_green(f"EXECUTANDO O PROMPT DO AGENTE {self.agent_id}")

        if hasattr(self, "_define_model"):
            self._define_model(arg_model=self.chatinput.parametro_modelo_llm)

        titulo = (
            await self.verify_and_create_chat()
            if hasattr(self, "verify_and_create_chat")
            else "Chat"
        )
        await self._prepara_prompt()

        if hasattr(self, "_registrar_mensagens"):
            await self._registrar_mensagens(
                chat_id=self.chat_id, chatinput=self.chatinput
            )

        return await self.send_response(titulo=titulo)
