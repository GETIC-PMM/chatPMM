import logging
import traceback
from abc import ABC
from datetime import datetime
from typing import Optional

from bson import ObjectId
from bson.errors import InvalidId

from src.domain.models.modelo_llm import ModeloLLM, ModeloLLMFiltros
from src.exceptions import MongoException
from src.infrastructure.env import COLLECTION_NAME_MODELOS_LLM, DB_NAME_MODELOS_LLM
from src.infrastructure.mongo import mongo

logger = logging.getLogger(__name__)


class ModeloLLMMongo(mongo.Mongo, ABC):
    """Data Access Object para Modelos LLM"""

    @classmethod
    async def _criar_indice_colecao(cls):
        """Criar índices para otimizar queries"""
        if cls.db is not None:
            collection = cls.db[cls.collection_name]

            indexes = [
                {"key": {"_id": 1}, "name": "_id_1"},
                {"key": {"model_key": 1}, "name": "model_key_1", "unique": True},
                {"key": {"fornecedora": 1}, "name": "fornecedora_1"},
                {"key": {"model_type": 1}, "name": "model_type_1"},
                {"key": {"disponivel": 1}, "name": "disponivel_1"},
                {"key": {"ativo": 1}, "name": "ativo_1"},
                {"key": {"data_criacao": -1}, "name": "data_criacao_1"},
                {"key": {"legado": 1}, "name": "legado_1"},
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
            logger.info(f"Índices criados: {sorted_index_info}\n")
        else:
            raise MongoException(
                f"Falha ao criar índice da collection {cls.collection_name}!"
            )

    @classmethod
    async def criar_modelo(cls, modelo: ModeloLLM, usuario: str) -> ModeloLLM:
        """Criar novo modelo LLM"""
        try:
            collection = await cls.get_collection(
                DB_NAME_MODELOS_LLM, COLLECTION_NAME_MODELOS_LLM
            )

            # Verificar se model_key já existe
            existe = await collection.find_one({"model_key": modelo.model_key})
            if existe:
                raise Exception(f"Modelo com chave '{modelo.model_key}' já existe")

            modelo_dict = modelo.model_dump(exclude={"id"})
            modelo_dict["data_criacao"] = datetime.now()
            modelo_dict["data_atualizacao"] = datetime.now()
            modelo_dict["criado_por"] = usuario

            resultado = await collection.insert_one(modelo_dict)
            modelo.id = str(resultado.inserted_id)

            logger.info(
                f"Modelo LLM criado: {resultado.inserted_id} - {modelo.model_key}"
            )
            return modelo
        except Exception as exp:
            logger.error(f"Erro ao criar modelo: {exp}")
            traceback.print_exc()
            raise

    @classmethod
    async def obter_modelo_por_id(cls, modelo_id: str) -> Optional[dict]:
        """Obter modelo por ID MongoDB"""
        try:
            collection = await cls.get_collection(
                DB_NAME_MODELOS_LLM, COLLECTION_NAME_MODELOS_LLM
            )

            try:
                object_id = ObjectId(modelo_id)
            except InvalidId:
                return None

            modelo = await collection.find_one({"_id": object_id, "ativo": True})
            return modelo
        except Exception as exp:
            logger.error(f"Erro ao obter modelo: {exp}")
            traceback.print_exc()
            return None

    @classmethod
    async def obter_modelo_por_chave(cls, model_key: str) -> Optional[dict]:
        """Obter modelo por chave (ex: 'gpt-5.5-thinking')"""
        try:
            collection = await cls.get_collection(
                DB_NAME_MODELOS_LLM, COLLECTION_NAME_MODELOS_LLM
            )

            modelo = await collection.find_one({"model_key": model_key, "ativo": True})
            return modelo
        except Exception as exp:
            logger.error(f"Erro ao obter modelo: {exp}")
            traceback.print_exc()
            return None

    @classmethod
    async def listar_modelos(cls, filtros: ModeloLLMFiltros = None) -> list[dict]:
        """Listar modelos com filtros"""
        try:
            collection = await cls.get_collection(
                DB_NAME_MODELOS_LLM, COLLECTION_NAME_MODELOS_LLM
            )

            query = {}

            if filtros:
                if filtros.fornecedora:
                    query["fornecedora"] = filtros.fornecedora.value
                if filtros.model_type:
                    query["model_type"] = filtros.model_type.value
                if filtros.apenas_disponveis:
                    query["disponivel"] = True
                if filtros.apenas_legados is not None:
                    query["legado"] = filtros.apenas_legados

                skip = (filtros.pagina - 1) * filtros.por_pagina
                cursor = collection.find(query)
                cursor = cursor.skip(skip).limit(filtros.por_pagina)
            else:
                cursor = collection.find(query)

            # Sort by data_criacao DESC (descending)
            # Note: CosmosDB may exclude some fields from indexes, so try without sort as fallback
            try:
                modelos = await cursor.sort("posicao", 1).to_list(None)
            except Exception:
                # Fallback: return without sort if data_criacao index not available
                # This is normal for CosmosDB with excluded paths
                cursor = collection.find(query)
                if filtros:
                    skip = (filtros.pagina - 1) * filtros.por_pagina
                    cursor = cursor.skip(skip).limit(filtros.por_pagina)
                modelos = await cursor.to_list(None)
            return modelos
        except Exception as exp:
            logger.error(f"Erro ao listar modelos: {exp}")
            traceback.print_exc()
            return []

    @classmethod
    async def listar_disponiveis(cls) -> list[dict]:
        """Listar apenas modelos disponíveis e ativos"""
        try:
            filtros = ModeloLLMFiltros(apenas_disponveis=True, por_pagina=1000)
            return await cls.listar_modelos(filtros)
        except Exception as exp:
            logger.error(f"Erro ao listar disponíveis: {exp}")
            return []

    @classmethod
    async def contar_modelos(cls, filtros: ModeloLLMFiltros = None) -> int:
        """Contar total de modelos"""
        try:
            collection = await cls.get_collection(
                DB_NAME_MODELOS_LLM, COLLECTION_NAME_MODELOS_LLM
            )

            query = {}

            if filtros:
                if filtros.fornecedora:
                    query["fornecedora"] = filtros.fornecedora.value
                if filtros.model_type:
                    query["model_type"] = filtros.model_type.value
                if filtros.apenas_disponveis:
                    query["disponivel"] = True

            total = await collection.count_documents(query)
            return total
        except Exception as exp:
            logger.error(f"Erro ao contar: {exp}")
            return 0

    @classmethod
    async def atualizar_modelo(cls, modelo_id: str, dados: dict, usuario: str) -> bool:
        """Atualizar modelo"""
        try:
            collection = await cls.get_collection(
                DB_NAME_MODELOS_LLM, COLLECTION_NAME_MODELOS_LLM
            )

            try:
                object_id = ObjectId(modelo_id)
            except InvalidId:
                return False

            dados["data_atualizacao"] = datetime.now()
            dados["atualizado_por"] = usuario

            resultado = await collection.update_one({"_id": object_id}, {"$set": dados})

            logger.info(f"Modelo atualizado: {resultado.modified_count}")
            return resultado.modified_count > 0
        except Exception as exp:
            logger.error(f"Erro ao atualizar: {exp}")
            traceback.print_exc()
            return False

    @classmethod
    async def desativar_modelo(cls, modelo_id: str, usuario: str) -> bool:
        """Desativar modelo (soft delete)"""
        return await cls.atualizar_modelo(modelo_id, {"ativo": False}, usuario)

    @classmethod
    async def excluir_modelo(cls, modelo_id: str) -> bool:
        """Excluir modelo permanentemente"""
        try:
            collection = await cls.get_collection(
                DB_NAME_MODELOS_LLM, COLLECTION_NAME_MODELOS_LLM
            )

            try:
                object_id = ObjectId(modelo_id)
            except InvalidId:
                return False

            resultado = await collection.delete_one({"_id": object_id})
            return resultado.deleted_count > 0
        except Exception as exp:
            logger.error(f"Erro ao excluir: {exp}")
            return False
