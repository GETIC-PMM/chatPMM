from unittest import mock

import pandas as pd
import pytest

import src.core.jurisprudencia.data_processing_jurisprudencia as dpj


def make_fake_jurisprudencia():
    # Cria um DataFrame fake com as colunas esperadas
    data = [
        {
            "KEY": "juris/2024/0001",
            "NUMACORDAO": "123",
            "ANOACORDAO": "2024",
            "COLEGIADO": "Plenário",
            "AREA": "Controle Externo",
            "TEMA": "Licitações",
            "SUBTEMA": "Pregão",
            "ENUNCIADO": "Enunciado exemplo.",
            "EXCERTO": "Excerto exemplo para split.",
            "NUMSUMULA": "",
            "DATASESSAOFORMATADA": "2024-06-04",
            "AUTORTESE": "Autor",
            "FUNCAOAUTORTESE": "Relator",
            "TIPOPROCESSO": "TC",
            "TIPORECURSO": "Recurso",
            "INDEXACAO": "index",
            "INDEXADORESCONSOLIDADOS": "indexador",
            "PARAGRAFOLC": "",
            "REFERENCIALEGAL": "Lei 8.666/93",
            "PUBLICACAOAPRESENTACAO": "",
            "PARADIGMATICO": "N",
        }
    ]
    return pd.DataFrame(data)


def test_prepara_trechos(monkeypatch):
    batch = []
    juris = make_fake_jurisprudencia().iloc[0].to_dict()
    trechos = ["trecho1", "trecho2"]
    tipo_trecho = "enunciado_"
    id = "0001"
    # Mock tracer
    monkeypatch.setattr(dpj, "tracer", mock.MagicMock())
    dpj.prepara_trechos(batch, juris, trechos, tipo_trecho, id)
    assert len(batch) == 2
    assert batch[0]["id"] == "0001_enunciado_0"
    assert batch[1]["trecho"] == "trecho2"
    assert batch[0]["linkPesquisaIntegrada"].startswith(
        "https://pesquisa.apps.tcu.gov.br/redireciona/jurisprudencia-selecionada/"
    )


def test_prepara_trechos_vazio(monkeypatch):
    batch = []
    juris = make_fake_jurisprudencia().iloc[0].to_dict()
    trechos = []
    tipo_trecho = "enunciado_"
    id = "0001"
    monkeypatch.setattr(dpj, "tracer", mock.MagicMock())
    dpj.prepara_trechos(batch, juris, trechos, tipo_trecho, id)
    assert batch == []


def test_prepara_dados(monkeypatch):
    df = make_fake_jurisprudencia()
    # Mock split_text para controlar saída
    monkeypatch.setattr(dpj.trata_dados, "split_text", lambda x: ["t1", "t2"])
    monkeypatch.setattr(dpj, "tracer", mock.MagicMock())
    batch, qtd = dpj.prepara_dados(df, 0, 1)
    # Deve criar 4 trechos (2 enunciado + 2 excerto)
    assert len(batch) == 4
    assert qtd == 4
    assert all("id_jurisprudencia" in b for b in batch)
    assert batch[0]["trecho"] == "t1"
    assert batch[2]["trecho"] == "t1"


def test_prepara_dados_sem_linhas(monkeypatch):
    df = pd.DataFrame(columns=make_fake_jurisprudencia().columns)
    monkeypatch.setattr(dpj.trata_dados, "split_text", lambda x: ["t1"])  # não será chamado
    monkeypatch.setattr(dpj, "tracer", mock.MagicMock())
    batch, qtd = dpj.prepara_dados(df, 0, 1)
    assert batch == []
    assert qtd == 0


def test_prepara_dados_slice_parcial(monkeypatch):
    df = pd.concat([make_fake_jurisprudencia() for _ in range(3)], ignore_index=True)
    monkeypatch.setattr(dpj.trata_dados, "split_text", lambda x: ["t1"])  # 1 trecho por campo
    monkeypatch.setattr(dpj, "tracer", mock.MagicMock())
    batch, qtd = dpj.prepara_dados(df, 1, 3)
    # Só processa as linhas 1 e 2
    assert len(batch) == 4  # 2 linhas * (1 enunciado + 1 excerto)
    assert qtd == 4


def test_prepara_dados_converte_para_string(monkeypatch):
    # Cria um DataFrame com valores não-string
    data = [
        {
            "KEY": "juris/2024/0002",
            "NUMACORDAO": 456,  # int
            "ANOACORDAO": 2025,  # int
            "COLEGIADO": None,  # None
            "AREA": "Área",
            "TEMA": "Tema",
            "SUBTEMA": "Subtema",
            "ENUNCIADO": "Enunciado",
            "EXCERTO": "Excerto",
            "NUMSUMULA": "",
            "DATASESSAOFORMATADA": "2025-01-01",
            "AUTORTESE": "Autor",
            "FUNCAOAUTORTESE": "Relator",
            "TIPOPROCESSO": "TC",
            "TIPORECURSO": "Recurso",
            "INDEXACAO": "index",
            "INDEXADORESCONSOLIDADOS": "indexador",
            "PARAGRAFOLC": "",
            "REFERENCIALEGAL": "Lei",
            "PUBLICACAOAPRESENTACAO": "",
            "PARADIGMATICO": "N",
        }
    ]
    df = pd.DataFrame(data)
    monkeypatch.setattr(dpj.trata_dados, "split_text", lambda x: ["t1"])  # 1 trecho por campo
    monkeypatch.setattr(dpj, "tracer", mock.MagicMock())
    batch, qtd = dpj.prepara_dados(df, 0, 1)
    # Checa se os campos foram convertidos para string corretamente
    assert batch[0]["numacordao"] == "456"
    assert batch[0]["anoacordao"] == "2025"
    assert batch[0]["colegiado"] == ""  # None vira string vazia
    assert qtd == 2
