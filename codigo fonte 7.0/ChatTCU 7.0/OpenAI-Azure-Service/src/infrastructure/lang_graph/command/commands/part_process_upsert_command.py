from http.client import BAD_REQUEST, CREATED

from fastapi.responses import JSONResponse

from src.domain.component_config import ComponentConfig
from src.domain.part_process import PartProcess
from src.exceptions import BusinessException
from src.infrastructure.lang_graph.command.command import Command
from src.infrastructure.lang_graph.dto.command_dtos import ComponentConfigRequestDTO
from src.infrastructure.security_tokens import DecodedToken
from src.service import component_config_service as component_service


class PartProcessUpsertCommand(Command):
    def __init__(
        self,
        component_config_dto: ComponentConfigRequestDTO,
        decoded_token: DecodedToken,
    ):
        self.component_config_dto = component_config_dto
        self.decoded_token = decoded_token

    async def execute(self) -> JSONResponse:
        component_config = self._validate_and_parse(self.component_config_dto)
        compoenent_returned = await self._insert_or_update_component_config(
            component_config
        )
        return JSONResponse(
            content={"status": 0, "data": compoenent_returned.model_dump_json()},
            status_code=CREATED,
        )

    async def _insert_or_update_component_config(
        self, component_config: ComponentConfig
    ) -> ComponentConfig:
        component_config.autor = self.decoded_token.login
        return await component_service.inserir_ou_atualizar_component_config(
            component_config, is_cache=False
        )

    def _validate_and_parse(
        self, component_config_dto: ComponentConfigRequestDTO
    ) -> ComponentConfig:
        # cast do ComponentConfigRequestDTO para entidade ComponentConfig
        component = ComponentConfig.from_dto(
            component_config_dto, self.decoded_token.login
        )

        # cast com validação dos dados que estão no content_data do ComponentConfig
        # que são os dados de interesse para o PartProcess
        self.is_valid_content_data(component_config_dto.content_data, PartProcess)

        if component.thread_id is None or component.thread_id == "":
            raise BusinessException(
                "thread_id não pode ser vazio ou nulo para persistência ou atualização.",
                code=BAD_REQUEST,
            )

        return component
