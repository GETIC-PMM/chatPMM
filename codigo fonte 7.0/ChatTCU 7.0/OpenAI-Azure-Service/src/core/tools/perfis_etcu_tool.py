import json
import logging
from typing import Any

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import tool

from src.domain.nome_indice_enum import NomeIndiceEnum
from src.domain.tipo_busca_enum import TipoBuscaEnum
from src.infrastructure.cognitive_search.cognitive_search import CognitiveSearch
from src.infrastructure.env import INDEX_NAME_PERFIS_ETCU
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedEntraIDToken

logger = logging.getLogger(__name__)


class PerfisETCUTool:
    @classmethod
    def get_perfil_tcu(cls, instance) -> str:
        token = instance.token

        if not token:
            return "{}"

        perfil = {}

        try:
            if isinstance(token, DecodedEntraIDToken):
                perfil = {
                    "codigo_usuario": getattr(token, "codigo_usuario", None),
                    "nome": getattr(token, "nome", None),
                    "codigo_lotacao": getattr(token, "codigo_lotacao", None),
                    "lotacao": getattr(token, "lotacao", None),
                    "nome_lotacao_completo": getattr(
                        token, "nome_lotacao_completo", None
                    ),
                    "login": getattr(token, "login", None),
                    "roles": getattr(token, "siga_roles", None)
                    or getattr(token, "entraid_roles", None),
                }
            return json.dumps(perfil, ensure_ascii=False)
        except Exception:
            return str(perfil)

    @classmethod
    async def _get_pergunta_parafraseada(cls, instance) -> str:
        """Gera uma versão simplificada da pergunta para busca por palavras-chave."""
        # Simplificação para melhorar a busca: extrair somente palavras-chave relacionadas
        # aos mesmos campos exibidos em item_content (perfil_nome, recurso_seq_cod/sigla,
        query = instance.chatinput.prompt_usuario
        prompt = """
                Extraia apenas palavras-chave do texto a seguir para uso em busca textual.

                Regras:
                - Restrinja-se a termos que possam ocorrer nos campos dos perfis: nome do perfil, descrição do perfil,
                    sigla ou identificação do recurso computacional e tipos de usuário com acesso.
                - Não inclua links, frases completas, números irrelevantes, comentários ou qualquer explicação.
                - Não invente termos; use apenas palavras presentes ou inferências diretas e óbvias do texto.
                - Omitir entidades como: TCU, Tribunal, Tribunal de Contas da União.
                - Remova artigos/stopwords (ex.: o, a, os, as) e expressões como "o que", "qual", "quando", ".
                - Formato da resposta: uma única linha com palavras-chave separadas por espaço. Nada mais.

                Texto: {query}
                """
        chain = (
            ChatPromptTemplate.from_template(prompt) | instance.llm | StrOutputParser()
        )
        try:
            resp = await chain.ainvoke({"query": query})
            # Remove quebras de linha e espaços extras
            search_terms = " ".join(resp.strip().split())

            logger.info(
                Bcolors.string_bold_blue(
                    f">>> Termos de busca extraídos: {search_terms}"
                )
            )

            return search_terms
        except Exception as e:
            logger.error("Falha ao extrair termos de busca: %s", e)

            # Fallback: usar a query original simplificada
            return (
                query.lower()
                .replace("não consigo", "")
                .replace("quais", "")
                .replace("preciso", "")
                .strip()
            )

    @classmethod
    def _safe_text(cls, v: Any) -> str:
        return str(v or "").replace("\n", " ").replace("\r", " ").strip()

    @classmethod
    def get_tool(cls, instance):
        # @timer(logger)
        @tool
        async def perfis_etcu() -> dict:
            """
            Perfis do Tribunal de Contas da União (TCU).
            Ferramenta de busca de Perfis do Siga (e-TCU) destinada a localizar perfis e
            serviços relacionados a recursos e funções computacionais, permitindo identificar o
            perfil permitido e obter o link para solicitação ou concessão de acesso.
            """
            query = (
                instance.chatinput.prompt_usuario.strip()
                if instance.chatinput.prompt_usuario
                else None
            )

            if not query:
                raise ValueError(
                    "Nenhuma query fornecida para o retriever de perfis ETCU"
                )

            index = INDEX_NAME_PERFIS_ETCU
            cogs = CognitiveSearch(
                index_name=index,
                chunk_size=1,
                usr_roles=instance.token.siga_roles,
                login=instance.token.login,
            )

            # Mantém uma simplificação do texto de busca, semelhante ao uso de filtro no retriever de jurisprudência
            pergunta_parafraseada = await cls._get_pergunta_parafraseada(instance)

            perfil_tcu = cls.get_perfil_tcu(instance)
            logger.info("Perfil TCU obtido: %s", perfil_tcu)

            similarity_docs = await cogs.buscar_trechos_relevantes(
                search_text=pergunta_parafraseada,
                filtro=None,
                selecao=[
                    "recurso_seq_cod",
                    "perfil_nome",
                    "perfil_descricao",
                    "recurso_computacional_sigla",
                    "perfil_url_link_concessao",
                    "perfil_tipo_usuario",
                ],
                search_fields=[
                    "perfil_nome",
                    "perfil_descricao",
                    "funcao_computacional_descricao",
                    "funcao_computacional_apelido",
                    "recurso_computacional_sigla",
                    "recurso_computacional_nome",
                ],
                top=instance.chatinput.top_documentos,
                using_vectors=False,
                query_type="semantic",
                query_language="pt-br",
                query_caption="extractive",
                semantic_configuration_name="perfil_semantic",
            )

            docs = []
            i = 1

            # Coleta os resultados do iterator assíncrono em uma lista para garantir
            # que podemos ordenar explicitamente por score antes de construir os
            # objetos Document/Trecho. Dependemos de '@search.score' quando disponível.
            results = []
            async for doc in similarity_docs:
                results.append(doc)

            # Ordena por '@search.score' decrescente quando presente. Se o campo
            # não existir, assume 0. Isso garante a ordenação por score no cliente.
            try:
                results.sort(
                    key=lambda d: float(d.get("@search.score", 0)), reverse=True
                )
            except Exception:
                # Em caso de qualquer problema na conversão, preserva a ordem recebida
                # pelo serviço.
                logger.debug(
                    "Não foi possível ordenar os resultados por @search.score; mantendo ordem original"
                )

            for doc in results:
                nome = cls._safe_text(doc.get("perfil_nome"))
                cod = cls._safe_text(doc.get("recurso_seq_cod"))
                descricao = cls._safe_text(doc.get("perfil_descricao"))
                url = (
                    cls._safe_text(doc.get("perfil_url_link_concessao"))
                    .replace("\r", "")
                    .strip()
                )
                tipos = cls._safe_text(doc.get("perfil_tipo_usuario")).replace(
                    " | ", ", "
                )

                conteudo = (
                    f"{i}. {nome} ({cod}): \n"
                    f"   - Descrição: {descricao}\n"
                    f"   - Link para solicitar o serviço: {url} \n"
                    f"   - Tipos de usuários com acesso: {tipos} \n\n"
                    f"   - Scores: {doc.get('@search.score')} \n"
                )

                i += 1

                docs.append(
                    Document(
                        page_content=conteudo,
                        metadata={
                            "source": doc.get("perfil_nome"),
                            "link_sistema": doc.get("perfil_url_link_concessao"),
                            "link": doc.get("perfil_url_link_concessao"),
                            "search_score": doc.get("@search.score"),
                            "tamanho_trecho": None,
                            "arquivo_busca": "Perfis do Siga (e-TCU)",
                            "tipo_busca": TipoBuscaEnum.BM25.value,
                            "nome_indice": NomeIndiceEnum.PERFISETCU.value,
                            "top_k": instance.chatinput.top_documentos,
                        },
                    )
                )

            retorno = {
                "content": [
                    {
                        "type": "text",
                        "text": f"Encontrados {len(docs)} documentos na base de Perfis do Siga (e-TCU).",
                        "annotations": None,
                        "_meta": None,
                    }
                ],
                "structuredContent": [doc.model_dump() for doc in docs],
                "isError": False,
            }

            return retorno

        return perfis_etcu
