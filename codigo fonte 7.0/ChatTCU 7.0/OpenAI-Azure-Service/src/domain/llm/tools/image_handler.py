import base64
import io
import mimetypes

from src.infrastructure.env import MODELOS
from src.util.upload_util import calcula_hash


async def base64_to_blob_name(img_base64):
    imagem_binario = base64.b64decode(img_base64)
    mime_type = "image/jpeg"
    extensao = mimetypes.guess_extension(mime_type) or ".jpg"
    arquivo_simulado = io.BytesIO(imagem_binario)
    hash_arquivo = await calcula_hash(arquivo_simulado)
    hash_arquivo = f"{hash_arquivo}-{len(imagem_binario)}"
    nome_blob = f"{hash_arquivo}{extensao}"
    return nome_blob


async def verificar_modelo_com_imagem(modelo_nome: str):
    modelo = MODELOS.get(modelo_nome)
    if modelo is None or not modelo["inputs"].get("image", False):
        return None
    return modelo


async def verifica_mensagem_com_imagem(historico, modelo_nome: str):
    primeira_mensagem_com_imagem = next(
        (
            msg
            for msg in historico
            if any(item.get("type") == "image_url" for item in msg["content"])
        ),
        None,
    )
    if primeira_mensagem_com_imagem:
        modelo = await verificar_modelo_com_imagem(modelo_nome)
        if modelo is None:
            return False
        return True
    return True
