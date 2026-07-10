import logging
from abc import ABC, abstractmethod
from typing import Any, List, Optional, TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.tools import Tool

from src.core.agents.handler_errors.tool_error_handler import HandleToolError
from src.core.tools.administrativo_tool import AdministrativoTool
from src.core.tools.jurisprudencia_selecionada_tool import JurisprudenciaSelecionadaTool
from src.core.tools.normas_tool import NormasTool
from src.decorator.timer import timer
from src.domain.mensagem import Mensagem
from src.domain.schemas import ChatGptInput
from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkStatusTypeEnum,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import (
    EventSseStreamHandler,
    LLMHandler,
)
from src.infrastructure.mcp.client import MCPToolManager
from src.infrastructure.security_tokens import DecodedToken

logger = logging.getLogger(__name__)


ETCU_TOOLS = [
    "obter_conteudo_peca_por_processo_e_numero_peca",
    "obter_documento_conteudo_peca_etcu",
    "obter_pecas_processo_etcu",
    "obter_nome_relator_processo",
    # ferramentas utilizadas pelos agentes de sumarização ETCU
    "obter_insumos_sumarizacao_peca_por_id_documento",
    "obter_insumos_sumarizacao_peca_por_processo_e_numero_peca",
]

USE_MCP_ETCU_TOOLS = False


class EstadoBasicoAgente(TypedDict):
    mensagens: list[BaseMessage]


class BaseAgente(ABC):
    def __init__(
        self,
        token: DecodedToken,
        chatinput: ChatGptInput,
        sse_handler: EventSseStreamHandler,
        mensagem_sistema: Mensagem,
        mensagem_ia: Mensagem,
        historico: Optional[List[BaseMessage]] = None,
        **kwargs,
    ):
        self.token = token
        self.sse_handler: EventSseStreamHandler = sse_handler
        self.chatinput: ChatGptInput = chatinput
        self.mensagem_sistema: Mensagem = mensagem_sistema
        self.mensagem_ia: Mensagem = mensagem_ia
        self.historico: Optional[List[BaseMessage]] = historico if historico else []

        self.tool_error_handler = HandleToolError(self.sse_handler)

        # Define a estrutura da saida estruturada. Ela deve ser repassada ao call_model quando for necessária
        self.saida_estruturada = kwargs.get("output_schema", None)

    @timer(logger)
    async def call_model(
        self, messages: List[BaseMessage], llm: BaseChatModel, **kwargs
    ):
        output_parser = StrOutputParser()

        return await LLMHandler.send(
            absolute_stream=self.chatinput.stream,
            sse_handler=self.sse_handler,
            messages=messages,
            llm=llm,
            node_name=self.__class__.__name__,
            output_parser=output_parser,
            status_node=ChunkStatusTypeEnum.STREAMING.value,
            trechos=self.mensagem_sistema.trechos,
            output_schema=kwargs.get("output_schema", None),
        )

    async def define_tool_or_answer(
        self, full_response, trechos_utilizados, reasoning_content
    ):
        raciocinio = reasoning_content if reasoning_content else None

        self.mensagem_ia.conteudo = full_response
        self.mensagem_ia.trechos = trechos_utilizados
        self.mensagem_ia.raciocinio = raciocinio
        self.mensagem_ia.arquivos_busca = self.mensagem_sistema.arquivos_busca
        self.mensagem_ia.parametro_quantidade_trechos_relevantes_busca = (
            self.mensagem_sistema.parametro_quantidade_trechos_relevantes_busca
        )
        self.mensagem_ia.parametro_tipo_busca = (
            self.mensagem_sistema.parametro_tipo_busca
        )
        self.mensagem_ia.parametro_nome_indice_busca = (
            self.mensagem_sistema.parametro_nome_indice_busca
        )
        self.mensagem_ia.data_atualizacao_base_conhecimento = (
            self.mensagem_sistema.data_atualizacao_base_conhecimento
        )

    @abstractmethod
    async def _carrega_ferramentas_locais(self) -> List[Tool]:
        """
        Carrega ferramentas locais.

        :return: Lista de ferramentas locais.
        """
        pass

    async def _carrega_ferramentas(
        self, nomes_ferramentas_mcp_ignoradas: Optional[List[str]] = None
    ) -> List[Tool]:
        """
        Carrega ferramentas locais e ferramentas MCP, mesclando-as.
        Ferramentas MCP com nomes em `nomes_ferramentas_mcp_ignoradas` serão ignoradas.

        :param nomes_ferramentas_mcp_ignoradas: Lista de nomes de ferramentas MCP a serem ignoradas.
        :return: Lista mesclada de ferramentas disponíveis.
        """

        local_tools: List[Tool] = await self._carrega_ferramentas_locais()

        tools_legadas = [
            JurisprudenciaSelecionadaTool.get_tool(self),
            NormasTool.get_tool(self),
            AdministrativoTool.get_tool(self),
        ]

        if nomes_ferramentas_mcp_ignoradas is None:
            nomes_ferramentas_mcp_ignoradas = [] if USE_MCP_ETCU_TOOLS else ETCU_TOOLS

        mcp_tools: List[Tool] = []
        logger.info("Descobrindo e carregando tools MCP automaticamente...")

        try:
            mcp_manager = MCPToolManager(self.token)

            discovered = await mcp_manager.discover_mcp_tools()
            discovered = []

            if discovered:
                mcp_tools = [t for t in discovered if hasattr(t, "name")]
            else:
                logger.info(
                    "Descoberta MCP retornou lista vazia (verificar URL/headers)."
                )
        except Exception:
            logger.exception(
                "Falha na descoberta MCP; seguindo apenas com tools locais"
            )

        merged: List[Tool] = []

        if not mcp_tools:
            local_tools.extend(tools_legadas)

        if mcp_tools:
            mcp_names = [
                t.name
                for t in mcp_tools
                if t.name not in nomes_ferramentas_mcp_ignoradas
            ]
            merged = [t for t in mcp_tools if t.name in mcp_names]
            added_local = []

            for lt in local_tools:
                if lt.name not in mcp_names:
                    merged.append(lt)
                    added_local.append(lt.name)

            logger.info(
                "Total de tools disponíveis: %d (%d MCP + %d locais adicionadas: %s)",
                len(merged),
                len(mcp_tools),
                len(added_local),
                ", ".join(added_local) if added_local else "nenhuma",
            )

            logger.info(
                "Tools MCP e locais disponíveis: %s",
                ", ".join(t.name for t in merged),
            )

            return merged

        # Caso não haja tools MCP ou MCP esteja desabilitado, retorna apenas as locais
        logger.info(
            "Usando apenas tools locais: %s", ", ".join(t.name for t in local_tools)
        )

        return local_tools

    @classmethod
    async def invoca_ferramenta(
        cls, tools: List[Tool], nome: str, args: dict
    ) -> Optional[Tool]:
        """
        Invoca uma ferramenta pelo nome com os argumentos fornecidos.

        :param tools: Lista de ferramentas disponíveis.
        :param nome: Nome da ferramenta a ser invocada.
        :param args: Argumentos a serem passados para a ferramenta.
        :return: Resultado da invocação da ferramenta ou None se não encontrada.
        """

        for tool in tools:
            if tool.name == nome:
                return await tool.ainvoke(args)
        return None

    @abstractmethod
    async def _invoca_modelo(self, estado: EstadoBasicoAgente) -> dict[str, Any]:
        """
        Invoca o modelo com o estado fornecido.
        :param estado: Estado atual do agente.

        :return: Estado atualizado após a invocação do modelo.
        """
        pass

    @abstractmethod
    async def monta_agente(self):
        """
        Monta o agente, preparando-o para operação.

        :return: O agente compilado e pronto para uso.
        """
        pass
