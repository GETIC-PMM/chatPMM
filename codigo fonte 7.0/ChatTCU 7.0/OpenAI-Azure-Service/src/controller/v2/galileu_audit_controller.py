import logging

from fastapi import APIRouter, Depends, Request, status
from starlette.responses import StreamingResponse

from src.domain.schemas import ResponseException, ResponsePadrao
from src.infrastructure.role_checker import RoleChecker
from src.infrastructure.roles import COMUM, DESENVOLVEDOR, PREVIEW
from src.service.galileu_audit_service import GalileuAuditService, GeminiInput

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/chat",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponsePadrao},
        status.HTTP_401_UNAUTHORIZED: {
            "model": ResponseException,
            "description": "Usuário não autenticado",
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ResponseException,
            "description": "Usuário Sem permissão para realizar operação",
        },
    },
    name="Endpoint de auditoria do galileu",
    description="Endpoint criado temporariamente para auditoria do galileu",
    include_in_schema=False,
)
async def galileu_audit(gemini_input: GeminiInput, request: Request):
    # log estruturado
    logger.info("===== GEMINI INPUT (DIRECT CALL) =====")
    logger.info(f"Model: {gemini_input.model}")

    token = request.state.decoded_token
    app_origem = token.azp

    try:
        service = GalileuAuditService(
            chatinput=gemini_input, token=token, app_origem=app_origem
        )

        result = await service.generate_content(gemini_input)

        if gemini_input.generationConfig and gemini_input.generationConfig.stream:
            return StreamingResponse(result, media_type="application/x-ndjson")
        else:
            return result
    except Exception as e:
        logger.error(f"Erro ao processar auditoria galileu: {e}")
        return {"status": "error", "message": str(e)}
