import asyncio
import logging
import os
import subprocess

from opentelemetry import trace

from src.exceptions import ServiceException

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)


class VideoHandler:
    async def extract_audio(self, video_path, audio_path):
        """Função para extrair áudio do vídeo utilizando FFmpeg"""
        try:
            if not os.path.isfile(video_path):
                logger.error(f"Arquivo de vídeo '{video_path}' não encontrado.")
                return False

            command = [
                "ffmpeg",
                "-i",
                video_path,
                # Sem vídeo
                "-vn",
                # Codec de áudio MP3
                "-acodec",
                "libmp3lame",
                # define o bitrate do áudio
                "-b:a",
                "64k",
                # Taxa de amostragem de 16kHz
                "-ar",
                "16000",
                # Mono
                "-ac",
                "1",
                # opções para reduzir saída verbosa
                "-loglevel",
                "warning",
                "-y",
                audio_path,
            ]

            logger.info(f"Executando comando: {' '.join(command)}")

            process = await asyncio.to_thread(
                subprocess.run, command, stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )

            stdout = process.stdout.decode("utf-8")
            stderr = process.stderr.decode("utf-8")

            logger.info(f"Saída do processo: {stdout}")

            if process.returncode != 0:
                logger.error(f"Erro ao extrair áudio: {stderr}")
                return False
            return True
        except Exception as e:
            logger.exception(f"Ocorreu um erro inesperado ao extrair o áudio: {e}")
            return False
        finally:
            await asyncio.sleep(0)

    async def extract_audio_from_video(self, temp_dir, downloaded_file_name):
        logger.info(f"Extraindo áudio do vídeo {downloaded_file_name}")

        audio_extracted_name = os.path.join(temp_dir, "audio.mp3")

        # separar a trilha de audio do video
        is_extracted = await self.extract_audio(
            video_path=downloaded_file_name,
            audio_path=audio_extracted_name,
        )

        if not is_extracted:
            raise ServiceException("Erro ao extrair áudio do vídeo.")

        logger.info("Áudio extraído com sucesso.")

        return audio_extracted_name
