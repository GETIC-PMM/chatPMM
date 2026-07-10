import json
import logging
from datetime import datetime

from langchain.docstore.document import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import tool

from src.domain.llm.util.util import get_ministros_as_string
from src.domain.nome_indice_enum import NomeIndiceEnum
from src.domain.tipo_busca_enum import TipoBuscaEnum
from src.infrastructure.cognitive_search.cognitive_search import CognitiveSearch
from src.infrastructure.env import CHUNK_SIZE, FUSO_HORARIO, INDEX_NAME_JURISPRUDENCIA

logger = logging.getLogger(__name__)


class JurisprudenciaSelecionadaTool:
    @classmethod
    async def get_filtro(cls, instance):
        # Implementar o filtro específico para Jurisprudência Selecionada
        try:
            prompt = (
                "A data e hora atual é {data_atual}, para caso precise. "
                "Responda obrigatoriamente com json sem markdown (campos: ano_inicial, "
                + "ano_final, autor e pergunta) quais os anos inicial e final "
                + "descritos no prompt do usuário "
                + "(no formato numérico e caso não tenha informação responda com null), "
                + "qual o nome do autor (ministro relator ou revisor) da jurisprudência "
                + "(os autores devem ser APENAS dessa lista: "
                + get_ministros_as_string()
                + ". Se não puder escolher, retorne nulo) "
                + "e qual é o termo ou tópico principal da seguinte pergunta (remover "
                + "informação de ano e do autor e responda com o mínimo de palavras possíveis "
                + "para uso em uma engine de busca) "
                + "citada no texto a seguir: \n{prompt}"
            )

            prompt_template = ChatPromptTemplate.from_template(prompt)

            chain = prompt_template | instance.llm | StrOutputParser()

            entrada = {
                "prompt": instance.chatinput.prompt_usuario,
                "data_atual": datetime.now(FUSO_HORARIO).strftime("%d.%m.%Y %H:%M"),
            }

            if instance.llm.callbacks:
                for cb in instance.llm.callbacks:
                    if hasattr(cb, "set_prompt"):
                        cb.set_prompt(prompt_template.format(**entrada))

            resposta = await chain.ainvoke(entrada)

            logger.info(resposta)

            resposta = json.loads(
                resposta.strip().replace("```json", "").replace("```", "").strip()
            )

            logger.info(resposta)
        except json.JSONDecodeError as error:
            logger.error(error)

            resposta = {
                "pergunta": instance.chatinput.prompt,
                "ano_inicial": None,
                "ano_final": None,
                "autor": None,
            }

        filtro = ""

        if resposta["ano_inicial"]:
            filtro += f"anoacordao ge '{resposta['ano_inicial']}'"

        if resposta["ano_final"]:
            if filtro != "":
                filtro += " and "

            filtro += f"anoacordao le '{resposta['ano_final']}'"
        if resposta["autor"]:
            if filtro != "":
                filtro += " and "

            filtro += f"autortese eq '{resposta['autor']}'"

        # para evitar erro de busca de trechos sem pergunta ou com pergunta vazia
        if resposta["pergunta"] is None or resposta["pergunta"] == "":
            resposta["pergunta"] = instance.chatinput.prompt

        return filtro, resposta

    @classmethod
    def get_tool(cls, instance):
        @tool
        async def jurisprudencia_selecionada() -> list[Document]:
            """
            Jurisprudência do Tribunal de Contas da União (TCU).
            Ao usar informações de uma fonte, sempre inclui o id da fonte.
            Referencia os ids ao final do parágrafo usando colchetes,
            como [Acórdão..._1][Acórdão..._2].
            A jurisprudência do TCU abrange temas como Direito Processual,
            julgamento de contas, licitação, pessoal, finanças públicas,
            gestão administrativa, contratos administrativos e desestatização.
            Inclui princípios como ampla defesa e independência das instâncias,
            processos como cobrança executiva e tomada de contas especial,
            e conceitos como prazo, citação e recurso.
            Também trata de questões específicas como aposentadoria,
            licitação internacional, concurso público, renúncia de receita,
            operação de crédito, terceirização, nepotismo, e controle interno.
            Além disso, aborda entidades como Sistema S, empresas estatais,
            organizações sociais e internacionais, e conselhos de
            fiscalização profissional.
            """

            filtro, resp = await cls.get_filtro(instance)

            cogs = CognitiveSearch(
                index_name=INDEX_NAME_JURISPRUDENCIA,
                chunk_size=1,
                usr_roles=instance.token.siga_roles,
            )

            similarity_docs = await cogs.buscar_trechos_relevantes(
                search_text=resp["pergunta"],
                filtro=filtro,
                selecao=[
                    "id",
                    "trecho",
                    "enunciado",
                    "id_jurisprudencia",
                    "numacordao",
                    "anoacordao",
                    "colegiado",
                    "linkPesquisaIntegrada",
                    "funcaoautortese",
                    "autortese",
                ],
                search_fields=["trecho"],
                top=instance.chatinput.top_documentos,
                using_vectors=False,
            )

            i = 0
            docs = []

            async for doc in similarity_docs:
                id_trecho = (
                    "Acórdão "
                    + doc["numacordao"]
                    + "/"
                    + doc["anoacordao"]
                    + "-"
                    + doc["colegiado"]
                    + " - "
                    + str(doc["funcaoautortese"]).title()
                    + "(a) Ministro(a) "
                    + str(doc["autortese"]).title()
                    + "_"
                    + str(i + 1)
                )
                conteudo = (
                    id_trecho + ": " + doc["trecho"].replace("\n", "").replace("\r", "")
                )

                docs.append(
                    Document(
                        page_content=conteudo,
                        metadata={
                            "source": id_trecho,
                            "link_sistema": "",
                            "link": "",
                            "search_score": doc["@search.score"],
                            "tamanho_trecho": CHUNK_SIZE,
                            "arquivo_busca": "Jurisprudência Selecionada",
                            "tipo_busca": TipoBuscaEnum.BM25.value,
                            "nome_indice": NomeIndiceEnum.JURIS.value,
                            "top_k": instance.chatinput.top_documentos,
                        },
                    )
                )

            retorno = {
                "content": [
                    {
                        "type": "text",
                        "text": f"Encontrados {len(docs)} documentos na base de Jurisprudência Selecionada do TCU.",
                        "annotations": None,
                        "_meta": None,
                    }
                ],
                "structuredContent": [doc.model_dump() for doc in docs],
                "isError": False,
            }

            return retorno

        return jurisprudencia_selecionada
