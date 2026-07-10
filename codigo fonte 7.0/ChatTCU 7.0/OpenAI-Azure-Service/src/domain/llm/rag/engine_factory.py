import logging
from typing import Any, Optional

from src.domain.agent_core import AgentCore
from src.domain.schemas import ChatGptInput
from src.infrastructure.env_agent_config import get_agent_config
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.security_tokens import DecodedToken
from src.service import base_conhecimento_service

VERBOSE = True
logger = logging.getLogger(__name__)


class EngineFactory:
    @staticmethod
    async def create_engine(
        chat_id: Optional[str],
        chat_input: ChatGptInput,
        token: DecodedToken,
        app_origem: str,
        client_app_header: str,
        sse_handler: Optional[EventSseStreamHandler] = None,
        structured_output: Optional[Any] = None,
    ):
        agent = None
        if (
            chat_input.arquivos_selecionados_prontos
            and len(chat_input.arquivos_selecionados_prontos) > 0
            and chat_input.tool_selecionada is None
        ) or (
            chat_input.arquivos_selecionados
            and len(chat_input.arquivos_selecionados) > 0
            and chat_input.tool_selecionada is None
        ):
            chat_input.tool_selecionada = None
            agent = get_agent_config()["RAGDocumentos"]
        elif chat_input.tool_selecionada is not None:
            if chat_input.tool_selecionada == "CONHECIMENTOGERAL":
                agent = get_agent_config()["LLM"]
            elif chat_input.tool_selecionada in [
                "AGP_RUDI",
                "AGP_CONECTA",
            ]:
                agent = get_agent_config()["ConversationalRAGWithToolAGP"]
            else:
                agent = get_agent_config()["EspecificTollRag"]
        else:
            agent = get_agent_config()["ConversationalRAG"]

        await EngineFactory.adicionar_prompt_sistema(agent, chat_input, token)

        return AgentCore(
            chat_id=chat_id,
            chatinput=chat_input,
            agent=agent,
            app_origem=app_origem,
            token=token,
            client_app_header=client_app_header,
            sse_handler=sse_handler,
            structured_output=structured_output,
        )

    @staticmethod
    async def adicionar_prompt_sistema(agent, chat_input: ChatGptInput, token):
        prompt_sistema = await EngineFactory.verifica_prompt_customizado(chat_input)

        if prompt_sistema is not None:
            agent.msg_sistema = prompt_sistema

            if chat_input.tool_selecionada not in ["CONHECIMENTOGERAL", "SUMARIZACAO"]:
                agent.msg_sistema += "\n\n###" + get_agent_config()["SOURCE"]

    @staticmethod
    async def verifica_prompt_customizado(chat_input: ChatGptInput):
        return await base_conhecimento_service.verifica_prompt_customizado(chat_input)
