import base64
import io
import logging
import mimetypes
from http.client import BAD_REQUEST
from typing import List, Optional

import fitz  # pymupdf
import requests
from cachetools import TTLCache
from fastapi import HTTPException
from PIL import Image
from starlette.responses import StreamingResponse

from src.conf.env import get_configs
from src.domain.schemas import ImageBase64Out, RespostaImagem
from src.exceptions import BusinessException
from src.infrastructure.azure_blob.azure_blob import AzureBlob
from src.infrastructure.elasticsearch.elasticsearch import ElasticSearch
from src.infrastructure.env import INDICE_ELASTIC
from src.service import auth_service
from src.util.upload_util import calcula_hash

configs = get_configs()
logger = logging.getLogger(__name__)

CACHE_IMAGEM_LOGIN = TTLCache(maxsize=250, ttl=60 * 60 * 2)

VERBOSE = True

from src.infrastructure.env import CONTAINER_NAME


def __create_elastic_search():
    return ElasticSearch(
        configs.ELASTIC_LOGIN.get_secret_value(),
        configs.ELASTIC_PASSWORD.get_secret_value(),
        configs.ELASTIC_URL,
        INDICE_ELASTIC,
    )


# -async def salva_imagem_no_blob(imagens, container_name=CONTAINER_NAME):
async def salva_imagem_no_blob(
    imagens,
    container_name=CONTAINER_NAME,
    original_names: Optional[List[str]] = None,
    save_original_name: bool = False,
):
    blob = AzureBlob()
    nomes_blob = []
    for img_base64 in imagens:
        imagem_binario = base64.b64decode(img_base64)
        logger.info("Imagem convertida para binario")
        mime_type = "image/jpeg"
        extensao = mimetypes.guess_extension(mime_type) or ".jpg"

        arquivo_simulado = io.BytesIO(imagem_binario)

        hash_arquivo = await calcula_hash(arquivo_simulado)

        hash_arquivo = f"{hash_arquivo}-{len(imagem_binario)}"
        nome_blob = f"{hash_arquivo}{extensao}"

        logger.info(f"Nome do Blob: {nome_blob}")
        logger.info(f"Hash: {hash_arquivo}")
        logger.info(f"Extensão: {extensao}")
        logger.info(f"Size: {len(imagem_binario)} bytes")

        try:
            idx = len(nomes_blob)
            original_name = None
            if original_names and idx < len(original_names):
                original_name = original_names[idx]

            if save_original_name and original_name:
                await blob.upload_blob(
                    container_name,
                    data=imagem_binario,
                    filename=nome_blob,
                    metadata={"original_filename": original_name},
                )
                logger.info(f"Metadata original_filename salvo: {original_name}")
            else:
                await blob.upload_blob(
                    container_name, data=imagem_binario, filename=nome_blob
                )
        except TypeError:
            logger.warning(
                "upload_blob não aceitou metadata; fazendo upload sem metadata"
            )
            await blob.upload_blob(
                container_name, data=imagem_binario, filename=nome_blob
            )

        nomes_blob.append(nome_blob)
    return nomes_blob


async def get_imagem_do_blob(id_imagem, container_name=CONTAINER_NAME):
    """
    Busca uma ou mais imagens no blob storage pelo id (ou lista de ids) e container.
    Retorna uma lista de binários (ou None para ids não encontrados).
    """
    blob = AzureBlob()
    try:
        if isinstance(id_imagem, list):
            resultados = []
            for img_id in id_imagem:
                try:
                    imagem_binario = await blob.download_blob(container_name, img_id)
                    resultados.append(imagem_binario)
                except Exception as e:
                    logger.error(f"Erro ao baixar o blob {img_id}: {e}")
                    resultados.append(None)
            return resultados
        else:
            imagem_binario = await blob.download_blob(container_name, id_imagem)
            return imagem_binario
    except Exception as e:
        logger.error(f"Erro ao baixar o blob: {e}")
        return None


async def buscar_imagem(chat_id, msg_id, id_imagem):
    # Chama a função que busca mensagens por chat e código
    if chat_id and msg_id:
        # Não passamos 'id_imagem' aqui, pois não é necessário nessa consulta
        mensagens = await __create_elastic_search().buscar_imagem(
            chat_id=chat_id, msg_id=msg_id, id_imagem=id_imagem
        )
        if mensagens != None:
            if isinstance(mensagens[0], dict):
                id_imagem = mensagens[0].get("id_imagem")
                if id_imagem:
                    logger.info(f"ID da imagem extraído: {id_imagem}")
                    imagem_como_binario = await get_imagem_do_blob(id_imagem)
                    logger.info(
                        f"First 100 bytes of the image data: {imagem_como_binario[:20]}"
                    )
                    return imagem_como_binario
        else:
            return None
    raise ValueError("Identificador de chat inválido!")


def binario_to_base64(imagem_binario: bytes) -> str:
    """Convert image binary data to a base64 string."""
    imagem_base64 = base64.b64encode(imagem_binario).decode("utf-8")
    return imagem_base64


def image_to_base64(image: Image.Image) -> str:
    """Converte a PIL Image para base64 string."""
    buffered = io.BytesIO()
    image.save(buffered, format="JPEG")
    imagem_base64 = base64.b64encode(buffered.getvalue()).decode("utf-8")
    return imagem_base64


def merge_pdf_pages_to_single_image(pdf_binary: bytes, dpi=150):
    """Mescla todas as páginas de um PDF binário em uma única imagem. \
    Utilizado para gerar uma imagem única, quando se é sabido que o PDF contém apenas imagens.
    """
    # 72 é o DPI padrão do PDF
    zoom = dpi / 72
    mat = fitz.Matrix(zoom, zoom)

    doc = fitz.open(stream=pdf_binary, filetype="pdf")
    images = []

    for page in doc:
        pix = page.get_pixmap(matrix=mat)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        images.append(img)

    widths, heights = zip(*(img.size for img in images))
    total_height = sum(heights)
    max_width = max(widths)

    merged_img = Image.new("RGB", (max_width, total_height), color=(255, 255, 255))

    y_offset = 0
    for img in images:
        merged_img.paste(img, (0, y_offset))
        y_offset += img.height

    return merged_img


async def buscar_imagem_b64_por_container_e_hashid(
    container_name: str, imagem_hash_id: str
) -> str:
    if not container_name or not imagem_hash_id:
        raise BusinessException(
            "Parâmetros inválidos para busca de imagem, container_name/imagem_hash_id devem ser preenchidos.",
            BAD_REQUEST,
        )

    try:
        blob = AzureBlob()
        imagem_binario = await blob.download_blob(container_name, imagem_hash_id)
        return binario_to_base64(imagem_binario)

    except Exception as e:
        logger.error(
            f"Erro ao baixar imagem do blob do container: {e} e hash_id: {imagem_hash_id}"
        )
        return None


async def buscar_imagem_login(
    user_token: str,
    user_name: str,
    content_type: str = "application/json",
) -> ImageBase64Out | StreamingResponse:
    chave_cache = f"{user_name}:{content_type}"

    imagem_bytes = CACHE_IMAGEM_LOGIN.get(chave_cache)
    if imagem_bytes:
        logger.debug(f"Cache HIT para user_name={user_name}")
        return RespostaImagem.preparar_resposta(
            imagem_bytes=imagem_bytes,
            tipo_conteudo=content_type,
            nome_arquivo="avatar",
        )

    logger.debug(f"Cache MISS para user_name={user_name}")

    graph_token = await auth_service.obter_obo_token(
        user_token,
        scopes=["https://graph.microsoft.com/User.Read"],
    )

    resp = requests.get(
        "https://graph.microsoft.com/v1.0/me/photo/$value",
        headers={"Authorization": f"Bearer {graph_token}"},
        timeout=10,
    )

    if resp.status_code == 404:
        raise HTTPException(
            status_code=404,
            detail="Nenhuma imagem de avatar encontrada.",
        )

    if resp.status_code != 200:
        raise HTTPException(
            status_code=500,
            detail=f"Erro Graph: {resp.text}",
        )

    CACHE_IMAGEM_LOGIN[chave_cache] = resp.content
    logger.debug(f"Cache armazenado para user_name={user_name}")

    return RespostaImagem.preparar_resposta(
        imagem_bytes=resp.content,
        tipo_conteudo=content_type,
        nome_arquivo="avatar",
    )
