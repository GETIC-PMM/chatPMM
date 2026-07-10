import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from opentelemetry import trace

from ..domain.schemas import (
    UserPreferencesIn,
    UserPreferencesOut,
    UserThemeIn,
    UserThemeOut,
)
from ..infrastructure.role_checker import RoleChecker
from ..infrastructure.roles import COMUM, DESENVOLVEDOR, PREVIEW
from ..service.preferences_service import get_preferences_service

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)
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
        logger.info(f"User ID extraído: {user_id}")
        return user_id
    except Exception as e:
        logger.error(f"Erro ao extrair user_id: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuário não identificado"
        ) from e


# ==================== ENDPOINTS DE PREFERÊNCIAS GERAIS ====================


@router.get(
    "",
    response_model=UserPreferencesOut,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    name="Busca todas as preferências do usuário",
)
@tracer.start_as_current_span("get_preferences")
async def get_preferences(request: Request):
    """Busca todas as preferências do usuário."""
    try:
        user_id = _get_user_id(request)
        preferences_service = get_preferences_service()
        preferences = await preferences_service.get_user_preferences(user_id)
        return UserPreferencesOut(**preferences)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro inesperado ao buscar preferências: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        ) from e


@router.post(
    "",
    response_model=UserPreferencesOut,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    name="Atualiza preferências do usuário",
)
@tracer.start_as_current_span("update_preferences")
async def update_preferences(preferences_data: UserPreferencesIn, request: Request):
    """Atualiza preferências específicas do usuário."""
    try:
        user_id = _get_user_id(request)
        preferences_service = get_preferences_service()

        # usei exclude_unset=False para permitir valores None
        # isso permite que campos sejam explicitamente resetados para None/null
        raw_dict = preferences_data.dict(exclude_unset=False)

        updates = {}

        # Filtrar apenas os campos que foram explicitamente fornecidos
        # Usando model_fields_set para saber quais campos foram definidos no JSON
        for field in preferences_data.__fields_set__:
            if field in raw_dict:
                updates[field] = raw_dict[field]

        if not updates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Nenhuma preferência fornecida para atualização",
            )

        logger.info(f"Atualizando preferências para usuário {user_id}: {updates}")

        success = await preferences_service.update_user_preferences(user_id, updates)

        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erro ao salvar preferências",
            )

        # Retornar preferências atualizadas
        updated_prefs = await preferences_service.get_user_preferences(user_id)
        return UserPreferencesOut(**updated_prefs)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro inesperado ao atualizar preferências: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        ) from e


# ==================== ENDPOINTS DE TEMA (COMPATIBILIDADE) ====================


@router.get(
    "/tema",
    response_model=UserThemeOut,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    name="Busca o tema do usuário",
)
@tracer.start_as_current_span("get_theme")
async def get_theme(request: Request):
    """Busca o tema do usuário."""
    try:
        user_id = _get_user_id(request)
        preferences_service = get_preferences_service()
        theme = await preferences_service.get_user_theme(user_id)

        return UserThemeOut(theme=theme, user_id=user_id)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro inesperado ao buscar tema: {e}")
        logger.exception("Stack trace:")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        ) from e


@router.post(
    "/tema",
    response_model=UserThemeOut,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    name="Salva o tema do usuário",
)
@tracer.start_as_current_span("save_theme")
async def save_theme(theme_data: UserThemeIn, request: Request):
    """Salva o tema do usuário."""
    try:
        user_id = _get_user_id(request)
        preferences_service = get_preferences_service()

        logger.info(f"Tentando salvar tema {theme_data.theme} para usuário {user_id}")

        success = await preferences_service.save_user_theme(user_id, theme_data.theme)

        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erro ao salvar tema no banco de dados",
            )

        return UserThemeOut(theme=theme_data.theme, user_id=user_id)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro inesperado ao salvar tema: {e}")
        logger.exception("Stack trace:")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        ) from e


# REMOVER DEPOIS QUE SUBIR PARA PRODUÇÃO
@router.post(
    "/reset-onboarding",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR]))],
    name="Reseta flag de onboarding (apenas devs)",
)
@tracer.start_as_current_span("reset_onboarding")
async def reset_onboarding(request: Request):
    """Reseta a flag viu_onboarding para false (apenas para devs testarem)"""
    try:
        user_id = _get_user_id(request)
        preferences_service = get_preferences_service()

        success = await preferences_service.update_user_preferences(
            user_id, {"viu_onboarding": False}
        )

        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erro ao resetar onboarding",
            )

        return {"message": "Onboarding resetado com sucesso"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao resetar onboarding: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        ) from e
