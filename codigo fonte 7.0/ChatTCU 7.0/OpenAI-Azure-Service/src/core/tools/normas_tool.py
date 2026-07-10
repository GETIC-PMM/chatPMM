import json
import logging
from datetime import datetime

from langchain.docstore.document import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import tool

from src.domain.nome_indice_enum import NomeIndiceEnum
from src.domain.tipo_busca_enum import TipoBuscaEnum
from src.infrastructure.cognitive_search.cognitive_search import CognitiveSearch
from src.infrastructure.env import (
    FUSO_HORARIO,
    INDEX_NAME_NORMAS,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


class NormasTool:
    @classmethod
    async def get_filtro(cls, instance):
        try:
            prompt = (
                "A data e hora atual é {data_atual}, para caso precise. "
                "Responda obrigatoriamente com json sem markdown (campos: ano_inicial, "
                + "ano_final, pergunta) qual o ano descrito no prompt do usuário "
                + "(no formato numérico e caso não tenha informação responda com null) "
                + "e qual é o termo ou tópico principal da seguinte pergunta "
                + "(remover informação de ano e responda com o mínimo de palavras possíveis "
                + "para uso em uma engine de busca) citada no texto a seguir: \n{prompt}"
            )

            prompt_template = ChatPromptTemplate.from_template(prompt)

            entrada = {
                "prompt": instance.chatinput.prompt_usuario,
                "data_atual": datetime.now(FUSO_HORARIO).strftime("%d.%m.%Y %H:%M"),
            }

            chain = prompt_template | instance.llm | StrOutputParser()

            if instance.llm.callbacks:
                for cb in instance.llm.callbacks:
                    if hasattr(cb, "set_prompt"):
                        cb.set_prompt(prompt_template.format(**entrada))
            else:
                Bcolors.print_bold_red(
                    "Nenhum callback encontrado para atualização da quota."
                )

            resp = await chain.ainvoke(entrada)

            logger.info(resp)

            # converte a resposta
            resp = json.loads(
                resp.strip().replace("```json", "").replace("```", "").strip()
            )

            logger.info(resp)
        except json.JSONDecodeError as error:
            logger.error(error)
            resp = {
                "pergunta": instance.chatinput.prompt_usuario,
                "ano_inicial": None,
                "ano_final": None,
            }

        filtro = ""

        if resp["ano_inicial"]:
            filtro += f"ano_norma ge '{resp['ano_inicial']}'"

        if resp["ano_final"]:
            if filtro != "":
                filtro += " and "

            filtro += f"ano_norma le '{resp['ano_final']}'"

        # para evitar erro de busca de trechos sem pergunta ou com pergunta vazia
        if resp["pergunta"] is None or resp["pergunta"] == "":
            resp["pergunta"] = instance.chatinput.prompt_usuario

        return filtro, resp

    @classmethod
    def get_tool(cls, instance):
        @tool
        async def normas() -> list[Document]:
            """
            Normativos do Tribunal de Contas da União (TCU),
            incluindo portarias, resoluções, instruções
            normativas e decisões normativas. Esses normativos
            abordam uma ampla gama de temas, desde gestão documental
            até cooperação técnica. Também são mencionados tópicos
            gestão fiscal, estrutura organizacional, auditoria
            financeira e orçamentária, controle orçamentário, gestão de
            pessoas, ética, políticas públicas, responsabilidade fiscal
            , entre outros. Além disso, são citados processos e procedimentos
            específicos do TCU, como tomada de contas, auditoria de obras
            públicas, avaliação de programas de governo, fiscalização,
            entre outros.
            Ao usar informações de uma fonte, sempre inclui o id da fonte.
            Referencia os ids ao final do parágrafo usando colchetes,
            como [Portaria..._1][Portaria..._2].
            o nome da referencia segue conforme o metadata do Document em seu
            atributo source
            """

            filtro, resp = await cls.get_filtro(instance)

            cogs = CognitiveSearch(
                index_name=INDEX_NAME_NORMAS,
                chunk_size=1,
                usr_roles=instance.token.siga_roles,
            )

            logger.info(f">> {instance.chatinput.top_documentos} - Top k")

            similarity_docs = await cogs.buscar_trechos_relevantes(
                search_text=resp["pergunta"],
                query_type="semantic",
                query_language="pt-br",
                semantic_configuration_name="normas-semantic-config",
                query_caption="extractive",
                filtro=filtro if filtro else None,
                selecao=["id", "titulo", "trecho", "linkPesquisaIntegrada"],
                search_fields=["titulo", "trecho"],
                top=instance.chatinput.top_documentos,
                using_vectors=False,
            )

            i = 0
            docs = []

            async for doc in similarity_docs:
                id_trecho = source = (
                    doc["titulo"].replace("\n", "").replace("\r", "") + "_" + str(i + 1)
                )

                conteudo = (
                    id_trecho
                    + "; linkPesquisaIntegrada: "
                    + doc["linkPesquisaIntegrada"]
                    + "; trecho: "
                    + doc["trecho"].replace("\n", "").replace("\r", "")
                )

                # conteudo_to_replace_on_trecho = (
                #     id_trecho
                #     + "; linkPesquisaIntegrada: "
                #     + doc["linkPesquisaIntegrada"]
                #     + "; trecho: "
                # )

                docs.append(
                    Document(
                        page_content=conteudo,
                        metadata={
                            "source": source,
                            "link_sistema": doc["linkPesquisaIntegrada"],
                            "link": doc["linkPesquisaIntegrada"],
                            "search_score": doc["@search.score"],
                            "tamanho_trecho": len(doc["trecho"]),
                            "arquivo_busca": "Normativos do TCU",
                            "tipo_busca": TipoBuscaEnum.BM25.value,
                            "nome_indice": NomeIndiceEnum.NORMATIVOS.value,
                            "top_k": instance.chatinput.top_documentos,
                        },
                    )
                )

            retorno = {
                "content": [
                    {
                        "type": "text",
                        "text": f"Encontrados {len(docs)} documentos na base de Normativos do TCU.",
                        "annotations": None,
                        "_meta": None,
                    }
                ],
                "structuredContent": [doc.model_dump() for doc in docs],
                "isError": False,
            }

            return retorno

        return normas
