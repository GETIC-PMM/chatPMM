import asyncio
import logging

from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.util.pdf_extrator_pagina.modelo_auxiliar.imagem_controle import ImagemControle

logger = logging.getLogger(__name__)


class StoreCachedImagem:
    """Store para controle das imagens inferidas, com hashid, texto inferido e status de upload.
    Utilizada para evitar reprocessamento de imagens já inferidas e para manter o controle do status de upload das imagens.

    Utiliza Lock paara garantir a consistência dos dados em cenários de concorrência,
    como múltiplas páginas sendo processadas simultaneamente.
    (NÃO é THREAD-SAFE é SOMENTE COROUTINE-SAFE, usar somente em cenários como asyncio.)

    Pode ser utilizada em contexto diferentes do extrator de conteúdo de páginas PDF, como em agentes de upload de imagens,
    etc.
    """

    def __init__(self, store_controle_imagems: dict[str, ImagemControle] = None):
        self.store_controle_imagems = store_controle_imagems or {}
        self.imagens_lock = asyncio.Lock()

    async def upsert_controle_imagem_somente_inferencia(
        self, hashid: str, texto_inferido: str
    ) -> None:
        """
        Realiza upsert do controle de imagem, atualizando somente o texto inferido.
        Caso o controle de imagem não exista, é criado um novo com is_upload_concluido definido como False.

        Foi criado para ser usado na inferencia dentro do extrator para não afetar a flag do upload.
        """
        logger.info(
            Bcolors.OKBLUE
            + f"Atualizando texto inferido para hashid: {hashid}"
            + Bcolors.ENDC
        )
        async with self.imagens_lock:
            controle_imagem = self.store_controle_imagems.get(hashid)
            if controle_imagem:
                controle_imagem.texto_inferido = texto_inferido
            else:
                self.store_controle_imagems[hashid] = ImagemControle(
                    hashid=hashid,
                    texto_inferido=texto_inferido,
                    is_upload_concluido=False,
                    easy_id_imagem_llm=-1,
                )

    async def upsert_controle_imagem_somente_upload(
        self, hashid: str, is_upload_concluido: bool
    ) -> None:
        """
        Realiza upsert do controle de imagem, atualizando somente o status de upload.
        Caso o controle de imagem não exista, é criado um novo com texto_inferido definido como string vazia.
        """
        Bcolors.print_bold_green(
            f"Atualizando status de upload para hashid: {hashid} - is_upload_concluido: {is_upload_concluido}"
        )
        async with self.imagens_lock:
            controle_imagem = self.store_controle_imagems.get(hashid)
            if controle_imagem:
                controle_imagem.is_upload_concluido = is_upload_concluido
            else:
                self.store_controle_imagems[hashid] = ImagemControle(
                    hashid=hashid,
                    texto_inferido=None,
                    is_upload_concluido=is_upload_concluido,
                )

    async def is_uploaded_by_hash(self, hashid: str) -> bool:
        async with self.imagens_lock:
            return self.store_controle_imagems.get(
                hashid, ImagemControle()
            ).is_upload_concluido

    async def get_texto_inferido_by_hash(self, hashid: str) -> str:
        """Retorno o texto inferido para um hashid específico

        Obs.: se tiver marcado com upload concluído, mas o texto inferido for None, significa que a imagem foi
        processada para upload, mas ainda não passou pelo processo de inferência.
        pois sempre que sobe só o upload o Texto inferido é setado como None, caso não exista inferências anterior.
        """
        async with self.imagens_lock:
            controle_imagem = self.store_controle_imagems.get(hashid)
            if controle_imagem:
                return controle_imagem.texto_inferido
            return None
