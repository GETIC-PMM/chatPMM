from http.client import BAD_REQUEST, CREATED

from fastapi.responses import JSONResponse

from src.domain.peca_etcu import PecaEtcu
from src.exceptions import BusinessException
from src.infrastructure.lang_graph.command.command import Command
from src.infrastructure.lang_graph.dto.command_dtos import ComponentConfigRequestDTO
from src.infrastructure.lang_graph.service.vote_elastic_service import (
    VoteElasticService,
)
from src.infrastructure.security_tokens import DecodedToken


class PartProcessMessageUpdateCommand(Command):
    """
    Comando que atualiza a mensagem do chat especificamente com as pecas passadas
    """

    def __init__(
        self,
        component_config_dto: ComponentConfigRequestDTO,
        decoded_token: DecodedToken,
    ):
        self.component_config_dto = component_config_dto
        self.decoded_token = decoded_token

    async def execute(self) -> JSONResponse:
        if not self.component_config_dto.content_data:
            raise BusinessException(
                message="content_data não pode ser vazio",
                code=BAD_REQUEST,
            )

        content_data_item = self.component_config_dto.content_data[0]

        if content_data_item.get("message_id") is None:
            raise BusinessException(
                message="Deve possuir um message_id",
                code=BAD_REQUEST,
            )

        if not isinstance(content_data_item.get("pecas"), list):
            raise BusinessException(
                message="content_data.peca precisa ser um list",
                code=BAD_REQUEST,
            )

        lista_pecas = [
            PecaEtcu(
                **{
                    **peca,
                    "numero_ordem_peca": int(peca["numero_ordem_peca"]),
                    "codigo": str(peca["codigo"]),
                    "selecionado": str(peca["checked"]),
                }
            )
            for peca in content_data_item["pecas"]
        ]
        message_id = content_data_item["message_id"]

        await VoteElasticService().update_message_pecas_processo(
            chat_id=self.component_config_dto.chat_id,
            message_id=message_id,
            pecas_processo=lista_pecas,
        )

        return JSONResponse(
            content={"status": 0, "data": "Mensagem atualizada com sucesso."},
            status_code=CREATED,
        )
