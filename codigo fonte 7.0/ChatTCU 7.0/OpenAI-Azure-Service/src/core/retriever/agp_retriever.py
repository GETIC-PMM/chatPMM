import json
import logging
import re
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
from langchain_core.prompts import PromptTemplate

from src.conf.env import get_configs
from src.core.llm.model_factory import ModelFactory
from src.core.retriever.base_chattcu_retriever import BaseChatTCURetriever
from src.domain.enum.type_tools_enum import TypeToolsEnum
from src.domain.mensagem import Mensagem
from src.domain.nome_indice_enum import NomeIndiceEnum
from src.domain.schemas import ItemSistema
from src.domain.tipo_busca_enum import TipoBuscaEnum
from src.domain.trecho import Trecho
from src.infrastructure.cognitive_search.assistente_gestao_processos_cs import (
    AssistenteGestaoProcessosCS,
)
from src.infrastructure.env import (
    CHUNK_SIZE,
    INDEX_NAME_AGENTE_AGP_RUDI,
    MODELO_PADRAO_FILTROS,
    MODELOS,
)
from src.infrastructure.mongo.upload_mongo import UploadMongo
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedToken

configs = get_configs()
logger = logging.getLogger(__name__)


class AgpRetriever(BaseRetriever, BaseChatTCURetriever):
    """
    Classe responsável por realizar a busca no índice do AI Search AGP_RUDI e AGP_CONECTA.
    """

    system_message: Mensagem
    usr_roles: Any
    llm: Any
    prompt_usuario: str
    top_k: Optional[int] = None
    token: DecodedToken
    indice_alvo: str

    class Config:
        arbitrary_types_allowed = True

    def set_system_message(self, system_message: Mensagem):
        self.system_message = system_message

    def set_usr_roles(self, usr_roles=[]):
        self.usr_roles = usr_roles

    def set_prompt_usuario(self, prompt_usuario: str):
        self.prompt_usuario = prompt_usuario

    def set_llm(self, llm):
        self.llm = llm

    def _get_relevant_documents(
        self, query: str, *, run_manager: CallbackManagerForRetrieverRun
    ) -> List[Document]:
        pass

    async def __get_filtro(self):
        try:
            prompt = (
                "Responda OBRIGATORIAMENTE em formato json sem markdown "
                + "(campos: pagina_inicial, pagina_final "
                + "e pergunta) quais as paginas inicial e final descritas no texto "
                + "(no formato numérico e caso não tenha informação responda com null) "
                + "e qual a pergunta principal (importante não traduza ou corrija pergunta do usuário "
                + "somente a transceva a entrada no campo pertinente)\n"
                + "segue o texto: {input}"
            )

            prompt_template = PromptTemplate.from_template(prompt)
            entrada = {"input": self.prompt_usuario}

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
                "pergunta": self.prompt_usuario,
                "pagina_inicial": None,
                "pagina_final": None,
            }

        # para evitar erro de busca de trechos sem pergunta ou com pergunta vazia
        if resp["pergunta"] is None or resp["pergunta"] == "":
            resp["pergunta"] = self.prompt_usuario

        Bcolors.print_bold_pink(f"\n\n\nFiltro AGP: {resp['pergunta']}\n\n\n")

        return resp

    async def _aget_relevant_documents(
        self, query: str, *, run_manager: AsyncCallbackManagerForRetrieverRun
    ) -> List[schema.Document]:
        self.prompt_usuario = query
        return await self.get_trechos_relevantes()

    async def __carregar_documento(self, hash: str):
        docs_sel: ItemSistema = await UploadMongo.buscar_arquivo_by_hash(hash)
        return docs_sel

    async def get_trechos_relevantes(self):
        filtro, resp = await self.__construir_filtro()
        select = [
            "images_hash",
            "pagina_arquivo",
            "numero_pagina",
            "tamanho_trecho",
            "trecho",
            "id",
            "hash",
        ]

        cogs = AssistenteGestaoProcessosCS(
            self.indice_alvo,
            CHUNK_SIZE,
            azure_search_key=configs.AZURE_SEARCH_SISTEMAS_KEY.get_secret_value(),
            azure_search_url=configs.AZURE_SEARCH_SISTEMAS_URL,
            usr_roles=self.token.siga_roles,
            login=self.token.login,
        )

        # resultados_async = await cogs.buscar_trechos_relevantes(
        #     search_text=resp["pergunta"],
        #     filtro=filtro,
        #     selecao=select,
        #     top=15,
        #     using_vectors=True,
        #     query_type="semantic",
        #     query_answer="extractive",
        #     query_answer_count=3,
        #     query_language="en-US",
        #     query_answer_threshold=0.9,
        #     semantic_configuration_name="cfg_semantica_trecho",
        #     #order_by=["@search.rerankerScore desc"],
        # )

        resultados_async = await cogs.buscar_trechos_relevantes(
            search_text=resp["pergunta"],
            filtro=filtro,
            selecao=select,
            # travado pq se diminuir perde muita acurácia se aumentar tbm
            top=15,
            using_vectors=True,
        )

        docs = []
        trechos = []

        agp_hash = None

        trechos_relevantes = []
        async for doc in resultados_async:
            agp_hash = doc.get("hash")
            trechos_relevantes.append(doc)

        docs_sel = await self.__carregar_documento(agp_hash)

        trechos_relevantes.sort(
            key=lambda d: float(d.get("@search.score", 0)), reverse=True
        )

        for doc in trechos_relevantes:
            label, id_arquivo_mongo, trecho = self.__processar_documento(
                doc, [docs_sel]
            )

            docs.append(
                Document(
                    page_content=f"{label}: {trecho}",
                    metadata={"source": label},
                )
            )

            # remover do conteudo trecho tudo que estiver entre as tags <imagem_interpretada> e </imagem_interpretada>
            # pois é utilizado somente para criar insight para seção e não exibir para o usuário
            # trecho = re.sub(
            #     r"<imagem_interpretada>.*?</imagem_interpretada>",
            #     "",
            #     trecho,
            #     flags=re.DOTALL,
            # )
            trechos.append(
                Trecho(
                    id_arquivo_mongo=docs_sel.id or id_arquivo_mongo,
                    pagina_arquivo=doc.get("numero_pagina", 0),
                    conteudo=trecho,
                    parametro_tamanho_trecho=doc.get("tamanho_trecho"),
                    search_score=doc.get("@search.score"),
                    id_registro=label,
                    link_sistema=doc.get("hash"),
                    imagens_hash=doc.get("images_hash") or [],
                )
            )

            self.system_message.arquivos_busca = (
                "Agp RUDI"
                if self.indice_alvo == INDEX_NAME_AGENTE_AGP_RUDI
                else "Agp Conecta"
            )
        self.system_message.trechos = trechos
        self.system_message.parametro_tipo_busca = TipoBuscaEnum.SEMANTIC
        self.system_message.parametro_nome_indice_busca = (
            NomeIndiceEnum.AGP_RUDI
            if self.indice_alvo == INDEX_NAME_AGENTE_AGP_RUDI
            else NomeIndiceEnum.AGP_CONECTA
        )
        self.system_message.parametro_quantidade_trechos_relevantes_busca = self.top_k

        await self.set_data_atualizacao_base_conhecimento(
            (
                TypeToolsEnum.AGP_RUDI.value.modelo
                if self.indice_alvo == INDEX_NAME_AGENTE_AGP_RUDI
                else TypeToolsEnum.AGP_CONECTA.value.modelo
            ),
            self.system_message,
        )

        return docs

    async def __construir_filtro(self):
        resp = await self.__get_filtro()
        clausulas = []

        # sempre usa-se o índice do RUDI logo não filtro por hash do arquivo
        if resp["pagina_inicial"]:
            clausulas.append(f"numero_pagina ge {resp['pagina_inicial']}")

        if resp["pagina_final"]:
            clausulas.append(f"numero_pagina le {resp['pagina_final']}")

        filtro = " and ".join(clausulas) if clausulas else None

        logger.info(filtro or "(sem filtro)")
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

        if "RESUMO RESUMO RESUMO " in doc["trecho"]:
            doc["trecho"] = doc["trecho"].replace("RESUMO RESUMO RESUMO ", "")

        return label, id_arquivo_mongo, doc["trecho"]

    async def execute(self, historico: Optional[List[BaseMessage]] = None):
        return await self.get_trechos_relevantes()
