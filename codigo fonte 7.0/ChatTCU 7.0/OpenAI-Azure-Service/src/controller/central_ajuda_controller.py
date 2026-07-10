import base64
import io
import logging
import traceback
import zipfile
from typing import List, Optional

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from fastapi.responses import JSONResponse, StreamingResponse

from src.decorator.langfuse_tracing import langfuse
from src.domain.enum.situacao_enums import SituacaoEnum
from src.domain.schemas import (
    EstatisticasSolicitacoesOut,
    FiltrosSolicitacao,
    SolicitacaoListOut,
    SolicitacaoOut,
    SolicitacaoUpdateIn,
)
from src.exceptions import BusinessException, ServiceException
from src.infrastructure.env import CONTAINER_CENTRAL_AJUDA_IMAGENS
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.role_checker import RoleChecker
from src.infrastructure.roles import COMUM, DASHBOARD, DESENVOLVEDOR, PREVIEW
from src.service import central_ajuda_service, image_service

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

        return user_id, user_name
    except Exception as e:
        logger.error(f"Erro ao extrair informações do usuário: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuário não identificado"
        )


@router.get(
    "",
    response_model=SolicitacaoListOut,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, DASHBOARD]))],
    name="Listar minhas solicitações",
)
@langfuse()
async def listar_minhas_solicitacoes(
    request: Request,
    pagina: int = Query(1, ge=1, description="Número da página"),
    por_pagina: int = Query(20, ge=1, le=100, description="Itens por página"),
):
    """Lista apenas as solicitações do usuário logado."""
    try:
        user_id = _get_user_id(request)
        resultado = await central_ajuda_service.listar_solicitacoes_usuario(
            user_id, pagina, por_pagina
        )
        return SolicitacaoListOut(**resultado)

    except HTTPException:
        raise
    except ServiceException as s_e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(s_e))
    except Exception as e:
        logger.error(f"Erro inesperado ao listar solicitações: {e}")
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )


@router.get(
    "/exportar",
    response_model=SolicitacaoListOut,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, DASHBOARD]))],
    name="Exportar todas as solicitações sem paginação",
)
@langfuse()
async def exportar_todas_solicitacoes(
    request: Request,
    tipo: Optional[str] = Query(None, description="Filtrar por tipo"),
    situacao: Optional[SituacaoEnum] = Query(None, description="Filtrar por situação"),
    texto_pesquisa: Optional[str] = Query(None, description="Busca por texto"),
    data_inicio: Optional[str] = Query(None, description="Data inicial (ISO)"),
    data_fim: Optional[str] = Query(None, description="Data final (ISO)"),
    ordenar_por: str = Query("data_criacao", description="Campo para ordenação"),
    ordem: str = Query("desc", description="Ordem (asc/desc)"),
):
    """Exporta todas as solicitações com os filtros aplicados, sem paginação."""
    try:
        _get_user_id(request)

        filtros = FiltrosSolicitacao(
            tipo=tipo,
            situacao=situacao,
            texto_pesquisa=texto_pesquisa,
            data_inicio=data_inicio,
            data_fim=data_fim,
            ordenar_por=ordenar_por,
            ordem=ordem,
            pagina=1,
            por_pagina=1,
        )

        resultado = await central_ajuda_service.exportar_solicitacoes(filtros)
        return SolicitacaoListOut(**resultado)

    except HTTPException:
        raise
    except ServiceException as s_e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(s_e))
    except Exception as e:
        logger.error(f"Erro inesperado ao exportar solicitações: {e}")
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )


@router.get(
    "/todas",
    response_model=SolicitacaoListOut,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, DASHBOARD]))],
    name="Listar todas as solicitações",
)
@langfuse()
async def listar_todas_solicitacoes(
    request: Request,
    tipo: Optional[str] = Query(None, description="Filtrar por tipo"),
    situacao: Optional[SituacaoEnum] = Query(None, description="Filtrar por situação"),
    status_param: Optional[str] = Query(
        None, alias="status", description="Filtrar por status"
    ),
    prioridade: Optional[str] = Query(None, description="Filtrar por prioridade"),
    responsavel_id: Optional[str] = Query(None, description="Filtrar por responsável"),
    usuario_id: Optional[str] = Query(None, description="Filtrar por usuário"),
    texto_pesquisa: Optional[str] = Query(None, description="Busca por texto"),
    data_inicio: Optional[str] = Query(None, description="Data inicial (ISO)"),
    data_fim: Optional[str] = Query(None, description="Data final (ISO)"),
    pagina: int = Query(1, ge=1, description="Número da página"),
    por_pagina: int = Query(20, ge=1, le=100, description="Itens por página"),
    ordenar_por: str = Query("data_criacao", description="Campo para ordenação"),
    ordem: str = Query("desc", description="Ordem (asc/desc)"),
):
    """Lista todas as solicitações do sistema com filtros avançados."""
    try:
        _get_user_id(request)

        filtros = FiltrosSolicitacao(
            tipo=tipo,
            situacao=situacao,
            status=status_param,
            prioridade=prioridade,
            responsavel_id=responsavel_id,
            usuario_id=usuario_id,
            texto_pesquisa=texto_pesquisa,
            data_inicio=data_inicio,
            data_fim=data_fim,
            pagina=pagina,
            por_pagina=por_pagina,
            ordenar_por=ordenar_por,
            ordem=ordem,
        )

        resultado = await central_ajuda_service.listar_solicitacoes(filtros)
        return SolicitacaoListOut(**resultado)

    except HTTPException:
        raise
    except ServiceException as s_e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(s_e))
    except Exception as e:
        logger.error(f"Erro inesperado ao listar todas as solicitações: {e}")
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )


@router.post(
    "",
    response_model=SolicitacaoOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    name="Criar nova solicitação",
)
@langfuse()
async def criar_solicitacao(
    tipo: str = Form(...),
    descricao: str = Form(...),
    files: Optional[List[UploadFile]] = File(None),
    request: Request = None,
):
    try:
        user_id, user_name = _get_user_info(request)

        dados_solicitacao = {
            "tipo": tipo,
            "descricao": descricao,
            "arquivos": [],
        }

        if files:
            imagens_base64 = []
            nomes_originais = []
            for file in files:
                conteudo = await file.read()
                img_base64 = base64.b64encode(conteudo).decode("utf-8")
                imagens_base64.append(img_base64)
                nomes_originais.append(file.filename)

            nomes_blob = await image_service.salva_imagem_no_blob(
                imagens_base64,
                container_name=CONTAINER_CENTRAL_AJUDA_IMAGENS,
                original_names=nomes_originais,
                save_original_name=True,
            )

            arquivos_meta = []
            for nome_original, blob_name in zip(nomes_originais, nomes_blob):
                arquivos_meta.append(
                    {
                        "nome_original": nome_original,
                        "blob_name": blob_name,
                    }
                )

            dados_solicitacao["arquivos"].extend(arquivos_meta)

        solicitacao = await central_ajuda_service.criar_solicitacao(
            dados_solicitacao=dados_solicitacao,
            usuario_id=user_id,
            usuario_nome=user_name,
        )

        Bcolors.print_bold_green("solicitacao")
        return SolicitacaoOut(**solicitacao)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro inesperado ao criar solicitação: {e}")
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )


@router.get(
    "/estatisticas",
    response_model=EstatisticasSolicitacoesOut,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, DASHBOARD]))],
    name="Obter estatísticas de solicitações",
)
@langfuse()
async def obter_estatisticas(
    request: Request,
    ano: Optional[int] = Query(
        None, description="Ano para filtrar (padrão: todos os anos)"
    ),
):
    """Retorna estatísticas das solicitações para dashboard."""
    try:
        _get_user_id(request)
        stats = await central_ajuda_service.obter_estatisticas(ano)
        return EstatisticasSolicitacoesOut(**stats)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro inesperado ao obter estatísticas: {e}")
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )


@router.get(
    "/graficos/mensal",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, DASHBOARD]))],
    name="Obter dados para gráfico mensal",
)
@langfuse()
async def obter_grafico_mensal(
    request: Request,
    ano: Optional[int] = Query(
        None, description="Ano para filtrar (padrão: ano atual)"
    ),
):
    try:
        _get_user_id(request)
        dados = await central_ajuda_service.obter_dados_grafico_mensal(ano)
        return dados

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro inesperado ao obter gráfico mensal: {e}")
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )


@router.get(
    "/recentes",
    response_model=List[SolicitacaoOut],
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, DASHBOARD]))],
    name="Listar solicitações recentes",
)
@langfuse()
async def listar_solicitacoes_recentes(
    request: Request,
    limite: int = Query(
        5, ge=1, le=20, description="Quantidade de solicitações (máx 20)"
    ),
):
    try:
        _get_user_id(request)
        solicitacoes = await central_ajuda_service.buscar_solicitacoes_recentes(limite)
        return [SolicitacaoOut(**solicitacao) for solicitacao in solicitacoes]

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro inesperado ao listar solicitações recentes: {e}")
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )


@router.get(
    "/{solicitacao_id}",
    response_model=SolicitacaoOut,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    name="Buscar solicitação por ID",
)
@langfuse()
async def buscar_solicitacao(solicitacao_id: str, request: Request):
    """Busca uma solicitação específica por ID."""
    try:
        user_id = _get_user_id(request)
        solicitacao = await central_ajuda_service.buscar_solicitacao(
            solicitacao_id, user_id
        )

        if not solicitacao:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Solicitação não encontrada",
            )

        return SolicitacaoOut(**solicitacao)

    except HTTPException:
        raise
    except BusinessException as b_e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(b_e))
    except ServiceException as s_e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(s_e))
    except Exception as e:
        logger.error(f"Erro inesperado ao buscar solicitação: {e}")
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )


@router.put(
    "/{solicitacao_id}",
    response_model=SolicitacaoOut,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, DASHBOARD]))],
    name="Atualizar solicitação",
)
@langfuse()
async def atualizar_solicitacao(
    solicitacao_id: str, solicitacao_data: SolicitacaoUpdateIn, request: Request
):
    """Atualiza uma solicitação."""
    try:
        user_id, user_name = _get_user_info(request)

        atualizacoes = {
            k: v for k, v in solicitacao_data.dict(exclude_unset=True).items()
        }

        if not atualizacoes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Nenhum dado fornecido para atualização",
            )

        solicitacao = await central_ajuda_service.atualizar_solicitacao(
            solicitacao_id=solicitacao_id,
            atualizacoes=atualizacoes,
            admin_id=user_id,
            admin_nome=user_name,
        )

        if not solicitacao:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Solicitação não encontrada",
            )

        return SolicitacaoOut(**solicitacao)

    except HTTPException:
        raise
    except ServiceException as s_e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(s_e))
    except Exception as e:
        logger.error(f"Erro inesperado ao atualizar solicitação: {e}")
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )


@router.delete(
    "/{solicitacao_id}",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR]))],
    name="Excluir solicitação",
)
@langfuse()
async def excluir_solicitacao(solicitacao_id: str, request: Request):
    """Exclui uma solicitação permanentemente."""
    try:
        user_id = _get_user_id(request)
        sucesso = await central_ajuda_service.excluir_solicitacao(
            solicitacao_id, user_id
        )

        if not sucesso:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Solicitação não encontrada",
            )

        return {"mensagem": "Solicitação excluída com sucesso"}

    except HTTPException:
        raise
    except ServiceException as s_e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(s_e))
    except Exception as e:
        logger.error(f"Erro inesperado ao excluir solicitação: {e}")
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor",
        )


@router.get(
    "/{solicitacao_id}/imagens",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    name="Listar imagens anexas da solicitação",
)
@langfuse()
async def listar_imagens_solicitacao(solicitacao_id: str, request: Request):
    """Retorna as imagens anexadas a uma solicitação em base64 para uso em carrossel."""
    user_id = _get_user_id(request)
    solicitacao = await central_ajuda_service.buscar_solicitacao(
        solicitacao_id, usuario_id=user_id
    )
    arquivos = solicitacao.get("arquivos", [])
    if not arquivos:
        return JSONResponse(content={"imagens": []})

    blob_names = [
        a["blob_name"] if isinstance(a, dict) and "blob_name" in a else a
        for a in arquivos
    ]

    imagens_binario = await image_service.get_imagem_do_blob(
        blob_names, container_name="central-ajuda-imagens"
    )

    imagens_info = []
    for original_entry, img_bin in zip(arquivos, imagens_binario):
        if isinstance(original_entry, dict):
            blob_name = original_entry.get("blob_name")
            nome_original = original_entry.get("nome_original")
        else:
            blob_name = original_entry
            nome_original = None

        imagem_b64 = (
            image_service.binario_to_base64(img_bin) if img_bin is not None else None
        )

        imagens_info.append(
            {
                "blob_name": blob_name,
                "nome_original": nome_original,
                "imagem_base64": imagem_b64,
            }
        )

    return JSONResponse(content={"imagens": imagens_info})


@router.get(
    "/imagem/{imagem_id}",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    name="Download de imagem da solicitação",
)
@langfuse()
async def baixar_imagem(imagem_id: str):
    """Faz o download de uma imagem individual do blob usando base64."""
    imagem_base64 = await image_service.buscar_imagem_b64_por_container_e_hashid(
        "central-ajuda-imagens", imagem_id
    )
    if not imagem_base64:
        raise HTTPException(status_code=404, detail="Imagem não encontrada")

    return JSONResponse(content={"imagem_base64": imagem_base64})


@router.get(
    "/{solicitacao_id}/download-anexos",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    name="Download de todos os anexos da solicitação",
)
@langfuse()
async def baixar_todos_anexos(solicitacao_id: str, request: Request):
    user_id = _get_user_id(request)
    solicitacao = await central_ajuda_service.buscar_solicitacao(
        solicitacao_id, usuario_id=user_id
    )
    arquivos = solicitacao.get("arquivos", [])
    if not arquivos:
        raise HTTPException(status_code=404, detail="Nenhum anexo encontrado.")

    blob_names = [
        a["blob_name"] if isinstance(a, dict) and "blob_name" in a else a
        for a in arquivos
    ]

    imagens_binario = await image_service.get_imagem_do_blob(
        blob_names, container_name="central-ajuda-imagens"
    )

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as zip_file:
        for img, original_entry in zip(imagens_binario, arquivos):
            if not img:
                continue
            if isinstance(original_entry, dict):
                nome_arquivo = original_entry.get(
                    "nome_original"
                ) or original_entry.get("blob_name")
            else:
                nome_arquivo = original_entry
            zip_file.writestr(nome_arquivo, img)
    zip_buffer.seek(0)

    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={
            "Content-Disposition": f"attachment; filename=anexos_{solicitacao_id}.zip"
        },
    )
