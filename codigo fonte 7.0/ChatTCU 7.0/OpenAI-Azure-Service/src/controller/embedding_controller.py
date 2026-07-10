import logging

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse

from src.decorator.langfuse_tracing import langfuse
from src.domain.embedding_schemas import (
    EmbeddingInput,
    EmbeddingModelsOutput,
    EmbeddingOutput,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.role_checker import RoleChecker
from src.infrastructure.roles import COMUM, DESENVOLVEDOR, PREVIEW
from src.service.embedding_service import EmbeddingService

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get(
    "/modelos",
    response_model=EmbeddingModelsOutput,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    name="Lista de modelos para embedding",
    description="Retorna a lista de modelos disponíveis para embedding",
)
@langfuse()
async def list_embedding_models(request: Request):
    token = request.state.decoded_token
    service = EmbeddingService(usr_roles=token.siga_roles, login=token.login)

    models = service.get_available_models()

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"modelos": models},
    )


@router.post(
    "/",
    response_model=EmbeddingOutput,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    name="Criar embedding",
    description="Criar embedding de acordo com o modelo escolhido",
)
@langfuse()
async def create_embedding(request: Request, input: EmbeddingInput):
    token = request.state.decoded_token
    app_origem = token.azp
    tipo_entrada = "Lista" if isinstance(input.texto, list) else "String"
    qtd_textos = len(input.texto) if isinstance(input.texto, list) else 1
    logger.info(
        Bcolors.string_bold_green(
            f">> Embeddings-V1: Login: '{token.login}' "
            + f"- App Origem: '{app_origem}' "
            + f"- Modelo sel.: '{input.modelo}' "
            + f"- Entrada: {tipo_entrada} ({qtd_textos} item/itens)"
        )
    )
    service = EmbeddingService(usr_roles=token.siga_roles, login=token.login)

    result = await service.create_embedding(text=input.texto, model=input.modelo)

    return result
