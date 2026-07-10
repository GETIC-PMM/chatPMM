import asyncio
import logging
import threading
from typing import Any

import redis
from redis.exceptions import RedisError

from src.conf.env import get_configs
from src.domain.enum.type_channel_redis_enum import TypeChannelRedisEnum
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.messaging.chatstop import ChatStop
from src.messaging.mensagem_chatstop_redis import MensagemChatStopRedis

configs = get_configs()
logger = logging.getLogger(__name__)

chat_stop = ChatStop()


class RedisClient:
    """Classe Singleton de conexão com o REDIS. Cria pool de conexões e publica e assina mensagens."""

    _instance = None
    _lock = threading.Lock()
    _main_loop: asyncio.AbstractEventLoop = None

    def __new__(cls, *args, **kwargs):
        """Impõe o padrão singleton para garantir que apenas uma instância da classe seja criada."""
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(RedisClient, cls).__new__(cls)

        return cls._instance

    def __init__(self) -> None:
        self.chatstop = chat_stop
        self.tentativas = 0
        self.MAX_TENTATIVAS = 4
        if not hasattr(self, "connection"):
            self._initialize_connection()

    @classmethod
    def set_main_loop(cls, loop: asyncio.AbstractEventLoop) -> None:
        """Define o event loop principal para comunicação entre threads.

        Deve ser chamado na inicialização da aplicação (startup do FastAPI).
        """
        cls._main_loop = loop
        logger.info("Event loop principal registrado no RedisClient")

    async def _reconnect(self) -> None:
        """Tenta reconectar ao Redis quando a conexão é perdida."""
        logger.info("Tentando reconectar ao Redis...")
        self._initialize_connection()

        await self.subscribe_channel(TypeChannelRedisEnum.CHAT_STOP_CHANNEL.value)

    async def _process_message(self, channel: str, data: str) -> None:
        """Processa mensagens recebidas no canal."""
        try:
            logger.info(f"Mensagem recebida no canal '{channel}': {data}")
            if channel == TypeChannelRedisEnum.CHAT_STOP_CHANNEL.value:
                msg = MensagemChatStopRedis.from_str(data)
                if msg:
                    asyncio.run_coroutine_threadsafe(
                        self.chatstop.cancela_task(msg), self._main_loop
                    )
        except Exception as e:
            logger.error(f"Erro ao processar/conversão mensagem do REDIS: {e}")

    def _initialize_connection(self) -> None:
        try:
            # redis_url = "localhost"
            # redis_password = ""
            redis_url = configs.REDIS_MESSAGE_URL
            redis_password = configs.REDIS_MESSAGE_PASSWORD.get_secret_value()
            redis_port = int(6379)

            self.pool = redis.ConnectionPool(
                host=redis_url,
                port=redis_port,
                password=redis_password,
                decode_responses=True,
                max_connections=4,
            )

            self.connection = redis.StrictRedis(connection_pool=self.pool)
            return
        except redis.ConnectionError as e:
            logger.error(f"Erro ao conectar ao REDIS: {e}")
            raise

    async def publish_message(
        self, channel: TypeChannelRedisEnum, message: Any
    ) -> None:
        """Publica a mensagem, diversa no canal especificado."""
        try:
            self.connection.publish(channel.value, message)
            logger.info(
                f"Mensagem publicada no canal REDIS: '{channel.value}': {message}"
            )
        except RedisError as e:
            logger.error(f"Erro ao publicar a mensagem REDIS: {e}")
            await self._reconnect()

    def subscribe(self, channel: str) -> None:
        asyncio.run(self.subscribe_channel(channel))

    async def subscribe_channel(self, channel_value: str) -> None:
        """Assina um canal para receber mensagens."""
        try:
            pubsub = self.connection.pubsub()
            pubsub.subscribe(channel_value)
            logger.info(f"Assinatura realizada no REDIS canal: '{channel_value}'")

            for message in pubsub.listen():
                if message["type"] == "message":
                    logger.info(
                        f"(Uma mensagem foi recebida no canal do REDIS: '{channel_value}': {message['data']}"
                    )
                    await self._process_message(channel_value, message["data"])

        except RedisError as e:
            self.tentativas += 1
            logger.error(
                Bcolors.string_bold_red(
                    f"Erro ao realizar assinatura no canal do REDIS: {e}, tentativa: {self.tentativas}"
                )
            )
            await asyncio.sleep(5)
            if self.tentativas <= self.MAX_TENTATIVAS:
                await self._reconnect()
