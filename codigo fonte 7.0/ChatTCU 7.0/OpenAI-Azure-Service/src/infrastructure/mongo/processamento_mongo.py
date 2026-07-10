import datetime
import logging
from abc import ABC

from src.domain.status_processamento_enum import StatusProcessamento
from src.exceptions import MongoException
from src.infrastructure.env import (
    COLLECTION_NAME_PROCESSAMENTO,
    DB_NAME_PROCESSAMENTO,
    FUSO_HORARIO,
)
from src.infrastructure.mongo import mongo

logger = logging.getLogger(__name__)


class ProcessamentoMongo(mongo.Mongo, ABC):
    @classmethod
    async def _criar_indice_colecao(cls):
        if cls.db is not None:
            collection = cls.db[cls.collection_name]

            indexes = [{"key": {"_id": 1}, "name": "_id_1"}]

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

    async def criar_registro_processamento(self, agent_id, acao_referencia=None):
        collection = await self.get_collection(
            DB_NAME_PROCESSAMENTO, COLLECTION_NAME_PROCESSAMENTO
        )

        registro = {
            "agent_id": agent_id,
            "status": StatusProcessamento.PROCESSANDO.value,
            "data_criacao": datetime.datetime.now(FUSO_HORARIO).strftime(
                "%d.%m.%Y %H:%M"
            ),
            "data_atualizacao": datetime.datetime.now(FUSO_HORARIO).strftime(
                "%d.%m.%Y %H:%M"
            ),
            "acao_ao_finalizar": acao_referencia,
            "causa_falha": None,
        }
        result = await collection.insert_one(registro)
        return result.inserted_id

    async def atualizar_status_processamento(
        self, id_processamento, novo_status, causa_falha
    ):
        collection = await self.get_collection(
            DB_NAME_PROCESSAMENTO, COLLECTION_NAME_PROCESSAMENTO
        )
        collection.update_one(
            {"_id": id_processamento},
            {
                "$set": {
                    "status": novo_status,
                    "data_atualizacao": datetime.datetime.now(FUSO_HORARIO).strftime(
                        "%d.%m.%Y %H:%M"
                    ),
                    "causa_falha": causa_falha,
                }
            },
        )

    async def buscar_processamento_por_id(self, id_processamento):
        collection = await self.get_collection(
            DB_NAME_PROCESSAMENTO, COLLECTION_NAME_PROCESSAMENTO
        )
        return await collection.find_one({"_id": id_processamento})
