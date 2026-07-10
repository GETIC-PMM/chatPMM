import logging
import traceback
from typing import List, Optional

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse

from src.decorator.langfuse_tracing import langfuse

from ..domain.agent_config import AgentConfig
from ..domain.schemas import ResponseException, ResponsePadrao
from ..infrastructure.role_checker import RoleChecker
from ..infrastructure.roles import COMUM, DESENVOLVEDOR, PREVIEW
from ..service.base_conhecimento_service import (
    atualizar_data_atualizacao,
    listar_bases_disponiveis,
)

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get(
    "/listar",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    response_model=List[AgentConfig],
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
    name="Retorna a lista de bases de conhecimentos disponíveis disponíveis",
    deprecated=True,
)
@router.get(
    "",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    response_model=List[AgentConfig],
    openapi_extra={"audit": False},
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
    name="Retorna a lista de bases de conhecimentos disponíveis disponíveis",
)
@langfuse()
async def listar_bases(request: Request):
    usuario = request.state.decoded_token.login

    try:
        logger.info(f"Resgatando agentes disponíveis: {usuario}")

        lista = await listar_bases_disponiveis(request.state.decoded_token)

        return lista
    except Exception as erro:
        logger.error(f"Erro ao listar agents {usuario}: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro ao listar agents: {erro}"},
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.put(
    "/atualizar-data-atualizacao",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR]))],
    response_model=AgentConfig,
    responses={
        status.HTTP_400_BAD_REQUEST: {"model": AgentConfig},
        status.HTTP_401_UNAUTHORIZED: {
            "model": ResponseException,
            "description": "Usuário não autenticado",
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ResponseException,
            "description": "Usuário sem permissão para realizar operação",
        },
    },
    name="Atualiza a data de atualização da base de conhecimento",
    include_in_schema=False,
)
async def atualizar_data_hora_base_conhecimento(
    tool: str, nova_data: Optional[str] = None
):
    try:
        return await atualizar_data_atualizacao(tool, nova_data)
    except Exception as erro:
        logger.error(f"Erro ao atualizar base de conhecimento: {erro}")
        traceback.print_exc()
        return JSONResponse(
            content={
                "status": 0,
                "mensagem": f"Erro ao atualizar base de conhecimento: {erro}",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )
