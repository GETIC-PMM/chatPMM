import logging
import traceback
from abc import ABC
from typing import Optional

from src.domain.agent_config import AgentConfig
from src.exceptions import MongoException
from src.infrastructure.env import COLLECTION_NAME_AGENTS, DB_NAME_AGENTS
from src.infrastructure.mongo import mongo

logger = logging.getLogger(__name__)


class BaseConhecimentoMongo(mongo.Mongo, ABC):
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

            logger.info(
                f"Indexes are: {sorted(await collection.index_information())}\n"
            )
        else:
            raise MongoException(
                f"Falha ao criar indice da collection {cls.collection_name}!"
            )

    @classmethod
    async def listar_bases_disponiveis(cls):
        logger.info("Carrega a lista de bases de conhecimento disponíveis")
        try:
            collection_pastas = await cls.get_collection(
                DB_NAME_AGENTS, COLLECTION_NAME_AGENTS
            )

            query = collection_pastas.find()
            return await query.to_list(length=None)
        except Exception as exp:
            logger.error(exp)
            traceback.print_exc()

        return []

    # @classmethod
    # async def inserir_base(cls, agent: AgentConfig) -> AgentConfig:
    #     try:
    #         collection_pastas = await cls.get_collection(
    #             DB_NAME_AGENTS, COLLECTION_NAME_AGENTS
    #         )
    #
    #         item = {
    #             "label_agente": agent.labelAgente,
    #             "value_agente": agent.valueAgente,
    #             "selected": False,
    #             "quebra_gelo": agent.quebraGelo,
    #             "autor": agent.autor,
    #             "descricao": agent.descricao,
    #             "icon": agent.icon,
    #             "data_criacao": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    #             "st_removido": False,
    #             "is_agent_default": False,
    #         }
    #
    #         result = await collection_pastas.insert_one(item)
    #
    #         logger.info(f"Agent inserido no Mongo com _id {result.inserted_id}!\n")
    #
    #         agent.id = str(result.inserted_id)
    #
    #         return agent
    #     except Exception as exp:
    #         logger.error(exp)
    #         traceback.print_exc()

    # @classmethod
    # async def remover_agent(cls, value_agente: str) -> bool:

    #     try:
    #         collection_pastas = await cls.get_collection(
    #             DB_NAME_AGENTS, COLLECTION_NAME_AGENTS
    #         )

    #         result = await collection_pastas.delete_many({"value_agente": value_agente})

    #         logger.info(f"Agents removidos do Mongo: {result.deleted_count}!\n")

    #         return result.deleted_count > 0
    #     except Exception as exp:
    #         logger.error(f"Erro ao remover agent: {exp}")
    #         traceback.print_exc()
    #         return False

    @classmethod
    async def buscar_base_por_value(cls, value_agente: Optional[str]) -> Optional[dict]:
        try:
            collection_pastas = await cls.get_collection(
                DB_NAME_AGENTS, COLLECTION_NAME_AGENTS
            )
            if value_agente is None:
                agent_data = await collection_pastas.find_one(
                    {"value_agente": {"$exists": True}}
                )
            else:
                agent_data = await collection_pastas.find_one(
                    {"value_agente": value_agente}
                )
            if agent_data:
                result = {
                    "valueAgente": agent_data.get("value_agente"),
                    "instrucoes": agent_data.get("instrucoes", ""),
                    "few_shot_learning": agent_data.get("few_shot_learning", ""),
                    "data_atualizacao": agent_data.get("data_atualizacao", None),
                }
                return result

        except Exception as exp:
            logger.error(exp)
            traceback.print_exc()
        return None

    @classmethod
    async def atualizar_base(cls, base: AgentConfig) -> Optional[AgentConfig]:
        try:
            collection = await cls.get_collection(
                DB_NAME_AGENTS, COLLECTION_NAME_AGENTS
            )
            base_doc = cls.para_entidade(base)
            resultado = await collection.update_one(
                {"_id": base.id}, {"$set": base_doc}
            )
            if resultado.modified_count > 0:
                base.id = str(base.id)
                return base
            return None
        except Exception as erro:
            logger.error(f"Erro ao atualizar base de conhecimento: {erro}")
            traceback.print_exc()
            return None

    @classmethod
    async def buscar_por_value(cls, value_agente: str):
        try:
            collection_pastas = await cls.get_collection(
                DB_NAME_AGENTS, COLLECTION_NAME_AGENTS
            )
            agente = await collection_pastas.find_one({"value_agente": value_agente})
            if agente:
                return agente
            else:
                return {}
        except Exception as exp:
            logger.error(exp)
            traceback.print_exc()

    @staticmethod
    def para_dto(doc: dict) -> AgentConfig:
        return AgentConfig(
            id=str(doc.get("_id") or doc.get("id")),
            labelAgente=doc["label_agente"],
            valueAgente=doc.get("value_agente"),
            selected=doc.get("selected", False),
            instrucoes=doc.get("instrucoes"),
            fewShopLearning=doc.get("few_shot_learning"),
            quebraGelo=doc.get("quebra_gelo", []),
            autor=doc.get("autor", ""),
            descricao=doc.get("descricao", ""),
            icon=doc.get("icon"),
            dataCriacao=doc.get("data_criacao"),
            dataAtualizacao=doc.get("data_atualizacao"),
            stRemovido=doc.get("st_removido", False),
            isAgentDefault=doc.get("is_agent_default", False),
        )

    @staticmethod
    def para_entidade(agent: AgentConfig) -> dict:
        return {
            "label_agente": agent.labelAgente,
            "value_agente": agent.valueAgente,
            "selected": agent.selected,
            "instrucoes": agent.instrucoes,
            "few_shot_learning": agent.fewShopLearning,
            "quebra_gelo": agent.quebraGelo,
            "autor": agent.autor,
            "descricao": agent.descricao,
            "icon": agent.icon,
            "data_criacao": agent.dataCriacao,
            "data_atualizacao": agent.dataAtualizacao,
            "st_removido": agent.stRemovido,
            "is_agent_default": agent.isAgentDefault,
        }
