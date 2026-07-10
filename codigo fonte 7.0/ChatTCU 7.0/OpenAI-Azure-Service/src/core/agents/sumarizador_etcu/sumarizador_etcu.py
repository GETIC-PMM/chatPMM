import logging
from typing import List, Optional, override

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.tools import Tool
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from src.core.agents.base_agent import BaseAgente, EstadoBasicoAgente
from src.core.llm.model_factory import ModelFactory
from src.core.tools.conhecimento_geral_tool import ConhecimentoGeralTool
from src.core.tools.sumarizador_documento_etcu_tool import SumarizadorDocumentoETCUTool
from src.core.tools.sumarizador_peca_processo_etcu_tool import (
    SumarizadorPecaProcessoETCUTool,
)
from src.domain.mensagem import Mensagem
from src.domain.schemas import ChatGptInput
from src.infrastructure.env import (
    MODELOS,
    SYSTEM_PROMPT_TOOL_ROUTER,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import (
    EventSseStreamHandler,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


class EstadoAgenteSumarizador(EstadoBasicoAgente):
    messages: list[BaseMessage]
    contexto: str
    reasoning_for_tool: Optional[str]


class Sumarizador(BaseAgente):
    """
    Classe que representa um agente de sumarização de documentos ou de peças de processo
    """

    def __init__(
        self,
        chatinput: ChatGptInput,
        token,
        historico: List,
        mensagem_sistema: Mensagem,
        mensagem_ia: Mensagem,
        sse_handler: EventSseStreamHandler,
        **kwargs,
    ):
        super().__init__(
            token=token,
            chatinput=chatinput,
            sse_handler=sse_handler,
            mensagem_sistema=mensagem_sistema,
            mensagem_ia=mensagem_ia,
            historico=historico,
            **kwargs,
        )
        self.desenhar_grafo = True
        self.grafo = None

        self.llm = None
        self.llm_com_ferramentas = None
        self.ferramentas: Optional[List[Tool]] = None

        self.sse_handler = sse_handler

        # define os demais atributos
        self.mensagem_sistema.parametro_tipo_busca = None
        self.mensagem_sistema.parametro_nome_indice_busca = None
        self.mensagem_sistema.parametro_quantidade_trechos_relevantes_busca = 1

    @override
    async def _carrega_ferramentas_locais(self) -> List[Tool]:
        return [
            SumarizadorPecaProcessoETCUTool.get_tool(self),
            SumarizadorDocumentoETCUTool.get_tool(self),
            ConhecimentoGeralTool.get_tool(self),
        ]

    @override
    async def _carrega_ferramentas(
        self, nomes_ferramentas_mcp_ignoradas: Optional[List[str]] = None
    ):
        """Carrega as ferramentas de sumarização."""

        if nomes_ferramentas_mcp_ignoradas is None:
            nomes_ferramentas_mcp_ignoradas = []

        return await self._carrega_ferramentas_locais()

    async def __condicao_continuacao(self, estado: EstadoAgenteSumarizador):
        if not estado["messages"]:
            logger.warning("Estado não contém mensagens. Finalizando o fluxo.")
            return END

        ultima_mensagem = estado.get("messages")[-1]

        if ultima_mensagem.tool_calls:
            Bcolors.print_bold_green("### Continuando para node de tools ###")
            Bcolors.print_bold_green(
                f"### Invocando tool {ultima_mensagem.tool_calls[0]['name']} ###"
            )

            await self.sse_handler.send_start_step(
                "Decidindo qual sumarizador utilizar",
                self.__class__.__name__,
            )

            return "ferramentas"

        Bcolors.print_bold_green("### Finalizando ###")
        return END

    @override
    async def _invoca_modelo(self, estado: EstadoAgenteSumarizador):
        messages = estado.get("messages", [])

        (
            _,
            reasoning_content,
            _,
            response,
        ) = await self.call_model(
            messages=messages,
            llm=self.llm_com_ferramentas,
        )

        return {
            **estado,
            "messages": estado["messages"] + [response],
            "reasoning_for_tool": reasoning_content,
        }

    @override
    async def monta_agente(self):
        grafo = StateGraph(EstadoAgenteSumarizador)

        ferramentas = await self._carrega_ferramentas()
        self.llm_com_ferramentas = self.llm_com_ferramentas.bind_tools(ferramentas)

        no_ferramentas = ToolNode(
            ferramentas, handle_tool_errors=self.tool_error_handler.handle_tool_error
        )

        grafo.add_node("sumarizador", self._invoca_modelo)
        grafo.add_node("ferramentas", no_ferramentas)

        grafo.add_edge(START, "sumarizador")
        grafo.add_conditional_edges("sumarizador", self.__condicao_continuacao)
        grafo.add_edge("ferramentas", END)

        self.grafo = grafo.compile()

    async def sumarizar(self):
        """
        Usar esta ferramenta apenas quando for solicitado o \
            resumo de documentos ou peças de processos, também chamados de TC.
        Esta tool NÃO trata de jurisprudência NEM de normativos
        (portarias, resoluções, decisões normativas e instruções normativas).  \
            NÃO usar em conjunto com outras
        ferramentas.  Parâmetros válidos incluem: "texto"
        """
        self.ferramentas = await self._carrega_ferramentas()

        self.llm_com_ferramentas = MODELOS["TOOL_ROUTER"]
        self.llm = MODELOS[self.chatinput.parametro_modelo_llm]

        self.llm_com_ferramentas = ModelFactory.get_model(
            token=self.token,
            model=self.llm_com_ferramentas,
            stream=self.chatinput.stream,
            max_tokens_out=self.llm_com_ferramentas["max_tokens_out"],
            websearch=False,
            raciocinio=False,
        )

        self.llm = ModelFactory.get_model(
            token=self.token,
            model=self.llm,
            stream=self.chatinput.stream,
            max_tokens_out=self.llm["max_tokens_out"],
            websearch=False,
            raciocinio=self.chatinput.raciocinio,
        )

        if not self.grafo:
            await self.monta_agente()

        mensagens = [
            SystemMessage(SYSTEM_PROMPT_TOOL_ROUTER),
            HumanMessage(content=self.chatinput.prompt_usuario),
        ]

        mensagens = self.historico + mensagens

        initial_state = {"messages": mensagens}

        return await self.grafo.ainvoke(initial_state)
