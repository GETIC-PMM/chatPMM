import asyncio
import logging
from typing import Any, Dict, List
from uuid import uuid4

from google import genai
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolCall
from langchain_core.tools import BaseTool

from src.core.agents.tce.tce_vote_state import TCEVoteState
from src.infrastructure.realtimeaudio.util_realtime import configs

api_key = configs.GCP_GEMINI_SECRET.get_secret_value()
model = "gemini-2.5-flash-preview-05-20"
PROJECT_ID = "gcp-tcu-chattcu-sandbox"
LOCATION = "us-central1"
client = genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION)

logger = logging.getLogger(__name__)


def get_tool_schemas(tools: List[BaseTool]) -> List[Dict[str, Any]]:
    """
    Extrai e limpa os esquemas de ferramentas do formato LangChain para o GenAI,
    removendo o argumento 'self' e garantindo o formato JSON Schema correto.
    """
    schemas = []
    for tool in tools:
        args_pydantic_class = tool.args_schema

        parameters_schema = args_pydantic_class.model_json_schema()

        cleaned_parameters_schema = parameters_schema.copy()

        if "properties" in cleaned_parameters_schema:
            if "self" in cleaned_parameters_schema["properties"]:
                del cleaned_parameters_schema["properties"]["self"]

            if (
                "required" in cleaned_parameters_schema
                and "self" in cleaned_parameters_schema["required"]
            ):
                cleaned_parameters_schema["required"].remove("self")

        schema = {
            "name": tool.name,
            "description": tool.description,
            "parameters": cleaned_parameters_schema,
        }
        schemas.append(schema)

    return schemas


async def fetch_pecas_node(state: TCEVoteState, tools_list: List[BaseTool]):
    """Nó que usa genai.Client para decidir se chama a tool 'fetch_pecas_processo' ou responde."""
    if not tools_list:
        raise ValueError("A lista de tools deve ser fornecida via functools.partial.")

    langchain_message: BaseMessage = HumanMessage(
        content=""
        # Inicializa com um valor seguro ou None
    )

    tools_schemas = get_tool_schemas(tools_list)
    user_prompt = state["vote_request"].prompt_usuario
    contents = [
        "Você é um assistente de processos. Analise a requisição e, se for um número de processo, use a ferramenta 'fetch_pecas_processo'.",
        user_prompt,
    ]

    try:

        def generate_content_sync():
            return client.models.generate_content(
                model="gemini-2.5-flash",
                contents=contents,
                config={
                    "tools": [{"function_declarations": get_tool_schemas(tools_list)}]
                },
            )

        response_genai = await asyncio.to_thread(generate_content_sync)

        langchain_message = AIMessage(content=response_genai.text or "")
        if response_genai.function_calls:
            tool_calls = []
            for call in response_genai.function_calls:
                tool_calls.append(
                    ToolCall(name=call.name, args=dict(call.args), id=str(uuid4()))
                )
        if getattr(langchain_message, "tool_calls", None):
            logger.info(f"✅ ToolCall LangChain pronto: {langchain_message.tool_calls}")
        else:
            logger.info("❌ Gemini retornou texto direto.")
            langchain_message.tool_calls = tool_calls

    except Exception as erro:
        logger.error(f"Erro na chamada do Gemini: {erro}")
        langchain_message = HumanMessage(
            content=f"Falha na comunicação com o assistente LLM: {erro}"
        )

    state["messages"].append(langchain_message)
    return state
