import asyncio
import logging
import os
import re
import time
import traceback
import uuid
from tempfile import SpooledTemporaryFile
from typing import BinaryIO

from azure.search.documents.indexes.models import *
from langchain.docstore.document import Document
from langchain_core.messages import HumanMessage, SystemMessage
from tqdm import tqdm

from src.core.llm.model_factory import ModelFactory
from src.decorator.timer import timer
from src.domain.schemas import GabiResponse
from src.infrastructure.cognitive_search.cognitive_search import CognitiveSearch
from src.infrastructure.cognitive_search.local_file_processor import (
    LocalFileProcessorAgenteAGP,
)
from src.infrastructure.env import (
    INDEX_NAME_AGENTE_AGP_CONECTA,
    MODELO_EXTRATOR_DOCUMENTOS,
    MODELOS,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import LLMHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedToken
from src.util.pdf_extrator_pagina.prompts.prompts_templates_extracao import (
    PROMPT_PAGINACAO_SPLITTER_CONECTA_TCU,
    PROMPT_PAGINACAO_SPLITTER_RUDI,
)

logger = logging.getLogger(__name__)

CHUNK_SIZE_STANDART_FOR_AGP = 4000

# regex para capturar blocos completos de imagem interpretada (com ou sem conteúdo interpretado)
_REGEX_BLOCO_IMAGEM_INTERPRETADA = re.compile(
    r"<imagem_interpretada>.*?<hashid_imagem>.*?</hashid_imagem>\s*</imagem_interpretada>",
    re.DOTALL,
)

# regex para capturar somente o placeholder na saída do LLM
_REGEX_PLACEHOLDER_IMG = re.compile(r"<img_easy_id>(\d+)</img_easy_id>")


class AssistenteGestaoProcessosCS(CognitiveSearch):
    """Classe especializada em Cognitive Search para o Agente AGP. (Assisstente de Gestão de Processos)
    utiliza do conceito de Agent Based Chunking com Multi-Modal-Chunking
    """

    async def __text_spliter(self, pages, token=None):
        """Método que usa o LLM para reprocessar as páginas e extrair trechos para indexação.
        esse spliter é customizado.
        """
        if pages is None:
            return []
        inicio = time.time()

        # mapa que liga o placeholder fácil para o LLM (<img_easy_id>) com o mapa de controle
        # para posterior restauração do conteúdo original no trecho final, pois o hashid é complexo para o LLM lidar.
        # [ "<img_easy_id>xxx</img_easy_id>": "<imagem_interpretada>...</imagem_interpretada>", ...]
        mapa_restauracao: dict[str, str] = {}

        # GEMINI 2.5 FLASH
        llm = ModelFactory.get_model(
            token=token,
            model=MODELOS[MODELO_EXTRATOR_DOCUMENTOS],
            stream=False,
            max_tokens_out=MODELOS[MODELO_EXTRATOR_DOCUMENTOS]["max_tokens_out"],
            max_reasoning_tokens=0,
            raciocinio=False,
            websearch=False,
        )

        controle_hash_ids_antes = []
        for pagina_antes_split in pages:
            hashids = re.findall(
                r"<hashid_imagem>(.*?)</hashid_imagem>", pagina_antes_split.page_content
            )
            for hashid in hashids:
                controle_hash_ids_antes.append(hashid)

        # submeter ao LLM o texto completo caso caiba na janela de contexto
        # pega o resulado do LLM com a marcação de fim de título e fazer o split em cima disso
        insumo_parcial_paginas = ""
        resultado_total_llm = ""
        pages_new = []
        for num_pag, page in enumerate(pages):
            insumo_parcial_paginas += page.page_content + " \n "

            if (num_pag + 1) % 4 == 0 or num_pag == len(pages) - 1:
                if self.index_name == INDEX_NAME_AGENTE_AGP_CONECTA:
                    prompt_system = PROMPT_PAGINACAO_SPLITTER_CONECTA_TCU
                else:
                    prompt_system = PROMPT_PAGINACAO_SPLITTER_RUDI

                # substituir imagens por placeholders (<img_easy_id>) antes de enviar ao LLM
                insumo_com_placeholders = self._substituir_imagens_por_placeholders(
                    insumo_parcial_paginas, mapa_restauracao
                )
                mensagens = [
                    SystemMessage(prompt_system),
                    HumanMessage(content=insumo_com_placeholders),
                ]
                resposta = await llm.ainvoke(input=mensagens)

                texto_retornado_llm, _, _ = LLMHandler._parse_chunk_content(
                    resposta.content
                )
                resultado_total_llm += texto_retornado_llm

                # zera os insumos para o próximo lote
                insumo_parcial_paginas = ""
                doc = Document(
                    page_content=texto_retornado_llm.strip(),
                    metadata={**page.metadata, "processing": "llm_agp"},
                )
                pages_new.append(doc)

        # somente para teste de indexação
        self.gravar_relatorio_texto_agentbased_chunk(resultado_total_llm)

        conteudo_total_paginas = ""
        for page in pages_new:
            conteudo_total_paginas += page.page_content

        # reconstruir os easy_id_imagem_llm -> <hashid_imagem>...</hashid_imagem> para não perder a referência das imagens
        conteudo_total_paginas = self._restaurar_imagens_de_placeholders(
            conteudo_total_paginas, mapa_restauracao
        )
        secoes = conteudo_total_paginas.split("|=====================================|")

        controle_hash_ids_depois = []
        trechos_finais_para_indexacao = []
        for i, secao in enumerate(secoes):
            # heurística para inferir o conteúdo do trecho da seção nas páginas originais
            metadados_pagina_secao_inferida = self.inferir_metadata_da_secao(
                pages, secao
            )
            doc = Document(
                page_content=secao.strip(),
                metadata={
                    **metadados_pagina_secao_inferida,
                    "processing": "llm_agp",
                },
            )

            hashids = re.findall(r"<hashid_imagem>(.*?)</hashid_imagem>", secao)
            for hashid in hashids:
                controle_hash_ids_depois.append(hashid)

            # resplita dentro da próprio seção inferida pretéritamente pelo llm
            trechos_secao = self.re_split_secao_tratando_tag_imagens(doc)

            # adiciona os respectivos metadados de página (número pag, imagens hash etc...), para cada trecho da secao da vez.
            for conteudo_trecho in trechos_secao:
                if conteudo_trecho and len(conteudo_trecho.strip()) > 0:
                    conteudo_trecho = conteudo_trecho.replace(
                        "<imagem_interpretada>[Imagem ignorada por heurística]</imagem_interpretada>",
                        "",
                    )
                    novo_doc = Document(
                        page_content=conteudo_trecho, metadata=doc.metadata
                    )
                    trechos_finais_para_indexacao.append(novo_doc)

        self.gravar_relatorio_text_resplit_secoes(trechos_finais_para_indexacao)

        Bcolors.print_bold_pink("hashids possíveis conflitos:")
        for hashid in controle_hash_ids_antes:
            if hashid not in controle_hash_ids_depois:
                Bcolors.print_bold_pink(f"hashid imagem desaparecida: {hashid}")

        fim = time.time()
        logger.info(
            f"Tempo total gasto quebrando as páginas em 'trechos' para indexação: {(fim - inicio)}"
        )
        logger.info(
            f"Trecho finais para indexação: {len(trechos_finais_para_indexacao)} trechos."
        )
        return trechos_finais_para_indexacao

    def _substituir_imagens_por_placeholders(
        self, texto: str, mapa_restauracao: dict[str, str]
    ) -> tuple[str, dict[str, str]]:
        """Substitui cada bloco <imagem_interpretada>...</imagem_interpretada>
        por um placeholder curto e legível (<<IMG_N>>), retornando o texto
        modificado e um dicionário de restauração placeholder → conteúdo original.

        Isso evita que o LLM corrompa os hashes SHA-256 durante o semantic chunking.

        Obs.: não é courroutine-safe, se for usar em contexto assíncrono, garantir que o acesso ao mapa_restauracao
        seja protegido por locks ou use uma estrutura de dados thread-safe.
        """
        contador = len(mapa_restauracao)

        def _gerar_placeholder(match: re.Match) -> str:
            nonlocal contador
            contador += 1
            placeholder = f"<img_easy_id>{contador}</img_easy_id>"
            mapa_restauracao[placeholder] = str(match.group(0))
            return placeholder

        texto_com_placeholders = _REGEX_BLOCO_IMAGEM_INTERPRETADA.sub(
            _gerar_placeholder, texto
        )
        return texto_com_placeholders

    def _restaurar_imagens_de_placeholders(
        self, texto: str, mapa_restauracao: dict[str, str]
    ) -> str:
        """Substitui de volta cada <img_easy_id>XXX</img_easy_id> pelo bloco original completo de
        <imagem_interpretada>...</imagem_interpretada>.
        """

        def _restaurar(match: re.Match) -> str:
            placeholder = match.group(0)
            if placeholder and len(placeholder.strip()) > 0:
                placeholder = placeholder.replace(" ", "")
                return mapa_restauracao.get(
                    placeholder, "[Imagem original não encontrada]"
                )

        texto_restaurado = _REGEX_PLACEHOLDER_IMG.sub(_restaurar, texto)
        return texto_restaurado

    def inferir_metadata_da_secao(self, pages, secao):
        """Aplica uma heurística para inferir os metadados da página original a partir do conteúdo da seção retornada
        pelo LLM, buscando o trecho inicial da seção nas páginas originais e pegando os metadados da página onde encontrar
        esse trecho."""

        inicio_secao_nomalizado = self.normalizar_texto_para_busca(secao[:90])
        for page in pages:
            pagina_conteudo_normalizado = self.normalizar_texto_para_busca(
                page.page_content
            )
            # em caso de erro fica sendo o metnadado da última página
            metadados_pagina_secao_inferida = page.metadata

            if inicio_secao_nomalizado in pagina_conteudo_normalizado:
                metadados_pagina_secao_inferida = page.metadata
                # pega somente os hashid's das imagens da Seção e adiciona em lista no "images_hash"
                # essa imagens hash já subiram para o blobstorage no LocalFileProcessorAgenteAGP.process_page
                metadados_pagina_secao_inferida["images_hash"] = re.findall(
                    r"<hashid_imagem>(.*?)</hashid_imagem>", secao
                )
                break
        return metadados_pagina_secao_inferida

    def gravar_relatorio_text_resplit_secoes(self, trechos_finais_para_indexacao):
        txt_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            f"relatorio-trechos-resplitados-{self.index_name}.txt",
        )

        # relatório de verificação de trehos finais.
        with open(txt_path, "w", encoding="utf-8") as f:
            content = ""
            for doc in trechos_finais_para_indexacao:
                content += f"--- INÍCIO TRECHO (tamanho: {len(doc.page_content)} caracteres) ---\n"
                content += f"--- METADADOS: {doc.metadata} ---\n"
                content += doc.page_content + "\n"
                content += "--- FIM TRECHO ---\n"
            f.write(content)

    def gravar_relatorio_texto_agentbased_chunk(self, resultado_total_llm):
        txt_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            f"relatorio-retorno-{self.index_name}.txt",
        )
        with open(txt_path, "w", encoding="utf-8") as f:
            content = (
                "\n".join(resultado_total_llm)
                if isinstance(resultado_total_llm, list)
                else str(resultado_total_llm)
            )
            f.write(content)

    def re_split_secao_tratando_tag_imagens(
        self, doc: Document, tamanho_trecho: int = CHUNK_SIZE_STANDART_FOR_AGP
    ) -> list[str]:
        """
        Método que pegar o doc e resplita a secao em pedaços menores de CHUNK_SIZE_STANDART_FOR_AGP caracteres,
        com exceção para ultrapassar quando tiver a tag <imagem_interpretada>...</imagem_interpretada>, para não perder o
        texto inferido das imagens e os hashid's relacionados a elas que estão nessa tag, e aí sim deixar indexar esses pedaços
        menores com o mesmo metadado de página, para manter a relação do conteúdo com a página original.
        """
        trechos_secao = []
        posicao_atual = 0
        texto = doc.page_content

        while posicao_atual < len(texto):
            posicao_final = posicao_atual + tamanho_trecho

            # aqui é minha condição de saída
            if posicao_final >= len(texto):
                trechos_secao.append(texto[posicao_atual:])
                break

            trecho_atual = texto[posicao_atual:posicao_final]

            # verifica se o trecho_atual termina dentro de uma tag <imagem_interpretada>
            ultima_tag_aberta = trecho_atual.rfind("<imagem_interpretada>")
            ultima_tag_fechada = trecho_atual.rfind("</imagem_interpretada>")

            if ultima_tag_aberta > ultima_tag_fechada:
                # a tag está aberta, encontre o fechamento correspondente no texto original
                # busco a primeira que aparece apartir da posição final do trecho atual
                posicao_tag_fechamento = texto.find(
                    "</imagem_interpretada>", posicao_final
                )
                if posicao_tag_fechamento != -1:
                    posicao_final = posicao_tag_fechamento + len(
                        "</imagem_interpretada>"
                    )

            trechos_secao.append(texto[posicao_atual:posicao_final])
            posicao_atual = posicao_final

        return trechos_secao

    def normalizar_texto_para_busca(self, texto: str) -> str:
        """Normaliza o texto para busca, removendo espaços extras, quebras de linha e convertendo para minúsculas."""
        if not texto:
            return ""
        # substitui múltiplos espaços/quebras de linha por um único espaço e remove espaços no início/fim
        texto_limpo = re.sub(r"\s+", " ", texto).strip()
        return texto_limpo.lower()

    async def __gera_secao(
        self,
        id_secao,
        trecho,
        pagina_arquivo,
        numero_pagina,
        hash_arquivo,
        tamanho_trecho,
        execution_id,
        images_hash=None,
    ):
        # Obtém os embeddings para o trecho
        embeddings = await self._get_embeddings(execution_id).create(
            input=trecho, model=self.modelo_embeddding
        )

        # Retorna o dicionário com ou sem 'images_hash', dependendo do valor
        secao = {
            "id": id_secao,
            "trecho": trecho,
            "pagina_arquivo": pagina_arquivo,
            "numero_pagina": numero_pagina,
            "hash": hash_arquivo,
            "tamanho_trecho": tamanho_trecho,
            "trechoVector": embeddings.data[0].embedding,
        }

        if images_hash is not None:
            secao["images_hash"] = images_hash

        return secao

    async def __criar_secoes_agente_agp(
        self, real_filename: str, user_filename: str, trechos
    ):
        try:
            inicio = time.time()
            logger.info(f"Criando as {len(trechos)} seções")

            execution_id = uuid.uuid4()
            sections = []

            # estabelece a qtd de chamadas concorrentes
            qtd_lote = 20
            tarefas_chamadas_por_embeddings = []

            for i, doc in enumerate(
                tqdm(trechos, desc="Criando Seções...", total=len(trechos))
            ):
                tarefa_chamada = self.__gera_secao(
                    id_secao=re.sub(
                        "[^0-9a-zA-Z_-]",
                        "_",
                        f"{real_filename}-{i if doc.metadata['page'] != 'RESUMO' else 'RESUMO'}",
                    ),
                    trecho=doc.page_content,
                    pagina_arquivo=re.sub(
                        "[^0-9a-zA-Z_-]",
                        "_",
                        f"{user_filename}-{doc.metadata['page']}",
                    ),
                    numero_pagina=(
                        doc.metadata["page"] if doc.metadata["page"] != "RESUMO" else 0
                    ),
                    hash_arquivo=real_filename,
                    tamanho_trecho=(len(doc.page_content)),
                    execution_id=execution_id,
                    images_hash=doc.metadata.get("images_hash", []),
                )

                tarefas_chamadas_por_embeddings.append(tarefa_chamada)

                # dispara em lotes
                if len(tarefas_chamadas_por_embeddings) >= qtd_lote:
                    resultados_chamadas = await asyncio.gather(
                        *tarefas_chamadas_por_embeddings, return_exceptions=False
                    )
                    sections.extend(resultados_chamadas)
                    tarefas_chamadas_por_embeddings = []

            # processa o resto
            if tarefas_chamadas_por_embeddings:
                resultados_chamadas = await asyncio.gather(
                    *tarefas_chamadas_por_embeddings, return_exceptions=False
                )
                sections.extend(resultados_chamadas)

            fim = time.time()
            logger.info(
                f"Tempo total gasto criando as seções para indexação: {(fim - inicio)}"
            )

            return sections
        except Exception as error:
            Bcolors.print_bold_red(
                f">>>ERRO NA ROTINA DE CRIAÇÃO DAS SEÇÕES EMBEDDINGS: {str(error)}"
            )
            logger.error(error)
            traceback.print_exc()
            raise error
        finally:
            if self.azure_cliente and not self.azure_cliente.is_closed():
                await self.azure_cliente.close()
            self.azure_cliente = None

    async def _get_vetores(self, question, top):
        return await super()._get_vetores(
            question=question, top=top, fields="trechoVector"
        )

    @timer(logger=logger)
    async def buscar_resumo_por_id_secao(self, hash_id_secao: str):
        try:
            logger.info(f"Buscando o último trecho resumo do arquivo {hash_id_secao}")
            res = await self.buscar_trechos_relevantes(
                top=1,
                filtro=f"id eq '{hash_id_secao}'",
                selecao=["trecho"],
                search_fields=["id"],
            )

            trecho_resumo = "Não encontrado!"
            async for doc in res:
                trecho_resumo = doc.get("trecho", "Não encontrado (sem conteúdo)")
                break

            return trecho_resumo
        except Exception as error:
            traceback.print_exc()
            raise error

    async def verifica_existencia_documento(self, filename: str):
        try:
            inicio = time.time()

            res = await self.buscar_trechos_relevantes(
                search_text="*",
                top=1,
                filtro=f"hash eq '{filename}'",
                selecao=None,
                search_fields=None,
            )

            existe = False

            async for _ in res:
                existe = True

            if existe:
                logger.info(f"Há documentos com o hash '{filename}' no índice.")
            else:
                logger.info(f"Não há documentos com o hash '{filename}' no índice.")

            fim = time.time()
            logger.info(
                f"Tempo total gasto verificando existência no AI Search: {(fim - inicio)}"
            )

            return existe
        except Exception as error:
            traceback.print_exc()

            raise error

    async def persiste_documentos_agente_agp(
        self,
        real_filename: str,
        user_filename: str,
        content_bytes: SpooledTemporaryFile | GabiResponse | BinaryIO,
        extensao: str,
        token: DecodedToken,
        prompt: str | None = None,
    ):
        try:
            inicio = time.time()

            if not await self.verifica_existencia_documento(real_filename):
                await LocalFileProcessorAgenteAGP.process(
                    content_bytes=content_bytes,
                    extensao=extensao,
                    real_filename=real_filename,
                    user_filename=user_filename,
                    token=token,
                    # Ordem de execução
                    fn_text_spliter=self.__text_spliter,
                    #
                    fn_create_section=self.__criar_secoes_agente_agp,
                    fn_populate_index=self._popular_indice,
                    prompt=prompt,
                )
                logger.info(
                    f"Tempo total gasto pra indexar o documento no AI Search: {(time.time() - inicio)}"
                )
        except Exception as error:
            logger.error(error)
            traceback.print_exc()
            raise error
