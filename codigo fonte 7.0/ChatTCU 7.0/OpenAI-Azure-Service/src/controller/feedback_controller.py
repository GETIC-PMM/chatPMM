import logging
import traceback
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse

from src.decorator.langfuse_tracing import langfuse
from src.domain.enum.situacao_enums import SituacaoEnum
from src.domain.schemas import (
    DadosGraficoMensalFeedback,
    EstatisticasFeedback,
    FeedbackUpdateIn,
    HistoricoOut,
    ListagemFeedback,
    ReagirInput,
    ResponseException,
    ResponsePadrao,
)
from src.infrastructure.role_checker import RoleChecker
from src.infrastructure.roles import COMUM, DASHBOARD, DESENVOLVEDOR, PREVIEW
from src.service import feedback_service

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
        ) from e


def _get_user_info(request: Request) -> tuple[str, str]:
    """Extrai user_id e nome do usuário do token."""
    try:
        token = request.state.decoded_token
        user_id = getattr(token, "login", None) or getattr(
            token, "codigo_usuario", None
        )
        user_name = (
            getattr(token, "nome", None)
            or getattr(token, "name", None)
            or user_id
            or "Sistema"
        )
        if not user_id:
            raise ValueError("User ID não encontrado no token")
        return user_id, user_name
    except Exception as e:
        logger.error(f"Erro ao extrair informações do usuário: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuário não identificado"
        ) from e


@router.put(
    "/{chat_id}/mensagem/{msg_id}",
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
    },
    name="Registra a reação do usuário à uma mensagem",
)
@langfuse()
async def reagir_mensagem(
    chat_id: str, msg_id: str, entrada: ReagirInput, request: Request
):
    """Endpoint público para usuários registrarem feedback (gostei/não gostei)."""
    app_origem = request.state.decoded_token.azp
    usuario = request.state.decoded_token.login
    try:
        if chat_id and msg_id:
            await feedback_service.adicionar_feedback(
                entrada=entrada,
                chat_id=chat_id,
                cod_mensagem=msg_id,
                app_origem=app_origem,
                usuario=usuario,
            )

            return JSONResponse(
                content={"status": 1, "mensagem": "Feedback adicionado com sucesso!"},
                status_code=status.HTTP_200_OK,
            )

        return JSONResponse(
            content={
                "status": 0,
                "mensagem": "Erro ao identificar o chat ou a mensagem.",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except Exception as erro:
        logger.error(f"Erro ao definir feedback de mensagem: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={
                "status": 0,
                "mensagem": f"Erro ao definir feedback de mensagem: {erro}",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.get(
    "/estatisticas",
    status_code=status.HTTP_200_OK,
    response_model=EstatisticasFeedback,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, DASHBOARD]))],
    name="Obter estatísticas de feedbacks para dashboard",
    include_in_schema=False,
)
@langfuse()
async def obter_estatisticas_feedback(
    request: Request,
    ano: Optional[int] = Query(None, description="Filtrar por ano"),
):
    try:
        return await feedback_service.obter_estatisticas_feedback(ano)
    except ValueError as erro:
        logger.warning(f"Validação de ano falhou: {erro}")
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST, content={"detail": str(erro)}
        )
    except Exception as erro:
        logger.error(f"Erro ao buscar estatísticas de feedback: {erro}")
        traceback.print_exc()
        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro ao buscar estatísticas: {erro}"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@router.get(
    "/graficos/mensal",
    status_code=status.HTTP_200_OK,
    response_model=DadosGraficoMensalFeedback,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, DASHBOARD]))],
    name="Obter dados para gráfico mensal de feedbacks",
    include_in_schema=False,
)
@langfuse()
async def obter_grafico_mensal_feedback(
    request: Request,
    ano: Optional[int] = Query(
        None, description="Ano para filtrar (padrão: ano atual)"
    ),
):
    try:
        ano_filtro = ano or datetime.now().year
        return await feedback_service.obter_grafico_mensal_feedback(ano_filtro)
    except ValueError as erro:
        logger.warning(f"Validação de ano falhou: {erro}")
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST, content={"detail": str(erro)}
        )
    except Exception as erro:
        logger.error(f"Erro ao obter gráfico mensal: {erro}")
        traceback.print_exc()
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Erro interno do servidor"},
        )


@router.get(
    "/exportar",
    status_code=status.HTTP_200_OK,
    response_model=ListagemFeedback,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, DASHBOARD]))],
    name="Exportar todos os feedbacks sem paginação",
    include_in_schema=False,
)
@langfuse()
async def exportar_todos_feedbacks(
    request: Request,
    reacao: Optional[str] = Query(
        None, description="Filtrar por reação (LIKED/DISLIKED)"
    ),
    motivo: Optional[str] = Query(None, description="Filtrar por motivo"),
    texto_pesquisa: Optional[str] = Query(
        None, description="Buscar no conteúdo do feedback"
    ),
    situacao: Optional[SituacaoEnum] = Query(
        None,
        description="Filtrar por situação: nao_analisado, em_analise, critico, resolvido",
    ),
    data_inicio: Optional[str] = Query(None, description="Data inicial (YYYY-MM-DD)"),
    data_fim: Optional[str] = Query(None, description="Data final (YYYY-MM-DD)"),
    autoriza_acesso_interacao: Optional[bool] = Query(
        None, description="Filtrar por autorização de acesso à interação"
    ),
    ordenar_por: str = Query("data_envio"),
    ordem: str = Query("desc"),
):
    try:
        return await feedback_service.exportar_todos_feedbacks(
            reacao=reacao,
            motivo=motivo,
            texto_pesquisa=texto_pesquisa,
            situacao=situacao.value if situacao else None,
            data_inicio=data_inicio,
            data_fim=data_fim,
            autoriza_acesso_interacao=autoriza_acesso_interacao,
            ordenar_por=ordenar_por,
            ordem=ordem,
        )
    except ValueError as erro:
        logger.warning(f"Validação de parâmetros falhou: {erro}")
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST, content={"detail": str(erro)}
        )
    except Exception as erro:
        logger.error(f"Erro ao exportar feedbacks: {erro}")
        traceback.print_exc()
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": f"Erro interno: {str(erro)}"},
        )


@router.get(
    "/todos",
    status_code=status.HTTP_200_OK,
    response_model=ListagemFeedback,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, DASHBOARD]))],
    name="Listar todos os feedbacks com filtros, paginação e ordenação",
    include_in_schema=False,
)
@langfuse()
async def listar_todos_feedbacks(
    request: Request,
    reacao: Optional[str] = Query(
        None, description="Filtrar por reação (LIKED/DISLIKED)"
    ),
    motivo: Optional[str] = Query(None, description="Filtrar por motivo"),
    texto_pesquisa: Optional[str] = Query(
        None, description="Buscar no conteúdo do feedback"
    ),
    situacao: Optional[SituacaoEnum] = Query(
        None,
        description="Filtrar por situação: nao_analisado, em_analise, critico, resolvido",
    ),
    data_inicio: Optional[str] = Query(None, description="Data inicial (YYYY-MM-DD)"),
    data_fim: Optional[str] = Query(None, description="Data final (YYYY-MM-DD)"),
    autoriza_acesso_interacao: Optional[bool] = Query(
        None, description="Filtrar por autorização de acesso à interação"
    ),
    pagina: int = Query(1, ge=1),
    por_pagina: int = Query(20, ge=1, le=100),
    ordenar_por: str = Query("data_envio"),
    ordem: str = Query("desc"),
):
    try:
        return await feedback_service.listar_todos_feedbacks(
            reacao=reacao,
            motivo=motivo,
            texto_pesquisa=texto_pesquisa,
            situacao=situacao.value if situacao else None,
            data_inicio=data_inicio,
            data_fim=data_fim,
            autoriza_acesso_interacao=autoriza_acesso_interacao,
            pagina=pagina,
            por_pagina=por_pagina,
            ordenar_por=ordenar_por,
            ordem=ordem,
        )
    except ValueError as erro:
        logger.warning(f"Validação de parâmetros falhou: {erro}")
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST, content={"detail": str(erro)}
        )
    except Exception as erro:
        logger.error(f"Erro ao listar feedbacks: {erro}")
        traceback.print_exc()
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": f"Erro interno: {str(erro)}"},
        )


@router.get(
    "/graficos/barra",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, DASHBOARD]))],
    name="Obter dados para gráfico de barras por reação de feedbacks",
)
@langfuse()
async def obter_grafico_barra_feedback(
    request: Request,
    ano: Optional[int] = Query(
        None, description="Ano para filtrar (padrão: ano atual)"
    ),
    mes: Optional[int] = Query(
        None, description="Mes para filtrar (padrão: mes atual)"
    ),
    reacao: Optional[str] = Query(
        None, description="Filtrar por reação (LIKED/DISLIKED)"
    ),
):
    try:
        ano_filtro = ano or datetime.now().year
        mes_filtro = mes or datetime.now().month

        if reacao and reacao not in ["LIKED", "DISLIKED"]:
            raise ValueError("Reação inválida. Use LIKED ou DISLIKED.")

        return await feedback_service.obter_grafico_barra_feedback(
            ano=ano_filtro, mes=mes_filtro, reacao=reacao
        )

    except ValueError as erro:
        logger.warning(f"Validação falhou: {erro}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(erro))
    except Exception as erro:
        logger.error(f"Erro ao obter gráfico de barras: {erro}")
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )


@router.put(
    "/{chat_id}/mensagem/{msg_id}/atualizar",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, DASHBOARD]))],
    response_model=ResponsePadrao,
    responses={
        status.HTTP_400_BAD_REQUEST: {"model": ResponsePadrao},
        status.HTTP_404_NOT_FOUND: {"model": ResponseException},
    },
    name="Atualizar situação do feedback",
    include_in_schema=False,
)
@langfuse()
async def atualizar_feedback(
    chat_id: str, msg_id: str, entrada: FeedbackUpdateIn, request: Request
):
    """
    Atualiza situação, ponto crítico, observações e resolução de um feedback.
    Registra no histórico toda mudança de situação.
    """
    try:
        _user_id, user_name = _get_user_info(request)

        await feedback_service.atualizar_feedback(
            chat_id=chat_id,
            cod_mensagem=msg_id,
            ponto_critico=entrada.ponto_critico,
            observacoes_ponto_critico=entrada.observacoes_ponto_critico,
            resolvido=entrada.resolvido,
            motivo_resolucao=entrada.motivo_resolucao,
            situacao=entrada.situacao,
            usuario=user_name,
        )

        return JSONResponse(
            content={"status": 1, "mensagem": "Feedback atualizado com sucesso!"},
            status_code=status.HTTP_200_OK,
        )

    except ValueError as e:
        logger.warning(f"Validação falhou: {e}")
        return JSONResponse(
            content={"status": 0, "mensagem": str(e)},
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Erro ao atualizar feedback: {e}")
        traceback.print_exc()
        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro interno: {str(e)}"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@router.get(
    "/{chat_id}/mensagem/{cod_mensagem}/historico",
    response_model=HistoricoOut,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, DASHBOARD]))],
    name="Buscar histórico de mudanças de um feedback",
    tags=["Reações e Feedbacks"],
)
async def buscar_historico_feedback(
    request: Request,
    chat_id: str,
    cod_mensagem: str,
):
    """
    Busca histórico REAL de mudanças de situação de um feedback.
    Disparado apenas quando o usuário clica no ícone de histórico.
    """
    try:
        return await feedback_service.obter_historico_feedback(chat_id, cod_mensagem)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao buscar histórico: {e}")
        traceback.print_exc()
        raise HTTPException(500, detail=f"Erro interno: {str(e)}")


@router.get(
    "/{chat_id}/mensagens",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, DASHBOARD]))],
    name="Buscar mensagens de um chat para análise de feedback",
    include_in_schema=False,
)
async def buscar_mensagens_chat_feedback(
    chat_id: str,
    request: Request,
):
    try:
        mensagens = await feedback_service.buscar_mensagens_chat(chat_id)

        if not mensagens:
            raise HTTPException(status_code=404, detail="Chat não encontrado")

        return {"mensagens": mensagens}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao buscar mensagens para feedback: {e}")
        traceback.print_exc()
        raise HTTPException(500, detail=f"Erro interno: {str(e)}")
