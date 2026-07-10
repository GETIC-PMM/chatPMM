import asyncio
import logging
import os

from opentelemetry import trace

from src.core.file_handler import FileHandler
from src.decorator.timer import timer
from src.exceptions import ServiceException

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)

CHUNK_AUDIO_SIZE = 20 * 60


class AudioHandler(FileHandler):
    @timer(logger=logger)
    async def _create_audio_chunks(self, audio_path, output_dir):
        try:
            if not os.path.isfile(audio_path):
                logger.error(f"Arquivo de áudio '{audio_path}' não encontrado.")
                return False

            os.makedirs(output_dir, exist_ok=True)

            command = [
                "ffmpeg",
                # sobrescrever
                "-y",
                # entrada de áudio
                "-i",
                audio_path,
                "-f",
                "segment",
                "-segment_time",
                str(CHUNK_AUDIO_SIZE),
                # copiar e não re-encodar
                "-acodec",
                "copy",
                # opções para reduzir saída verbosa
                "-loglevel",
                "warning",
                # Progresso para stdout
                "-progress",
                "pipe:1",
                os.path.join(output_dir, "chunk_%03d.mp3"),
            ]

            logger.info(f"Executando comando: {' '.join(command)}")

            # Usar create_subprocess_exec para melhor integração com asyncio
            process = await asyncio.create_subprocess_exec(
                *command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                limit=1024 * 1024,  # Limite de buffer de 1MB
            )

            # Função para consumir stdout de forma assíncrona
            async def read_stdout():
                output_lines = []
                while True:
                    try:
                        line = await process.stdout.readline()
                        if not line:
                            break
                        line_str = line.decode("utf-8").strip()
                        if line_str:
                            output_lines.append(line_str)
                            # Log do progresso se necessário
                            if "progress=" in line_str:
                                logger.debug(f"FFmpeg progress: {line_str}")
                    except Exception as e:
                        logger.warning(f"Erro ao ler stdout: {e}")
                        break
                return output_lines

            # Aguardar o processo com timeout e leitura assíncrona
            try:
                # Executar leitura de stdout e espera do processo em paralelo
                stdout_task = asyncio.create_task(read_stdout())

                # Aguardar o processo terminar
                # 30 minutos
                await asyncio.wait_for(process.wait(), timeout=1800)

                # Cancelar a task de leitura se ainda estiver rodando
                if not stdout_task.done():
                    stdout_task.cancel()
                    try:
                        await stdout_task
                    except asyncio.CancelledError:
                        pass
                else:
                    stdout_lines = await stdout_task
                    logger.info(f"Saída do processo: {stdout_lines[-10:]}")

                if process.returncode != 0:
                    logger.error(f"FFmpeg falhou com código: {process.returncode}")
                    return False

            except asyncio.TimeoutError:
                logger.error("Timeout ao executar o comando FFmpeg")
                try:
                    # Tentar terminar graciosamente primeiro
                    process.terminate()
                    await asyncio.wait_for(process.wait(), timeout=5)
                except asyncio.TimeoutError:
                    logger.warning("Processo não terminou graciosamente, forçando kill")
                    process.kill()
                    await process.wait()
                return False

            return True
        except asyncio.TimeoutError:
            logger.error("Timeout ao executar FFmpeg")
            return False
        except FileNotFoundError as e:
            logger.error(f"FFmpeg não encontrado. Verifique se está instalado: {e}")
            return False
        except Exception as e:
            logger.exception(f"Ocorreu um erro inesperado ao dividir o áudio: {e}")
            return False
        finally:
            await asyncio.sleep(0)

    async def split_audio_into_chunks(
        self, temp_dir, downloaded_file_name, audio_extracted_name
    ):
        logger.info("Dividindo o áudio em pedaços...")

        chunks_dir = self._get_chunk_dir(temp_dir)

        is_splitted = await self._create_audio_chunks(
            audio_path=(
                audio_extracted_name if audio_extracted_name else downloaded_file_name
            ),
            output_dir=chunks_dir,
        )

        if not is_splitted:
            logger.info("Falha ao baixar e processar o áudio.")

            raise ServiceException("Nenhum conteúdo de áudio encontrado.")

        logger.info("Todos os pedaços criados com sucesso.")
