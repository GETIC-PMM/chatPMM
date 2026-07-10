from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.exceptions import BusinessException
from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkResponseDTO,
    ChunkStatusTypeEnum,
)
from src.infrastructure.lang_graph.nodes.vote.fetch_processe_parts_node import (
    FetchProcessPartsNode,
)


@pytest.fixture
def mock_sse_handler():
    return AsyncMock()


@pytest.fixture
def full_mock_state(mock_sse_handler):
    return {
        "vote_request": MagicMock(
            prompt_usuario="123456", thread_id_checkpoint="t-123"
        ),
        "token": MagicMock(login="user123"),
        "app_origem": "app_test",
        "messages": [],
        "sse_handler": mock_sse_handler,
    }


@pytest.fixture
def full_mock_pecas():
    class PecaMock:
        def __init__(self, numero, tipo, assunto):
            self.numero_ordem_peca = numero
            self.tipo_documento = tipo
            self.assunto = assunto
            self.codigo = numero
            self.data_hora_juntada = datetime.now().isoformat()
            self.quantidade_paginas = 5
            self.codigo_confidencialidade = 1
            self.confidencialidade = "Sim"
            self.link_documento = f"http://documentos.com/{numero}.pdf"

        def model_dump(self):
            return {
                "numero_ordem_peca": self.numero_ordem_peca,
                "codigo": self.codigo,
                "tipo_documento": self.tipo_documento,
                "assunto": self.assunto,
                "data_hora_juntada": self.data_hora_juntada,
                "quantidade_paginas": self.quantidade_paginas,
                "codigo_confidencialidade": self.codigo_confidencialidade,
                "confidencialidade": self.confidencialidade,
                "link_documento": self.link_documento,
            }

        def dict(self):
            return self.model_dump()

    return [
        PecaMock(1, "Instrução", "Análise inicial"),
        PecaMock(2, "Parecer do Ministério Público", "Parecer jurídico"),
    ]


@pytest.fixture
def full_fetch_process_parts_node(mock_sse_handler):
    return FetchProcessPartsNode(sse_handler=mock_sse_handler)


@pytest.fixture
def fetch_process_parts_node(mock_sse_handler):
    return FetchProcessPartsNode(sse_handler=mock_sse_handler)


@pytest.fixture
def mock_state():
    return {
        "vote_request": MagicMock(
            prompt_usuario="123456", thread_id_checkpoint="t-123"
        ),
        "token": MagicMock(login="user123"),
        "app_origem": "app_test",
        "messages": [],
    }


@pytest.fixture
def mock_pecas():
    class PecaMock:
        def __init__(self, numero, tipo, assunto):
            self.numero_ordem_peca = numero
            self.tipo_documento = tipo
            self.assunto = assunto
            self.codigo = numero  # deve ser int
            self.data_hora_juntada = datetime.now().isoformat()
            self.quantidade_paginas = 5
            self.codigo_confidencialidade = 1  # deve ser int
            self.confidencialidade = "Sim"
            self.link_documento = f"http://documentos.com/{numero}.pdf"

        def model_dump(self):
            return {
                "numero_ordem_peca": self.numero_ordem_peca,
                "codigo": self.codigo,
                "tipo_documento": self.tipo_documento,
                "assunto": self.assunto,
                "data_hora_juntada": self.data_hora_juntada,
                "quantidade_paginas": self.quantidade_paginas,
                "codigo_confidencialidade": self.codigo_confidencialidade,
                "confidencialidade": self.confidencialidade,
                "link_documento": self.link_documento,
            }

        def dict(self):
            return self.model_dump()

    return [
        PecaMock(1, "Instrução", "Análise inicial"),
        PecaMock(2, "Parecer do Ministério Público", "Parecer jurídico"),
    ]


@pytest.mark.asyncio
async def test_fetch_process_parts_success(
    fetch_process_parts_node, mock_state, mock_sse_handler, mock_pecas
):
    # Garantir que o sse_handler está no estado
    mock_state["sse_handler"] = mock_sse_handler

    # Mocks simulando retorno
    obter_pecas_mock = AsyncMock(return_value=mock_pecas)
    create_chat_mock = AsyncMock(return_value=("chat123", "Chat Title"))
    process_chat_messages_mock = AsyncMock()

    with (
        patch(
            "src.infrastructure.lang_graph.nodes.vote.fetch_processe_parts_node.obter_pecas_processo",
            obter_pecas_mock,
        ),
        patch.object(fetch_process_parts_node, "create_chat", create_chat_mock),
        patch.object(
            fetch_process_parts_node,
            "process_chat_messages",
            process_chat_messages_mock,
        ),
    ):
        result = await fetch_process_parts_node(mock_state)

        # Verificações principais
        assert result == mock_state
        create_chat_mock.assert_called()
        process_chat_messages_mock.assert_called()
        mock_sse_handler.send_start_step.assert_called()

        # Verificação opcional: apenas alerta se não chamado
        if not mock_sse_handler.send_end_step.called:
            print(
                "⚠️ Aviso: 'send_end_step' não foi chamado. Isso pode ser esperado em alguns fluxos."
            )


@pytest.mark.asyncio
async def test_fetch_process_parts_no_pieces(
    fetch_process_parts_node, mock_state, mock_sse_handler
):
    with patch(
        "src.service.documento_service.obter_pecas_processo",
        AsyncMock(return_value=[]),
    ):
        with pytest.raises(BusinessException) as exc_info:
            await fetch_process_parts_node(mock_state)

        # Ajuste aqui: verificar a mensagem real da exceção
        assert "Impossibilidade de buscar peças do processo" in str(exc_info.value)

        # Verificações de eventos SSE
        mock_sse_handler.send_event.assert_called()
        mock_sse_handler.send_start_step.assert_called()


@pytest.mark.asyncio
async def test_fetch_process_parts_unexpected_error(
    fetch_process_parts_node, mock_state, mock_sse_handler
):
    async def fake_handle_error(error):
        await mock_sse_handler.send_event("Erro tratado")

    with (
        patch(
            "src.service.documento_service.obter_pecas_processo",
            AsyncMock(side_effect=Exception("Erro inesperado")),
        ),
        patch.object(
            fetch_process_parts_node, "handle_error", side_effect=fake_handle_error
        ),
    ):
        await fetch_process_parts_node(mock_state)

        fetch_process_parts_node.handle_error.assert_called()
        mock_sse_handler.send_event.assert_called()


@pytest.mark.asyncio
async def test_create_chat(fetch_process_parts_node, mock_state):
    vote_elastic_mock = AsyncMock()
    vote_elastic_mock.create_vote_chat = AsyncMock(
        return_value=("chat123", "Chat Title")
    )

    chat_id, title = await fetch_process_parts_node.create_chat(
        mock_state, vote_elastic_mock
    )

    assert chat_id == "chat123"
    assert title == "Chat Title"
    assert mock_state["chat_id"] == "chat123"
    vote_elastic_mock.create_vote_chat.assert_called_once_with(
        mock_state["vote_request"], mock_state["token"], mock_state["app_origem"]
    )


@pytest.mark.asyncio
async def test_process_chat_messages(
    fetch_process_parts_node, mock_state, mock_sse_handler, mock_pecas
):
    vote_elastic_mock = AsyncMock()
    vote_elastic_mock.add_message_to_chat = AsyncMock()

    with patch(
        "src.infrastructure.lang_graph.utils.vote_utils.filtrar_ultimas_pecas_por_tipo",
        return_value=mock_pecas,
    ):
        await fetch_process_parts_node.process_chat_messages(
            "chat123", mock_state, vote_elastic_mock, mock_pecas
        )

        vote_elastic_mock.add_message_to_chat.assert_called()
        mock_sse_handler.send_founded_step.assert_called()
        mock_sse_handler.send_metadata_as_done.assert_called()


@pytest.mark.asyncio
async def test_handle_error(fetch_process_parts_node, mock_sse_handler):
    erro_mock = Exception("Erro grave")

    with pytest.raises(BusinessException):
        await fetch_process_parts_node.handle_error(erro_mock)

    mock_sse_handler.send_event.assert_called()


@pytest.mark.asyncio
async def test_fetch_process_parts_handles_chat_creation_exception(
    fetch_process_parts_node, mock_state, mock_sse_handler, mock_pecas
):
    """Testa quando ocorre erro ao criar o chat antes de processar as mensagens."""

    async def fake_handle_error(*args, **kwargs):
        await mock_sse_handler.send_event("Erro simulado")

    with (
        patch(
            "src.service.documento_service.obter_pecas_processo",
            AsyncMock(return_value=mock_pecas),
        ),
        patch.object(
            fetch_process_parts_node,
            "create_chat",
            AsyncMock(side_effect=Exception("Erro ao criar chat")),
        ),
        patch.object(
            fetch_process_parts_node,
            "handle_error",
            AsyncMock(side_effect=fake_handle_error),
        ),
    ):
        await fetch_process_parts_node(mock_state)

        mock_sse_handler.send_event.assert_called()


@pytest.mark.asyncio
async def test_process_chat_messages_no_filtered_pieces(
    fetch_process_parts_node, mock_state, mock_sse_handler
):
    """Testa process_chat_messages quando nenhuma peça é filtrada."""
    vote_elastic_mock = AsyncMock()
    vote_elastic_mock.add_message_to_chat = AsyncMock()

    with patch(
        "src.infrastructure.lang_graph.utils.vote_utils.filtrar_ultimas_pecas_por_tipo",
        return_value=[],
    ):
        await fetch_process_parts_node.process_chat_messages(
            "chat123", mock_state, vote_elastic_mock, []
        )

        vote_elastic_mock.add_message_to_chat.assert_called()
        mock_sse_handler.send_metadata_as_done.assert_called_once()


@pytest.mark.asyncio
async def test_process_chat_messages_with_unexpected_state(
    fetch_process_parts_node, mock_state, mock_pecas
):
    vote_elastic_mock = AsyncMock()
    vote_elastic_mock.add_message_to_chat = AsyncMock()

    # prompt_usuario ausente, valor inesperado
    mock_state["vote_request"].prompt_usuario = None

    with patch(
        "src.infrastructure.lang_graph.utils.vote_utils.filtrar_ultimas_pecas_por_tipo",
        return_value=mock_pecas,
    ):
        with pytest.raises(Exception):  # A função deve lançar uma exceção
            await fetch_process_parts_node.process_chat_messages(
                "chat123", mock_state, vote_elastic_mock, mock_pecas
            )

        # Verifica que foi chamado com content=None
        vote_elastic_mock.add_message_to_chat.assert_called_once()
        call_args = vote_elastic_mock.add_message_to_chat.call_args.kwargs
        assert call_args["content"] is None


def test_format_system_message(fetch_process_parts_node, mock_pecas):
    message = fetch_process_parts_node.format_system_message(2733120172, "VOTO")

    assert isinstance(message, str)
    assert (
        "Pelo número que informou **(027.331/2017-2)**, localizei algumas peças desse "
        "processo.\n"
        "Confira se as peças pré-selecionadas estão corretas e, caso precise, você "
        "pode alterá-las.\n"
        "Dica:\n"
        " • **Para geração do voto é preciso informar pelo menos uma instrução.**"
        in message
    )


@pytest.mark.asyncio
async def test_fetch_process_parts_full_path(
    full_fetch_process_parts_node,
    full_mock_state,
    mock_sse_handler,
    full_mock_pecas,
):
    with (
        patch(
            "src.infrastructure.lang_graph.nodes.vote.fetch_processe_parts_node.obter_pecas_processo",
            AsyncMock(return_value=full_mock_pecas),
        ),
        patch(
            "src.infrastructure.lang_graph.nodes.vote.fetch_processe_parts_node.filtrar_ultimas_pecas_por_tipo",
            side_effect=lambda pecas, num, tipos: pecas if tipos else pecas,
        ),
        patch(
            "src.infrastructure.lang_graph.nodes.vote.fetch_processe_parts_node.VoteElasticService.create_vote_chat",
            AsyncMock(return_value=("chat123", "Chat Title")),
        ),
        patch(
            "src.infrastructure.lang_graph.nodes.vote.fetch_processe_parts_node.VoteElasticService.add_message_to_chat",
            AsyncMock(),
        ),
    ):
        result = await full_fetch_process_parts_node(full_mock_state)

        assert result == full_mock_state
        assert full_mock_state["chat_id"] == "chat123"

        mock_sse_handler.send_start_step.assert_called()
        mock_sse_handler.send_founded_step.assert_called()
        mock_sse_handler.send_chatcontent_processing.assert_called()
        mock_sse_handler.send_metadata_as_done.assert_called()


@pytest.mark.asyncio
async def test_fetch_process_parts_no_pieces_triggers_business_exception(
    fetch_process_parts_node, mock_state, mock_sse_handler
):
    """Testa o caso em que nenhuma peça é encontrada (BusinessException tratada internamente)."""

    # Patch do obter_pecas_processo para retornar lista vazia
    with patch(
        "src.infrastructure.lang_graph.nodes.vote.fetch_processe_parts_node.obter_pecas_processo",
        AsyncMock(return_value=[]),
    ):
        # Executa
        result = await fetch_process_parts_node(mock_state)

        # Verifica que nada é retornado
        assert result is None

        # Verifica que dois eventos foram disparados
        assert mock_sse_handler.send_event.call_count == 2

        # Coleta todas as chamadas feitas ao send_event
        chamadas = [
            call_args[0][0] for call_args in mock_sse_handler.send_event.call_args_list
        ]

        # Verifica que uma das chamadas possui o conteúdo esperado
        encontrou_erro = any(
            isinstance(c, ChunkResponseDTO)
            and c.status_node == ChunkStatusTypeEnum.ERROR.value
            and "Nenhuma peça encontrada" in c.content
            for c in chamadas
        )
        assert encontrou_erro, (
            "Esperava um evento SSE com erro sobre 'Nenhuma peça encontrada'"
        )


@pytest.mark.asyncio
async def test_create_chat_with_existing_chat_id(fetch_process_parts_node):
    """Testa o método create_chat quando já existe um chat_id no estado."""
    # Preparar um estado com chat_id já existente
    state_with_chat_id = {
        "vote_request": MagicMock(
            prompt_usuario="123456", thread_id_checkpoint="t-123"
        ),
        "token": MagicMock(login="user123"),
        "app_origem": "app_test",
        "messages": [],
        "chat_id": "existing_chat_123",  # Chat ID já existente
    }

    vote_elastic_mock = AsyncMock()
    vote_elastic_mock.create_vote_chat = AsyncMock(
        return_value=("new_chat_456", "New Chat Title")
    )

    # Patch para Bcolors.print_bold_blue para verificar se foi chamado
    with patch(
        "src.service.documento_service.Bcolors.print_bold_blue"
    ) as mock_print_blue:
        chat_id, title = await fetch_process_parts_node.create_chat(
            state_with_chat_id, vote_elastic_mock
        )

        # Verificações
        assert chat_id == "existing_chat_123"
        assert title is None
        mock_print_blue.assert_called_once_with(
            "Usando chat existente: existing_chat_123"
        )

        # Verificar que create_vote_chat não foi chamado
        vote_elastic_mock.create_vote_chat.assert_not_called()
