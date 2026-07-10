import logging

from langchain.docstore.document import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import tool

from src.domain.nome_indice_enum import NomeIndiceEnum
from src.domain.tipo_busca_enum import TipoBuscaEnum
from src.infrastructure.cognitive_search.cognitive_search import CognitiveSearch
from src.infrastructure.env import INDEX_NAME_SISTEMA_CASA
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


class AdministrativoTool:
    @classmethod
    async def get_filtro(cls, instance):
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

        chain = prompt_template | instance.llm | StrOutputParser()

        entrada = {"query": instance.chatinput.prompt_usuario}

        if instance.llm.callbacks:
            for cb in instance.llm.callbacks:
                if hasattr(cb, "set_prompt"):
                    cb.set_prompt(prompt_template.format(**entrada))
        else:
            Bcolors.print_bold_red(
                "Nenhum callback encontrado para atualização da quota."
            )

        resp = await chain.ainvoke(entrada)

        logger.info(f">>> Pergunta parafraseada: {resp}")

        return resp

    @classmethod
    def get_tool(cls, instance):
        @tool
        async def administrativo() -> list[Document]:
            """
            Serviços administrativos oferecidos internamente.
            Cada serviço é listado com seu nome, uma
            descrição detalhada, um link para o sistema onde ele pode
            ser solicitado e informações sobre quem é o público-alvo
            e um link para mais informações.
            Esta descrição abrange uma variedade de serviços e procedimentos
            relacionados à gestão de recursos humanos, finanças, saúde e
            bem-estar, tecnologia da informação, viagens, patrimônio, segurança,
            transporte, limpeza e conservação, comunicação e documentação,
            biblioteca e aprendizado, e gestão de eventos.
            Inclui tópicos como empréstimos, alterações de dados, aposentadoria,
            férias, avaliação de desempenho, gestão de estágios, remoção de
            funcionários, licenças, benefícios, aposentadoria, gestão de
            dependências, programas de saúde e bem-estar, suporte de TI, viagens,
            manutenção de imóveis, segurança, transporte, limpeza, serviços de
            biblioteca e programas de aprendizado.
            """

            pergunta_parafraseada = await cls.get_filtro(instance)

            cogs = CognitiveSearch(
                index_name=INDEX_NAME_SISTEMA_CASA,
                chunk_size=1,
                usr_roles=instance.token.siga_roles,
                login=instance.token.login,
            )

            similarity_docs = await cogs.buscar_trechos_relevantes(
                search_text=pergunta_parafraseada,
                filtro=None,
                selecao=[
                    "nome_servico",
                    "como_solicitar",
                    "publico_alvo",
                    "requisitos",
                    "categoria",
                    "link_sistema",
                    "palavras_chave",
                    "descricao_servico",
                    "codigo_servico",
                ],
                search_fields=None,
                top=instance.chatinput.top_documentos,
                using_vectors=True,
            )

            docs = []

            async for doc in similarity_docs:
                conteudo = (
                    doc["nome_servico"]
                    + ": "
                    + doc["descricao_servico"].replace("\n", "").replace("\r", "")
                    + "; como solicitar o serviço: "
                    + doc["como_solicitar"].replace("\n", "").replace("\r", "")
                    + "; link do sistema para solicitar o serviço: "
                    + doc["link_sistema"].replace("\r", "")
                    + "; público alvo do serviço: "
                    + doc["publico_alvo"].replace("\n", "").replace("\r", "")
                    + "; link com mais informações: "
                    + "https://casa.apps.tcu.gov.br/servico/"
                    + str(doc["codigo_servico"])
                )

                docs.append(
                    Document(
                        page_content=conteudo,
                        metadata={
                            "source": doc["nome_servico"],
                            "link_sistema": doc["link_sistema"],
                            "link": doc["link_sistema"],
                            "search_score": doc["@search.score"],
                            "tamanho_trecho": None,
                            "arquivo_busca": "Sistema CASA",
                            "tipo_busca": TipoBuscaEnum.ADA.value,
                            "nome_indice": NomeIndiceEnum.CASA.value,
                            "top_k": instance.chatinput.top_documentos,
                        },
                    )
                )

            retorno = {
                "content": [
                    {
                        "type": "text",
                        "text": f"Encontrados {len(docs)} documentos na base do Sistema CASA do TCU.",
                        "annotations": None,
                        "_meta": None,
                    }
                ],
                "structuredContent": [doc.model_dump() for doc in docs],
                "isError": False,
            }

            return retorno

        return administrativo
