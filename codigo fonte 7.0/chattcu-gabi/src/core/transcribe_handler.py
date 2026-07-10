import asyncio
import logging
import os
import traceback
from typing import AsyncGenerator

import pydub
from opentelemetry import trace

from src.conf.env import get_configs
from src.core.file_handler import FileHandler
from src.core.model_factory import ModelFactory
from src.infrastructure.env import MINISTROS_TCU, MODELOS
from src.infrastructure.roles import DESENVOLVEDOR
from src.infrastructure.security_tokens import DecodedToken

# from src.service.gabi_service import MODELO_WHISPER
from src.util.gabi_util import format_general_platform_style_captions

configs = get_configs()

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)

MODELO_WHISPER = MODELOS["WHISPER"]


class TranscribeHandler(FileHandler):
    qtd_chunk: int = 0

    async def __get_chunk_files(self, chunks_dir: str) -> AsyncGenerator[str, None]:
        loop = asyncio.get_running_loop()

        # Listar arquivos de forma assíncrona usando `run_in_executor`
        files = await loop.run_in_executor(None, lambda: sorted(os.listdir(chunks_dir)))

        print(f"\n\nChunk Dir: {chunks_dir}\n\n")
        print(f"\n\nArquivos: {files}\n\n")

        self.qtd_chunk = len(files)

        for f in files:
            print(f)
            if f.endswith(".mp3"):
                yield f

        print("\n\n")

    async def __transcribe_chunk(
        self,
        chunk: str,
        token: DecodedToken,
        language: str,
    ):
        whisper = ModelFactory.get_generic_azure_openai_model(
            token=token,
            model=MODELO_WHISPER,
            api_base=configs.AZURE_OPENAI_POC_EASTUS2_ENDPOINT,
            api_key=configs.AZURE_OPENAI_POC_EASTUS2_API_KEY.get_secret_value(),
        )

        with open(chunk, "rb") as buffer:
            transcription = await whisper.audio.transcriptions.create(
                model=MODELO_WHISPER["deployment_name"],
                file=buffer,
                language=language,
                prompt=MINISTROS_TCU,
                response_format="verbose_json",
                timestamp_granularities=["segment"],
                extra_headers={
                    "usuario": token.login,
                    "desenvol": str(DESENVOLVEDOR in token.roles),
                },
            )

        return transcription

    @tracer.start_as_current_span("__transcribe")
    async def __transcribe(
        self, chunks_dir: str, token: DecodedToken, language: str = "pt"
    ):
        """Transcribe the audio chunks to text."""
        logger.info("Inicio do processo de transcrição...")

        chunk_files = self.__get_chunk_files(chunks_dir)

        try:
            transcriptions = []
            total_transcription = ""
            total_transcription_time_stamps = ""
            start_time = 0

            logger.info("Iniciando a transcrição dos trechos de áudio...")

            async for chunk in chunk_files:
                logger.info(f"Processando {chunk}. de {self.qtd_chunk} chunks..")

                chunk = os.path.join(chunks_dir, chunk)

                duration = len(pydub.AudioSegment.from_file(chunk)) / 1000

                # Perform transcription on the chunk
                try:
                    logger.info(
                        f"Transcrevendo {chunk}...Duração: {duration / 60:.2f} minutos."
                    )

                    # loop = asyncio.get_event_loop()

                    transcription = await self.__transcribe_chunk(
                        chunk, token, language
                    )

                    # Print first 100 characters
                    logger.info(
                        f"Transcrição para {chunk}: {transcription.text[:100]}..."
                    )

                    transcriptions.append(transcription.text)

                    time_stamped, text = await format_general_platform_style_captions(
                        transcription, duration, start_time=start_time
                    )

                    total_transcription += text
                    total_transcription_time_stamps += time_stamped
                    start_time += duration
                except Exception as e:
                    logger.info(f"Erro ao transcrever o pedaçõ {chunk}: {e}")
                    traceback.print_exc()
                finally:
                    # Remover os arquivos temporários após o processamento
                    try:
                        # Deleta o arquivo temporário
                        os.remove(chunk)
                        logger.info(f"Arquivo temporário {chunk} removido.")
                    except OSError as e:
                        logger.error(f"Erro ao remover o arquivo {chunk}: {e}")
                    finally:
                        await asyncio.sleep(0)

            return total_transcription_time_stamps, total_transcription
        except Exception as e:
            logger.error(f"Erro ao transcrever os trechos de áudio: {e}")
            return "", ""
        finally:
            await self._remove_chunks(chunks_dir)
            await asyncio.sleep(0)

    async def transcribe_audio(
        self,
        temp_dir,
        audio_extracted_name,
        token,
        language: str,
        downloaded_file_name,
        delete_files: bool = True,
    ):
        logger.info("Transcrevendo os pedaços de áudio...")

        total_transcript_with_time_stamps, total_transcript = await self.__transcribe(
            chunks_dir=self._get_chunk_dir(temp_dir),
            token=token,
            language=language.lower(),
        )

        logger.info("Transcrição dos pedaços de áudio concluída.")

        # nesse ponto já temos o texto transcritos e podemos remover os arquivos temporários
        if delete_files:
            await self._remove_file(downloaded_file_name)

            if audio_extracted_name:
                await self._remove_file(audio_extracted_name)

        return total_transcript_with_time_stamps, total_transcript
