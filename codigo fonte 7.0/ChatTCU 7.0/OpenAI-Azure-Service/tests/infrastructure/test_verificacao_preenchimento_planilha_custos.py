from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from src.core.agents.tic.nodes.verificacao_preenchimento_planilha_custos import (
    VerificacaoPreenchimentoPlanilhaCustos,
)


def _peca(codigo, ordem):
    return SimpleNamespace(codigo=codigo, numero_ordem_peca=ordem, assunto="a")


@pytest.mark.asyncio
@patch(
    "src.core.agents.tic.nodes.verificacao_preenchimento_planilha_custos.buscar_contato_login"
)
@patch(
    "src.core.agents.tic.nodes.verificacao_preenchimento_planilha_custos.obter_dados_eventos_documento"
)
@patch(
    "src.core.agents.tic.nodes.verificacao_preenchimento_planilha_custos.get_dados_unidades_ate"
)
@patch(
    "src.core.agents.tic.nodes.verificacao_preenchimento_planilha_custos.obter_dados_assinatura_documento"
)
@patch(
    "src.core.agents.tic.nodes.verificacao_preenchimento_planilha_custos.is_documentos_assinados"
)
async def test_verificacao_preenchimento_sem_beneficiario_nas_assinaturas(
    mock_is_ass, mock_assinaturas, mock_unidades, mock_eventos, mock_busca_contato
):
    sse = AsyncMock()
    pecas_list = [_peca("1", 3), _peca("2", 5)]

    state = {
        "is_pecas_processo": True,
        "token": SimpleNamespace(login="u"),
        "ano_exercicio": "2025",
        "nome_beneficiario": "NOME",
        "matricula_beneficiario": "123-0",
        "check_list_validacoes": [],
    }
    mock_assinaturas.return_value = []
    mock_unidades.return_value = [
        SimpleNamespace(model_dump=lambda: {"codigo": "300273"})
    ]
    mock_eventos.return_value = []
    mock_is_ass.return_value = False
    mock_busca_contato.return_value = [{"num_ddd": "61", "num_telefone": "999999999"}]
    instancia = VerificacaoPreenchimentoPlanilhaCustos(sse, pecas_list)
    result = await instancia(state)
    assert any(
        "VERIFICAÇÃO DE ASSINATURA" in i["regra"]
        for i in result["check_list_validacoes"]
    )
    assert result.get("contatos_indicador") == "61999999999"


@pytest.mark.asyncio
@patch(
    "src.core.agents.tic.nodes.verificacao_preenchimento_planilha_custos.buscar_contato_login"
)
@patch(
    "src.core.agents.tic.nodes.verificacao_preenchimento_planilha_custos.obter_dados_assinatura_documento"
)
async def test_verificacao_preenchimento_beneficiario_presente(
    mock_assinaturas, mock_buscar_contato
):
    sse = AsyncMock()
    pecas_list = [_peca("1", 3)]

    assinatura = SimpleNamespace(nome_signatario="BENEF")
    mock_assinaturas.return_value = [assinatura]
    mock_buscar_contato.return_value = [{"num_ddd": "91", "num_telefone": "999999999"}]
    state = {
        "is_pecas_processo": True,
        "token": SimpleNamespace(login="u"),
        "nome_beneficiario": "BENEF",
        "ano_exercicio": "2025",
        "matricula_beneficiario": "123-0",
        "check_list_validacoes": [],
    }
    instancia = VerificacaoPreenchimentoPlanilhaCustos(sse, pecas_list)
    result = await instancia(state)
    assert any(i["atendida"] is True for i in result["check_list_validacoes"])


@pytest.mark.asyncio
@patch(
    "src.core.agents.tic.nodes.verificacao_preenchimento_planilha_custos.obter_dados_assinatura_documento",
    return_value=[],
)
@patch(
    "src.core.agents.tic.nodes.verificacao_preenchimento_planilha_custos.get_dados_unidades_ate",
    return_value=[SimpleNamespace(model_dump=lambda: {"codigo": "300273"})],
)
@patch(
    "src.core.agents.tic.nodes.verificacao_preenchimento_planilha_custos.obter_dados_eventos_documento",
    return_value=[],
)
@patch(
    "src.core.agents.tic.nodes.verificacao_preenchimento_planilha_custos.is_documentos_assinados",
    return_value=True,
)
async def test_verificacao_preenchimento_sem_matricula_adiciona_checklist(*_):
    sse = AsyncMock()
    pecas_list = [_peca("1", 3)]

    state = {
        "is_pecas_processo": True,
        "token": SimpleNamespace(login="u"),
        "nome_beneficiario": "X",
        "ano_exercicio": "2025",
        "check_list_validacoes": [],
    }
    instancia = VerificacaoPreenchimentoPlanilhaCustos(sse, pecas_list)
    result = await instancia(state)
    assert any("Matrícula" in i["explicacao"] for i in result["check_list_validacoes"])
