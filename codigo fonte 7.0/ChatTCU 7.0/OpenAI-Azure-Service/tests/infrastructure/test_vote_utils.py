from unittest.mock import MagicMock, mock_open, patch

import pytest

from src.domain.documento import Documento
from src.domain.enum.vote_example_enum import VotoTipoExemploEnum
from src.infrastructure.lang_graph.state.vote_states import DocumentoVoto
from src.infrastructure.lang_graph.utils.vote_utils import (
    buscar_conteudo_peca_por_tipo,
    filtrar_ultimas_pecas_por_tipo,
    obter_exemplos_de_voto,
    save_graph_image_local,
)


@patch("src.infrastructure.lang_graph.utils.vote_utils.os.path.dirname")
@patch("src.infrastructure.lang_graph.utils.vote_utils.os.path.join")
@patch("builtins.open", new_callable=mock_open)
@patch("src.infrastructure.lang_graph.utils.vote_utils.print")
def test_save_graph_image_local_with_graph(
    mock_print, mock_file_open, mock_join, mock_dirname
):
    """Testa a função save_graph_image_local quando um grafo é fornecido."""
    # Configuração
    mock_dirname.return_value = "/path/to/dir"
    mock_join.return_value = "/path/to/dir/test_graph.png"

    mock_graph = MagicMock()
    mock_mermaid_graph = MagicMock()
    mock_graph.get_graph.return_value = mock_mermaid_graph
    mock_mermaid_graph.draw_mermaid_png.return_value = b"binary_image_data"

    # Execução
    save_graph_image_local(mock_graph, "test_graph.png")

    # Verificações
    mock_dirname.assert_called_once()
    mock_join.assert_called_once_with("/path/to/dir", "test_graph.png")
    mock_file_open.assert_called_once_with("/path/to/dir/test_graph.png", "wb")
    mock_file_open().write.assert_called_once_with(b"binary_image_data")
    mock_print.assert_called_once_with("grafo salvo: /path/to/dir/test_graph.png")


@patch("src.infrastructure.lang_graph.utils.vote_utils.Bcolors.print_bold_red")
def test_save_graph_image_local_without_graph(mock_print_bold_red):
    """Testa a função save_graph_image_local quando nenhum grafo é fornecido."""
    # Execução
    save_graph_image_local(None, "test_graph.png")

    # Verificações
    mock_print_bold_red.assert_called_once_with("Grafo não salvo")


def test_buscar_conteudo_peca_por_tipo_found():
    """Testa a função buscar_conteudo_peca_por_tipo quando o tipo de documento é encontrado."""
    # Configuração
    peca1 = MagicMock()
    peca1.cod_tipo_documento = 1
    peca1.conteudo_peca = "Conteúdo da peça 1"

    peca2 = MagicMock()
    peca2.cod_tipo_documento = 2
    peca2.conteudo_peca = "Conteúdo da peça 2"

    pecas = [peca1, peca2]

    # Execução
    resultado = buscar_conteudo_peca_por_tipo(pecas, 2)

    # Verificações
    assert resultado == "Conteúdo da peça 2"


def test_buscar_conteudo_peca_por_tipo_not_found():
    """Testa a função buscar_conteudo_peca_por_tipo quando o tipo de documento não é encontrado."""
    # Configuração
    peca1 = MagicMock()
    peca1.cod_tipo_documento = 1
    peca1.conteudo_peca = "Conteúdo da peça 1"

    peca2 = MagicMock()
    peca2.cod_tipo_documento = 2
    peca2.conteudo_peca = "Conteúdo da peça 2"

    pecas = [peca1, peca2]

    # Execução
    resultado = buscar_conteudo_peca_por_tipo(pecas, 3)

    # Verificações
    assert resultado is None


def test_obter_exemplos_de_voto():
    """Testa a função obter_exemplos_de_voto."""
    # Execução
    resultado = obter_exemplos_de_voto(
        VotoTipoExemploEnum.VOTO_RECURSO_RECONSIDECAO_FINAL
    )

    # Verificações
    assert "Ao elaborar o voto" in resultado
    assert "Exemplos:" in resultado
    assert isinstance(resultado, str)
    assert resultado.strip() != ""


@pytest.fixture
def mock_documentos():
    """Fixture para criar uma lista de documentos para teste."""
    doc1 = MagicMock(spec=Documento)
    doc1.tipo_documento = "PETIÇÃO"
    doc1.numero_ordem_peca = 1
    doc1.dict.return_value = {
        "codigo": 123,
        "tipo_documento": "PETIÇÃO",
        "numero_ordem_peca": 1,
        "assunto": "Assunto 1",
        "conteudo_peca": "Conteúdo 1",
        "data_hora_juntada": "2023-01-01T00:00:00",
        "quantidade_paginas": 10,
        "codigo_confidencialidade": 0,
        "confidencialidade": "",
        "link_documento": "",
    }

    doc2 = MagicMock(spec=Documento)
    doc2.tipo_documento = "PETIÇÃO"
    doc2.numero_ordem_peca = 2
    doc2.dict.return_value = {
        "codigo": 456,
        "tipo_documento": "PETIÇÃO",
        "numero_ordem_peca": 2,
        "assunto": "Assunto 2",
        "conteudo_peca": "Conteúdo 2",
        "data_hora_juntada": "2023-01-02T00:00:00",
        "quantidade_paginas": 5,
        "codigo_confidencialidade": 0,
        "confidencialidade": "",
        "link_documento": "",
    }

    doc3 = MagicMock(spec=Documento)
    doc3.tipo_documento = "INSTRUÇÃO"
    doc3.numero_ordem_peca = 3
    doc3.dict.return_value = {
        "codigo": 789,
        "tipo_documento": "INSTRUÇÃO",
        "numero_ordem_peca": 3,
        "assunto": "Assunto 3",
        "conteudo_peca": "Conteúdo 3",
        "data_hora_juntada": "2023-01-03T00:00:00",
        "quantidade_paginas": 3,
        "codigo_confidencialidade": 0,
        "confidencialidade": "",
        "link_documento": "",
    }

    return [doc1, doc2, doc3]


def test_filtrar_ultimas_pecas_por_tipo_sem_filtros(mock_documentos):
    """Testa a função filtrar_ultimas_pecas_por_tipo sem filtros de quantidade ou tipo."""
    # Execução
    resultado = filtrar_ultimas_pecas_por_tipo(mock_documentos)

    # Verificações
    assert len(resultado) == 3
    assert all(isinstance(peca, DocumentoVoto) for peca in resultado)
    assert resultado[0].tipo_documento == "PETIÇÃO"
    assert resultado[1].tipo_documento == "PETIÇÃO"
    assert resultado[2].tipo_documento == "INSTRUÇÃO"
    assert all(peca.conteudo_peca == "" for peca in resultado)
    assert all(peca.tipo_documento_equivalente == "" for peca in resultado)


def test_filtrar_ultimas_pecas_por_tipo_com_filtro_tipo(mock_documentos):
    """Testa a função filtrar_ultimas_pecas_por_tipo com filtro de tipo."""
    # Execução
    resultado = filtrar_ultimas_pecas_por_tipo(mock_documentos, tipos=["PETIÇÃO"])

    # Verificações
    assert len(resultado) == 2
    assert all(isinstance(peca, DocumentoVoto) for peca in resultado)
    assert all(peca.tipo_documento == "PETIÇÃO" for peca in resultado)
    assert resultado[0].numero_ordem_peca == 2  # Ordenado em ordem decrescente
    assert resultado[1].numero_ordem_peca == 1


def test_filtrar_ultimas_pecas_por_tipo_com_filtro_quantidade(mock_documentos):
    """Testa a função filtrar_ultimas_pecas_por_tipo com filtro de quantidade."""
    # Execução
    resultado = filtrar_ultimas_pecas_por_tipo(
        mock_documentos, quantidade=1, tipos=["PETIÇÃO", "INSTRUÇÃO"]
    )

    # Verificações
    assert len(resultado) == 2  # 1 de cada tipo
    assert isinstance(resultado[0], DocumentoVoto)
    assert isinstance(resultado[1], DocumentoVoto)
    # Verifica se pegou a peça mais recente (maior número de ordem) de cada tipo
    peticao = next(p for p in resultado if p.tipo_documento == "PETIÇÃO")
    instrucao = next(p for p in resultado if p.tipo_documento == "INSTRUÇÃO")
    assert peticao.numero_ordem_peca == 2
    assert instrucao.numero_ordem_peca == 3


def test_filtrar_ultimas_pecas_por_tipo_tipo_inexistente(mock_documentos):
    """Testa a função filtrar_ultimas_pecas_por_tipo com tipo inexistente."""
    # Execução
    resultado = filtrar_ultimas_pecas_por_tipo(
        mock_documentos, tipos=["TIPO_INEXISTENTE"]
    )

    # Verificações
    assert len(resultado) == 0
