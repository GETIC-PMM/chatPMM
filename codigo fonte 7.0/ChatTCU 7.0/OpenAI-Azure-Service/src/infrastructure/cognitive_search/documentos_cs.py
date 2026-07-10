import asyncio
import logging
import re
import time
import traceback
import uuid

from azure.search.documents.indexes.models import *
from langchain.text_splitter import CharacterTextSplitter
from langchain_core.documents import Document
from tqdm import tqdm

from src.decorator.timer import timer
from src.infrastructure.cognitive_search.cognitive_search import CognitiveSearch
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


class DocumentoCS(CognitiveSearch):
    async def __text_spliter(self, pages, token=None):
        if pages is None:
            return []
        inicio = time.time()
        trechos = []

        text_splitter = CharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            separator=" ",
            length_function=len,
        )

        trechos = text_splitter.split_documents(pages)

        fim = time.time()

        logger.info(
            f"Tempo total gasto quebrando as páginas em 'trechos' para indexação: {(fim - inicio)}"
        )
        logger.info(f"{len(trechos)} trechos.")

        return trechos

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

    async def __criar_secoes(self, real_filename: str, user_filename: str, trechos):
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
                    tamanho_trecho=(
                        self.chunk_size
                        if doc.metadata["page"] != "RESUMO"
                        else len(doc.page_content)
                    ),
                    execution_id=execution_id,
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

    # async def __trigger_azure_func(
    #     self,
    #     func_role: str,
    #     func_url: str,
    #     container_name: str,
    #     blob_name: str,
    #     token: DecodedToken,
    # ) -> str:
    #     async with aiohttp.ClientSession(raise_for_status=True) as session:
    #         logger.info(f'Acionando a função "{func_role}"')
    #
    #         resp = await session.post(
    #             url=func_url,
    #             json={
    #                 "container_name": container_name,
    #                 "blob_name": blob_name,
    #                 "usuario": token.login,
    #                 "desenvol": str(DESENVOLVEDOR in token.siga_roles).lower(),
    #             },
    #         )
    #         status_url = resp.headers["Location"]
    #
    #         logger.info(f'A função "{func_role}" foi acionada com sucesso!')
    #
    #         return status_url

    # async def __get_azure_func_status(self, status_url: str, func_role: str) -> str:
    #     async with aiohttp.ClientSession(raise_for_status=True) as session:
    #         while True:
    #             await asyncio.sleep(3)
    #             async with session.get(url=status_url) as resp:
    #                 json_resp = await resp.json()
    #                 status = json_resp["runtimeStatus"]
    #
    #                 logger.info(f"Status atual da função '{func_role}': \"{status}\"")
    #
    #                 if status in ["Failed", "Terminated", "Suspended"]:
    #                     raise AzureFunctionError(json_resp)
    #
    #                 if status == "Completed":
    #                     return status
    #                 else:
    #                     continue

    async def index_content(self, pages, resumo, real_filename, user_filename):
        """
        Responsável por quebrar os textos, criar as seções e persistir no índice.
        """
        trechos = await self.__text_spliter(pages)

        if resumo:
            logger.info("Adicionando resumo às pages do documento!")
            trechos.append(
                Document(
                    page_content=f"RESUMO RESUMO RESUMO {resumo}",
                    metadata={"source": real_filename, "page": "RESUMO"},
                )
            )

        logger.info(f"Persiste no CognitiveSearch o arquivo ({real_filename})")

        secoes = await self.__criar_secoes(
            user_filename=user_filename,
            real_filename=real_filename,
            trechos=trechos,
        )

        logger.info(f"Quantidade de seções: {len(secoes)}")

        await self._popular_indice(sections=secoes)

    # TODO  Retornar o texto inteiro e a quantidade de tokens
    async def persiste_documentos(
        self,
        real_filename: str,
        user_filename: str,
        pages: list,
        resumo: str,
    ):
        """
        Recebe o conteúdo já extraído (pages e resumo) e quebra em trechos,
        criação de seções .
        """
        try:
            inicio = time.time()

            await self.index_content(
                pages=pages,
                resumo=resumo,
                real_filename=real_filename,
                user_filename=user_filename,
            )
            logger.info(
                f"Tempo total gasto pra indexar o documento no AI Search: {(time.time() - inicio)}"
            )
        except Exception as error:
            logger.error(error)
            traceback.print_exc()

            raise error
            # COMENTARIOS ABAIXO DEIXAR:

            # comentado para não executar a indexação no AI Search pelas functions durante an apresentação da Monique
            # if (
            #     DESENVOLVEDOR in self.usr_roles
            #     or PREVIEW in self.usr_roles
            #     or configs.PROFILE == "local"
            # ) and isinstance(content_bytes, SpooledTemporaryFile):
            #     async with asyncio.TaskGroup() as tg:
            #         resumo_task = tg.create_task(
            #             self.__trigger_azure_func(
            #                 func_role="indexar-resumo",
            #                 func_url=configs.AZURE_FUNC_INDEX_RESUMO,
            #                 container_name=CONTAINER_NAME,
            #                 blob_name=real_filename,
            #                 token=token,
            #             )
            #         )
            #         trechos_task = tg.create_task(
            #             self.__trigger_azure_func(
            #                 func_role="indexar-trechos",
            #                 func_url=configs.AZURE_FUNC_INDEX_TRECHOS,
            #                 container_name=CONTAINER_NAME,
            #                 blob_name=real_filename,
            #                 token=token,
            #             )
            #         )
            #         resumo_status_url = await resumo_task
            #         trechos_status_url = await trechos_task

            #         tg.create_task(
            #             self.__get_azure_func_status(
            #                 status_url=resumo_status_url,
            #                 func_role="indexar-resumo",
            #             )
            #         )
            #         tg.create_task(
            #             self.__get_azure_func_status(
            #                 status_url=trechos_status_url,
            #                 func_role="indexar-trechos",
            #             )
            #         )
            # else:
            # Aqui irá receber o pages e resumo

    # async def delete_document(self, document: str, user: str):
    #     logger.info(
    #         f"Removing sections from '{document}' from search index '{self.index_name}'"
    #     )

    #     search_client = self._get_search_client()

    #     try:
    #         while True:
    #             filtro = None if document is None else f"hash eq '{document}'"

    #             res = await search_client.search(
    #                 "", filter=filtro, top=1000, include_total_count=True
    #             )

    #             if await res.get_count() == 0:
    #                 break

    #             res = await search_client.delete_documents(
    #                 documents=[{"id": doc["id"]} async for doc in res]
    #             )

    #             logger.info(f"\tRemoved {len(res)} sections from index")

    #             time.sleep(2)
    #     except Exception as error:
    #         logger.error(error)
    #     finally:
    #         await search_client.close()
