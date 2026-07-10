import pytest

from src.domain.tempestividade.recurso_etcu import RecursoEtcu
from src.exceptions import BusinessException


def test_recurso_etcu_assembly_success():
    recurso_externo = {
        "codigoRecurso": 1,
        "codigoTipoRecurso": 2,
        "tipoRecurso": "Apelação",
        "codigoApreciacaoRecorrida": 3,
        "codigoSituacao": 4,
        "situacao": "Em análise",
        "temRepresentanteInterpondo": True,
        "dataHoraInterposicao": "2025-08-11T10:00:00",
        "relator": "Relator Teste",
        "documentos": [10, 20],
        "numero": 123,
        "recorrentes": [{"nome": "Recorrente 1"}, {"nome": "Recorrente 2"}],
    }
    recurso = RecursoEtcu.recurso_etcu_assembly(recurso_externo)
    assert recurso.codigo_recurso == 1
    assert recurso.codigo_tipo_recurso == 2
    assert recurso.tipo_recurso == "Apelação"
    assert recurso.codigo_apreciacao_recorrida == 3
    assert recurso.codigo_situacao == 4
    assert recurso.situacao == "Em análise"
    assert recurso.tem_representante_interpondo is True
    assert recurso.data_hora_interposicao == "2025-08-11T10:00:00"
    assert recurso.relator == "Relator Teste"
    assert recurso.documentos == [10, 20]
    assert recurso.numero == 123
    assert len(recurso.recorrentes) == 2
    assert recurso.recorrentes[0].nome == "Recorrente 1"
    assert recurso.recorrentes[1].nome == "Recorrente 2"


def test_recurso_etcu_assembly_empty():
    recurso_externo = {}
    recurso = RecursoEtcu.recurso_etcu_assembly(recurso_externo)
    assert recurso.codigo_recurso == 0
    assert recurso.codigo_tipo_recurso == 0
    assert recurso.tipo_recurso == ""
    assert recurso.codigo_apreciacao_recorrida == 0
    assert recurso.codigo_situacao == 0
    assert recurso.situacao == ""
    assert recurso.tem_representante_interpondo is False
    assert recurso.data_hora_interposicao is None
    assert recurso.relator == ""
    assert recurso.documentos == []
    assert recurso.numero == 0
    assert recurso.recorrentes == []


def test_recurso_etcu_assembly_invalid():
    recurso_externo = {"recorrentes": [None, {"nome": "Recorrente válido"}]}
    recurso = RecursoEtcu.recurso_etcu_assembly(recurso_externo)
    assert len(recurso.recorrentes) == 1
    assert recurso.recorrentes[0].nome == "Recorrente válido"


def test_recurso_etcu_assembly_exception(monkeypatch):
    def mock_init(*args, **kwargs):
        raise ValueError("Erro de teste")

    monkeypatch.setattr(
        "src.domain.tempestividade.recorrente_etcu.RecorrenteEtcu.__init__", mock_init
    )
    recurso_externo = {"recorrentes": [{"nome": "Recorrente"}]}
    with pytest.raises(BusinessException) as exc:
        RecursoEtcu.recurso_etcu_assembly(recurso_externo)
    assert "Erro ao montar Recurso ETCU" in str(exc.value)
