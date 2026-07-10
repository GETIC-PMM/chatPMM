import logging
import re

from src.core.agents.vote_2_state import Vote2State
from src.domain.component_config import ComponentConfig
from src.domain.papel_enum import PapelEnum
from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkResponseDTO,
    ChunkResponseTypeEnum,
    ChunkStatusTypeEnum,
)
from src.infrastructure.lang_graph.dto.vote_request import DocumentoVotePartProcessDTO
from src.infrastructure.lang_graph.service.vote_elastic_service import (
    VoteElasticService,
)
from src.infrastructure.lang_graph.utils.filtrar_pecas_util import (
    filtrar_pecas_para_envio,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.lang_graph.utils.vote_utils import (
    filtrar_ultimas_pecas_por_tipo,
)
from src.service import component_config_service as component_service

logger = logging.getLogger(__name__)


class PersistProcessPartsNode:
    def __init__(self, sse_handler: EventSseStreamHandler):
        self.sse_handler = sse_handler
        self.vote_elastic = VoteElasticService()

    async def __call__(self, state: Vote2State):
        pecas_default = []
        try:
            vote_request = state.get("vote_request")
            chat_id = state.get("chat_id")
            pecas = state.get("pecas", [])

            # Filtra as peças para envio e pré-seleção
            if vote_request.tipo_geracao in ["TCE", "AC"]:
                pecas_default = filtrar_ultimas_pecas_por_tipo(
                    pecas,
                    1,
                    [
                        "Instrução",
                        "Parecer do Ministério Público",
                    ],
                )
            elif vote_request.tipo_geracao in ["CC"]:
                pecas_default = filtrar_ultimas_pecas_por_tipo(
                    pecas,
                    1,
                    ["Instrução"],
                )
            pecas_filtradas = filtrar_pecas_para_envio(pecas, vote_request.tipo_geracao)

            # Formata a mensagem do sistema (pode reutilizar a funcao do outro nó ou criar utilitário)
            np = state["vote_request"].prompt_usuario
            numero_processo = re.sub(r"\D", "", np).zfill(11)
            msg_system = f"Pelo número que informou **{numero_processo}**, localizei algumas peças desse processo."

            # Adiciona mensagem no chat Elastic
            mensagem_elastic_id = await self.vote_elastic.add_message_to_chat(
                chat_id=chat_id,
                content=msg_system,
                role=PapelEnum.SYSTEM,
                vote_request=vote_request,
            )

            # Envia metadados com mensagem_elastic_id via SSE
            await self.sse_handler.send_metadata_as_done(
                {
                    "chat_id": chat_id,
                    "thread_id_checkpoint": vote_request.thread_id_checkpoint,
                    "partsProcess": [
                        peca.model_dump() for peca in pecas_filtradas[:100]
                    ],
                    "partsProcessSelected": [
                        peca.model_dump() for peca in pecas_default
                    ],
                    "mensagem_elastic_id": mensagem_elastic_id,
                },
                self.__class__.__name__,
            )

            # Salva pré-seleção e cache no componente
            content_data = [
                DocumentoVotePartProcessDTO(**peca.model_dump(exclude_none=True))
                for peca in pecas_default
            ]

            content_cache_todas_pecas = [
                DocumentoVotePartProcessDTO(**peca.model_dump(exclude_none=True))
                for peca in pecas_filtradas[:100]
            ]

            component_config = ComponentConfig(
                chat_id=chat_id,
                agent_id=(
                    vote_request.tipo_geracao.lower()
                    if vote_request.tipo_geracao
                    else "voto"
                ),
                component_name="PartsProcessLegacy",
                thread_id=vote_request.thread_id_checkpoint,
                content_data=[data.model_dump() for data in content_data],
                autor=state["token"].login,
                cache=[data.model_dump() for data in content_cache_todas_pecas],
            )

            await component_service.inserir_ou_atualizar_component_config(
                component_config, is_cache=True
            )

            return state

        except Exception as erro:
            logger.error(
                "Erro ao persistir mensagem e salvar pré-seleção", exc_info=True
            )
            chunk_error = ChunkResponseDTO(
                type_msg=ChunkResponseTypeEnum.MESSAGE,
                status_node=ChunkStatusTypeEnum.ERROR,
                node_name="persist_process_parts",
                content="Erro ao salvar dados do processo. Tente novamente.",
            )
            await self.sse_handler.send_event(chunk_error)
            raise
