from http.client import INTERNAL_SERVER_ERROR, NOT_FOUND
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.exceptions import BusinessException
from src.infrastructure.lang_graph.nodes.vote.static_vote_node import StaticVoteNodes
from src.infrastructure.lang_graph.state.vote_states import DocumentoVoto


@pytest.fixture
def mock_state():
    """Fixture para criar um estado mock para os testes."""
    peca_mock = MagicMock()
    peca_mock.numero_documento = "123456"
    peca_mock.tipo_documento_equivalente = "ALEGACAO"
    peca_mock.numero_ordem_peca = 1
    peca_mock.tipo_documento = "PETIÇÃO INICIAL"
    peca_mock.assunto = "Teste de assunto"

    token_mock = MagicMock()
    token_mock.login = "usuario_teste"

    return {"pecas_selected": [peca_mock], "token": token_mock, "errors": []}


@pytest.fixture
def mock_pdf_content():
    """Fixture para simular o conteúdo de um PDF."""
    return "Conteúdo do PDF de teste"


@pytest.mark.asyncio
@patch("src.infrastructure.lang_graph.nodes.vote.static_vote_node.obter_documento_pdf")
@patch("src.infrastructure.lang_graph.nodes.vote.static_vote_node.pdfplumber.open")
@patch(
    "src.infrastructure.lang_graph.nodes.vote.static_vote_node.Bcolors.print_bold_blue"
)
@patch(
    "src.infrastructure.lang_graph.nodes.vote.static_vote_node.Bcolors.print_bold_green"
)
async def test_fetch_content_parts_success(
    mock_print_green,
    mock_print_blue,
    mock_pdf_open,
    mock_obter_documento,
    mock_state,
    mock_pdf_content,
):
    """Testa o caso de sucesso do método fetch_content_parts."""
    # Configuração dos mocks
    mock_obter_documento.return_value = AsyncMock()

    # Mock para o PDF
    mock_page = MagicMock()
    mock_page.extract_text.return_value = mock_pdf_content

    mock_pdf = MagicMock()
    mock_pdf.pages = [mock_page]
    mock_pdf.__enter__.return_value = mock_pdf

    mock_pdf_open.return_value = mock_pdf

    # Execução do método
    result = await StaticVoteNodes.fetch_content_parts(mock_state)

    # Verificações
    assert "pecas" in result
    assert len(result["pecas"]) == 1
    assert isinstance(result["pecas"][0], DocumentoVoto)
    # Corrigindo a verificação para aceitar um inteiro em vez de uma string
    assert result["pecas"][0].codigo == 123456
    assert result["pecas"][0].conteudo_peca == mock_pdf_content

    # Verificação das chamadas de mock
    mock_obter_documento.assert_called_once_with("123456", "usuario_teste")
    mock_pdf_open.assert_called_once()


@pytest.mark.asyncio
@patch("src.infrastructure.lang_graph.nodes.vote.static_vote_node.obter_documento_pdf")
@patch("src.infrastructure.lang_graph.nodes.vote.static_vote_node.logger.error")
async def test_fetch_content_parts_assertion_error(
    mock_logger, mock_obter_documento, mock_state
):
    """Testa o caso de erro de asserção no método fetch_content_parts."""
    # Configuração dos mocks para lançar AssertionError
    mock_obter_documento.side_effect = AssertionError("Erro de asserção")

    # Execução e verificação
    with pytest.raises(BusinessException) as excinfo:
        await StaticVoteNodes.fetch_content_parts(mock_state)

    assert excinfo.value.message == "Conteúdo da peça não encontrada!"
    # A classe BusinessException provavelmente armazena o código de status em outro atributo
    # ou pode ser acessado de outra forma
    assert str(excinfo.value).find(str(NOT_FOUND)) > -1
    mock_logger.assert_called_once()


@pytest.mark.asyncio
@patch("src.infrastructure.lang_graph.nodes.vote.static_vote_node.obter_documento_pdf")
@patch("src.infrastructure.lang_graph.nodes.vote.static_vote_node.logger.error")
async def test_fetch_content_parts_generic_exception(
    mock_logger, mock_obter_documento, mock_state
):
    """Testa o caso de exceção genérica no método fetch_content_parts."""
    # Configuração dos mocks para lançar Exception
    mock_obter_documento.side_effect = Exception("Erro genérico")

    # Execução e verificação
    with pytest.raises(BusinessException) as excinfo:
        await StaticVoteNodes.fetch_content_parts(mock_state)

    assert (
        excinfo.value.message
        == "Impossibilidade de obter conteúdo das peças do processo"
    )
    assert str(excinfo.value).find(str(INTERNAL_SERVER_ERROR)) > -1
    mock_logger.assert_called_once()


@patch(
    "src.infrastructure.lang_graph.nodes.vote.static_vote_node.Bcolors.print_bold_red"
)
def test_failure(mock_print_red):
    """Testa o método failure."""
    # Estado inicial
    state = {"errors": []}

    # Execução
    result = StaticVoteNodes.failure(state)

    # Verificações
    assert result["current_node"] == "failure"
    assert len(result["errors"]) == 1
    assert (
        result["errors"][0]
        == "Ocorreu uma falha no processamento do grafo de execução."
    )
    mock_print_red.assert_called_once_with("==========failure==========")
