import asyncio
import logging
import subprocess
from io import BytesIO
from tempfile import NamedTemporaryFile
from typing import Any, BinaryIO, Dict, Iterator, List

import aiofiles
import fitz
from fastapi import status
from langchain.docstore.document import Document

from src.decorator.timer import timer
from src.domain.llm.util import util as llm_util
from src.exceptions import BusinessException
from src.service.paginador_documento import PaginadorDocumento

logger = logging.getLogger(__name__)


class CoarseGrainedPDFPopplerParser:
    """
    Parser alternativo para PDFs usando o poppler com granularidade mais grossa.
    Dublê da CoarseGrainerPDFPyMuParse que utiliza poppler ao invés de PyMuPDF.
    usa PyMuPDF apenas para extrair metadados, porém não folhea com ele.

    necessita do poppler instalado no sistema operacional (que está na imagem docker)
    apt-get install -y poppler-utils (ver: dockerfile, dockerfile.dev, readme.md)
    """

    @timer(logger=logger)
    def parse(
        self, pdf_bytes: BytesIO, max_length: int = 100_000
    ) -> Iterator[Document]:
        extrator = ExtratorPdfLocalPoppler()
        with NamedTemporaryFile(suffix=".pdf", delete=True) as temp_file:
            asyncio.run(
                extrator.write_data_in_temporary_file(pdf_bytes, temp_file.name)
            )
            todo_conteudo_texto = extrator.extrair_com_pdftotext_leitura_bufferizada(
                temp_file.name
            )

        paginas = PaginadorDocumento(qtd_caracteres_pagina=2000).paginar(
            todo_conteudo_texto
        )
        metadata_docs = extrator.extrair_metadata_pdf(pdf_bytes)

        return extrator.extrair_todos_docs_para_sumarizacao(
            paginas, metadata_docs, max_length
        )


class ExtratorPdfLocalPoppler:
    """
    Utiliza o pdftotext do poppler para extrair texto de PDFs localmente
    numa execução local, no linux, sem necessidade de contêineres ou serviços externos.
    E com uma excelente velocidade de extração, até 500 páginas menos de 1 segundo.

    Necessita do poppler instalado no sistema operativo (na imagem docker)
    apt-get install -y poppler-utils (ver: dockerfile, dockerfile.dev, readme.md)
    """

    async def write_data_in_temporary_file(
        self, data: BinaryIO, temp_file_path: str
    ) -> None:
        """
        Escreve num arquivo temporário de forma assíncrona.
        Usando aiofiles para evitar bloqueios em operações de I/O.
        """
        try:
            data.seek(0)
            async with aiofiles.open(temp_file_path, "wb") as af:
                while True:
                    chunk = data.read(4096)
                    if not chunk:
                        break
                    await af.write(chunk)
            data.seek(0)
        except Exception as e:
            logger.error(f"Erro ao escrever no arquivo temporário: {e}")
            raise BusinessException(
                f"Erro ao escrever o arquivo PDF temporário: {e}",
                code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def extrair_com_pdftotext_leitura_bufferizada(self, pdf_path: str) -> str:
        """
        Resgata o texto do PDF usando pdftotext do poppler, de forma bufferizada para
        não travar com arquivos grandes
        """
        try:
            process = subprocess.Popen(
                ["pdftotext", "-layout", pdf_path, "-"],
                stdout=subprocess.PIPE,
                text=True,
                bufsize=1,
            )

            resultado = []
            for line in process.stdout:
                resultado.append(line)

            process.wait()
            return "".join(resultado)
        except Exception as e:
            logger.error(f"Erro ao extrair texto com pdftotext: {e}")
            raise BusinessException(
                f"Erro ao processar o arquivo PDF.: {e}",
                code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def extrair_todos_docs_para_sumarizacao(
        self, paginas: List[str], metadata_doc: Dict, max_length: int
    ) -> List[Document]:
        "Retorna uma lista de Document para sumarização"

        return list(
            self._processa_paginas_documento(
                paginas, "in-memory.pdf", metadata_doc, max_length=max_length
            )
        )

    def extrair_metadata_pdf(self, pdf_bytes: bytes) -> Dict[str, Any]:
        """
        Extrai metadados do PDF usando pymu.
        Neste extrator o  é usado apenas para metadados.
        """
        if isinstance(pdf_bytes, BytesIO):
            pdf_bytes = pdf_bytes.getvalue()
        elif hasattr(pdf_bytes, "read"):
            current_pos = pdf_bytes.tell() if hasattr(pdf_bytes, "tell") else 0
            pdf_bytes.seek(0)
            pdf_bytes = pdf_bytes.read()
            if hasattr(pdf_bytes, "seek"):
                pdf_bytes.seek(current_pos)

        with fitz.open(stream=pdf_bytes, filetype="pdf") as pdf:
            return pdf.metadata

    def _processa_paginas_documento(
        self, pages_text: List[str], file_path: str, metadata_doc, max_length=100000
    ) -> Iterator[Document]:
        """Processa as páginas do documento e realiza a lógica de segmentação."""

        current_segment_length = 0
        current_segment = ""
        current_page_number = 1
        total_pages = len(pages_text)

        for page_number, page_content in enumerate(pages_text, start=1):
            num_tokens = llm_util.num_tokens_from_string(page_content, "o200k_base")

            if not page_content:
                continue

            if current_segment_length + num_tokens < max_length:
                current_segment += page_content
                current_segment_length += num_tokens
            else:
                yield Document(
                    page_content=current_segment,
                    metadata=self._get_metadata(
                        current_page_number=current_page_number,
                        total_pages=total_pages,
                        metadata_doc=metadata_doc,
                        file_path=file_path,
                    ),
                )
                current_segment = page_content
                current_segment_length = num_tokens
                current_page_number = page_number + 1

        if current_segment:
            yield Document(
                page_content=current_segment,
                metadata=self._get_metadata(
                    current_page_number=current_page_number,
                    total_pages=total_pages,
                    metadata_doc=metadata_doc,
                    file_path=file_path,
                ),
            )

    def _get_metadata(self, metadata_doc, file_path, current_page_number, total_pages):
        return dict(
            {
                "source": file_path,
                "file_path": file_path,
                "page": current_page_number,
                "total_pages": total_pages,
            },
            **{
                k: metadata_doc[k]
                for k in metadata_doc
                if type(metadata_doc[k]) in [str, int]
            },
        )
