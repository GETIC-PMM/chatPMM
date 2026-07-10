import sys
import types
from unittest import mock

import pandas as pd
import pytest

# Mock para src.core.indice e seus componentes, evitando erro de importação
mock_indice = types.ModuleType("src.core.indice")
mock_indice.CsvConfig = mock.MagicMock()
mock_indice.cria_indice_generico = mock.MagicMock()
mock_indice.inicializar_script = mock.MagicMock()
mock_indice.read_csv_generic = mock.MagicMock(return_value=[])
mock_indice.criar_indice_com_configuracao_comum = mock.MagicMock()
mock_indice.criar_search_client_comum = mock.MagicMock()
mock_indice.processar_lote_documentos_comum = mock.MagicMock()
sys.modules["src.core.indice"] = mock_indice

import src.scripts.normas_indice_completo as script


@pytest.fixture
def mock_ambiente():
    ambiente = mock.MagicMock()
    ambiente.url_normas = "fake.csv"
    ambiente.searchservice = "svc"
    ambiente.test_mode = False
    return ambiente


@pytest.fixture
def mock_search_credential():
    return mock.MagicMock()


@pytest.fixture
def mock_index_client():
    return mock.MagicMock()


def test_recupera_dados_normas(monkeypatch):
    df = pd.DataFrame({"A": [1, 2], "B": [3, 4], "UNIDADEBASICAAUTORA": ["[SEGECEX]", "[TCU]"]})
    monkeypatch.setattr(pd, "read_csv", lambda *args, **kwargs: df if kwargs.get("nrows", None) == 0 else iter([df]))
    with mock.patch("src.scripts.normas_indice_completo.read_csv_generic", return_value=[df]):
        chunks = list(script.recupera_dados_normas("fake.csv", chunksize=2))
        assert len(chunks) == 1
        assert isinstance(chunks[0], pd.DataFrame)
        # Verifica se os dados foram filtrados corretamente
        assert all(chunks[0]["UNIDADEBASICAAUTORA"].isin(["[SEGECEX]", "[TCU]"]))


def test_indexa_normas_main(monkeypatch):
    df = pd.DataFrame({"A": range(5)})
    monkeypatch.setattr(
        script.data_processing_normas, "prepara_dados", lambda df, i, f, t: (df.iloc[i:f].to_dict("records"), t + (f - i))
    )
    monkeypatch.setattr(script.index_normas, "popula_indice_normas", lambda *a, **kw: None)
    trechos = script.indexa_normas_main(df, "svc", "cred")
    assert trechos == len(df)


def test_indexa_normas_main_lote_incompleto(monkeypatch):
    df = pd.DataFrame({"A": range(3)})
    monkeypatch.setattr(
        script.data_processing_normas, "prepara_dados", lambda df, i, f, t: (df.iloc[i:f].to_dict("records"), t + (f - i))
    )
    monkeypatch.setattr(script.index_normas, "popula_indice_normas", lambda *a, **kw: None)
    trechos = script.indexa_normas_main(df, "svc", "cred")
    assert trechos == len(df)


def test_cria_indice_main_normas(monkeypatch, mock_ambiente, mock_search_credential, mock_index_client):
    called = {}

    def fake_cria_indice_generico(**kwargs):
        called["ok"] = True
        return "feito"

    monkeypatch.setattr(script, "cria_indice_generico", fake_cria_indice_generico)
    result = script.cria_indice_main_normas(mock_ambiente, mock_search_credential, mock_index_client)
    assert called.get("ok")
    assert result == "feito"


def test_main(monkeypatch):
    ambiente = mock.MagicMock()
    ambiente.url_normas = "fake.csv"
    ambiente.searchservice = "svc"
    ambiente.test_mode = False

    span = mock.MagicMock()
    span.__enter__ = mock.MagicMock(return_value=span)
    span.__exit__ = mock.MagicMock(return_value=None)

    chattcu_object_id = "objeto_id_falso"
    chattcu_client_secret = "segredo_falso"
    chattcu_base_url = "https://base-falsa.exemplo"

    search_credential = "cred"
    index_client = "index_client"
    start_time = 12345

    monkeypatch.setattr(
        script,
        "inicializar_script",
        lambda logger_name, span_name: (
            chattcu_object_id,
            chattcu_client_secret,
            chattcu_base_url,
            ambiente,
            search_credential,
            index_client,
            span,
            start_time,
        ),
    )
    monkeypatch.setattr(script.utils, "ultima_modificacao_arquivo", lambda x: "2024-01-01")
    monkeypatch.setattr(script, "cria_indice_main_normas", lambda a, b, c: None)
    monkeypatch.setattr(script.cosmos_service, "acao_atualiza_cosmos", lambda **kwargs: None)
    monkeypatch.setattr(script.utils, "tempo_execucao", lambda x, y: None)

    script.main()


def test_cria_vetores_main(monkeypatch):
    tracer_mock = mock.MagicMock()
    logger_mock = mock.Mock()
    monkeypatch.setattr(script, "tracer", tracer_mock)
    monkeypatch.setattr(script, "logger", logger_mock)
    monkeypatch.setattr(script.vectorization_normas, "create_sections_vector", lambda *a, **kw: ["sec"])
    monkeypatch.setattr(script.index_normas, "popula_indice_vector", lambda *a, **kw: None)
    # searchservice e search_credential podem ser qualquer valor mock
    script.cria_vetores_main("svc", "cred")
