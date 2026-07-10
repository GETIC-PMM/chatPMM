import asyncio
import logging
import traceback
from typing import Annotated, Any, Dict, List, Optional

from fastapi import (
    APIRouter,
    Body,
    Depends,
    File,
    Form,
    Request,
    Response,
    UploadFile,
    status,
)
from starlette.responses import JSONResponse

from src.decorator.langfuse_tracing import langfuse
from src.decorator.timer import timer
from src.domain.enum.agente_rudi_enum import AgpRudiEnum
from src.domain.schemas import (
    ChatGptInput,
    ResponseException,
    ResponsePadrao,
)
from src.exceptions import BusinessException
from src.infrastructure.env import CONTAINER_NAME
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.role_checker import RoleChecker
from src.infrastructure.roles import COMUM, DESENVOLVEDOR, PREVIEW
from src.service import upload_service
from src.service.agent_service import (
    baixar_arquivos_zip_por_csv_id_service,
    executar_agente,
    save_agent_files_to_blob,
)
from src.service.e_controle_service import upload_files_e_controle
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
    description="""**Depreciado** Use o /api/v2/agentes/{agent_id}""",
    deprecated=True,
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
    description="""**Depreciado** Use o /api/v2/agentes/{agent_id}/{chat_id}/{thread_id}""",
    deprecated=True,
)
@timer(logger=logger)
@langfuse()
async def iteragir_com_agente(
    agent_id: str,
    chatgpt_input: ChatGptInput,
    request: Request,
    chat_id: Optional[str] = None,
):
    token = request.state.decoded_token
    app_origem = token.azp
    client_app_header = request.headers.get("X-Client-App")

    logger.info(
        Bcolors.string_bold_green(
            f">> Agents-V1: Login: '{token.login}' "
            + f"- App Origem: '{app_origem}' "
            + f"- Modelo sel.: '{chatgpt_input.parametro_modelo_llm}' "
            + f"- Base Con. Sel.: '{chatgpt_input.tool_selecionada if chatgpt_input.tool_selecionada else 'None (Seletor Automático)'}' "
            + f"- Stream: {chatgpt_input.stream}"
        )
    )

    is_accept_requested_applicationjson = (
        "application/json" in request.headers.get("Accept", "").lower()
    )
    if is_accept_requested_applicationjson:
        chatgpt_input.stream = False

    sse_handler = EventSseStreamHandler(is_accept_requested_applicationjson)

    task = asyncio.create_task(
        executar_agente(
            chat_id=chat_id,
            chat_input=chatgpt_input,
            token=token,
            app_origem=app_origem,
            agent_id=agent_id,
            client_app_header=client_app_header,
            sse_handler=sse_handler,
            api_version="v1",
        )
    )

    # tatamento de exceções foi todo internalizado, pois exceções quando em text\event-stream
    # quebravam e não conseguiam ser capturadas para o envio no controlador
    return await sse_handler.send_stream_to_client(task=task)


@router.post(
    "/{agent_id}/files",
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
    description="""**Depreciado** Use o /api/v2/agentes/{agent_id}/arquivos""",
    deprecated=True,
)
@langfuse()
async def agent_files(files: List[UploadFile], request: Request, agent_id: str):
    try:
        app_origem = request.state.decoded_token.azp

        valid_app_origens = await verificar_app_origem(app_origem)

        if app_origem not in valid_app_origens:
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"detail": "App origem não autorizado."},
            )

        container_name = (
            agent_id.replace("_", "-").lower()
            if agent_id and agent_id.lower() in ["clima_brasil", "climate_scanner"]
            else CONTAINER_NAME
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
    "/{agent_id}/files/{file_id}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    name="Download dos arquivos relacionados a um file_id em ZIP",
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ResponsePadrao},
        status.HTTP_403_FORBIDDEN: {"model": ResponseException},
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponseException},
    },
    description="""**Depreciado** Use o /api/v2/agentes/{agent_id}/arquivos/{file_id}""",
    deprecated=True,
)
@timer(logger=logger)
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
            agent_id.replace("_", "-").lower()
            if agent_id and agent_id.lower() in ["clima_brasil", "climate_scanner"]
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


@router.post(
    "/{agente_id}/indices",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW]))],
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponsePadrao},
        status.HTTP_400_BAD_REQUEST: {"model": ResponsePadrao},
        status.HTTP_401_UNAUTHORIZED: {
            "model": ResponseException,
            "description": "Usuário não autenticado",
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ResponseException,
            "description": "Usuário sem permissão",
        },
    },
    name="Realiza o upload de um arquivo pdf para a atualização do índice.",
    description="Realiza o upload de um arquivo, seu armazenamento e indexação para contextualização do LLM",
)
@langfuse()
async def atualizar_indice(
    agente_id: AgpRudiEnum,
    request: Request,
    arquivo: UploadFile = File(..., description="Arquivo PDF para indexação"),
    sobrepor_indice: str = Form("false"),
):
    try:
        client_app_header = request.headers.get("X-Client-App")
        sobrepor_indice = sobrepor_indice.lower() == "true"

        await upload_service.upload_arquivo_agente_agp(
            agente_id,
            arquivo,
            token=request.state.decoded_token,
            client_app_header=client_app_header,
            sobrepor_indice=sobrepor_indice,
        )

        return JSONResponse(
            content={
                "status": 1,
                "mensagem": "Arquivo recebido e indexado com sucesso!",
                "arquivo": arquivo.filename,
                "agente_id": agente_id.value,
            },
            status_code=status.HTTP_201_CREATED,
        )
    except BusinessException as be:
        logger.error(f"Erro ao realizar upload de arquivo: {be}")
        return JSONResponse(
            content={
                "status": be.code,
                "mensagem": f"Erro ao realizar upload de arquivo: {be}",
            },
            status_code=be.code,
        )
    except Exception as erro:
        logger.error(f"Erro ao realizar upload de arquivo: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={
                "status": 0,
                "mensagem": f"Erro ao realizar upload de arquivo: {erro}",
            },
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@router.post(
    "/{agente_id}/encaminhar",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    responses={
        status.HTTP_202_ACCEPTED: {
            "description": "Solicitação aceita para processamento"
        },
        status.HTTP_400_BAD_REQUEST: {"description": "Dados inválidos"},
    },
)
@langfuse()
async def encaminhar_para_agente(
    agente_id: str,
    request: Request,
    metadata: Annotated[
        Dict[str, Any],
        Body(description="Metadados do agente em formato JSON"),
    ],
):
    metadados_dict: Any = metadata.get("metadata", metadata)

    token = request.state.decoded_token
    client_app_header = request.headers.get("X-Client-App")

    logger.info(
        Bcolors.string_bold_green(
            f">> Agents-V1 Encaminhar: Login: '{token.login}' "
            + f"- App Origem: '{token.azp}' "
            + f"- Agente: '{agente_id}' "
        )
    )

    try:
        resultado = await upload_files_e_controle(
            token=token,
            client_app_header=client_app_header,
            metadados=metadados_dict,
        )
    except BusinessException as be:
        logger.error("[encaminhar] erro de negócio: %s", be)
        return JSONResponse(
            status_code=be.code,
            content={"status": 0, "message": str(be)},
        )
    except Exception as e:
        logger.exception("[encaminhar] falha ao enfileirar")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "status": 0,
                "message": f"Erro ao enfileirar processamento: {e}",
            },
        )

    return JSONResponse(
        status_code=status.HTTP_202_ACCEPTED,
        content={
            "status": resultado.get("status"),
            "message": resultado.get("message"),
        },
    )
