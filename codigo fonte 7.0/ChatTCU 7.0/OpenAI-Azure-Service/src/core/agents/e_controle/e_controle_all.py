import asyncio
import logging
from typing import Any, Dict, Optional

from src.core.agents.e_controle.e_controle_descricao import gerar_descricao_por_id
from src.core.agents.e_controle.e_controle_resumo import gerar_resumo_por_id
from src.core.agents.e_controle.e_controle_tipo import classificar_tipo_por_id

logger = logging.getLogger(__name__)


async def gerar_todas_informacoes_por_id(
    doc_id: str,
    prompt_usuario: str,
    token: Optional[str],
    usr_roles: Optional[Any] = None,
    login: Optional[str] = None,
) -> Dict[str, Any]:
    try:
        # Executa as três operações em paralelo
        resumo_task = gerar_resumo_por_id(
            doc_id=doc_id,
            prompt_usuario=prompt_usuario if prompt_usuario else "Resuma o documento",
            token=token,
            usr_roles=usr_roles,
            login=login,
        )
        tipo_task = classificar_tipo_por_id(
            doc_id=doc_id,
            token=token,
            usr_roles=usr_roles,
            login=login,
        )
        descricao_task = gerar_descricao_por_id(
            doc_id=doc_id,
            token=token,
            usr_roles=usr_roles,
            login=login,
        )
        # Aguarda todas as operações
        resumo_result, tipo_result, descricao_result = await asyncio.gather(
            resumo_task, tipo_task, descricao_task, return_exceptions=True
        )
        # Trata possíveis exceções
        if isinstance(resumo_result, Exception):
            logger.error(f"Erro ao gerar resumo: {resumo_result}")
            resumo_result = {
                "summary": "Erro ao gerar resumo",
                "doc_id": doc_id,
                "file_name": None,
            }
        if isinstance(tipo_result, Exception):
            logger.error(f"Erro ao classificar tipo: {tipo_result}")
            tipo_result = {
                "tipo_documento": "Erro ao classificar",
                "doc_id": doc_id,
                "file_name": None,
            }
        if isinstance(descricao_result, Exception):
            logger.error(f"Erro ao gerar descrição: {descricao_result}")
            descricao_result = {
                "descricao": "Erro ao gerar descrição",
                "doc_id": doc_id,
                "file_name": None,
            }
        # Consolida resultados
        resultado_consolidado = {
            "doc_id": doc_id,
            "file_name": resumo_result.get("file_name")
            or tipo_result.get("file_name")
            or descricao_result.get("file_name"),
            "summary": resumo_result.get("summary", ""),
            "tipo_documento": tipo_result.get("tipo_documento", ""),
            "descricao": descricao_result.get("descricao", ""),
        }
        logger.info(f"Informações consolidadas geradas para documento {doc_id}")
        return {"todas": resultado_consolidado}
    except (ValueError, KeyError) as e:
        logger.exception(f"Erro ao gerar todas as informações do documento {doc_id}")
        return {
            "todas": {
                "doc_id": doc_id,
                "file_name": None,
                "summary": f"Erro: {str(e)}",
                "tipo_documento": f"Erro: {str(e)}",
                "descricao": f"Erro: {str(e)}",
            }
        }
