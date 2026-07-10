import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status

from src.decorator.langfuse_tracing import langfuse
from src.domain.schemas import HistoricoOut
from src.exceptions import ServiceException
from src.infrastructure.role_checker import RoleChecker
from src.infrastructure.roles import COMUM, DASHBOARD, DESENVOLVEDOR, PREVIEW
from src.service import historico_service

logger = logging.getLogger(__name__)
router = APIRouter()


def _get_user_id(request: Request) -> str:
    """Extrai o user_id do token."""
    try:
        token = request.state.decoded_token
        user_id = getattr(token, "login", None) or getattr(
            token, "codigo_usuario", None
        )
        if not user_id:
            raise ValueError("User ID não encontrado no token")
        return user_id
    except Exception as e:
        logger.error(f"Erro ao extrair user_id: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuário não identificado"
        )


@router.get(
    "/{entidade_tipo}/{entidade_id}",
    response_model=HistoricoOut,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, DASHBOARD, PREVIEW, COMUM]))],
    name="Buscar histórico de uma entidade",
)
@langfuse()
async def buscar_historico_entidade(
    entidade_tipo: str, entidade_id: str, request: Request
):
    """
    Retorna o histórico completo de ações de uma entidade.

    Args:
        entidade_tipo: Tipo da entidade ("solicitacao" ou "feedback")
        entidade_id: ID da entidade
    """
    try:
        _get_user_id(request)

        historico = await historico_service.buscar_historico(entidade_tipo, entidade_id)

        return HistoricoOut(**historico)

    except ServiceException as se:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(se))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro inesperado: {e}")
        import traceback

        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )
