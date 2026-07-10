import gc
import logging
from typing import Any, Dict

from langchain_core.messages.ai import AIMessage
from langchain_core.messages.human import HumanMessage
from langchain_core.output_parsers import StrOutputParser

from src.core.agents.clima.clima_actions import ClimaActions
from src.core.agents.clima.clima_state import ClimaState
from src.core.agents.clima.clima_utils import (
    normalize_messages,
    serialize_msg,
)
from src.core.agents.gabi.summarize_handler import SummarizeHandler
from src.domain.agent import Agent
from src.domain.agent_core import AgentCore
from src.domain.schemas import ChatGptInput
from src.infrastructure.azure_blob.azure_blob import AzureBlob
from src.infrastructure.lang_graph.dto.chunk_response import ChunkStatusTypeEnum
from src.infrastructure.lang_graph.utils.llm_streams_utils import (
    EventSseStreamHandler,
    LLMHandler,
)
from src.infrastructure.mongo.upload_mongo import UploadMongo
from src.infrastructure.security_tokens import DecodedEntraIDToken
from src.util import token_util

logger = logging.getLogger(__name__)


class ClimaBaseAgentActions(AgentCore):
    """
    Classe base abstrata para as actions de agentes de clima (Clima Brasil e Climate Scanner).
    Consolida toda a lógica comum de orquestração e delegação para ClimaActions,
    eliminando duplicação de código entre ClimaBrasilActions e ClimateScannerActions.

    Todos os métodos desta classe implementam o padrão:
    1. Chamar método correspondente em self.clima_actions
    2. Fixar estado conforme necessário (ex: _fix_current_item_in_state)
    3. Retornar dicionário com state.model_dump() + campos específicos atualizados
    """

    def __init__(
        self,
        chat_id: str,
        chatinput: ChatGptInput,
        agent: Agent,
        app_origem: str,
        token: DecodedEntraIDToken,
        sse_handler: EventSseStreamHandler,
        client_app_header: str = "chat-tcu-playground",
        agent_id: str = "CLIMA_AGENTE",
        **kwargs,
    ):
        super().__init__(
            chat_id,
            chatinput,
            agent,
            app_origem,
            token,
            client_app_header,
            agent_id=agent_id,
        )
        self.llm = None
        self.token = token
        self.chatinput = chatinput
        self.sse_handler = sse_handler
        self.llm_token_callback = None

        self.mongo = UploadMongo()
        self.azb = AzureBlob()
        self.summarize_handler = SummarizeHandler(
            self.sse_handler, self.chatinput.parametro_modelo_llm
        )
        self.clima_actions = ClimaActions(
            chat_id=self.chat_id,
            chatinput=self.chatinput,
            agent=self.agent,
            app_origem=self.app_origem,
            token=self.token,
            sse_handler=self.sse_handler,
        )

    def _fix_current_item_in_state(self, state: ClimaState) -> ClimaState:
        """
        Corrige o current_item do estado para garantir que ele não esteja em item_processed
        e que a lista item_to_process não contenha itens já processados.

        Este método é chamado após operações que podem deixar o estado inconsistente.
        Garante que sempre haja um item válido para processar ou None se lista vazia.
        """
        state.chat_id = self.chat_id
        axis_to_process = getattr(state, "axis_to_process", []) or []
        axis_processed = getattr(state, "axis_processed", []) or []
        componente_to_process = getattr(state, "componente_to_process", []) or []
        component_processed = getattr(state, "component_processed", []) or []
        item_processed = getattr(state, "item_processed", []) or []
        item_to_process = getattr(state, "item_to_process", []) or []

        # Remove itens processados da lista a processar
        filtered_item_to_process = [
            item for item in item_to_process if item not in item_processed
        ]
        filtered_axis_to_process = [
            item for item in axis_to_process if item not in axis_processed
        ]
        filtered_component_to_process = [
            item for item in componente_to_process if item not in component_processed
        ]
        current_item = getattr(state, "current_item", None)
        if current_item in item_processed:
            current_item = (
                filtered_item_to_process[0] if filtered_item_to_process else None
            )

        # Atualiza o estado com as listas corrigidas
        state.item_processed = item_processed
        state.item_to_process = filtered_item_to_process
        state.current_item = current_item
        state.componente_to_process = filtered_component_to_process
        state.axis_to_process = filtered_axis_to_process

        return state

    async def _mount_base_prompt(self, state: ClimaState) -> Dict[str, Any]:
        """Monta o prompt base a partir do agente e corrige estado do item atual."""
        result_dict = await self.clima_actions._mount_base_prompt(state)
        state = self._fix_current_item_in_state(state)
        return {
            **state.model_dump(),
            "base_prompt": result_dict.get("base_prompt"),
            "components_data": result_dict.get("components_data"),
        }

    async def initialize_risk_assessment_state(
        self, state: ClimaState
    ) -> Dict[str, Any]:
        """Inicializa o estado da avaliação de risco a partir do armazenamento."""
        result_dict = await self.clima_actions.initialize_risk_assessment_state(state)
        return {
            **state.model_dump(),
            "risk_assessment_data": result_dict.get("risk_assessment_data", ""),
            "error": result_dict.get("error", ""),
        }

    async def _get_csv_data_filtered(self, state: ClimaState) -> Dict[str, Any]:
        """Obtém dados CSV filtrados por região."""
        result_dict = await self.clima_actions._get_csv_data_filtered_by_region(state)
        return {
            **state.model_dump(),
            "main_csv_file": result_dict.get("main_csv_file"),
            "error": result_dict.get("error"),
        }

    async def _load_jsons_and_create_processing_lists(
        self, state: ClimaState
    ) -> dict[str, Any]:
        """Carrega JSONs e cria listas de processamento (eixos, componentes, itens)."""
        result_dict = await self.clima_actions.load_jsons_and_create_processing_lists(
            state
        )
        return {
            **state.model_dump(),
            "axis_to_process": result_dict.get("axis_to_process"),
            "componente_to_process": result_dict.get("componente_to_process"),
            "item_to_process": result_dict.get("item_to_process"),
        }

    async def _processar_eixo(self, state: ClimaState) -> Dict[str, Any]:
        """Processa um eixo e retorna o prompt e item atual."""
        result_dict = await self.clima_actions._processar_eixo(state)
        return {
            **state.model_dump(),
            "current_prompt": result_dict.get("current_prompt", ""),
            "current_item": result_dict.get("current_item", ""),
        }

    async def process_evidence_entry(
        self,
        row,
        entry_text,
        state,
        is_valid_url,
        pdfs_to_prompt,
        evidence_entries_texts,
        download_path,
    ):
        """Processa uma entrada de evidência individual."""
        (
            source_text,
            added_to_entries,
            evidence_tokens_count,
        ) = await self.clima_actions.process_evidence_entry(
            row,
            entry_text,
            state,
            is_valid_url,
            pdfs_to_prompt,
            evidence_entries_texts,
            download_path,
        )
        return source_text, added_to_entries, evidence_tokens_count

    async def _montar_evidencias_no_prompt(self, state: ClimaState) -> dict:
        """Monta evidências no prompt e retorna prompt finalizado."""
        result_dict = await self.clima_actions.montar_evidencias_no_prompt(state)
        return {
            **state.model_dump(),
            "current_prompt": result_dict.get("current_prompt", ""),
            "uploads_in_this_prompt": result_dict.get("uploads_in_this_prompt", 0),
            "documents_markdown": result_dict.get("documents_markdown", []),
            "status": result_dict.get("status", ""),
            "error_msg": result_dict.get("error_msg", ""),
            "goto": result_dict.get("goto", ""),
            "update": result_dict.get("update", {"messages": [""]}),
        }

    async def _update_agent_state(
        self, state: ClimaState, response: str, reasoning: str = None
    ):
        """Atualiza o estado do agente após processamento de uma resposta."""
        self.msg2.conteudo = f"ITEM PROCESSADO : {state.current_item} - {state.current_region}  - Tokens: Total: {state.contador_tokens.total_tokens} - Reasoning: {state.contador_tokens.reasoning_tokens}\n"
        return_dict = await self.clima_actions._update_agent_state(
            state, response, reasoning
        )

        state.messages.append(AIMessage(content=self.msg2.conteudo))

        return {
            **state.model_dump(),
            "item_to_process": return_dict.get("item_to_process", {}),
            "component_processed": return_dict.get("component_processed", {}),
            "componente_to_process": return_dict.get("componente_to_process", {}),
            "axis_processed": return_dict.get("axis_processed", {}),
            "axis_to_process": return_dict.get("axis_to_process", {}),
            "current_item": return_dict.get("current_item", {}),
            "unprocessed_evidences_by_code": return_dict.get(
                "unprocessed_evidences_by_code", {}
            ),
            "unprocessed_evidences_by_link": return_dict.get(
                "unprocessed_evidences_by_link", {}
            ),
        }

    async def finalize_risk_assessment(self, state: ClimaState):
        """Finaliza a avaliação de risco e salva os resultados."""
        await self.clima_actions.finalize_risk_assessment(state)

    async def _call_llm(self, state: ClimaState):
        """Chama o LLM com o prompt atual e processa a resposta."""
        node_name = "Call_LLM"
        await self.sse_handler.send_start_step("Chamando o LLM", node_name)

        prompt = state.current_prompt if isinstance(state.current_prompt, str) else ""

        messages_to_send = [HumanMessage(content=prompt)]

        messages_to_send = normalize_messages(messages_to_send)

        for idx, m in enumerate(messages_to_send):
            logger.info(
                f"Mensagem[{idx}] tipo: {type(m)}, conteúdo (preview): {str(m.content)[:100]}"
            )

        output_parser = StrOutputParser()
        await self.sse_handler.send_start_step("Gerando a resposta", node_name)

        max_retries = 3
        response = None
        reasoning = None

        for attempt in range(max_retries):
            try:
                response, reasoning, _, _ = await LLMHandler.send(
                    self.chatinput.stream,
                    self.sse_handler,
                    self.llm,
                    messages_to_send,
                    "Call_LLM",
                    ChunkStatusTypeEnum.STREAMING.value,
                    output_parser,
                )

                qtd_token_atual = token_util.adicionar_atualizar_quantidade_tokens(
                    state.contador_tokens, self.llm_token_callback.get_tokens()
                )
                state.contador_tokens = qtd_token_atual

                if response and "### RISK ASSESSMENT JSON START ###" in response:
                    logger.info(f"Resposta válida recebida na tentativa {attempt + 1}.")
                    break

                logger.warning(
                    f"Tentativa {attempt + 1}/{max_retries}: A resposta não continha '### RISK ASSESSMENT JSON START ###'. Tentando novamente."
                )

            except Exception as e:
                logger.error(f"Erro ao chamar o LLM na tentativa {attempt + 1}: {e}")
                response = (
                    f"Não foi possível realizar o assessment do item '{state.current_item}', \n"
                    f"Motivo: {str(e)}"
                )
                reasoning = None
                break

        await self._update_agent_state(state, response, reasoning)

        del prompt
        del messages_to_send
        del response
        del reasoning
        gc.collect()

        return {
            **state.model_dump(),
            "messages": [serialize_msg(msg) for msg in state.messages],
        }

    def goto_axis_to_analyse_or_end(self, state: ClimaState) -> str:
        """Retorna rota para próximo nó: Axis_to_Analyse ou END."""
        if state.error:
            return "__end__"
        return "Axis_to_Analyse"

    def goto_new_item(self, state: ClimaState):
        """Retorna rota para próximo nó: Process_Axis ou Finalize_Risk_Assessment."""
        if state.item_to_process and len(state.item_to_process) > 0:
            return "Process_Axis"
        else:
            return "Finalize_Risk_Assessment"
