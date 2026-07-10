import logging
import traceback
from abc import ABC
from typing import Any, Dict, List

from src.exceptions import MongoException
from src.infrastructure.env import COLLECTION_NAME_HISTORICO, DB_NAME_USER
from src.infrastructure.mongo import mongo

logger = logging.getLogger(__name__)


class HistoricoMongo(mongo.Mongo, ABC):
    @classmethod
    async def _criar_indice_colecao(cls):
        if cls.db is not None:
            collection = cls.db[cls.collection_name]
            try:
                indexes = [
                    {"key": {"_id": 1}, "name": "_id_1"},
                    {"key": {"id": 1}, "name": "id_1"},
                    {"key": {"entidade_id": 1}, "name": "entidade_id_1"},
                    {"key": {"entidade_tipo": 1}, "name": "entidade_tipo_1"},
                    {"key": {"data_acao": 1}, "name": "data_acao_1"},
                ]

                await cls.db.command(
                    {
                        "customAction": "UpdateCollection",
                        "collection": cls.collection_name,
                        "indexes": indexes,
                    }
                )

                index_info = await collection.index_information()

            except Exception as e:
                logger.error(f"Erro ao criar índices de histórico: {e}")
                raise MongoException(
                    f"Falha ao criar índices da coleção {cls.collection_name}: {e}"
                )
        else:
            raise MongoException(
                f"Falha ao criar indice da collection {cls.collection_name}!"
            )

    @classmethod
    async def inserir_historico(cls, documento_historico: Dict[str, Any]) -> bool:
        """Insere um novo registro de histórico"""
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_HISTORICO
            )
            await collection.insert_one(documento_historico)
            return True
        except Exception as exp:
            logger.error(f"Erro ao inserir histórico: {exp}")
            traceback.print_exc()
            return False

    @classmethod
    async def buscar_historico_por_entidade(
        cls, entidade_tipo: str, entidade_id: str
    ) -> List[Dict[str, Any]]:
        """Busca todo o histórico de uma entidade específica"""
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_HISTORICO
            )
            filtro = {"entidade_tipo": entidade_tipo, "entidade_id": entidade_id}

            # Buscar sem sort no MongoDB (Azure Cosmos DB requer índice)
            cursor = collection.find(filtro)
            historico = await cursor.to_list(length=None)

            # Ordenar manualmente em Python por data_acao (mais recente primeiro)
            historico.sort(key=lambda x: x.get("data_acao", ""), reverse=True)

            # Remover _id do MongoDB
            for item in historico:
                item.pop("_id", None)

            return historico

        except Exception as exp:
            logger.error(f"Erro ao buscar histórico: {exp}")
            traceback.print_exc()
            return []
