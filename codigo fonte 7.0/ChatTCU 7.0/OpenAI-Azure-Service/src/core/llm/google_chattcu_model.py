"""Modelo ChatVertexAI customizado com injeção automática de Google Search."""

import logging
from typing import Any, Dict, List, Optional, Tuple

from google.cloud.aiplatform_v1beta1.types import (
    Candidate,
)
from google.cloud.aiplatform_v1beta1.types import (
    Tool as GapicTool,
)
from langchain_core.messages.ai import UsageMetadata
from langchain_core.outputs import ChatGenerationChunk, ChatResult
from langchain_google_vertexai import ChatVertexAI
from langchain_google_vertexai.functions_utils import _ToolsType
from pydantic import Field
from vertexai.generative_models._generative_models import GenerationResponse

from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


def _extrair_metadados_grounding(candidato: Candidate) -> Dict[str, Any]:
    """Extrai metadados de grounding de um candidato da resposta Gemini.

    Args:
        candidato: Candidato da resposta do Gemini contendo grounding_metadata.

    Returns:
        Dicionário com metadados estruturados de busca Google.
    """
    metadados: Dict[str, Any] = {}

    try:
        grounding = candidato.grounding_metadata
    except AttributeError:
        Bcolors.print_bold_red(
            "A resposta do Gemini não contém grounding_metadata. Verifique se a ferramenta Google Search está habilitada e se o modelo suporta grounding."
        )
        return metadados

    if not grounding:
        return metadados

    metadados["call"] = True

    consultas_web = list(grounding.web_search_queries)

    metadados["queries"] = consultas_web if consultas_web else []

    fontes = []
    for chunk in grounding.grounding_chunks:
        if chunk.web:
            fontes.append(
                {
                    "title": chunk.web.title,
                    "url": chunk.web.uri,
                }
            )

    # if fontes:
    #     metadados["fontes_busca"] = fontes

    trechos = []
    for suporte in grounding.grounding_supports:
        trecho: Dict[str, Any] = {}

        if suporte.segment:
            # trecho["texto"] = suporte.segment.text
            trecho["indice_inicio"] = suporte.segment.start_index
            trecho["indice_fim"] = suporte.segment.end_index

        trecho["indices_fontes"] = list(suporte.grounding_chunk_indices)
        # trecho["scores_confianca"] = list(suporte.confidence_scores)
        trechos.append(trecho)

    citacoes = []
    for trecho in trechos:
        indices_fontes = trecho.get("indices_fontes", [])
        fontes_referenciadas = [fontes[i] for i in indices_fontes if i < len(fontes)]

        for fonte in fontes_referenciadas:
            citacao = {
                "url": fonte["url"],
                "title": fonte["title"],
                # "texto_citado": trecho.get("texto", ""),
                "start_index": trecho.get("indice_inicio"),
                "end_index": trecho.get("indice_fim"),
            }
            citacoes.append(citacao)

    # if trechos:
    #     metadados["trechos_fundamentados"] = trechos

    metadados["citations"] = citacoes if citacoes else []
    metadados["open_pages"] = []

    # if grounding.search_entry_point and grounding.search_entry_point.rendered_content:
    #     metadados["ponto_entrada_busca"] = grounding.search_entry_point.rendered_content

    # consultas_retrieval = list(grounding.retrieval_queries)

    # if consultas_retrieval:
    #     metadados["consultas_retrieval"] = consultas_retrieval

    return metadados


class ChatTCUComBuscaGoogle(ChatVertexAI):
    """Extensão do ChatVertexAI que injeta automaticamente a tool Google Search
    e enriquece a resposta com metadados estruturados de grounding.

    Ao utilizar esta classe, toda chamada ao modelo Gemini terá a ferramenta
    ``google_search`` habilitada, permitindo que o modelo fundamente suas
    respostas em resultados de busca da web. Os metadados de grounding são
    extraídos da resposta bruta e adicionados ao ``response_metadata`` da
    ``AIMessage`` retornada sob a chave ``web_search_metadata``.

    Exemplo de uso:
        .. code-block:: python

            from src.core.llm.google_chattcu_model import ChatTCUComBuscaGoogle

            llm = ChatTCUComBuscaGoogle(
                model="gemini-2.0-flash",
                project="meu-projeto-gcp",
                location="us-central1",
            )
            resposta = llm.invoke("Quais as últimas notícias sobre LLMs?")

            # Acessar metadados de busca:
            metadados = resposta.response_metadata.get("web_search_metadata", {})
            fontes = metadados.get("fontes_busca", [])
    """

    busca_google_habilitada: bool = Field(
        default=True,
        description="Habilita a injeção automática da tool Google Search.",
    )

    def _tools_gemini(
        self,
        tools: Optional[_ToolsType] = None,
        functions: Optional[_ToolsType] = None,
    ) -> Optional[List[GapicTool]]:
        """Sobrescreve para injetar a tool google_search junto às tools do usuário."""
        ferramentas_formatadas = super()._tools_gemini(tools=tools, functions=functions)

        if not self.busca_google_habilitada:
            return ferramentas_formatadas

        ferramenta_busca = GapicTool(google_search=GapicTool.GoogleSearch())

        if ferramentas_formatadas:
            ferramentas_formatadas.append(ferramenta_busca)
        else:
            ferramentas_formatadas = [ferramenta_busca]

        return ferramentas_formatadas

    def _gemini_response_to_chat_result(
        self, response: GenerationResponse
    ) -> ChatResult:
        """Sobrescreve o tratamento da resposta para extrair metadados de grounding
        do Google Search e adicioná-los ao response_metadata da AIMessage."""
        resultado = super()._gemini_response_to_chat_result(response)

        for i, candidato in enumerate(response.candidates):
            if i < len(resultado.generations):
                mensagem = resultado.generations[i].message

                metadados_busca = _extrair_metadados_grounding(candidato)
                if metadados_busca:
                    # Garantir que o dicionário exista antes de atualizar
                    if "response_metadata" not in mensagem:
                        mensagem.response_metadata = {}

                    # O .update() é fundamental para não perder campos
                    # de 'thought' ou 'reasoning' já preenchidos pelo SDK
                    mensagem.response_metadata.update(
                        {"web_search_metadata": metadados_busca}
                    )

        return resultado

    def _gemini_chunk_to_generation_chunk(
        self,
        response_chunk: GenerationResponse,
        prev_total_usage: Optional[UsageMetadata] = None,
    ) -> Tuple[ChatGenerationChunk, Optional[UsageMetadata]]:
        """Sobrescreve para enriquecer chunks de streaming com metadados de grounding."""
        chunk, total_lc_usage = super()._gemini_chunk_to_generation_chunk(
            response_chunk, prev_total_usage=prev_total_usage
        )

        # Bcolors.print_bold_orange(str(response_chunk))

        # Garantir que o dicionário exista antes de atualizar
        if not hasattr(chunk.message, "response_metadata"):
            chunk.message.response_metadata = {}

        if response_chunk.candidates:
            candidato_principal = response_chunk.candidates[0]

            metadados_busca = _extrair_metadados_grounding(candidato_principal)
            if metadados_busca:
                # O .update() é fundamental para não perder campos
                # de 'thought' ou 'reasoning' já preenchidos pelo SDK
                chunk.message.response_metadata.update(
                    {"web_search_metadata": metadados_busca}
                )

        return chunk, total_lc_usage
