import logging
import time
from typing import Any, List, Optional

from langchain import schema
from langchain.callbacks.manager import (
    AsyncCallbackManagerForRetrieverRun,
    CallbackManagerForRetrieverRun,
)
from langchain.docstore.document import Document
from langchain.schema.retriever import BaseRetriever
from langchain_core.messages.base import BaseMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from src.core.retriever.base_chattcu_retriever import BaseChatTCURetriever
from src.domain.mensagem import Mensagem
from src.domain.nome_indice_enum import NomeIndiceEnum
from src.domain.tipo_busca_enum import TipoBuscaEnum
from src.domain.trecho import Trecho
from src.infrastructure.cognitive_search.econtrole_cs import EControleCS
from src.infrastructure.env import INDEX_NAME_E_CONTROLE
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


class EControleRetriever(BaseRetriever, BaseChatTCURetriever):
    system_message: Mensagem
    usr_roles: Any
    login: str
    llm: Any
    prompt_usuario: str
    acao_controle: str
    top_k: Optional[int] = None
    """Number of results to retrieve. Set to None to retrieve all results."""

    class Config:
        arbitrary_types_allowed = True

    def _get_relevant_documents(
        self, query: str, *, run_manager: CallbackManagerForRetrieverRun
    ) -> List[Document]:
        pass

    async def _aget_relevant_documents(
        self, query: str, *, run_manager: AsyncCallbackManagerForRetrieverRun
    ) -> List[schema.Document]:
        self.prompt_usuario = query
        return await self.get_trechos_relevantes()

    async def _get_pergunta_parafraseada(self, query):
        prompt = """Otimize o texto extraindo qual é o termo ou tópico principal \
            do texto que será indicado abaixo e responda com o mínimo de palavras possíveis \
            para uso em uma engine de busca.

            Observação 1: Não adicione mais conteúdo;
            Observação 2: As palavras tidas como entidades: TCU, Tribunal e Tribunal de Contas da União devem ser omitidas, \
                          na reformulação do texto uma vez que todo conteúdo disponível se refere a estas;
            Observação 3: Remova artigos e termos comuns como "o que", "qual", "quando", e stopwords como "o", "a", "os", "as". \
                          deixe apenas palavras-chave relevantes para uma busca textual precisa.
            Segue o texto para reformulação:\n{query}"""

        prompt_template = ChatPromptTemplate.from_template(prompt)

        chain = prompt_template | self.llm | StrOutputParser()

        entrada = {"query": query}

        if self.llm.callbacks:
            for cb in self.llm.callbacks:
                if hasattr(cb, "set_prompt"):
                    cb.set_prompt(prompt_template.format(**entrada))
        else:
            Bcolors.print_bold_red(
                "Nenhum callback encontrado para atualização da quota."
            )

        resp = await chain.ainvoke(entrada)

        logger.info(f">>> Pergunta parafraseada: {resp}")
        return resp

    async def get_trechos_relevantes(self):
        """
        Recupera trechos relevantes da base de conhecimento E-Controle.

        Returns:
            List[Document]: Lista de documentos recuperados

        Raises:
            ValueError: Se acao_controle estiver vazio
        """
        if not self.acao_controle:
            raise ValueError(
                "acao_controle não pode estar vazio. "
                "Informe um ID válido da ação de controle."
            )

        inicio = time.time()
        self.system_message.arquivos_busca = "E-Controle"

        logger.info(
            f"Iniciando busca híbrida com acao_controle={self.acao_controle}, "
            f"top_k={self.top_k}, query={self.prompt_usuario[:50]}..."
        )

        cogs = EControleCS(
            index_name=INDEX_NAME_E_CONTROLE,
            chunk_size=1,
            usr_roles=self.usr_roles,
            login=self.login,
        )

        pergunta_parafraseada = await self._get_pergunta_parafraseada(
            self.prompt_usuario
        )

        filtro = f"acao_controle eq '{self.acao_controle}'"
        logger.info(f"Filtro aplicado: {filtro}")

        similarity_docs = await cogs.buscar_trechos_relevantes(
            search_text=pergunta_parafraseada,
            filtro=filtro,
            selecao=[
                "id",
                "acao_controle",
                "file_name",
                "conteudo",
                "resumo",
                "codigo_arquivo_eletronico_catalogado",
            ],
            search_fields=None,
            top=self.top_k or 5,
            using_vectors=True,
            query_type="semantic",
            semantic_configuration_name="cfg-semantica-e-controle-embedding",
        )

        docs = []
        trechos = []

        async for doc in similarity_docs:
            acao = doc.get("acao_controle", "")
            nome_arquivo = doc.get("file_name", "")
            codigo_ged = doc.get("codigo_arquivo_eletronico_catalogado")
            conteudo_base = (doc.get("conteudo") or "").strip()
            resumo = (doc.get("resumo") or "").strip()

            texto_contexto = conteudo_base or resumo

            conteudo_limpo = (
                texto_contexto.replace(chr(10), " ").replace(chr(13), " ").strip()
            )

            conteudo = (
                "[CABECALHO_ECONTROLE]\n"
                f"codigo_ged={codigo_ged or ''}\n"
                f"file_name={nome_arquivo or ''}\n"
                f"acao_controle={acao or ''}\n"
                "[/CABECALHO_ECONTROLE]\n\n"
                f"Conteúdo: {conteudo_limpo}"
            )

            docs.append(
                Document(
                    page_content=conteudo,
                    metadata={
                        "source": nome_arquivo,
                        "id": doc.get("id"),
                        "acao_controle": acao,
                        "resumo": resumo,
                        "reranker_score": doc.get("@search.rerankerScore"),
                    },
                )
            )

            trechos.append(
                Trecho(
                    conteudo=conteudo,
                    search_score=doc.get("@search.score"),
                    file_name=nome_arquivo,
                    codigo_ged=codigo_ged,
                    pagina_arquivo=None,
                    parametro_tamanho_trecho=None,
                    id_registro=doc.get("id"),
                    link_sistema=doc.get("blob", ""),
                )
            )

        self.system_message.trechos = trechos
        self.system_message.parametro_tipo_busca = TipoBuscaEnum.ADA
        self.system_message.parametro_nome_indice_busca = NomeIndiceEnum.E_CONTROLE
        self.system_message.parametro_quantidade_trechos_relevantes_busca = self.top_k

        await self.set_data_atualizacao_base_conhecimento(
            "E-CONTROLE", self.system_message
        )

        fim = time.time()
        logger.info(
            f"## Busca híbrida concluída - Tempo: {(fim - inicio):.2f}s - "
            f"Documentos encontrados: {len(docs)}"
        )

        return docs

    async def execute(self, historico: Optional[List[BaseMessage]] = None):
        return await self.get_trechos_relevantes()
