import json
from unittest.mock import MagicMock, patch

import pytest
from langchain_core.messages import HumanMessage

from src.infrastructure.lang_graph.dto.vote_request import PecaVotoSelectedDTO
from src.infrastructure.lang_graph.nodes.vote.avail_feedback_doc_node import (
    AvailFeedbackDocsNode,
)


@pytest.fixture
def mock_state():
    """Fixture para criar um estado mock para os testes."""
    vote_request = MagicMock()
    vote_request.prompt_usuario = "Prompt inicial"

    return {
        "messages": [],
        "vote_request": vote_request,
    }


@pytest.fixture
def json_str_single():
    """Fixture para criar uma string JSON com um único objeto."""
    return json.dumps(
        {
            "numero_documento": "123456",
            "tipo_documento_equivalente": "ALEGACAO",
            "numero_ordem_peca": 1,
            "tipo_documento": "PETIÇÃO INICIAL",
            "assunto": "Teste de assunto",
        }
    )


@pytest.fixture
def json_str_multiple():
    """Fixture para criar uma string JSON com múltiplos objetos."""
    return json.dumps(
        [
            {
                "numero_documento": "123456",
                "tipo_documento_equivalente": "ALEGACAO",
                "numero_ordem_peca": 1,
                "tipo_documento": "PETIÇÃO INICIAL",
                "assunto": "Teste de assunto 1",
            },
            {
                "numero_documento": "789012",
                "tipo_documento_equivalente": "INSTRUCAO",
                "numero_ordem_peca": 2,
                "tipo_documento": "INSTRUÇÃO",
                "assunto": "Teste de assunto 2",
            },
        ]
    )


@pytest.fixture
def invalid_json_str():
    """Fixture para criar uma string JSON inválida."""
    return json.dumps("string_invalida")


@patch(
    "src.infrastructure.lang_graph.nodes.vote.avail_feedback_doc_node.Bcolors.print_bold_red"
)
@patch(
    "src.infrastructure.lang_graph.nodes.vote.avail_feedback_doc_node.Bcolors.print_bold_blue"
)
def test_call_method(mock_print_blue, mock_print_red, mock_state, json_str_single):
    """Testa o método __call__ da classe AvailFeedbackDocsNode."""
    # Configuração
    node = AvailFeedbackDocsNode(json_str_single)

    # Execução
    result = node(mock_state)

    # Verificações
    assert len(result["messages"]) == 1
    assert isinstance(result["messages"][0], HumanMessage)
    assert result["messages"][0].content == json_str_single
    assert result["vote_request"].prompt_usuario == json_str_single
    assert len(result["pecas_selected"]) == 1
    assert isinstance(result["pecas_selected"][0], PecaVotoSelectedDTO)
    assert (
        result["pecas_selected"][0].numero_documento == 123456
    )  # Corrigido: agora esperamos um inteiro
    assert result["pecas_selected"][0].tipo_documento_equivalente == "ALEGACAO"
    assert result["pecas_selected"][0].numero_ordem_peca == 1

    # Verificação das chamadas de mock
    mock_print_red.assert_called_once_with("==========AvailFeedbackDocsNode==========")


def test_convert_jsonstr_to_peca_votos_selected_single(json_str_single):
    """Testa o método convert_jsonstr_to_peca_votos_selected com um único objeto JSON."""
    # Execução
    result = AvailFeedbackDocsNode.convert_jsonstr_to_peca_votos_selected(
        json_str_single
    )

    # Verificações
    assert isinstance(result, list)
    assert len(result) == 1
    assert isinstance(result[0], PecaVotoSelectedDTO)
    assert result[0].numero_documento == 123456  # Corrigido: agora esperamos um inteiro
    assert result[0].tipo_documento_equivalente == "ALEGACAO"
    assert result[0].numero_ordem_peca == 1
    assert result[0].tipo_documento == "PETIÇÃO INICIAL"
    assert result[0].assunto == "Teste de assunto"


def test_convert_jsonstr_to_peca_votos_selected_multiple(json_str_multiple):
    """Testa o método convert_jsonstr_to_peca_votos_selected com múltiplos objetos JSON."""
    # Execução
    result = AvailFeedbackDocsNode.convert_jsonstr_to_peca_votos_selected(
        json_str_multiple
    )

    # Verificações
    assert isinstance(result, list)
    assert len(result) == 2
    assert isinstance(result[0], PecaVotoSelectedDTO)
    assert result[0].numero_documento == 123456
    assert result[0].tipo_documento_equivalente == "ALEGACAO"
    assert result[0].numero_ordem_peca == 1
    assert result[0].tipo_documento == "PETIÇÃO INICIAL"
    assert result[0].assunto == "Teste de assunto 1"

    assert isinstance(result[1], PecaVotoSelectedDTO)
    assert result[1].numero_documento == 789012
    assert result[1].tipo_documento_equivalente == "INSTRUCAO"
    assert result[1].numero_ordem_peca == 2
    assert result[1].tipo_documento == "INSTRUÇÃO"
    assert result[1].assunto == "Teste de assunto 2"


def test_convert_jsonstr_to_peca_votos_selected_invalid(invalid_json_str):
    """Testa o método convert_jsonstr_to_peca_votos_selected com JSON inválido."""
    # Execução e verificação
    with pytest.raises(ValueError) as excinfo:
        AvailFeedbackDocsNode.convert_jsonstr_to_peca_votos_selected(invalid_json_str)

    assert "Formato JSON inválido" in str(excinfo.value)


def test_init_method():
    """Testa o método __init__ da classe AvailFeedbackDocsNode."""
    # Execução
    prompt = "Teste de prompt"
    node = AvailFeedbackDocsNode(prompt)

    # Verificação
    assert node.new_prompt == prompt
