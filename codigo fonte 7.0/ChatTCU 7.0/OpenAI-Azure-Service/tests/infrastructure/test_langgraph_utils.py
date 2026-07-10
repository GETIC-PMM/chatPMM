import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.infrastructure.lang_graph.utils.langgraph_utils import (
    get_checkpoint_and_config,
)


class MockChatGptInput:
    """Mock para simular o comportamento do ChatGptInput para testes"""

    def __init__(self, thread_id_checkpoint=None, checkpoint_id=None):
        self.thread_id_checkpoint = thread_id_checkpoint
        self.checkpoint_id = checkpoint_id


@pytest.mark.asyncio
async def test_get_checkpoint_and_config_with_thread_and_checkpoint_id():
    # Arrange
    thread_id = "thread-123"
    checkpoint_id = "checkpoint-456"

    # Usando o mock em vez do ChatGptInput real
    chatgpt_input = MockChatGptInput(
        thread_id_checkpoint=thread_id, checkpoint_id=checkpoint_id
    )

    mock_checkpoint = {"some": "data"}
    mock_checkpointer = AsyncMock()
    mock_checkpointer.aget_tuple.return_value = mock_checkpoint

    # Act
    thread_config, checkpoint_from_db = await get_checkpoint_and_config(
        chatgpt_input, mock_checkpointer
    )

    # Assert
    assert thread_config["configurable"]["thread_id"] == thread_id
    assert thread_config["configurable"]["checkpoint_id"] == checkpoint_id
    assert checkpoint_from_db == mock_checkpoint
    mock_checkpointer.aget_tuple.assert_called_once_with(
        config={
            "configurable": {"thread_id": thread_id, "checkpoint_id": checkpoint_id}
        }
    )


@pytest.mark.asyncio
async def test_get_checkpoint_and_config_with_thread_id_only():
    # Arrange
    thread_id = "thread-123"

    # Usando o mock em vez do ChatGptInput real
    chatgpt_input = MockChatGptInput(thread_id_checkpoint=thread_id, checkpoint_id=None)

    mock_checkpoint = {"some": "data"}
    mock_checkpointer = AsyncMock()
    mock_checkpointer.aget_tuple.return_value = mock_checkpoint

    # Act
    thread_config, checkpoint_from_db = await get_checkpoint_and_config(
        chatgpt_input, mock_checkpointer
    )

    # Assert
    assert thread_config["configurable"]["thread_id"] == thread_id
    assert thread_config["configurable"]["checkpoint_id"] is None
    assert checkpoint_from_db == mock_checkpoint
    mock_checkpointer.aget_tuple.assert_called_once_with(
        config={"configurable": {"thread_id": thread_id, "checkpoint_id": None}}
    )


@pytest.mark.asyncio
async def test_get_checkpoint_and_config_without_thread_id():
    # Arrange
    # Usando o mock em vez do ChatGptInput real
    chatgpt_input = MockChatGptInput(thread_id_checkpoint=None, checkpoint_id=None)

    mock_checkpointer = AsyncMock()

    # Mock para uuid.uuid4()
    mock_uuid = "new-uuid-123"

    # Act
    with patch(
        "uuid.uuid4",
        return_value=MagicMock(spec=uuid.UUID, __str__=lambda _: mock_uuid),
    ):
        thread_config, checkpoint_from_db = await get_checkpoint_and_config(
            chatgpt_input, mock_checkpointer
        )

    # Assert
    assert thread_config["configurable"]["thread_id"] == mock_uuid
    assert thread_config["configurable"]["checkpoint_id"] is None
    assert checkpoint_from_db is None
    assert chatgpt_input.thread_id_checkpoint == mock_uuid
    mock_checkpointer.aget_tuple.assert_not_called()
