from http.client import BAD_REQUEST, OK
from typing import List

from fastapi.responses import JSONResponse

from src.domain.component_config import ComponentConfig
from src.exceptions import BusinessException
from src.infrastructure.lang_graph.command.command import Command
from src.infrastructure.lang_graph.dto.command_dtos import ComponentConfigRequestDTO
from src.infrastructure.lang_graph.dto.vote_request import DocumentoVotePartProcessDTO
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedToken
from src.service import component_config_service


class PartProcessFetchSelectedCommand(Command):
    def __init__(
        self,
        component_config_dto: ComponentConfigRequestDTO,
        decoded_token: DecodedToken,
    ):
        self.component_config_dto = component_config_dto
        self.decoded_token = decoded_token

    def _cast_dict_to_component_config(
        self, dict_part_process: dict
    ) -> ComponentConfig:
        return ComponentConfig(**dict_part_process)

    async def execute(self) -> List[ComponentConfig]:
        component_dto = self._validate_and_parse_to_component_config(
            self.component_config_dto
        )

        # pegar a configuração do componente salva, onde está a seleção por chat_id, agent_id E component_name
        component_config = await component_config_service.get_component_config_by(
            component_dto.chat_id, component_dto.agent_id, component_dto.component_name
        )

        if (
            component_config is None
            or not isinstance(component_config.cache, list)
            or not all(isinstance(item, dict) for item in component_config.cache)
        ):
            raise BusinessException(
                message="component_config.cache precisa ser um list de dict",
                code=BAD_REQUEST,
            )

        if not isinstance(component_config.content_data, list) or not all(
            isinstance(item, dict) for item in component_config.content_data
        ):
            raise BusinessException(
                message="component_config.content_data precisa ser um list de dict",
                code=BAD_REQUEST,
            )

        codigos_selecionados = {
            str(peca["codigo"]): str(peca["tipo_documento_equivalente"])
            for peca in component_config.content_data
        }

        pecas_final: list[DocumentoVotePartProcessDTO] = []
        for documento in component_config.cache:
            doc = DocumentoVotePartProcessDTO(**documento)

            codigo_str = str(documento["codigo"])
            if codigo_str in codigos_selecionados:
                doc.checked = True
                doc.tipo_documento_equivalente = codigos_selecionados[codigo_str]

            pecas_final.append(doc)
        Bcolors.print_bold_blue(f"Tem thread_id: {component_config.thread_id}")
        return JSONResponse(
            content={
                "status": 0,
                "data": {
                    "lista": [peca.model_dump_json() for peca in pecas_final],
                    "thread_id": (
                        component_config.thread_id if component_config else None
                    ),
                    "chat_id": component_config.chat_id if component_config else None,
                    "component_name": (
                        component_config.component_name if component_config else None
                    ),
                },
            },
            status_code=OK,
        )

    def _validate_and_parse_to_component_config(
        self, component_config_dto: ComponentConfigRequestDTO
    ) -> tuple[str, ComponentConfigRequestDTO]:
        content_data = component_config_dto.content_data

        if content_data and isinstance(content_data, list):
            return component_config_dto

        raise BusinessException(
            message="Ocorreu um erro ao validar a entrada",
            code=BAD_REQUEST,
        )
