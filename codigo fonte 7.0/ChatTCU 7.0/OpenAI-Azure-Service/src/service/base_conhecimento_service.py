import logging
from datetime import datetime
from typing import List, Optional

from src.domain.agent_config import AgentConfig
from src.domain.schemas import ChatGptInput
from src.infrastructure import env
from src.infrastructure.mongo.base_conhecimento_mongo import BaseConhecimentoMongo
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.roles import DESENVOLVEDOR, PREVIEW
from src.infrastructure.security_tokens import DecodedToken

logger = logging.getLogger(__name__)


async def listar_bases_disponiveis(token: DecodedToken) -> List[AgentConfig]:
    logger.info(f"Carrega a lista de agentes: {token.login}")

    dev_or_preview = DESENVOLVEDOR in token.siga_roles or PREVIEW in token.siga_roles

    lista_bases = await BaseConhecimentoMongo.listar_bases_disponiveis()
    retorno = []
    for base in lista_bases:
        base_dto = AgentConfig(
            labelAgente=base["label_agente"],
            valueAgente=base["value_agente"],
            selected=base["selected"],
            quebraGelo=base["quebra_gelo"],
            autor=base["autor"],
            descricao=base["descricao"],
            icon=base["icon"],
            instrucoes=base["instrucoes"],
            fewShopLearning=base.get("few_shot_learning"),
            dataAtualizacao=base.get("data_atualizacao"),
            stRemovido=base.get("st_removido"),
            isAgentDefault=base.get("is_agent_default"),
            id=str(base.get("_id") or base.get("id")),
        )

        if dev_or_preview:
            retorno.append(base_dto)
        else:
            if base_dto.valueAgente not in ["PERFISETCU", "AGP_RUDI", "AGP_CONECTA"]:
                retorno.append(base_dto)

    return retorno


async def verifica_prompt_customizado(chat_input: ChatGptInput):
    if chat_input.prompt_sistema is None:
        Bcolors.print_bold_red(
            "Prompt de sistema não encontrado, buscando na base de conhecimento"
        )
        value_agent = chat_input.tool_selecionada
        if value_agent:
            try:
                agent_info = await BaseConhecimentoMongo.buscar_base_por_value(
                    value_agent
                )
                return (
                    agent_info.get("instrucoes")
                    + agent_info.get("few_shot_learning", "")
                    if agent_info
                    else None
                )
            except Exception as e:
                logger.error(f"Erro ao buscar agent para a tool '{value_agent}': {e}")
        else:
            agent_info = await BaseConhecimentoMongo.buscar_base_por_value(None)
            return (
                agent_info.get("instrucoes") + agent_info.get("few_shot_learning", "")
                if agent_info
                else None
            )
    return chat_input.prompt_sistema


async def atualizar_data_atualizacao(
    tool_selecionada: str, data_atualizacao: Optional[str] = None
):
    agora = datetime.now(env.FUSO_BR).strftime(env.FORMATO_DATA_HORA)
    base = await BaseConhecimentoMongo.buscar_por_value(tool_selecionada)
    base_dto = AgentConfig(
        labelAgente=base["label_agente"],
        valueAgente=base["value_agente"],
        selected=base["selected"],
        quebraGelo=base["quebra_gelo"],
        autor=base["autor"],
        descricao=base["descricao"],
        icon=base["icon"],
        instrucoes=base["instrucoes"],
        fewShopLearning=base.get("few_shot_learning"),
        dataAtualizacao=data_atualizacao if data_atualizacao else agora,
        stRemovido=base.get("st_removido"),
        isAgentDefault=base.get("is_agent_default"),
        id=str(base.get("_id") or base.get("id")),
    )
    logger.info(
        f"Atualizando data de atualização da base de conhecimento {tool_selecionada} para {agora}"
    )
    await BaseConhecimentoMongo.atualizar_base(base_dto)

    return base_dto


async def obter_por_value(tool_selecionada: str):
    return await BaseConhecimentoMongo.buscar_base_por_value(tool_selecionada)
