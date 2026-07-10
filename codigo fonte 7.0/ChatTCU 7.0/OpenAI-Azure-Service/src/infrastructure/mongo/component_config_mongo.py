import logging
import traceback
from abc import ABC
from datetime import datetime

from src.domain.component_config import ComponentConfig
from src.exceptions import MongoException
from src.infrastructure.env import (
    COLLECTION_NAME_COMPONENT_CONFIG,
    DB_NAME_COMPONENT_CONFIG,
)
from src.infrastructure.mongo import mongo
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


class ComponentConfigMongo(mongo.Mongo, ABC):
    @classmethod
    async def _criar_indice_colecao(cls):
        if cls.db is not None:
            collection = cls.db[cls.collection_name]

            # como existiu a necessidade de criar índices compostos e únicos
            # foi preciso sobreescrever o método **_criar_colecao**
            # para assim criar o índice único no ato da criação da coleção
            # pois não é possível criar índices únicos em coleções já existentes

            index_info = await collection.index_information()
            Bcolors.print_bold_green(f"Índices são: {index_info}\n")
        else:
            raise MongoException(
                f"Falha ao criar índice da collection {cls.collection_name}!"
            )

    @classmethod
    async def _criar_colecao(cls):
        # OBS.: tive que sobreescrever o método _criar_colecao ver: _criar_indice_colecao

        if cls.db is not None:
            if cls.collection_name not in await cls.db.list_collection_names():
                await cls.db.command(
                    {
                        "customAction": "CreateCollection",
                        "collection": cls.collection_name,
                        "partitionKey": {
                            "paths": ["/agent_id"],
                            "kind": "Hash",
                        },
                        "indexes": [
                            {
                                "key": {
                                    "chat_id": 1,
                                    "agent_id": 1,
                                    "component_name": 1,
                                },
                                "unique": True,
                                "name": "idx_composto_unico",
                            }
                        ],
                    }
                )

                logger.info(f"Created collection '{cls.collection_name}'.\n")

                # await cls._criar_indice_colecao()
            else:
                logger.info(f"Using collection: '{cls.collection_name}'.\n")
        else:
            raise MongoException(f"Falha ao criar collection {cls.collection_name}!")

    @classmethod
    async def inserir_ou_atualizar_component_config(
        cls, component: ComponentConfig, is_cache: bool = False
    ) -> ComponentConfig:
        try:
            collection = await cls.get_collection(
                DB_NAME_COMPONENT_CONFIG, COLLECTION_NAME_COMPONENT_CONFIG
            )

            query = {
                "chat_id": component.chat_id,
                "agent_id": component.agent_id,
                "component_name": component.component_name,
            }

            if is_cache:
                update_data = {
                    "$set": {
                        "thread_id": component.thread_id,
                        "content_data": component.content_data,
                        "autor": component.autor,
                        "cache": component.cache,
                        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    },
                    "$setOnInsert": {
                        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    },
                }
            else:
                update_data = {
                    "$set": {
                        "thread_id": component.thread_id,
                        "content_data": component.content_data,
                        "autor": component.autor,
                        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    },
                    "$setOnInsert": {
                        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    },
                }

            result = await collection.find_one_and_update(
                query,
                update_data,
                upsert=True,
                return_document=True,
                partition_key=component.agent_id,
            )

            # Bcolors.print_bold_green(f"ComponentConfig atualizado/inserido: {result}")
            return component

        except Exception as e:
            logger.error(e)
            traceback.print_exc()
            raise e

    @classmethod
    async def verificar_component_config_existe(
        cls, chat_id, agent_id, component_name
    ) -> bool:
        try:
            collection = await cls.get_collection(
                DB_NAME_COMPONENT_CONFIG, COLLECTION_NAME_COMPONENT_CONFIG
            )
            query = {
                "chat_id": chat_id,
                "agent_id": agent_id,
                "component_name": component_name,
            }
            count = await collection.count_documents(query)
            return count > 0
        except Exception as exp:
            logger.error(exp)
            traceback.print_exc()
            return False

    @classmethod
    async def get_component_config_by(
        cls, chat_id: str, agent_id: str, component_name: str
    ) -> ComponentConfig | None:
        logger.info(f"Carrega as peças: {chat_id}")
        try:
            collection = await cls.get_collection(
                DB_NAME_COMPONENT_CONFIG, COLLECTION_NAME_COMPONENT_CONFIG
            )

            component_config = await collection.find_one(
                {
                    "chat_id": str(chat_id),
                    "agent_id": str(agent_id),
                    "component_name": str(component_name),
                }
            )

            if component_config:
                return ComponentConfig(
                    chat_id=component_config["chat_id"],
                    agent_id=component_config["agent_id"],
                    component_name=component_config["component_name"],
                    thread_id=component_config.get("thread_id"),
                    content_data=component_config.get("content_data"),
                    cache=component_config.get("cache"),
                    autor=component_config.get("autor"),
                )

            return None
        except Exception as exp:
            logger.error(exp)
            traceback.print_exc()
            return None
