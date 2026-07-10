import sys
import types
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

# Mock para src.core.indice e seus componentes, evitando erro de importação
mock_indice = types.ModuleType("src.core.indice")
mock_indice.CsvConfig = MagicMock()
mock_indice.cria_indice_generico = MagicMock()
mock_indice.inicializar_script = MagicMock()
mock_indice.read_csv_generic = MagicMock(return_value=[])
mock_indice.criar_indice_com_configuracao_comum = MagicMock()
mock_indice.criar_search_client_comum = MagicMock()
mock_indice.processar_lote_documentos_comum = MagicMock()
sys.modules["src.core.indice"] = mock_indice

import src.scripts.jurisprudencia_indice_completo as jurisprudencia_script


@pytest.fixture
def mock_ambiente():
    ambiente = MagicMock()
    ambiente.url_jurisprudencia = "fake_url.csv"
    ambiente.searchservice = "fake_searchservice"
    ambiente.test_mode = False
    return ambiente


@pytest.fixture
def mock_search_credential():
    return MagicMock()


@pytest.fixture
def mock_index_client():
    return MagicMock()


def test_recupera_dados_jurisprudencia(monkeypatch):
    # Simula um CSV com pandas
    df = pd.DataFrame({"col1": ["a", "b"], "col2": ["c", "d"]})
    monkeypatch.setattr(pd, "read_csv", lambda *args, **kwargs: df if kwargs.get("nrows", None) == 0 else iter([df]))
    # Simula o read_csv_generic para retornar um único chunk
    with patch("src.scripts.jurisprudencia_indice_completo.read_csv_generic", return_value=[df]):
        chunks = list(jurisprudencia_script.recupera_dados_jurisprudencia("fake_url.csv", chunksize=2))
        assert len(chunks) == 1
        assert isinstance(chunks[0], pd.DataFrame)


def test_indexa_jurisprudencia_main(monkeypatch):
    df = pd.DataFrame({"col1": ["a", "b", "c", "d"]})
    # Mocka prepara_dados para retornar dados e contador de trechos
    monkeypatch.setattr(
        jurisprudencia_script.data_processing_juris, "prepara_dados", lambda df, i, f, t: (df.iloc[i:f], t + (f - i))
    )
    # Mocka popula_indice_jurisprudencia para não fazer nada
    monkeypatch.setattr(jurisprudencia_script.index_juris, "popula_indice_jurisprudencia", lambda *a, **kw: None)
    trechos = jurisprudencia_script.indexa_jurisprudencia_main(df, "searchservice", "credential")
    assert trechos == len(df)


def test_indexa_jurisprudencia_main_lote_incompleto(monkeypatch):
    df = pd.DataFrame({"col1": ["a", "b", "c"]})
    monkeypatch.setattr(
        jurisprudencia_script.data_processing_juris, "prepara_dados", lambda df, i, f, t: (df.iloc[i:f], t + (f - i))
    )
    monkeypatch.setattr(jurisprudencia_script.index_juris, "popula_indice_jurisprudencia", lambda *a, **kw: None)
    trechos = jurisprudencia_script.indexa_jurisprudencia_main(df, "searchservice", "credential")
    assert trechos == len(df)


def test_cria_indice_main_jurisprudencia(monkeypatch, mock_ambiente, mock_search_credential, mock_index_client):
    # Mocka cria_indice_generico para verificar chamada
    called = {}

    def fake_cria_indice_generico(**kwargs):
        called["ok"] = True
        return "feito"

    monkeypatch.setattr(jurisprudencia_script, "cria_indice_generico", fake_cria_indice_generico)
    result = jurisprudencia_script.cria_indice_main_jurisprudencia(mock_ambiente, mock_search_credential, mock_index_client)
    assert called.get("ok")
    assert result == "feito"




def test_main(monkeypatch):
    ambiente = MagicMock()
    ambiente.url_jurisprudencia = "fake_url.csv"
    ambiente.searchservice = "fake_searchservice"
    ambiente.test_mode = False

    span = MagicMock()
    span.__enter__ = MagicMock(return_value=span)
    span.__exit__ = MagicMock(return_value=None)

    chattcu_object_id = "objeto_id_falso"
    chattcu_client_secret = "segredo_falso"
    chattcu_base_url = "https://base-falsa.exemplo"
    search_credential = MagicMock()
    index_client = MagicMock()
    tempo_inicio = 12345.0

    def inicializar_script_falso(logger_name, span_name):
        return (
            chattcu_object_id,
            chattcu_client_secret,
            chattcu_base_url,
            ambiente,
            search_credential,
            index_client,
            span,
            tempo_inicio,
        )

    monkeypatch.setattr(jurisprudencia_script, "inicializar_script", inicializar_script_falso)
    monkeypatch.setattr(jurisprudencia_script.utils, "ultima_modificacao_arquivo", lambda _: "2024-01-01")
    monkeypatch.setattr(jurisprudencia_script, "cria_indice_main_jurisprudencia", lambda *_: None)
    monkeypatch.setattr(jurisprudencia_script.cosmos_service, "acao_atualiza_cosmos", lambda **__: None)
    monkeypatch.setattr(jurisprudencia_script.utils, "tempo_execucao", lambda *_: None)

    jurisprudencia_script.main()
