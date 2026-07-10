import logging
import time
import traceback
from typing import List

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse

from src.decorator.langfuse_tracing import langfuse

from ..domain.schemas import (
    FiltrosAgentes,
    PaginatedAgenteResponse,
    ResponseException,
    ResponsePadrao,
)
from ..domain.store import Agente, Categoria, TotalAgentesPorCategoria
from ..infrastructure.role_checker import RoleChecker
from ..infrastructure.roles import COMUM, DESENVOLVEDOR, PREVIEW
from ..service.store_service import (
    atualizar_agente,
    contador_agentes_por_categoria,
    excluir_agente,
    inserir_agente,
    listar_agentes_por,
    listar_categorias_disponiveis,
    obter_agente_por_id,
)

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post(
    "/agente",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    response_model=Agente,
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
    name="Cria um novo agente",
    description="""Endpoint para criar um novo agente na store""",
    include_in_schema=False,
)
@langfuse()
async def criar_agente(agente: Agente, request: Request):
    try:
        usuario = request.state.decoded_token.login

        return await inserir_agente(agente, usuario)
    except Exception as erro:
        logger.error(f"Erro ao criar agente: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro ao criar agente: {erro}"},
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.get(
    "/agentes",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    response_model=PaginatedAgenteResponse,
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
    name="Retorna os agentes de acordo com os filtros informados, de forma paginada",
    include_in_schema=False,
)
@langfuse()
async def listar_agentes_paginado(
    request: Request, filtros: FiltrosAgentes = Depends()
) -> PaginatedAgenteResponse | JSONResponse:
    usuario = request.state.decoded_token.login

    try:
        inicio = time.time()

        agentes = await listar_agentes_por(login=usuario, filtros=filtros)

        fim = time.time()
        logger.info(f"Tempo total gasto para retornar agentes: {(fim - inicio)}")

        return agentes
    except Exception as erro:
        logger.error(f"Erro ao recuperar agentes: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={
                "status": 0,
                "mensagem": f"Erro ao recuperar agentes: {erro}",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.get(
    "/categorias",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    response_model=List[Categoria],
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
    name="Retorna a lista de categorias disponíveis",
    include_in_schema=False,
)
@langfuse()
async def listar_categorias(request: Request):
    usuario = request.state.decoded_token.login

    try:
        logger.info(f"Listando categorias disponíveis: {usuario}")

        lista = await listar_categorias_disponiveis(usuario)

        return lista
    except Exception as erro:
        logger.error(f"Erro ao listar categorias {usuario}: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro ao listar categorias: {erro}"},
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.get(
    "/agentes/totais",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    response_model=List[TotalAgentesPorCategoria],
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
    name="Retorna o total de agentes de acordo com a categoria",
    include_in_schema=False,
)
@langfuse()
async def total_agentes_por_categoria(
    request: Request,
) -> List[TotalAgentesPorCategoria] | JSONResponse:
    usuario = request.state.decoded_token.login

    try:
        inicio = time.time()

        total = await contador_agentes_por_categoria(login=usuario)

        fim = time.time()
        logger.info(
            f"Tempo total gasto para retornar totais de agentes: {(fim - inicio)}"
        )

        return total
    except Exception as erro:
        logger.error(f"Erro ao recuperar totais de agentes: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={
                "status": 0,
                "mensagem": f"Erro ao recuperar totais de agentes: {erro}",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.delete(
    "/agente/{id_agente}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    response_model=ResponsePadrao,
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
        status.HTTP_404_NOT_FOUND: {
            "model": ResponsePadrao,
            "description": "Agente não encontrado ou usuário sem permissão",
        },
    },
    name="Exclui um agente existente",
    description="""Endpoint para excluir um agente existente na store""",
    include_in_schema=False,
)
@langfuse()
async def excluir_agente_endpoint(id_agente: str, request: Request):
    try:
        usuario = request.state.decoded_token.login

        resultado = await excluir_agente(id_agente, usuario)

        if resultado:
            return ResponsePadrao(status=1, mensagem="Agente excluído com sucesso")

        return JSONResponse(
            content={
                "status": 0,
                "mensagem": "Agente não encontrado ou você não tem permissão para excluí-lo",
            },
            status_code=status.HTTP_404_NOT_FOUND,
        )
    except Exception as erro:
        logger.error(f"Erro ao excluir agente: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro ao excluir agente: {erro}"},
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.get(
    "/agente/{id_agente}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    response_model=Agente,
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
        status.HTTP_404_NOT_FOUND: {
            "model": ResponsePadrao,
            "description": "Agente não encontrado",
        },
    },
    name="Obtém um agente pelo ID",
    description="""Endpoint para obter um agente específico pelo ID""",
    include_in_schema=False,
)
@langfuse()
async def obter_agente_por_id_endpoint(id_agente: str, request: Request):
    try:
        usuario = request.state.decoded_token.login

        agente = await obter_agente_por_id(id_agente, usuario)

        return agente
    except Exception as erro:
        logger.error(f"Erro ao obter agente: {erro}")
        traceback.print_exc()

        if "Agente não encontrado" in str(erro):
            return JSONResponse(
                content={
                    "status": 0,
                    "mensagem": f"Agente não encontrado com ID '{id_agente}'",
                },
                status_code=status.HTTP_404_NOT_FOUND,
            )

        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro ao obter agente: {erro}"},
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.put(
    "/agente/{id_agente}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    response_model=ResponsePadrao,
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
        status.HTTP_404_NOT_FOUND: {
            "model": ResponsePadrao,
            "description": "Agente não encontrado ou usuário sem permissão",
        },
    },
    name="Atualiza um agente existente",
    description="""Endpoint para atualizar um agente existente na store""",
    include_in_schema=False,
)
@langfuse()
async def atualizar_agente_endpoint(id_agente: str, agente: Agente, request: Request):
    try:
        usuario = request.state.decoded_token.login

        resultado = await atualizar_agente(id_agente, agente, usuario)

        if resultado:
            return ResponsePadrao(status=1, mensagem="Agente atualizado com sucesso")
        else:
            return JSONResponse(
                content={
                    "status": 0,
                    "mensagem": "Agente não encontrado ou você não tem permissão para editá-lo",
                },
                status_code=status.HTTP_404_NOT_FOUND,
            )
    except Exception as erro:
        logger.error(f"Erro ao atualizar agente: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro ao atualizar agente: {erro}"},
            status_code=status.HTTP_400_BAD_REQUEST,
        )
