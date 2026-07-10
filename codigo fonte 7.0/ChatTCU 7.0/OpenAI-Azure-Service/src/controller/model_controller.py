import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse

from src.decorator.langfuse_tracing import langfuse
from src.domain.models.modelo_llm import ModeloLLM
from src.domain.schemas import (
    InOutputModelOut,
    ModelOut,
    ResponseException,
    ResponsePadrao,
)
from src.infrastructure.env import MODELOS
from src.infrastructure.mongo.modelo_llm_mongo import ModeloLLMMongo
from src.infrastructure.role_checker import RoleChecker
from src.infrastructure.roles import COMUM, DESENVOLVEDOR, PREVIEW
from src.infrastructure.security_tokens import DecodedToken
from src.util.decorators_utils import tempo_processamento

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "/",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    openapi_extra={"audit": False},
    response_model=List[ModelOut],
    status_code=status.HTTP_200_OK,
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
    name="Retorna uma determinada conversa do usuário",
)
@langfuse()
async def listar_modelos_disponiveis(request: Request):
    def get_models() -> List[ModelOut]:
        token: DecodedToken = request.state.decoded_token

        models = []

        liberados_dev = [
            # "gpt-5.4-pro",
            # "gpt-5.4-thinking",
            # "gpt-5.5-thinking",
            # "gpt-5.3-instant",
            # "gpt-5.2-thinking",
            # "gpt-5.2-instant",
            # "claude-4-7-opus",
            # "claude-4-6-opus",
            # # "o3-deep-research",
            # "gemini-3.1-pro-preview",
            # "gemini-3-flash",
            # "gemini-3.1-flash-lite"
        ]

        tornados_legados_dev = [
            # "gpt-5.2-thinking",
            # "gpt-5.2-instant",
            # "Claude 4.1 Opus",
            # "Gemini 2.5 Pro",
            # "Gemini 2.5 Flash",
        ]

        tornados_indisponiveis_dev = [
            # "GPT-5.1 Thinking",
            # "GPT-5.1 Instant",
            # "GPT-5 Instant",
            # "GPT-5 Thinking",
        ]

        for key, value in MODELOS.items():
            if value["disponivel"] or (
                (DESENVOLVEDOR in token.siga_roles)  # or PREVIEW in token.siga_roles
                # and key in []
                and key in liberados_dev
            ):
                legado = value.get("legado", False)

                if (
                    DESENVOLVEDOR in token.siga_roles
                ) and key in tornados_indisponiveis_dev:
                    continue

                if (DESENVOLVEDOR in token.siga_roles) and key in tornados_legados_dev:
                    legado = True

                models.append(
                    ModelOut(
                        name=key,
                        display_name=value["display_name"],
                        deployment_name=value["deployment_name"],
                        description=value["description"],
                        icon=value["icon"],
                        fornecedora=value.get("fornecedora", None),
                        is_beta=value["is_beta"],
                        legado=legado,
                        max_words=value["max_words"],
                        max_input_tokens=value["max_tokens"],
                        max_output_tokens=value["max_tokens_out"],
                        stream_support=value["stream_support"],
                        inputs=InOutputModelOut.model_validate(value["inputs"]),
                        outputs=InOutputModelOut.model_validate(value["outputs"]),
                        reasoning_support=value["reasoning_support"],
                        output_reasoning=value["output_reasoning"],
                        web_search_support=value.get("web_search_support", False),
                        posicao=value["posicao"],
                    )
                )

        return models

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"modelos": [model.model_dump() for model in get_models()]},
    )


@router.post(
    "/criar_modelo",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR]))],
    status_code=status.HTTP_201_CREATED,
    summary="Criar novo modelo LLM",
    include_in_schema=False,
)
@langfuse()
@tempo_processamento
async def criar_modelo(
    modelo: ModeloLLM,
    request: Request,
):
    """
    Criar um novo modelo LLM

    **Requer**: DESENVOLVEDOR
    """
    try:
        token = request.state.decoded_token
        novo_modelo = await ModeloLLMMongo.criar_modelo(modelo, token.login)

        return JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content={
                "sucesso": True,
                "mensagem": "Modelo LLM criado com sucesso",
                "dados": {
                    "id": novo_modelo.id,
                    "model_key": novo_modelo.model_key,
                    "display_name": novo_modelo.display_name,
                },
            },
        )
    except Exception as exp:
        logger.error(f"Erro ao criar modelo: {exp}")
        raise HTTPException(status_code=400, detail=str(exp))


@router.patch(
    "/atualizar_modelo/{modelo_id}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR]))],
    status_code=status.HTTP_200_OK,
    summary="Atualizar modelo",
    include_in_schema=False,
)
@langfuse()
@tempo_processamento
async def atualizar_modelo(
    modelo_id: str,
    dados: dict,
    request: Request,
):
    """Atualizar campos de um modelo LLM"""
    try:
        token = request.state.decoded_token

        sucesso = await ModeloLLMMongo.atualizar_modelo(
            modelo_id,
            dados,
            token.login,
        )

        if not sucesso:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Modelo não encontrado",
            )

        modelo = await ModeloLLMMongo.obter_modelo_por_id(modelo_id)

        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "sucesso": True,
                "mensagem": "Modelo atualizado com sucesso",
                "dados": modelo,
            },
        )
    except HTTPException:
        raise
    except Exception as exp:
        logger.error(f"Erro: {exp}")
        raise HTTPException(status_code=400, detail=str(exp))


@router.delete(
    "/excluir_modelo/{modelo_id}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR]))],
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Desativar modelo",
    include_in_schema=False,
)
@tempo_processamento
@langfuse()
async def desativar_modelo(
    modelo_id: str,
    request: Request,
):
    """Desativar um modelo (soft delete)"""
    try:
        token = request.state.decoded_token

        sucesso = await ModeloLLMMongo.desativar_modelo(modelo_id, token.login)

        if not sucesso:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Modelo não encontrado",
            )

        return JSONResponse(status_code=status.HTTP_204_NO_CONTENT)
    except HTTPException:
        raise
    except Exception as exp:
        logger.error(f"Erro: {exp}")
        raise HTTPException(status_code=400, detail=str(exp))
