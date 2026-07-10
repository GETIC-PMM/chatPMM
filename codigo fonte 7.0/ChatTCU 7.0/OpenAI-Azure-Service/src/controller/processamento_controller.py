import logging

from bson import ObjectId
from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import StreamingResponse
from starlette.responses import JSONResponse

from src.decorator.langfuse_tracing import langfuse
from src.domain.schemas import ResponsePadrao
from src.infrastructure.role_checker import RoleChecker
from src.infrastructure.roles import DESENVOLVEDOR, PREVIEW
from src.service.processamento_service import ProcessamentoService
from src.util.app_verification import verificar_app_origem

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "/{id_processamento}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW]))],
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ResponsePadrao},
        status.HTTP_400_BAD_REQUEST: {"model": ResponsePadrao},
    },
    name="Consultar processamento por ID",
    description="Endpoint para consultar um processamento pelo seu ID",
    include_in_schema=True,
)
@langfuse()
async def consultar_processamento(
    id_processamento: str,
    request: Request,
):
    try:
        app_origem = request.state.decoded_token.azp

        valid_app_origens = await verificar_app_origem(app_origem)

        if app_origem not in valid_app_origens:
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"detail": "App origem não autorizado."},
            )

        try:
            object_id = ObjectId(id_processamento)
        except Exception:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"detail": "ID de processamento inválido."},
            )

        processamento_service = ProcessamentoService()
        processamento = await processamento_service.buscar_processamento_por_id(
            object_id
        )

        if not processamento:
            return JSONResponse(
                status_code=status.HTTP_404_NOT_FOUND,
                content={"detail": "Processamento não encontrado."},
            )

        if isinstance(processamento, StreamingResponse):
            return processamento

        processamento["_id"] = str(processamento["_id"])

        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content=processamento,
        )

    except Exception as erro:
        logger.error(f"Erro ao consultar processamento {id_processamento}: {erro}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Erro interno ao consultar processamento."},
        )
