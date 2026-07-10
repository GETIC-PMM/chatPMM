from datetime import datetime
from http.client import NOT_FOUND
from unittest import mock

import pytest

from src.exceptions import BusinessException, ServiceException
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.service import image_service
from src.service.tempestividade_service import TempestividadeService


class MockResponse:
    status = 200

    async def json(self):
        # Return a structure that includes 'recursos', 'responsaveis', 'comunicacoes', 'acordao', and 'pecas'
        return {
            "recursos": [
                {"dataHoraInterposicao": "2025-08-10T10:00:00", "documentos": [42]}
            ],
            "responsaveis": [{"cpfCnpj": "12345678900"}],
            "comunicacoes": [{"codigoDocumento": 42}],
            "acordao": {"codigoDocumento": 42, "numeroFormatado": "AC-42"},
            "pecas": [{"codigo": 42}],
        }

    async def text(self):
        return "15/07/2025"

    def raise_for_status(self):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        pass


class MockResponsePreconditionFailed:
    status = 412

    async def text(self):
        return "Precondition Failed"

    def raise_for_status(self):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        pass


class MockSession:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        pass

    def get(self, *args, **kwargs):
        return MockResponse()


class DummyComunicacao:
    def __init__(self, codigo_documento, nome_destinatario, natureza):
        self.codigo_documento = codigo_documento
        self.nome_destinatario = nome_destinatario
        self.natureza = natureza


class DummyCiencia:
    def __init__(self, tipo_ciencia):
        self.tipo_ciencia = tipo_ciencia


def test_verificar_tempestividade_datas_true():
    service = TempestividadeService()
    # cenário 1: Interposição do recurso ocorre antes do prazo final.
    # tempestivo, pois interposicao (18/08) <= prazo (19/08).
    assert service.verificar_tempestividade_datas(
        "18/08/2025", "05/08/2025", "19/08/2025"
    )

    # cenário 2: Interposição do recurso ocorre exatamente no prazo final.
    # tempestivo, pois interposicao (19/08) <= prazo (19/08).
    assert service.verificar_tempestividade_datas(
        "19/08/2025", "09/08/2025", "19/08/2025"
    )

    # cenário 3: Interposição do recurso ocorre antes mesmo da ciência.
    # tempestivo, pois interposicao (04/08) <= prazo (15/08).
    assert service.verificar_tempestividade_datas(
        "04/08/2025", "05/08/2025", "15/08/2025"
    )


def test_verificar_tempestividade_datas_false():
    service = TempestividadeService()
    # cenário 1: Interposição do recurso ocorre após o prazo final.
    # NÃO é tempestivo, pois interposicao (20/08) > prazo (19/08).
    assert not service.verificar_tempestividade_datas(
        "20/08/2025", "05/08/2025", "15/08/2025"
    )

    # cenário 2: A data de ciência é posterior ao prazo, e a interposição também.
    assert not service.verificar_tempestividade_datas(
        "21/08/2025", "09/08/2025", "19/08/2025"
    )


def test_verificar_tempestividade_datas_empty():
    service = TempestividadeService()
    with pytest.raises(BusinessException):
        service.verificar_tempestividade_datas("", "05/08/2025", "10/08/2025")
    with pytest.raises(BusinessException):
        service.verificar_tempestividade_datas("10/08/2025", "", "10/08/2025")
    with pytest.raises(BusinessException):
        service.verificar_tempestividade_datas("10/08/2025", "05/08/2025", "")


def test_get_numero_ordem_peca_by_codigo_doc():
    service = TempestividadeService()
    pecas = [
        {"codigo": 1, "numeroOrdemPeca": "23"},
        {"codigo": 2, "numeroOrdemPeca": "45"},
    ]
    assert service.get_numero_ordem_peca_by_codigo_doc(1, pecas) == "23"
    assert service.get_numero_ordem_peca_by_codigo_doc(2, pecas) == "45"
    assert service.get_numero_ordem_peca_by_codigo_doc(3, pecas) == ""


def test_get_codigo_documento_gestao_by_codigo_doc():
    service = TempestividadeService()
    pecas = [
        {"codigo": 1, "codigoDocumentoGestao": "X"},
        {"codigo": 2, "codigoDocumentoGestao": "Y"},
    ]
    assert service.get_codigo_documento_gestao_by_codigo_doc(1, pecas) == "X"
    assert service.get_codigo_documento_gestao_by_codigo_doc(2, pecas) == "Y"
    assert service.get_codigo_documento_gestao_by_codigo_doc(3, pecas) == ""


def test_get_formatted_comunicacao_detail():
    service = TempestividadeService()
    pecas = [
        {"codigo": 1, "numeroOrdemPeca": "13", "codigoDocumentoGestao": "X"},
        {"codigo": 2, "numeroOrdemPeca": "14", "codigoDocumentoGestao": "Y"},
    ]
    comunicacao = DummyComunicacao(1, "Destinatario", "Natureza")
    ciencia = DummyCiencia("AR")
    detail = service.get_formatted_comunicacao_detail(
        pecas, comunicacao, "10/08/2025", "Justificativa", 2, ciencia
    )
    assert "*Número Peça (Ofício):* 13" in detail
    assert "*Número Peça (Ciência):* 14" in detail
    assert "Justificativa" in detail


def test_formatar_resposta_comunicacao_etcu_empty():
    service = TempestividadeService()
    result = service.formatar_resposta_comunicacao_etcu([], [])
    assert result == "Nenhuma comunicação encontrada."


def test_formatar_resposta_comunicacao_etcu_no_matching_codigo():
    service = TempestividadeService()
    comunicacoes = [DummyComunicacao(99, "Dutra", "NOTIFICAÇÃO")]
    pecas = [
        {
            "codigo": 1,
            "numeroOrdemPeca": "13",
            "assunto": "Assunto A",
            "dataHora": "2025-08-10T10:00:00",
        }
    ]
    result = service.formatar_resposta_comunicacao_etcu(comunicacoes, pecas)
    assert "Exibindo Comunicações encontradas:" in result
    assert "Peça de Nº" not in result


def test_formatar_resposta_comunicacao_etcu_single_comunicacao():
    service = TempestividadeService()

    comunicacoes = [DummyComunicacao(1, "João", "NOTIFICAÇÃO")]
    pecas = [
        {
            "codigo": 1,
            "numeroOrdemPeca": "A",
            "assunto": "Assunto A",
            "dataHora": "2025-08-10T10:00:00",
        }
    ]
    result = service.formatar_resposta_comunicacao_etcu(comunicacoes, pecas)
    assert "Exibindo Comunicações encontradas:" in result
    assert "Peça de Nº: A" in result
    assert "Assunto: Assunto A" in result
    assert "Tipo Comunicação: NOTIFICAÇÃO" in result
    assert "10/08/2025 10:00:00" in result


def test_formatar_resposta_comunicacao_etcu_multiple_comunicacoes():
    service = TempestividadeService()
    comunicacoes = [
        DummyComunicacao(1, "João", "NOTIFICAÇÃO"),
        DummyComunicacao(2, "José", "CITAÇÃO"),
    ]
    pecas = [
        {
            "codigo": 1,
            "numeroOrdemPeca": "A",
            "assunto": "Assunto A",
            "dataHora": "2025-08-10T10:00:00",
        },
        {
            "codigo": 2,
            "numeroOrdemPeca": "B",
            "assunto": "Assunto B",
            "dataHora": "2025-08-11T11:00:00",
        },
    ]
    result = service.formatar_resposta_comunicacao_etcu(comunicacoes, pecas)
    assert "Peça de Nº: A" in result
    assert "Assunto: Assunto A" in result
    assert "Tipo Comunicação: NOTIFICAÇÃO" in result
    assert "10/08/2025 10:00:00" in result
    assert "Peça de Nº: B" in result
    assert "Assunto: Assunto B" in result
    assert "Tipo Comunicação: CITAÇÃO" in result
    assert "11/08/2025 11:00:00" in result


def test_prompt_tempestividade_basic():
    service = TempestividadeService()
    partes = "Parte A"
    recurso = "Recurso de Parte A"
    oficio = "Ofício para Parte A"
    ciencia = "Ciência recebida por Parte A"
    prompt = service.prompt_tempestividade(partes, recurso, oficio, ciencia)
    assert "<INICIO-OFICIO>" in prompt
    assert "<INICIO-DOC-CIENCIA>" in prompt
    assert "<INICIO-RECURSO>" in prompt
    assert "Recurso de Parte A" in prompt
    assert "Ofício para Parte A" in prompt
    assert "Ciência recebida por Parte A" in prompt


def test_prompt_tempestividade_includes_instructions():
    service = TempestividadeService()
    prompt = service.prompt_tempestividade("P", "R", "O", "C")
    assert "verifique se a parte que consta no RECURSO foi **cientificada**" in prompt


def test_prompt_tempestividade_ignores_electronic_signature():
    service = TempestividadeService()
    prompt = service.prompt_tempestividade("P", "R", "O", "C")
    assert "ignore trechos com a seguinte estrutura" in prompt


def test_get_numero_ordem_peca_by_codigo_doc_returns_correct_numero():
    service = TempestividadeService()
    pecas = [
        {"codigo": 101, "numeroOrdemPeca": "177"},
        {"codigo": 202, "numeroOrdemPeca": "188"},
        {"codigo": 303, "numeroOrdemPeca": "199"},
    ]
    assert service.get_numero_ordem_peca_by_codigo_doc(101, pecas) == "177"
    assert service.get_numero_ordem_peca_by_codigo_doc(202, pecas) == "188"
    assert service.get_numero_ordem_peca_by_codigo_doc(303, pecas) == "199"


def test_get_numero_ordem_peca_by_codigo_doc_returns_empty_if_not_found():
    service = TempestividadeService()
    pecas = [
        {"codigo": 1, "numeroOrdemPeca": "177"},
        {"codigo": 2, "numeroOrdemPeca": "199"},
    ]
    assert service.get_numero_ordem_peca_by_codigo_doc(999, pecas) == ""


def test_get_numero_ordem_peca_by_codigo_doc_with_empty_pecas():
    service = TempestividadeService()
    assert service.get_numero_ordem_peca_by_codigo_doc(1, []) == ""


def test_get_numero_ordem_peca_by_codigo_doc_with_non_int_codigo_documento():
    service = TempestividadeService()
    pecas = [
        {"codigo": 1, "numeroOrdemPeca": "199"},
        {"codigo": 2, "numeroOrdemPeca": "300"},
    ]
    assert service.get_numero_ordem_peca_by_codigo_doc(2, pecas) == "300"
    assert service.get_numero_ordem_peca_by_codigo_doc(1, pecas) == "199"


def test_get_codigo_documento_gestao_by_codigo_doc_returns_correct_codigo():
    service = TempestividadeService()
    pecas = [
        {"codigo": 10, "codigoDocumentoGestao": "DOC-A"},
        {"codigo": 20, "codigoDocumentoGestao": "DOC-B"},
        {"codigo": 30, "codigoDocumentoGestao": "DOC-C"},
    ]
    assert service.get_codigo_documento_gestao_by_codigo_doc(10, pecas) == "DOC-A"
    assert service.get_codigo_documento_gestao_by_codigo_doc(20, pecas) == "DOC-B"
    assert service.get_codigo_documento_gestao_by_codigo_doc(30, pecas) == "DOC-C"


def test_get_codigo_documento_gestao_by_codigo_doc_returns_empty_if_not_found():
    service = TempestividadeService()
    pecas = [
        {"codigo": 1, "codigoDocumentoGestao": "X"},
        {"codigo": 2, "codigoDocumentoGestao": "Y"},
    ]
    assert service.get_codigo_documento_gestao_by_codigo_doc(999, pecas) == ""


def test_get_codigo_documento_gestao_by_codigo_doc_with_empty_pecas():
    service = TempestividadeService()
    assert service.get_codigo_documento_gestao_by_codigo_doc(1, []) == ""


def test_get_codigo_documento_gestao_by_codigo_doc_with_non_int_codigo_documento():
    service = TempestividadeService()
    pecas = [
        {"codigo": "abc", "codigoDocumentoGestao": "DOC-ABC"},
        {"codigo": 2, "codigoDocumentoGestao": "DOC-2"},
    ]
    assert service.get_codigo_documento_gestao_by_codigo_doc("abc", pecas) == "DOC-ABC"
    assert service.get_codigo_documento_gestao_by_codigo_doc(2, pecas) == "DOC-2"


def test_get_comunicacao_detail_structured_basic():
    service = TempestividadeService()
    pecas = [
        {"codigo": 1, "numeroOrdemPeca": "10", "codigoDocumentoGestao": "DOC-10"},
        {"codigo": 2, "numeroOrdemPeca": "20", "codigoDocumentoGestao": "DOC-20"},
    ]
    comunicacao = DummyComunicacao(1, "Destinatario X", "NOTIFICAÇÃO")
    data_ciencia = "12/08/2025"
    justifcativa = "Parte cientificada"
    cod_documento_ciencia = 2

    result = service.get_comunicacao_detail_structured(
        pecas, comunicacao, data_ciencia, justifcativa, cod_documento_ciencia
    )
    assert result["numero_peca_oficio"] == "10"
    assert result["link_oficio"].endswith("/documentos/codigo/DOC-10")
    assert result["destinatario"] == "Destinatario X"
    assert result["natureza"] == "NOTIFICAÇÃO"
    assert result["numero_peca_ciencia"] == "20"
    assert result["link_ciencia"].endswith("/documentos/codigo/DOC-20")
    assert result["data_ciencia"] == "12/08/2025"
    assert result["justificativa"] == "Parte cientificada"


def test_get_comunicacao_detail_structured_empty_pecas():
    service = TempestividadeService()
    pecas = []
    comunicacao = DummyComunicacao(1, "Destinatario Y", "CITAÇÃO")
    data_ciencia = "01/01/2026"
    justifcativa = "Sem vínculo"
    cod_documento_ciencia = 99

    result = service.get_comunicacao_detail_structured(
        pecas, comunicacao, data_ciencia, justifcativa, cod_documento_ciencia
    )
    assert result["numero_peca_oficio"] == ""
    assert result["link_oficio"].endswith("/documentos/codigo/")
    assert result["destinatario"] == "Destinatario Y"
    assert result["natureza"] == "CITAÇÃO"
    assert result["numero_peca_ciencia"] == ""
    assert result["link_ciencia"].endswith("/documentos/codigo/")
    assert result["data_ciencia"] == "01/01/2026"
    assert result["justificativa"] == "Sem vínculo"


def test_get_comunicacao_detail_structured_non_int_codigo_documento():
    service = TempestividadeService()
    pecas = [
        {"codigo": "abc", "numeroOrdemPeca": "X", "codigoDocumentoGestao": "DOC-ABC"},
        {"codigo": 2, "numeroOrdemPeca": "Y", "codigoDocumentoGestao": "DOC-2"},
    ]
    comunicacao = DummyComunicacao("abc", "Destinatario Z", "NOTIFICAÇÃO")
    data_ciencia = "15/09/2025"
    justifcativa = "Teste"
    cod_documento_ciencia = 2

    result = service.get_comunicacao_detail_structured(
        pecas, comunicacao, data_ciencia, justifcativa, cod_documento_ciencia
    )
    assert result["numero_peca_oficio"] == "X"
    assert result["link_oficio"].endswith("/documentos/codigo/DOC-ABC")
    assert result["numero_peca_ciencia"] == "Y"
    assert result["link_ciencia"].endswith("/documentos/codigo/DOC-2")
    assert result["destinatario"] == "Destinatario Z"
    assert result["natureza"] == "NOTIFICAÇÃO"
    assert result["data_ciencia"] == "15/09/2025"
    assert result["justificativa"] == "Teste"


def test_get_formatted_comunicacao_detail_basic():
    service = TempestividadeService()
    pecas = [
        {"codigo": 1, "numeroOrdemPeca": "10", "codigoDocumentoGestao": "DOC-10"},
        {"codigo": 2, "numeroOrdemPeca": "20", "codigoDocumentoGestao": "DOC-20"},
    ]
    comunicacao = DummyComunicacao(1, "Destinatario Teste", "NOTIFICAÇÃO")
    data_ciencia = "12/08/2025"
    justifcativa = "Parte cientificada"
    cod_documento_ciencia = 2
    ciencia = DummyCiencia("NORMAL")

    result = service.get_formatted_comunicacao_detail(
        pecas, comunicacao, data_ciencia, justifcativa, cod_documento_ciencia, ciencia
    )
    assert "*Número Peça (Ofício):* 10" in result
    assert "*Destinatário:* Destinatario Teste" in result
    assert "*Natureza:* NOTIFICAÇÃO" in result
    assert "*Número Peça (Ciência):* 20" in result
    assert "*Ciência em:* 12/08/2025" in result
    assert "*Justificativa:*" in result
    assert "Parte cientificada" in result


def test_get_formatted_comunicacao_detail_with_ar_tipo_ciencia():
    service = TempestividadeService()
    pecas = [
        {"codigo": 1, "numeroOrdemPeca": "11", "codigoDocumentoGestao": "DOC-11"},
        {"codigo": 2, "numeroOrdemPeca": "22", "codigoDocumentoGestao": "DOC-22"},
    ]
    comunicacao = DummyComunicacao(1, "Destinatario AR", "CITAÇÃO")
    data_ciencia = "01/01/2026"
    justifcativa = "Documento AR analisado"
    cod_documento_ciencia = 2
    ciencia = DummyCiencia("AR")

    result = service.get_formatted_comunicacao_detail(
        pecas, comunicacao, data_ciencia, justifcativa, cod_documento_ciencia, ciencia
    )
    assert "Atenção documento AR (Aviso de Recebimento)" in result
    assert "Documento AR analisado" in result


def test_get_formatted_comunicacao_detail_empty_pecas():
    service = TempestividadeService()
    pecas = []
    comunicacao = DummyComunicacao(123, "Destinatario Vazio", "NOTIFICAÇÃO")
    data_ciencia = "10/10/2025"
    justifcativa = "Sem vínculo"
    cod_documento_ciencia = 456
    ciencia = DummyCiencia("NORMAL")

    result = service.get_formatted_comunicacao_detail(
        pecas, comunicacao, data_ciencia, justifcativa, cod_documento_ciencia, ciencia
    )
    assert "*Número Peça (Ofício):* " in result
    assert "*Número Peça (Ciência):* " in result
    assert "Sem vínculo" in result


def test_get_formatted_comunicacao_detail_non_int_codigo_documento():
    service = TempestividadeService()
    pecas = [
        {"codigo": "abc", "numeroOrdemPeca": "X", "codigoDocumentoGestao": "DOC-ABC"},
        {"codigo": 2, "numeroOrdemPeca": "Y", "codigoDocumentoGestao": "DOC-2"},
    ]
    comunicacao = DummyComunicacao("abc", "Destinatario Z", "NOTIFICAÇÃO")
    data_ciencia = "15/09/2025"
    justifcativa = "Teste"
    cod_documento_ciencia = 2
    ciencia = DummyCiencia("NORMAL")

    result = service.get_formatted_comunicacao_detail(
        pecas, comunicacao, data_ciencia, justifcativa, cod_documento_ciencia, ciencia
    )
    assert "*Número Peça (Ofício):* X" in result
    assert "*Número Peça (Ciência):* Y" in result
    assert "Teste" in result


def test_get_formatted_resposta_tempestivo():
    service = TempestividadeService()
    pecas = [
        {"codigo": 1, "numeroOrdemPeca": "10", "codigoDocumentoGestao": "DOC-10"},
        {"codigo": 2, "numeroOrdemPeca": "20", "codigoDocumentoGestao": "DOC-20"},
    ]
    comunicacao = DummyComunicacao(1, "Destinatario Teste", "NOTIFICAÇÃO")
    data_interposicao_recurso = datetime(2025, 8, 12)
    cod_doc = 2
    data_ciencia = "12/08/2025"
    justifcativa = "Parte cientificada"
    data_prazo_by_ciencia = "15/08/2025"
    ciencia = DummyCiencia("NORMAL")

    result = service.get_formatted_resposta(
        "**Recurso Tempestivo, a data de interposição está dentro do prazo observado.**",
        pecas,
        data_interposicao_recurso,
        comunicacao,
        cod_doc,
        data_ciencia,
        justifcativa,
        data_prazo_by_ciencia,
        ciencia,
    )
    assert "**Recurso Tempestivo" in result
    assert "Data de interposição do recurso: 12/08/2025" in result
    assert "Data do prazo máximo(Ciência): 15/08/2025" in result
    assert "*Número Peça (Ofício):* 10" in result
    assert "*Número Peça (Ciência):* 20" in result
    assert "Parte cientificada" in result


def test_get_formatted_resposta_nao_tempestivo():
    service = TempestividadeService()
    pecas = [
        {"codigo": 1, "numeroOrdemPeca": "11", "codigoDocumentoGestao": "DOC-11"},
        {"codigo": 2, "numeroOrdemPeca": "22", "codigoDocumentoGestao": "DOC-22"},
    ]
    comunicacao = DummyComunicacao(1, "Destinatario AR", "CITAÇÃO")
    data_interposicao_recurso = datetime(2026, 1, 1)
    cod_doc = 2
    data_ciencia = "01/01/2026"
    justifcativa = "Documento AR analisado"
    data_prazo_by_ciencia = "05/01/2026"
    ciencia = DummyCiencia("AR")

    result = service.get_formatted_resposta(
        "**Recurso NÃO Tempestivo, a data de interposição está fora do prazo observado.**",
        pecas,
        data_interposicao_recurso,
        comunicacao,
        cod_doc,
        data_ciencia,
        justifcativa,
        data_prazo_by_ciencia,
        ciencia,
    )
    assert "**Recurso NÃO Tempestivo" in result
    assert "Data de interposição do recurso: 01/01/2026" in result
    assert "Data do prazo máximo(Ciência): 05/01/2026" in result
    assert "*Número Peça (Ofício):* 11" in result
    assert "*Número Peça (Ciência):* 22" in result
    assert "Atenção documento AR (Aviso de Recebimento)" in result
    assert "Documento AR analisado" in result


def test_get_formatted_resposta_empty_pecas():
    service = TempestividadeService()
    pecas = []
    comunicacao = DummyComunicacao(123, "Destinatario Vazio", "NOTIFICAÇÃO")
    data_interposicao_recurso = datetime(2025, 10, 10)
    cod_doc = 456
    data_ciencia = "10/10/2025"
    justifcativa = "Sem vínculo"
    data_prazo_by_ciencia = "15/10/2025"
    ciencia = DummyCiencia("NORMAL")

    result = service.get_formatted_resposta(
        "Mensagem teste",
        pecas,
        data_interposicao_recurso,
        comunicacao,
        cod_doc,
        data_ciencia,
        justifcativa,
        data_prazo_by_ciencia,
        ciencia,
    )
    assert "Mensagem teste" in result
    assert "*Número Peça (Ofício):* " in result
    assert "*Número Peça (Ciência):* " in result
    assert "Sem vínculo" in result


def test_get_formatted_resposta_non_int_codigo_documento():
    service = TempestividadeService()
    pecas = [
        {"codigo": "abc", "numeroOrdemPeca": "X", "codigoDocumentoGestao": "DOC-ABC"},
        {"codigo": 2, "numeroOrdemPeca": "Y", "codigoDocumentoGestao": "DOC-2"},
    ]
    comunicacao = DummyComunicacao("abc", "Destinatario Z", "NOTIFICAÇÃO")
    data_interposicao_recurso = datetime(2025, 9, 15)
    cod_doc = 2
    data_ciencia = "15/09/2025"
    justifcativa = "Teste"
    data_prazo_by_ciencia = "20/09/2025"
    ciencia = DummyCiencia("NORMAL")

    result = service.get_formatted_resposta(
        "Mensagem teste",
        pecas,
        data_interposicao_recurso,
        comunicacao,
        cod_doc,
        data_ciencia,
        justifcativa,
        data_prazo_by_ciencia,
        ciencia,
    )
    assert "*Número Peça (Ofício):* X" in result
    assert "*Número Peça (Ciência):* Y" in result
    assert "Teste" in result


@pytest.mark.asyncio
async def test_check_aviso_recebimento_pdf_success(monkeypatch):
    service = TempestividadeService()
    mock_pdf_bytes = b"%PDF-1.4 dummy content"
    mock_llm_handler = mock.Mock()
    mock_llm_handler.call_llm_structured_without_event = mock.AsyncMock(
        return_value="destinatario: 'João', data recebimento: '10/08/2025', observacoes: 'Carimbo presente'"
    )

    monkeypatch.setattr(
        image_service,
        "merge_pdf_pages_to_single_image",
        lambda pdf, dpi: b"image-bytes",
    )
    monkeypatch.setattr(image_service, "image_to_base64", lambda img: "base64string")

    result = await service.check_aviso_recebimento_pdf(mock_pdf_bytes, mock_llm_handler)
    assert "destinatario" in result
    assert "data recebimento" in result
    assert "observacoes" in result


@pytest.mark.asyncio
async def test_check_aviso_recebimento_pdf_returns_default_on_none(monkeypatch):
    service = TempestividadeService()
    mocked_pdf_bytes = b"%PDF-1.4 dummy content"
    mocked_llm_handler = mock.Mock()
    mocked_llm_handler.call_llm_structured_without_event = mock.AsyncMock(
        return_value=None
    )

    monkeypatch.setattr(
        image_service,
        "merge_pdf_pages_to_single_image",
        lambda pdf, dpi: b"image-bytes",
    )
    monkeypatch.setattr(image_service, "image_to_base64", lambda img: "base64string")

    result = await service.check_aviso_recebimento_pdf(
        mocked_pdf_bytes, mocked_llm_handler
    )
    assert result == "Nenhuma informação extraída do AR."


@pytest.mark.asyncio
async def test_check_aviso_recebimento_pdf_raises_business_exception(monkeypatch):
    service = TempestividadeService()
    mocked_pdf_bytes = b"%PDF-1.4 dummy content"
    mocked_llm_handler = mock.Mock()
    mocked_llm_handler.call_llm_structured_without_event = mock.AsyncMock(
        side_effect=Exception("LLM error")
    )

    monkeypatch.setattr(
        image_service,
        "merge_pdf_pages_to_single_image",
        lambda pdf, dpi: b"image-bytes",
    )
    monkeypatch.setattr(image_service, "image_to_base64", lambda img: "base64string")

    with pytest.raises(BusinessException) as excinfo:
        await service.check_aviso_recebimento_pdf(mocked_pdf_bytes, mocked_llm_handler)
    assert "Erro ao submeter a imagem extraída do documento de ciência do AR" in str(
        excinfo.value
    )


@pytest.mark.asyncio
async def test_obter_insumos_tempestividade_raises_business_exception(monkeypatch):
    service = TempestividadeService()
    monkeypatch.setattr(
        "src.service.tempestividade_service.autenticar_servico",
        mock.AsyncMock(return_value="fake-jwt"),
    )

    class MockSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            pass

        async def get(self, *args, **kwargs):
            raise Exception("network error")

    monkeypatch.setattr("aiohttp.ClientSession", lambda *a, **k: MockSession())

    with pytest.raises(BusinessException) as excinfo:
        await service.obter_insumos_tempestividade("n", "c", "t", "1")
    assert "Impossibilidade de obter insumos" in str(excinfo.value)
    assert excinfo.value.code == NOT_FOUND


@pytest.mark.asyncio
async def test_obter_data_prazo_tempestiva_por_success(monkeypatch):
    service = TempestividadeService()
    mock_token = "token"
    mock_data_inicio = "01/07/2025"
    mock_qte_dias = 10
    expected_data_prazo = "15/07/2025"

    monkeypatch.setattr(
        "src.service.tempestividade_service.autenticar_servico",
        mock.AsyncMock(return_value="fake-jwt"),
    )

    monkeypatch.setattr("aiohttp.ClientSession", lambda *a, **k: MockSession())
    assert expected_data_prazo == await service.obter_data_prazo_tempestiva_por(
        mock_data_inicio, mock_qte_dias, mock_token
    )


@pytest.mark.asyncio
async def test_obter_data_prazo_tempestiva_por_returns_error_text_on_missing_key(
    monkeypatch,
):
    """
    Testa se o método retorna o texto de erro quando a chave 'dataPrazo' não está presente no JSON.
    """
    service = TempestividadeService()
    mock_token = "token"
    mock_data_inicio = "01/07/2025"
    mock_qte_dias = 10

    monkeypatch.setattr(
        "src.service.tempestividade_service.autenticar_servico",
        mock.AsyncMock(return_value="fake-jwt"),
    )

    class MockResponseNoDataPrazo:
        status = 200

        async def json(self):
            return {"outraChave": "valor"}

        async def text(self):
            return "error"

        def raise_for_status(self):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            pass

    class MockSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            pass

        def get(self, *args, **kwargs):
            return MockResponseNoDataPrazo()

    monkeypatch.setattr("aiohttp.ClientSession", lambda *a, **k: MockSession())

    result = await service.obter_data_prazo_tempestiva_por(
        mock_data_inicio, mock_qte_dias, mock_token
    )
    assert result == "error"


@pytest.mark.asyncio
async def test_obter_data_prazo_tempestiva_por_handles_non_200_status(monkeypatch):
    """
    Testa se o método retorna o texto de erro quando o status HTTP não é 200 nem 412.
    """
    service = TempestividadeService()
    mock_token = "token"
    mock_data_inicio = "01/07/2025"
    mock_qte_dias = 10

    monkeypatch.setattr(
        "src.service.tempestividade_service.autenticar_servico",
        mock.AsyncMock(return_value="fake-jwt"),
    )

    class MockResponse:
        status = 500

        async def text(self):
            return "Erro interno"

        def raise_for_status(self):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            pass

    class MockSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            pass

        def get(self, *args, **kwargs):
            return MockResponse()

    monkeypatch.setattr("aiohttp.ClientSession", lambda *a, **k: MockSession())

    result = await service.obter_data_prazo_tempestiva_por(
        mock_data_inicio, mock_qte_dias, mock_token
    )
    assert result == "Erro interno"


@pytest.mark.asyncio
async def test_obter_data_prazo_tempestiva_por_raises_service_exception(monkeypatch):
    service = TempestividadeService()
    mock_token = "token"
    mock_data_inicio = "01/07/2025"
    mock_qte_dias = 10

    monkeypatch.setattr(
        "src.service.tempestividade_service.autenticar_servico",
        mock.AsyncMock(return_value="fake-jwt"),
    )

    class MockSessionError:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            pass

        def get(self, *args, **kwargs):
            raise Exception("network error")

    monkeypatch.setattr("aiohttp.ClientSession", lambda *a, **k: MockSessionError())

    with pytest.raises(ServiceException) as excinfo:
        await service.obter_data_prazo_tempestiva_por(
            mock_data_inicio, mock_qte_dias, mock_token
        )
    assert "Impossibilidade de obter recursos do processo" in str(excinfo.value)


@pytest.mark.asyncio
async def test_obter_data_prazo_tempestiva_por_handles_412_status(monkeypatch):
    service = TempestividadeService()

    mock_token = "token"
    mock_data_inicio = "01/07/2025"
    mock_qte_dias = 10
    expected_data_prazo = "20/07/2025"

    monkeypatch.setattr(
        "src.service.tempestividade_service.autenticar_servico",
        mock.AsyncMock(return_value="fake-jwt"),
    )

    class MockSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            pass

        def get(self, *args, **kwargs):
            return MockResponsePreconditionFailed()

    monkeypatch.setattr("aiohttp.ClientSession", lambda *a, **k: MockSession())

    result = await service.obter_data_prazo_tempestiva_por(
        mock_data_inicio, mock_qte_dias, mock_token
    )
    assert result == "Precondition Failed" or result == expected_data_prazo


@pytest.mark.asyncio
async def test_processar_tempestividade_tempestivo(monkeypatch):
    service = TempestividadeService()
    mock_token = "token"
    mock_numero_processo = "123456"
    mock_codigo_recurso = "101"
    mock_codigo_acordao = "42"

    recurso_mock = mock.Mock()
    recurso_mock.documentos = [int(mock_codigo_recurso)]
    recurso_mock.data_hora_interposicao = "2025-08-10T10:00:00"
    acordao_mock = mock.Mock()
    acordao_mock.codigo_documento = int(mock_codigo_acordao)
    acordao_mock.data_publicacao_sistema = datetime(2025, 8, 1)
    acordao_mock.numero_formatado = "AC-42"

    comunicacao_mock = mock.Mock()
    comunicacao_mock.natureza = "NOTIFICAÇÃO"
    comunicacao_mock.codigo_documento_indicacao = int(mock_codigo_acordao)
    comunicacao_mock.codigo_documento = 200
    comunicacao_mock.data_hora_criacao = "2025-08-02T10:00:00"
    comunicacao_mock.data_hora_primeira_ciencia = None
    pecas_mock = []

    monkeypatch.setattr(
        service,
        "obter_insumos_tempestividade",
        mock.AsyncMock(
            return_value=(
                [recurso_mock],
                [comunicacao_mock],
                acordao_mock,
                pecas_mock,
            )
        ),
    )

    monkeypatch.setattr(
        service,
        "obter_data_prazo_tempestiva_por",
        mock.AsyncMock(return_value="20/08/2025"),
    )

    llm_handler = mock.Mock()

    result = await service.processar_tempestividade(
        mock_numero_processo,
        mock_codigo_recurso,
        mock_codigo_acordao,
        mock_token,
        llm_handler,
    )
    assert "resposta" in result
    assert "Tempestivo" in result["resposta"]
    assert "relatorio" in result
    assert "Não foi necessário verificar" in result["relatorio"]


@pytest.mark.asyncio
async def test_processar_tempestividade_no_comunicacoes(monkeypatch):
    service = TempestividadeService()
    recurso_mock = mock.Mock()
    recurso_mock.documentos = [101]
    recurso_mock.data_hora_interposicao = "2025-08-30T10:00:00"

    acordao_mock = mock.Mock()
    acordao_mock.codigo_documento = 42
    acordao_mock.data_publicacao_sistema = datetime(2025, 8, 1)
    acordao_mock.numero_formatado = "AC-42"

    monkeypatch.setattr(
        service,
        "obter_insumos_tempestividade",
        mock.AsyncMock(return_value=([recurso_mock], [], acordao_mock, [])),
    )
    monkeypatch.setattr(
        service,
        "obter_data_prazo_tempestiva_por",
        mock.AsyncMock(return_value="20/08/2025"),
    )

    monkeypatch.setattr(
        "src.service.tempestividade_service.obter_codigo_tipo_processo",
        mock.AsyncMock(return_value="OUTROS"),
    )

    llm_handler = mock.Mock()

    with pytest.raises(ServiceException) as excinfo:
        await service.processar_tempestividade(
            "proc", "101", "42", "token", llm_handler
        )
    Bcolors.print_bold_green(str(excinfo.value))
    assert "Não foram encontradas Comunicações" in str(excinfo.value)


@pytest.mark.asyncio
async def test_processar_tempestividade_llm_vinculo_true_tempestivo(monkeypatch):
    service = TempestividadeService()
    recurso_mock = mock.Mock()
    recurso_mock.documentos = [101]
    recurso_mock.data_hora_interposicao = "2025-08-10T10:00:00"

    acordao_mock = mock.Mock()
    acordao_mock.codigo_documento = 42
    acordao_mock.data_publicacao_sistema = datetime(2025, 8, 1)
    acordao_mock.numero_formatado = "AC-42"

    comunicacao_mock = mock.Mock()
    comunicacao_mock.natureza = "NOTIFICAÇÃO"
    comunicacao_mock.codigo_documento_indicacao = 42
    comunicacao_mock.codigo_documento = 200
    comunicacao_mock.data_hora_criacao = "2025-08-02T10:00:00"
    comunicacao_mock.data_hora_primeira_ciencia = "2025-08-03T10:00:00"

    ciencia_mock = mock.Mock()
    ciencia_mock.documentos = [201]
    ciencia_mock.data_hora_ciencia = "2025-08-03T10:00:00"
    ciencia_mock.tipo_ciencia = "NORMAL"

    comunicacao_mock.ciencias = [ciencia_mock]

    monkeypatch.setattr(
        service,
        "obter_insumos_tempestividade",
        mock.AsyncMock(
            return_value=([recurso_mock], [comunicacao_mock], acordao_mock, [])
        ),
    )
    monkeypatch.setattr(
        service,
        "obter_data_prazo_tempestiva_por",
        mock.AsyncMock(return_value="20/08/2025"),
    )
    monkeypatch.setattr(
        service,
        "get_formatted_resposta",
        mock.Mock(
            return_value="**Recurso Tempestivo, a data de interposição está dentro do prazo observado.**"
        ),
    )

    monkeypatch.setattr(
        "src.service.tempestividade_service.obter_codigo_tipo_processo",
        mock.AsyncMock(return_value="OUTROS"),
    )

    llm_handler = mock.Mock()
    llm_handler.call_llm_structured_without_event = mock.AsyncMock(
        return_value=mock.Mock(content="SIM<-->Justificativa")
    )
    monkeypatch.setattr(
        service, "verificar_tempestividade_datas", mock.Mock(return_value=True)
    )
    result = await service.processar_tempestividade(
        "proc", "101", "42", "token", llm_handler
    )
    assert "Tempestivo" in result["resposta"]


@pytest.mark.asyncio
async def test_processar_tempestividade_raises_service_exception(monkeypatch):
    service = TempestividadeService()
    monkeypatch.setattr(
        service,
        "obter_insumos_tempestividade",
        mock.AsyncMock(
            side_effect=BusinessException("Erro de negócio", code=NOT_FOUND)
        ),
    )
    llm_handler = mock.Mock()
    with pytest.raises(ServiceException) as excinfo:
        await service.processar_tempestividade(
            "proc", "101", "42", "token", llm_handler
        )
    assert "Erro ao processar tempestividade" in str(excinfo.value)


@pytest.mark.asyncio
async def test_processar_tempestividade_raises_generic_service_exception(monkeypatch):
    service = TempestividadeService()
    monkeypatch.setattr(
        service,
        "obter_insumos_tempestividade",
        mock.AsyncMock(side_effect=Exception("Erro genérico")),
    )
    llm_handler = mock.Mock()
    with pytest.raises(ServiceException) as excinfo:
        await service.processar_tempestividade(
            "proc", "101", "42", "token", llm_handler
        )
    assert "Impossibilidade de obter insumos para a tempestividade" in str(
        excinfo.value
    )
