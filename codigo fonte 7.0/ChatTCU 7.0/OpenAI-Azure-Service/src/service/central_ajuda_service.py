import logging
import traceback
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

import httpx

from src.domain.historico_enums import TipoAcao, TipoEntidade
from src.exceptions import BusinessException, ServiceException
from src.infrastructure.mongo.central_ajuda_mongo import CentralAjudaMongo
from src.service import historico_service

logger = logging.getLogger(__name__)

MSG_USUARIO_NAO_IDENTIFICADO = "Usuário não identificado"
MSG_FORMATO_DATA_HORA = "%Y-%m-%d %H:%M:%S"


async def criar_solicitacao(
    dados_solicitacao: Dict[str, Any], usuario_id: str, usuario_nome: str
) -> Dict[str, Any]:
    """Cria uma nova solicitação"""
    try:
        if not usuario_id:
            raise ServiceException(MSG_USUARIO_NAO_IDENTIFICADO)

        solicitacao_id = str(uuid4())
        data_atual = datetime.now(timezone.utc).isoformat()

        documento_solicitacao = {
            "id": solicitacao_id,
            "tipo": dados_solicitacao["tipo"],
            "descricao": dados_solicitacao["descricao"],
            "arquivos": dados_solicitacao.get("arquivos", []),
            "usuario_id": usuario_id,
            "usuario_nome": usuario_nome,
            "data_criacao": data_atual,
            "data_atualizacao": None,
            "is_critical": False,
            "observacoes_equipe": None,
            "data_observacao": None,
            "resolvido": False,
            "melhoria": False,
            "motivo_resolucao": None,
            "resolvido_por": None,
            "data_resolucao": None,
        }

        sucesso = await CentralAjudaMongo.inserir_solicitacao(documento_solicitacao)

        if sucesso:
            await historico_service.registrar_acao(
                entidade_tipo=TipoEntidade.SOLICITACAO.value,
                entidade_id=solicitacao_id,
                acao=TipoAcao.CRIACAO.value,
                usuario_nome=usuario_nome,
                observacoes_equipe=None,
                motivo_resolucao=None,
            )

        return documento_solicitacao

    except BusinessException as b_e:
        logger.error(f"Erro de negócio ao criar solicitação: {b_e}")
        raise
    except ServiceException as s_e:
        logger.error(f"Erro de serviço ao criar solicitação: {s_e}")
        raise
    except Exception as e:
        logger.error(f"Erro inesperado ao criar solicitação: {e}")
        traceback.print_exc()
        raise ServiceException("Erro interno ao criar solicitação")


async def enviar_notificacao_teams(solicitacao: Dict[str, Any], webhook_url: str):
    """Envia notificação para o Microsoft Teams via Webhook"""
    try:
        tipo_label = {
            "problema": "🐛 Problema",
            "recurso": "💡 Sugestão de Recurso",
            "elogio": "⭐ Elogio",
        }.get(solicitacao["tipo"], solicitacao["tipo"])

        cor_tema = {
            "problema": "Attention",
            "recurso": "Good",
            "elogio": "Accent",
        }.get(solicitacao["tipo"], "Default")

        data_criacao = datetime.fromisoformat(solicitacao["data_criacao"])
        data_formatada = data_criacao.strftime("%d/%m/%Y às %H:%M")

        mensagem = {
            "type": "message",
            "attachments": [
                {
                    "contentType": "application/vnd.microsoft.card.adaptive",
                    "content": {
                        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                        "type": "AdaptiveCard",
                        "version": "1.4",
                        "body": [
                            {
                                "type": "TextBlock",
                                "text": "Nova Solicitação - ChatTCU",
                                "weight": "Bolder",
                                "size": "Large",
                                "color": cor_tema,
                            },
                            {
                                "type": "FactSet",
                                "facts": [
                                    {"title": "Tipo:", "value": tipo_label},
                                    {
                                        "title": "ID:",
                                        "value": f"`{solicitacao['id'][:8]}`",
                                    },
                                    {"title": "Data:", "value": data_formatada},
                                ],
                            },
                            {
                                "type": "TextBlock",
                                "text": "**Usuário**",
                                "weight": "Bolder",
                                "spacing": "Medium",
                            },
                            {
                                "type": "TextBlock",
                                "text": f"{solicitacao['usuario_nome']} ({solicitacao['usuario_id']})",
                                "wrap": True,
                            },
                            {
                                "type": "TextBlock",
                                "text": "**Descrição**",
                                "weight": "Bolder",
                                "spacing": "Medium",
                            },
                            {
                                "type": "TextBlock",
                                "text": solicitacao["descricao"],
                                "wrap": True,
                                "maxLines": 10,
                            },
                        ],
                    },
                }
            ],
        }

        if solicitacao.get("arquivos") and len(solicitacao["arquivos"]) > 0:
            mensagem["attachments"][0]["content"]["body"].append(
                {
                    "type": "TextBlock",
                    "text": f"**Arquivos Anexados:** {len(solicitacao['arquivos'])}",
                    "weight": "Bolder",
                    "spacing": "Medium",
                }
            )

            for arquivo in solicitacao["arquivos"]:
                mensagem["attachments"][0]["content"]["body"].append(
                    {"type": "TextBlock", "text": f"📎 {arquivo}", "wrap": True}
                )

        async with httpx.AsyncClient() as client:
            response = await client.post(webhook_url, json=mensagem, timeout=10.0)

            if response.status_code == 200:
                logger.info(
                    f"✅ Notificação enviada para Teams - Solicitação {solicitacao['id']}"
                )
            else:
                logger.error(
                    f"❌ Erro ao enviar para Teams: {response.status_code} - {response.text}"
                )

    except Exception as e:
        logger.error(f"Erro ao enviar notificação para Teams: {e}")
        traceback.print_exc()


async def buscar_solicitacao(
    solicitacao_id: str, usuario_id: str
) -> Optional[Dict[str, Any]]:
    """Busca uma solicitação específica"""
    try:
        if not usuario_id:
            raise ServiceException(MSG_USUARIO_NAO_IDENTIFICADO)

        if not solicitacao_id:
            raise ServiceException("ID da solicitação não identificado")

        solicitacao = await CentralAjudaMongo.buscar_solicitacao_por_id(solicitacao_id)

        if not solicitacao:
            return None

        return solicitacao

    except BusinessException:
        raise
    except ServiceException:
        raise
    except Exception as e:
        logger.error(f"Erro ao buscar solicitação {solicitacao_id}: {e}")
        traceback.print_exc()
        return None


async def listar_solicitacoes_usuario(
    usuario_id: str, pagina: int = 1, por_pagina: int = 20
) -> Dict[str, Any]:
    """Lista solicitações de um usuário com paginação"""
    try:
        if not usuario_id:
            raise ServiceException(MSG_USUARIO_NAO_IDENTIFICADO)

        resultado = await CentralAjudaMongo.buscar_solicitacoes_por_usuario(
            usuario_id, pagina, por_pagina
        )

        return resultado

    except ServiceException:
        raise
    except Exception as e:
        logger.error(f"Erro ao listar solicitações do usuário {usuario_id}: {e}")
        traceback.print_exc()
        return {
            "solicitacoes": [],
            "total": 0,
            "pagina": pagina,
            "por_pagina": por_pagina,
            "total_paginas": 0,
        }


async def listar_solicitacoes(filtros: Any) -> Dict[str, Any]:
    """Lista solicitações com filtros e paginação"""
    try:
        resultado = await CentralAjudaMongo.listar_solicitacoes(filtros)
        return resultado

    except Exception as e:
        logger.error(f"Erro ao listar solicitações: {e}")
        traceback.print_exc()
        return {
            "solicitacoes": [],
            "total": 0,
            "pagina": filtros.pagina,
            "por_pagina": filtros.por_pagina,
            "total_paginas": 0,
        }


@dataclass
class _FiltrosExport:
    """Filtros internos para exportação — sem dependência de schemas Pydantic."""

    tipo: Optional[str] = None
    situacao: Optional[str] = None
    texto_pesquisa: Optional[str] = None
    data_inicio: Optional[str] = None
    data_fim: Optional[str] = None
    ordenar_por: Optional[str] = "data_criacao"
    ordem: Optional[str] = "desc"
    pagina: Optional[int] = 1
    por_pagina: Optional[int] = 1
    status: Optional[str] = None
    prioridade: Optional[str] = None
    responsavel_id: Optional[str] = None
    usuario_id: Optional[str] = None


async def exportar_solicitacoes(filtros: Any) -> Dict[str, Any]:
    """Exporta todas as solicitações sem limite de paginação."""
    try:
        filtros_contagem = _FiltrosExport(
            tipo=getattr(filtros, "tipo", None),
            situacao=getattr(filtros, "situacao", None),
            texto_pesquisa=getattr(filtros, "texto_pesquisa", None),
            data_inicio=getattr(filtros, "data_inicio", None),
            data_fim=getattr(filtros, "data_fim", None),
            ordenar_por=getattr(filtros, "ordenar_por", "data_criacao"),
            ordem=getattr(filtros, "ordem", "desc"),
            pagina=1,
            por_pagina=1,
        )

        resultado_total = await CentralAjudaMongo.listar_solicitacoes(filtros_contagem)
        total = resultado_total.get("total", 0)

        if total == 0:
            return {
                "solicitacoes": [],
                "total": 0,
                "pagina": 1,
                "por_pagina": 0,
                "total_paginas": 0,
            }

        filtros_export = _FiltrosExport(
            tipo=getattr(filtros, "tipo", None),
            situacao=getattr(filtros, "situacao", None),
            texto_pesquisa=getattr(filtros, "texto_pesquisa", None),
            data_inicio=getattr(filtros, "data_inicio", None),
            data_fim=getattr(filtros, "data_fim", None),
            ordenar_por=getattr(filtros, "ordenar_por", "data_criacao"),
            ordem=getattr(filtros, "ordem", "desc"),
            pagina=1,
            por_pagina=total,
        )

        resultado = await CentralAjudaMongo.listar_solicitacoes(filtros_export)
        return {**resultado, "pagina": 1, "por_pagina": total, "total_paginas": 1}

    except Exception as e:
        logger.error(f"Erro ao exportar solicitações: {e}")
        traceback.print_exc()
        return {
            "solicitacoes": [],
            "total": 0,
            "pagina": 1,
            "por_pagina": 0,
            "total_paginas": 0,
        }


async def atualizar_solicitacao(
    solicitacao_id: str, atualizacoes: Dict[str, Any], admin_id: str, admin_nome: str
) -> Optional[Dict[str, Any]]:
    """Atualiza uma solicitação"""
    try:
        if not solicitacao_id:
            raise ServiceException("ID da solicitação não identificado")

        if not admin_id:
            raise ServiceException(MSG_USUARIO_NAO_IDENTIFICADO)

        if not atualizacoes:
            raise ServiceException("Nenhum dado fornecido para atualização")

        solicitacao_atual = await CentralAjudaMongo.buscar_solicitacao_por_id(
            solicitacao_id
        )

        if not solicitacao_atual:
            return None

        atualizacoes["data_atualizacao"] = datetime.now(timezone.utc).isoformat()

        sucesso = await CentralAjudaMongo.atualizar_solicitacao(
            solicitacao_id, atualizacoes
        )

        if not sucesso:
            return None

        await _registrar_historico_atualizacao(
            solicitacao_id, solicitacao_atual, atualizacoes, admin_nome
        )

        return await CentralAjudaMongo.buscar_solicitacao_por_id(solicitacao_id)

    except ServiceException:
        raise
    except Exception as e:
        logger.error(f"Erro ao atualizar solicitação {solicitacao_id}: {e}")
        traceback.print_exc()
        return None


async def excluir_solicitacao(solicitacao_id: str, usuario_id: str) -> bool:
    """Exclui uma solicitação permanentemente"""
    try:
        if not solicitacao_id:
            raise ServiceException("ID da solicitação não identificado")

        if not usuario_id:
            raise ServiceException(MSG_USUARIO_NAO_IDENTIFICADO)

        sucesso = await CentralAjudaMongo.excluir_solicitacao(solicitacao_id)
        return sucesso

    except ServiceException:
        raise
    except Exception as e:
        logger.error(f"Erro ao excluir solicitação {solicitacao_id}: {e}")
        traceback.print_exc()
        return False


async def obter_estatisticas(ano: Optional[int] = None) -> Dict[str, Any]:
    """Retorna estatísticas das solicitações para o dashboard"""
    try:
        stats = await CentralAjudaMongo.obter_estatisticas(ano)
        return stats

    except Exception as e:
        logger.error(f"Erro ao obter estatísticas: {e}")
        traceback.print_exc()
        return {
            "total_solicitacoes": 0,
            "por_tipo": {},
        }


async def obter_dados_grafico_mensal(ano: Optional[int] = None) -> Dict[str, Any]:
    """Retorna dados para o gráfico mensal por tipo"""
    try:
        dados = await CentralAjudaMongo.obter_dados_grafico_mensal(ano)
        return dados
    except Exception as e:
        logger.error(f"Erro ao obter dados de gráfico mensal: {e}")
        traceback.print_exc()
        return {
            "ano": ano or datetime.now().year,
            "meses": [
                "Jan",
                "Fev",
                "Mar",
                "Abr",
                "Mai",
                "Jun",
                "Jul",
                "Ago",
                "Set",
                "Out",
                "Nov",
                "Dez",
            ],
            "dados_por_tipo": {
                "problema": [0] * 12,
                "recurso": [0] * 12,
                "elogio": [0] * 12,
            },
        }


async def buscar_solicitacoes_recentes(limite: int = 5) -> List[Dict[str, Any]]:
    """Retorna as solicitações mais recentes"""
    try:
        solicitacoes = await CentralAjudaMongo.buscar_solicitacoes_recentes(limite)
        return solicitacoes
    except Exception as e:
        logger.error(f"Erro ao buscar solicitações recentes: {e}")
        traceback.print_exc()
        return []


def _derivar_situacao(
    is_critical: bool,
    observacoes: Optional[str],
    resolvido: bool,
    melhoria: bool = False,
) -> str:
    """
    Espelha getSituacaoFromItem do frontend — mesma ordem de prioridade.
    arquivado > bug > melhoria > verificado > pendente
    """
    if resolvido:
        # ATUALIZADO: era "melhoria", agora é "arquivado"
        return "arquivado"
    if is_critical:
        # ATUALIZADO: era "critico"
        return "bug"
    if melhoria:
        return "melhoria"
    if observacoes is not None:
        # ATUALIZADO: era "em_analise"
        return "verificado"
    # ATUALIZADO: era "nao_analisado"
    return "pendente"


async def _registrar_historico_atualizacao(
    solicitacao_id: str,
    solicitacao_anterior: Dict[str, Any],
    atualizacoes: Dict[str, Any],
    usuario_nome: str,
) -> None:
    """Registra no histórico as alterações feitas em uma solicitação."""
    try:
        situacao_anterior = _derivar_situacao(
            is_critical=solicitacao_anterior.get("is_critical", False),
            observacoes=solicitacao_anterior.get("observacoes_equipe"),
            resolvido=solicitacao_anterior.get("resolvido", False),
            melhoria=solicitacao_anterior.get("melhoria", False),
        )

        is_critical_novo = atualizacoes.get(
            "is_critical", solicitacao_anterior.get("is_critical", False)
        )
        observacoes_novo = atualizacoes.get(
            "observacoes_equipe", solicitacao_anterior.get("observacoes_equipe")
        )
        resolvido_novo = atualizacoes.get(
            "resolvido", solicitacao_anterior.get("resolvido", False)
        )
        melhoria_novo = atualizacoes.get(
            "melhoria", solicitacao_anterior.get("melhoria", False)
        )

        situacao_nova = _derivar_situacao(
            is_critical=is_critical_novo,
            observacoes=observacoes_novo,
            resolvido=resolvido_novo,
            melhoria=melhoria_novo,
        )

        if situacao_anterior == situacao_nova:
            return

        await historico_service.registrar_acao(
            entidade_tipo=TipoEntidade.SOLICITACAO.value,
            entidade_id=solicitacao_id,
            acao=TipoAcao.ALTERAR_SITUACAO.value,
            usuario_nome=usuario_nome,
            observacoes_equipe=observacoes_novo if observacoes_novo else None,
            motivo_resolucao=atualizacoes.get("motivo_resolucao"),
            descricao=f"Mudou de '{situacao_anterior}' para '{situacao_nova}'",
        )

        await CentralAjudaMongo.atualizar_solicitacao(
            solicitacao_id, {"tem_historico": True}
        )

    except Exception as e:
        logger.error(f"Erro ao registrar histórico: {e}")
        traceback.print_exc()
