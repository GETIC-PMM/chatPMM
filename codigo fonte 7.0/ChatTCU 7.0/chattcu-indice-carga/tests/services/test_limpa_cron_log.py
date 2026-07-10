import datetime
import os
import tempfile
from unittest import mock

import src.services.limpa_cron_log as limpa


def test_limpa_cron_log_remove_old(monkeypatch):
    tracer = mock.MagicMock()
    monkeypatch.setattr(limpa, "tracer", tracer)
    logger = mock.Mock()
    monkeypatch.setattr(limpa, "logger", logger)
    # Cria log com linhas antigas e recentes
    with tempfile.NamedTemporaryFile(delete=False, mode="w+", encoding="utf-8") as f:
        old = (datetime.datetime.now() - datetime.timedelta(days=100)).strftime("[%Y-%m-%d %H:%M:%S]")
        new = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime("[%Y-%m-%d %H:%M:%S]")
        f.write(f"{old} linha antiga\n")
        f.write(f"{new} linha nova\n")
        f.write("sem data\n")
        log_path = f.name
    limpa.limpa_cron_log(log_path, days_to_keep=90)
    with open(log_path, encoding="utf-8") as f:
        linhas = f.readlines()
    assert any("linha nova" in l for l in linhas)
    assert any("sem data" in l for l in linhas)
    assert not any("linha antiga" in l for l in linhas)
    os.remove(log_path)


def test_limpa_cron_log_file_not_exists(monkeypatch):
    tracer = mock.MagicMock()
    monkeypatch.setattr(limpa, "tracer", tracer)
    logger = mock.Mock()
    monkeypatch.setattr(limpa, "logger", logger)
    fake_path = "/tmp/nao_existe.log"
    limpa.limpa_cron_log(fake_path, days_to_keep=90)
    logger.warning.assert_called()


def test_limpa_cron_log_parse_error(monkeypatch):
    tracer = mock.MagicMock()
    monkeypatch.setattr(limpa, "tracer", tracer)
    logger = mock.Mock()
    monkeypatch.setattr(limpa, "logger", logger)
    with tempfile.NamedTemporaryFile(delete=False, mode="w+", encoding="utf-8") as f:
        f.write("[data invalida] erro\n")
        log_path = f.name
    limpa.limpa_cron_log(log_path, days_to_keep=90)
    with open(log_path, encoding="utf-8") as f:
        linhas = f.readlines()
    assert any("data invalida" in l for l in linhas)
    os.remove(log_path)
