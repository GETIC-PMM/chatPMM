import asyncio
import logging
from typing import Any, Dict, Union
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

import aiofiles
from opentelemetry import trace

from src.core.audio_handler import AudioHandler
from src.core.file_handler import FileHandler
from src.core.summarize_handler import SummarizeHandler
from src.core.transcribe_handler import TranscribeHandler
from src.core.video_handler import VideoHandler
from src.core.yt_handler import YTHandler
from src.domain.schemas import GabiResponse, MediaMetadata
from src.exceptions import ServiceException
from src.infrastructure.azure_blob.azure_blob import AzureBlob
from src.infrastructure.cosmos.mongo import Mongo
from src.infrastructure.env import TIPOS_VIDEOS_PERMITIDOS
from src.infrastructure.security_tokens import DecodedToken
from src.util.gabi_util import is_valid_youtube_url

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)


class GabiService:
    qtd_chunk: int = 0

    def __init__(self):
        self.cosmos_instance = Mongo()
        self.azure_blob_instance = AzureBlob()

        self.summ_handler = SummarizeHandler()
        self.transcribe_handler = TranscribeHandler()
        self.file_handler = FileHandler()
        self.video_handler = VideoHandler()
        self.audio_handler = AudioHandler()
        self.yt_handler = YTHandler()

    def __make_content(
        self, total_transcript_with_time_stamps, total_transcript, summary
    ):
        return [
            ("summary", summary),
            (
                "total_transcript_with_time_stamps",
                total_transcript_with_time_stamps,
            ),
            ("total_transcript", total_transcript),
        ]

    async def __process_audio(
        self, temp_dir, downloaded_file_name, audio_extracted_name, token
    ):
        await self.audio_handler.split_audio_into_chunks(
            temp_dir=temp_dir,
            downloaded_file_name=downloaded_file_name,
            audio_extracted_name=audio_extracted_name,
        )

        # Transcrever os pedaços de áudio
        total_transcript_with_time_stamps, total_transcript = (
            await self.transcribe_handler.transcribe_audio(
                temp_dir=temp_dir,
                audio_extracted_name=audio_extracted_name,
                token=token,
                language="pt",
                downloaded_file_name=downloaded_file_name,
                delete_files=True,
            )
        )

        return total_transcript_with_time_stamps, total_transcript

    async def __process_video(self, temp_dir, downloaded_file_name, token):
        audio_extracted_name = await self.video_handler.extract_audio_from_video(
            temp_dir=temp_dir, downloaded_file_name=downloaded_file_name
        )

        return await self.__process_audio(
            temp_dir, downloaded_file_name, audio_extracted_name, token
        )

    async def __process_uploaded_file(
        self,
        temp_dir,
        token,
        mongo_registry,  # audio_extracted_name
    ):
        total_transcript_with_time_stamps, total_transcript = None, None

        # baixa o arquivo original do blob
        downloaded_file_name = await self.file_handler.get_original_file_from_blob(
            temp_dir=temp_dir, mongo_registry=mongo_registry
        )

        # Verificar se o arquivo é um vídeo e extrair o áudio
        if mongo_registry.tipo_midia in TIPOS_VIDEOS_PERMITIDOS:
            logger.info("Iniciando o processamento do vídeo...")

            total_transcript_with_time_stamps, total_transcript = (
                await self.__process_video(
                    temp_dir=temp_dir,
                    downloaded_file_name=downloaded_file_name,
                    token=token,
                )
            )
        else:
            logger.info("Iniciando o processamento do áudio...")

            total_transcript_with_time_stamps, total_transcript = (
                await self.__process_audio(
                    temp_dir=temp_dir,
                    downloaded_file_name=downloaded_file_name,
                    audio_extracted_name=downloaded_file_name,
                    token=token,
                )
            )

        return total_transcript_with_time_stamps, total_transcript

    async def __process_media(
        self,
        media_data,
        token,
        temp_dir,
        # audio_extracted_name,
        mongo_registry,
    ):
        if media_data.link and is_valid_youtube_url(media_data.link):
            logger.info("Iniciando o processamento do link...")
            media_data.link = await self.checka_lista_yt(media_data.link)
            subtitle_json = await self.yt_handler.get_subtitle_content(
                media_data.link, "pt"
            )

            # realiza o download do vídeo em paralelo sempre que for um link
            _ = asyncio.create_task(
                self.yt_handler.download_video(
                    media_data.link,
                    token.login.lower(),
                    media_data.item_id,
                    mongo_registry,
                )
            )

            # Caso a URL da legenda seja obtida, realizar o streaming para a memória
            if subtitle_json:
                logger.info(
                    "Encontrada a JSON da legenda automática do Youtube. Realizando o streaming para a memória..."
                )
                return await self.yt_handler.get_transcriptions(subtitle_json)

            logger.info(
                """Nenhuma legenda automática encontrada ou erro ao extrair legendas.             
            Iniciando o download do vídeo para processamento local..."""
            )

            # joga para executar em thread separada
            downloaded_file_name = await self.yt_handler.download_audio(
                media_data.link, temp_dir
            )

            return await self.__process_audio(
                temp_dir=temp_dir,
                downloaded_file_name=downloaded_file_name,
                audio_extracted_name=downloaded_file_name,
                token=token,
            )

        return await self.__process_uploaded_file(
            temp_dir=temp_dir,
            token=token,
            mongo_registry=mongo_registry,
        )

    @tracer.start_as_current_span("process")
    async def process(
        self,
        media_data: MediaMetadata,
        token: DecodedToken,
    ) -> Union[GabiResponse, tuple]:
        total_transcript_with_time_stamps, total_transcript = None, None

        # Resgatar o nome_blob da mídia no CosmosDB
        mongo_registry = await self.cosmos_instance.busca_por_id(
            object_id=media_data.item_id, usr=token.login.lower(), removido=False
        )

        if not mongo_registry:
            raise ServiceException("Registro do arquivo original não encontrado.")

        async with aiofiles.tempfile.TemporaryDirectory() as temp_dir:
            total_transcript_with_time_stamps, total_transcript = (
                await self.__process_media(
                    media_data=media_data,
                    token=token,
                    temp_dir=temp_dir,
                    mongo_registry=mongo_registry,
                )
            )

            if total_transcript_with_time_stamps is None or total_transcript is None:
                raise ServiceException(
                    "Erro ao processar a mídia, nenhuma transcrição foi obtida."
                )

            summary = await self.summ_handler.summarize_transcription(
                total_transcript,
                token,
                media_data.tipo_conteudo,
            )

            # Preparando a resposta
            content = self.__make_content(
                total_transcript_with_time_stamps, total_transcript, summary
            )

            # Enviar o conteúdo do processamento da transcrição para o Azure Blob
            items_filename = await self.file_handler.save_responses_in_blob(
                content,
                mongo_registry.nome_blob,
            )

            return GabiResponse(
                transcript=total_transcript,
                summary=summary,
                itens_filenames=items_filename,
            )

    @tracer.start_as_current_span("trasnscricao")
    async def recuperar_transcricao(
        self,
        link: str,
    ) -> Dict[str, str]:
        subtitle_url = await self.yt_handler.get_subtitle_url(link)
        _, total_transcript = await self.yt_handler.get_transcriptions(subtitle_url)
        return {"transcricao": total_transcript}

    async def checka_lista_yt(self, link: str) -> str | Any:
        parsed_url = urlparse(link)
        query_params = parse_qs(parsed_url.query)

        playlist_params = {"list", "index", "t", "start", "feature"}

        if "v" not in query_params:
            # Se não tem 'v', retorna o link original
            return link

        # Verifica se há parâmetros de playlist para remover
        has_playlist_params = any(param in query_params for param in playlist_params)

        if not has_playlist_params:
            # Não há parâmetros para remover, retorna link original
            return link

        # Remove os parâmetros relacionados a playlist, mantendo 'v' e outros que não sejam playlist_params
        filtered_params = {
            k: v
            for k, v in query_params.items()
            if k == "v" or k not in playlist_params
        }

        new_query = urlencode(filtered_params, doseq=True)

        # Garante que o esquema seja https se estiver vazio
        scheme = parsed_url.scheme if parsed_url.scheme else "https"

        cleaned_url = urlunparse(
            (
                scheme,
                parsed_url.netloc,
                parsed_url.path,
                parsed_url.params,
                new_query,
                parsed_url.fragment,
            )
        )

        return cleaned_url
