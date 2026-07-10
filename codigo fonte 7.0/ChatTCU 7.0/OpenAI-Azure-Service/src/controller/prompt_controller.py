import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from src.decorator.langfuse_tracing import langfuse
from src.domain.schemas import (
    FiltrosPrompt,
    ListaIdsIn,
    PromptCreateIn,
    PromptFavoritarInput,
    PromptListOut,
    PromptOut,
    PromptUpdateIn,
)
from src.exceptions import BusinessException
from src.infrastructure.role_checker import RoleChecker
from src.infrastructure.roles import COMUM, DESENVOLVEDOR, PREVIEW
from src.service.prompt_service import get_prompt_service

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
        logger.info(f"User ID extraído: {user_id}")
        return user_id
    except Exception as e:
        logger.error(f"Erro ao extrair user_id: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuário não identificado"
        )


def _get_user_info(request: Request) -> tuple[str, str]:
    """Extrai user_id e nome do usuário do token."""
    try:
        token = request.state.decoded_token
        user_id = getattr(token, "login", None) or getattr(
            token, "codigo_usuario", None
        )
        user_name = (
            getattr(token, "nome", None) or getattr(token, "name", None) or "Usuário"
        )

        if not user_id:
            raise ValueError("User ID não encontrado no token")

        logger.info(f"Informações do usuário extraídas: {user_id} - {user_name}")
        return user_id, user_name
    except Exception as e:
        logger.error(f"Erro ao extrair informações do usuário: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuário não identificado"
        )


@router.get(
    "/",
    response_model=PromptListOut,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    name="Listar prompts",
)
@langfuse()
async def listar_prompts(
    request: Request,
    texto_pesquisa: Optional[str] = Query(
        None, description="Busca por título ou conteúdo"
    ),
    categoria: Optional[str] = Query(None, description="Filtrar por categoria"),
    publico: Optional[bool] = Query(None, description="Filtrar por visibilidade"),
    meus_prompts: Optional[bool] = Query(False, description="Apenas meus prompts"),
    pagina: int = Query(1, ge=1, description="Número da página"),
    por_pagina: int = Query(20, ge=1, le=100, description="Itens por página"),
    ordenar_por: str = Query("data_criacao", description="Campo para ordenação"),
    ordem: str = Query("desc", description="Ordem (asc/desc)"),
):
    """Lista prompts com filtros."""
    try:
        user_id = _get_user_id(request)
        prompt_service = get_prompt_service()

        filtros = FiltrosPrompt(
            texto_pesquisa=texto_pesquisa,
            categoria=categoria,
            publico=publico,
            meus_prompts=meus_prompts,
            pagina=pagina,
            por_pagina=por_pagina,
            ordenar_por=ordenar_por,
            ordem=ordem,
        )

        logger.info(f"Listando prompts para o usuário com ID: {user_id}")
        logger.info(f"Filtros da requisição: {filtros.model_dump()}")

        resultado = await prompt_service.listar_prompts(
            filtros=filtros, usuario_requisitante_id=user_id
        )

        return PromptListOut(**resultado)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro inesperado ao listar prompts: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )


@router.post(
    "/",
    response_model=PromptOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    name="Criar novo prompt",
)
@langfuse()
async def criar_prompt(prompt_data: PromptCreateIn, request: Request):
    """Cria um novo prompt."""
    try:
        user_id, user_name = _get_user_info(request)
        prompt_service = get_prompt_service()

        prompt = await prompt_service.criar_prompt(
            dados_prompt=prompt_data.dict(), autor_id=user_id, autor_nome=user_name
        )

        return PromptOut(**prompt)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro inesperado ao criar prompt: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )


@router.put(
    "/{prompt_id}",
    response_model=PromptOut,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    name="Atualizar prompt",
)
@langfuse()
async def atualizar_prompt(
    prompt_id: str, prompt_data: PromptUpdateIn, request: Request
):
    """Atualiza um prompt."""
    try:
        user_id = _get_user_id(request)
        prompt_service = get_prompt_service()

        # Filtrar apenas campos fornecidos
        atualizacoes = {k: v for k, v in prompt_data.dict().items() if v is not None}

        if not atualizacoes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Nenhum dado fornecido para atualização",
            )

        prompt = await prompt_service.atualizar_prompt(
            prompt_id=prompt_id,
            atualizacoes=atualizacoes,
            usuario_requisitante_id=user_id,
        )

        if not prompt:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Prompt não encontrado"
            )

        return PromptOut(**prompt)

    except HTTPException:
        raise
    except BusinessException as b_e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(b_e))
    except Exception as e:
        logger.error(f"Erro inesperado ao atualizar prompt: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )


@router.delete(
    "/{prompt_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    name="Excluir prompt",
)
@langfuse()
async def excluir_prompt(prompt_id: str, request: Request):
    """Exclui um prompt."""
    try:
        user_id = _get_user_id(request)
        prompt_service = get_prompt_service()

        sucesso = await prompt_service.excluir_prompt(
            prompt_id=prompt_id, usuario_requisitante_id=user_id
        )

        if not sucesso:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Prompt não encontrado"
            )

    except HTTPException:
        raise
    except BusinessException as b_e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(b_e))
    except Exception as e:
        logger.error(f"Erro inesperado ao excluir prompt: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )


@router.get(
    "/{prompt_id}",
    response_model=PromptOut,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    name="Buscar prompt por ID",
)
@langfuse()
async def buscar_prompt(prompt_id: str, request: Request):
    """Busca um prompt por ID."""
    try:
        user_id = _get_user_id(request)
        prompt_service = get_prompt_service()

        logger.info(f"Usuário {user_id} buscando prompt {prompt_id}")

        prompt = await prompt_service.buscar_prompt(
            prompt_id, usuario_requisitante_id=user_id
        )

        if not prompt:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Prompt não encontrado"
            )

        logger.info(
            f"Prompt {prompt_id} encontrado - isFavorito: {prompt.get('isFavorito', False)}"
        )
        return PromptOut(**prompt)

    except HTTPException as http_e:
        raise http_e
    except BusinessException as b_e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(b_e))
    except Exception as e:
        logger.error(f"Erro inesperado ao buscar prompt: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )


@router.post(
    "/{prompt_id}/clonar",
    response_model=PromptOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    name="Clonar um prompt",
)
@langfuse()
async def clonar_prompt(prompt_id: str, request: Request):
    """Clona um prompt existente para o usuário logado."""
    try:
        user_id, user_name = _get_user_info(request)
        prompt_service = get_prompt_service()

        prompt_clonado = await prompt_service.clonar_prompt(
            prompt_id=prompt_id, autor_id=user_id, autor_nome=user_name
        )

        if not prompt_clonado:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Prompt não encontrado ou sem permissão para clonar",
            )

        return PromptOut(**prompt_clonado)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro inesperado ao clonar prompt: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )


@router.post(
    "/{prompt_id}/favoritar",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    name="Favoritar ou desfavoritar prompt",
)
@langfuse()
async def favoritar_prompt_com_condicao(
    prompt_id: str, entrada: PromptFavoritarInput, request: Request
):
    """Favorita ou desfavorita um prompt com base no payload."""
    try:
        user_id = _get_user_id(request)
        prompt_service = get_prompt_service()

        logger.info(
            f"Usuário {user_id} {'favoritando' if entrada.isFavoritar else 'desfavoritando'} prompt {prompt_id}"
        )

        if entrada.isFavoritar:
            sucesso = await prompt_service.favoritar_prompt(
                prompt_id=prompt_id, usuario_id=user_id
            )
            if not sucesso:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Prompt não encontrado ou sem permissão para favoritar",
                )
            mensagem = "Prompt favoritado"
        else:
            sucesso = await prompt_service.desfavoritar_prompt(
                prompt_id=prompt_id, usuario_id=user_id
            )
            if not sucesso:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Falha ao desfavoritar prompt",
                )
            mensagem = "Prompt desfavoritado"

        logger.info(f"Operação concluída: {mensagem}")
        return {"mensagem": mensagem}

    except HTTPException as http_e:
        raise http_e
    except BusinessException as b_e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(b_e))
    except Exception as e:
        logger.error(f"Erro inesperado ao favoritar/desfavoritar prompt: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )


@router.delete(
    "/bulk-delete",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    name="Excluir múltiplos prompts",
)
@langfuse()
async def excluir_multiplos_prompts(prompt_ids: ListaIdsIn, request: Request):
    """Exclui múltiplos prompts."""
    try:
        user_id = _get_user_id(request)
        prompt_service = get_prompt_service()

        if not prompt_ids.ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Lista de IDs não pode estar vazia",
            )

        sucesso = await prompt_service.excluir_multiplos_prompts(
            prompt_ids=prompt_ids.ids, usuario_requisitante_id=user_id
        )

        if not sucesso:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Nenhum prompt foi excluído",
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro inesperado ao excluir múltiplos prompts: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )


@router.post(
    "/{prompt_id}/usar",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    name="Registrar uso de prompt",
)
@langfuse()
async def usar_prompt(prompt_id: str, request: Request):
    """Registra o uso de um prompt."""
    try:
        user_id = _get_user_id(request)
        prompt_service = get_prompt_service()

        sucesso = await prompt_service.registrar_uso_prompt(
            prompt_id=prompt_id, usuario_id=user_id
        )

        if not sucesso:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Prompt não encontrado"
            )

        return {"mensagem": "Uso registrado com sucesso"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro inesperado ao registrar uso do prompt: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )
