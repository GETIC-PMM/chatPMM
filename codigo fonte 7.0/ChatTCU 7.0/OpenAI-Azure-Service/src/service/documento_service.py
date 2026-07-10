import logging
import os
import re
import traceback
from base64 import b64decode
from io import BytesIO
from typing import Any, Iterator, List, Mapping, Optional

import aiohttp
import pdfplumber
from langchain.docstore.document import Document
from langchain.document_loaders.blob_loaders import Blob
from langchain_community.document_loaders.parsers.pdf import PDFPlumberParser
from langchain_community.document_loaders.pdf import BasePDFLoader

from src.conf.env import get_configs
from src.domain import documento
from src.domain.assinatua_documento import Assinatura, assinatura_assembly
from src.domain.eventos_documento import Evento, evento_assembly
from src.domain.llm.util.util import num_tokens_from_string
from src.exceptions import ServiceException
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedToken
from src.service.auth_service import autenticar_servico
from src.service.coarse_grained_pymupdf_parser import CoarseGrainedPyMUPDFParser
from src.util.extrator_pdf_local_poppler import CoarseGrainedPDFPopplerParser

configs = get_configs()
logger = logging.getLogger(__name__)

RECURSO_COMPUTACIONAL_PECAS_PROCESSOS = 394
HEADERS = {"Content-Type": "application/json"}


async def obter_codigo_processo(
    numero_processo: str, session: aiohttp.ClientSession
) -> str:
    numero_processo = re.sub(r"\D", "", numero_processo).zfill(11)
    numero = numero_processo[0:6]
    ano = numero_processo[6:10]
    dv = numero_processo[-1]

    async with session.get(
        (f"{configs.BASE_PROCESSO_URL}/processos?numero={numero}&ano={ano}&dv={dv}"),
        headers=HEADERS,
    ) as response:
        # Lança uma exceção se o código de status não for 2xx
        response.raise_for_status()

        codigo_processo = await response.json()
        codigo_processo = codigo_processo["cod"]
        return codigo_processo


async def obter_codigo_tipo_processo(
    numero_processo: str, session: aiohttp.ClientSession
) -> dict:
    """
    Obtém o tipo do processo a partir do número do processo.
    """
    try:
        numero_processo = re.sub(r"\D", "", numero_processo).zfill(11)
        numero = numero_processo[0:6]
        ano = numero_processo[6:10]
        dv = numero_processo[-1]

        async with session.get(
            (
                f"{configs.BASE_PROCESSO_URL}/processos?numero={numero}&ano={ano}&dv={dv}"
            ),
            headers=HEADERS,
        ) as response:
            response.raise_for_status()
            resp = await response.json()
            codigo_processo = resp["cod"]
            tipo_processo = resp["tipo"]
            return {"codigo": codigo_processo, "tipo": tipo_processo}

    except Exception as erro:
        logger.error(erro)
        traceback.print_exc()
        raise ServiceException("Impossibilidade de obter tipo do processo") from erro


async def obter_assunto_processo(
    numero_processo: str, decoded_token: DecodedToken
) -> str:
    """
    Obtém o assunto do processo a partir do número do processo.
    """
    try:
        HEADERS["Authorization"] = (
            f"Bearer {await autenticar_servico(decoded_token.login, RECURSO_COMPUTACIONAL_PECAS_PROCESSOS)}"
        )

        async with aiohttp.ClientSession() as session:
            codigo_processo = await obter_codigo_processo(numero_processo, session)
            async with session.get(
                (f"{configs.BASE_PROCESSO_URL}/processos?codigo={codigo_processo}"),
                headers=HEADERS,
            ) as response:
                response.raise_for_status()
                reponse_json = await response.json()
                Bcolors.print_bold_red(
                    f"Assunto do processo: {reponse_json['assunto']}"
                )
                return reponse_json["assunto"]

    except Exception as erro:
        logger.error(erro)
        traceback.print_exc()
        raise ServiceException("Impossibilidade de obter assunto do processo") from erro


async def obter_nome_relator_processo(numero_processo: str, token: str) -> str:
    """
    Obtém o nome relator do processo a partir do número do processo.
    """
    try:
        HEADERS["Authorization"] = (
            f"Bearer {await autenticar_servico(token, RECURSO_COMPUTACIONAL_PECAS_PROCESSOS)}"
        )

        async with aiohttp.ClientSession() as session:
            codigo_processo = await obter_codigo_processo(numero_processo, session)
            async with session.get(
                (f"{configs.BASE_PROCESSO_URL}/processos/{codigo_processo}/relator"),
                headers=HEADERS,
            ) as response:
                # Lança uma exceção se o código de status não for 2xx
                response.raise_for_status()
                reponse_json = await response.json()
                return reponse_json["nomeReduzido"]

    except Exception as erro:
        logger.error(erro)
        traceback.print_exc()
        raise ServiceException("Impossibilidade de obter relator do processo") from erro


async def obter_pecas_processo(numero_processo: str, token: str):
    try:
        numero_processo = re.sub(r"\D", "", numero_processo).zfill(11)
        numero = numero_processo[0:6]
        ano = numero_processo[6:10]
        dv = numero_processo[-1]

        HEADERS["Authorization"] = (
            f"Bearer {await autenticar_servico(token, RECURSO_COMPUTACIONAL_PECAS_PROCESSOS)}"
        )

        async with aiohttp.ClientSession() as session:
            async with session.get(
                (
                    f"{configs.BASE_PROCESSO_URL}/processos?numero={numero}&ano={ano}&dv={dv}"
                ),
                headers=HEADERS,
            ) as response:
                if response.status != 200:
                    # exibe o retorno para logar a causa do erro
                    logger.info(
                        "TIC-PECAS: "
                        + Bcolors.string_with_bold_color(
                            Bcolors.WARNING, await response.text()
                        )
                    )

                # Lança uma exceção se o código de status não for 2xx
                response.raise_for_status()

                codigo_processo = await response.json()
                codigo_processo = codigo_processo["cod"]

                # Bcolors.print_bold_red(f"Token do Header: {HEADERS['Authorization']}")

                async with session.get(
                    f"{configs.BASE_PROCESSO_NOVO_URL}/processos/{codigo_processo}/pecas",
                    headers=HEADERS,
                ) as response:
                    # Lança uma exceção se o código de status não for 2xx
                    response.raise_for_status()

                    json_response = await response.json()

                    a = sorted(
                        list(map(documento.documento_assembly, json_response)),
                        key=lambda documento: documento.numero_ordem_peca,
                        reverse=True,
                    )
                    return a
    except AssertionError as erro:
        logger.error(erro)
        traceback.print_exc()
        raise Exception("Impossibilidade de obter peças do processo") from erro


async def recuperar_peca_processo(
    numero_peca: str, numero_processo: str, token: str
) -> str:
    """Ferramenta que recupera uma peça de processo.
    Parâmetros válidos incluem:
    "numero_peca": "numero_peca", "numero_processo": "numero_processo" """
    try:
        pecas = await obter_pecas_processo(numero_processo, token)

        logger.info(f"Total de peças => {len(pecas)}")

        peca = list(
            filter(lambda peca: peca.numero_ordem_peca == int(numero_peca), pecas)
        )

        assert len(peca) != 0

        return peca[0]
    except AssertionError as erro:
        raise Exception("Peça não encontrada!") from erro
    except Exception as erro:
        logger.error(erro)
        traceback.print_exc()
        raise Exception("Impossibilidade de obter peças do processo") from erro


async def obter_stream_documento(id_documento: int, token: str) -> BytesIO:
    """
    MÉTODO OBSOLETO VISTO QUE O ENDPOINT DE OBTENÇÃO DO CONTEÚDO ESTÁ OBSOLETO
    """
    try:
        url_base_documento = re.sub(r"\/$", "", configs.BASE_DOCUMENTO_URL)

        HEADERS["Authorization"] = (
            f"Bearer {await autenticar_servico(token, RECURSO_COMPUTACIONAL_PECAS_PROCESSOS)}"
        )

        # ENDPOINT OBSOLETO
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{url_base_documento}/documentos/{id_documento}/conteudo",
                headers=HEADERS,
            ) as response:
                # TODO: Tratar o erro 412 de forma mais específica, BusinessException ou outra coisa no futuro
                if response.status == 412:
                    content_data = await response.text()
                    logger.error(
                        Bcolors.string_bold_red(
                            f""">> {token} - Código 412 recebido ao tentar obter o stream do documento {id_documento}.
                        Dados do conteúdo: {content_data}"""
                        )
                    )

                    raise ServiceException(
                        f"Erro ao obter documento Nº {id_documento}: Código 412 recebido do E-TCU"
                    ) from None

                # Lança uma exceção se o código de status não for 2xx
                response.raise_for_status()

                body = await response.json()

                # assert body["extensaoArquivo"] == "pdf"

                return BytesIO(b64decode(body["conteudoBase64"]))
    except AssertionError as erro:
        logger.error(
            Bcolors.string_bold_red(f"Erro ao obter o stream do documento: {erro}")
        )
        traceback.print_exc()
        raise ServiceException(
            "Impossibilidade de obter o stream do documento"
        ) from erro


async def obter_documento_pdf(id_documento: int, token: str):
    logger.info(f"\n\n>>{id_documento} - OBTENDO O DOCUMENTO PDF\n\n")
    try:
        HEADERS["Authorization"] = (
            f"Bearer {await autenticar_servico(token, RECURSO_COMPUTACIONAL_PECAS_PROCESSOS)}"
        )

        if not HEADERS["Authorization"]:
            raise ServiceException("Authorization token é nullo ou inválido!")

        logger.info(
            Bcolors.FAIL
            + f">> {token} - Obtendo o stream do documento {id_documento}"
            + Bcolors.ENDC
        )

        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{configs.BASE_DOCUMENTO_URL}/documentos/{id_documento}/conteudo-pdf",
                headers=HEADERS,
                timeout=timeout,
            ) as response:
                # TODO: Tratar o erro 412 de forma mais específica, BusinessException ou outra coisa no futuro
                if response.status == 412:
                    content_data = await response.text()
                    logger.error(
                        Bcolors.string_bold_red(
                            f""">> {token} - Código 412 recebido ao tentar obter o stream do documento {id_documento}.
                        Dados do conteúdo: {content_data}"""
                        )
                    )

                    raise ServiceException(
                        f"Erro ao obter documento Nº {id_documento}: Código 412 recebido do E-TCU"
                    ) from None

                # Lança uma exceção se o código de status não for 2xx
                response.raise_for_status()

                return BytesIO(await response.read())
    except aiohttp.ClientResponseError as erro:
        logger.error(
            Bcolors.BOLD
            + Bcolors.FAIL
            + f">> {token} - Impossibilidade de obter [ob214] o stream do documento {id_documento}"
            + Bcolors.ENDC
        )

        logger.error(erro)
        traceback.print_exc()
        raise Exception("Impossibilidade de obter o stream do documento") from erro


def remove_header_and_footer(page):
    x_0, top, x_1, bottom = page.bbox
    top += 90
    bottom -= 4
    cropped_page = page.within_bbox((x_0, top, x_1, bottom))

    return cropped_page


async def obter_dados_assinatura_documento(
    id_documento: int, token: str
) -> list[Assinatura]:
    try:
        HEADERS["Authorization"] = (
            f"Bearer {await autenticar_servico(token, RECURSO_COMPUTACIONAL_PECAS_PROCESSOS)}"
        )

        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{configs.BASE_DOCUMENTO_URL}/documentos/{id_documento}/dados-assinaturas",
                headers=HEADERS,
                timeout=timeout,
            ) as response:
                # TODO: Tratar o erro 412 de forma mais específica, BusinessException ou outra coisa no futuro
                if response.status == 412:
                    content_data = await response.text()
                    logger.error(
                        Bcolors.BOLD
                        + Bcolors.FAIL
                        + f""">> {token} - Código 412 recebido ao tentar obter assinatura documento {id_documento}.
                        Dados do conteúdo: {content_data}"""
                        + Bcolors.ENDC
                    )

                # Lança uma exceção se o código de status não for 2xx
                response.raise_for_status()
                assinatura_response = await response.json()
                return [
                    assinatura_assembly(assinatura_etcu)
                    for assinatura_etcu in assinatura_response["assinaturas"]
                ]

    except AssertionError as erro:
        logger.error(erro)
        traceback.print_exc()
        raise Exception("Impossibilidade de assinatura documento") from erro


async def obter_dados_eventos_documento(id_documento: int, token: str) -> list[Evento]:
    try:
        HEADERS["Authorization"] = (
            f"Bearer {await autenticar_servico(token, RECURSO_COMPUTACIONAL_PECAS_PROCESSOS)}"
        )

        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{configs.BASE_DOCUMENTO_URL}/documentos/{id_documento}/eventos",
                headers=HEADERS,
                timeout=timeout,
            ) as response:
                if response.status == 412:
                    content_data = await response.text()
                    logger.error(
                        Bcolors.BOLD
                        + Bcolors.FAIL
                        + f""">> {token} - Código 412 recebido ao tentar obter eventos no documento {id_documento}.
                        Dados do conteúdo: {content_data}"""
                        + Bcolors.ENDC
                    )

                # Lança uma exceção se o código de status não for 2xx
                response.raise_for_status()
                eventos_response = await response.json()
                return [
                    evento_assembly(evento, id_documento) for evento in eventos_response
                ]

    except AssertionError as erro:
        logger.error(erro)
        traceback.print_exc()
        raise Exception("Impossibilidade de assinatura documento") from erro


class NoHeaderFooterPDFPlumberParser(PDFPlumberParser):
    def _process_page_content(self, page: pdfplumber.page.Page) -> str:
        """Process the page content based on dedupe."""

        page = remove_header_and_footer(page)

        if self.dedupe:
            return page.dedupe_chars().extract_text(**self.text_kwargs)

        return page.extract_text(**self.text_kwargs)


class CoarseGrainedPDFPlumberParser(NoHeaderFooterPDFPlumberParser):
    def lazy_parse(self, blob: Blob) -> Iterator[Document]:
        """Lazily parse the blob."""

        logger.info(">> Executando o lazzy parse do documento")

        with blob.as_bytes_io() as file_path:
            # open document
            logger.info(f"Chegou com o file_path {file_path}")
            doc = pdfplumber.open(file_path)
            segments = []
            max_length = 30000
            current_segment_length = 0
            current_segment = ""
            page_numbers = [doc.pages[0].page_number]

            for page in doc.pages:
                page_content = self._process_page_content(page)
                num_tokens = num_tokens_from_string(page_content)

                if current_segment_length + num_tokens < max_length:
                    current_segment += page_content
                    current_segment_length += num_tokens
                else:
                    segments.append(current_segment)

                    current_segment = page_content
                    current_segment_length = num_tokens

                    page_numbers.append(page.page_number)

            segments.append(current_segment)

            yield from [
                Document(
                    page_content=segment,
                    metadata=dict(
                        {
                            "source": blob.source,
                            "file_path": blob.source,
                            "page": page_numbers[i],
                            "total_pages": len(doc.pages),
                        },
                        **{
                            k: doc.metadata[k]
                            for k in doc.metadata
                            if type(doc.metadata[k]) in [str, int]
                        },
                    ),
                )
                for i, segment in enumerate(segments)
            ]


class StreamPDFPlumberLoader(BasePDFLoader):
    """Load `PDF` files using `pdfplumber`."""

    def __init__(
        self,
        data: BytesIO,
        text_kwargs: Optional[Mapping[str, Any]] = None,
        dedupe: bool = False,
    ) -> None:
        self.data = data
        self.text_kwargs = text_kwargs or {}
        self.dedupe = dedupe

    def load(self) -> List[Document]:
        logger.info(">> Executando o load do documento")

        """Load file."""
        parser = CoarseGrainedPDFPlumberParser(
            text_kwargs=self.text_kwargs, dedupe=self.dedupe
        )

        blob = Blob.from_data(self.data.read())

        return parser.parse(blob)


class StreamPyMUPDFLoader(BasePDFLoader):
    """Load `PDF` files using `pymupdf`."""

    def __init__(
        self,
        data: BytesIO,
        text_kwargs: Optional[Mapping[str, Any]] = None,
        # dedupe: bool = False,
    ) -> None:
        self.data = data
        self.text_kwargs = text_kwargs or {}
        # self.dedupe = dedupe

    def load(
        self, max_length_chunk_size_docpage: Optional[int] = 100_000
    ) -> List[Document]:
        """Load file. O parâmetro max_length_chunk_size_docpage é utilizado para definir o \
        tamanho máximo de cada chunk (objeto Document) retornado, pode ser passado dinamicamente \
        conforme modelo LLM.

        Obs.: Depois do lançamento que acabará com a V1 somente as Tools de ETCUtools utilizarão essa classe,
        visto que SumarizadorDocumentoUpload usará somente o `process_all_pages_parallel_async`
        """
        logger.info(">> Executando o load do documento com o PyMUPDF")
        self.data.seek(0)

        # verifica se o SO é windows, pois se o dev não estiver usando contêiner, o Poppler
        # não sera chamado localmente na chamada de sistema, dai para manter ambiente funcionado será usado o PyMuPDF
        if os.name == "nt":
            parser = CoarseGrainedPyMUPDFParser(text_kwargs=self.text_kwargs)
            # continuar de forma a manter a janela estática uma vez que atende somente casos pra não quebra toltamente
            # caso o dev venha a precisar de fazer uma apresentação rodando no windows sem wsl por exemplo...
            return parser.parse(self.data)
        else:
            parser = CoarseGrainedPDFPopplerParser()
            lista_docs = parser.parse(self.data, max_length_chunk_size_docpage)

            if lista_docs and len(lista_docs) > 0:
                conteudo_total = "\n".join([doc.page_content for doc in lista_docs])
                Bcolors.print_bold_red(
                    f"Total de documentos retornados pelo parser: {len(lista_docs)}, "
                    f"qtd tokens do conteúdo total: {num_tokens_from_string(conteudo_total)}"
                )

            return lista_docs
