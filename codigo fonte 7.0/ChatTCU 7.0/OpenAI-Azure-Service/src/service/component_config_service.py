import logging

from fastapi import status

from src.domain.component_config import ComponentConfig
from src.exceptions import BusinessException
from src.infrastructure.mongo.component_config_mongo import ComponentConfigMongo

logger = logging.getLogger(__name__)


async def inserir_ou_atualizar_component_config(
    component_config: ComponentConfig, is_cache: bool = False
) -> ComponentConfig:
    """Utiliza a camada dao para inserir ou atualizar um component config

    Obs.: Importante frisar que as **classes especializadas chamadoras** devem realizar a validação dos dados
    mas profunda e específica do que a realizada aqui
    """
    try:
        logger.info("Inserindo ou atualizando o component config")

        if component_config.autor == None or component_config.autor == "":
            raise BusinessException(
                "Usuário não identificado", code=status.HTTP_401_UNAUTHORIZED
            )

        component = await ComponentConfigMongo.inserir_ou_atualizar_component_config(
            component=component_config, is_cache=is_cache
        )

        logger.info("finalizou a UPSERT de um Component Config")
        return component
    except BusinessException as be:
        raise be

    except Exception as e:
        logger.error(f"Erro ao inserir ou atualizar component config: {e}")
        raise BusinessException(
            "Erro ao inserir ou atualizar component config",
            code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


async def get_component_config_by(
    chat_id: str, agent_id: int, component_name: str
) -> ComponentConfig:
    """Retorna **UM ComponentConfig** com base no chat_id, agent_id e component_name, caso exista."""

    try:
        logger.info(
            f"Buscando component config por chat_id: {chat_id}, agent_id: {agent_id}, component_name: {component_name}"
        )

        component = await ComponentConfigMongo.get_component_config_by(
            chat_id=chat_id, agent_id=agent_id, component_name=component_name
        )

        return component
    except Exception as e:
        logger.error(f"Erro ao buscar component config: {e}")
        raise BusinessException(
            "Erro ao buscar component config",
            code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
