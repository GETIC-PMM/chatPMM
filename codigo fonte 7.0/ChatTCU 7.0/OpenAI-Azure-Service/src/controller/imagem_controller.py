import logging
import traceback

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse

from src.domain.schemas import (
    ImageBase64Out,
    ResponseException,
    ResponsePadrao,
    RespostaImagem,
)
from src.exceptions import BusinessException
from src.infrastructure.env import CONTAINER_NAME_IMG_PDF_PROCESSADOS
from src.infrastructure.role_checker import RoleChecker
from src.infrastructure.roles import COMUM, DESENVOLVEDOR, PREVIEW
from src.service import image_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "/buscar-imagem-b64-agp/{imagem_hash_id}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    responses={
        status.HTTP_200_OK: {"model": ImageBase64Out},
        status.HTTP_400_BAD_REQUEST: {"model": ResponsePadrao},
        status.HTTP_401_UNAUTHORIZED: {
            "model": ResponseException,
            "description": "Usuário não autenticado",
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ResponseException,
            "description": "Usuário Sem permissão para realizar operação",
        },
    },
    name="Retorna uma imagem em Base64 do container AGP, por imagem_hash_id",
)
async def buscar_imagem_b64_agp_base64(request: Request, imagem_hash_id: str):
    try:
        imgb64 = await image_service.buscar_imagem_b64_por_container_e_hashid(
            CONTAINER_NAME_IMG_PDF_PROCESSADOS, imagem_hash_id
        )

        return JSONResponse(
            content={"image_base64": imgb64},
            status_code=status.HTTP_200_OK,
            headers={"Cache-Control": "private, max-age=3600, immutable"},
        )

    except BusinessException as be:
        logger.error(f"BusinessException: {be.message}")
        traceback.print_exc()
        return JSONResponse(
            content={"status": be.code, "mensagem": be.message},
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except Exception as erro:
        return JSONResponse(
            content={
                "status": status.HTTP_500_INTERNAL_SERVER_ERROR,
                "mensagem": f"Erro ao resgatar imagem: {erro}",
            },
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@router.get(
    "/avatar",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    response_model=ImageBase64Out,
    responses={
        status.HTTP_200_OK: {"model": RespostaImagem},
        status.HTTP_400_BAD_REQUEST: {"model": ResponsePadrao},
        status.HTTP_401_UNAUTHORIZED: {
            "model": ResponseException,
            "description": "Usuário não autenticado",
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ResponseException,
            "description": "Usuário Sem permissão para realizar operação",
        },
    },
    name="Retorna a imagem do usuário logado em Base64 (Microsoft Graph)",
)
async def buscar_imagem_login(request: Request) -> ImageBase64Out:
    try:
        token = request.state.decoded_token.raw_token
        user_name = request.state.decoded_token.login.lower()
        content_type = request.headers.get("content-type", "application/json")
        return await image_service.buscar_imagem_login(token, user_name, content_type)
    except BusinessException as be:
        logger.error(f"BusinessException: {be.message}")
        traceback.print_exc()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=be.message)

    except Exception as erro:
        logger.error(f"Erro ao buscar imagem: {erro}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao resgatar imagem: {erro}",
        )
