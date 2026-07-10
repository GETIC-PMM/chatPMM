import importlib
import logging
import os
import sys

import pytest


def reload_logging_config(monkeypatch, profile, conn_str=None):
    monkeypatch.setenv("PROFILE", profile)
    if conn_str is not None:
        monkeypatch.setenv("APPLICATIONINSIGHTS_CONNECTION_STRING", conn_str)
    else:
        monkeypatch.delenv("APPLICATIONINSIGHTS_CONNECTION_STRING", raising=False)
    # Remove do sys.modules para forçar reload
    if "src.config.logging_config" in sys.modules:
        del sys.modules["src.config.logging_config"]
    return importlib.import_module("src.config.logging_config")


def test_logging_config_local(monkeypatch, caplog):
    caplog.set_level(logging.WARNING)
    mod = reload_logging_config(monkeypatch, profile="local")
    assert hasattr(mod, "tracer")
    assert "Ambiente local: telemetria não configurada." in caplog.text


def test_logging_config_prod_com_connection(monkeypatch):
    # Simula produção com connection string
    monkeypatch.setenv("PROFILE", "production")
    monkeypatch.setenv("APPLICATIONINSIGHTS_CONNECTION_STRING", "fake-conn")
    # Mock configure_azure_monitor para não executar de verdade
    import builtins
    import types

    fake_configure = lambda **kwargs: True
    sys.modules["azure.monitor.opentelemetry"] = types.SimpleNamespace(configure_azure_monitor=fake_configure)
    mod = reload_logging_config(monkeypatch, profile="production", conn_str="fake-conn")
    assert hasattr(mod, "tracer")
    # Limpa o mock
    del sys.modules["azure.monitor.opentelemetry"]


def test_logging_config_prod_sem_connection(monkeypatch, caplog):
    caplog.set_level(logging.WARNING)
    mod = reload_logging_config(monkeypatch, profile="production", conn_str=None)
    assert hasattr(mod, "tracer")
    assert "Application Insights connection string não definida. Telemetria não será configurada." in caplog.text
