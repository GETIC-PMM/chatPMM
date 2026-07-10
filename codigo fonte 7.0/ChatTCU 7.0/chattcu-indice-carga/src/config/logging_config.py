# Garante que a connection string do Application Insights está setada antes de inicializar o logger/telemetria
from src.config.env import get_applicationinsights_connection_string, get_profile

# Tenta obter a connection string (isso também carrega .env.local quando presente)
get_applicationinsights_connection_string()

import logging
import os

from src.services import utils

logging.getLogger("azure").setLevel(logging.WARNING)
logging.basicConfig(
    format="%(asctime)s - %(name)s|L:%(lineno)d - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)

# OpenTelemetry desativado intencionalmente para evitar erros de importação
# Força uso do tracer dummy provido por `src.services.utils.get_tracer()`.
tracer = utils.get_tracer()

# Decide mensagem com base no PROFILE no ambiente no momento do import
if os.environ.get("PROFILE", "production").lower() == "local":
    logger.warning("Ambiente local: telemetria não configurada.")
else:
    # Mantém a mensagem histórica para testes quando não há connection string
    if os.environ.get("APPLICATIONINSIGHTS_CONNECTION_STRING"):
        logger.warning("OpenTelemetry/azure monitor desativado. Usando tracer dummy.")
    else:
        logger.warning("Application Insights connection string não definida. Telemetria não será configurada.")
