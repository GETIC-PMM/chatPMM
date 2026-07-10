import pytest

from src.domain.tempestividade.responsavel_etcu import ResponsavelETCU
from src.exceptions import BusinessException


def test_responsavel_etcu_assembly_minimal():
    data = {"codigo": 1, "nome": "Orgão X"}
    resp = ResponsavelETCU.responsavel_etcu_assembly(data)
    assert resp.codigo == 1
    assert resp.nome == "Orgão X"
    assert resp.tipo_pessoa == 0
    assert resp.representantes_legais == []


def test_responsavel_etcu_assembly_full():
    data = {
        "codigo": 2,
        "nome": "Pessoa Y",
        "tipoPessoa": 1,
        "identificador": "ID123",
        "cpfCnpj": 12345678901,
        "situacaoComunicacao": "Ativo",
        "audienciasOuCitacoesCienciaEnderecoReceita": True,
        "audienciasOuCitacoesRespostaOutrosEnderecos": True,
        "audienciasOuCitacoesTemDespachoSaneador": True,
        "enderecoReceita": "Rua A",
        "enderecoRenach": "Rua B",
        "enderecoTse": "Rua C",
        "representantesLegais": [
            {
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
        ],
    }
    resp = ResponsavelETCU.responsavel_etcu_assembly(data)
    assert resp.codigo == 2
    assert resp.nome == "Pessoa Y"
    assert resp.tipo_pessoa == 1
    assert resp.identificador == "ID123"
    assert resp.cpf_cnpj == 12345678901
    assert resp.situacao_comunicacao == "Ativo"
    assert resp.audiencias_ou_citacoes_ciencia_endereco_receita is True
    assert resp.audiencias_ou_citacoes_resposta_outros_enderecos is True
    assert resp.audiencias_ou_citacoes_tem_despacho_saneador is True
    assert resp.endereco_receita == "Rua A"
    assert resp.endereco_renach == "Rua B"
    assert resp.endereco_tse == "Rua C"
    assert len(resp.representantes_legais) == 1
    assert resp.representantes_legais[0].nome_representante == "João Silva"


def test_responsavel_etcu_assembly_invalid(monkeypatch):
    def broken(*args, **kwargs):
        raise Exception("fail")

    monkeypatch.setattr(
        "src.domain.tempestividade.responsavel_etcu.ResponsavelETCU.__init__", broken
    )
    with pytest.raises(BusinessException) as exc:
        ResponsavelETCU.responsavel_etcu_assembly({})
    assert "Erro ao montar Responsável ETCU" in str(exc.value)
