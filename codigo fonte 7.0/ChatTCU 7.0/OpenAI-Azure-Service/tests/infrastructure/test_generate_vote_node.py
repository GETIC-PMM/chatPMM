from http.client import INTERNAL_SERVER_ERROR
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.domain.papel_enum import PapelEnum
from src.exceptions import BusinessException
from src.infrastructure.lang_graph.dto.vote_request import (
    TipoDocumentoEquivalenteEnum,
    VoteRequestDTO,
)
from src.infrastructure.lang_graph.nodes.vote.generate_vote_node import GenerateVoteNode
from src.infrastructure.lang_graph.service.vote_elastic_service import (
    VoteElasticService,
)
from src.infrastructure.lang_graph.state.vote_states import DocumentoVoto
from src.infrastructure.lang_graph.utils.llm_streams_utils import LLMHandler


@pytest.fixture
def mock_llm_handler():
    """Fixture para criar um mock do LLMHandler."""
    mock_handler = MagicMock(spec=LLMHandler)
    mock_handler.call_llm_response = AsyncMock()
    mock_sse = MagicMock()
    mock_sse.send_start_step = AsyncMock()
    mock_sse.send_metadata_as_done = AsyncMock()
    mock_sse.send_end_step = AsyncMock()
    mock_handler.get_sse_handle.return_value = mock_sse
    return mock_handler


@pytest.fixture
def mock_vote_elastic_service():
    """Fixture para criar um mock do VoteElasticService."""
    mock_service = MagicMock(spec=VoteElasticService)
    mock_service.add_message_to_chat = AsyncMock(return_value="msg_code_123")
    return mock_service


@pytest.fixture
def mock_documento_instrucao():
    """Fixture para criar um mock de DocumentoVoto do tipo INSTRUCAO."""
    return DocumentoVoto(
        codigo=123456,
        numero_ordem_peca=1,
        tipo_documento="INSTRUÇÃO",
        assunto="Instrução do processo",
        data_hora_juntada="2023-01-01T00:00:00",
        quantidade_paginas=10,
        codigo_confidencialidade=0,
        confidencialidade="",
        link_documento="",
        conteudo_peca="Conteúdo da instrução",
        tipo_documento_equivalente=TipoDocumentoEquivalenteEnum.INSTRUCAO,
    )


@pytest.fixture
def mock_documento_parecer():
    """Fixture para criar um mock de DocumentoVoto do tipo PARECER."""
    return DocumentoVoto(
        codigo=123457,
        numero_ordem_peca=2,
        tipo_documento="PARECER",
        assunto="Parecer do processo",
        data_hora_juntada="2023-01-02T00:00:00",
        quantidade_paginas=5,
        codigo_confidencialidade=0,
        confidencialidade="",
        link_documento="",
        conteudo_peca="Conteúdo do parecer",
        tipo_documento_equivalente=TipoDocumentoEquivalenteEnum.PARECER,
    )


@pytest.fixture
def mock_documento_alegacao():
    """Fixture para criar um mock de DocumentoVoto do tipo ALEGACAO."""
    return DocumentoVoto(
        codigo=123458,
        numero_ordem_peca=3,
        tipo_documento="ALEGAÇÃO",
        assunto="Alegação do processo",
        data_hora_juntada="2023-01-03T00:00:00",
        quantidade_paginas=3,
        codigo_confidencialidade=0,
        confidencialidade="",
        link_documento="",
        conteudo_peca="Conteúdo da alegação",
        tipo_documento_equivalente=TipoDocumentoEquivalenteEnum.ALEGACAO,
    )


@pytest.fixture
def mock_documento_exame_admissibilidade():
    """Fixture para criar um mock de DocumentoVoto do tipo DESPACHO_ADMISSIBILIDADE."""
    return DocumentoVoto(
        codigo=123458,
        numero_ordem_peca=3,
        tipo_documento="DESPACHO_ADMISSIBILIDADE",
        assunto="Exame de admissibilidade do processo",
        data_hora_juntada="2023-01-03T00:00:00",
        quantidade_paginas=3,
        codigo_confidencialidade=0,
        confidencialidade="",
        link_documento="",
        conteudo_peca="Conteúdo da Exame",
        tipo_documento_equivalente=TipoDocumentoEquivalenteEnum.DESPACHO_ADMISSIBILIDADE,
    )


@pytest.fixture
def mock_documento_decisao_condenatoria():
    """Fixture para criar um mock de DocumentoVoto do tipo DECISAO_CONDENATORIA."""
    return DocumentoVoto(
        codigo=123458,
        numero_ordem_peca=3,
        tipo_documento="DECISAO_CONDENATORIA",
        assunto="Decisão condenatória do processo",
        data_hora_juntada="2023-01-03T00:00:00",
        quantidade_paginas=3,
        codigo_confidencialidade=0,
        confidencialidade="",
        link_documento="",
        conteudo_peca="Decisão condenatória",
        tipo_documento_equivalente=TipoDocumentoEquivalenteEnum.DECISAO_CONDENATORIA,
    )


@pytest.fixture
def mock_documento_outras_informacoes():
    """Fixture para criar um mock de DocumentoVoto do tipo OUTRAS_INFORMACOES."""
    return DocumentoVoto(
        codigo=123458,
        numero_ordem_peca=3,
        tipo_documento="DECISAO_CONDENATORIA",
        assunto="Decisão condenatória do processo",
        data_hora_juntada="2023-01-03T00:00:00",
        quantidade_paginas=3,
        codigo_confidencialidade=0,
        confidencialidade="",
        link_documento="",
        conteudo_peca="Decisão condenatória",
        tipo_documento_equivalente=TipoDocumentoEquivalenteEnum.OUTRAS_INFORMACOES,
    )


@pytest.fixture
def mock_documento_embargo_relatorio():
    """Fixture para criar um mock de DocumentoVoto do tipo EMBARGO_RELATORIO."""
    return DocumentoVoto(
        codigo=123458,
        numero_ordem_peca=3,
        tipo_documento="EMBARGO_RELATORIO",
        assunto="Relátório do Acórdão",
        data_hora_juntada="2023-01-03T00:00:00",
        quantidade_paginas=3,
        codigo_confidencialidade=0,
        confidencialidade="",
        link_documento="",
        conteudo_peca="Relatório (Acórdão) mock",
        tipo_documento_equivalente=TipoDocumentoEquivalenteEnum.EMBARGO_RELATORIO,
    )


@pytest.fixture
def mock_documento_embargo_acordao():
    """Fixture para criar um mock de DocumentoVoto do tipo EMBARGO_ACORDAO."""
    return DocumentoVoto(
        codigo=123458,
        numero_ordem_peca=3,
        tipo_documento="EMBARGO_ACORDAO",
        assunto="Acórdão nº xxxxx",
        data_hora_juntada="2023-01-03T00:00:00",
        quantidade_paginas=3,
        codigo_confidencialidade=0,
        confidencialidade="",
        link_documento="",
        conteudo_peca="Acórdão mock",
        tipo_documento_equivalente=TipoDocumentoEquivalenteEnum.EMBARGO_ACORDAO,
    )


@pytest.fixture
def mock_documento_embargo_voto():
    """Fixture para criar um mock de DocumentoVoto do tipo EMBARGO_VOTO."""
    return DocumentoVoto(
        codigo=123458,
        numero_ordem_peca=3,
        tipo_documento="EMBARGO_VOTO",
        assunto="Voto Acórdão",
        data_hora_juntada="2023-01-03T00:00:00",
        quantidade_paginas=3,
        codigo_confidencialidade=0,
        confidencialidade="",
        link_documento="",
        conteudo_peca="Voto (Acórdão) mock",
        tipo_documento_equivalente=TipoDocumentoEquivalenteEnum.EMBARGO_VOTO,
    )


@pytest.fixture
def mock_documento_embargo_recurso():
    """Fixture para criar um mock de DocumentoVoto do tipo EMBARGO_RECURSO."""
    return DocumentoVoto(
        codigo=123458,
        numero_ordem_peca=3,
        tipo_documento="EMBARGO_RECURSO",
        assunto="Recurso inicial de peça de embargo de declaração",
        data_hora_juntada="2023-01-03T00:00:00",
        quantidade_paginas=3,
        codigo_confidencialidade=0,
        confidencialidade="",
        link_documento="",
        conteudo_peca="Voto (Acórdão) mock",
        tipo_documento_equivalente=TipoDocumentoEquivalenteEnum.EMBARGO_RECURSO,
    )


@pytest.fixture
def mock_vote_request_voto():
    """Fixture para criar um mock de VoteRequestDTO."""
    return VoteRequestDTO(
        stream=True,
        prompt_usuario="Prompt do usuário",
        prompt_sistema="Prompt do sistema",
        parametro_modelo_llm='{"temperatura": 0.7}',
        correlacao_chamada_id="correlacao_123",
        thread_id_checkpoint="thread_123",
        checkpoint_id="checkpoint_123",
        tipo_geracao="VOTO",
    )


@pytest.fixture
def mock_state(
    mock_documento_instrucao,
    mock_documento_parecer,
    mock_documento_alegacao,
    mock_vote_request_voto,
):
    """Fixture para criar um estado mock para os testes."""

    return {
        "chat_id": "chat_123",
        "pecas": [
            mock_documento_instrucao,
            mock_documento_parecer,
            mock_documento_alegacao,
        ],
        "vote_request": mock_vote_request_voto,
        "stream": True,
        "nome_relator": "Relator Teste",
    }


@pytest.mark.asyncio
@patch("src.infrastructure.lang_graph.nodes.vote.generate_vote_node.VoteElasticService")
@patch(
    "src.infrastructure.lang_graph.nodes.vote.generate_vote_node.Bcolors.print_bold_red"
)
@patch(
    "src.infrastructure.lang_graph.nodes.vote.generate_vote_node.obter_exemplos_de_voto"
)
async def test_generate_vote_node_success(
    mock_obter_exemplos,
    mock_print_red,
    MockVoteElasticService,
    mock_llm_handler,
    mock_state,
    mock_vote_elastic_service,
    mock_vote_request_voto,
):
    """Testa o caso de sucesso do método __call__."""
    # Configuração dos mocks
    MockVoteElasticService.return_value = mock_vote_elastic_service
    mock_obter_exemplos.return_value = "Exemplo de voto"
    mock_llm_handler.call_llm_response.return_value = (
        "Voto gerado pelo LLM",
        None,
        None,
        None,
    )

    # Criação da instância e execução
    node = GenerateVoteNode(mock_llm_handler)
    result = await node(mock_state)

    # Verificações
    mock_print_red.assert_called_once_with("==========GenerateVoteNode==========")
    mock_llm_handler.get_sse_handle().send_start_step.assert_called_once()
    mock_llm_handler.call_llm_response.assert_called_once()
    mock_vote_elastic_service.add_message_to_chat.assert_called_once_with(
        chat_id="chat_123",
        content="Voto gerado pelo LLM",
        role=PapelEnum.ASSISTANT,
        vote_request=mock_vote_request_voto,
        raciocionio_content=None,
    )
    mock_llm_handler.get_sse_handle().send_metadata_as_done.assert_called_once()
    mock_llm_handler.get_sse_handle().send_end_step.assert_called_once()


@pytest.mark.asyncio
@patch("src.infrastructure.lang_graph.nodes.vote.generate_vote_node.VoteElasticService")
@patch(
    "src.infrastructure.lang_graph.nodes.vote.generate_vote_node.Bcolors.print_bold_red"
)
async def test_generate_vote_node_no_instrucao(
    mock_print_red,
    MockVoteElasticService,
    mock_llm_handler,
    mock_documento_parecer,
    mock_documento_alegacao,
    mock_vote_request_voto,
):
    """Testa o caso em que não há peças de instrução."""
    # Estado sem peças de instrução
    state = {
        "chat_id": "chat_123",
        "pecas": [mock_documento_parecer, mock_documento_alegacao],
        "vote_request": mock_vote_request_voto,
        "stream": True,
    }

    # Criação da instância
    node = GenerateVoteNode(mock_llm_handler)

    # Execução e verificação
    with pytest.raises(BusinessException) as excinfo:
        await node(state)

    # A mensagem original é modificada pelo método _handle_exception
    assert (
        excinfo.value.message
        == "Impossibilidade de gerar resposta: [Erro 500] É necessário informar ao menos 1 instrução"
    )
    mock_print_red.assert_called_once_with("==========GenerateVoteNode==========")


@pytest.mark.asyncio
@patch("src.infrastructure.lang_graph.nodes.vote.generate_vote_node.VoteElasticService")
@patch(
    "src.infrastructure.lang_graph.nodes.vote.generate_vote_node.Bcolors.print_bold_red"
)
@patch(
    "src.infrastructure.lang_graph.nodes.vote.generate_vote_node.obter_exemplos_de_voto"
)
@patch("src.infrastructure.lang_graph.nodes.vote.generate_vote_node.logger.error")
async def test_generate_vote_node_business_exception(
    mock_logger,
    mock_obter_exemplos,
    mock_print_red,
    MockVoteElasticService,
    mock_llm_handler,
    mock_state,
):
    """Testa o caso em que ocorre uma BusinessException durante a execução."""
    # Configuração dos mocks
    mock_llm_handler.call_llm_response.side_effect = BusinessException(
        "Erro ao chamar LLM", INTERNAL_SERVER_ERROR
    )
    mock_obter_exemplos.return_value = "Exemplo de voto"

    # Criação da instância
    node = GenerateVoteNode(mock_llm_handler)

    # Execução e verificação
    with pytest.raises(BusinessException) as excinfo:
        await node(mock_state)

    assert (
        excinfo.value.message
        == "Impossibilidade de gerar resposta: [Erro 500] Erro ao chamar LLM"
    )
    mock_print_red.assert_called_once_with("==========GenerateVoteNode==========")
    mock_logger.assert_called_once()


@pytest.mark.asyncio
@patch(
    "src.infrastructure.lang_graph.nodes.vote.generate_vote_node.build_msgs_sys_user_prompt"
)
async def test_build_final_prompt(mock_build_msgs, mock_llm_handler, mock_state):
    """Testa o método _build_final_prompt."""
    # Configuração
    node = GenerateVoteNode(mock_llm_handler)
    prompt_pecas = "Prompt com as peças"

    # Execução
    node._build_final_prompt(prompt_pecas, mock_state)

    msg = "Não precisa colocar nenhuma pessoa no final do documento como signatário. Nem a data da decisão."
    # Verificação
    mock_build_msgs.assert_called_once_with(
        content_system=msg,
        content_human=prompt_pecas,
    )


def test_extract_filtered_pecas(
    mock_documento_instrucao,
    mock_documento_parecer,
    mock_documento_alegacao,
    mock_documento_exame_admissibilidade,
    mock_documento_decisao_condenatoria,
    mock_documento_outras_informacoes,
    mock_documento_embargo_acordao,
    mock_documento_embargo_recurso,
    mock_documento_embargo_voto,
    mock_documento_embargo_relatorio,
    mock_llm_handler,
):
    """Testa o método _extract_filtered_pecas."""
    # Configuração
    node = GenerateVoteNode(mock_llm_handler)
    pecas = [
        mock_documento_instrucao,
        mock_documento_parecer,
        mock_documento_alegacao,
        mock_documento_exame_admissibilidade,
        mock_documento_decisao_condenatoria,
        mock_documento_outras_informacoes,
        mock_documento_embargo_acordao,
        mock_documento_embargo_recurso,
        mock_documento_embargo_voto,
        mock_documento_embargo_relatorio,
    ]

    # Execução
    (
        pecas_instrucao,
        pecas_posicionamento,
        pecas_alegacao,
        pecas_exame_admissibilidade,
        pecas_decisao_condenatoria,
        pecas_outras_informacoes,
        pecas_embargo_acordao,
        pecas_embargo_relatorio,
        pecas_embargo_voto,
        pecas_embargo_recurso,
    ) = node._extract_filtered_pecas(pecas)

    # Verificação
    assert len(pecas_instrucao) == 1
    assert len(pecas_posicionamento) == 1
    assert len(pecas_alegacao) == 1
    assert len(pecas_exame_admissibilidade) == 1
    assert len(pecas_decisao_condenatoria) == 1
    assert len(pecas_outras_informacoes) == 1
    assert len(pecas_embargo_acordao) == 1
    assert len(pecas_embargo_relatorio) == 1
    assert len(pecas_embargo_voto) == 1
    assert len(pecas_embargo_recurso) == 1

    assert (
        pecas_instrucao[0].tipo_documento_equivalente
        == TipoDocumentoEquivalenteEnum.INSTRUCAO
    )
    assert (
        pecas_posicionamento[0].tipo_documento_equivalente
        == TipoDocumentoEquivalenteEnum.PARECER
    )
    assert (
        pecas_alegacao[0].tipo_documento_equivalente
        == TipoDocumentoEquivalenteEnum.ALEGACAO
    )
    assert (
        pecas_exame_admissibilidade[0].tipo_documento_equivalente
        == TipoDocumentoEquivalenteEnum.DESPACHO_ADMISSIBILIDADE
    )
    assert (
        pecas_decisao_condenatoria[0].tipo_documento_equivalente
        == TipoDocumentoEquivalenteEnum.DECISAO_CONDENATORIA
    )
    assert (
        pecas_outras_informacoes[0].tipo_documento_equivalente
        == TipoDocumentoEquivalenteEnum.OUTRAS_INFORMACOES
    )


def test_format_peca(mock_documento_instrucao, mock_llm_handler):
    """Testa o método _format_peca."""
    # Configuração
    node = GenerateVoteNode(mock_llm_handler)

    # Execução
    result = node._format_peca(mock_documento_instrucao)

    # Verificação
    expected = "Peça nº 1 - INSTRUÇÃO - Instrução do processo\n Conteúdo da instrução"
    assert result == expected


@pytest.mark.asyncio
@patch(
    "src.infrastructure.lang_graph.nodes.vote.generate_vote_node.obter_exemplos_de_voto"
)
async def test_build_prompt_pecas(
    mock_obter_exemplos,
    mock_documento_instrucao,
    mock_documento_parecer,
    mock_documento_alegacao,
    mock_documento_exame_admissibilidade,
    mock_documento_decisao_condenatoria,
    mock_documento_outras_informacoes,
    mock_llm_handler,
    mock_vote_request_voto,
):
    """Testa o método _build_prompt_pecas."""
    # Configuração
    node = GenerateVoteNode(mock_llm_handler)
    mock_obter_exemplos.return_value = "Exemplo de voto"

    # Execução
    result = node._build_prompt_pecas_comum(
        [mock_documento_instrucao],
        [mock_documento_parecer],
        [mock_documento_alegacao],
        [mock_documento_exame_admissibilidade],
        [mock_documento_decisao_condenatoria],
        [mock_documento_outras_informacoes],
        mock_vote_request_voto,
    )

    # Verificação
    # assert (
    #     "Favor elaborar voto de recurso de reconsideração correspondente à instrução abaixo"
    #     in result
    # )
    assert "O MPTCU, posicionou-se nos seguintes termos" in result
    assert "Exemplo de voto" in result


@pytest.mark.asyncio
async def test_add_response_message_to_chat(
    mock_llm_handler, mock_vote_elastic_service, mock_state, mock_vote_request_voto
):
    """Testa o método _add_response_message_to_chat."""
    # Configuração
    node = GenerateVoteNode(mock_llm_handler)
    content_resp = "Conteúdo da resposta"

    # Execução
    result = await node._add_response_message_to_chat(
        mock_state, content_resp, mock_vote_elastic_service
    )

    # Verificação
    assert result == "msg_code_123"
    mock_vote_elastic_service.add_message_to_chat.assert_called_once_with(
        chat_id="chat_123",
        content=content_resp,
        role=PapelEnum.ASSISTANT,
        vote_request=mock_vote_request_voto,
        raciocionio_content=None,
    )


def test_handle_exception(mock_llm_handler):
    """Testa o método _handle_exception."""
    # Configuração
    node = GenerateVoteNode(mock_llm_handler)
    be = BusinessException("Erro original", INTERNAL_SERVER_ERROR)

    # Execução e verificação
    with pytest.raises(BusinessException) as excinfo:
        node._handle_exception(be)

    assert (
        excinfo.value.message
        == "Impossibilidade de gerar resposta: [Erro 500] Erro original"
    )


@patch(
    "src.infrastructure.lang_graph.nodes.vote.generate_vote_node.obter_exemplos_de_voto"
)
def test_build_prompt_pecas_embargo_declaracao(
    self,
    mock_documento_embargo_acordao,
    mock_documento_embargo_recurso,
    mock_documento_embargo_voto,
    mock_documento_embargo_relatorio,
    mock_llm_handler,
):
    node = GenerateVoteNode(mock_llm_handler)

    prompt = node._build_prompt_pecas_embargo_declaracao(
        pecas_embargo_acordao=[mock_documento_embargo_acordao],
        pecas_embargo_recurso=[mock_documento_embargo_recurso],
        pecas_embargo_voto=[mock_documento_embargo_voto],
        pecas_embargo_relatorio=[mock_documento_embargo_relatorio],
    )

    assert node._format_peca(mock_documento_embargo_acordao) in prompt
    assert node._format_peca(mock_documento_embargo_recurso) in prompt
    assert node._format_peca(mock_documento_embargo_voto) in prompt
    assert node._format_peca(mock_documento_embargo_relatorio) in prompt
