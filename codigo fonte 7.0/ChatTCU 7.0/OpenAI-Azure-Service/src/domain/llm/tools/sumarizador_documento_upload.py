import asyncio
import gc
import logging
import traceback
from io import BytesIO

from google import genai
from langchain.tools import StructuredTool
from langchain_core.documents import Document

from src.core.tools.pdf_processing_async import (
    process_all_pages_parallel_async,
)
from src.decorator.timer import timer
from src.domain.llm.tools.sumarizacao_peca_processo import SumarizacaoPecaProcesso
from src.domain.mensagem import Mensagem
from src.domain.trecho import Trecho
from src.exceptions import ServiceException
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.roles import DESENVOLVEDOR, PREVIEW
from src.infrastructure.security_tokens import DecodedToken
from src.service import documento_service

logger = logging.getLogger(__name__)


class SumarizadorDocumentoUpload(SumarizacaoPecaProcesso):
    def __init__(
        self,
        stream,
        msg: Mensagem | None,
        llm,
        token: DecodedToken,
        prompt: str | None = None,
    ):
        super().__init__(stream=stream, msg=msg, token=token, llm=llm)
        self.prompt = (prompt or "").strip() or None

    async def _sumarizar_arquivo(self, stream: BytesIO):
        loader = documento_service.StreamPyMUPDFLoader(stream)

        loop = asyncio.get_event_loop()

        docs = None
        if (
            DESENVOLVEDOR in self.token.siga_roles or PREVIEW in self.token.siga_roles
        ) and self.token.login.lower() not in [
            "x10744756740",
            # "x96235071191",
        ]:
            batch_size = 30
            client = genai.Client(
                vertexai=True,
                project="gcp-tcu-chattcu-sandbox",
                location="us-central1",
            )
            docs = await process_all_pages_parallel_async(
                client=client, pdf_path=stream.name, batch_size=batch_size
            )
        else:
            # joga para executar em thread separada
            docs = await loop.run_in_executor(None, loader.load)

            Bcolors.print_bold_green(
                f">>> Documentos carregados para sumarização: {len(docs)}"
            )

        # libera memória ao invocar o garbage collector
        gc.collect()

        resumo = await self._sumarizar_paginas(docs)

        if self.msg is not None:
            self.msg.arquivos_busca = "Arquivos"
            self.msg.parametro_tipo_busca = None
            self.msg.parametro_nome_indice_busca = None
            self.msg.parametro_quantidade_trechos_relevantes_busca = 1

            trecho = Trecho(conteudo=resumo)

            self.msg.trechos = [trecho]

        return resumo

    async def _sumarizar_paginas(self, pages):
        if not pages:
            raise ServiceException("Nenhum texto foi encontrado no documento")

        logger.info(f"Documentos carregados: {len(pages)}")

        resumo = await self._gerar_resumo_final_focado(
            pages,
            preffix="Conteúdo do documento" if self.prompt else None,
            input_prompt=self.prompt,
        )
        resumo = resumo["output_text"]

        return resumo

    @timer(logger=logger)
    async def sumarizar(self, stream):
        logger.info("Sumarizando Documento Enviado Por Upload...")

        try:
            if isinstance(stream, list) and all(
                isinstance(d, Document) for d in stream
            ):
                resumo = await self._sumarizar_paginas(stream)
                return resumo

            resumo = await self._sumarizar_arquivo(stream)
            return resumo
        except Exception as erro:
            traceback.print_exc()
            raise ServiceException(f"Erro ao sumarizar o documento: {erro}") from erro

    def get_tool(self) -> StructuredTool:
        pass
