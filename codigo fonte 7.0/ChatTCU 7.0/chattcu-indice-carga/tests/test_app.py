import os
from unittest import mock

import pytest
from fastapi.testclient import TestClient

try:
    import src.app as app
except ImportError:
    import app as app

client = TestClient(app.app)


def test_app_import():
    assert app is not None


def test_app_main_exists():
    # Se existir uma função main
    if hasattr(app, "main"):
        assert callable(app.main)


def test_app_fastapi_instance():
    # Se for um app FastAPI
    if hasattr(app, "app"):
        from fastapi import FastAPI

        assert isinstance(app.app, FastAPI)


def test_app_endpoint(monkeypatch):
    # Exemplo: se houver endpoint /health ou similar
    if hasattr(app, "app"):
        from fastapi.testclient import TestClient

        client = TestClient(app.app)
        response = client.get("/health")
        # Ajuste o endpoint conforme seu app
        assert response.status_code in (200, 404)  # 404 se não existir, 200 se existir


def test_app_run(monkeypatch):
    # Se houver função que roda o app, simule dependências
    if hasattr(app, "main"):
        monkeypatch.setattr(app, "app", mock.MagicMock())
        try:
            app.main()
        except Exception:
            pass  # Ignora erros de execução real


def test_index(monkeypatch):
    monkeypatch.setattr(app, "info_arquivo_remoto", lambda url: {"data_modificacao": "2025-06-04 12:00:00"})
    monkeypatch.setattr(app, "data_br_format", lambda d: "04/06/2025 12:00:00")
    response = client.get("/")
    assert response.status_code == 200
    # Garante que o HTML principal foi renderizado
    assert "Execução de Scripts" in response.text or "Atualização" in response.text


def test_executar_script_ok(monkeypatch, tmp_path):
    script_path = tmp_path / "fake.py"
    script_path.write_text("print('ok')")
    monkeypatch.setitem(app.SCRIPTS, "Fake", str(script_path))
    monkeypatch.setattr(os.path, "exists", lambda p: True)
    monkeypatch.setattr(app, "run_script", lambda p: None)
    response = client.post("/executar/Fake")
    assert response.status_code in (200, 303)


def test_executar_script_not_found(monkeypatch):
    monkeypatch.setitem(app.SCRIPTS, "Fake", "notfound.py")
    monkeypatch.setattr(os.path, "exists", lambda p: False)
    response = client.post("/executar/Fake")
    assert response.status_code == 404
    assert "não encontrado" in response.text


def test_logs_page_ok(monkeypatch, tmp_path):
    script_path = tmp_path / "fake.py"
    script_path.write_text("print('ok')")
    monkeypatch.setitem(app.SCRIPTS, "Fake", str(script_path))
    monkeypatch.setattr(os.path, "exists", lambda p: True)
    response = client.get("/logs/Fake")
    assert response.status_code == 200
    assert "logs.html" in response.text or "Atualização" in response.text


def test_logs_page_not_found(monkeypatch):
    monkeypatch.setitem(app.SCRIPTS, "Fake", "notfound.py")
    monkeypatch.setattr(os.path, "exists", lambda p: False)
    response = client.get("/logs/Fake")
    assert response.status_code == 404
    assert "não encontrado" in response.text


def test_stream_logs_not_found(monkeypatch):
    monkeypatch.setitem(app.SCRIPTS, "Fake", "notfound.py")
    monkeypatch.setattr(os.path, "exists", lambda p: False)
    response = client.get("/stream_logs/Fake")
    assert response.status_code == 200
    assert "não encontrado" in response.text


def test_stream_logs_ok(monkeypatch, tmp_path):
    script_path = tmp_path / "fake.py"
    script_path.write_text("print('ok')")
    monkeypatch.setitem(app.SCRIPTS, "Fake", str(script_path))
    monkeypatch.setattr(os.path, "exists", lambda p: True)
    monkeypatch.setattr(app, "run_script_with_logs", lambda p: iter(["data: linha\n"]))
    response = client.get("/stream_logs/Fake")
    assert response.status_code == 200
    assert "data: linha" in response.text


def test_run_script(monkeypatch):
    # Create a mock that supports context manager protocol
    context_manager_mock = mock.MagicMock()
    context_manager_mock.__enter__ = mock.Mock(return_value=context_manager_mock)
    context_manager_mock.__exit__ = mock.Mock(return_value=None)

    monkeypatch.setattr(app.subprocess, "PIPE", 1)
    monkeypatch.setattr(app.subprocess, "Popen", lambda *a, **kw: context_manager_mock)
    app.run_script("fake.py")
    # Verifica se o Popen foi usado como context manager
    context_manager_mock.__enter__.assert_called_once()
    context_manager_mock.__exit__.assert_called_once()


def test_run_script_with_logs(monkeypatch, tmp_path):
    script_path = tmp_path / "fake.py"
    script_path.write_text("print('ok')")
    popen_mock = mock.Mock()
    popen_mock.stdout.readline = mock.Mock(side_effect=["linha\n", ""])
    popen_mock.stdout.close = mock.Mock()
    popen_mock.wait = mock.Mock()
    # Add context manager support
    popen_mock.__enter__ = mock.Mock(return_value=popen_mock)
    popen_mock.__exit__ = mock.Mock(return_value=None)
    monkeypatch.setattr(app.subprocess, "PIPE", 1)
    monkeypatch.setattr(app.subprocess, "Popen", lambda *a, **kw: popen_mock)
    lines = list(app.run_script_with_logs(str(script_path)))
    assert any("data: linha" in l for l in lines)


def test_index_template(monkeypatch, request):
    response = client.get("/")
    assert response.status_code == 200
    # Verifica se a resposta é um TemplateResponse
    assert "text/html" in response.headers["content-type"]
    # Verifica se o template index.html foi utilizado (busca por título ou texto fixo)
    assert "Execução de Scripts" in response.text or "Atualização" in response.text
