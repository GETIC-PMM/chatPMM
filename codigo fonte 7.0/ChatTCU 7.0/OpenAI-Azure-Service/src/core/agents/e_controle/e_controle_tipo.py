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


async def classificar_tipo_documento(
    documento: TipoDocumentoEControle,
    token: Optional[str],
    model_key: str = MODELO_EXTRATOR_DOCUMENTOS,
) -> Dict[str, Any]:
    """
    Classifica o tipo de documento usando LLM.

    Args:
        documento: Documento a ser classificado
        token: Token de autenticação
        model_key: Chave do modelo LLM

    Returns:
        Dict com 'tipo_documento', 'confianca' (opcional)
    """
    if not documento.conteudo and not documento.resumo:
        logger.warning(f"Documento {documento.id} sem conteúdo para classificar")
        return {"tipo_documento": "Desconhecido", "confianca": 0.0}

    # Usa conteúdo ou resumo (fallback)
    texto = documento.conteudo or documento.resumo or ""

    # Configura LLM
    model_conf = MODELOS[model_key]
    llm = ModelFactory.get_model(
        token=token,
        model=model_conf,
        stream=False,
        max_tokens_out=model_conf.get("max_tokens_out", 500),
        max_reasoning_tokens=0,
        raciocinio=False,
        websearch=False,
    )

    system_prompt = (
        "Você é um especialista em classificação de documentos do TCU. "
        "Analise o conteúdo e identifique o tipo do documento. "
        "Tipos possíveis: Acórdão, Relatório de Auditoria, Voto, Proposta de Encaminhamento, "
        "Instrução, Despacho, Ofício, Parecer, Determinação, Recomendação, Outro. "
        "Responda APENAS com o nome do tipo identificado, sem explicações adicionais."
    )

    human_prompt = (
        f"Nome do arquivo: {documento.file_name or 'sem nome'}\n"
        f"Ação de Controle: {documento.acao_controle or 'N/A'}\n\n"
        f"Conteúdo (primeiros 5000 caracteres):\n{texto[:5000]}\n\n"
        f"Qual o tipo deste documento?"
    )

    mensagens = [SystemMessage(system_prompt), HumanMessage(human_prompt)]

    try:
        resposta = await llm.ainvoke(input=mensagens)
        tipo_classificado, _, _ = LLMHandler._parse_chunk_content(resposta.content)
        tipo_classificado = tipo_classificado.strip()
    except Exception as e:
        logger.exception("Erro ao invocar LLM para classificação de tipo")
        tipo_classificado = f"Erro: {e}"

    return {
        "tipo_documento": tipo_classificado,
        "doc_id": documento.id,
        "file_name": documento.file_name,
    }


async def classificar_tipo_por_id(
    doc_id: str,
    token: Optional[str],
    usr_roles: Optional[Any] = None,
    login: Optional[str] = None,
    model_key: str = MODELO_EXTRATOR_DOCUMENTOS,
) -> Dict[str, Any]:
    """
    Busca documento por ID e classifica seu tipo.

    Args:
        doc_id: ID do documento no índice
        token: Token de autenticação
        usr_roles: Roles do usuário
        login: Login do usuário
        model_key: Modelo LLM a usar

    Returns:
        Dict com 'tipo_documento', 'doc_id', 'file_name'
    """
    servico = EControleDocumentoService(usr_roles=usr_roles, login=login)
    documento = await servico.buscar_por_id(doc_id)

    if not documento:
        return {"tipo_documento": "Não encontrado", "doc_id": doc_id, "file_name": None}

    return await classificar_tipo_documento(
        documento=documento,
        token=token,
        model_key=model_key,
    )
