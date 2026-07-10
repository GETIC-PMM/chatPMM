import json
import logging
import re
from typing import List

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.tools import tool

from src.conf.env import get_configs
from src.core.llm.model_factory import ModelFactory
from src.domain.schemas import ItemSistema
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

logger = logging.getLogger(__name__)

configs = get_configs()


class AGPTool:
    @classmethod
    async def get_filtro(cls, instance):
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
            entrada = {"input": instance.chatinput.prompt_usuario}

            llm = ModelFactory.get_model(
                token=instance.token,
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
                "pergunta": instance.chatinput.prompt_usuario,
                "pagina_inicial": None,
                "pagina_final": None,
            }

        # para evitar erro de busca de trechos sem pergunta ou com pergunta vazia
        if resp["pergunta"] is None or resp["pergunta"] == "":
            resp["pergunta"] = instance.chatinput.prompt_usuario

        return resp

    @classmethod
    async def construir_filtro(cls, instance):
        resp = await cls.get_filtro(instance)
        clausulas = []

        # sempre usa-se o índice do RUDI logo não filtro por hash do arquivo
        if resp["pagina_inicial"]:
            clausulas.append(f"numero_pagina ge {resp['pagina_inicial']}")

        if resp["pagina_final"]:
            clausulas.append(f"numero_pagina le {resp['pagina_final']}")

        filtro = " and ".join(clausulas) if clausulas else None

        logger.info(filtro or "(sem filtro)")
        return filtro, resp

    @classmethod
    def __processar_documento(cls, doc, docs_sel: List[ItemSistema]) -> (str, str, str):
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

    @classmethod
    async def __carregar_documento(cls, hash: str):
        docs_sel: ItemSistema = await UploadMongo.buscar_arquivo_by_hash(hash)
        return docs_sel

    @classmethod
    def get_tool(cls, instance, indice_alvo: str):
        nome = "agp_rudi"
        descricao = """
            Ferramenta especializada em recuperação e fornecimento de informações sobre o **Roteiro de \
            Atendimento ao Público Externo do TCU**. Capaz de descrever detalhadamente os procedimentos necessários, orientar \
            sobre como obter informações nos sistemas internos do TCU e indicar contatos relevantes sobre fluxos de trabalho \
            e processos administrativos relacionados.
        """

        if indice_alvo != INDEX_NAME_AGENTE_AGP_RUDI:
            nome = "agp_conecta"
            descricao = """
                Ferramenta especializada em recuperação e fornecimento de informações sobre a Plataforma de \
                Serviços Digitais **Conecta‑TCU.** Capaz de descrever suas funcionalidades, serviços e contextos de utilização para \
                diferentes perfis de usuários; explicar como a plataforma centraliza, consolida e estrutura informações e serviços \
                integrados entre o TCU e instituições usuárias; orientar sobre acesso on-line a deliberações, processos, recursos, \
                envio de documentos e respostas a comunicações, determinações e recomendações; e esclarecer seu papel na migração de \
                modelos físicos para digitais, bem como no apoio à transparência, governança, gestão de comunicações e cumprimento de \
                prazos processuais.
            """

        # @timer(logger)
        @tool(nome, description=descricao)
        async def agp() -> dict:
            filtro, resp = await cls.construir_filtro(instance)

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
                indice_alvo,
                CHUNK_SIZE,
                azure_search_key=configs.AZURE_SEARCH_SISTEMAS_KEY.get_secret_value(),
                azure_search_url=configs.AZURE_SEARCH_SISTEMAS_URL,
                usr_roles=instance.token.siga_roles,
                login=instance.token.login,
            )

            trechos_relevantes_async = await cogs.buscar_trechos_relevantes(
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
            async for trecho in trechos_relevantes_async:
                agp_hash = trecho.get("hash")
                trechos_relevantes.append(trecho)

            docs_sel = await cls.__carregar_documento(agp_hash)

            trechos_relevantes.sort(
                key=lambda d: float(d.get("@search.score", 0)), reverse=True
            )

            for doc in trechos_relevantes:
                label, id_arquivo_mongo, trecho = cls.__processar_documento(
                    doc, [docs_sel]
                )

                docs.append(
                    Document(
                        page_content=f"{label}: {trecho}",
                        metadata={
                            "source": label,
                            "id_arquivo_mongo": docs_sel.id or id_arquivo_mongo,
                            "pagina_arquivo": doc.get("numero_pagina", 0),
                            "tamanho_trecho": doc.get("tamanho_trecho"),
                            "search_score": doc.get("@search.score"),
                            "link_sistema": doc.get("hash"),
                            "imagens_hash": doc.get("images_hash") or [],
                            "arquivo_busca": (
                                "Agp RUDI"
                                if indice_alvo == INDEX_NAME_AGENTE_AGP_RUDI
                                else "Agp Conecta"
                            ),
                        },
                    )
                )

                # trechos.append(
                #     Trecho(
                #         id_arquivo_mongo=docs_sel.id or id_arquivo_mongo,
                #         pagina_arquivo=doc.get("numero_pagina", 0),
                #         conteudo=trecho,
                #         parametro_tamanho_trecho=doc.get("tamanho_trecho"),
                #         search_score=doc.get("@search.score"),
                #         id_registro=label,
                #         link_sistema=doc.get("hash"),
                #         imagens_hash=doc.get("images_hash") or [],
                #     )
                # )

            retorno = {
                "content": [
                    {
                        "type": "text",
                        "text": f"Encontrados {len(docs)} documentos na base de {
                            'Agp RUDI'
                            if indice_alvo == INDEX_NAME_AGENTE_AGP_RUDI
                            else 'Agp Conecta'
                        }.",
                        "annotations": None,
                        "_meta": None,
                    }
                ],
                "structuredContent": [doc.model_dump() for doc in docs],
                "isError": False,
            }

            return retorno

        return agp
