import logging
import time
import traceback
from typing import Optional

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorClient
from opentelemetry import trace

from src.conf.env import get_configs
from src.domain.schemas import ItemSistema
from src.exceptions import MongoException

configs = get_configs()
logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)

COLLECTION_NAME_DOCUMENTOS = "arquivos"
DB_NAME_DOCUMENTOS = "documentos"


class Mongo:
    client: Optional[AsyncIOMotorClient] = None  # type: ignore
    db = None
    db_name = None
    collection_name = None

    @classmethod
    @tracer.start_as_current_span("conectar")
    async def conectar(cls):
        inicio = time.time()

        cls.client = AsyncIOMotorClient(
            configs.AZURE_COSMOS_CONNECT_STR.get_secret_value(),
            maxConnecting=15,
            minPoolSize=10,
            maxPoolSize=200,
            waitQueueTimeoutMS=100,
            maxIdleTimeMS=1000 * 60 * 1,  # 1 min
        )

        fim = time.time()

        logger.info(f"Tempo gasto com abertura da conexao Cosmos: {(fim - inicio)}")

    @classmethod
    @tracer.start_as_current_span("fechar_conexao")
    async def fechar_conexao(cls):
        inicio = time.time()

        if cls.client:
            cls.client.close()

        fim = time.time()

        logger.info(f"Tempo gasto com fechamento da conexao Cosmos: {(fim - inicio)}")

    @classmethod
    @tracer.start_as_current_span("_get_database")
    async def _get_database(cls, db_name):
        if cls.client is not None:
            cls.db = cls.client[db_name]

            await cls._bd_existis_or_create(db_name)

            return cls.db

    @classmethod
    @tracer.start_as_current_span("get_collection")
    async def get_collection(cls, db_name, collection_name):
        cls.db_name = db_name
        cls.collection_name = collection_name

        if cls.db is None:
            await cls._get_database(db_name)

        if cls.db is not None:
            return cls.db[collection_name]

    @classmethod
    @tracer.start_as_current_span("_bd_existis_or_create")
    async def _bd_existis_or_create(cls, db_name):
        if db_name not in await cls.client.list_database_names():
            # Create a database with 400 RU throughput that can be shared across
            # the DB's collections
            await cls.db.command(
                {"customAction": "CreateDatabase", "offerThroughput": 400}
            )

            logger.info(f"Created db '{db_name}' with shared throughput.\n")

            await cls._criar_colecao()
        else:
            print(f"Using database: '{db_name}'.\n")

    @classmethod
    @tracer.start_as_current_span("_criar_colecao")
    async def _criar_colecao(cls):
        if cls.db is not None:
            if cls.collection_name not in await cls.db.list_collection_names():
                # Creates a unsharded collection that uses the DBs shared throughput
                await cls.db.command(
                    {
                        "customAction": "CreateCollection",
                        "collection": cls.collection_name,
                    }
                )

                logger.info(f"Created collection '{cls.collection_name}'.\n")

                await cls._criar_indice_colecao()
            else:
                logger.info(f"Using collection: '{cls.collection_name}'.\n")
        else:
            raise MongoException(f"Falha ao criar collection {cls.collection_name}!")

    @classmethod
    @tracer.start_as_current_span("_criar_indice_colecao")
    async def _criar_indice_colecao(cls):
        if cls.db is not None:
            collection_pastas = cls.db[cls.collection_name]

            indexes = [
                {"key": {"_id": 1}, "name": "_id_1"},
                {"key": {"usuario": 2}, "name": "_id_2"},
                {"key": {"nome": 3}, "name": "_id_3"},
            ]

            await cls.db.command(
                {
                    "customAction": "UpdateCollection",
                    "collection": cls.collection_name,
                    "indexes": indexes,
                }
            )

            logger.info(
                f"Indexes are: {sorted(await collection_pastas.index_information())}\n"
            )
        else:
            raise MongoException(
                f"Falha ao criar indice da collection {cls.collection_name}!"
            )

    @classmethod
    @tracer.start_as_current_span("busca_por_id")
    async def busca_por_id(
        cls, object_id: str, usr: str, removido: bool | None = False
    ) -> ItemSistema | None:
        pasta = None

        try:
            collection_pastas = await cls.get_collection(
                DB_NAME_DOCUMENTOS, COLLECTION_NAME_DOCUMENTOS
            )

            query = {"_id": ObjectId(object_id), "usuario": usr}

            if removido is not None:
                query["st_removido"] = removido

            logger.info(f"Query: {query}")

            result = await collection_pastas.find_one(query)

            if result:
                pasta = ItemSistema(
                    id=str(result["_id"]),
                    nome=result["nome"],
                    usuario=result["usuario"],
                    st_removido=result["st_removido"],
                    id_pasta_pai=(
                        str(result["id_pasta_pai"])
                        if result["id_pasta_pai"] != -1
                        else result["id_pasta_pai"]
                    ),
                    data_criacao=result["data_criacao"],
                    st_arquivo=result["st_arquivo"],
                    tamanho=result["tamanho"] if "tamanho" in result else None,
                    tipo_midia=result["tipo_midia"] if "tipo_midia" in result else None,
                    nome_blob=result["nome_blob"] if "nome_blob" in result else None,
                    status=result["status"] if "status" in result else None,
                )
        except Exception as exp:
            logger.error(exp)
            traceback.print_exc()

        return pasta

    @classmethod
    @tracer.start_as_current_span("atualizar_nome_blob")
    async def atualizar_nome_blob(
        cls,
        object_id: str,
        usr: str,
        nome_blob: str,
        tipo_midia: str = None,
        nome_arquivo: str = None,
        tamanho: int = None,
    ) -> bool:
        """
        Atualiza o nome_blob, opcionalmente o tipo_midia e o nome do arquivo de um documento.
        """
        try:
            collection_pastas = await cls.get_collection(
                DB_NAME_DOCUMENTOS, COLLECTION_NAME_DOCUMENTOS
            )

            query = {"_id": ObjectId(object_id), "usuario": usr}

            update_data = {"nome_blob": nome_blob}
            if tipo_midia:
                update_data["tipo_midia"] = tipo_midia
            if nome_arquivo:
                update_data["nome"] = nome_arquivo
            if tamanho:
                update_data["tamanho"] = str(tamanho)

            logger.info(f"Atualizando MongoDB - ID: {object_id}, dados: {update_data}")

            result = await collection_pastas.update_one(query, {"$set": update_data})

            if result.modified_count > 0:
                logger.info(f"MongoDB atualizado com sucesso")
                return True
            else:
                logger.warning(f" Nenhum documento foi modificado")
                return False

        except Exception as exp:
            logger.error(f"Erro ao atualizar nome_blob: {exp}")
            traceback.print_exc()
            return False
