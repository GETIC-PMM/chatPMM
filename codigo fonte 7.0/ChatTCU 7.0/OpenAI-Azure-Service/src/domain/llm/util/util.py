import base64
import io
import logging
import re
from datetime import datetime
from typing import List

import pytz
import tiktoken
from PIL import Image

from src.domain.schemas import BlobDownloadEstruturado
from src.domain.trecho import Trecho
from src.infrastructure.azure_blob.azure_blob import AzureBlob

logger = logging.getLogger(__name__)


def get_ministros() -> List[str]:
    ministros = []
    # ativos
    ministros.append("ANTONIO ANASTASIA")
    ministros.append("AROLDO CEDRAZ")
    ministros.append("AUGUSTO NARDES")
    ministros.append("AUGUSTO SHERMAN")
    ministros.append("BENJAMIN ZYMLER")
    ministros.append("BRUNO DANTAS")
    ministros.append("JHONATAN DE JESUS")
    ministros.append("JORGE OLIVEIRA")
    ministros.append("MARCOS BEMQUERER")
    ministros.append("VITAL DO RÊGO")
    ministros.append("WALTON ALENCAR RODRIGUES")
    ministros.append("WEDER DE OLIVEIRA")
    # inativos
    ministros.append("ADHEMAR PALADINI GHISI")
    ministros.append("ADYLSON MOTTA")
    ministros.append("ANA ARRAES")
    ministros.append("ANDRÉ DE CARVALHO")
    ministros.append("GUILHERME PALMEIRA")
    ministros.append("HUMBERTO GUIMARÃES SOUTO")
    ministros.append("IRAM SARAIVA")
    ministros.append("JOSÉ JORGE")
    ministros.append("JOSÉ MUCIO MONTEIRO")
    ministros.append("LINCOLN MAGALHÃES DA ROCHA")
    ministros.append("MARCOS VINICIOS VILAÇA")
    ministros.append("OCTÁVIO GALLOTTI")
    ministros.append("RAIMUNDO CARREIRO")
    ministros.append("UBIRATAN AGUIAR")
    ministros.append("VALMIR CAMPELO")

    return ministros


def get_ministros_as_string() -> str:
    return ", ".join(get_ministros())


def filtrar_trechos_utilizados(
    trechos: List[Trecho], texto: str | List
) -> List[Trecho]:
    if not trechos or not texto:
        return []

    try:
        if isinstance(texto, List):
            tmp = ""
            for t in texto:
                if isinstance(t, str):
                    tmp += t
                elif isinstance(t, dict):
                    tmp += t.get("text", "")
            texto = tmp

        trechos_encontrados = re.findall(r"\[([^]]+)\]", texto)
        trechos_utilizados = []

        for i, trecho in enumerate(trechos):
            if trecho.id_registro in trechos_encontrados:
                trechos_utilizados.append(trecho)
            # cobre situações onde a ref é [Arquivo .....]
            elif (
                f"{trecho.id_registro.replace('Arquivo ', '') if trecho.id_registro else ''}"
                in trechos_encontrados
            ):
                trechos_utilizados.append(trecho)
            # cobre situações onde a ref é [^1^]
            elif f"^{i + 1}^" in trechos_encontrados:
                trechos_utilizados.append(trecho)
            # cobre situações onde a ref é [^1]
            elif f"^{i + 1}" in trechos_encontrados:
                trechos_utilizados.append(trecho)
            # cobre situações onde a ref é [1]
            elif f"{i + 1}" in trechos_encontrados:
                trechos_utilizados.append(trecho)

        return trechos_utilizados
    except Exception as e:
        print(texto)
        raise e


async def preenche_imagens_b64_trecho_selecionado(trecho: Trecho):
    """
    Preenche o atributo imagens_b64 do trecho com as imagens em base64 obtidas do blob storage.
    (SOMENTE UM TRECHO)
    Args:
        :param trecho {Trecho} -- Trecho do qual as imagens serão preenchidas
    """

    if trecho.imagens_hash and len(trecho.imagens_hash) > 0:
        cliente_blob = AzureBlob()
        for hash_id in trecho.imagens_hash:
            try:
                imagem_binario = await cliente_blob.download_blob(
                    "imagens-pdf-processados", hash_id
                )
                if imagem_binario:
                    thumb_b64 = criar_thumbnail_imagem_em_base64(imagem_binario)
                    if not trecho.imagens_b64:
                        trecho.imagens_b64 = []
                    trecho.imagens_b64.append(thumb_b64)
            except Exception as e:
                logger.error(
                    f"Erro ao buscar imagem no blobstorage para cast em base64. hash_id {hash_id}: {e}"
                )


async def preenche_imagens_b64_trecho_em_lote(trechos: List[Trecho]):
    """
    Preenche o atributo imagens_b64 dos trechos com as imagens em base64 obtidas do blob storage.
    (VÁRIOS TRECHOS EM LOTE)
    Args:
        :param trechos {List[Trecho]} -- Lista de trechos dos quais as imagens serão preenchidas
    :returns:
        List[Trecho] -- Mesma lista de trechos passada por parâmetro, porém com o atributo imagens_b64 preenchido
    """
    cliente_blob = AzureBlob()

    # busca todas as imagens_hash dos trechos
    imagens_hash_ids = filtrar_imagens_hash_desduplicadas(trechos)

    if not imagens_hash_ids or len(imagens_hash_ids) == 0:
        return

    # baixo todas essa imagens de maneira semafórica otimizada
    blobs_estruturados: List[
        BlobDownloadEstruturado
    ] = await cliente_blob.download_varios_arquivos_blob(
        "imagens-pdf-processados",
        imagens_hash_ids,
        limit=10,
    )
    # faz o cast da img para base64 e preenche os trechos na referência passada por parâmetro
    # como thumb para não pesar nos dtos de reposta das imagens, uma vez que essas nem podem ser abertas...
    for blob_estruturado in blobs_estruturados:
        thumb_b64 = criar_thumbnail_imagem_em_base64(blob_estruturado.data)

        # repopular os trechos que possuem essa imagem
        for trecho in trechos:
            if (
                trecho.imagens_hash
                and blob_estruturado.nome_arquivo in trecho.imagens_hash
            ):
                idx = trecho.imagens_hash.index(blob_estruturado.nome_arquivo)
                # preencho a lista de b64 com None, pra depois adicionar o thumb na posição correta ex.: [None, b64, None]
                while len(trecho.imagens_b64) < len(trecho.imagens_hash):
                    trecho.imagens_b64.append(None)
                trecho.imagens_b64[idx] = thumb_b64


def filtrar_imagens_hash_desduplicadas(trechos: List[Trecho]) -> List[str]:
    imagens_hash_ids = []
    for trecho in trechos:
        if trecho.imagens_hash and len(trecho.imagens_hash) > 0:
            trecho.imagens_b64 = []
            for hash_id in trecho.imagens_hash:
                imagens_hash_ids.append(hash_id)
    return list(set(imagens_hash_ids))


def retornar_object_id(id_completo: str) -> str:
    partes = id_completo.split("-")
    return "-".join(partes[:-1]) if len(partes) > 1 else id_completo


def criar_thumbnail_imagem_em_base64(imagem_binario: bytes, tamanho=(128, 128)) -> str:
    """Cria um thumbnail de uma imagem binária e retorna como base64 string."""
    try:
        image = Image.open(io.BytesIO(imagem_binario))
        image.thumbnail(tamanho)
        thumb_io = io.BytesIO()
        image.save(thumb_io, format="JPEG")
        thumb_b64 = base64.b64encode(thumb_io.getvalue()).decode("utf-8")
        return thumb_b64
    except Exception as e:
        logger.error(f"Erro ao criar thumbnail e converter para b64: {e}")
        return None


def num_tokens_from_string(string: str, encoding_name: str = "cl100k_base") -> int:
    """Returns the number of tokens in a text string."""

    encoding = tiktoken.get_encoding(encoding_name)
    num_tokens = len(encoding.encode(string))

    return num_tokens


def meses_em_portugues():
    """Retorna os meses em português."""
    return [
        "janeiro",
        "fevereiro",
        "março",
        "abril",
        "maio",
        "junho",
        "julho",
        "agosto",
        "setembro",
        "outubro",
        "novembro",
        "dezembro",
    ]


def get_data_now_extenso_em_portugues():
    agora = datetime.now()
    dia = agora.day
    mes = meses_em_portugues()[agora.month - 1]
    ano = agora.year
    return f"{dia} de {mes} de {ano}"


def get_prefixo_prompt():
    prefixo = (
        "Você é uma inteligência artificial generativa, um assitente chamado ChatTCU.\n"
        + f"O dia de hoje é {datetime.now(pytz.timezone('America/Sao_Paulo')).strftime('%d.%m.%Y %H:%M')}.\n"
    )
    return prefixo
