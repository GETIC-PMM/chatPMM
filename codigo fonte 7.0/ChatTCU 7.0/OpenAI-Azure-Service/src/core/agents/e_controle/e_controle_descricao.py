"""
Gera descrição estruturada de documentos E-Controle usando LLM.
A descrição é mais detalhada que o resumo e pode incluir metadados.
"""

import logging
from typing import Any, Dict, Optional

from langchain_core.messages import HumanMessage, SystemMessage

from src.core.agents.e_controle.e_controle_documento_service import (
    EControleDocumentoService,
)
from src.core.agents.e_controle.tipo_documento_input import TipoDocumentoEControle
from src.core.llm.model_factory import ModelFactory
from src.infrastructure.env import MODELO_EXTRATOR_DOCUMENTOS, MODELOS
from src.infrastructure.lang_graph.utils.llm_streams_utils import LLMHandler

logger = logging.getLogger(__name__)


async def gerar_descricao_documento(
    documento: TipoDocumentoEControle,
    token: Optional[str],
    model_key: str = MODELO_EXTRATOR_DOCUMENTOS,
) -> Dict[str, Any]:
    if not documento.conteudo and not documento.resumo:
        logger.warning(f"Documento {documento.id} sem conteúdo para descrever")
        return {
            "descricao": "",
            "doc_id": documento.id,
            "file_name": documento.file_name,
        }

    texto = documento.conteudo or documento.resumo or ""

    # Configura LLM
    model_conf = MODELOS[model_key]
    llm = ModelFactory.get_model(
        token=token,
        model=model_conf,
        stream=False,
        max_tokens_out=model_conf.get("max_tokens_out", 1000),
        max_reasoning_tokens=0,
        raciocinio=False,
        websearch=False,
    )

    system_prompt = (
        "Você é um especialista em documentos do TCU. "
        "Gere uma descrição estruturada do documento em português do Brasil. "
        "A descrição deve incluir: "
        "1) Sobre o que se trata o documento (Acórdão, Relatório, Voto, etc.) "
        "2) Sobre o que é o conteúdo principal apresenta, citando as entidades (ex: Despesas administrastivas "
        "   de tal organização no ano de 2025) "
        "3) Principais pontos tratados no documento (Ex: Principais pontos incluem: - Identificação que os gastos"
        "   ultrapassaram o teto estabelecido) "
        "Seja objetivo e factual. Não use formatação especial."
    )

    human_prompt = (
        f"Arquivo: {documento.file_name or 'sem nome'}\n"
        f"Ação de Controle: {documento.acao_controle or 'N/A'}\n\n"
        f"Conteúdo (primeiros 8000 caracteres):\n{texto[:8000]}\n\n"
        f"Gere a descrição estruturada deste documento."
    )

    mensagens = [SystemMessage(system_prompt), HumanMessage(human_prompt)]

    try:
        resposta = await llm.ainvoke(input=mensagens)
        descricao, _, _ = LLMHandler._parse_chunk_content(resposta.content)
        descricao = descricao.strip()
    except Exception as e:
        logger.exception("Erro ao invocar LLM para geração de descrição")
        descricao = f"Erro ao gerar descrição: {e}"

    return {
        "descricao": descricao,
        "doc_id": documento.id,
        "file_name": documento.file_name,
    }


async def gerar_descricao_por_id(
    doc_id: str,
    token: Optional[str],
    usr_roles: Optional[Any] = None,
    login: Optional[str] = None,
    model_key: str = MODELO_EXTRATOR_DOCUMENTOS,
) -> Dict[str, Any]:
    """
    Busca documento por ID e gera descrição.

    Args:
        doc_id: ID do documento no índice
        token: Token de autenticação
        usr_roles: Roles do usuário
        login: Login do usuário
        model_key: Modelo LLM a usar

    Returns:
        Dict com 'descricao', 'doc_id', 'file_name'
    """
    servico = EControleDocumentoService(usr_roles=usr_roles, login=login)
    documento = await servico.buscar_por_id(doc_id)

    if not documento:
        return {
            "descricao": "Documento não encontrado",
            "doc_id": doc_id,
            "file_name": None,
        }

    return await gerar_descricao_documento(
        documento=documento,
        token=token,
        model_key=model_key,
    )
