import asyncio
import hashlib
import io
import logging
import os
import tempfile
from typing import BinaryIO
from urllib.parse import unquote, urlparse

import requests
import tiktoken
from docx import Document
from langchain_community.document_loaders import WebBaseLoader

from src.core.tools import pdf_processing_async
from src.domain.schemas import ItemSistema
from src.exceptions import ServiceException
from src.infrastructure.env import MIME_TYPES_PERMITIDOS
from src.util import env_utils, hash_util

logger = logging.getLogger(__name__)


async def write_data_in_temporary_file(data: BinaryIO, temp_file) -> str:
    """Write the data in a temporary file and return the file path."""
    # total_size = 0
    data.seek(0)
    while True:
        # Lê 4 KB por vez
        chunk = data.read(4096)
        if not chunk:
            break
        temp_file.write(chunk)
        # total_size += len(chunk)
        await asyncio.sleep(0)
    data.seek(0)
    temp_file.seek(0)


async def create_spooled_temporary_file(
    data: BinaryIO,
) -> tempfile.SpooledTemporaryFile:
    """Write the data in a temporary file and return the temporary file object."""
    temp_file = tempfile.SpooledTemporaryFile(mode="wb+")
    data.seek(0)
    while True:
        chunk = data.read(4096)
        if not chunk:
            break
        temp_file.write(chunk)
        await asyncio.sleep(0)
    temp_file.seek(0)
    return temp_file


async def calcula_hash(arquivo: BinaryIO):
    sha256 = hashlib.sha256()
    # 4 KB, por exemplo
    block_size = 4096
    arquivo.seek(0)

    while True:
        bloco = arquivo.read(block_size)
        if not bloco:
            break
        sha256.update(bloco)
        await asyncio.sleep(0)

    arquivo.seek(0)
    return sha256.hexdigest()


def parse_item(item):
    return ItemSistema(
        id=str(item["_id"]),
        nome=item["nome"],
        usuario=item["usuario"],
        st_removido=item["st_removido"],
        id_pasta_pai=(
            str(item["id_pasta_pai"])
            if item["id_pasta_pai"] != -1
            else item["id_pasta_pai"]
        ),
        data_criacao=item["data_criacao"],
        st_arquivo=item["st_arquivo"],
        tamanho=item["tamanho"] if "tamanho" in item else None,
        tipo_midia=item["tipo_midia"] if "tipo_midia" in item else None,
        nome_blob=item["nome_blob"] if "nome_blob" in item else None,
        status=item["status"] if "status" in item else None,
    )


async def ler_html(link):
    try:
        loader = WebBaseLoader(link)
        loader.requests_kwargs = {
            "verify": False if os.getenv("PROFILE") in ["local", "dev"] else True,
            "headers": {"User-Agent": "Mozilla/5.0"},
        }
        loader.encoding = "utf-8"

        docs = loader.load()
    except Exception as e:
        if "Max retries exceeded with url".lower() in str(e).lower():
            raise ServiceException(
                "Falha na conexão SSL com o site. Isso pode ocorrer devido a um bloqueio no servidor, problemas de certificado SSL ou restrições de rede"
            )
        else:
            raise ServiceException("Não foi possível extrair o conteúdo do link")
    if not docs:
        raise ServiceException("Url sem conteúdo para ser processado!")
    return [doc.page_content for doc in docs]


def converter_list_text_para_docx(link, payload):
    nome_arquivo = hash_util.gerar_nome_arquivo(link, "docx")
    doc = Document()
    texto = ""
    for t in payload:
        texto += t
    texto = pdf_processing_async.clean_text(texto)
    doc.add_paragraph(texto)
    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer, nome_arquivo


def extrair_nome_limpo(url: str) -> str:
    path = urlparse(url).path
    nome_codificado = os.path.basename(path)
    nome_limpo = unquote(nome_codificado)
    if not nome_limpo or "." not in nome_limpo:
        nome_limpo = "documento_baixado.pdf"

    return nome_limpo


def get_mime_type_by_extension(filename: str) -> str:
    extensao = filename.split(".")[-1].lower()

    mapeamento = {
        "pdf": MIME_TYPES_PERMITIDOS[0],
        "docx": MIME_TYPES_PERMITIDOS[1],
        "xlsx": MIME_TYPES_PERMITIDOS[2],
        "csv": MIME_TYPES_PERMITIDOS[3],
        "mp3": MIME_TYPES_PERMITIDOS[4],
        "mp4": MIME_TYPES_PERMITIDOS[5],
    }
    return mapeamento.get(extensao, MIME_TYPES_PERMITIDOS[0])


def fetch_evidence_file(download_path: str):
    """Busca arquivo de evidência e converte para formato apropriado."""
    try:
        url = download_path
        response = requests.get(url, stream=True)
        response.raise_for_status()
        content_type = response.headers.get("content-type")
        logger.info(f"Tipo de conteúdo: {content_type}")
        if "pdf" in content_type:
            resultado, tipo = io.BytesIO(response.content), "pdf"
        elif "officedocument.wordprocessingml.document" in content_type:
            resultado, tipo = io.BytesIO(response.content), "docx"
        elif "plain" in content_type:
            resultado, tipo = io.BytesIO(response.content), "txt"
        else:
            logger.warning(f"Tipo de arquivo não suportado: {content_type}")
            resultado, tipo = None, None
        return resultado, tipo
    except requests.exceptions.RequestException as e:
        logger.error(f"Erro ao buscar arquivo: {e}")
        raise


def estimar_tokens(
    texto: str,
    modelo: str = None,
) -> int:
    """
    Estima o número de tokens em um texto com base no modelo especificado.

    A função utiliza o encoding associado ao modelo fornecido para calcular
    o número de tokens no texto. Caso o modelo não seja encontrado, um encoding
    padrão é utilizado.

    Args:
        texto (str): O texto para o qual os tokens serão estimados.
        modelo (str): O nome do modelo utilizado para determinar o encoding.
                       Por padrão, utiliza o modelo padrão retornado pela função
                       "env_utils.retornar_modelo_padrao".

    Returns:
        int: O número estimado de tokens no texto.
    """
    if modelo is None:
        modelo = env_utils.retornar_modelo_padrao(
            env_utils.ETipoModelo.EXTRATOR_DOCUMENTOS
        )

    try:
        encoding = tiktoken.encoding_for_model(modelo)
    except KeyError:
        # Caso o modelo não seja encontrado, usa um encoding padrão
        encoding = tiktoken.get_encoding("cl100k_base")

    tokens = encoding.encode(texto)
    return len(tokens) or 0


async def getTextFromPages(pages: list):
    fragmentos = [
        p.page_content for p in pages if hasattr(p, "page_content") and p.page_content
    ]
    return "\n\n".join(fragmentos)
