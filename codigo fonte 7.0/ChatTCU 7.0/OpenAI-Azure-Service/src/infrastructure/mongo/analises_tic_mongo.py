import datetime
import logging
from abc import ABC

from src.core.agents.tic.tic_state import AnalisePrestacaoContas
from src.exceptions import MongoException
from src.infrastructure.env import (
    COLLECTION_NAME_ANALISES_TIC,
    DB_NAME_AGENTS,
    FUSO_HORARIO,
)
from src.infrastructure.mongo import mongo

logger = logging.getLogger(__name__)


class AnaliseTicMongo(mongo.Mongo, ABC):
    @classmethod
    async def _criar_indice_colecao(cls):
        if cls.db is not None:
            collection = cls.db[cls.collection_name]

            indexes = [
                {"key": {"_id": 1}, "name": "_id_1"},
                {"key": {"processamento_id": 2}, "name": "_id_2"},
                {"key": {"arquivo_id": 3}, "name": "_id_3"},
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

    async def criar_analise(self, analise: AnalisePrestacaoContas):
        collection = await self.get_collection(
            DB_NAME_AGENTS, COLLECTION_NAME_ANALISES_TIC
        )

        registro = {
            "processamento_id": analise.processamento_id,
            "modelo": analise.modelo,
            "analise": analise.analise,
            "data_analise": datetime.datetime.now(FUSO_HORARIO).strftime(
                "%d.%m.%Y %H:%M"
            ),
            "arquivo_id": analise.arquivo_id,
            "num_processo": analise.num_processo,
        }
        result = await collection.insert_one(registro)
        return result.inserted_id

    async def buscar_analises_por_processamento_id(self, processamento_id):
        collection = await self.get_collection(
            DB_NAME_AGENTS, COLLECTION_NAME_ANALISES_TIC
        )

        cursor = collection.find({"processamento_id": processamento_id})
        analises = await cursor.to_list(length=None)

        return analises
