import logging
import os
from tempfile import NamedTemporaryFile

from src.conf.env import get_configs

configs = get_configs()
logger = logging.getLogger(__name__)


async def generete_vertexai_credentials_file():
    credential_string = configs.GCP_GEMINI_SECRET.get_secret_value()

    with NamedTemporaryFile(mode="w", suffix=".json", delete=False) as temp_file:
        # converte a string de credenciais em json para a escrita no arquivo
        temp_file.write(credential_string)

        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = temp_file.name

    logger.info(f"Arquivo de credenciais temporário criado: {temp_file.name}")


async def remove_vertexai_credentials_file():
    try:
        os.remove(os.environ["GOOGLE_APPLICATION_CREDENTIALS"])
        logger.info(
            f"Arquivo de credenciais temporário removido: {os.environ['GOOGLE_APPLICATION_CREDENTIALS']}"
        )
    except FileNotFoundError:
        pass
