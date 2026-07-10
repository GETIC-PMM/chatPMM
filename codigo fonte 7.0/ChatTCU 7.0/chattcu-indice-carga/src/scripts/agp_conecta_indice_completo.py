import logging
import os

from src.config import env
from src.core.agp import agp
from src.core.indice import inicializar_script
from src.services import utils

logger = logging.getLogger(__name__)

LOGGER_NAME = "APG_CONECTA"
INDEX_SEARCH_NAME = "apg_conecta"
VALUE_COSMOS_NAME = "apg_conecta"


def main():
    chattcu_object_id, chattcu_client_secret, chattcu_base_url, _, _, _, span, start_time = inicializar_script(
        LOGGER_NAME, "main_agp"
    )
    logger.info(f"Base URL: {chattcu_base_url}")
    with span:
        token = agp.autenticar(chattcu_object_id, chattcu_client_secret)

        diretorio_script = os.path.dirname(os.path.abspath(__file__))
        caminho_arquivo = os.path.join(diretorio_script, "../../dados/agp_conecta.pdf")
        caminho_arquivo = os.path.abspath(caminho_arquivo)

        if not os.path.exists(caminho_arquivo):
            raise FileNotFoundError(f"Arquivo não encontrado: {caminho_arquivo}")

        arquivos = [caminho_arquivo]
        resultado = agp.upload_file(
            chattcu_base_url,
            arquivos,
            "AGP_CONECTA",
            token,
            tempo_leitura_segundos=env.REQUEST_TEMPO_LEITURA_PADRAO_SEGUNDOS,
        )
        logger.info(resultado)

        span.add_event(f"[{LOGGER_NAME}] Ação de atualização no Cosmos DB concluída")

        utils.tempo_execucao(start_time, LOGGER_NAME)


if __name__ == "__main__":
    main()
