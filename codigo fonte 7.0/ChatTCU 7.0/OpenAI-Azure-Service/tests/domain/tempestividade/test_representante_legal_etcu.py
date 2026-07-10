import pytest

from src.domain.tempestividade.representante_legal_etcu import RepresentanteLegalETCU
from src.exceptions import BusinessException


def test_representante_legal_etcu_assembly_success():
    data = {
        "nomeRepresentante": "João Silva",
        "cpfRepresentante": 12345678901,
        "codigo": 1,
        "nomeRepresentado": "Empresa X",
        "codRepresentante": 2,
        "dataHoraCadastro": "2023-01-01T10:00:00",
        "dataHrInicioVigencia": "2023-01-01T00:00:00",
        "dataHrFimVigencia": "2023-12-31T23:59:59",
        "indSituacaoAtual": "A",
        "descricaoSituacaoAtual": "Ativo",
        "codigoProcesso": 100,
        "codigoRepresentado": 200,
        "dataHoraRevogacao": "",
        "dataHoraRenuncia": "",
        "recebeComunicacaoPreferencial": True,
        "acessoApenasCopiaPecas": True,
        "dataTerminoRepresentacao": "2023-12-31T23:59:59",
        "isEstaValido": True,
    }
    representante = RepresentanteLegalETCU.representante_legal_etcu_assembly(data)
    assert representante.nome_representante == "João Silva"
    assert representante.cpf_representante == 12345678901
    assert representante.codigo == 1
    assert representante.nome_representado == "Empresa X"
    assert representante.cod_representante == 2
    assert representante.data_hora_cadastro == "2023-01-01T10:00:00"
    assert representante.data_hr_inicio_vigencia == "2023-01-01T00:00:00"
    assert representante.data_hr_fim_vigencia == "2023-12-31T23:59:59"
    assert representante.ind_situacao_atual == "A"
    assert representante.descricao_situacao_atual == "Ativo"
    assert representante.codigo_processo == 100
    assert representante.codigo_representado == 200
    assert representante.data_hora_revogacao == ""
    assert representante.data_hora_renuncia == ""
    assert representante.recebe_comunicacao_preferencial is True
    assert representante.acesso_apenas_copia_pecas is True
    assert representante.data_termino_representacao == "2023-12-31T23:59:59"
    assert representante.is_esta_valido is True


def test_representante_legal_etcu_assembly_defaults():
    data = {}
    representante = RepresentanteLegalETCU.representante_legal_etcu_assembly(data)
    assert representante.nome_representante == ""
    assert representante.cpf_representante == 0
    assert representante.codigo == 0
    assert representante.nome_representado == ""
    assert representante.cod_representante == 0
    assert representante.data_hora_cadastro == ""
    assert representante.data_hr_inicio_vigencia == ""
    assert representante.data_hr_fim_vigencia == ""
    assert representante.ind_situacao_atual == ""
    assert representante.descricao_situacao_atual == ""
    assert representante.codigo_processo == 0
    assert representante.codigo_representado == 0
    assert representante.data_hora_revogacao == ""
    assert representante.data_hora_renuncia == ""
    assert representante.recebe_comunicacao_preferencial is False
    assert representante.acesso_apenas_copia_pecas is False
    assert representante.data_termino_representacao == ""
    assert representante.is_esta_valido is False


def test_representante_legal_etcu_assembly_error(monkeypatch):
    def broken_get(key, default=None):
        raise Exception("fail")

    class Dummy(dict):
        def get(self, key, default=None):
            return broken_get(key, default)

    with pytest.raises(BusinessException) as exc:
        RepresentanteLegalETCU.representante_legal_etcu_assembly(Dummy())
    assert "Erro ao montar Representante Legal ETCU" in str(exc.value)
