import asyncio
import glob
import json
import logging
import os
import tempfile
from tempfile import TemporaryDirectory
from typing import Tuple

import aiofiles
import yt_dlp
from opentelemetry import trace

from src.core.file_handler import FileHandler
from src.domain.schemas import ItemSistema
from src.infrastructure.azure_blob.azure_blob import AzureBlob
from src.infrastructure.cosmos.mongo import Mongo
from src.infrastructure.env import CONTAINER_NAME
from src.util.gabi_util import format_youtube_style_captions

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)


class YTHandler(FileHandler):
    def __init__(self):
        super().__init__()
        self.cookie_file = os.getenv("YT_COOKIE_FILE", "cookies.txt")

    async def get_subtitle_content(self, link: str, language="pt") -> dict:
        def _extract():
            try:

                logger.info(f"[DOWNLOAD_SUBTITLES] - {link} - {language}")
                with tempfile.TemporaryDirectory() as tmp:
                    ydl_opts = {
                        "skip_download": True,
                        "writeautomaticsub": True,
                        "subtitleslangs": [language],
                        "subtitlesformat": "json3",
                        "outtmpl": os.path.join(tmp, "%(id)s.%(ext)s"),
                        "quiet": True,
                        "remote_components": ["ejs:npm"],
                        "noplaylist": True,
                        "extractor_args": {
                            "youtube": {
                                "player_client": ["android", "web"],
                            }
                        },
                        "sleep_requests": 1,
                        "sleep_interval": 2,
                        "max_sleep_interval": 5,
                    }

                    if os.path.exists(self.cookie_file):
                        ydl_opts["cookiefile"] = self.cookie_file

                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        ydl.extract_info(link, download=True)

                    files = glob.glob(os.path.join(tmp, "*.json3"))
                    if not files:
                        raise RuntimeError("Legenda automática não encontrada")

                    with open(files[0], "r", encoding="utf-8") as f:
                        return json.load(f)
            except Exception as e:
                logger.error(f"Erro ao extrair legendas: {e}")
                return None

        return await asyncio.to_thread(_extract)

    async def get_transcriptions(self, subtitle_json: str) -> Tuple[str, str]:

        total_transcript_with_time_stamps, total_transcript = (
            await format_youtube_style_captions(subtitle_json)
        )
        return total_transcript_with_time_stamps, total_transcript

    # ------------------------------------------------------------------
    # VIDEO DOWNLOAD
    # ------------------------------------------------------------------
    def __download_video(self, url: str, temp_dir):
        outtmpl = os.path.join(temp_dir, "%(id)s.%(ext)s")
        logger.info(f"[DOWNLOAD_VIDEO] - {url}")
        ydl_opts = {
            "format": "(bestvideo[height<=1080]+bestaudio)/best[height<=1080]",
            "outtmpl": outtmpl,
            "quiet": False,
            "remote_components": ["ejs:npm"],
        }

        if os.path.exists(self.cookie_file):
            ydl_opts["cookiefile"] = self.cookie_file

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)

        return info

    async def download_video(
        self, url: str, usr, mongo_id, mongoRegistry: ItemSistema
    ) -> str:
        print(f"URL: {url}")
        print(f"USR: {usr}")
        print(f"MONGO_ID: {mongo_id}")

        azb = AzureBlob()

        with TemporaryDirectory() as temp_dir:
            info = await asyncio.to_thread(self.__download_video, url, temp_dir)

            # EXTENSÃO DINÂMICA (corrige erro quando merge gera .webm)
            ext = info.get("ext", "mp4")
            file_path = os.path.join(temp_dir, f"{info['id']}.{ext}")

            video_id = info.get("id")
            print(f"ID do vídeo: {video_id}")

            formato_baixado = (
                info.get("requested_formats", [info])
                if "requested_formats" in info
                else [info]
            )

            tamanho = 0
            for formato in formato_baixado:
                tamanho_ = formato.get("filesize") or formato.get("filesize_approx")
                if tamanho_:
                    tamanho += tamanho_
                    print(
                        f"Tamanho do arquivo para o formato {formato.get('format_id')}: {tamanho_} bytes"
                    )

            logger.info(f"Download do vídeo concluído na pasta {file_path}")

            nome_blob, nome_arquivo = self.gerar_nomes_arquivo(mongoRegistry, ext)
            print(f"Nome Blob: {nome_blob}")
            print(f"Nome Arquivo: {nome_arquivo}")

            async with aiofiles.open(file_path, "rb") as data:
                await azb.upload_blob(
                    container_name=CONTAINER_NAME,
                    filename=nome_blob,
                    data=data,
                )
            print(
                f'Upload concluído com sucesso com nome blob "{mongoRegistry.nome_blob}"!'
            )
            # Atualização ItemSistema pós processamento Gabi
            await Mongo.atualizar_nome_blob(
                object_id=mongo_id,
                usr=usr,
                nome_blob=nome_blob,
                tipo_midia=f"video/{ext}",
                nome_arquivo=nome_arquivo,
                tamanho=tamanho,
            )
            return file_path

    # ------------------------------------------------------------------
    # AUDIO DOWNLOAD
    # ------------------------------------------------------------------
    async def download_audio(self, url: str, temp_dir) -> str:
        def __download_audio(url: str, temp_dir: str) -> str:
            outtmpl = os.path.join(temp_dir, "%(id)s.%(ext)s")
            logger.info(f"[DOWNLOAD_AUDIO] - {url}")
            ydl_opts = {
                "format": "bestaudio/best",
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "0",
                    }
                ],
                "nocheckcertificate": True,
                "rm-cache-dir": True,
                "outtmpl": outtmpl,
                "remote_components": ["ejs:npm"],
            }

            if os.path.exists(self.cookie_file):
                ydl_opts["cookiefile"] = self.cookie_file

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                file_path = os.path.join(temp_dir, f"{info['id']}.mp3")
                logger.info(f"Download do áudio concluído na pasta {file_path}.")
                return file_path

        return await asyncio.to_thread(__download_audio, url, temp_dir)

    @staticmethod
    def gerar_nomes_arquivo(
        mongoRegistry: ItemSistema, extensao: str
    ) -> Tuple[str, str]:
        """
        Gera o nome_blob e nome_arquivo com a extensão correta.
        """
        nome_blob = mongoRegistry.nome_blob.split(".")[0] + f".{extensao}"

        nome_arquivo_original = mongoRegistry.nome
        nome_arquivo_base = nome_arquivo_original.rsplit(".", 1)[0]
        nome_arquivo = f"{nome_arquivo_base}.{extensao}"

        return nome_blob, nome_arquivo
