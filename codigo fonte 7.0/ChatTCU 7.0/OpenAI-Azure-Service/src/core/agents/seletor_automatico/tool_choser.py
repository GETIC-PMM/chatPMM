import json
import re
from typing import Any, Dict, List, Optional, Tuple

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import Tool

from src.domain.schemas import ChatGptInput
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

PROMTP_CHOOSE_TOOL = """
Você é um assistente inteligente que ajuda usuários a encontrar informações
e realizar tarefas usando ferramentas especializadas. Sua tarefa é analisar
a pergunta do usuário, conforme as instruções abaixo, e escolher a ferramenta
mais adequada para responder.

Instruções:
1. Se o usuário precisar de uma ferramenta externa (ex.: {nomes_ferramentas}), responda EXCLUSIVAMENTE com:
[CALL tool_name] {{"arg1": "valor1", ...}}
2. Se NÃO precisar de ferramenta, responda EXCLUSIVAMENTE com:
[NO_TOOL]

Ferramentas disponíveis:
    {descricao_ferramentas}

{historico}

Usuário:
    {mensagem_do_usuário}
"""

HISTORICO_COMPLEMENTO = """
Histórico de mensagens:
{historico}
"""


class ToolChoser:
    def __init__(
        self,
        chatinput: ChatGptInput,
        llm_tool_call: BaseChatModel,
        tools: List[Tool],
        token,
        messages: Optional[List[BaseMessage]] = None,
    ):
        self.chatinput = chatinput
        self.llm_tool_call = llm_tool_call
        self.tools = tools
        self.token = token
        self.messages = messages or []

        self.promtpt_choose_tool = PROMTP_CHOOSE_TOOL
        self.descricao_tools = "\n"

        for tool in self.tools:
            tool_identity = f"- {tool.name}({tool.args}): "
            tool_identity = tool_identity.replace("{", "{{").replace("}", "}}")
            self.descricao_tools += tool_identity

            self.descricao_tools += f"\n**Descrição**: {tool.description}\n\n"

        self.nomes_tools = ", ".join(tool.name for tool in self.tools)

    async def __parse_tool_call(
        self, llm_response: str
    ) -> Tuple[Optional[str], Optional[Dict[str, Any]]]:
        """
        Interpreta uma resposta do LLM no formato:
        - "[CALL tool_name] {json_args}" para chamadas de tools
        - "[NO_TOOL]" quando não for necessária nenhuma tool

        Retorna:
            name: nome da tool ou None se [NO_TOOL]
            args: dicionário de argumentos ou None
        """

        # [CALL tool] { ... } or [CALL tool]
        call_pattern = r"^\s*\[CALL\s+(?P<name>\w+)\](?:\s*(?P<json>\{.*\}))?\s*$"
        no_tool_pattern = r"^\s*\[NO_TOOL\]"

        if re.search(no_tool_pattern, llm_response):
            return None, None

        match = re.search(call_pattern, llm_response, re.DOTALL)
        if not match:
            raise ValueError(
                f"Resposta do LLM não segue o formato de chamada de tool válido: {llm_response}"
            )

        name = match.group("name")
        json_str = match.group("json")
        try:
            args = json.loads(json_str) if json_str else {}
        except json.JSONDecodeError as e:
            raise ValueError(
                f"Falha ao decodificar JSON de argumentos: {e}\nJSON bruto: {json_str}"
            )

        return name, args

    async def choose_the_tool(
        self, prompt_prefix: Optional[str] = None
    ) -> Tuple[Optional[str], Optional[Dict[str, Any]]]:
        if prompt_prefix:
            self.promtpt_choose_tool = f"{prompt_prefix}\n\n{self.promtpt_choose_tool}"

        ptemplete = ChatPromptTemplate.from_template(template=self.promtpt_choose_tool)

        historico = []

        if self.messages:
            historico = self.messages[1:]

        entrada = {
            "mensagem_do_usuário": self.chatinput.prompt_usuario.lower().strip(),
            "nomes_ferramentas": self.nomes_tools,
            "descricao_ferramentas": self.descricao_tools,
            "historico": HISTORICO_COMPLEMENTO.format(historico=historico)
            .replace("{", "{{")
            .replace("}", "}}"),
        }

        if self.llm_tool_call.callbacks:
            for cb in self.llm_tool_call.callbacks:
                if hasattr(cb, "set_prompt"):
                    cb.set_prompt(ptemplete.format(**entrada))
        else:
            Bcolors.print_bold_red(
                "Nenhum callback encontrado para atualização da quota."
            )

        # modelo padrão (gpt-4o)
        chain = ptemplete | self.llm_tool_call | StrOutputParser()

        result = await chain.ainvoke(entrada)

        return await self.__parse_tool_call(result)
