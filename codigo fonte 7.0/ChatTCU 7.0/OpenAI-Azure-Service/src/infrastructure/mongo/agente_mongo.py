import logging
import traceback
from abc import ABC
from datetime import datetime

from src.domain.schemas import FiltrosAgentes
from src.domain.store import Agente
from src.exceptions import MongoException
from src.infrastructure.env import COLLECTION_NAME_AGENTE, DB_NAME_STORE
from src.infrastructure.mongo import mongo

logger = logging.getLogger(__name__)


class AgenteMongo(mongo.Mongo, ABC):
    @classmethod
    async def _criar_indice_colecao(cls):
        if cls.db is not None:
            collection = cls.db[cls.collection_name]

            indexes = [
                {"key": {"_id": 1}, "name": "_id_1"},
                {"key": {"valueAgente": 2}, "name": "_id_2"},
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
    async def inserir_agente(cls, agente: Agente) -> Agente:
        try:
            collection_pastas = await cls.get_collection(
                DB_NAME_STORE, COLLECTION_NAME_AGENTE
            )

            item = {
                "label": agente.label,
                "value": agente.value,
                "quebra_gelo": agente.quebra_gelo,
                "autor": agente.autor,
                "descricao": agente.descricao,
                "icon": agente.icon,
                "categoria": {
                    "id": agente.categoria.id,
                    "nome": agente.categoria.nome,
                    "descricao": agente.categoria.descricao,
                },
                "data_criacao": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "instrucoes": agente.instrucoes,
                "is_agent_default": False,
                "selected": False,
                "st_removido": False,
            }

            result = await collection_pastas.insert_one(item)

            logger.info(f"Agente inserido com sucesso: {result.inserted_id}")

            agente.id = str(result.inserted_id)

            return agente
        except Exception as exp:
            logger.error(exp)
            traceback.print_exc()

    @classmethod
    async def listar_agentes_por(cls, filtros: FiltrosAgentes) -> list[Agente]:
        try:
            collection = await cls.get_collection(DB_NAME_STORE, COLLECTION_NAME_AGENTE)

            query = {"st_removido": {"$ne": True}}

            if filtros.categoria:
                query["categoria.nome"] = filtros.categoria

            if filtros.usuario_logado:
                query["autor"] = filtros.usuario_logado

            if filtros.search_text:
                query["label"] = {"$regex": filtros.search_text, "$options": "i"}

            skip = (filtros.page - 1) * filtros.per_page
            cursor = collection.find(query)
            cursor = cursor.skip(skip)
            cursor = cursor.limit(filtros.per_page)
            agentes = await cursor.to_list(length=None)
            return agentes
        except Exception as exp:
            logger.error(exp)
            traceback.print_exc()
            return []

    @classmethod
    async def total_agentes_por(cls, filtros: FiltrosAgentes) -> int:
        try:
            collection = await cls.get_collection(DB_NAME_STORE, COLLECTION_NAME_AGENTE)

            query = {"st_removido": {"$ne": True}}

            if filtros.categoria:
                query["categoria.nome"] = filtros.categoria

            if filtros.usuario_logado:
                query["autor"] = filtros.usuario_logado

            if filtros.search_text:
                query["label"] = {"$regex": filtros.search_text, "$options": "i"}

            total = await collection.count_documents(query)
            return total
        except Exception as exp:
            logger.error(exp)
            traceback.print_exc()
            return 0

    @classmethod
    async def obter_contador_agentes_por_categoria(cls):
        try:
            collection = await cls.get_collection(DB_NAME_STORE, COLLECTION_NAME_AGENTE)

            pipeline = [
                {"$match": {"st_removido": {"$ne": True}}},
                {
                    "$group": {
                        "_id": "$categoria.nome",
                        "total_agentes": {"$sum": 1},
                    }
                },
            ]

            result = await collection.aggregate(pipeline).to_list(length=None)
            return result
        except Exception as exp:
            logger.error(exp)
            traceback.print_exc()
            return 0

    @classmethod
    async def obter_contador_agentes_usuario_logado(cls, login: str):
        try:
            collection = await cls.get_collection(DB_NAME_STORE, COLLECTION_NAME_AGENTE)

            pipeline = [
                {"$match": {"autor": login, "st_removido": {"$ne": True}}},
                {
                    "$group": {
                        "_id": "Meus Agentes",
                        "total_agentes": {"$sum": 1},
                    }
                },
            ]

            result = await collection.aggregate(pipeline).to_list(length=None)
            return result
        except Exception as exp:
            logger.error(exp)
            traceback.print_exc()
            return 0

    @classmethod
    async def verificar_agente_existe(cls, label: str) -> bool:
        try:
            collection = await cls.get_collection(DB_NAME_STORE, COLLECTION_NAME_AGENTE)
            query = {"label": label, "st_removido": False}
            count = await collection.count_documents(query)
            return count > 0
        except Exception as exp:
            logger.error(exp)
            traceback.print_exc()
            return False

    @classmethod
    async def excluir_agente(cls, id_agente: str, login: str) -> bool:
        try:
            collection = await cls.get_collection(DB_NAME_STORE, COLLECTION_NAME_AGENTE)
            from bson.objectid import ObjectId

            object_id = ObjectId(id_agente)

            agente = await collection.find_one({"_id": object_id, "autor": login})

            if not agente:
                logger.info(
                    f"Agente não encontrado ou não pertence ao usuário: {id_agente}, {login}"
                )
                return False

            result = await collection.update_one(
                {"_id": object_id}, {"$set": {"st_removido": True}}
            )

            logger.info(f"Agente excluído com sucesso: {result.modified_count}")

            return result.modified_count > 0
        except Exception as exp:
            logger.error(f"Erro ao excluir agente: {exp}")
            traceback.print_exc()
            return False

    @classmethod
    async def obter_agente_por_id(cls, id_agente: str) -> dict:
        try:
            collection = await cls.get_collection(DB_NAME_STORE, COLLECTION_NAME_AGENTE)
            from bson.objectid import InvalidId, ObjectId

            try:
                object_id = ObjectId(id_agente)
                filtro_id = {"_id": object_id}
            except InvalidId:
                # Usa como string normal se não for ObjectId válido
                filtro_id = {"_id": id_agente}

                # Busca o agente que não está removido
            agente = await collection.find_one(
                {**filtro_id, "st_removido": {"$ne": True}}
            )

            if not agente:
                logger.info(f"Agente não encontrado: {id_agente}")
                return None

            return agente
        except Exception as exp:
            logger.error(f"Erro ao obter agente por ID: {exp}")
            traceback.print_exc()
            return None

    @classmethod
    async def atualizar_agente(cls, id_agente: str, agente: Agente, login: str) -> bool:
        try:
            collection = await cls.get_collection(DB_NAME_STORE, COLLECTION_NAME_AGENTE)
            from bson.objectid import ObjectId

            object_id = ObjectId(id_agente)

            agente_existente = await collection.find_one(
                {"_id": object_id, "autor": login, "st_removido": {"$ne": True}}
            )

            if not agente_existente:
                logger.info(
                    f"Agente não encontrado ou não pertence ao usuário: {id_agente}, {login}"
                )
                return False

            # Prepara os dados para atualização
            dados_atualizacao = {
                "label": agente.label,
                "value": agente.value,
                "quebra_gelo": agente.quebra_gelo,
                "descricao": agente.descricao,
                "icon": agente.icon,
                "categoria": {
                    "id": agente.categoria.id,
                    "nome": agente.categoria.nome,
                    "descricao": agente.categoria.descricao,
                },
                "instrucoes": agente.instrucoes,
            }

            # Atualiza o documento
            result = await collection.update_one(
                {"_id": object_id}, {"$set": dados_atualizacao}
            )

            logger.info(f"Agente atualizado com sucesso: {result.modified_count}")

            return result.modified_count > 0
        except Exception as exp:
            logger.error(f"Erro ao atualizar agente: {exp}")
            traceback.print_exc()
            return False
