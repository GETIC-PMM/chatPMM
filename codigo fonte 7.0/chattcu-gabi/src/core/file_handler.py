import asyncio
import hashlib
import io
import logging
import os
import traceback
from typing import List, Tuple

import aiofiles
from opentelemetry import trace

from src.domain.schemas import ItemSistema
from src.exceptions import ServiceException
from src.infrastructure.azure_blob.azure_blob import AzureBlob
from src.infrastructure.cosmos.upload_mongo import UploadMongo
from src.infrastructure.env import CONTAINER_NAME
from src.util.gabi_util import name_file

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)


class FileHandler:
    def __init__(self):
        self.cosmos_instance = UploadMongo()
        self.azure_blob_instance = AzureBlob()

    @tracer.start_as_current_span("calcula_hash")
    def calcula_hash(self, caminho_arquivo):
        sha256 = hashlib.sha256()

        with open(caminho_arquivo, "rb") as f:
            while chunk := f.read(8192):  # Lê o arquivo em blocos de 8192 bytes
                sha256.update(chunk)

        return sha256.hexdigest()

    @tracer.start_as_current_span("__upload_content")
    async def __upload_content(
        self,
        content: List[Tuple[str, str]],
        original_blob_name: str,
    ) -> List[str]:

        filenames = []

        for description, item in content:
            try:
                logger.info(
                    f"Vamos agora tentar enviar o arquivo de {description} para o Blob..."
                )

                # Convert the string item to BytesIO
                item_bytes_io = io.BytesIO(item.encode("utf-8"))

                item_filename = await name_file(
                    original_blob_name=original_blob_name, description=description
                )

                logger.info(f"Nome do arquivo a ser enviado: {item_filename}")

                # Ensure the BytesIO object is at the beginning before uploading
                item_bytes_io.seek(0)

                await self.azure_blob_instance.upload_blob(
                    container_name=CONTAINER_NAME,
                    filename=item_filename,
                    data=item_bytes_io,
                )

                filenames.append(item_filename)

                logger.info(f"Upload de {description} foi realizado com sucesso!")
            except Exception as e:
                logger.error(
                    f"Erro ao processar or fazer o upload de {description}: {e}"
                )
                filenames.append("")
            finally:
                await asyncio.sleep(0)

        return filenames

    @tracer.start_as_current_span("__save_responses_in_blob")
    async def save_responses_in_blob(
        self,
        content,
        original_blob_name: str,
    ):
        # Tentar enviar o conteúdo para o Azure Blob
        items_filename = []

        try:
            logger.info("Enviando o conteúdo das respostas para o Azure Blob...")

            items_filename = await self.__upload_content(content, original_blob_name)

            logger.info(
                "Conteúdo das respostas da análise das legendas automáticas enviado com sucesso!"
            )
        except Exception as e:
            logger.error(
                f"Erro ao enviar o conteúdo das respostas da análise das legendas automáticas para o Azure Blob: {e}"
            )

            items_filename = []
        finally:
            await asyncio.sleep(0)

        return items_filename

    @tracer.start_as_current_span("__get_original_file_from_blob")
    async def get_original_file_from_blob(
        self, temp_dir: str, mongo_registry: ItemSistema
    ):
        try:
            async with aiofiles.tempfile.NamedTemporaryFile(
                dir=temp_dir, delete=False
            ) as temp_file:
                logger.info(
                    f"Baixando o arquivo original ({mongo_registry.nome}) do Azure Blob..."
                )

                # Baixar a mídia do Azure Blob
                original_file = await self.azure_blob_instance.download_blob(
                    container_name=CONTAINER_NAME,
                    filename=mongo_registry.nome_blob,
                    temp_file=temp_file,
                )

                if not original_file:
                    await temp_file.close()
                    os.unlink(temp_file.name)
                    raise ServiceException("Arquivo original não encontrado.")

                logger.info("Arquivo original baixado com sucesso.")

                return temp_file.name
        except Exception as e:
            traceback.print_exc()
            logger.error(f"Erro ao buscar o arquivo original: {e}")
            raise ServiceException(f"Erro ao buscar o arquivo original: {e}.") from e
        finally:
            await asyncio.sleep(0)

    @tracer.start_as_current_span("_remove_chunks")
    async def _remove_chunks(self, chunks_dir: str):
        try:
            logger.info("Removendo os trechos de áudio...")

            if os.path.exists(chunks_dir):
                for f in os.listdir(chunks_dir):
                    os.remove(os.path.join(chunks_dir, f))
                os.rmdir(chunks_dir)

            logger.info("Todos os pedaços de áudio foram removidos com sucesso.")
        except Exception as e:
            logger.error(f"Erro ao remover os pedaços de áudio: {e}")

    @tracer.start_as_current_span("_remove_file")
    async def _remove_file(self, audio_path: str):
        try:
            logger.info(f"Removendo o arquivo {audio_path}...")

            if os.path.exists(audio_path):
                os.remove(audio_path)

            logger.info("Arquivo removido com sucesso.")
        except Exception as e:
            logger.error(f"Erro ao remover o arquivo: {e}")

    def _get_chunk_dir(self, temp_dir):
        return os.path.join(temp_dir, "chunks")
