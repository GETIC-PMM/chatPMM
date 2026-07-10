import asyncio
import logging
import traceback
from io import BytesIO
from tempfile import NamedTemporaryFile
from typing import Iterator

import fitz  # PyMuPDF
from langchain.docstore.document import Document
from langchain_community.document_loaders.parsers.pdf import PyMuPDFParser

from src.domain.llm.util.util import num_tokens_from_string
from src.util.upload_util import write_data_in_temporary_file

logger = logging.getLogger(__name__)


class NoHeaderFooterPyMUPDFParser(PyMuPDFParser):
    def _process_page_content(self, page: fitz.Page) -> str:
        """Process the page content based on dedupe."""

        # Simulate removing header and footer by cropping the page
        rect = page.rect
        top = rect.y0 + 90
        bottom = rect.y1 - 4
        cropped_page = page.get_textbox(fitz.Rect(rect.x0, top, rect.x1, bottom))

        return cropped_page


class CoarseGrainedPyMUPDFParser(NoHeaderFooterPyMUPDFParser):
    def lazy_parse(self, blob: BytesIO) -> Iterator[Document]:
        """Lazily parse the blob."""
        logger.info(">> Executando o lazzy parse do documento")

        try:
            with NamedTemporaryFile(suffix=".pdf", delete=False) as temp_file:
                asyncio.run(write_data_in_temporary_file(blob, temp_file))
                logger.info(f"Chegou com o file_path {temp_file.name}")

                try:
                    with fitz.open(filename=temp_file.name) as doc:
                        logger.info(f"Documento aberto com {doc.page_count} páginas")
                        logger.info(f"Documento aberto com {doc.metadata} metadados")

                        yield from self._process_document_pages(doc, temp_file.name)

                except Exception as doc_error:
                    logger.error(f"Erro ao processar o arquivo PDF: {doc_error}")
                    traceback.print_exc()
                    raise doc_error

        except Exception as e:
            logger.error(f"Erro ao processar o documento: {e}")
            traceback.print_exc()
            raise e

    def _process_document_pages(
        self, doc: fitz.Document, file_path: str
    ) -> Iterator[Document]:
        """Processa as páginas do documento e realiza a lógica de segmentação."""
        max_length = 100000
        current_segment_length = 0
        current_segment = ""
        current_page_number = 1
        total_pages = doc.page_count

        for page_number in range(total_pages):
            page_content, num_tokens = self.extract_page_content(doc, page_number)

            if not page_content:
                continue

            if current_segment_length + num_tokens < max_length:
                current_segment += page_content
                current_segment_length += num_tokens
            else:
                yield Document(
                    page_content=current_segment,
                    metadata=self.get_metadata(
                        current_page_number=current_page_number,
                        total_pages=total_pages,
                        doc=doc,
                        file_path=file_path,
                    ),
                )
                current_segment = page_content
                current_segment_length = num_tokens
                current_page_number = page_number + 1

        if current_segment:
            yield Document(
                page_content=current_segment,
                metadata=self.get_metadata(
                    current_page_number=current_page_number,
                    total_pages=total_pages,
                    doc=doc,
                    file_path=file_path,
                ),
            )

    @classmethod
    def extract_page_content(cls, doc: fitz.Document | Document, page_number: int):
        """Extrai o conteúdo de uma página e calcula os tokens."""
        try:
            if isinstance(doc, Document):
                page_content = doc.page_content
            else:
                page = doc.load_page(page_number)
                page_content = page.get_text("text")

            if page_content:
                num_tokens = num_tokens_from_string(page_content, "o200k_base")
                return page_content, num_tokens

        except Exception as page_error:
            logger.error(f"Erro ao processar a página {page_number}: {page_error}")
            traceback.print_exc()

        return None, 0

    @classmethod
    def get_metadata(cls, doc, file_path, current_page_number, total_pages):
        return dict(
            {
                "source": file_path,
                "file_path": file_path,
                "page": current_page_number,
                "total_pages": total_pages,
            },
            **{
                k: doc.metadata[k]
                for k in doc.metadata
                if type(doc.metadata[k]) in [str, int]
            },
        )
