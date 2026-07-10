import logging
import traceback
from abc import ABC
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from src.exceptions import MongoException
from src.infrastructure.env import COLLECTION_NAME_USER_PREFERENCES, DB_NAME_USER
from src.infrastructure.mongo import mongo

logger = logging.getLogger(__name__)


class PreferencesMongo(mongo.Mongo, ABC):
    @classmethod
    async def _criar_indice_colecao(cls):
        if cls.db is not None:
            collection = cls.db[cls.collection_name]

            indexes = [
                {"key": {"_id": 1}, "name": "_id_1"},
                {"key": {"user_id": 2}, "name": "_user_id_2"},
            ]

            await cls.db.command(
                {
                    "customAction": "UpdateCollection",
                    "collection": cls.collection_name,
                    "indexes": indexes,
                }
            )

            index_info = await collection.index_information()
            sorted_index_info = sorted(index_info, key=lambda x: x["name"])
            logger.info(f"Indexes are: {sorted_index_info}\n")
        else:
            raise MongoException(
                f"Falha ao criar indice da collection {cls.collection_name}!"
            )

    @classmethod
    async def find_user_preferences(cls, user_id: str) -> Optional[Dict[str, Any]]:
        """Busca as preferências do usuário no banco"""
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_USER_PREFERENCES
            )
            document = await collection.find_one({"user_id": user_id})

            if document:
                # Remove o _id do MongoDB para serialização
                document.pop("_id", None)
                return document

            return None

        except Exception as exp:
            logger.error(f"Erro ao buscar preferências: {exp}")
            traceback.print_exc()
            return None

    @classmethod
    async def upsert_user_preferences(
        cls, user_id: str, updates: Dict[str, Any]
    ) -> bool:
        """Cria ou atualiza preferências do usuário"""
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_USER_PREFERENCES
            )

            prepared_updates = {}
            for key, value in updates.items():
                prepared_updates[key] = value

            # Adicionar timestamp de atualização
            prepared_updates["updated_at"] = datetime.now(timezone.utc).isoformat()

            result = await collection.update_one(
                {"user_id": user_id}, {"$set": prepared_updates}, upsert=True
            )

            return True

        except Exception as exp:
            logger.error(f"Erro ao atualizar preferências: {exp}")
            traceback.print_exc()
            return False

    @classmethod
    async def insert_user_preferences(cls, preferences: Dict[str, Any]) -> bool:
        """Insere novas preferências do usuário"""
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_USER_PREFERENCES
            )

            result = await collection.insert_one(preferences)

            logger.info(f"Preferências criadas com _id {result.inserted_id}!\n")

            return True

        except Exception as exp:
            logger.error(f"Erro ao inserir preferências: {exp}")
            traceback.print_exc()
            return False

    @classmethod
    async def verificar_preferencias_existem(cls, user_id: str) -> bool:
        """Verifica se o usuário já possui preferências cadastradas"""
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_USER_PREFERENCES
            )

            count = await collection.count_documents({"user_id": user_id})

            return count > 0

        except Exception as exp:
            logger.error(f"Erro ao verificar existência de preferências: {exp}")
            traceback.print_exc()
            return False

    @classmethod
    async def delete_user_preferences(cls, user_id: str) -> bool:
        """Remove as preferências do usuário"""
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_USER_PREFERENCES
            )

            result = await collection.delete_one({"user_id": user_id})

            logger.info(f"Preferências removidas: {result.deleted_count}!\n")

            return result.deleted_count > 0

        except Exception as exp:
            logger.error(f"Erro ao remover preferências: {exp}")
            traceback.print_exc()
            return False
