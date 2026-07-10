import logging
from abc import abstractmethod
from typing import List, Literal, Optional, override

from langchain.schema import Document
from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import BaseChatPromptTemplate, ChatPromptTemplate
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import Tool
from langgraph.graph import END

from src.core.agents.base_agent import BaseAgente, EstadoBasicoAgente
from src.domain.mensagem import Mensagem
from src.domain.schemas import ChatGptInput
from src.infrastructure.env import (
    MODELOS,
    get_modelo_padrao,
)
from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkResponseDTO,
    ChunkResponseTypeEnum,
    ChunkStatusTypeEnum,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedToken
from src.util.env_utils import get_janela_dinamica_contexto

logger = logging.getLogger(__name__)


class EstadoSumarizadorRefine(EstadoBasicoAgente):
    contents: List[str]
    index: int
    summary: str
    prefixo: Optional[str] = None


class SumarizadorRefine(BaseAgente):
    def __init__(
        self,
        llm: BaseChatModel,
        chatinput: ChatGptInput,
        mensagem_sistema: Mensagem,
        mensagem_ia: Mensagem,
        sse_handler: EventSseStreamHandler,
        token: DecodedToken,
        historico: List,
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

        self.prompt: BaseChatPromptTemplate = ""
        self.refine_prompt: BaseChatPromptTemplate = ""
        self.prompt_usuario: str = None
        self.prefixo: str = None

        self.llm = llm

        self.docs: List[Document] = []

        self.resumo: str = None

        self.contents: List = None
        self.index: int = 0

    @abstractmethod
    async def _obter_documento(self, estado: EstadoSumarizadorRefine):
        """
        Obtém o(s) documento(s) a serem sumarizados e popula `self.docs` e estado do agente.

        :param estado: Estado do sumarizador.
        :return: Estado atualizado.
        """
        pass

    @abstractmethod
    async def _prepara_refinamento(self, estado: EstadoSumarizadorRefine):
        """
        Prepara o estado para o refinamento do resumo.

        :param estado: Estado do sumarizador.
        :return: Estado atualizado.
        """
        pass

    @abstractmethod
    async def _sumarizar_diretamente(self, estado: EstadoSumarizadorRefine):
        """
        Sumariza diretamente, sem utilizar o refine, o conteúdo do estado.

        :param estado: Estado do sumarizador.
        :return: Estado atualizado com o resumo do documento.
        """
        pass

    @override
    async def _carrega_ferramentas_locais(self) -> List[Tool]:
        """
        Carrega ferramentas locais específicas para o sumarizador.

        :return: Lista de ferramentas locais.
        """
        pass

    @override
    async def _invoca_modelo(self, estado: EstadoSumarizadorRefine):
        """
        Invoca o modelo com o estado fornecido.

        :param estado: Estado atual do sumarizador.
        :return: Estado atualizado após a invocação do modelo.
        """
        pass

    @override
    async def monta_agente(self):
        """
        Monta o fluxo do agente de sumarização com refinamento.

        :return: O agente compilado e pronto para uso.
        """
        pass

    async def _descobrir_tecnica(
        self, estado: EstadoSumarizadorRefine
    ) -> Literal["prepara_refinamento", "sumarizar_diretamente", END]:
        """
        Decide a técnica de sumarização a ser utilizada com base no número de documentos.

        :param estado: Estado do sumarizador.
        :return: Próxima etapa do fluxo ou END se concluído.
        """
        Bcolors.print_bold_pink(
            f"Documentos obtidos: {len(self.docs) if self.docs else 0} trecho(s)."
        )

        if self.docs:
            if len(self.docs) == 1:
                await self.sse_handler.send_start_step(
                    "Sumarizando diretamente o conteúdo obtido",
                    self.__class__.__name__,
                )

                return "sumarizar_diretamente"

            await self.sse_handler.send_start_step(
                "Sumarizando o documento com técnica de refinamento",
                self.__class__.__name__,
            )

            return "prepara_refinamento"

        return END

    async def gerar_resumo_inicial(
        self, estado: EstadoSumarizadorRefine, config: RunnableConfig
    ):
        """
        Gera um resumo inicial do conteúdo fornecido no estado.

        :param estado: Estado do sumarizador.
        :param config: Configuração de execução para o modelo.
        :return: Estado atualizado com o resumo inicial e índice.
        """

        preffix = estado.get("preffix", self.prefixo)
        prompt_usuario = estado.get("prompt_usuario", self.prompt_usuario)

        Bcolors.print_bold_pink(f"Prompt usuário: {prompt_usuario}")
        Bcolors.print_bold_pink(f"Preffix: {preffix}")

        if preffix and prompt_usuario:
            prompt_template = preffix + ": \n" + "{context}\n" + prompt_usuario + ":"
        else:
            prompt_template = """Escreva um resumo conciso do seguinte:
            {context}
            RESUMO CONCISO:"""

        summarize_prompt = ChatPromptTemplate(
            [
                ("human", prompt_template),
            ]
        )

        initial_summary_chain = summarize_prompt | self.llm | StrOutputParser()

        summary = await initial_summary_chain.ainvoke(
            self.docs[0],
            config,
        )

        return {"summary": summary, "index": 1}

    async def refinar_resumo(
        self, state: EstadoSumarizadorRefine, config: RunnableConfig
    ):
        """
        Refina o resumo existente com base no próximo conteúdo disponível no estado.

        :param state: Estado do sumarizador.
        :param config: Configuração de execução para o modelo.
        :return: Estado atualizado com o resumo refinado e índice incrementado.
        """

        content = self.docs[state["index"]]
        prompt_usuario = state.get("prompt_usuario", self.chatinput.prompt_usuario)

        refine_prompt = ChatPromptTemplate(
            [
                (
                    "human",
                    "A sua tarefa é produzir um resumo final {input_prompt}"
                    + "Fornecemos um resumo existente até um certo ponto: {existing_answer}\n"
                    + "Temos a oportunidade de refinar o resumo existente "
                    + "(apenas se necessário) com mais algum contexto abaixo.\n"
                    + "------------\n"
                    + "{context}\n"
                    + "------------\n"
                    + "Dado o novo contexto, refine o resumo original em Português do Brasil. "
                    + "Se o contexto não for útil, retorne o resumo original.",
                )
            ]
        )

        input_prompt = (
            f' que responda a requisição: \n"{prompt_usuario}"\n'
            if prompt_usuario
            else "\n"
        )

        refine_summary_chain = refine_prompt | self.llm | StrOutputParser()

        summary = await refine_summary_chain.ainvoke(
            {
                "existing_answer": state["summary"],
                "context": content,
                "input_prompt": input_prompt,
            },
            config,
        )

        return {"summary": summary, "index": state["index"] + 1}

    async def __transformar_saida_estrutura(self, resumo: str) -> dict:
        """
        Transforma o resumo em uma saída estruturada, se necessário.

        :param resumo: Resumo gerado pelo modelo.
        :return: Resumo transformado em formato estruturado.
        """
        logger.info(
            Bcolors.string_bold_blue("Transformando resumo em saída estruturada...")
        )
        llm = self.llm.with_structured_output(
            self.saida_estruturada, method="function_calling"
        )

        chain = (
            ChatPromptTemplate.from_template(
                "Transforme o seguinte resumo em uma saída estruturada conforme o formato definido: {resumo}"
            )
            | llm
        )
        resumo_estruturado = await chain.ainvoke({"resumo": resumo})
        return resumo_estruturado

    async def devo_refinar(
        self, estado: EstadoSumarizadorRefine
    ) -> Literal["refinar_resumo", END]:
        """
        Decide se deve continuar refinando o resumo ou encerrar o processo.

        :param estado: Estado do sumarizador.
        :return: Próxima etapa do fluxo ou END se concluído.
        """

        if estado["index"] >= len(self.docs):
            self.resumo = estado.get("summary")

            if self.saida_estruturada:
                self.resumo = await self.__transformar_saida_estrutura(self.resumo)

            await self.sse_handler.send_event(
                ChunkResponseDTO(
                    type_msg=ChunkResponseTypeEnum.CHAT_CONTENT.value,
                    node_name=self.__class__.__name__,
                    status_node=ChunkStatusTypeEnum.STREAMING.value,
                    content=str(self.resumo),
                )
            )
            return END

        return "refinar_resumo"

    def get_janela_dinamica(self) -> int:
        modelo = (
            MODELOS[self.chatinput.parametro_modelo_llm]
            or MODELOS[get_modelo_padrao(self.token)]
        )
        return get_janela_dinamica_contexto(modelo)
