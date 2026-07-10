import datetime
import logging

import pytz
from azure.cosmos import CosmosClient, PartitionKey
from pymongo import MongoClient

from src.services import utils

logger = logging.getLogger(__name__)
tracer = utils.get_tracer()


def get_cosmos_client(cosmos_connect_str):
    with tracer.start_as_current_span("get_cosmos_client") as span:
        try:
            # os.environ["AZURE_COSMOS_EMULATOR_CERTIFICATE_PATH"] = ""
            logger.info(f"Conectando ao Cosmos DB com a string de conexão: {cosmos_connect_str}")
            client = CosmosClient.from_connection_string(
                cosmos_connect_str,
                # connection_verify=False
            )
            logger.info("CosmosClient criado com sucesso.")
            span.add_event("CosmosClient criado com sucesso.")
            return client
        except Exception as e:
            logger.error(f"Erro ao criar CosmosClient: {e}")
            span.record_exception(e)
            raise


def get_cosmos_mongo_client(mongo_connect_str):
    """
    Retorna um cliente MongoDB para Cosmos DB API Mongo.
    """
    with tracer.start_as_current_span("get_cosmos_mongo_client") as span:
        try:
            logger.info(f"Conectando ao Cosmos DB (API Mongo) com a string: {mongo_connect_str}")
            client = MongoClient(mongo_connect_str, tls=True, retryWrites=False)
            logger.info("MongoClient (Cosmos Mongo API) criado com sucesso.")
            span.add_event("MongoClient (Cosmos Mongo API) criado com sucesso.")
            return client
        except Exception as e:
            logger.error(f"Erro ao criar MongoClient para Cosmos Mongo API: {e}")
            span.record_exception(e)
            raise


def get_container(cosmos_connect_str, cosmos_db="logsdb", cosmos_container="cargas"):
    with tracer.start_as_current_span("get_container") as span:
        try:
            client = get_cosmos_client(cosmos_connect_str)
            db = client.create_database_if_not_exists(id=cosmos_db)
            logger.info(f"Database '{cosmos_db}' verificado/criado.")
            container = db.create_container_if_not_exists(
                id=cosmos_container,
                partition_key=PartitionKey(path="/indice"),
                offer_throughput=400,
            )
            logger.info(f"Container '{cosmos_container}' verificado/criado.")
            span.add_event(f"Container '{cosmos_container}' pronto.")
            return container
        except Exception as e:
            logger.error(f"Erro ao obter container do Cosmos DB: {e}")
            span.record_exception(e)
            raise


def update_data_atualizacao(
    document_id,
    data_atualizacao=None,
    cosmos_client=None,
    cosmos_db="agents_data",
    cosmos_container="agents",
):
    """
    Atualiza o campo 'data_atualizacao' de um documento pelo id.
    Se data_atualizacao não for informado, usa o timestamp atual em Brasília.
    """
    try:
        db = cosmos_client[cosmos_db]
        collection = db[cosmos_container]
        # Garante que será string no formato desejado
        if data_atualizacao is None:
            brasilia_tz = pytz.timezone("America/Sao_Paulo")
            now = datetime.datetime.now(brasilia_tz).strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(data_atualizacao, datetime.datetime):
            now = data_atualizacao.strftime("%Y-%m-%d %H:%M:%S")
        else:
            now = str(data_atualizacao)
        result = collection.update_one({"_id": document_id}, {"$set": {"data_atualizacao": now}})
        logger.info(f"Campo 'data_atualizacao' atualizado para {now} no documento {document_id}")
        return result.modified_count
    except Exception as e:
        logger.error(f"Erro ao atualizar 'data_atualizacao': {e}")
        raise


def update_few_shot_learning(
    document_id,
    few_shot_learning=None,
    cosmos_client=None,
    cosmos_db="agents_data",
    cosmos_container="agents",
):
    """
    Atualiza o campo 'few_shot_learning' de um documento pelo id.
    Se few_shot_learning não for informado, usa um valor padrão.
    """
    try:
        db = cosmos_client[cosmos_db]
        collection = db[cosmos_container]
        # Garante que será no formato desejado
        if few_shot_learning is None:
            value = ""  # ou outro valor padrão desejado
        elif isinstance(few_shot_learning, (dict, list)):
            value = few_shot_learning
        else:
            value = str(few_shot_learning)
        result = collection.update_one({"_id": document_id}, {"$set": {"few_shot_learning": value}})
        logger.info(f"Campo 'few_shot_learning' atualizado no documento {document_id}")
        return result.modified_count
    except Exception as e:
        logger.error(f"Erro ao atualizar 'few_shot_learning': {e}")
        raise


def update_instrucoes(
    document_id,
    instrucoes=None,
    cosmos_client=None,
    cosmos_db="agents_data",
    cosmos_container="agents",
):
    """
    Atualiza o campo 'instrucoes' de um documento pelo id.
    Se instrucoes não for informado, usa string vazia.
    """
    try:
        db = cosmos_client[cosmos_db]
        collection = db[cosmos_container]
        if instrucoes is None:
            value = ""
        elif isinstance(instrucoes, (dict, list)):
            value = instrucoes
        else:
            value = str(instrucoes)

        result = collection.update_one({"_id": document_id}, {"$set": {"instrucoes": value}})
        logger.info(f"Campo 'instrucoes' atualizado no documento {document_id}")
        return result.modified_count
    except Exception as e:
        logger.error(f"Erro ao atualizar 'instrucoes': {e}")
        raise


def get_agente_id_by_value(client, value_cosmos_name, cosmos_db="agents_data", cosmos_container="agents"):
    """
    Busca o _id (ou id) do documento pelo campo label_agente na collection agents_data.agents.
    Retorna o id se encontrado, senão None.
    """
    with tracer.start_as_current_span("get_agente_id_by_label") as span:
        try:
            db = client[cosmos_db]
            collection = db[cosmos_container]
            doc = collection.find_one({"value_agente": value_cosmos_name})
            if doc:
                _id = str(doc.get("_id") or doc.get("id"))
                logger.info(f"Encontrado agente '{value_cosmos_name}' com id: {_id}")
                span.add_event(f"Encontrado agente '{value_cosmos_name}' com id: {_id}")
                return _id
            logger.warning(f"Agente '{value_cosmos_name}' não encontrado.")
            span.add_event(f"Agente '{value_cosmos_name}' não encontrado.")
            return None
        except Exception as e:
            logger.error(f"Erro ao buscar agente '{value_cosmos_name}': {e}")
            span.record_exception(e)
            raise


def acao_atualiza_cosmos(ambiente, value_cosmos_name, data_atualizacao):
    """
    Atualiza a data de atualização do agente no Cosmos DB.
    """
    with tracer.start_as_current_span("acao_atualiza_cosmos") as span:
        # Cria conexão com o Cosmos DB
        cosmos_client = get_cosmos_mongo_client(ambiente.cosmos_connect_str)
        if cosmos_client:
            id_document = get_agente_id_by_value(cosmos_client, value_cosmos_name)
            if id_document is None:
                logger.error(f"Agente '{value_cosmos_name}' não encontrado no Cosmos DB.")
                utils.write_cron_log(f"[{value_cosmos_name}] Agente não encontrado no Cosmos DB.")
                return
            update_data_atualizacao(id_document, data_atualizacao=data_atualizacao, cosmos_client=cosmos_client)
            span.add_event(f"Data de atualização do agente '{value_cosmos_name}' atualizada no Cosmos DB.")
        else:
            logger.error("Falha ao conectar ao Cosmos DB.")
            span.add_event("Falha ao conectar ao Cosmos DB.")


def acao_atualiza_few_shot_learning(ambiente, value_cosmos_name, few_shot_learning, instrucoes=None):
    """
    Atualiza os campos 'few_shot_learning' e, opcionalmente, 'instrucoes' do agente no Cosmos DB (API Mongo).
    """
    cosmos_client = get_cosmos_mongo_client(ambiente.cosmos_connect_str)
    if not cosmos_client:
        logger.error("Falha ao conectar ao Cosmos DB (Mongo API).")
        return

    id_document = get_agente_id_by_value(cosmos_client, value_cosmos_name)
    if id_document is None:
        logger.error(f"Agente '{value_cosmos_name}' não encontrado no Cosmos DB.")
        utils.write_cron_log(f"[{value_cosmos_name}] Agente não encontrado no Cosmos DB.")
        return

    try:
        update_few_shot_learning(
            id_document,
            few_shot_learning=few_shot_learning,
            cosmos_client=cosmos_client,
        )

        if instrucoes is not None:
            update_instrucoes(
                id_document,
                instrucoes=instrucoes,
                cosmos_client=cosmos_client,
            )

        logger.info(
            f"few_shot_learning{' e instrucoes' if instrucoes is not None else ''} atualizados para agente "
            f"{value_cosmos_name} (id={id_document})"
        )
    except Exception as e:
        logger.error(f"Erro ao atualizar campos do agente '{value_cosmos_name}': {e}")
        raise
