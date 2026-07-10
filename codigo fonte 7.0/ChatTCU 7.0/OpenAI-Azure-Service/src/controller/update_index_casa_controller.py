import logging

from fastapi import APIRouter, Depends, Request

from src.decorator.langfuse_tracing import langfuse
from src.domain.schemas import ServicoSegedamList
from src.infrastructure.role_checker import RoleChecker
from src.infrastructure.roles import APEX, DESENVOLVEDOR
from src.service.segedam_service import autaliza_integral, autaliza_parcial

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/update/parcial",
    include_in_schema=False,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, APEX]))],
)
@langfuse()
async def atualizacao_parcial(servicos: ServicoSegedamList, request: Request):
    usr_roles = request.state.decoded_token.siga_roles
    await autaliza_parcial(servicos.root, usr_roles=usr_roles)


@router.post(
    "/update/integral",
    include_in_schema=False,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, APEX]))],
)
@langfuse()
async def atualizacao_integral(servicos: ServicoSegedamList, request: Request):
    usr_roles = request.state.decoded_token.siga_roles
    await autaliza_integral(servicos.root, usr_roles=usr_roles)
