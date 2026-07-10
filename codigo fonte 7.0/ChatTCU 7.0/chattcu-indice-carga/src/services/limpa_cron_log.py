import datetime
import logging
import os

from src.config.logging_config import tracer

logger = logging.getLogger(__name__)

LOG_PATH = "/var/log/cron_ativo.log"
DAYS_TO_KEEP = 90  # 3 meses


def limpa_cron_log(log_path=LOG_PATH, days_to_keep=DAYS_TO_KEEP):
    """
    Limpa o arquivo de log do cron, removendo entradas mais antigas que 'days_to_keep' dias.
    :param log_path: Caminho do arquivo de log do cron.
    :param days_to_keep: Número de dias para manter no log.
    """
    with tracer.start_as_current_span("limpa_cron_log") as span:
        if not os.path.exists(log_path):
            logger.warning(f"Arquivo de log {log_path} não encontrado. Nenhuma limpeza realizada.")
            return

    cutoff = datetime.datetime.now() - datetime.timedelta(days=days_to_keep)
    linhas_novas = []
    with tracer.start_as_current_span("ler_e_filtrar_linhas") as span:
        with open(log_path, "r", encoding="utf-8") as f:
            for linha in f:
                if linha.startswith("["):
                    try:
                        timestamp_str = linha.split("]")[0][1:]
                        timestamp = datetime.datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")
                        if timestamp >= cutoff:
                            linhas_novas.append(linha)
                    except Exception:
                        # Se não conseguir parsear, mantém a linha
                        linhas_novas.append(linha)
                else:
                    linhas_novas.append(linha)
            span.add_event(f"{len(linhas_novas)} linhas mantidas após filtragem.")
    with tracer.start_as_current_span("escrever_linhas_filtradas") as span:
        with open(log_path, "w", encoding="utf-8") as f:
            f.writelines(linhas_novas)
        span.add_event(f"{len(linhas_novas)} linhas escritas no arquivo de log após limpeza.")


if __name__ == "__main__":
    limpa_cron_log()
