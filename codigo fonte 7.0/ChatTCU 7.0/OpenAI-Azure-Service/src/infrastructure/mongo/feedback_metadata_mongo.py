import logging
import traceback
from abc import ABC
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from src.exceptions import MongoException
from src.infrastructure.env import COLLECTION_NAME_FEEDBACK_METADATA, DB_NAME_USER
from src.infrastructure.mongo import mongo

logger = logging.getLogger(__name__)


class FeedbackMetadataMongo(mongo.Mongo, ABC):
    """Gerencia metadados de feedback no MongoDB"""

    @classmethod
    async def _criar_indice_colecao(cls):
        """Cria índices na coleção feedback_metadata"""
        if cls.db is not None:
            collection = cls.db[cls.collection_name]
            try:
                indexes = [
                    {"key": {"_id": 1}, "name": "_id_1"},
                    {"key": {"chat_id": 1}, "name": "chat_id_1"},
                    {"key": {"mensagem_id": 1}, "name": "mensagem_id_1"},
                    {
                        "key": {"chat_id": 1, "mensagem_id": 1},
                        "name": "chat_msg_1",
                    },
                    {"key": {"resolvido": 1}, "name": "resolvido_1"},
                    {"key": {"data_resolucao": 1}, "name": "data_resolucao_1"},
                ]

                await cls.db.command(
                    {
                        "customAction": "UpdateCollection",
                        "collection": cls.collection_name,
                        "indexes": indexes,
                    }
                )

            except Exception as e:
                logger.error(f"Erro ao criar índices de feedback_metadata: {e}")
                raise MongoException(
                    f"Falha ao criar índices da coleção {cls.collection_name}: {e}"
                )
        else:
            raise MongoException(
                f"Falha ao criar indice da collection {cls.collection_name}!"
            )

    @classmethod
    def _criar_id(cls, chat_id: str, mensagem_id: str) -> str:
        """Cria ID único: chat_id + '_' + mensagem_id"""
        return f"{chat_id}_{mensagem_id}"

    @classmethod
    async def criar_ou_atualizar(
        cls,
        chat_id: str,
        mensagem_id: str,
        resolvido: Optional[bool] = None,
        motivo_resolucao: Optional[str] = None,
        usuario: Optional[str] = None,
        autoriza_acesso_interacao: Optional[bool] = None,
        melhoria: Optional[bool] = None,
    ) -> bool:
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_FEEDBACK_METADATA
            )

            doc_id = cls._criar_id(chat_id, mensagem_id)
            agora = datetime.now(timezone.utc)

            update_data = {
                "chat_id": chat_id,
                "mensagem_id": mensagem_id,
                "data_atualizacao": agora.isoformat(),
            }

            if autoriza_acesso_interacao is not None:
                update_data["autoriza_acesso_interacao"] = autoriza_acesso_interacao

            if melhoria is not None:
                update_data["melhoria"] = melhoria
                if not melhoria:
                    update_data.setdefault("melhoria", False)

            if resolvido is not None:
                update_data["resolvido"] = resolvido

                if resolvido:
                    update_data["data_resolucao"] = agora.isoformat()
                    if motivo_resolucao:
                        update_data["motivo_resolucao"] = motivo_resolucao
                    if usuario:
                        update_data["resolvido_por"] = usuario
                else:
                    update_data["data_resolucao"] = None
                    update_data["motivo_resolucao"] = None
                    update_data["resolvido_por"] = None

            resultado = await collection.update_one(
                {"_id": doc_id},
                {
                    "$set": update_data,
                    "$setOnInsert": {"data_criacao": agora.isoformat()},
                },
                upsert=True,
            )

            return True

        except Exception as exp:
            logger.error(f"❌ Erro ao criar/atualizar metadata: {exp}")
            traceback.print_exc()
            return False

    @classmethod
    async def buscar(cls, chat_id: str, mensagem_id: str) -> Optional[Dict[str, Any]]:
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_FEEDBACK_METADATA
            )

            doc_id = cls._criar_id(chat_id, mensagem_id)
            doc = await collection.find_one({"_id": doc_id})

            if doc:
                doc.pop("_id", None)
                return doc

            return None

        except Exception as exp:
            logger.error(f"Erro ao buscar metadata: {exp}")
            traceback.print_exc()
            return None

    @classmethod
    async def buscar_em_lote(
        cls, ids: List[tuple[str, str]]
    ) -> Dict[str, Dict[str, Any]]:
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_FEEDBACK_METADATA
            )

            doc_ids = [cls._criar_id(chat_id, msg_id) for chat_id, msg_id in ids]

            cursor = collection.find({"_id": {"$in": doc_ids}})
            documentos = await cursor.to_list(length=None)

            resultado = {}
            for doc in documentos:
                doc_id = doc.pop("_id")
                resultado[doc_id] = doc

            return resultado

        except Exception as exp:
            logger.error(f"❌ Erro ao buscar metadados em lote: {exp}")
            traceback.print_exc()
            return {}

    @classmethod
    async def deletar(cls, chat_id: str, mensagem_id: str) -> bool:
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_FEEDBACK_METADATA
            )

            doc_id = cls._criar_id(chat_id, mensagem_id)
            resultado = await collection.delete_one({"_id": doc_id})

            if resultado.deleted_count > 0:
                return True

            logger.warning(
                f" Metadata não encontrado: chat={chat_id}, msg={mensagem_id}"
            )
            return False

        except Exception as exp:
            logger.error(f"Erro ao deletar metadata: {exp}")
            traceback.print_exc()
            return False

    @classmethod
    async def registrar_mudanca_historico(
        cls,
        chat_id: str,
        mensagem_id: str,
        situacao_anterior: Optional[str],
        situacao_nova: str,
        usuario: str,
        observacoes: Optional[str] = None,
        motivo_resolucao: Optional[str] = None,
    ) -> bool:
        try:
            collection = await cls.get_collection(DB_NAME_USER, "historico_feedback")

            documento = {
                "chat_id": chat_id,
                "mensagem_id": mensagem_id,
                "acao": "mudanca_situacao",
                "situacao_anterior": situacao_anterior,
                "situacao_nova": situacao_nova,
                "usuario": usuario,
                "data_acao": datetime.now(timezone.utc).isoformat(),
                "observacoes": observacoes,
                "motivo_resolucao": motivo_resolucao,
            }

            await collection.insert_one(documento)

            return True

        except Exception as e:
            logger.error(f"Erro ao registrar histórico: {e}")
            traceback.print_exc()
            return False

    @classmethod
    async def buscar_historico(
        cls, chat_id: str, mensagem_id: str
    ) -> List[Dict[str, Any]]:
        try:
            collection = await cls.get_collection(DB_NAME_USER, "historico_feedback")

            cursor = collection.find({"chat_id": chat_id, "mensagem_id": mensagem_id})

            registros = await cursor.to_list(length=None)

            registros_ordenados = sorted(
                registros, key=lambda x: x.get("data_acao", ""), reverse=True
            )

            return registros_ordenados

        except Exception as e:
            logger.error(f"Erro ao buscar histórico: {e}")
            traceback.print_exc()
            return []

    @classmethod
    async def listar_ids_resolvidos(cls) -> list[dict]:
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_FEEDBACK_METADATA
            )
            cursor = collection.find(
                {"resolvido": True}, {"chat_id": 1, "mensagem_id": 1, "_id": 0}
            )
            return await cursor.to_list(length=None)
        except Exception as exp:
            logger.error(f"Erro ao listar IDs resolvidos: {exp}")
        return []

    @classmethod
    async def listar_ids_por_autorizacao(cls, autoriza: bool) -> list[dict]:
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_FEEDBACK_METADATA
            )
            cursor = collection.find(
                {"autoriza_acesso_interacao": autoriza},
                {"chat_id": 1, "mensagem_id": 1, "_id": 0},
            )
            return await cursor.to_list(length=None)
        except Exception as exp:
            logger.error(f"Erro ao listar IDs por autorização: {exp}")
        return []

    @classmethod
    async def listar_ids_melhoria(cls) -> list[dict]:
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_FEEDBACK_METADATA
            )
            cursor = collection.find(
                {"melhoria": True}, {"chat_id": 1, "mensagem_id": 1, "_id": 0}
            )
            return await cursor.to_list(length=None)
        except Exception as exp:
            logger.error(f"Erro ao listar IDs de melhoria: {exp}")
            traceback.print_exc()
