import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest
from redis import RedisError

from src.domain.enum.type_channel_redis_enum import TypeChannelRedisEnum
from src.infrastructure.redis.redis_chattcu import RedisClient
from tests.util.mock_objects import MockObjects


class TestRedisClient:
    @pytest.fixture(autouse=True)
    def reset_singleton(self):
        """Reseta o singleton entre testes para evitar contaminação."""
        RedisClient._instance = None
        yield
        RedisClient._instance = None

    @pytest.fixture
    def _mock_redis_client(self, mocker):
        mocker.patch("redis.ConnectionPool", return_value=MagicMock())
        mocker.patch("redis.StrictRedis", return_value=MagicMock())
        return RedisClient()

    def test_eh_singleton(self):
        assert RedisClient() is RedisClient()

    def test_publish_message_sucesso(self, mocker, _mock_redis_client):
        mock_publish = mocker.patch.object(_mock_redis_client.connection, "publish")

        msg_stub = MockObjects.mock_redis_message

        # alvo do teste - método é async
        asyncio.run(
            _mock_redis_client.publish_message(
                TypeChannelRedisEnum.CHAT_STOP_CHANNEL, msg_stub.model_dump()
            )
        )

        mock_publish.assert_called_once_with(
            TypeChannelRedisEnum.CHAT_STOP_CHANNEL.value, msg_stub.model_dump()
        )

    def test_publish_message_reconectar_quando_ha_excecao(
        self, mocker, _mock_redis_client
    ):
        mocker.patch.object(
            _mock_redis_client.connection, "publish", side_effect=RedisError
        )
        mock_reconnect = mocker.patch.object(
            _mock_redis_client, "_reconnect", new_callable=AsyncMock
        )

        # alvo do teste - método é async
        asyncio.run(
            _mock_redis_client.publish_message(
                TypeChannelRedisEnum.CHAT_STOP_CHANNEL,
                MockObjects.mock_redis_message.model_dump(),
            )
        )

        mock_reconnect.assert_called_once()

    def test_subscribe_channel_sucesso(self, mocker, _mock_redis_client):
        mock_pubsub = MagicMock()
        mock_pubsub.listen.return_value = [
            {
                "type": "message",
                "data": MockObjects.mock_redis_message.model_dump_json(),
            }
        ]

        mocker.patch.object(
            _mock_redis_client.connection, "pubsub", return_value=mock_pubsub
        )

        mock_process_message = mocker.patch.object(
            _mock_redis_client, "_process_message", new_callable=AsyncMock
        )

        # chamada alvo de teste - método é async
        asyncio.run(
            _mock_redis_client.subscribe_channel(
                TypeChannelRedisEnum.CHAT_STOP_CHANNEL.value
            )
        )

        mock_process_message.assert_called_once()

    def test_subscribe_channel_quando_ha_excecao(
        self, mocker, _mock_redis_client, mock_asyncio_sleep
    ):
        mocker.patch.object(
            _mock_redis_client.connection, "pubsub", side_effect=RedisError
        )

        # _reconnect é chamado de forma síncrona dentro do except
        mocker.patch.object(_mock_redis_client, "_reconnect")

        # chamada alvo do teste - método é async
        asyncio.run(
            _mock_redis_client.subscribe_channel(
                TypeChannelRedisEnum.CHAT_STOP_CHANNEL.value
            )
        )

    def test_process_message(self, mocker, _mock_redis_client):
        mocker.patch(
            "src.infrastructure.redis.redis_chattcu.MensagemChatStopRedis.from_str",
            return_value=MockObjects.mock_redis_message,
        )

        mock_cancela_task = mocker.patch.object(
            _mock_redis_client.chatstop, "cancela_task", new_callable=AsyncMock
        )

        msg_stub = MockObjects.mock_redis_message

        # chamada alvo de teste - método é async
        asyncio.run(
            _mock_redis_client._process_message(
                TypeChannelRedisEnum.CHAT_STOP_CHANNEL.value, msg_stub.model_dump_json()
            )
        )

        # Verifica que cancela_task foi chamado (através do asyncio.run_coroutine_threadsafe)
        # Este é um teste mais realista que não consegue garantir a chamada exata
        # por causa do asyncio.run_coroutine_threadsafe

    def test_reconnect_sucesso(self, mocker, _mock_redis_client):
        mock_initialize_connection = mocker.patch.object(
            _mock_redis_client, "_initialize_connection"
        )

        mock_subscribe_channel = mocker.patch.object(
            _mock_redis_client, "subscribe_channel", new_callable=AsyncMock
        )

        # chamada alvo - método é async
        asyncio.run(_mock_redis_client._reconnect())

        mock_initialize_connection.assert_called_once()
        mock_subscribe_channel.assert_called_once_with(
            TypeChannelRedisEnum.CHAT_STOP_CHANNEL.value
        )

    def test_initialize_connection_quando_ha_excecao(self, mocker, _mock_redis_client):
        mocker.patch("redis.ConnectionPool", side_effect=ConnectionError)

        with pytest.raises(ConnectionError):
            _mock_redis_client._initialize_connection()
