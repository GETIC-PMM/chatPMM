from unittest import mock

import src.services.trata_dados as trata_dados


def test_split_text(monkeypatch):
    tracer = mock.MagicMock()
    monkeypatch.setattr(trata_dados, "tracer", tracer)
    logger = mock.Mock()
    monkeypatch.setattr(trata_dados, "logger", logger)
    # Testa split normal
    text = "a " * 2000
    trechos = trata_dados.split_text(text)
    assert isinstance(trechos, list)
    assert all(isinstance(t, str) for t in trechos)
    # Testa texto pequeno
    trechos = trata_dados.split_text("abc")
    assert trechos == ["abc"]


def test_remover_tags_html(monkeypatch):
    tracer = mock.MagicMock()
    monkeypatch.setattr(trata_dados, "tracer", tracer)
    logger = mock.Mock()
    monkeypatch.setattr(trata_dados, "logger", logger)
    html = "<div>abc<b>def</b></div>"
    texto = trata_dados.remover_tags_html(html)
    assert texto == "abcdef"
    # Testa texto sem tags
    texto = trata_dados.remover_tags_html("apenas texto")
    assert texto == "apenas texto"
