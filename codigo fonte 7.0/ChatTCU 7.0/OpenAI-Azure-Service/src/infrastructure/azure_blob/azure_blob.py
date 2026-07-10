import asyncio
import logging
import traceback
from io import BytesIO
from tempfile import _TemporaryFileWrapper
from typing import BinaryIO, List, Optional

from azure.core.exceptions import ResourceExistsError
from azure.storage.blob.aio import BlobClient, BlobServiceClient, ContainerClient
from tqdm import tqdm

from src.conf.env import get_configs
from src.domain.schemas import BlobDownloadEstruturado

configs = get_configs()
logger = logging.getLogger(__name__)


CONNECT_STR = (
    f"DefaultEndpointsProtocol=https;AccountName={configs.AZURE_BLOB_STG_NAME};"
    + f"AccountKey={configs.AZURE_BLOB_STG_KEY.get_secret_value()};"
    + "EndpointSuffix=core.windows.net"
)


class AzureBlob:
    def __get_blob_service_client(self):
        return BlobServiceClient.from_connection_string(CONNECT_STR)

    async def verifica_existencia_container(self, container_name: str):
        container_client: ContainerClient = None
        blob_service_client: BlobServiceClient = None

        try:
            container_name = container_name.lower()

            logger.info(f"Verificando a existencia do container: {container_name}")

            blob_service_client = self.__get_blob_service_client()

            container_client = blob_service_client.get_container_client(
                container=container_name
            )
            existe = await container_client.exists()

            if existe:
                logger.info(f"O container ({container_name}) já existe!")
            else:
                logger.info(f"O container ({container_name}) NÃO existe!")

            return existe
        except Exception as error:
            logger.error(error)
            raise error
        finally:
            if container_client:
                await container_client.close()

            if blob_service_client:
                await blob_service_client.close()

    async def verifica_existencia_arquivo_container(
        self, file_name: str, container_name: str
    ):
        container_client: ContainerClient = None
        blob_service_client: BlobServiceClient = None
        blob_client: BlobClient = None

        existe = False

        try:
            if await self.verifica_existencia_container(container_name):
                blob_service_client = self.__get_blob_service_client()

                container_client = blob_service_client.get_container_client(
                    container=container_name
                )

                blob_client = container_client.get_blob_client(file_name)

                existe = await blob_client.exists()
        except Exception as exp:
            logger.error(exp)
        finally:
            if blob_client:
                await blob_client.close()

            if container_client:
                await container_client.close()

            if blob_service_client:
                await blob_service_client.close()

        return existe

    async def cria_container(self, container_name: str):
        container_name = container_name.lower()

        container_client: ContainerClient = None
        blob_service_client: BlobServiceClient = None
        status = None

        try:
            logger.info(f"Criando o container: {container_name}")

            blob_service_client = self.__get_blob_service_client()

            container_client = blob_service_client.get_container_client(
                container=container_name
            )

            status = await container_client.create_container()
        except Exception as exp:
            logger.error(exp)
        finally:
            if container_client:
                await container_client.close()

            if blob_service_client:
                await blob_service_client.close()

        return status

    # https://learn.microsoft.com/en-us/azure/storage/blobs/storage-blob-upload-python
    async def upload_blob(
        self,
        container_name: str,
        filename: str = None,
        data: Optional[BinaryIO] = None,
        metadata: Optional[dict] = None,
    ):
        container_name = container_name.lower()

        blob_service_client: BlobServiceClient = None
        container_client: ContainerClient = None
        blob_client: BlobClient = None

        try:
            logger.info(
                f"Tentando enviar arquivo ({filename}) para o container ({container_name})"
            )

            if not await self.verifica_existencia_container(container_name):
                await self.cria_container(container_name)

            blob_service_client = self.__get_blob_service_client()

            container_client = blob_service_client.get_container_client(
                container=container_name
            )

            if not await self.verifica_existencia_arquivo_container(
                file_name=filename, container_name=container_name
            ):
                logger.info(
                    f"O arquivo ({filename}) não existe no container ({container_name})"
                )
                logger.info("Enviando diretamente os dados recebidos")

                upload_kwargs = {"name": filename, "data": data, "overwrite": False}
                if metadata:
                    upload_kwargs["metadata"] = metadata

                blob_client = await container_client.upload_blob(**upload_kwargs)
        except ResourceExistsError:
            logger.warning(
                f"O arquivo '{filename}' já existe no container '{container_name}'."
            )
        except Exception as exp:
            logger.error(exp)
            raise exp
        finally:
            if blob_client:
                await blob_client.close()

            if container_client:
                await container_client.close()

            if blob_service_client:
                await blob_service_client.close()

    async def recupera_blobs(self, container_name: str):
        container_name = container_name.lower()

        blob_service_client: BlobServiceClient = None
        container_client: ContainerClient = None
        blobs = []

        try:
            logger.info(
                f"Carregando a lista de arquivos do container: {container_name}"
            )

            if not await self.verifica_existencia_container(container_name):
                raise Exception("O usuário não possui arquivos processados")

            blob_service_client = self.__get_blob_service_client()

            container_client = blob_service_client.get_container_client(
                container=container_name
            )

            async for blob in container_client.list_blobs():
                logger.info(f"{blob.name}\n")
                blobs.append(blob.name)
        except Exception as exp:
            logger.error(exp)
        finally:
            if container_client:
                await container_client.close()

            if blob_service_client:
                await blob_service_client.close()

        return blobs

    async def download_blob(
        self,
        container_name: str,
        filename: str,
        temp_file: Optional[_TemporaryFileWrapper] = None,
    ):
        container_name = container_name.lower()

        logger.info(filename)
        logger.info("[DOWNLOAD]" + filename)

        if not await self.verifica_existencia_arquivo_container(
            file_name=filename, container_name=container_name
        ):
            raise FileNotFoundError("O arquivo desejado não encontra-se no repositório")

        blob_service_client: BlobServiceClient = None
        blob_client: BlobClient = None

        try:
            blob_service_client = self.__get_blob_service_client()

            blob_client = blob_service_client.get_blob_client(
                container=container_name, blob=filename
            )

            # para pegar as props do blob
            blob_properties = await blob_client.get_blob_properties()
            progress_bar = tqdm(
                total=blob_properties.size,
                unit="B",
                unit_scale=True,
                desc=f"Baixando {filename}",
                leave=True,
            )

            download_stream = await blob_client.download_blob()

            if temp_file:
                async for chunk in download_stream.chunks():
                    # Escrever no arquivo temporário
                    await temp_file.write(chunk)
                    # Atualizar a barra de progresso
                    progress_bar.update(len(chunk))

                progress_bar.close()

                return None

            return await download_stream.readall()
        except Exception as exp:
            traceback.print_exc()
            logger.error(exp)
            raise exp
        finally:
            if blob_client:
                await blob_client.close()

            if blob_service_client:
                await blob_service_client.close()

    async def download_blob_as_stream(self, container_name: str, filename: str):
        data = await self.download_blob(
            container_name=container_name, filename=filename
        )
        return BytesIO(data)

    async def lista_blobs_com_prefixo(self, container_name: str, prefix: str):
        container_client: ContainerClient = None
        blob_service_client: BlobServiceClient = None
        blobs = []

        try:
            if not await self.verifica_existencia_container(container_name):
                logger.warning(f"Container {container_name} não existe.")
                return blobs

            blob_service_client = self.__get_blob_service_client()
            container_client = blob_service_client.get_container_client(
                container=container_name
            )

            async for blob in container_client.list_blobs(name_starts_with=prefix):
                blobs.append(blob.name)

        except Exception as exp:
            logger.error(exp)
            raise
        finally:
            if container_client:
                await container_client.close()
            if blob_service_client:
                await blob_service_client.close()

        return blobs

    async def _download_semaforico(
        self, container_name: str, nome_arquivo_blob: str, semaphore: asyncio.Semaphore
    ):
        async with semaphore:
            data = await self.download_blob(container_name, nome_arquivo_blob)
            return BlobDownloadEstruturado(nome_arquivo=nome_arquivo_blob, data=data)

    async def download_varios_arquivos_blob(
        self,
        container_name: str,
        filenames: List[str],
        limit: int = 10,
    ) -> List[BlobDownloadEstruturado]:
        """
        Baixa vários blobs simultaneamente usando um semáforo para limitar a concorrência.
        Args:
            :param container_name {str} -- Nome do container onde os blobs estão armazenados.
            :param filenames {List[str]} -- Lista de nomes dos blobs a serem baixados.
            :param limit {int} -- Número máximo de downloads simultâneos.
        :returns:
            List[BlobDownloadEstruturado] -- Lista de objetos BlobDownloadEstruturado contendo os dados dos blobs baixados.
        """
        try:
            if container_name is None or container_name.strip() == "":
                raise ValueError("O nome do container não pode ser vazio.")

            if filenames is None or len(filenames) == 0:
                return []

            semaphore = asyncio.Semaphore(limit)
            tasks = [
                self._download_semaforico(container_name, name, semaphore)
                for name in filenames
            ]

            resultados_tasks_estruturados = await asyncio.gather(
                *tasks, return_exceptions=True
            )

            lista_resultados = []
            # tratamento para erros individuais
            for blob_estruturado in resultados_tasks_estruturados:
                if isinstance(blob_estruturado, Exception):
                    logger.error(f"Erro ao baixar o blob: {blob_estruturado}")
                else:
                    lista_resultados.append(blob_estruturado)

            return lista_resultados

        except Exception as exp:
            logger.error(f"Erro em download_varios_arquivos_blob: {exp}")
            return []

    async def upload_blob_fast(
        self,
        container_name: str,
        filename: str,
        data: BinaryIO,
        overwrite: bool = False,
        is_to_create_container: bool = False,
    ):
        """
        Upload otimizado que reutiliza um único BlobServiceClient para todas as
        verificações e o upload em si.
        Args:
            :param container_name {str} -- Nome do container.
            :param filename {str} -- Nome do arquivo no blob.
            :param data {BinaryIO} -- Dados binários a serem enviados.
            :param overwrite {bool} -- Se True, sobrescreve o blob caso já exista.
        """
        container_name = container_name.lower()
        blob_service_client: BlobServiceClient = None

        try:
            logger.info(
                f"Tentando enviar arquivo ({filename}) para o container ({container_name})"
            )

            blob_service_client = self.__get_blob_service_client()

            container_client = blob_service_client.get_container_client(
                container=container_name
            )

            if is_to_create_container:
                try:
                    await container_client.create_container()
                    logger.info(f"Container criado: {container_name}")
                except ResourceExistsError:
                    logger.debug(
                        f"Container ({container_name}) já existe, seguindo com upload."
                    )
            else:
                if not await container_client.exists():
                    msg = f"O container '{container_name}' não existe, is_to_create_container=True para autocriar."
                    logger.warning(msg)
                    raise Exception(msg)

            if not overwrite:
                blob_client = container_client.get_blob_client(filename)
                if await blob_client.exists():
                    logger.warning(
                        f"O arquivo '{filename}' já existe no container '{container_name}'."
                    )
                    return

            logger.info(
                f"O arquivo ({filename}) será enviado ao container ({container_name})"
            )

            await container_client.upload_blob(
                name=filename, data=data, overwrite=overwrite
            )

            logger.info(
                f"Arquivo ({filename}) enviado com sucesso para ({container_name})"
            )

        except ResourceExistsError:
            logger.warning(
                f"O arquivo '{filename}' já existe no container '{container_name}'."
            )
        except Exception as exp:
            logger.error(exp)
            raise exp
        finally:
            if blob_service_client:
                await blob_service_client.close()
