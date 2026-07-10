import logging
from typing import Any, Dict, Optional

from langchain.docstore.document import Document
from langchain_core.messages import HumanMessage, SystemMessage

from src.core.agents.e_controle.e_controle_documento_service import (
    EControleDocumentoService,
)
from src.core.agents.e_controle.tipo_documento_input import TipoDocumentoEControle
from src.core.llm.model_factory import ModelFactory
from src.infrastructure.env import MODELO_EXTRATOR_DOCUMENTOS, MODELOS
from src.infrastructure.lang_graph.utils.llm_streams_utils import LLMHandler

logger = logging.getLogger(__name__)


async def gerar_resumo_documento(
    documento: TipoDocumentoEControle,
    prompt_usuario: str,
    token: Optional[str],
    model_key: str = MODELO_EXTRATOR_DOCUMENTOS,
) -> Dict[str, Any]:
    if not documento.conteudo and not documento.resumo:
        logger.warning(f"Documento {documento.id} sem conteúdo para resumir")
        return {"resumo": "", "summary_docs": [], "chosen_docs": []}

    # Converte para Document do LangChain
    doc = documento.to_langchain_document()

    # Configura LLM
    model_conf = MODELOS[model_key]
    llm = ModelFactory.get_model(
        token=token,
        model=model_conf,
        stream=False,
        max_tokens_out=model_conf.get("max_tokens_out"),
        max_reasoning_tokens=0,
        raciocinio=False,
        websearch=False,
    )

    # Prompt otimizado para resumo direto sem interação
    system_prompt = (
        "Você é um assistente especializado em analisar documentos de controle do TCU. "
        "Gere um resumo objetivo, direto e conciso em português do Brasil. "
        "Diretrizes: seja fiel ao conteúdo, não invente fatos, não ofereça opções ou perguntas, "
        "não use formatação (Markdown/HTML). Mantenha entre 3 e 8 frases."
    )

    human_prompt = (
        f"Pedido: {prompt_usuario}\n\n"
        f"Documento: {documento.file_name or 'sem nome'}\n"
        f"Ação de Controle: {documento.acao_controle or 'N/A'}\n\n"
        # Limita para evitar overflow
        f"Conteúdo:\n{doc.page_content[:10000]}"
    )

    mensagens = [SystemMessage(system_prompt), HumanMessage(human_prompt)]

    try:
        resposta = await llm.ainvoke(input=mensagens)
        texto_retornado, _, _ = LLMHandler._parse_chunk_content(resposta.content)
        resumo = texto_retornado.strip()
    except Exception as e:
        logger.exception("Erro ao invocar LLM para sumarização")
        resumo = f"Erro ao gerar resumo: {e}"

    summary_doc = Document(
        page_content=resumo,
        metadata={
            "processing": "summary_llm",
            "doc_id": documento.id,
            "file_name": documento.file_name,
        },
    )

    return {
        "summary": resumo,
        "doc_id": documento.id,
        "file_name": documento.file_name,
    }


async def gerar_resumo_por_id(
    doc_id: str,
    prompt_usuario: str,
    token: Optional[str],
    usr_roles: Optional[Any] = None,
    login: Optional[str] = None,
    model_key: str = MODELO_EXTRATOR_DOCUMENTOS,
) -> Dict[str, Any]:
    servico = EControleDocumentoService(usr_roles=usr_roles, login=login)
    documento = await servico.buscar_por_id(doc_id)

    if not documento:
        return {"summary": "", "summary_docs": [], "chosen_docs": [], "documento": None}

    return await gerar_resumo_documento(
        documento=documento,
        prompt_usuario=prompt_usuario,
        token=token,
        model_key=model_key,
    )
