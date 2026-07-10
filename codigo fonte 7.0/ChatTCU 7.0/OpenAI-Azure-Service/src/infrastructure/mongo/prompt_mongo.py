import logging
import math
import traceback
from abc import ABC
from typing import Any, Dict, List, Optional

from pymongo import DESCENDING

from src.exceptions import MongoException
from src.infrastructure.env import COLLECTION_NAME_PROMPTS, DB_NAME_USER
from src.infrastructure.mongo import mongo

logger = logging.getLogger(__name__)


class PromptMongo(mongo.Mongo, ABC):
    @classmethod
    async def _criar_indice_colecao(cls):
        if cls.db is not None:
            collection = cls.db[cls.collection_name]
            try:
                indexes = [
                    {"key": {"_id": 1}, "name": "_id_1"},
                    {"key": {"id": 1}, "name": "id_1"},
                    {"key": {"autor_id": 1}, "name": "autor_id_1"},
                    {"key": {"publico": 1}, "name": "publico_1"},
                ]

                await cls.db.command(
                    {
                        "customAction": "UpdateCollection",
                        "collection": cls.collection_name,
                        "indexes": indexes,
                    }
                )

                index_info = await collection.index_information()
                logger.info(f"Índices de prompts criados: {list(index_info.keys())}\n")
            except Exception as e:
                logger.error(f"Erro ao criar índices: {e}")
                raise MongoException(
                    f"Falha ao criar índices da coleção {cls.collection_name}: {e}"
                )
        else:
            raise MongoException(
                f"Falha ao criar indice da collection {cls.collection_name}!"
            )

    @classmethod
    async def inserir_prompt(cls, documento_prompt: Dict[str, Any]) -> bool:
        try:
            collection = await cls.get_collection(DB_NAME_USER, COLLECTION_NAME_PROMPTS)

            resultado = await collection.insert_one(documento_prompt)

            logger.info(f"Prompt criado com _id {resultado.inserted_id}!")
            return True

        except Exception as exp:
            logger.error(f"Erro ao inserir prompt: {exp}")
            traceback.print_exc()
            return False

    @classmethod
    async def buscar_prompt_por_id(cls, prompt_id: str) -> Optional[Dict[str, Any]]:
        try:
            collection = await cls.get_collection(DB_NAME_USER, COLLECTION_NAME_PROMPTS)

            documento = await collection.find_one({"id": prompt_id})

            if documento:
                documento.pop("_id", None)
                return documento

            return None

        except Exception as exp:
            logger.error(f"Erro ao buscar prompt por ID: {exp}")
            traceback.print_exc()
            return None

    @classmethod
    async def atualizar_prompt(
        cls, prompt_id: str, atualizacoes: Dict[str, Any]
    ) -> bool:
        try:
            collection = await cls.get_collection(DB_NAME_USER, COLLECTION_NAME_PROMPTS)

            resultado = await collection.update_one(
                {"id": prompt_id}, {"$set": atualizacoes}
            )

            return resultado.modified_count > 0

        except Exception as exp:
            logger.error(f"Erro ao atualizar prompt: {exp}")
            traceback.print_exc()
            return False

    @classmethod
    async def excluir_prompt(cls, prompt_id: str) -> bool:
        try:
            collection = await cls.get_collection(DB_NAME_USER, COLLECTION_NAME_PROMPTS)

            resultado = await collection.delete_one({"id": prompt_id})

            logger.info(f"Prompt removido: {resultado.deleted_count}!")
            return resultado.deleted_count > 0

        except Exception as exp:
            logger.error(f"Erro ao remover prompt: {exp}")
            traceback.print_exc()
            return False

    @classmethod
    async def listar_prompts(
        cls,
        filtros: Dict[str, Any],
        pagina: int = 1,
        por_pagina: int = 20,
        ordenar_por: str = "_id",
        ordem: str = "desc",
        # NOVO PARÂMETRO
        usuario_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        try:
            collection = await cls.get_collection(DB_NAME_USER, COLLECTION_NAME_PROMPTS)

            total = await collection.count_documents(filtros)
            total_paginas = math.ceil(total / por_pagina) if total > 0 else 0
            skip = (pagina - 1) * por_pagina

            if usuario_id:
                prompts_favoritos_ids = await cls.buscar_prompts_favoritos_por_usuario(
                    usuario_id
                )

                pipeline = [
                    {"$match": filtros},
                    {
                        "$addFields": {
                            "isFavorito": {"$in": ["$id", prompts_favoritos_ids]}
                        }
                    },
                    {
                        "$sort": {
                            # Favoritos primeiro
                            "isFavorito": -1,
                            "_id": -1,
                        }
                    },
                    {"$skip": skip},
                    {"$limit": por_pagina},
                ]

                cursor = collection.aggregate(pipeline)
                prompts = await cursor.to_list(length=None)
            else:
                cursor = collection.find(filtros)
                cursor = cursor.sort("_id", -1)
                cursor = cursor.skip(skip)
                cursor = cursor.limit(por_pagina)
                prompts = await cursor.to_list(length=None)

            for prompt in prompts:
                prompt.pop("_id", None)

            return {
                "prompts": prompts,
                "total": total,
                "pagina": pagina,
                "por_pagina": por_pagina,
                "total_paginas": total_paginas,
            }

        except Exception as exp:
            logger.error(f"Erro ao listar prompts: {exp}")
            traceback.print_exc()
            return {
                "prompts": [],
                "total": 0,
                "pagina": pagina,
                "por_pagina": por_pagina,
                "total_paginas": 0,
            }

    @classmethod
    async def listar_prompts_por_filtros(
        cls, filtros: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        try:
            collection = await cls.get_collection(DB_NAME_USER, COLLECTION_NAME_PROMPTS)

            query = {}

            if "autor_id" in filtros:
                query["autor_id"] = filtros["autor_id"]

            if "publico" in filtros:
                query["publico"] = filtros["publico"]

            if "categoria" in filtros:
                query["categoria"] = filtros["categoria"]

            if "texto_pesquisa" in filtros and filtros["texto_pesquisa"]:
                query["$or"] = [
                    {"titulo": {"$regex": filtros["texto_pesquisa"], "$options": "i"}},
                    {
                        "descricao": {
                            "$regex": filtros["texto_pesquisa"],
                            "$options": "i",
                        }
                    },
                ]

            cursor = collection.find(query)
            # Adicionando ordenação por data de criação para consistência
            cursor = cursor.sort("data_criacao", DESCENDING)

            prompts = await cursor.to_list(length=None)

            for prompt in prompts:
                prompt.pop("_id", None)

            return prompts

        except Exception as exp:
            logger.error(f"Erro ao listar prompts por filtros: {exp}")
            traceback.print_exc()
            return []

    @classmethod
    async def contar_prompts_por_filtros(cls, filtros: Dict[str, Any]) -> int:
        try:
            collection = await cls.get_collection(DB_NAME_USER, COLLECTION_NAME_PROMPTS)

            query = {}

            if "autor_id" in filtros:
                query["autor_id"] = filtros["autor_id"]

            if "publico" in filtros:
                query["publico"] = filtros["publico"]

            if "categoria" in filtros:
                query["categoria"] = filtros["categoria"]

            if "texto_pesquisa" in filtros and filtros["texto_pesquisa"]:
                query["$or"] = [
                    {"titulo": {"$regex": filtros["texto_pesquisa"], "$options": "i"}},
                    {
                        "descricao": {
                            "$regex": filtros["texto_pesquisa"],
                            "$options": "i",
                        }
                    },
                ]

            total = await collection.count_documents(query)
            return total

        except Exception as exp:
            logger.error(f"Erro ao contar prompts: {exp}")
            traceback.print_exc()
            return 0

    @classmethod
    async def verificar_prompt_existe(cls, prompt_id: str) -> bool:
        try:
            collection = await cls.get_collection(DB_NAME_USER, COLLECTION_NAME_PROMPTS)

            count = await collection.count_documents({"id": prompt_id})
            return count > 0

        except Exception as exp:
            logger.error(f"Erro ao verificar existência do prompt: {exp}")
            traceback.print_exc()
            return False

    @classmethod
    async def incrementar_contador_uso(cls, prompt_id: str) -> bool:
        try:
            collection = await cls.get_collection(DB_NAME_USER, COLLECTION_NAME_PROMPTS)

            from datetime import datetime, timezone

            resultado = await collection.update_one(
                {"id": prompt_id},
                {
                    "$inc": {"contador_uso": 1},
                    "$set": {
                        "ultima_utilizacao": datetime.now(timezone.utc).isoformat()
                    },
                },
            )

            return resultado.modified_count > 0

        except Exception as exp:
            logger.error(f"Erro ao incrementar contador de uso: {exp}")
            traceback.print_exc()
            return False

    @classmethod
    async def adicionar_favorito(cls, prompt_id: str, usuario_id: str) -> bool:
        """Adiciona um prompt à lista de favoritos de um usuário na coleção de usuários."""
        try:
            collection = await cls.get_collection(DB_NAME_USER, "users")

            usuario_existe = await collection.find_one({"id": usuario_id})

            if not usuario_existe:
                await collection.insert_one(
                    {"id": usuario_id, "favoritos": [prompt_id]}
                )
                logger.info(
                    f"Usuário {usuario_id} criado e prompt {prompt_id} adicionado aos favoritos"
                )
                return True

            resultado = await collection.update_one(
                {"id": usuario_id},
                # $addToSet evita duplicatas
                {"$addToSet": {"favoritos": prompt_id}},
            )

            if resultado.modified_count > 0:
                logger.info(
                    f"Prompt {prompt_id} adicionado aos favoritos do usuário {usuario_id}"
                )
                return True
            else:
                documento = await collection.find_one(
                    {"id": usuario_id, "favoritos": prompt_id}
                )
                if documento:
                    logger.info(
                        f"Prompt {prompt_id} já estava nos favoritos do usuário {usuario_id}"
                    )
                    return True
                else:
                    logger.warning(
                        f"Falha ao adicionar prompt {prompt_id} aos favoritos do usuário {usuario_id}"
                    )
                    return False

        except Exception as exp:
            logger.error(
                f"Erro ao adicionar favorito para o usuário {usuario_id}: {exp}"
            )
            traceback.print_exc()
            return False

    @classmethod
    async def remover_favorito(cls, prompt_id: str, usuario_id: str) -> bool:
        try:
            collection = await cls.get_collection(DB_NAME_USER, "users")

            resultado = await collection.update_one(
                {"id": usuario_id}, {"$pull": {"favoritos": prompt_id}}
            )

            if resultado.modified_count > 0:
                logger.info(
                    f"Prompt {prompt_id} removido dos favoritos do usuário {usuario_id}"
                )
                return True
            else:
                documento = await collection.find_one(
                    {"id": usuario_id, "favoritos": prompt_id}
                )
                if not documento:
                    logger.info(
                        f"Prompt {prompt_id} não estava nos favoritos do usuário {usuario_id} ou foi removido"
                    )
                    return True
                else:
                    logger.warning(
                        f"Falha ao remover prompt {prompt_id} dos favoritos do usuário {usuario_id}"
                    )
                    return False

        except Exception as exp:
            logger.error(f"Erro ao remover favorito para o usuário {usuario_id}: {exp}")
            traceback.print_exc()
            return False

    @classmethod
    async def buscar_prompts_favoritos_por_usuario(cls, usuario_id: str) -> List[str]:
        """Busca os IDs de todos os prompts favoritados por um usuário."""
        try:
            collection = await cls.get_collection(DB_NAME_USER, "users")
            documento = await collection.find_one(
                {"id": usuario_id}, {"favoritos": 1, "_id": 0}
            )

            if documento and "favoritos" in documento:
                favoritos = documento["favoritos"]
                logger.info(
                    f"Usuário {usuario_id} tem {len(favoritos)} prompts favoritos: {favoritos}"
                )
                return favoritos

            logger.info(f"Usuário {usuario_id} não tem prompts favoritos ou não existe")
            return []

        except Exception as exp:
            logger.error(
                f"Erro ao buscar prompts favoritos do usuário {usuario_id}: {exp}"
            )
            traceback.print_exc()
            return []

    @classmethod
    async def buscar_prompts_por_autor(cls, autor_id: str) -> List[Dict[str, Any]]:
        try:
            filtros = {"autor_id": autor_id}
            return await cls.listar_prompts_por_filtros(filtros)

        except Exception as exp:
            logger.error(f"Erro ao buscar prompts por autor: {exp}")
            traceback.print_exc()
            return []

    @classmethod
    async def buscar_prompts_publicos(
        cls, limite: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        try:
            collection = await cls.get_collection(DB_NAME_USER, COLLECTION_NAME_PROMPTS)

            cursor = collection.find({"publico": True})

            if limite:
                cursor = cursor.limit(limite)

            prompts = await cursor.to_list(length=limite)

            for prompt in prompts:
                prompt.pop("_id", None)

            return prompts

        except Exception as exp:
            logger.error(f"Erro ao buscar prompts públicos: {exp}")
            traceback.print_exc()
            return []
