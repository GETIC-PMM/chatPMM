import json
import logging
import traceback
from typing import List, Literal, Optional, override

from langchain.schema import Document
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.tools import Tool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from src.core.agents.base_agent import ETCU_TOOLS, BaseAgente, EstadoBasicoAgente
from src.core.llm import model_factory
from src.core.tools.agp_tool import AGPTool
from src.core.tools.conhecimento_geral_tool import ConhecimentoGeralTool
from src.core.tools.perfis_etcu_tool import PerfisETCUTool
from src.core.tools.sumarizador_etcu_tool import SumarizadorTool
from src.domain.llm.callback.chat_async_iterator_callback_handler import (
    ChatAsyncIteratorCallbackHandler,
)
from src.domain.mensagem import Mensagem, WebSearchMetadata
from src.domain.nome_indice_enum import NomeIndiceEnum
from src.domain.schemas import ChatGptInput
from src.domain.tipo_busca_enum import TipoBuscaEnum
from src.domain.trecho import Trecho
from src.infrastructure.env import (
    INDEX_NAME_AGENTE_AGP_CONECTA,
    INDEX_NAME_AGENTE_AGP_RUDI,
    MODELOS,
    SYSTEM_PROMPT_TOOL_ROUTER,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import (
    EventSseStreamHandler,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.roles import DESENVOLVEDOR, PREVIEW

logger = logging.getLogger(__name__)


class AgentState(EstadoBasicoAgente):
    messages: list[BaseMessage]
    sources: Optional[List[Document] | str]
    tool_called: bool = False
    tool_called_name: Optional[str] = None
    reasoning_for_tool: Optional[str] = None


class ToolManagerAgent(BaseAgente):
    def __init__(
        self,
        chatinput: ChatGptInput,
        sse_handler: EventSseStreamHandler,
        mensagem_sistema: Mensagem,
        mensagem_ia: Mensagem,
        prompt,
        token,
        historico: List,
        llm_builder: Optional[callable] = None,
        **kwargs,
    ):
        super().__init__(
            token,
            chatinput,
            sse_handler,
            mensagem_sistema,
            mensagem_ia,
            historico,
            **kwargs,
        )

        logger.info(Bcolors.string_bold_green("Inicializando ToolManagerAgent..."))

        self.llm_builder = llm_builder
        self.model_factory = model_factory
        self.prompt = prompt
        self.llm: BaseChatModel = None
        self.llm_tool_call: BaseChatModel = None
        self.iteracoes = 0

    @override
    async def _carrega_ferramentas_locais(self) -> List[Tool]:
        # @tool
        # async def perfis_etcu():
        #     """
        #     Busca serviços administrativos internos no índice perfis_siga_etcu e retorna top_k trechos relevantes.
        #     """
        #     logger.info("Usando implementação legada para a ferramenta 'perfis_etcu'")
        #     retr = PerfisETCURetriever(
        #         system_message=self.system_message,
        #         top_k=self.chatinput.top_documentos,
        #         login=self.token.login,
        #         prompt_usuario=self.chatinput.prompt_usuario,
        #         usr_roles=roles,
        #         llm=self.llm,
        #         token=self.token,
        #     )
        #     sources: List[Document] = await retr.get_trechos_relevantes()
        #     self.ai_message.arquivos_busca = self.system_message.arquivos_busca
        #     return sources

        tools = [
            SumarizadorTool.get_tool(self),
            ConhecimentoGeralTool.get_tool(self),
        ]

        if DESENVOLVEDOR in self.token.siga_roles or PREVIEW in self.token.siga_roles:
            extended = [
                PerfisETCUTool.get_tool(self),
                AGPTool.get_tool(self, INDEX_NAME_AGENTE_AGP_RUDI),
                AGPTool.get_tool(self, INDEX_NAME_AGENTE_AGP_CONECTA),
            ]
            tools.extend(extended)

        return tools

    @override
    async def _invoca_modelo(self, estado: AgentState):
        try:
            self.iteracoes = self.iteracoes + 1

            messages = estado.get("messages", [])
            tool_called = estado.get("tool_called", False)

            Bcolors.print_bold_blue("### Chamando o modelo ###")

            last_message = messages[-1] if messages else None

            await self.sse_handler.send_start_step(
                "Enviando o prompt ao modelo e solicitando a resposta",
                self.__class__.__name__,
            )

            full_response: BaseMessage = None

            if (
                last_message
                and not isinstance(last_message, ToolMessage)
                and not tool_called
            ):
                Bcolors.print_bold_blue(
                    "### Chamando o modelo para definir a tool ou responder com conhecimento geral ###"
                )

                system_msg = SystemMessage(SYSTEM_PROMPT_TOOL_ROUTER)

                (
                    full_response,
                    reasoning_content,
                    trechos_utilizados,
                    response,
                ) = await self.call_model(
                    messages=[system_msg] + messages[1:],
                    llm=self.llm_tool_call,
                )

                return {
                    **estado,
                    "messages": estado["messages"] + [response],
                    "reasoning_for_tool": reasoning_content,
                }

            Bcolors.print_bold_blue(
                "### Chamando o modelo para responder com base nos sources do MCP ###"
            )

            updated_messages = await self.__remove_last_two_messages(messages)

            (
                full_response,
                reasoning_content,
                trechos_utilizados,
                response,
            ) = await self.call_model(
                messages=updated_messages,
                llm=self.llm,
                output_schema=self.saida_estruturada,
            )

            Bcolors.print_bold_pink(f"resoning_content: {reasoning_content}")

            await self.define_tool_or_answer(
                full_response, trechos_utilizados, reasoning_content
            )

            new_state = estado["messages"] + [
                AIMessage(
                    content=full_response,
                    response_metadata=(
                        response.response_metadata
                        if hasattr(response, "response_metadata")
                        and response.response_metadata
                        else {}
                    ),
                )
            ]

            return {**estado, "messages": new_state}
        except Exception as e:
            traceback.print_exc()
            logger.error(f"Erro ao invocar o modelo: {e}")
            return {**estado, "messages": estado.get("messages", [])}

    async def __should_continue(
        self, state: AgentState
    ) -> Literal["tools", "format_sources", END]:
        """
        Decide se deve continuar o fluxo para chamar uma ferramenta, formatar fontes ou encerrar o fluxo.

        :param state: Estado atual do agente.
        :return: Próxima etapa do fluxo ou END se concluído.
        """
        try:
            self.iteracoes = self.iteracoes + 1

            if self.iteracoes + 1 >= 15:
                logger.warning(
                    Bcolors.print_color(
                        Bcolors.FAIL,
                        "Número máximo de iterações atingido. Finalizando o fluxo.",
                    )
                )
                return END

            if not state["messages"]:
                logger.warning("Estado não contém mensagens. Finalizando o fluxo.")
                return END

            last_message = state.get("messages")[-1]

            logger.info(f"Tipo da última mensagem: {type(last_message).__name__}")

            Bcolors.print_bold_blue("### Verificando se deve continuar ###")

            if isinstance(last_message, ToolMessage):
                content = last_message.content

                try:
                    content_dict = json.loads(content)
                    content = content_dict
                except json.JSONDecodeError:
                    # traceback.print_exc()
                    Bcolors.print_bold_red(
                        "### O conteúdo não é JSON, continuando como string ###"
                    )

                if isinstance(content, dict) and "structuredContent" in content:
                    if content["structuredContent"]:
                        Bcolors.print_bold_green(
                            "### Continuando para node format_sources ###"
                        )

                        return "format_sources"

                elif isinstance(content, str):
                    Bcolors.print_bold_green("### Finalizando ###")

                    self.mensagem_ia.arquivos_busca = (
                        "Conhecimento Geral"
                        if self.mensagem_sistema.arquivos_busca is None
                        else self.mensagem_sistema.arquivos_busca
                    )

                    return END

            if isinstance(last_message, AIMessage):
                Bcolors.print_bold_green("### Continuando para node de tools ###")
                if (
                    (last_message.tool_calls is not None)
                    and (len(last_message.tool_calls) > 0)
                    and (last_message.tool_calls[0] is not None)
                ):
                    tool_name = last_message.tool_calls[0]
                    Bcolors.print_bold_blue(
                        f"### Ferramenta a ser chamada: {tool_name} ###"
                    )

                    # desabilita a websearch se a tool selecionada for diferente de conhecimento geral
                    if tool_name.get("name", None) != "conhecimento_geral":
                        logger.info(
                            Bcolors.string_bold_orange(
                                "Desabilitando web search para ferramenta selecionada: "
                                + str(tool_name)
                            )
                        )
                        await self.__instancia_modelos(websearch=False)

                    await self.sse_handler.send_start_step(
                        "Invocando a ferramenta e obtendo dados de contextualização",
                        self.__class__.__name__,
                    )
                    return "tools"

            if isinstance(last_message, AIMessage):
                raciocinio = state.get("reasoning_for_tool", "")
                raciocinio = raciocinio + "\n" if raciocinio else ""

                if raciocinio and self.mensagem_ia.raciocinio:
                    self.mensagem_ia.raciocinio = (
                        raciocinio + self.mensagem_ia.raciocinio
                    )

                self.mensagem_ia.arquivos_busca = (
                    "Conhecimento Geral"
                    if self.mensagem_sistema.arquivos_busca is None
                    else self.mensagem_sistema.arquivos_busca
                )

                self.mensagem_ia.conteudo = last_message.content
                self.mensagem_ia.web_search_metadados = (
                    WebSearchMetadata.model_validate(
                        last_message.response_metadata.get("web_search_metadata")
                    )
                    if hasattr(last_message, "response_metadata")
                    and last_message.response_metadata
                    and "web_search_metadata" in last_message.response_metadata
                    else None
                )

            Bcolors.print_bold_green("### Finalizando ###")

            return END

        except Exception as e:
            traceback.print_exc()
            logger.error(f"Erro ao verificar continuação do fluxo: {e}")
            return END

    def __transform_sources_in_trechos(self, sources: List[Document]) -> List[Trecho]:
        """
        Transforma uma lista de Documentos em uma lista de Trechos e atualiza a mensagem do sistema.

        :param sources: Lista de Documentos obtidos.
        :return: Lista de Trechos transformados.
        """
        trechos: List[Trecho] = []

        arquivo_busca = None
        tipo_busca = None
        data_atualizacao = None
        nome_indice = None
        top_k = None

        # @TODO verificar o ajuste do conteudo realizado pela retriever de normas

        for doc in sources:
            trecho = Trecho(
                pagina_arquivo=doc.metadata.get(
                    "pagina_arquivo",
                    None,
                    # agp precisa de página
                ),
                conteudo=doc.page_content,
                parametro_tamanho_trecho=doc.metadata.get("tamanho_trecho", None),
                search_score=doc.metadata.get("search_score", None),
                id_registro=doc.metadata.get("source", None),
                link_sistema=doc.metadata.get("link_sistema", None),
            )
            trechos.append(trecho)

            arquivo_busca = doc.metadata.get("arquivo_busca", None)
            tipo_busca = doc.metadata.get("tipo_busca", None)
            data_atualizacao = doc.metadata.get("data_atualizacao", None)
            nome_indice = doc.metadata.get("nome_indice", None)
            top_k = doc.metadata.get("top_k", None)

        self.mensagem_sistema.arquivos_busca = arquivo_busca
        self.mensagem_sistema.parametro_tipo_busca = (
            TipoBuscaEnum(tipo_busca) if tipo_busca else None
        )
        self.mensagem_sistema.parametro_nome_indice_busca = (
            NomeIndiceEnum(nome_indice) if nome_indice else None
        )
        self.mensagem_sistema.parametro_quantidade_trechos_relevantes_busca = top_k
        self.mensagem_sistema.data_atualizacao_base_conhecimento = data_atualizacao
        self.mensagem_sistema.trechos = trechos

        return trechos

    def __extract_sources(self, message: ToolMessage):
        """
        Extrai as fontes do ToolMessage.

        :param message: Mensagem retornada pela ferramenta.
        :return: Conteúdo extraído, fontes como lista de Documentos e nome da ferramenta chamada.
        """

        tool_called_name = message.name

        # transformar o message.content em um dicionário
        content = json.loads(message.content)
        sources = None

        if (
            isinstance(content, dict)
            and "structuredContent" in content
            and content["structuredContent"]
        ):
            Bcolors.print_bold_pink("Extraindo fontes estruturadas")

            if content["content"]:
                Bcolors.print_bold_green(content["content"][0]["text"])

            sources = [Document(**d) for d in content["structuredContent"]]

            self.__transform_sources_in_trechos(sources)

            return content, sources, tool_called_name

        if isinstance(content, dict) and "content" in content and content["content"]:
            Bcolors.print_bold_pink("Extraindo fontes textuais")

            sources = [Document(page_content=txt["text"]) for txt in content["content"]]

            return content, sources, tool_called_name

        return content, sources, tool_called_name

    async def __format_sources(self, state: AgentState):
        """
        Formata as fontes obtidas ao executar a ferramenta para o formato esperado pelo usuário.

        :param state: Estado atual do agente.
        :return: Estado atualizado com as fontes formatadas.
        """

        messages = state.get("messages")

        last_message = messages[-1]

        sources = None

        if isinstance(last_message, ToolMessage):
            Bcolors.print_bold_green("### Formatando as fontes ###")

            await self.sse_handler.send_start_step(
                "Tratando os dados de contextualização",
                self.__class__.__name__,
            )

            sys_msg = messages[0]

            content, sources, tool_called_name = self.__extract_sources(last_message)

            if isinstance(sources, List):
                Bcolors.print_bold_green("### Fontes encontradas como uma lista ###")

                formatted_sources = "\n\n".join(
                    [f"* {doc.page_content}" for _, doc in enumerate(sources)]
                )

                formatted_sources = f"\n\n{formatted_sources}"

                if isinstance(sys_msg.content, str):
                    # corrige o problema de formatação quando o sys_msg já foi formatado antes
                    sys_msg.content = sys_msg.content.replace(
                        "{{sources}}", "{sources}"
                    )

                    sys_msg.content = sys_msg.content.format(sources=formatted_sources)
                elif isinstance(sys_msg.content, list):
                    content = sys_msg.content[0]

                    if isinstance(content, dict):
                        # corrige o problema de formatação quando o sys_msg já foi formatado antes
                        content["text"] = content["text"].replace(
                            "{{sources}}", "{sources}"
                        )

                        # formata o texto com as fontes
                        content["text"] = content["text"].format(
                            sources=formatted_sources
                        )

                    sys_msg.content[0] = content

                messages[0] = sys_msg

            new_state = {
                **state,
                "messages": messages,
                "tool_called": True,
                "tool_called_name": tool_called_name,
                "sources": sources,
            }

            return new_state

        if sources is None and not self.mensagem_sistema.arquivos_busca:
            Bcolors.print_bold_red("### Fontes não encontradas ###")

            self.mensagem_ia.arquivos_busca = "Conhecimento Geral"

            if isinstance(sys_msg.content, str):
                start_index = sys_msg.content.find("Responda APENAS com os fatos")
                sys_msg.content = sys_msg.content[:start_index]
            elif isinstance(sys_msg.content, list):
                content = sys_msg.content[0]

                if isinstance(content, dict):
                    start_index = content["text"].find("Responda APENAS com os fatos")
                    content["text"] = content["text"][:start_index]

                sys_msg.content[0] = content

            return {
                **state,
                "messages": messages,
                "tool_called": True,
                "tool_called_name": "Conhecimento Geral",
            }

        return state

    async def __remove_last_two_messages(self, messages):
        """
        Remove a última mensagem que gerou a call da tool e a resposta da tool.
        Isso é necessário para evitar que o modelo veja a chamada da ferramenta e sua resposta.

        :param messages: Lista de mensagens do estado atual.
        :return: Lista de mensagens atualizada.
        """
        last_message = messages[-1]

        if isinstance(last_message, ToolMessage):
            # remove a message que gerou a call da tool e a resposta da tool
            updated_messages = messages[:-2]

            Bcolors.print_bold_pink(f"Quantidade de mensagens: {len(messages)}")
            Bcolors.print_bold_pink(
                f"Quantidade de mensagens atualizadas: {len(updated_messages)}"
            )

            return updated_messages

        return messages

    async def __instancia_modelos(self, websearch: Optional[bool] = True):
        logger.info(Bcolors.string_bold_green("Instanciando os modelos..."))

        ws = True

        if not websearch or not self.chatinput.busca_web:
            logger.info(
                Bcolors.string_bold_orange(
                    "Instanciando modelos com websearch desabilitado..."
                )
            )
            ws = False

        if self.llm_builder is not None:
            self.llm = self.llm_builder(
                arg_model=self.chatinput.parametro_modelo_llm,
                prompt=self.prompt,
                arg_websearch=ws,
                arg_raciocinio=self.chatinput.raciocinio,
            )
            self.llm_tool_call = self.llm_builder(
                arg_model=MODELOS["TOOL_ROUTER"], prompt=self.prompt
            )
        else:
            logger.error(
                Bcolors.string_bold_red(
                    "LLM builder não fornecido. Não foi possível instanciar os modelos."
                )
            )
            raise ValueError(
                "LLM builder não fornecido. Não foi possível instanciar os modelos."
            )

        logger.info(Bcolors.string_bold_green("Modelos instanciados com sucesso!"))

        # remove o callback de stream antigo
        self.llm.callbacks = [
            cb
            for cb in self.llm.callbacks
            if not isinstance(cb, ChatAsyncIteratorCallbackHandler)
        ]

        self.llm_tool_call.callbacks = [
            cb
            for cb in self.llm_tool_call.callbacks
            if not isinstance(cb, ChatAsyncIteratorCallbackHandler)
        ]

    @override
    async def monta_agente(self):
        logger.info(Bcolors.string_bold_green("Montando o Agente com LangGraph..."))

        workflow = StateGraph(MessagesState)

        await self.__instancia_modelos()

        tools = await self._carrega_ferramentas(ETCU_TOOLS)

        self.llm_tool_call = self.llm_tool_call.bind_tools(tools)

        tool_node = ToolNode(
            tools, handle_tool_errors=self.tool_error_handler.handle_tool_error
        )

        workflow.add_node("agent", self._invoca_modelo)
        workflow.add_node("tools", tool_node)
        workflow.add_node("format_sources", self.__format_sources)

        workflow.add_edge(START, "agent")
        workflow.add_conditional_edges("agent", self.__should_continue)
        workflow.add_conditional_edges("tools", self.__should_continue)
        workflow.add_edge("format_sources", "agent")

        app = workflow.compile()
        logger.info("Fluxo LangGraph compilado com sucesso.")

        return app
