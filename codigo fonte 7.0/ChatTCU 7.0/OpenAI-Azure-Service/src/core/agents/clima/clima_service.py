import io
import logging
import mimetypes
import os
import re
import unicodedata
import zipfile
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

import aiofiles
import aiohttp

from src.conf.env import get_configs
from src.core.agents.clima.clima_utils import fetch_pymupdf
from src.infrastructure.azure_blob.azure_blob import AzureBlob
from src.infrastructure.elasticsearch.elasticsearch import ElasticSearch
from src.infrastructure.env import INDICE_ELASTIC
from src.infrastructure.security_tokens import DecodedToken

configs = get_configs()
logger = logging.getLogger(__name__)


VERBOSE = True


def __create_elastic_search():
    return ElasticSearch(
        configs.ELASTIC_LOGIN.get_secret_value(),
        configs.ELASTIC_PASSWORD,
        configs.ELASTIC_URL,
        INDICE_ELASTIC,
    )


async def salva_pdf_em_texto_no_blob(
    hash_arquivo: str, pdf_in_text: str, CONTAINER_NAME: str
):
    blob = AzureBlob()

    # Converte o texto para bytes
    texto_bytes = pdf_in_text.encode("utf-8")

    # Define mime type e extensão para texto
    mime_type = "text/plain"
    extensao = mimetypes.guess_extension(mime_type) or ".txt"

    # Monta o nome do blob usando o hash e a extensão
    nome_blob = f"{hash_arquivo}{extensao}"

    logger.info(f"Nome do Blob: {nome_blob}")
    logger.info(f"Hash: {hash_arquivo}")
    logger.info(f"Extensão: {extensao}")
    logger.info(f"Size: {len(texto_bytes)} bytes")

    # Faz o upload do conteúdo em texto no blob
    await blob.upload_blob(CONTAINER_NAME.lower(), data=texto_bytes, filename=nome_blob)


async def get_pdf_do_blob(hash_arquivo, container_name: str):
    blob = AzureBlob()
    try:
        texto_recuperado = await blob.download_blob(container_name, hash_arquivo)
        return texto_recuperado

    except Exception as e:
        logger.error(f"Erro ao baixar o blob: {e}")
        return None


def normaliza_nome_pais(nome: str) -> str:
    nome = nome.strip()
    nome = unicodedata.normalize("NFD", nome)
    nome = "".join(c for c in nome if unicodedata.category(c) != "Mn")
    nome = nome.lower()
    nome = nome.replace(" ", "-")
    nome = re.sub(r"[^a-z0-9\-]", "", nome)
    nome = re.sub(r"-+", "-", nome)
    return nome


# TODO METODO PARA SALVAR NO BLOB, TESTE EM UM SEGUNDO MOMENTO
async def salva_response_com_versao_azure_blob(
    regiao: str, itemcode: str, response: str, csv_id: str, container_name: str
):
    blob = AzureBlob()

    # Normalizar nome do país
    regiao = normaliza_nome_pais(regiao)
    csv_id = os.path.splitext(csv_id)[0]

    prefix = f"{csv_id}-{regiao}-{itemcode}-v"

    # Listar blobs existentes com o prefixo (substitui verifica_existencia_container)
    blobs_existentes = await blob.lista_blobs_com_prefixo(container_name, prefix)

    versoes = []
    padrao_versao = re.compile(rf"{re.escape(prefix)}" + r"(\d+)\.txt")
    for nome_blob in blobs_existentes:
        match = padrao_versao.match(nome_blob)
        if match:
            versoes.append(int(match.group(1)))

    if versoes:
        proxima_versao_num = max(versoes) + 1
    else:
        proxima_versao_num = 1

    versao_str = f"v{proxima_versao_num:02d}"
    nome_blob = f"{csv_id}-{regiao}-{itemcode}-{versao_str}.txt"

    conteudo_bytes = response.encode("utf-8")

    await blob.upload_blob(container_name, data=conteudo_bytes, filename=nome_blob)

    logger.info(f"Response salvo no blob: {nome_blob}")
    return nome_blob


def extrai_componente_do_itemcode(item_code: str) -> str:
    # Exemplo: item_code = "F1A"
    # componente = primeiros 2 caracteres (letra + número)
    # Ajuste se o padrão for diferente
    if len(item_code) >= 2:
        return item_code[:2]  # "F1"
    else:
        # fallback, se item_code curto demais
        return item_code


async def salva_response_com_versao_local(
    pais: str,
    itemcode: str,
    response: str,
    base_path: str = "src/infrastructure/climate_scanner/data",
):
    componente = extrai_componente_do_itemcode(itemcode)
    pasta_destino = os.path.join(base_path, pais, componente, itemcode)
    os.makedirs(pasta_destino, exist_ok=True)

    prefix = f"{pais}-{itemcode}-v"
    padrao_versao = re.compile(rf"{re.escape(prefix)}" + r"(\d+)\.txt")

    arquivos_existentes = [
        f
        for f in os.listdir(pasta_destino)
        if f.startswith(prefix) and f.endswith(".txt")
    ]

    versoes = []
    for nome_arquivo in arquivos_existentes:
        match = padrao_versao.match(nome_arquivo)
        if match:
            versoes.append(int(match.group(1)))

    if versoes:
        proxima_versao_num = max(versoes) + 1
    else:
        proxima_versao_num = 1

    versao_str = f"v{proxima_versao_num:02d}"
    nome_arquivo = f"{pais}-{itemcode}-{versao_str}.txt"
    caminho_completo = os.path.join(pasta_destino, nome_arquivo)

    async with aiofiles.open(caminho_completo, mode="w", encoding="utf-8") as f:
        await f.write(response)

    logger.info(f"Response salvo localmente: {caminho_completo}")
    return caminho_completo


async def baixa_blobs_zip_por_csv_id(
    file_id: str, container_name: str = "climate-scanner"
):
    blob = AzureBlob()

    csv_id_sem_extensao = os.path.splitext(file_id)[0]

    prefix = f"{csv_id_sem_extensao}-"

    blobs_existentes = await blob.lista_blobs_com_prefixo(container_name, prefix)
    if not blobs_existentes:
        logger.warning(f"Nenhum blob encontrado com prefixo {prefix}")
        return None

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(
        zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED
    ) as zipf:
        for nome_blob in blobs_existentes:
            conteudo = await blob.download_blob(container_name, nome_blob)

            partes = nome_blob.split("-", 2)
            if len(partes) == 3:
                nome_arquivo_sem_hash = partes[2]
            else:
                nome_arquivo_sem_hash = nome_blob

            extensao = os.path.splitext(nome_arquivo_sem_hash)[1]
            if extensao == "":
                nome_arquivo_sem_hash += ".txt"

            zipf.writestr(nome_arquivo_sem_hash, conteudo)

    zip_buffer.seek(0)

    logger.info(
        f"ZIP criado com {len(blobs_existentes)} arquivos para o prefixo {prefix}"
    )
    return zip_buffer.getvalue()


async def processar_link(link: str, token: DecodedToken) -> str | Any:
    try:
        # Validação simples do link do YouTube (pode ser melhorada)
        youtube_regex = re.compile(r"^(https?://)?(www\.youtube\.com|youtu\.?be)/.+$")
        if not youtube_regex.match(link):
            extracted_text = await fetch_pymupdf(link)
            if not extracted_text:
                raise ValueError(f"Falha ao extrair texto do link: {link}")
            return extracted_text

        # Limpar o link do YouTube, mantendo apenas o parâmetro 'v'
        parsed_url = urlparse(link)
        query_params = parse_qs(parsed_url.query)

        if "v" in query_params:
            new_query = urlencode({"v": query_params["v"][0]})
        else:
            new_query = parsed_url.query

        cleaned_url = urlunparse(
            (
                parsed_url.scheme,
                parsed_url.netloc,
                parsed_url.path,
                parsed_url.params,
                new_query,
                parsed_url.fragment,
            )
        )

        GABI_URL = configs.GABI_URL
        url = f"{GABI_URL}/api/transcricao"
        headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {token.raw_token}",
        }
        params = {"youtube_link": cleaned_url}
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, params=params) as response:
                response.raise_for_status()
                json_response = await response.json()
                transcricao = json_response.get("transcricao", "")
                if not transcricao:
                    raise ValueError(f"Nenhuma transcrição obtida para o link: {link}")
                return transcricao

    except Exception as e:
        logger.error(f"Erro ao processar link {link}: {e}")
        raise
