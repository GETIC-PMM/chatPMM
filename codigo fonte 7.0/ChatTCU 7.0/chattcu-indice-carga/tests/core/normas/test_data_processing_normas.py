from unittest import mock

import pandas as pd
import pytest

import src.core.normas.data_processing_normas as dpn


def make_fake_norma():
    return pd.DataFrame(
        [
            {
                "KEY": "norma-001",
                "TIPONORMA": "Portaria",
                "TITULO": "Título de Exemplo",
                "UNIDADEBASICAAUTORA": "Unidade",
                "ORIGEM": "Origem",
                "NUMNORMA": "123",
                "ANONORMA": "2024",
                "NUMEROPROCESSO": "0001",
                "NUMEROPROCESSOFORMATADO": "0001/2024",
                "ASSUNTO": "Assunto",
                "DATAINICIOVIGENCIA": "2024-01-01",
                "DATAFIMVIGENCIA": "",
                "SITUACAO": "Em vigor",
                "LINKBTCU": "link",
                "ARQUIVONORMA": "arq.pdf",
                "PAGINABTCU": "1",
                "TEMA": "Tema",
                "TAGSVCE": "tag",
                "NORMARELACIONADA": "",
                "NUMDOU": "",
                "NUMSECAODOU": "",
                "NUMPAGINADOU": "",
                "DATADOU": "",
                "INFOSGERAIS": "",
                "TEXTONORMA": "<p>Texto da norma</p>",
                "TEXTOANEXO": "<p>Anexo</p>",
            }
        ]
    )


def test_prepara_trechos(monkeypatch):
    batch = []
    norma = make_fake_norma().iloc[0].to_dict()
    trechos = ["t1", "t2"]
    tipo_trecho = "norma"
    id = "001"
    monkeypatch.setattr(dpn, "tracer", mock.MagicMock())
    dpn.prepara_trechos(batch, norma, trechos, tipo_trecho, id)
    assert len(batch) == 2
    assert batch[0]["id"] == "001_norma_0"
    assert batch[1]["trecho"] == "t2"
    assert batch[0]["linkPesquisaIntegrada"].startswith("https://pesquisa.apps.tcu.gov.br/redireciona/norma/")


def test_prepara_trechos_vazio(monkeypatch):
    batch = []
    norma = make_fake_norma().iloc[0].to_dict()
    trechos = []
    tipo_trecho = "norma"
    id = "001"
    monkeypatch.setattr(dpn, "tracer", mock.MagicMock())
    dpn.prepara_trechos(batch, norma, trechos, tipo_trecho, id)
    assert batch == []


def test_prepara_dados(monkeypatch):
    df = make_fake_norma()
    monkeypatch.setattr(dpn.trata_dados, "remover_tags_html", lambda x: x)
    monkeypatch.setattr(dpn.trata_dados, "split_text", lambda x: ["a", "b"])
    monkeypatch.setattr(dpn, "tracer", mock.MagicMock())
    batch, qtd = dpn.prepara_dados(df, 0, 1)
    assert len(batch) == 4  # 2 trechos norma + 2 anexo
    assert qtd == 4
    assert all("id_norma" in b for b in batch)
    assert batch[0]["trecho"] == "a"
    assert batch[2]["trecho"] == "a"


def test_prepara_dados_revogada(monkeypatch, caplog):
    df = make_fake_norma()
    df.at[0, "SITUACAO"] = "Revogada expressamente"
    df.at[0, "DATAFIMVIGENCIA"] = "2024-06-04"
    monkeypatch.setattr(dpn, "tracer", mock.MagicMock())
    monkeypatch.setattr(dpn.trata_dados, "remover_tags_html", lambda x: x)
    monkeypatch.setattr(dpn.trata_dados, "split_text", lambda x: ["a"])
    with caplog.at_level("INFO"):
        batch, qtd = dpn.prepara_dados(df, 0, 1)
    assert batch == []
    assert qtd == 0
    assert "revogada" in caplog.text.lower() or "situação" in caplog.text.lower()


def test_prepara_dados_sem_linhas(monkeypatch):
    df = pd.DataFrame(columns=make_fake_norma().columns)
    monkeypatch.setattr(dpn, "tracer", mock.MagicMock())
    batch, qtd = dpn.prepara_dados(df, 0, 1)
    assert batch == []
    assert qtd == 0
