import asyncio
import gc
import logging
from typing import Any, List, Literal, Optional, override

from google import genai
from langchain_core.documents import Document
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.tools import Tool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.types import Command

from src.core.agents.sumarizador_refine.sumarizador_refine import (
    EstadoSumarizadorRefine,
    SumarizadorRefine,
)
from src.core.tools.pdf_processing_async import (
    process_all_pages_parallel_async,
)
from src.decorator.timer import timer
from src.domain.mensagem import Mensagem
from src.domain.schemas import ChatGptInput
from src.domain.trecho import Trecho
from src.infrastructure.lang_graph.dto.chunk_response import ChunkStatusTypeEnum
from src.infrastructure.lang_graph.utils.llm_streams_utils import (
    EventSseStreamHandler,
    LLMHandler,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.roles import DESENVOLVEDOR, PREVIEW
from src.infrastructure.security_tokens import DecodedToken
from src.service import documento_service
from src.service.coarse_grained_pymupdf_parser import CoarseGrainedPyMUPDFParser

logger = logging.getLogger(__name__)


class EstadoSumarizadorDocumentoUpload(EstadoSumarizadorRefine):
    stream: Optional[Any] = None
    prompt_usuario: Optional[str] = None


class SumarizadorDocumentoUpload(SumarizadorRefine):
    def __init__(
        self,
        chatinput: ChatGptInput,
        mensagem_sistema: Mensagem,
        mensagem_ia: Mensagem,
        llm: BaseChatModel,
        sse_handler: EventSseStreamHandler,
        token: DecodedToken,
        historico: Optional[List[BaseMessage]] = None,
    ):
        super().__init__(
            llm,
            chatinput,
            mensagem_sistema,
            mensagem_ia,
            sse_handler,
            token,
            historico=historico,
        )

        # define a fonte de informação antecipadamente para registro de que entrou na tool
        self.mensagem_sistema.arquivos_busca = "Arquivos"
        self.resumo: str = None
        self.stream = None

    def _process_document_pages(self):
        """Processa as páginas do documento e realiza a lógica de segmentação."""
        max_length = 100000
        current_segment_length = 0
        current_segment = ""
        current_page_number = 1
        total_pages = len(self.docs)

        for page_number, doc in enumerate(self.docs, start=1):
            page_content, num_tokens = CoarseGrainedPyMUPDFParser.extract_page_content(
                doc, page_number
            )

            if not page_content:
                continue

            if current_segment_length + num_tokens < max_length:
                current_segment += page_content
                current_segment_length += num_tokens
            else:
                yield Document(
                    page_content=current_segment,
                    metadata=CoarseGrainedPyMUPDFParser.get_metadata(
                        current_page_number=current_page_number,
                        total_pages=total_pages,
                        doc=doc,
                        file_path=None,
                    ),
                )
                current_segment = page_content
                current_segment_length = num_tokens
                current_page_number = page_number + 1

        if current_segment:
            yield Document(
                page_content=current_segment,
                metadata=CoarseGrainedPyMUPDFParser.get_metadata(
                    current_page_number=current_page_number,
                    total_pages=total_pages,
                    doc=doc,
                    file_path=None,
                ),
            )

    @override
    async def _carrega_ferramentas_locais(self) -> List[Tool]:
        return []

    @override
    async def _obter_documento(self, estado):
        return await super()._obter_documento(estado)

    async def _leitura_documento(self, estado: EstadoSumarizadorDocumentoUpload):
        logger.info(
            Bcolors.string_bold_blue(
                "Iniciando leitura do documento para a sumarização..."
            )
        )

        loader = documento_service.StreamPyMUPDFLoader(self.stream)

        loop = asyncio.get_event_loop()

        docs = None
        if (
            DESENVOLVEDOR in self.token.siga_roles or PREVIEW in self.token.siga_roles
        ) and self.token.login.lower() not in [
            "x10744756740",
            # "x96235071191",
        ]:
            batch_size = 30

            # @TODO refatorar para utilizar o modelo instanciado pela factory de modelos
            client = genai.Client(
                vertexai=True,
                project="gcp-tcu-chattcu-sandbox",
                location="us-central1",
            )
            docs = await process_all_pages_parallel_async(
                client=client, pdf_path=self.stream.name, batch_size=batch_size
            )
        else:
            # joga para executar em thread separada
            docs = await loop.run_in_executor(None, loader.load)

            Bcolors.print_bold_green(
                f">>> Documentos carregados para sumarização: {len(docs)}"
            )

        # libera memória ao invocar o garbage collector
        gc.collect()

        self.docs = docs

        return {**estado}

    @override
    async def _prepara_refinamento(self, estado: EstadoSumarizadorDocumentoUpload):
        preffix = "Considerando que o conteúdo do documento é"

        self.prefixo = preffix

        return {
            **estado,
            "preffix": preffix,
        }

    @override
    async def _sumarizar_diretamente(self, estado: EstadoSumarizadorDocumentoUpload):
        logger.info(
            Bcolors.string_bold_blue(
                "Invocando modelo para sumarização direta (Texto curto) de peça de processo do E-TCU ..."
            )
        )

        content = (
            "Considerando que o conteúdo do documento é: "
            + f'"{self.docs[0].page_content}", {self.prompt_usuario}'
        )

        output_parser = StrOutputParser()

        (
            full_response,
            reasoning_content,
            _,
            _,
        ) = await LLMHandler.send(
            absolute_stream=self.chatinput.stream,
            sse_handler=self.sse_handler,
            messages=[HumanMessage(content=content)],
            llm=self.llm,
            node_name=self.__class__.__name__,
            output_parser=output_parser,
            status_node=ChunkStatusTypeEnum.STREAMING.value,
            trechos=self.mensagem_sistema.trechos,
        )

        trecho = Trecho(conteudo=full_response)

        self.mensagem_sistema.trechos = [trecho]
        self.mensagem_ia.raciocinio = reasoning_content

        self.resumo = full_response

        return {**estado, "summary": full_response}

    async def __modo_leitura_documento(
        self, estado: EstadoSumarizadorDocumentoUpload
    ) -> Command[Literal["descobre_tecnica", "leitura_documento", "__end__"]]:
        if self.stream is None:
            logger.info(
                Bcolors.string_bold_red("Nenhum documento fornecido para sumarização.")
            )

            return Command(
                update={**estado},
                goto=END,
            )

        if isinstance(self.stream, list) and all(
            isinstance(d, Document) for d in self.stream
        ):
            self.docs = self.stream
            self.docs = list(self._process_document_pages())
            logger.info(
                Bcolors.string_bold_green(
                    f"Páginas carregadas para sumarização: {len(self.docs)}"
                )
            )

            return Command(
                update={**estado},
                goto="descobre_tecnica",
            )

        logger.info(
            Bcolors.string_bold_blue(
                "Indo para a leitura do documento para a sumarização..."
            )
        )
        return Command(
            update={**estado},
            goto="leitura_documento",
        )

    @override
    async def _descobrir_tecnica(
        self, estado: EstadoSumarizadorDocumentoUpload
    ) -> Command[Literal["sumarizar_diretamente", "prepara_refinamento", "__end__"]]:
        tecnica = await super()._descobrir_tecnica(estado)

        return Command(
            update={**estado},
            goto=tecnica,
        )

    @override
    async def monta_agente(self) -> None:
        logger.info("Montando Agente de Sumarização de Documentos por Upload ...")

        workflow = StateGraph(MessagesState)

        workflow.add_node("modo_leitura_documento", self.__modo_leitura_documento)
        workflow.add_node("descobre_tecnica", self._descobrir_tecnica)
        workflow.add_node("leitura_documento", self._leitura_documento)
        workflow.add_node("sumarizar_diretamente", self._sumarizar_diretamente)
        workflow.add_node("prepara_refinamento", self._prepara_refinamento)
        workflow.add_node("gerar_resumo_inicial", self.gerar_resumo_inicial)
        workflow.add_node("refinar_resumo", self.refinar_resumo)

        workflow.add_edge(START, "modo_leitura_documento")
        workflow.add_conditional_edges("leitura_documento", self._descobrir_tecnica)
        workflow.add_edge("prepara_refinamento", "gerar_resumo_inicial")
        workflow.add_conditional_edges("gerar_resumo_inicial", self.devo_refinar)
        workflow.add_conditional_edges("refinar_resumo", self.devo_refinar)
        workflow.add_edge("sumarizar_diretamente", END)

        app = workflow.compile()

        logger.info(
            "Agente de Sumarização de Documentos por Upload montado com sucesso."
        )

        return app

    @timer(logger=logger)
    async def sumarizar(
        self,
        stream,
        prompt_usuario: str = None,
    ) -> str:
        """
        Executa o processo de sumarização de um documento.

        :param stream: Stream que contém o conteúdo do documento a ser sumarizado.
        :param prompt_usuario: Prompt fornecido pelo usuário.
        :return: Resumo gerado.
        """

        logger.info("Executando sumarização de documento ...")

        self.stream = stream
        self.prompt_usuario = (
            prompt_usuario if prompt_usuario else "Gere um resumo do documento."
        )

        estado_inicial = {
            "prompt_usuario": self.prompt_usuario,
        }

        config = {"recursion_limit": 50}

        app = await self.monta_agente()

        await app.ainvoke(estado_inicial, config=config)

        logger.info(Bcolors.string_bold_green("Sumarização de documento concluída."))

        self.mensagem_ia.conteudo = self.resumo
        self.mensagem_ia.arquivos_busca = self.mensagem_sistema.arquivos_busca
        self.mensagem_ia.trechos = self.mensagem_sistema.trechos

        logger.info(Bcolors.string_bold_green("Sumarização de documento finalizada."))
        logger.info(Bcolors.string_bold_blue(f"Resumo gerado: {self.resumo}"))

        return self.resumo
