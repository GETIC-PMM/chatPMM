import pytest

from src.domain.tempestividade.comunicacao_etcu import ComunicacaoEtcu
from src.exceptions import BusinessException


def test_comunicacao_assembly_minimal():
    comunicacao_externa = {
        "codigo": 1,
        "numero": 123,
        "ano": 2024,
        "codigoDocumento": 10,
        "codigoPessoa": 2,
        "nomePessoa": "Fulano",
        "natureza": "Ofício",
        "descricaoForma": "Eletrônico",
        "situacao": "Enviado",
        "codigoDestinatario": 3,
        "nomeDestinatario": "Beltrano",
        "enderecoDestinatario": "Rua X",
        "codigoUsuarioCriacao": 4,
        "destinatarioRepresentanteLegal": True,
        "codigoDocumentoIndicacao": 5,
        "codigoOrigemIndicacaoComunicacao": 6,
        "ciencias": [],
        "respostas": [],
    }
    comunicacao = ComunicacaoEtcu.comunicacao_assembly(comunicacao_externa)
    assert comunicacao.codigo == 1
    assert comunicacao.numero == 123
    assert comunicacao.ano == 2024
    assert comunicacao.codigo_documento == 10
    assert comunicacao.codigo_pessoa == 2
    assert comunicacao.nome_pessoa == "Fulano"
    assert comunicacao.natureza == "Ofício"
    assert comunicacao.situacao == "Enviado"
    assert comunicacao.codigo_destinatario == 3
    assert comunicacao.nome_destinatario == "Beltrano"
    assert comunicacao.endereco_destinatario == "Rua X"
    assert comunicacao.codigo_usuario_criacao == 4
    assert comunicacao.destinatario_representante_legal is True
    assert comunicacao.codigo_documento_indicacao == 5
    assert comunicacao.codigo_origem_indicacao_comunicacao == 6
    assert comunicacao.ciencias == []
    assert comunicacao.respostas == []
    assert comunicacao.acordao is None


def test_comunicacao_assembly_with_acordao_ciencia_resposta():
    comunicacao_externa = {
        "codigo": 2,
        "numero": 456,
        "ano": 2025,
        "codigoDocumento": 20,
        "codigoPessoa": 7,
        "nomePessoa": "Ciclano",
        "natureza": "Circular",
        "descricaoForma": "Físico",
        "situacao": "Recebido",
        "codigoDestinatario": 8,
        "nomeDestinatario": "Deltrano",
        "enderecoDestinatario": "Rua Y",
        "codigoUsuarioCriacao": 9,
        "destinatarioRepresentanteLegal": False,
        "codigoDocumentoIndicacao": 11,
        "codigoOrigemIndicacaoComunicacao": 12,
        "acordao": {
            "numero": 100,
            "codigoApreciacao": 200,
            "ano": 2023,
            "codigoDocumento": 300,
            "colegiado": "Colegiado X",
            "relator": "Relator Y",
            "dataSessao": "2023-01-01",
            "grupoAcordao": "Grupo Z",
            "relacaoUnitario": "Unitário",
            "deliberacoes": "Aprovado",
            "numeroFormatado": "100/2023",
            "numeroAta": "ATA-1",
        },
        "ciencias": [
            {
                "codigo": 1,
                "codigoComunicacao": 2,
                "dataHoraCiencia": "2025-08-11T10:00:00",
                "tipoCiencia": "Tipo1",
                "documentos": [1, 2, 3],
            }
        ],
        "respostas": [
            {
                "codigo": 2,
                "codigoComunicacao": 2,
                "dataHoraResposta": "2025-08-12T11:00:00",
                "documentos": [4, 5],
            }
        ],
    }
    comunicacao = ComunicacaoEtcu.comunicacao_assembly(comunicacao_externa)
    assert comunicacao.acordao is not None
    assert comunicacao.acordao.numero == 100
    assert comunicacao.acordao.numero_formatado == "100/2023"
    assert len(comunicacao.ciencias) == 1
    assert comunicacao.ciencias[0].codigo == 1
    assert len(comunicacao.respostas) == 1
    assert comunicacao.respostas[0].codigo == 2


def test_comunicacao_assembly_raises_business_exception(monkeypatch):
    def broken_get(key, default=None):
        raise Exception("fail")

    comunicacao_externa = {"get": broken_get}
    with pytest.raises(BusinessException) as exc:
        ComunicacaoEtcu.comunicacao_assembly(comunicacao_externa)
    assert "Erro ao montar Comunicação ETCU" in str(exc.value)
