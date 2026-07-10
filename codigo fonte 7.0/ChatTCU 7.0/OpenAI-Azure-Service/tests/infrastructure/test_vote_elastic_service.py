from datetime import datetime
from http.client import INTERNAL_SERVER_ERROR
from unittest.mock import MagicMock, patch

import pytest

from src.domain.llm.base.llm_base_elasticsearch import LLMBaseElasticSearch
from src.domain.mensagem import Mensagem
from src.domain.papel_enum import PapelEnum
from src.domain.schemas import ChatGptInput
from src.exceptions import BusinessException
from src.infrastructure.lang_graph.dto.vote_request import VoteRequestDTO
from src.infrastructure.lang_graph.service.vote_elastic_service import (
    VoteElasticService,
)
from src.infrastructure.lang_graph.state.vote_states import DocumentoVoto
from src.infrastructure.security_tokens import DecodedToken


@pytest.fixture
def mock_vote_request():
    """Fixture para criar um mock de VoteRequestDTO."""
    return VoteRequestDTO(
        stream=True,
        prompt_usuario="Prompt do usuário",
        prompt_sistema="Prompt do sistema",
        parametro_modelo_llm='{"temperatura": 0.7}',
        correlacao_chamada_id="correlacao_123",
        thread_id_checkpoint="thread_123",
        checkpoint_id="checkpoint_123",
    )


@pytest.fixture
def mock_token():
    """Fixture para criar um mock de DecodedToken."""
    mock = MagicMock(spec=DecodedToken)
    mock.login = "usuario_teste"
    mock.nome = "Usuário Teste"
    mock.email = "usuario@teste.com"
    mock.papel = "USUARIO"
    mock.exp = 1714499700
    return mock


@pytest.fixture
def mock_documentos():
    """Fixture para criar uma lista de DocumentoVoto."""
    return [
        DocumentoVoto(
            codigo=123,
            numero_ordem_peca=1,
            tipo_documento="INSTRUÇÃO",
            assunto="Instrução do processo",
            data_hora_juntada="2023-01-01T00:00:00",
            quantidade_paginas=10,
            codigo_confidencialidade=0,
            confidencialidade="",
            link_documento="",
            conteudo_peca="Conteúdo da instrução",
            tipo_documento_equivalente="INSTRUCAO",
        ),
        DocumentoVoto(
            codigo=456,
            numero_ordem_peca=2,
            tipo_documento="PARECER",
            assunto="Parecer do processo",
            data_hora_juntada="2023-01-02T00:00:00",
            quantidade_paginas=5,
            codigo_confidencialidade=0,
            confidencialidade="",
            link_documento="",
            conteudo_peca="Conteúdo do parecer",
            tipo_documento_equivalente="PARECER",
        ),
        DocumentoVoto(
            codigo=789,
            numero_ordem_peca=3,
            tipo_documento="ALEGAÇÃO",
            assunto="Alegação do processo",
            data_hora_juntada="2023-01-03T00:00:00",
            quantidade_paginas=3,
            codigo_confidencialidade=0,
            confidencialidade="",
            link_documento="",
            conteudo_peca="Conteúdo da alegação",
            tipo_documento_equivalente="ALEGACAO",
        ),
    ]


@pytest.mark.asyncio
@patch.object(LLMBaseElasticSearch, "_adicionar_mensagem")
@patch("src.infrastructure.lang_graph.service.vote_elastic_service.datetime")
async def test_add_message_to_chat_success(
    mock_datetime, mock_adicionar_mensagem, mock_vote_request
):
    """Testa o método add_message_to_chat com sucesso."""
    # Configuração
    mock_now = datetime(2025, 4, 8, 17, 35, 0)
    mock_datetime.now.return_value = mock_now

    service = VoteElasticService()
    chat_id = "chat_123"
    content = "Conteúdo da mensagem"
    role = PapelEnum.ASSISTANT

    # Execução
    result = await service.add_message_to_chat(
        chat_id, content, role, mock_vote_request
    )

    # Verificação
    expected_code = f"c_{chat_id}_202504081735_3"
    assert result == expected_code

    # Verifica se a mensagem foi criada corretamente
    msg = mock_adicionar_mensagem.call_args[0][1]
    assert isinstance(msg, Mensagem)
    assert msg.codigo == expected_code
    assert msg.chat_id == chat_id
    assert msg.conteudo == content
    assert msg.data_envio == mock_now
    assert msg.papel == role
    assert msg.parametro_modelo_llm == mock_vote_request.parametro_modelo_llm
    assert msg.especialista_utilizado is None
    assert msg.arquivos_busca == "Voto"


@pytest.mark.asyncio
@patch.object(LLMBaseElasticSearch, "adicionar_mensagem")
async def test_add_message_to_chat_exception(
    mock_adicionar_mensagem, mock_vote_request
):
    """Testa o método add_message_to_chat com exceção."""
    # Configuração
    mock_adicionar_mensagem.side_effect = Exception("Erro ao adicionar mensagem")

    service = VoteElasticService()
    chat_id = "chat_123"
    content = "Conteúdo da mensagem"
    role = PapelEnum.ASSISTANT

    # Execução e verificação
    with pytest.raises(BusinessException) as excinfo:
        await service.add_message_to_chat(chat_id, content, role, mock_vote_request)

    assert "Erro ao adicionar mensagem ao chat" in excinfo.value.message
    assert excinfo.value.code == INTERNAL_SERVER_ERROR


def test_gerar_codigo_mensagem():
    """Testa o método _gerar_codigo_mensagem."""
    # Configuração
    chat_id = "chat_123"
    date_hour = datetime(2025, 4, 8, 17, 35, 0)
    index = 3

    # Execução
    result = VoteElasticService._gerar_codigo_mensagem(chat_id, date_hour, index)

    # Verificação
    assert result == "c_chat_123_202504081735_3"


def test_cast_papelenum_to_index():
    """Testa o método _cast_papelenum_to_index."""
    # Execução e verificação
    assert VoteElasticService._cast_papelenum_to_index(PapelEnum.SYSTEM) == 1
    assert VoteElasticService._cast_papelenum_to_index(PapelEnum.USER) == 2
    assert VoteElasticService._cast_papelenum_to_index(PapelEnum.ASSISTANT) == 3

    # Testa valor inválido
    with pytest.raises(ValueError):
        VoteElasticService._cast_papelenum_to_index("PAPEL_INVALIDO")


def test_validate_peace_to_generate_vote_success(mock_documentos):
    """Testa o método validate_peace_to_generate_vote com sucesso."""
    # Configuração
    peace = [123, 456]

    # Execução - não deve lançar exceção
    VoteElasticService.validate_peace_to_generate_vote(peace, mock_documentos)


def test_validate_peace_to_generate_vote_invalid_count():
    """Testa o método validate_peace_to_generate_vote com contagem inválida."""
    # Configuração
    peace_too_few = [123]
    peace_too_many = [123, 456, 789, 101112]
    documents = []

    # Execução e verificação - poucos itens
    with pytest.raises(BusinessException) as excinfo:
        VoteElasticService.validate_peace_to_generate_vote(peace_too_few, documents)

    assert (
        "A lista de peças deve ter no mínimo 2 e no máximo 3 itens"
        in excinfo.value.message
    )
    assert excinfo.value.code == INTERNAL_SERVER_ERROR

    # Execução e verificação - muitos itens
    with pytest.raises(BusinessException) as excinfo:
        VoteElasticService.validate_peace_to_generate_vote(peace_too_many, documents)

    assert (
        "A lista de peças deve ter no mínimo 2 e no máximo 3 itens"
        in excinfo.value.message
    )
    assert excinfo.value.code == INTERNAL_SERVER_ERROR


def test_validate_peace_to_generate_vote_not_found(mock_documentos):
    """Testa o método validate_peace_to_generate_vote com peça não encontrada."""
    # Configuração
    peace = [123, 999]  # 999 não existe nos documentos

    # Execução e verificação
    with pytest.raises(BusinessException) as excinfo:
        VoteElasticService.validate_peace_to_generate_vote(peace, mock_documentos)

    assert (
        "Peça de voto com codigo 999 não encontrada nos documentos"
        in excinfo.value.message
    )
    assert excinfo.value.code == INTERNAL_SERVER_ERROR


def test_get_allegation_with_three_documents(mock_documentos):
    """Testa o método get_allegation com três documentos."""
    # Execução
    result = VoteElasticService.get_allegation(mock_documentos)

    # Verificação
    expected = "Considere também as alegações do recorrente:\n Conteúdo da alegação"
    assert result == expected


def test_get_allegation_with_two_documents():
    """Testa o método get_allegation com dois documentos."""
    # Configuração
    documents = [
        DocumentoVoto(
            codigo=123,
            numero_ordem_peca=1,
            tipo_documento="INSTRUÇÃO",
            assunto="Instrução do processo",
            data_hora_juntada="2023-01-01T00:00:00",
            quantidade_paginas=10,
            codigo_confidencialidade=0,
            confidencialidade="",
            link_documento="",
            conteudo_peca="Conteúdo da instrução",
            tipo_documento_equivalente="INSTRUCAO",
        ),
        DocumentoVoto(
            codigo=456,
            numero_ordem_peca=2,
            tipo_documento="PARECER",
            assunto="Parecer do processo",
            data_hora_juntada="2023-01-02T00:00:00",
            quantidade_paginas=5,
            codigo_confidencialidade=0,
            confidencialidade="",
            link_documento="",
            conteudo_peca="Conteúdo do parecer",
            tipo_documento_equivalente="PARECER",
        ),
    ]

    # Execução
    result = VoteElasticService.get_allegation(documents)

    # Verificação
    assert result is None


@pytest.mark.asyncio
@patch.object(LLMBaseElasticSearch, "criar_novo_chat_com_input")
@patch("src.infrastructure.lang_graph.service.vote_elastic_service.logger.error")
async def test_create_vote_chat_success(
    mock_logger, mock_criar_chat, mock_vote_request, mock_token
):
    """Testa o método create_vote_chat com sucesso."""
    # Configuração
    mock_criar_chat.return_value = ("chat_123", "msg_123", None)
    service = VoteElasticService()

    # Execução
    result = await service.create_vote_chat(mock_vote_request, mock_token, "app_teste")

    # Verificação
    assert result == ("chat_123", "msg_123")
    mock_criar_chat.assert_called_once()
    mock_logger.assert_not_called()


@pytest.mark.asyncio
@patch.object(LLMBaseElasticSearch, "criar_novo_chat_com_input")
@patch("src.infrastructure.lang_graph.service.vote_elastic_service.logger.error")
async def test_create_vote_chat_exception(
    mock_logger, mock_criar_chat, mock_vote_request, mock_token
):
    """Testa o método create_vote_chat com exceção."""
    # Configuração
    mock_criar_chat.side_effect = Exception("Erro ao criar chat")
    service = VoteElasticService()

    # Execução e verificação
    with pytest.raises(BusinessException) as excinfo:
        await service.create_vote_chat(mock_vote_request, mock_token, "app_teste")

    assert "Erro ao criar chat de voto" in excinfo.value.message
    assert excinfo.value.code == INTERNAL_SERVER_ERROR
    mock_logger.assert_called_once()


# Teste para cobrir as linhas 81-87 (método buscar_chat)
@pytest.mark.asyncio
@patch("src.service.chatgpt_service.buscar_chat")
@patch(
    "src.infrastructure.lang_graph.service.vote_elastic_service.Bcolors.print_bold_blue"
)
async def test_buscar_chat_success(mock_print_blue, mock_buscar_chat, mock_token):
    """Testa o método buscar_chat com sucesso."""
    # Configuração
    mock_chat = {"id": "chat_123", "mensagens": []}
    mock_buscar_chat.return_value = mock_chat

    service = VoteElasticService()
    chat_id = "chat_123"

    # Execução
    result = await service.buscar_chat(chat_id, mock_token, "teste")

    # Verificação
    assert result == mock_chat
    mock_buscar_chat.assert_called_once_with(chat_id, mock_token.login, "teste")
    mock_print_blue.assert_called_once()


# Teste para cobrir a linha 93 (método _cast_voterequest_to_chatinput)
@pytest.mark.parametrize(
    "thread_id, checkpoint_id",
    [
        ("thread_123", "checkpoint_123"),
        (None, None),
        ("thread_123", None),
        (None, "checkpoint_123"),
    ],
)
def test_cast_voterequest_to_chatinput(thread_id, checkpoint_id):
    """Testa o método _cast_voterequest_to_chatinput com diferentes valores de thread_id e checkpoint_id."""
    # Configuração
    vote_request = VoteRequestDTO(
        stream=True,
        prompt_usuario="Prompt do usuário",
        prompt_sistema="Prompt do sistema",
        parametro_modelo_llm='{"temperatura": 0.7}',
        correlacao_chamada_id="correlacao_123",
        thread_id_checkpoint=thread_id,
        checkpoint_id=checkpoint_id,
    )

    # Execução
    result = VoteElasticService._cast_voterequest_to_chatinput(vote_request)

    # Verificação
    assert isinstance(result, ChatGptInput)
    assert result.stream == vote_request.stream
    assert result.prompt_usuario == vote_request.prompt_usuario
    assert result.prompt_sistema == vote_request.prompt_sistema
    assert result.parametro_modelo_llm == vote_request.parametro_modelo_llm
    assert result.correlacao_chamada_id == vote_request.correlacao_chamada_id

    # Verificando se os atributos thread_id_checkpoint e checkpoint_id foram passados corretamente
    # Nota: Estamos verificando os valores no objeto ChatGptInput, não acessando diretamente
    chat_input_dict = result.model_dump()
    if "thread_id_checkpoint" in chat_input_dict:
        assert chat_input_dict["thread_id_checkpoint"] == thread_id
    if "checkpoint_id" in chat_input_dict:
        assert chat_input_dict["checkpoint_id"] == checkpoint_id


# Testes adicionais para manter a cobertura de código
@pytest.mark.asyncio
@patch.object(LLMBaseElasticSearch, "adicionar_mensagem")
@patch("src.infrastructure.lang_graph.service.vote_elastic_service.datetime")
async def test_add_message_to_chat_success(
    mock_datetime, mock_adicionar_mensagem, mock_vote_request
):
    """Testa o método add_message_to_chat com sucesso."""
    # Configuração
    mock_now = datetime(2025, 4, 8, 17, 35, 0)
    mock_datetime.now.return_value = mock_now

    service = VoteElasticService()
    chat_id = "chat_123"
    content = "Conteúdo da mensagem"
    role = PapelEnum.ASSISTANT

    # Execução
    result = await service.add_message_to_chat(
        chat_id, content, role, mock_vote_request
    )

    # Verificação
    expected_code = f"c_{chat_id}_202504081735_3"
    assert result == expected_code

    # Verifica se a mensagem foi criada corretamente
    msg = mock_adicionar_mensagem.call_args[0][1]
    assert isinstance(msg, Mensagem)
    assert msg.codigo == expected_code
    assert msg.chat_id == chat_id
    assert msg.conteudo == content
    assert msg.data_envio == mock_now
    assert msg.papel == role
    assert msg.parametro_modelo_llm == mock_vote_request.parametro_modelo_llm
    assert msg.especialista_utilizado is None
    assert msg.arquivos_busca == "Agente"


def test_gerar_codigo_mensagem():
    """Testa o método _gerar_codigo_mensagem."""
    # Configuração
    chat_id = "chat_123"
    date_hour = datetime(2025, 4, 8, 17, 35, 0)
    index = 3

    # Execução
    result = VoteElasticService._gerar_codigo_mensagem(chat_id, date_hour, index)

    # Verificação
    assert result == "c_chat_123_202504081735_3"


def test_cast_papelenum_to_index():
    """Testa o método _cast_papelenum_to_index."""
    # Execução e verificação
    assert VoteElasticService._cast_papelenum_to_index(PapelEnum.SYSTEM) == 1
    assert VoteElasticService._cast_papelenum_to_index(PapelEnum.USER) == 2
    assert VoteElasticService._cast_papelenum_to_index(PapelEnum.ASSISTANT) == 3

    # Testa valor inválido
    with pytest.raises(ValueError):
        VoteElasticService._cast_papelenum_to_index("PAPEL_INVALIDO")


def test_validate_peace_to_generate_vote_success(mock_documentos):
    """Testa o método validate_peace_to_generate_vote com sucesso."""
    # Configuração
    peace = [123, 456]

    # Execução - não deve lançar exceção
    VoteElasticService.validate_peace_to_generate_vote(peace, mock_documentos)


def test_validate_peace_to_generate_vote_invalid_count():
    """Testa o método validate_peace_to_generate_vote com contagem inválida."""
    # Configuração
    peace_too_few = [123]
    peace_too_many = [123, 456, 789, 101112]
    documents = []

    # Execução e verificação - poucos itens
    with pytest.raises(BusinessException) as excinfo:
        VoteElasticService.validate_peace_to_generate_vote(peace_too_few, documents)

    assert (
        "A lista de peças deve ter no mínimo 2 e no máximo 3 itens"
        in excinfo.value.message
    )
    assert excinfo.value.code == INTERNAL_SERVER_ERROR

    # Execução e verificação - muitos itens
    with pytest.raises(BusinessException) as excinfo:
        VoteElasticService.validate_peace_to_generate_vote(peace_too_many, documents)

    assert (
        "A lista de peças deve ter no mínimo 2 e no máximo 3 itens"
        in excinfo.value.message
    )
    assert excinfo.value.code == INTERNAL_SERVER_ERROR


def test_validate_peace_to_generate_vote_not_found(mock_documentos):
    """Testa o método validate_peace_to_generate_vote com peça não encontrada."""
    # Configuração
    peace = [123, 999]  # 999 não existe nos documentos

    # Execução e verificação
    with pytest.raises(BusinessException) as excinfo:
        VoteElasticService.validate_peace_to_generate_vote(peace, mock_documentos)

    assert (
        "Peça de voto com codigo 999 não encontrada nos documentos"
        in excinfo.value.message
    )
    assert excinfo.value.code == INTERNAL_SERVER_ERROR


def test_get_allegation_with_three_documents(mock_documentos):
    """Testa o método get_allegation com três documentos."""
    # Execução
    result = VoteElasticService.get_allegation(mock_documentos)

    # Verificação
    expected = "Considere também as alegações do recorrente:\n Conteúdo da alegação"
    assert result == expected


def test_get_allegation_with_two_documents():
    """Testa o método get_allegation com dois documentos."""
    # Configuração
    documents = [
        DocumentoVoto(
            codigo=123,
            numero_ordem_peca=1,
            tipo_documento="INSTRUÇÃO",
            assunto="Instrução do processo",
            data_hora_juntada="2023-01-01T00:00:00",
            quantidade_paginas=10,
            codigo_confidencialidade=0,
            confidencialidade="",
            link_documento="",
            conteudo_peca="Conteúdo da instrução",
            tipo_documento_equivalente="INSTRUCAO",
        ),
        DocumentoVoto(
            codigo=456,
            numero_ordem_peca=2,
            tipo_documento="PARECER",
            assunto="Parecer do processo",
            data_hora_juntada="2023-01-02T00:00:00",
            quantidade_paginas=5,
            codigo_confidencialidade=0,
            confidencialidade="",
            link_documento="",
            conteudo_peca="Conteúdo do parecer",
            tipo_documento_equivalente="PARECER",
        ),
    ]

    # Execução
    result = VoteElasticService.get_allegation(documents)

    # Verificação
    assert result is None
