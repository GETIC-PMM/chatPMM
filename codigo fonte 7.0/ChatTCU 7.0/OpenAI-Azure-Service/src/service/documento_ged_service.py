import logging
import mimetypes
import re
from io import BytesIO
from typing import Any, Optional

import aiohttp

from src.conf.env import get_configs
from src.exceptions import ServiceException
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedToken
from src.service.auth_service import autenticar_servico_usuario_svc

configs = get_configs()
logger = logging.getLogger(__name__)

RECURSO_COMPUTACIONAL_PECAS_PROCESSOS = 394
GED_PATH = "/documentos/ged"
DEFAULT_TIMEOUT_SECONDS = 60


def _base_documento_url() -> str:
    return re.sub(r"/$", "", configs.BASE_DOCUMENTO_URL)


def _base_econtrole_url() -> str:
    return re.sub(r"/$", "", configs.BASE_ECONTROLE_URL)


def _obter_extensao_real_ged(metadados_ged: Optional[dict[str, Any]]) -> str:
    if not isinstance(metadados_ged, dict):
        return "pdf"

    extensao = (
        metadados_ged.get("extensaoUltimaVersao")
        or metadados_ged.get("extensao")
        or "pdf"
    )

    extensao_normalizada = str(extensao).strip().lower().lstrip(".")
    return extensao_normalizada or "pdf"


def _obter_content_type_por_extensao(nome_arquivo: str) -> str:
    content_type, _ = mimetypes.guess_type(nome_arquivo)
    return content_type or "application/octet-stream"


def _logar_resposta_412(
    *,
    codigo_arquivo_eletronico_catalogado: int,
    contexto: str,
    conteudo: str,
) -> None:
    logger.error(
        "%s%sCódigo 412 ao %s GED %s. Resposta: %s%s",
        Bcolors.BOLD,
        Bcolors.FAIL,
        contexto,
        codigo_arquivo_eletronico_catalogado,
        conteudo,
        Bcolors.ENDC,
    )


async def _executar_get_bytes(
    *,
    url: str,
    token: str | DecodedToken,
    codigo_arquivo_eletronico_catalogado: int,
    contexto_412: str,
) -> bytes:
    headers = await _montar_headers_ged(token)
    timeout = aiohttp.ClientTimeout(total=DEFAULT_TIMEOUT_SECONDS)

    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers, timeout=timeout) as response:
            if response.status == 412:
                conteudo = await response.text()
                _logar_resposta_412(
                    codigo_arquivo_eletronico_catalogado=codigo_arquivo_eletronico_catalogado,
                    contexto=contexto_412,
                    conteudo=conteudo,
                )

            response.raise_for_status()
            return await response.read()


async def _executar_get_json(
    *,
    url: str,
    token: str | DecodedToken,
    codigo_arquivo_eletronico_catalogado: int,
    contexto_412: str,
) -> dict[str, Any]:
    headers = await _montar_headers_ged(token)
    timeout = aiohttp.ClientTimeout(total=DEFAULT_TIMEOUT_SECONDS)

    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers, timeout=timeout) as response:
            if response.status == 412:
                conteudo = await response.text()
                _logar_resposta_412(
                    codigo_arquivo_eletronico_catalogado=codigo_arquivo_eletronico_catalogado,
                    contexto=contexto_412,
                    conteudo=conteudo,
                )

            response.raise_for_status()

            body = await response.json(content_type=None)
            if not isinstance(body, dict):
                raise ServiceException("Resposta inválida ao obter metadados do GED.")

            return body


async def _executar_post_bool(
    *,
    url: str,
    token: str | DecodedToken,
    codigo_documento_acervo: int,
    payload: Optional[dict[str, Any]] = None,
) -> bool:
    headers = await _montar_headers_ged(token)
    headers["Content-Type"] = "application/json"
    timeout = aiohttp.ClientTimeout(total=DEFAULT_TIMEOUT_SECONDS)

    async with aiohttp.ClientSession() as session:
        async with session.post(
            url,
            headers=headers,
            json=payload if payload else None,
            timeout=timeout,
        ) as response:
            logger.info(
                "[E-Controle] Retorno registrar conclusão. status=%s codigo=%s",
                response.status,
                codigo_documento_acervo,
            )

            return 200 <= response.status < 300


async def _montar_headers_ged(token: str | DecodedToken) -> dict[str, str]:
    token_jwt = await autenticar_servico_usuario_svc(
        RECURSO_COMPUTACIONAL_PECAS_PROCESSOS
    )

    if not token_jwt:
        raise ServiceException("Authorization token é nulo ou inválido.")

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token_jwt}",
    }

    if isinstance(token, DecodedToken) and token.ufp:
        headers["X-UFP"] = token.ufp

    return headers


def _montar_url_conteudo_ged(
    codigo_arquivo_eletronico_catalogado: int,
    numero_versao: Optional[int] = None,
) -> str:
    base = _base_documento_url()

    if numero_versao is None:
        return (
            f"{base}{GED_PATH}/"
            f"{codigo_arquivo_eletronico_catalogado}/conteudo-input-stream"
        )

    return (
        f"{base}{GED_PATH}/"
        f"{codigo_arquivo_eletronico_catalogado}/versao/{numero_versao}/conteudo-input-stream"
    )


async def obter_documento_pdf_por_codigo_ged(
    codigo_arquivo_eletronico_catalogado: int,
    token: str | DecodedToken,
    numero_versao: Optional[int] = None,
) -> BytesIO:
    logger.info(
        "Obtendo conteúdo GED via input-stream. codigo=%s versao=%s",
        codigo_arquivo_eletronico_catalogado,
        numero_versao,
    )

    try:
        url = _montar_url_conteudo_ged(
            codigo_arquivo_eletronico_catalogado=codigo_arquivo_eletronico_catalogado,
            numero_versao=numero_versao,
        )
        conteudo = await _executar_get_bytes(
            url=url,
            token=token,
            codigo_arquivo_eletronico_catalogado=codigo_arquivo_eletronico_catalogado,
            contexto_412="obter",
        )
        return BytesIO(conteudo)

    except aiohttp.ClientResponseError as erro:
        logger.error(
            "%s%sErro ao obter conteúdo GED %s (versao=%s)%s",
            Bcolors.BOLD,
            Bcolors.FAIL,
            codigo_arquivo_eletronico_catalogado,
            numero_versao,
            Bcolors.ENDC,
        )
        logger.error(erro)
        logger.exception("Falha HTTP ao obter o stream do GED.")
        raise ServiceException("Impossibilidade de obter o stream do GED.") from erro

    except aiohttp.ClientError as erro:
        logger.error(
            "%s%sErro de comunicação ao obter conteúdo GED %s (versao=%s)%s",
            Bcolors.BOLD,
            Bcolors.FAIL,
            codigo_arquivo_eletronico_catalogado,
            numero_versao,
            Bcolors.ENDC,
        )
        logger.exception("Falha de comunicação ao obter o stream do GED.")
        raise ServiceException("Impossibilidade de obter o stream do GED.") from erro


def _montar_url_metadados_ged(codigo_arquivo_eletronico_catalogado: int) -> str:
    base = _base_documento_url()
    return f"{base}{GED_PATH}/{codigo_arquivo_eletronico_catalogado}/metadados"


def _resumo_metadados_ged(metadados: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": metadados.get("id"),
        "nomeArquivo": metadados.get("nomeArquivo"),
        "extensao": metadados.get("extensao"),
    }


async def obter_metadados_documento_por_codigo_ged(
    codigo_arquivo_eletronico_catalogado: int,
    token: str | DecodedToken,
) -> dict[str, Any]:
    logger.info(
        "Obtendo metadados GED. codigo=%s",
        codigo_arquivo_eletronico_catalogado,
    )

    try:
        url = _montar_url_metadados_ged(codigo_arquivo_eletronico_catalogado)
        metadados = await _executar_get_json(
            url=url,
            token=token,
            codigo_arquivo_eletronico_catalogado=codigo_arquivo_eletronico_catalogado,
            contexto_412="obter metadados do",
        )

        resumo = _resumo_metadados_ged(metadados)
        logger.info(
            "Metadados GED recebidos. codigo=%s resumo=%s",
            codigo_arquivo_eletronico_catalogado,
            resumo,
        )

        return metadados

    except aiohttp.ClientResponseError as erro:
        logger.error(
            "%s%sErro HTTP ao obter metadados GED %s%s",
            Bcolors.BOLD,
            Bcolors.FAIL,
            codigo_arquivo_eletronico_catalogado,
            Bcolors.ENDC,
        )
        logger.error(erro)
        logger.exception("Falha HTTP ao obter metadados do GED.")
        raise ServiceException("Impossibilidade de obter metadados do GED.") from erro

    except (aiohttp.ClientError, ValueError, TypeError) as erro:
        logger.error(
            "%s%sErro ao obter metadados GED %s%s",
            Bcolors.BOLD,
            Bcolors.FAIL,
            codigo_arquivo_eletronico_catalogado,
            Bcolors.ENDC,
        )
        logger.exception("Erro ao processar metadados do GED.")
        raise ServiceException("Erro ao processar metadados do GED.") from erro


# A função abaixo é responsável por registrar a conclusão da indexação de um documento no e-Controle,
# informando o código da ação de controle, o código do arquivo eletrônico catalogado e,
def _montar_url_concluir_resumo_indexacao(codigo_documento_acervo: int) -> str:
    base = _base_econtrole_url()
    return f"{base}/documentos/{codigo_documento_acervo}/concluir-resumo-indexacao"


async def registrar_conclusao_indexacao_ged(
    codigo_documento_acervo: int,
    token: str | DecodedToken,
    resumo: Optional[str] = None,
    status_indexacao: int = 1,  # 0: ERRO | 1: SUCESSO
    msg_status_indexacao: Optional[str] = None,
) -> bool:
    logger.info(
        "[E-Controle] Registrando conclusão de indexação. "
        "codigo_documento_acervo=%s status_indexacao=%s, msg_status_indexacao=%s, resumo=%s",
        codigo_documento_acervo,
        status_indexacao,
        msg_status_indexacao,
        resumo,
    )

    try:
        url = _montar_url_concluir_resumo_indexacao(codigo_documento_acervo)

        payload: dict[str, Any] = {
            "codigoDocumentoAcervo": codigo_documento_acervo,
            "resumo": resumo or "",
            "statusIndexacao": status_indexacao,
            "msgStatusIndexacao": msg_status_indexacao or "",
        }

        return await _executar_post_bool(
            url=url,
            token=token,
            codigo_documento_acervo=codigo_documento_acervo,
            payload=payload,
        )

    except aiohttp.ClientError:
        logger.exception(
            "[E-Controle] Erro HTTP ao concluir resumo/indexação. "
            "codigo_documento_acervo=%s status_indexacao=%s",
            codigo_documento_acervo,
            status_indexacao,
        )
        return False

    except Exception:
        logger.exception(
            "[E-Controle] Erro inesperado ao concluir resumo/indexação. "
            "codigo_documento_acervo=%s status_indexacao=%s",
            codigo_documento_acervo,
            status_indexacao,
        )
        return False


# # # Bloco de código relacionado à extração de texto do PDF, utilizando a biblioteca pdfplumber.
# def remove_header_and_footer(page):
#     x_0, top, x_1, bottom = page.bbox
#     top += 90
#     bottom -= 4
#     cropped_page = page.within_bbox((x_0, top, x_1, bottom))
#     return cropped_page


# class NoHeaderFooterPDFPlumberParser(PDFPlumberParser):
#     def _process_page_content(self, page: pdfplumber.page.Page) -> str:
#         page = remove_header_and_footer(page)

#         if self.dedupe:
#             return page.dedupe_chars().extract_text(**self.text_kwargs)

#         return page.extract_text(**self.text_kwargs)


# class CoarseGrainedPDFPlumberParser(NoHeaderFooterPDFPlumberParser):
#     def lazy_parse(self, blob: Blob) -> Iterator[Document]:
#         logger.info("Executando lazy_parse do documento GED")

#         with blob.as_bytes_io() as file_path:
#             doc = pdfplumber.open(file_path)
#             segments = []
#             max_length = 30000
#             current_segment_length = 0
#             current_segment = ""
#             page_numbers = [doc.pages[0].page_number]

#             for page in doc.pages:
#                 page_content = self._process_page_content(page) or ""
#                 num_tokens = num_tokens_from_string(page_content)

#                 if current_segment_length + num_tokens < max_length:
#                     current_segment += page_content
#                     current_segment_length += num_tokens
#                 else:
#                     segments.append(current_segment)
#                     current_segment = page_content
#                     current_segment_length = num_tokens
#                     page_numbers.append(page.page_number)

#             segments.append(current_segment)

#             yield from [
#                 Document(
#                     page_content=segment,
#                     metadata=dict(
#                         {
#                             "source": blob.source,
#                             "file_path": blob.source,
#                             "page": page_numbers[i],
#                             "total_pages": len(doc.pages),
#                         },
#                         **{
#                             k: doc.metadata[k]
#                             for k in doc.metadata
#                             if isinstance(doc.metadata[k], (str, int))
#                         },
#                     ),
#                 )
#                 for i, segment in enumerate(segments)
#             ]


# class StreamPDFPlumberLoader(BasePDFLoader):
#     def __init__(
#         self,
#         data: BytesIO,
#         text_kwargs: Optional[Mapping[str, Any]] = None,
#         dedupe: bool = False,
#     ) -> None:
#         self.data = data
#         self.text_kwargs = text_kwargs or {}
#         self.dedupe = dedupe

#     def load(self) -> List[Document]:
#         parser = CoarseGrainedPDFPlumberParser(
#             text_kwargs=self.text_kwargs, dedupe=self.dedupe
#         )
#         blob = Blob.from_data(self.data.read())
#         return parser.parse(blob)


# class StreamPyMUPDFLoader(BasePDFLoader):
#     def __init__(
#         self,
#         data: BytesIO,
#         text_kwargs: Optional[Mapping[str, Any]] = None,
#     ) -> None:
#         self.data = data
#         self.text_kwargs = text_kwargs or {}

#     def load(self) -> List[Document]:
#         self.data.seek(0)

#         if os.name == "nt":
#             parser = CoarseGrainedPyMUPDFParser(text_kwargs=self.text_kwargs)
#         else:
#             parser = CoarseGrainedPDFPopplerParser()

#         return parser.parse(self.data)
