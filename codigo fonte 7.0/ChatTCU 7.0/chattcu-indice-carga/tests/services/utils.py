import datetime
import logging
import os
import tempfile
import time
from email.utils import parsedate_to_datetime

import requests

logger = logging.getLogger(__name__)


# Dummy tracer para evitar importação circular
def get_tracer():
    try:
        from src.config.logging_config import tracer

        return tracer
    except ImportError:
        # Fallback: cria um dummy tracer local
        class DummySpan:
            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_val, exc_tb):
                pass

            def add_event(self, *args, **kwargs):
                pass

            def record_exception(self, *args, **kwargs):
                pass

        class DummyTracer:
            def start_as_current_span(self, *args, **kwargs):
                return DummySpan()

        return DummyTracer()


def info_arquivo(filepath):
    """
    Retorna informações úteis sobre o arquivo: tamanho, data de modificação e nome.
    """
    try:
        stat = os.stat(filepath)
        tamanho_mb = stat.st_size / (1024 * 1024)
        data_mod = datetime.datetime.fromtimestamp(stat.st_mtime)
        info = {
            "nome": os.path.basename(filepath),
            "tamanho_mb": round(tamanho_mb, 2),
            "data_modificacao": data_mod.strftime("%Y-%m-%d %H:%M:%S"),
            "caminho": os.path.abspath(filepath),
        }
        return info
    except Exception as e:
        return {"erro": str(e), "caminho": filepath}


def info_arquivo_url(url):
    """
    Baixa o arquivo da URL para um arquivo temporário e retorna informações úteis.
    """
    try:
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            response = requests.get(url, stream=True)
            response.raise_for_status()
            for chunk in response.iter_content(chunk_size=8192):
                tmp.write(chunk)
            tmp_path = tmp.name
        info = info_arquivo(tmp_path)
        info["url"] = url
        # Opcional: remova o arquivo temporário após obter as infos
        os.remove(tmp_path)
        return info
    except Exception as e:
        return {"erro": str(e), "url": url}


def info_arquivo_remoto(url):
    """
    Obtém informações do arquivo remoto via HTTP HEAD: tamanho e data de modificação.
    """
    try:
        resp = requests.head(url, allow_redirects=True)
        resp.raise_for_status()
        tamanho = resp.headers.get("Content-Length")
        data_mod = resp.headers.get("Last-Modified")
        info = {
            "url": url,
            "tamanho_mb": round(int(tamanho) / (1024 * 1024), 2) if tamanho else None,
            "data_modificacao": (parsedate_to_datetime(data_mod).strftime("%Y-%m-%d %H:%M:%S") if data_mod else None),
        }
        return info
    except Exception as e:
        return {"erro": str(e), "url": url}


def write_cron_log(msg, log_path="/var/log/cron_ativo.log"):
    """
    Escreve uma mensagem no arquivo de log do cron. Cria o arquivo se não existir.
    """
    try:
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as f:
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            f.write(f"[{timestamp}] {msg}\n")
        return True
    except Exception as e:
        return {"erro": str(e), "log_path": log_path}


# Use esta função para converter qualquer string de data para datetime
def str_to_datetime(data_str):
    """
    Converte uma string 'YYYY-MM-DD HH:MM:SS' para datetime.datetime.
    Retorna None se não for possível converter.
    """
    if not data_str:
        return None
    if isinstance(data_str, datetime.datetime):
        return data_str
    try:
        return datetime.datetime.strptime(data_str, "%Y-%m-%d %H:%M:%S")
    except Exception:
        return None


def ultima_modificacao_arquivo(url):
    """
    Obtém a data da última modificação do arquivo remoto via HTTP HEAD.
    Retorna um objeto datetime ou None se não for possível obter.
    """
    with get_tracer().start_as_current_span("ultima_modificacao_arquivo") as span:
        try:
            info = info_arquivo_remoto(url)
            logger.info(f"Informações do arquivo baixado: {info}")
            data_ultima_modificacao = str_to_datetime(info["data_modificacao"])
            logger.info(f"Data da última modificação do arquivo: {data_ultima_modificacao}")
            span.add_event(f"Data da última modificação do arquivo: {data_ultima_modificacao}")
            return data_ultima_modificacao
        except Exception as e:
            return None


def tempo_execucao(start_time, logger_name):
    """
    Calcula o tempo total de execução do script e registra no log.
    """
    with get_tracer().start_as_current_span("tempo_execucao") as span:
        end_time = time.time()
        elapsed = end_time - start_time
        logger.info(f"[{logger_name}] Tempo total de execução do script: {elapsed:.2f} segundos.")
        write_cron_log(f"[{logger_name}] script: {elapsed:.2f} segundos.")
        span.add_event(f"[{logger_name}] Tempo total de execução do script: {elapsed:.2f} segundos.")
        logger.info(f"[{logger_name}] Rodou o script completo.")
        write_cron_log(f"[{logger_name}] Rodou o script completo")


def data_br_format(data_str):
    """
    Converte 'YYYY-MM-DD HH:MM:SS' ou datetime para 'dd/MM/yyyy HH:mm:ss'.
    Retorna string formatada ou None.
    """
    if not data_str:
        return None
    import datetime

    if isinstance(data_str, datetime.datetime):
        return data_str.strftime("%d/%m/%Y %H:%M:%S")
    try:
        dt = datetime.datetime.strptime(data_str, "%Y-%m-%d %H:%M:%S")
        return dt.strftime("%d/%m/%Y %H:%M:%S")
    except Exception:
        return str(data_str)
