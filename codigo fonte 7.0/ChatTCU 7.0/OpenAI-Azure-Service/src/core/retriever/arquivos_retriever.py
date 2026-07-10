import json
import logging
import re
import traceback
from typing import List, Optional

from langchain_core.messages.base import BaseMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

from src.conf.env import get_configs
from src.core.llm.model_factory import ModelFactory
from src.core.retriever.base_chattcu_retriever import BaseChatTCURetriever
from src.domain.mensagem import Mensagem
from src.domain.schemas import ChatGptInput, ItemSistema
from src.domain.trecho import Trecho
from src.infrastructure.azure_blob.azure_blob import AzureBlob
from src.infrastructure.cognitive_search.documentos_cs import DocumentoCS
from src.infrastructure.env import (
    CHUNK_SIZE,
    CONTAINER_NAME,
    INDEX_NAME_DOCUMENTOS,
    MODELO_PADRAO_FILTROS,
    MODELOS,
    get_modelo_padrao,
)
from src.infrastructure.mongo.upload_mongo import UploadMongo
from src.infrastructure.security_tokens import DecodedToken

configs = get_configs()
logger = logging.getLogger(__name__)


class ArquivosUploadRetriever(BaseChatTCURetriever):
    """
    Classe responsável por realizar a busca em arquivos enviados pelo usuário.
    """

    def __init__(
        self, system_message: Mensagem, chatinput: ChatGptInput, token: DecodedToken
    ):
        self.system_message = system_message
        self.chatinput = chatinput
        self.token = token

    async def __find_documentos_utilizados(
        self, chatinput: ChatGptInput, token: DecodedToken
    ):
        docs_sel: List[ItemSistema] = []

        # @TODO subistituir o for pela chamada que busca por ids
        for id_doc in chatinput.arquivos_selecionados_prontos:
            doc_db = await UploadMongo.busca_por_id(
                id_doc, token.login.lower(), removido=False
            )
            if doc_db:
                docs_sel.append(doc_db)
            else:
                raise Exception(
                    "Você não possui acesso a um dos documentos selecionados!"
                )
        return docs_sel

    async def __get_filtro(self):
        try:
            prompt = (
                "Responda OBRIGATORIAMENTE em formato json sem markdown "
                + "(campos: pagina_inicial, pagina_final "
                + "e pergunta) quais as paginas inicial e final descritas no texto "
                + "(no formato numérico e caso não tenha informação responda com null) "
                + "e qual a pergunta principal (remover informação das páginas e gerar a "
                + "pergunta com um formato util para uma engine de busca) citada no "
                + "texto a seguir: {input}"
            )

            prompt_template = PromptTemplate.from_template(prompt)

            entrada = {"input": self.chatinput.prompt_usuario}

            llm = ModelFactory.get_model(
                token=self.token,
                model=MODELOS[MODELO_PADRAO_FILTROS],
                prompt=prompt_template.format(**entrada),
                websearch=False,
                raciocinio=False,
            )

            chain = prompt_template | llm | StrOutputParser()

            a = await chain.ainvoke(entrada)

            resp = json.loads(a)
        except json.JSONDecodeError as error:
            logger.error(error)

            resp = {
                "pergunta": self.chatinput.prompt_usuario,
                "pagina_inicial": None,
                "pagina_final": None,
            }

        # para evitar erro de busca de trechos sem pergunta ou com pergunta vazia
        if resp["pergunta"] is None or resp["pergunta"] == "":
            resp["pergunta"] = self.chatinput.prompt_usuario

        log = (
            "Quantidade de arquivos selecionados: "
            + f"{len(self.chatinput.arquivos_selecionados)} ({self.chatinput.arquivos_selecionados})\n"
            "Quantidade de arquivos selecionados prontos: "
            + f"{len(self.chatinput.arquivos_selecionados_prontos)} \
                ({self.chatinput.arquivos_selecionados_prontos})"
        )

        logger.info(log)

        return resp

    async def get_trechos_relevantes(self):
        docs_sel = await self.__find_documentos_utilizados(self.chatinput, self.token)
        limite_disponivel_docs, modelo_llm = self.__obter_limite_tokens()
        total_tokens_docs = self.__calcular_tokens_documentos(docs_sel)

        doc_sem_tokens = any(
            (getattr(doc, "total_tokens", 0) or 0) == 0 for doc in docs_sel
        )
        inteiro_teor = False
        logger.info(
            f"Roteamento RAG -> Modelo: {modelo_llm} | "
            f"Disp: {limite_disponivel_docs} | Docs: {total_tokens_docs} tokens"
            f"Tokens Pendentes: {doc_sem_tokens}"
        )

        if not doc_sem_tokens and 0 < total_tokens_docs <= limite_disponivel_docs:
            logger.info(
                "Estratégia: Documentos cabem na janela. Usando Inteiro Teor do Documento."
            )
            inteiro_teor = True
            sources = await self.__processar_inteiro_teor(docs_sel)
            return sources, inteiro_teor
        logger.info(
            "Estratégia: Documentos excedem a janela ou algum doc sem inteiro teor. Usando Busca Vetorial."
        )
        sources = await self.__processar_busca_vetorial_rag(docs_sel)
        return sources, inteiro_teor

    async def __construir_filtro(self, docs_sel: List[ItemSistema]):
        resp = await self.__get_filtro()

        separator = ","
        filtro = f"search.in(hash, '{separator.join([doc.nome_blob for doc in docs_sel])}', '{separator}')"

        if resp["pagina_inicial"]:
            filtro += f" and numero_pagina ge {resp['pagina_inicial']}"

        if resp["pagina_final"]:
            filtro += f" and numero_pagina le {resp['pagina_final']}"

        logger.info(filtro)
        return filtro, resp

    def __processar_documento(
        self, doc, docs_sel: List[ItemSistema]
    ) -> (str, str, str):
        padrao_hash = r"^(.*?)-[^-]+$"
        correspondencia_hash = re.match(padrao_hash, doc["id"])
        nome_blob_cs = doc["id"]

        if correspondencia_hash:
            nome_blob_cs = correspondencia_hash.group(1)

        label = doc["pagina_arquivo"]
        id_arquivo_mongo = None

        for docsel in docs_sel:
            nome_blob_arq = re.sub("[^0-9a-zA-Z_-]", "_", f"{docsel.nome_blob}")

            if nome_blob_cs == nome_blob_arq:
                complemento = "RESUMO"
                if doc["numero_pagina"]:
                    complemento = (
                        "página "
                        + str(doc["numero_pagina"])
                        + " - número do trecho "
                        + doc["id"].split("-")[-1]
                    )

                label = f"Arquivo {docsel.nome} - {complemento}"
                id_arquivo_mongo = docsel.id
                break

        logger.info(label)
        logger.info(id_arquivo_mongo)

        if "RESUMO RESUMO RESUMO " in doc["trecho"]:
            doc["trecho"] = doc["trecho"].replace("RESUMO RESUMO RESUMO ", "")

        return label, id_arquivo_mongo, doc["trecho"]

    async def execute(self, historico: Optional[List[BaseMessage]] = None):
        return await self.get_trechos_relevantes()

    async def __processar_inteiro_teor(self, docs_sel):
        azb = AzureBlob()
        trechos = []
        results = []

        for doc in docs_sel:
            is_dict = isinstance(doc, dict)
            nome_original = doc.get("nome") if is_dict else doc.nome
            nome_blob = doc.get("nome_blob") if is_dict else doc.nome_blob
            id_mongo = str(doc.get("_id")) if is_dict else str(getattr(doc, "id", ""))

            if not nome_blob:
                continue

            hash_base = nome_blob.rsplit(".", 1)[0]
            nome_blob_txt = f"{hash_base}-conteudoextraido.txt"

            try:
                conteudo_bytes = await azb.download_blob(CONTAINER_NAME, nome_blob_txt)

                conteudo_texto = (
                    conteudo_bytes.decode("utf-8")
                    if isinstance(conteudo_bytes, bytes)
                    else conteudo_bytes
                )

                bloco_documento = f"# {nome_original}\n\n{conteudo_texto}"
                results.append(bloco_documento)

                label = f"Inteiro Teor: {nome_original}"

                trechos.append(
                    Trecho(
                        id_arquivo_mongo=id_mongo,
                        pagina_arquivo=1,
                        conteudo=nome_original,
                        parametro_tamanho_trecho=len(conteudo_texto),
                        search_score=1.0,
                        id_registro=label,
                        link_sistema=None,
                    )
                )
            except Exception as e:
                logger.error(f"Falha ao baixar inteiro teor para {nome_blob_txt}: {e}")
                traceback.print_exc()

        separador = "\n\n-------------------\n\n"
        content = separador.join(results)

        return {"content": content, "trechos": trechos}

    async def __processar_busca_vetorial_rag(self, docs_sel):
        filtro, resp = await self.__construir_filtro(docs_sel)
        select = ["pagina_arquivo", "numero_pagina", "tamanho_trecho", "trecho", "id"]

        cogs = DocumentoCS(
            INDEX_NAME_DOCUMENTOS,
            CHUNK_SIZE,
            azure_search_key=configs.AZURE_SEARCH_DOCS_KEY.get_secret_value(),
            azure_search_url=configs.AZURE_SEARCH_DOCS_URL,
            usr_roles=self.token.siga_roles,
            login=self.token.login,
        )
        res = await cogs.buscar_trechos_relevantes(
            search_text=resp["pergunta"],
            filtro=filtro,
            selecao=select,
            top=self.chatinput.top_documentos,
            search_fields=None,
            using_vectors=True,
        )

        trechos = []
        results = []

        async for doc in res:
            label, id_arquivo_mongo, trecho = self.__processar_documento(doc, docs_sel)
            results.append(f"{label}: {trecho}")

            trechos.append(
                Trecho(
                    id_arquivo_mongo=id_arquivo_mongo,
                    pagina_arquivo=doc["numero_pagina"],
                    conteudo=trecho,
                    parametro_tamanho_trecho=doc["tamanho_trecho"],
                    search_score=doc["@search.score"],
                    id_registro=label,
                    link_sistema=None,
                )
            )

        content = "\n\n".join(results)
        return {"content": content, "trechos": trechos}

    def __obter_limite_tokens(self) -> tuple[int, str]:
        """Recupera o modelo, calcula e retorna o limite de tokens disponível e o nome do modelo."""
        modelo_llm = getattr(
            self.chatinput, "parametro_modelo_llm", None
        ) or get_modelo_padrao(self.token)
        self.modelo = MODELOS[modelo_llm]

        if isinstance(self.modelo, dict):
            max_tokens_modelo = self.modelo.get("max_tokens", 0)
        else:
            max_tokens_modelo = getattr(self.modelo, "max_tokens", 0)

        max_tokens_modelo = max_tokens_modelo or 0
        TOKENS_RESERVADOS_SISTEMA = int(max_tokens_modelo * 0.10)

        limite_disponivel = max(0, max_tokens_modelo - TOKENS_RESERVADOS_SISTEMA)
        return limite_disponivel, modelo_llm

    def __calcular_tokens_documentos(self, docs_sel) -> int:
        """Soma o total de tokens dos documentos selecionados."""
        return sum(getattr(doc, "total_tokens", 0) or 0 for doc in docs_sel)
