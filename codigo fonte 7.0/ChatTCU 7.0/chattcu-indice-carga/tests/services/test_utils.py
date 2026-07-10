import datetime
import os
import tempfile
import time
import types
from unittest import mock

import pytest

import src.services.utils as utils


def test_info_arquivo(tmp_path):
    file = tmp_path / "file.txt"
    file.write_text("abc")
    info = utils.info_arquivo(str(file))
    assert info["nome"] == "file.txt"
    assert info["tamanho_mb"] >= 0
    assert "data_modificacao" in info
    assert info["caminho"].endswith("file.txt")
    # Testa erro
    info = utils.info_arquivo("/caminho/inexistente.txt")
    assert "erro" in info


def test_info_arquivo_url(monkeypatch):
    class FakeResp:
        def __init__(self):
            self._content = b"abc"

        def raise_for_status(self):
            pass

        def iter_content(self, chunk_size):
            yield self._content

    monkeypatch.setattr(utils.requests, "get", lambda url, stream, timeout: FakeResp())
    monkeypatch.setattr(utils, "info_arquivo", lambda path: {"ok": True, "caminho": path})
    monkeypatch.setattr(os, "remove", lambda path: None)
    info = utils.info_arquivo_url("http://fake")
    assert info["ok"] is True
    assert info["url"] == "http://fake"
    # Testa erro
    monkeypatch.setattr(utils.requests, "get", lambda *a, **k: (_ for _ in ()).throw(Exception("fail")))
    info = utils.info_arquivo_url("http://fail")
    assert "erro" in info


def test_info_arquivo_remoto(monkeypatch):
    class FakeResp:
        headers = {"Content-Length": "1048576", "Last-Modified": "Wed, 04 Jun 2025 12:00:00 GMT"}

        def raise_for_status(self):
            pass

    monkeypatch.setattr(utils.requests, "head", lambda url, allow_redirects, timeout: FakeResp())
    info = utils.info_arquivo_remoto("http://fake")
    assert info["tamanho_mb"] == 1.0
    assert info["data_modificacao"] == "2025-06-04 12:00:00"
    # Testa erro
    monkeypatch.setattr(utils.requests, "head", lambda *a, **k: (_ for _ in ()).throw(Exception("fail")))
    info = utils.info_arquivo_remoto("http://fail")
    assert "erro" in info


def test_write_cron_log(tmp_path, monkeypatch):
    log_path = tmp_path / "cron.log"
    monkeypatch.setattr(os, "makedirs", lambda *a, **k: None)
    result = utils.write_cron_log("msg", str(log_path))
    assert result is True
    # Testa erro
    monkeypatch.setattr("builtins.open", lambda *a, **k: (_ for _ in ()).throw(Exception("fail")))
    result = utils.write_cron_log("msg", str(log_path))
    assert "erro" in result


def test_str_to_datetime():
    dt = utils.str_to_datetime("2025-06-04 12:00:00")
    assert isinstance(dt, datetime.datetime)
    assert utils.str_to_datetime(None) is None
    assert utils.str_to_datetime(dt) is dt
    assert utils.str_to_datetime("invalida") is None


def test_ultima_modificacao_arquivo(monkeypatch):
    tracer = mock.MagicMock()
    monkeypatch.setattr(utils, "get_tracer", lambda: tracer)
    monkeypatch.setattr(utils, "info_arquivo_remoto", lambda url: {"data_modificacao": "2025-06-04 12:00:00"})
    monkeypatch.setattr(utils, "logger", mock.Mock())
    dt = utils.ultima_modificacao_arquivo("http://fake")
    assert isinstance(dt, datetime.datetime)
    # Testa erro
    monkeypatch.setattr(utils, "info_arquivo_remoto", lambda url: (_ for _ in ()).throw(Exception("fail")))
    assert utils.ultima_modificacao_arquivo("http://fail") is None


def test_tempo_execucao(monkeypatch):
    tracer = mock.MagicMock()
    monkeypatch.setattr(utils, "get_tracer", lambda: tracer)
    monkeypatch.setattr(utils, "logger", mock.Mock())
    monkeypatch.setattr(utils, "write_cron_log", lambda *a, **k: None)
    start = time.time() - 2
    utils.tempo_execucao(start, "TEST")


def test_data_br_format():
    # Teste com datetime (assume UTC, converte para Brasília UTC-3)
    dt = datetime.datetime(2025, 6, 4, 12, 0, 0)
    assert utils.data_br_format(dt) == "04/06/2025 09:00:00"

    # Teste com string (assume UTC, converte para Brasília UTC-3)
    assert utils.data_br_format("2025-06-04 12:00:00") == "04/06/2025 09:00:00"

    # Teste com None
    assert utils.data_br_format(None) is None

    # Teste com string inválida
    assert utils.data_br_format("invalida") == "invalida"


def test_get_tracer_fallback(monkeypatch):
    import importlib

    # Força ImportError
    monkeypatch.setitem(__import__("sys").modules, "src.config.logging_config", None)
    importlib.reload(utils)
    tracer = utils.get_tracer()
    span = tracer.start_as_current_span("teste")
    # Testa métodos dummy
    with span:
        span.add_event("ok")
        span.record_exception(Exception("fail"))
    assert hasattr(tracer, "start_as_current_span")
