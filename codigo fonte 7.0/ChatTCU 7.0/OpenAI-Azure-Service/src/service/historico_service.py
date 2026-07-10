import logging
import traceback
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import uuid4

from src.domain.historico_enums import TipoAcao, TipoEntidade
from src.exceptions import ServiceException
from src.infrastructure.mongo.historico_mongo import HistoricoMongo

logger = logging.getLogger(__name__)


def _validar_tipo_entidade(entidade_tipo: str) -> TipoEntidade:
    """Valida e converte tipo de entidade para enum"""
    try:
        return TipoEntidade(entidade_tipo)
    except ValueError:
        tipos_validos = [e.value for e in TipoEntidade]
        raise ServiceException(
            f"Tipo de entidade inválido: '{entidade_tipo}'. "
            f"Tipos válidos: {', '.join(tipos_validos)}"
        )


def _validar_tipo_acao(acao: str) -> TipoAcao:
    """Valida e converte tipo de ação para enum"""
    try:
        # Busca o enum pelo valor
        for tipo_acao in TipoAcao:
            if tipo_acao.value == acao:
                return tipo_acao
        raise ValueError(f"Ação '{acao}' não encontrada")
    except ValueError:
        acoes_validas = [a.value for a in TipoAcao]
        raise ServiceException(
            f"Tipo de ação inválido: '{acao}'. "
            f"Ações válidas: {', '.join(acoes_validas)}"
        )


async def registrar_acao(
    entidade_tipo: str,
    entidade_id: str,
    acao: str,
    usuario_nome: str,
    observacoes_equipe: Optional[str] = None,
    motivo_resolucao: Optional[str] = None,
    descricao: Optional[str] = None,
) -> bool:
    """
    Registra uma ação no histórico.

    Args:
        entidade_tipo: Tipo da entidade ("solicitacao" ou "feedback")
        entidade_id: ID da entidade
        acao: Tipo da ação
        usuario_nome: Nome do usuário que executou a ação
        observacoes_equipe: Observações da equipe (opcional)
        motivo_resolucao: Motivo da resolução (opcional)

    Returns:
        True se registrado com sucesso, False caso contrário

    Raises:
        ServiceException: Se parâmetros inválidos
    """
    try:
        # Validações
        tipo_entidade_enum = _validar_tipo_entidade(entidade_tipo)
        tipo_acao_enum = _validar_tipo_acao(acao)

        if not entidade_id:
            raise ServiceException("ID da entidade não pode ser vazio")

        if not usuario_nome:
            raise ServiceException("Nome do usuário não pode ser vazio")

        historico_id = str(uuid4())
        data_atual = datetime.now(timezone.utc).isoformat()

        documento_historico = {
            "id": historico_id,
            "entidade_tipo": tipo_entidade_enum.value,
            "entidade_id": entidade_id,
            "acao": tipo_acao_enum.value,
            "descricao": descricao or tipo_acao_enum.descricao,
            "usuario_nome": usuario_nome,
            "data_acao": data_atual,
            "observacoes_equipe": observacoes_equipe,
            "motivo_resolucao": motivo_resolucao,
        }

        sucesso = await HistoricoMongo.inserir_historico(documento_historico)

        if sucesso:
            logger.info(
                f"Histórico registrado: {tipo_entidade_enum.value}/{entidade_id} "
                f"- {tipo_acao_enum.value} por {usuario_nome}"
            )

        return sucesso

    except ServiceException:
        raise
    except Exception as e:
        logger.error(f"Erro ao registrar ação no histórico: {e}")
        traceback.print_exc()
        return False


async def buscar_historico(entidade_tipo: str, entidade_id: str) -> Dict[str, Any]:
    """
    Busca todo o histórico de uma entidade.

    Args:
        entidade_tipo: Tipo da entidade ("solicitacao" ou "feedback")
        entidade_id: ID da entidade

    Returns:
        Dicionário com entidade_tipo, entidade_id e lista de histórico

    Raises:
        ServiceException: Se parâmetros inválidos
    """
    try:
        # Validações
        tipo_entidade_enum = _validar_tipo_entidade(entidade_tipo)

        if not entidade_id:
            raise ServiceException("ID da entidade não pode ser vazio")

        historico = await HistoricoMongo.buscar_historico_por_entidade(
            tipo_entidade_enum.value, entidade_id
        )

        return {
            "entidade_tipo": tipo_entidade_enum.value,
            "entidade_id": entidade_id,
            "historico": historico,
        }

    except ServiceException:
        raise
    except Exception as e:
        logger.error(f"Erro ao buscar histórico: {e}")
        traceback.print_exc()
        return {
            "entidade_tipo": entidade_tipo,
            "entidade_id": entidade_id,
            "historico": [],
        }
