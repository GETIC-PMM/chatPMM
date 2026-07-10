import asyncio
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, Request, Response, UploadFile, status
from starlette.responses import JSONResponse

from src.decorator.langfuse_tracing import langfuse
from src.decorator.timer import timer
from src.domain.schemas import ChatInput, ResponseException, ResponsePadrao
from src.infrastructure.env import CONTAINER_NAME
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.role_checker import RoleChecker
from src.infrastructure.roles import COMUM, DESENVOLVEDOR, PREVIEW
from src.service.agent_service import (
    baixar_arquivos_zip_por_csv_id_service,
    executar_agente,
    save_agent_files_to_blob,
)
from src.util.app_verification import verificar_app_origem

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/{agent_id}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    status_code=status.HTTP_201_CREATED,
    responses={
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
    name="Endpoint para iteragir com um agente",
    description="""Endpoint para iteragir com um agente""",
)
@router.post(
    "/{agent_id}/{chat_id}/{thread_id}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    status_code=status.HTTP_201_CREATED,
    responses={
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
    name="Endpoint para iteragir com um agente",
    description="""Endpoint para iteragir com um agente""",
)
@timer(logger=logger)
@langfuse()
async def iteragir_com_agente(
    agent_id: str,
    chatgpt_input: ChatInput,
    request: Request,
    chat_id: Optional[str] = None,
):
    token = request.state.decoded_token
    app_origem = token.azp
    client_app_header = request.headers.get("X-Client-App")

    logger.info(
        Bcolors.string_bold_green(
            f">> Agents-V2: Login: '{token.login}' "
            + f"- App Origem: '{app_origem}' "
            + f"- Modelo sel.: '{chatgpt_input.llm}' "
            + f"- Base Con. Sel.: '{chatgpt_input.base_conhecimento_selecionada if chatgpt_input.base_conhecimento_selecionada else 'None (Seletor Automático)'}' "
            + f"- Stream: {chatgpt_input.stream}"
        )
    )

    is_accept_requested_applicationjson = (
        "application/json" in request.headers.get("Accept", "").lower()
    )

    if is_accept_requested_applicationjson:
        chatgpt_input.stream = False
        chatgpt_input.incluir_steps = False

    sse_handler = EventSseStreamHandler(
        is_accept_requested_applicationjson,
        include_steps=chatgpt_input.incluir_steps,
    )

    task = asyncio.create_task(
        executar_agente(
            chat_id=chat_id,
            chat_input=chatgpt_input.to_chat_gpt_input(),
            token=token,
            app_origem=app_origem,
            agent_id=agent_id,
            client_app_header=client_app_header,
            sse_handler=sse_handler,
        )
    )

    # tatamento de exceções foi todo internalizado, pois exceções quando em text\event-stream
    # quebravam e não conseguiam ser capturadas para o envio no controlador
    return await sse_handler.send_stream_to_client(task=task)


@router.post(
    "/{agent_id}/arquivos",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    status_code=status.HTTP_201_CREATED,
    responses={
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
    name="Endpoint para envio de arquivos para um agente",
    description="Endpoint para envio de arquivos para um agente",
    include_in_schema=True,
)
@langfuse()
async def agent_files(
    files: List[UploadFile],
    request: Request,
    agent_id: str,
):
    try:
        app_origem = request.state.decoded_token.azp

        valid_app_origens = await verificar_app_origem(app_origem)

        if app_origem not in valid_app_origens:
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"detail": "App origem não autorizado."},
            )

        container_name = (
            "climate-scanner" if agent_id == "CLIMATE_SCANNER" else CONTAINER_NAME
        )

        saved_files = await save_agent_files_to_blob(
            files, container_name=container_name
        )

        return JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content={"saved_files": saved_files},
        )

    except Exception as erro:
        logger.error(f"Erro ao salvar arquivos para o agente {agent_id}: {erro}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Erro interno ao salvar arquivos."},
        )


@router.get(
    "/{agent_id}/arquivos/{file_id}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    name="Download dos arquivos relacionados a um file_id em ZIP",
    description="Baixa um arquivo ZIP contendo todos os blobs relacionados ao file_id",
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ResponsePadrao},
        status.HTTP_403_FORBIDDEN: {"model": ResponseException},
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponseException},
    },
)
@langfuse()
async def download_arquivos_por_csv_id(
    agent_id: str,
    file_id: str,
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

        container_name = (
            "climate-scanner"
            if agent_id.upper() == "CLIMATE_SCANNER"
            else CONTAINER_NAME
        )

        zip_bytes = await baixar_arquivos_zip_por_csv_id_service(
            file_id, container_name
        )
        if not zip_bytes:
            return JSONResponse(
                status_code=status.HTTP_404_NOT_FOUND,
                content={"detail": "Arquivos não encontrados para o csv_id informado."},
            )

        return Response(
            content=zip_bytes,
            media_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename={file_id}.zip"},
        )

    except Exception as erro:
        logger.error(f"Erro ao baixar ZIP para file_id {file_id}: {erro}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Erro interno ao baixar arquivos."},
        )
