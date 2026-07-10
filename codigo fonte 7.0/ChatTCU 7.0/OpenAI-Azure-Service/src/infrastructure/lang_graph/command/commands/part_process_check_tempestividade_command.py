from http.client import BAD_REQUEST, OK

from fastapi.responses import JSONResponse

from src.domain.component_config import ComponentConfig
from src.exceptions import BusinessException
from src.infrastructure.env import get_modelo_padrao
from src.infrastructure.lang_graph.command.command import Command
from src.infrastructure.lang_graph.dto.command_dtos import ComponentConfigRequestDTO
from src.infrastructure.lang_graph.utils.llm_streams_utils import LLMHandler
from src.infrastructure.security_tokens import DecodedToken
from src.service.tempestividade_service import TempestividadeService


class PartProcessCheckTempestividadeCommand(Command):
    """
    Checa a tempestividade de um Recurso com base na Ciência de uma Comunicação de uma determinado Acórdão.
    """

    def __init__(
        self,
        component_config_dto: ComponentConfigRequestDTO,
        decoded_token: DecodedToken,
    ):
        self.component_config_dto = component_config_dto
        self.decoded_token = decoded_token

    async def execute(self) -> JSONResponse:
        codigo_processo, codigo_recurso, codigo_acordao = self._validate_and_parse(
            self.component_config_dto
        )
        resposta = await self._check_tempestividade(
            codigo_processo, codigo_recurso, codigo_acordao
        )
        return JSONResponse(
            content={"status": 0, "data": resposta},
            status_code=OK,
        )

    def _validate_and_parse(
        self, component_config_dto: ComponentConfigRequestDTO
    ) -> ComponentConfig:
        # cast do ComponentConfigRequestDTO para entidade ComponentConfig
        component = ComponentConfig.from_dto(
            component_config_dto, self.decoded_token.login
        )

        if component.content_data is None or component.content_data[0] == None:
            raise BusinessException(
                "content_data não pode ser vazio, deve conter uma lista, com pelo menos um item.",
                code=BAD_REQUEST,
            )

        codigo_processo = component.content_data[0].get("codigo_processo")
        codigo_recurso = component.content_data[0].get("codigo_recurso")
        codigo_acordao = component.content_data[0].get("codigo_acordao")

        if not codigo_processo or not codigo_recurso or not codigo_acordao:
            raise BusinessException(
                "Os campos codigo_processo, codigo_recurso e codigo_acordao são obrigatórios.",
                code=BAD_REQUEST,
            )

        return codigo_processo, codigo_recurso, codigo_acordao

    async def _check_tempestividade(
        self, codigo_processo: str, codigo_recurso: str, codigo_acordao: str
    ) -> ComponentConfig:
        llm_handler = LLMHandler(
            entraid_token=self.decoded_token,
            model_name=get_modelo_padrao(self.decoded_token),
            verbose=False,
            temperature=0,
            stream=False,
            sse_handler=None,
        )

        return await TempestividadeService().processar_tempestividade(
            codigo_processo,
            codigo_recurso,
            codigo_acordao,
            self.decoded_token.login,
            llm_handler,
        )
