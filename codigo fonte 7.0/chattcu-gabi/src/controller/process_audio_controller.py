import logging
import traceback

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse
from opentelemetry import trace

from src.decorator.langfuse_tracing import langfuse
from src.decorator.timer import timer
from src.domain.schemas import MediaMetadata
from src.exceptions import ServiceException
from src.infrastructure.role_checker import RoleChecker
from src.infrastructure.roles import COMUM, DESENVOLVEDOR, PREVIEW
from src.service.gabi_service import GabiService

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)

router = APIRouter()


@router.post("", dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))])
@tracer.start_as_current_span("process")
@timer(logger=logger)
@langfuse()
async def process(media_data: MediaMetadata, request: Request) -> JSONResponse:
    try:
        logger.info("Processing media data")
        logger.info(media_data)

        service = GabiService()
        response = await service.process(media_data, token=request.state.decoded_token)

        return JSONResponse(
            content=response.model_dump(),
            status_code=status.HTTP_200_OK,
        )
    except ServiceException as e:
        logger.error(f"Error processing media data: {e}")
        traceback.print_exc()
        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro ao processar mídia: {e}"},
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    except Exception as e:
        logger.error(f"Error processing media data: {e}")
        traceback.print_exc()
        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro aao processar mídia: {e}"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@router.post(
    "/transcricao", dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))]
)
@tracer.start_as_current_span("transcricao")
@timer(logger=logger)
@langfuse()
async def transcricao(youtube_link: str, request: Request) -> JSONResponse:
    try:
        logger.info("Recuperando transcrição de link")
        logger.info(youtube_link)

        service = GabiService()
        response = await service.recuperar_transcricao(youtube_link)
        return JSONResponse(
            content=response,
            status_code=status.HTTP_200_OK,
        )
    except ServiceException as e:
        logger.error(f"Error processing media data: {e}")
        traceback.print_exc()
        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro ao processar mídia: {e}"},
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    except Exception as e:
        logger.error(f"Error processing media data: {e}")
        traceback.print_exc()
        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro aao processar mídia: {e}"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
