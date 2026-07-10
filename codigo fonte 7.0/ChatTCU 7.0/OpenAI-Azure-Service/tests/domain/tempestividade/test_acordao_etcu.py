from datetime import datetime

import pytest

from src.domain.tempestividade.acordao_comunicacao_etcu import AcordaoEtcu
from src.exceptions import BusinessException


def test_acordao_assembly_success():
    data = {
        "numero": "123",
        "codigoApreciacao": "456",
        "ano": "2024",
        "codigoDocumento": "789",
        "colegiado": "Primeira Câmara",
        "relator": "Ministro X",
        "dataSessao": datetime(2024, 8, 11),
        "grupoAcordao": "Grupo 1",
        "relacaoUnitario": "Sim",
        "numeroFormatado": "123-456/2024",
        "numeroAta": "ATA-001",
    }
    acordao = AcordaoEtcu.acordao_assembly(data)
    assert acordao.numero == 123
    assert acordao.codigo_apreciacao == 456
    assert acordao.ano == 2024
    assert acordao.codigo_documento == 789
    assert acordao.colegiado == "Primeira Câmara"
    assert acordao.relator == "Ministro X"
    assert acordao.data_sessao == datetime(2024, 8, 11)
    assert acordao.grupo_acordao == "Grupo 1"
    assert acordao.relacao_unitario == "Sim"
    assert acordao.numero_formatado == "123-456/2024"
    assert acordao.numero_ata == "ATA-001"


def test_acordao_assembly_missing_fields():
    data = {"dataSessao": datetime(2024, 8, 11)}
    acordao = AcordaoEtcu.acordao_assembly(data)
    assert acordao.numero is None
    assert acordao.codigo_apreciacao is None
    assert acordao.ano is None
    assert acordao.codigo_documento is None
    assert acordao.colegiado == ""
    assert acordao.relator == ""
    assert acordao.data_sessao == datetime(2024, 8, 11)
    assert acordao.grupo_acordao == ""
    assert acordao.relacao_unitario == ""
    assert acordao.numero_formatado == ""
    assert acordao.numero_ata == ""


def test_acordao_assembly_invalid_data():
    data = {"numero": "abc", "dataSessao": datetime(2024, 8, 11)}
    with pytest.raises(BusinessException) as exc:
        AcordaoEtcu.acordao_assembly(data)
    assert "Erro ao montar Acordão ETCU" in str(exc.value)
