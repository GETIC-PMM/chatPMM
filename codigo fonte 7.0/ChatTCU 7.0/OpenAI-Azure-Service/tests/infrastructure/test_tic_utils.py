import io
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from src.core.agents.tic.tic_utils import (
    extrair_matricula_nome,
    is_documentos_assinados,
    normalizar_coluna,
    processar_check_list,
    setar_nome_matricula_xlsx_no_state,
)


def test_normalizar_coluna():
    assert normalizar_coluna("  Nômé  ") == "nome"


def test_processar_check_list():
    entrada = [
        ["a"],
        ["a", {"x": 1}],
        {"y": 2},
    ]
    saida = processar_check_list(entrada)
    assert saida == ["", {"x": 1}, {"y": 2}]


def test_is_documentos_assinados():
    eventos = [
        SimpleNamespace(cod_unidade_registro=1, cod_documento=10),
        SimpleNamespace(cod_unidade_registro=1, cod_documento=20),
        SimpleNamespace(cod_unidade_registro=2, cod_documento=10),
    ]
    unidade = {"codigo": "1"}
    assert is_documentos_assinados(eventos, unidade) is True
    eventos2 = [SimpleNamespace(cod_unidade_registro=1, cod_documento=10)]
    assert is_documentos_assinados(eventos2, unidade) is True


@patch("pandas.read_excel")
@patch("pandas.ExcelFile")
def test_setar_nome_matricula_xlsx_no_state(mock_excel_file, mock_read_excel, tmp_path):
    df = pd.DataFrame(
        [
            ["nome", "", "Fulano"],
            ["matrícula", "", "123-0"],
            ["exercício", "", "2025"],
        ]
    )
    mock_excel_file.return_value = MagicMock()
    mock_read_excel.return_value = df
    state = {}
    buf = io.BytesIO(b"fake")
    setar_nome_matricula_xlsx_no_state(state, buf)
    assert state["nome_beneficiario"] == "Fulano"
    assert state["matricula_beneficiario"] == "123-0"
    assert state["ano_exercicio"] == "2025"


class _Resp:
    def __init__(self, partes, charset="utf-8"):
        self._partes = partes
        self.charset = charset

    @property
    def body_iterator(self):
        async def gen():
            for p in self._partes:
                yield p

        return gen()


@pytest.mark.asyncio
async def test_extrair_matricula_nome():
    conteudo = "matrícula;NOME\n123;a\n".encode("utf-8")
    resp = _Resp([conteudo])
    dados = await extrair_matricula_nome(resp)
    assert dados == [{"matricula": 123, "nome": "a"}]
