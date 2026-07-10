import asyncio
import logging
import random
import traceback
import uuid

import tiktoken
from azure.core.exceptions import (
    HttpResponseError,
    ResourceNotFoundError,
)
from azure.search.documents.aio import SearchClient
from azure.search.documents.indexes.aio import SearchIndexClient
from azure.search.documents.indexes.models import (
    HnswAlgorithmConfiguration,
    HnswParameters,
    SearchableField,
    SearchField,
    SearchIndex,
    SemanticConfiguration,
    SemanticField,
    SemanticPrioritizedFields,
    SemanticSearch,
    SimpleField,
    VectorSearch,
    VectorSearchAlgorithmMetric,
    VectorSearchProfile,
)

from src.conf.env import get_configs
from src.infrastructure.cognitive_search.cognitive_search import CognitiveSearch

configs = get_configs()
logger = logging.getLogger(__name__)

MAX_CHARS_EMBEDDING = 16000
MAX_CHARS_EMBEDDING_RETRY_1 = 12000
MAX_CHARS_EMBEDDING_RETRY_2 = 9000
MAX_CHARS_EMBEDDING_HARD = 9_000_000  # proteção contra strings > 10M

MAX_EMBEDDING_TOKENS = 8191  # limite do text-embedding-3-large
MAX_EMBEDDING_RETRIES = 5

# divisão em seções (sem perder conteúdo)
MAX_SECTION_TOKENS = 2000
SECTION_OVERLAP_TOKENS = 200

DEFAULT_UPLOAD_BATCH_SIZE = 100
MIN_UPLOAD_BATCH_SIZE = 10
MAX_UPLOAD_RETRIES = 6

# Semáforo global — limita concorrência de chamadas ao OpenAI Embeddings
_EMBEDDING_SEMAPHORE = asyncio.Semaphore(2)


class EControleCS(CognitiveSearch):
    def trata_none(self, palavra):
        return palavra if palavra else ""

    async def _gerar_embedding_com_fallback(
        self,
        embeddings_openai,
        conteudo: str,
    ):
        """
        Gera embedding com proteção para:
        1. Strings gigantes (> 10M chars)  → hard truncate antes de tentar
        2. Context window excedido         → reduz texto progressivamente
        3. High demand / peak load         → retry com backoff + semáforo
        """
        texto = conteudo or ""

        # 1) Hard truncate: evita "String length > 10M"
        if len(texto) > MAX_CHARS_EMBEDDING_HARD:
            logger.warning(
                "[E-Controle] Texto muito grande (%s chars). Truncando para %s.",
                len(texto),
                MAX_CHARS_EMBEDDING_HARD,
            )
            texto = texto[:MAX_CHARS_EMBEDDING_HARD]

        # 2) Truncar por tokens: evita "Exceeds context window"
        texto = self._truncar_por_tokens(texto)

        tentativas_texto = [
            texto,
            texto[:MAX_CHARS_EMBEDDING_RETRY_1],
            texto[:MAX_CHARS_EMBEDDING_RETRY_2],
        ]

        ultimo_erro = None

        for i, trecho in enumerate(tentativas_texto, start=1):
            for tentativa_retry in range(1, MAX_EMBEDDING_RETRIES + 1):
                try:
                    # 3) Semáforo: limita concorrência ao OpenAI Embeddings
                    async with _EMBEDDING_SEMAPHORE:
                        return await embeddings_openai.create(
                            input=trecho,
                            model=self.modelo_embeddding,
                            dimensions=3072,
                        )

                except Exception as error:
                    ultimo_erro = error

                    if self._is_openai_capacity_error(error):
                        if tentativa_retry >= MAX_EMBEDDING_RETRIES:
                            logger.warning(
                                "[E-Controle] Capacidade OpenAI esgotada após %s retries. trecho=%s",
                                MAX_EMBEDDING_RETRIES,
                                i,
                            )
                            break
                        wait = self._backoff_seconds(tentativa_retry)
                        logger.warning(
                            "[E-Controle] High demand OpenAI. trecho=%s retry=%s/%s espera=%.2fs",
                            i,
                            tentativa_retry,
                            MAX_EMBEDDING_RETRIES,
                            wait,
                        )
                        await asyncio.sleep(wait)
                        continue

                    if self._is_context_length_error(error):
                        logger.warning(
                            "[E-Controle] Context length excedido. trecho=%s chars=%s. Reduzindo...",
                            i,
                            len(trecho),
                        )
                        break  # tenta próximo trecho menor

                    raise  # erro não tratado: sobe imediatamente

        raise ultimo_erro if ultimo_erro else RuntimeError("Falha ao gerar embedding.")

    async def verifica_existencia_indice(self):
        logger.info("Verificando a existência do índice")

        index_client: SearchIndexClient = None

        try:
            index_client = SearchIndexClient(
                configs.AZURE_SEARCH_SISTEMAS_URL, self.azure_credential
            )

            await index_client.get_index(self.index_name)

            logger.info(f"O indice '{self.index_name}' já existe!")

            return True
        except HttpResponseError:
            logger.info(f"O indice '{self.index_name}' ainda não foi criado!")

            return False
        finally:
            if index_client:
                await index_client.close()

    async def cria_indice(self):
        logger.info(f"Criando o indice: {self.index_name}")

        if await self.verifica_existencia_indice():
            return

        index_client: SearchIndexClient = None

        try:
            index_client = SearchIndexClient(
                endpoint=configs.AZURE_SEARCH_SISTEMAS_URL,
                credential=self.azure_credential,
            )

            fields = [
                SimpleField(
                    name="id",
                    type="Edm.String",
                    key=True,
                    filterable=True,
                    retrievable=True,
                ),
                SimpleField(
                    name="acao_controle",
                    type="Edm.String",
                    filterable=True,
                    facetable=True,
                    sortable=True,
                    retrievable=True,
                ),
                SearchableField(
                    name="file_name",
                    type="Edm.String",
                    searchable=True,
                    sortable=True,
                    retrievable=True,
                ),
                # SimpleField(
                #     name="blob",
                #     type="Edm.String",
                #     filterable=True,
                #     retrievable=True,
                # ),
                SearchableField(
                    name="conteudo",
                    type="Edm.String",
                    searchable=True,
                    analyzer="pt-BR.lucene",
                    retrievable=True,
                ),
                SearchableField(
                    name="resumo",
                    type="Edm.String",
                    searchable=True,
                    analyzer="pt-BR.lucene",
                    retrievable=True,
                ),
                SimpleField(
                    name="codigo_arquivo_eletronico_catalogado",
                    type="Edm.Int64",
                    filterable=True,
                    facetable=True,
                    sortable=True,
                    retrievable=True,
                ),
                SimpleField(
                    name="numero_versao",
                    type="Edm.Int32",
                    filterable=True,
                    facetable=True,
                    sortable=True,
                    retrievable=True,
                ),
                SearchField(
                    name="conteudoVector",
                    type="Collection(Edm.Single)",
                    vector_search_dimensions=3072,
                    searchable=True,
                    retrievable=True,
                    vector_search_profile_name="econtroleHnswProfile",
                ),
            ]

            vector_search = VectorSearch(
                algorithms=[
                    HnswAlgorithmConfiguration(
                        name="myHnsw",
                        parameters=HnswParameters(
                            m=4,
                            ef_construction=400,
                            ef_search=500,
                            metric=VectorSearchAlgorithmMetric.COSINE,
                        ),
                    )
                ],
                profiles=[
                    VectorSearchProfile(
                        name="econtroleHnswProfile",
                        algorithm_configuration_name="myHnsw",
                    )
                ],
            )

            semantic_search = SemanticSearch(
                configurations=[
                    SemanticConfiguration(
                        name="cfg-semantica-e-controle-embedding",
                        prioritized_fields=SemanticPrioritizedFields(
                            title_field=SemanticField(field_name="file_name"),
                            content_fields=[SemanticField(field_name="conteudo")],
                            keywords_fields=[
                                SemanticField(field_name="acao_controle"),
                                SemanticField(field_name="resumo"),
                            ],
                        ),
                    )
                ]
            )

            index = SearchIndex(
                name=self.index_name,
                fields=fields,
                vector_search=vector_search,
                semantic_search=semantic_search,
            )

            result = await index_client.create_or_update_index(index)
            logger.info(f" {result.name} created")
        except Exception as error:
            logger.error(error)
            traceback.print_exc()
            raise error
        finally:
            if index_client:
                await index_client.close()

    async def exclui_indice(self):
        logger.info(f"Excluíndo o índice '{self.index_name}'!")

        # já sai se o indice não existe
        if not await self.verifica_existencia_indice():
            return

        index_client: SearchIndexClient = None

        try:
            index_client = SearchIndexClient(
                endpoint=configs.AZURE_SEARCH_SISTEMAS_URL,
                credential=self.azure_credential,
            )

            # Exclusão do índice
            await index_client.delete_index(self.index_name)
        except Exception as error:
            logger.error(error)
            traceback.print_exc()

            raise error
        finally:
            if index_client:
                await index_client.close()

    async def create_sections_econtrole(self, documents):
        logger.info("Criando seções para e-controle")

        embeddings_openai = self._get_embeddings(execution_id=uuid.uuid4())

        for i, doc in enumerate(documents):
            conteudo_original = (
                doc.page_content
                if hasattr(doc, "page_content")
                else doc.get("conteudo", "")
            )

            secoes = self._dividir_texto_em_secoes(conteudo_original)
            base_id = str(doc.get("id", f"{i + 1}"))
            total_secoes = len(secoes)

            if total_secoes > 1:
                logger.info(
                    "[E-Controle] Documento %s dividido em %s seções",
                    base_id,
                    total_secoes,
                )

            for idx, conteudo_secao in enumerate(secoes, start=1):
                embedding_response = await self._gerar_embedding_com_fallback(
                    embeddings_openai=embeddings_openai,
                    conteudo=conteudo_secao,
                )

                if hasattr(embedding_response, "data") and embedding_response.data:
                    vetor = embedding_response.data[0].embedding
                else:
                    vetor = (
                        embedding_response
                        if isinstance(embedding_response, list)
                        else []
                    )

                secao_id = base_id if total_secoes == 1 else f"{base_id}_p{idx}"

                yield {
                    "id": secao_id,
                    "acao_controle": self.trata_none(doc.get("acao_controle", "")),
                    "file_name": self.trata_none(doc.get("file_name", "")),
                    "codigo_arquivo_eletronico_catalogado": doc.get(
                        "codigo_arquivo_eletronico_catalogado"
                    ),
                    "numero_versao": doc.get("numero_versao"),
                    "conteudo": conteudo_secao,
                    "resumo": self.trata_none(doc.get("resumo", "")),
                    "conteudoVector": vetor,
                }

    async def popular_indice(self, sections):
        logger.info("Populando o indice")

        search_client: SearchClient = None

        try:
            search_client = SearchClient(
                endpoint=configs.AZURE_SEARCH_SISTEMAS_URL,
                index_name=self.index_name,
                credential=self.azure_credential,
            )

            i = 0
            batch = []

            async for s in sections:
                batch.append(s)
                i += 1

                if i % DEFAULT_UPLOAD_BATCH_SIZE == 0:
                    succeeded = await self._upload_documents_with_adaptive_retry(
                        search_client,
                        batch,
                    )
                    logger.info(
                        "\tIndexed %s sections, %s succeeded",
                        len(batch),
                        succeeded,
                    )
                    batch = []
                    await asyncio.sleep(0.1)

            if batch:
                succeeded = await self._upload_documents_with_adaptive_retry(
                    search_client,
                    batch,
                )
                logger.info(
                    "\tIndexed %s sections, %s succeeded", len(batch), succeeded
                )

        except Exception as error:
            logger.error(error)
            traceback.print_exc()
            raise error
        finally:
            if search_client:
                await search_client.close()

    async def buscar_por_acao_controle(self, acao_controle: str):
        search_client: SearchClient = None

        try:
            search_client: SearchClient = self._get_search_client()

            filtro = f"acao_controle eq '{acao_controle}'"

            res = await search_client.search("", filter=filtro, top=50)

            resultado = [doc async for doc in res]

            return resultado
        except Exception as error:
            logger.error(error)
            traceback.print_exc()

            raise error
        finally:
            if search_client:
                await search_client.close()

    async def buscar_por_id(self, doc_id: str):
        """Busca documento por ID."""
        search_client: SearchClient = None

        try:
            search_client = self._get_search_client()

            resultado = await search_client.get_document(key=doc_id)

            return resultado
        except ResourceNotFoundError:
            logger.info("Documento não encontrado no índice (%s)", doc_id)
            return None
        except Exception as error:
            logger.error(error)
            traceback.print_exc()

            raise error
        finally:
            if search_client:
                await search_client.close()

    async def buscar_por_id_base(self, id_base: str):
        """
        Busca documentos cujo ID começa com o id_base (ignora sufixo de trecho).

        Usa busca com search_text ao invés de filtro (já que Azure AI Search
        não suporta startswith em filtros).

        Args:
            id_base: ID base do documento (ex: 6930a30be85e7c021d676d7d)

        Returns:
            Primeiro documento encontrado ou None
        """
        search_client: SearchClient = None

        try:
            search_client: SearchClient = self._get_search_client()

            logger.info(f"Buscando por ID base: {id_base}")

            # Busca documentos cuja propriedade 'id' contém o id_base
            # Azure AI Search busca por similaridade textual
            res = await search_client.search(
                search_text=id_base,
                # Busca apenas no campo id
                search_fields=["id"],
                top=1,
            )

            # Retorna o primeiro resultado
            async for resultado in res:
                logger.info(f"Documento encontrado: {resultado.get('id', 'N/A')}")
                return resultado

            logger.debug(f"Nenhum documento encontrado com id_base={id_base}")
            return None

        except Exception as error:
            logger.error(f"Erro ao buscar por id_base {id_base}: {error}")
            traceback.print_exc()
            raise error
        finally:
            if search_client:
                await search_client.close()

    @staticmethod
    def _escape_filter_string(value: str) -> str:
        return (value or "").replace("'", "''")

    async def buscar_por_blob(self, nome_blob: str, top: int = 100):
        search_client: SearchClient = None

        try:
            search_client = self._get_search_client()
            filtro = f"blob eq '{self._escape_filter_string(nome_blob)}'"
            res = await search_client.search("", filter=filtro, top=top)
            return [doc async for doc in res]
        except Exception as error:
            logger.error(error)
            traceback.print_exc()
            raise error
        finally:
            if search_client:
                await search_client.close()

    async def buscar_por_codigo_ged(self, codigo_ged: int, top: int = 200):
        search_client: SearchClient = None

        try:
            search_client = self._get_search_client()
            filtro = f"codigo_arquivo_eletronico_catalogado eq {int(codigo_ged)}"
            res = await search_client.search("", filter=filtro, top=top)
            return [doc async for doc in res]
        except Exception as error:
            logger.error(error)
            traceback.print_exc()
            raise error
        finally:
            if search_client:
                await search_client.close()

    async def verifica_existencia_por_codigo_e_versao(
        self,
        codigo_ged: int,
        numero_versao: int | None,
    ) -> bool:
        search_client: SearchClient = None

        try:
            search_client = self._get_search_client()
            filtro = f"codigo_arquivo_eletronico_catalogado eq {int(codigo_ged)}"
            if numero_versao is not None:
                filtro += f" and numero_versao eq {int(numero_versao)}"

            res = await search_client.search("", filter=filtro, top=1)
            async for _ in res:
                return True
            return False
        except Exception as error:
            logger.error(error)
            traceback.print_exc()
            raise error
        finally:
            if search_client:
                await search_client.close()

    async def excluir_documentos_por_codigo_ged(
        self,
        codigo_ged: int,
        manter_versao: int | None = None,
    ) -> int:
        search_client: SearchClient = None

        try:
            search_client = self._get_search_client()
            filtro = f"codigo_arquivo_eletronico_catalogado eq {int(codigo_ged)}"
            res = await search_client.search("", filter=filtro, top=1000)

            docs_para_excluir = []
            async for doc in res:
                versao_doc = doc.get("numero_versao")
                if manter_versao is not None and versao_doc == manter_versao:
                    continue
                docs_para_excluir.append({"id": doc["id"]})

            if not docs_para_excluir:
                return 0

            total = 0
            for i in range(0, len(docs_para_excluir), 100):
                lote = docs_para_excluir[i : i + 100]
                resultados = await search_client.delete_documents(documents=lote)
                total += len([r for r in resultados if r.succeeded])

            logger.info(
                "[E-Controle] Removidos %s documentos do índice para codigo GED %s",
                total,
                codigo_ged,
            )
            return total
        except Exception as error:
            logger.error(error)
            traceback.print_exc()
            raise error
        finally:
            if search_client:
                await search_client.close()

    async def atualizar_acao_controle_em_lote(
        self,
        acao_origem: str,
        acao_destino: str,
        *,
        dry_run: bool = False,
        top: int = 5000,
        batch_size: int = 100,
    ) -> dict:
        """
        Atualiza em lote o campo acao_controle de todos os documentos
        que possuem acao_origem para acao_destino.

        Exemplo:
            acao_origem = "100250/2026"
            acao_destino = "100250"
        """
        acao_origem = (acao_origem or "").strip()
        acao_destino = (acao_destino or "").strip()

        if not acao_origem or not acao_destino:
            raise ValueError("acao_origem e acao_destino sao obrigatorias.")

        if acao_origem == acao_destino:
            return {
                "status": "noop",
                "mensagem": "Acao de origem e destino sao iguais. Nenhuma alteracao realizada.",
                "acao_origem": acao_origem,
                "acao_destino": acao_destino,
                "total_encontrados": 0,
                "total_atualizados": 0,
                "falhas": 0,
            }

        search_client: SearchClient = None

        try:
            search_client = self._get_search_client()

            filtro = f"acao_controle eq '{self._escape_filter_string(acao_origem)}'"

            resultados_busca = await search_client.search(
                search_text="*",
                filter=filtro,
                select=["id"],
                top=top,
            )

            ids_para_atualizar: list[str] = []
            async for doc in resultados_busca:
                doc_id = doc.get("id")
                if doc_id:
                    ids_para_atualizar.append(doc_id)

            total_encontrados = len(ids_para_atualizar)

            if dry_run:
                return {
                    "status": "dry_run",
                    "mensagem": "Simulacao concluida. Nenhuma alteracao aplicada.",
                    "acao_origem": acao_origem,
                    "acao_destino": acao_destino,
                    "total_encontrados": total_encontrados,
                    "total_atualizados": 0,
                    "falhas": 0,
                }

            if total_encontrados == 0:
                return {
                    "status": "ok",
                    "mensagem": "Nenhum documento encontrado para a acao de origem.",
                    "acao_origem": acao_origem,
                    "acao_destino": acao_destino,
                    "total_encontrados": 0,
                    "total_atualizados": 0,
                    "falhas": 0,
                }

            total_atualizados = 0
            falhas = 0

            for i in range(0, total_encontrados, batch_size):
                lote_ids = ids_para_atualizar[i : i + batch_size]
                lote_docs = [
                    {"id": doc_id, "acao_controle": acao_destino} for doc_id in lote_ids
                ]

                resultados = await search_client.merge_documents(documents=lote_docs)
                sucesso_lote = sum(1 for r in resultados if r.succeeded)
                falhas_lote = len(resultados) - sucesso_lote

                total_atualizados += sucesso_lote
                falhas += falhas_lote

            logger.info(
                "[E-Controle] Atualizacao em lote finalizada. origem=%s destino=%s encontrados=%s atualizados=%s falhas=%s",
                acao_origem,
                acao_destino,
                total_encontrados,
                total_atualizados,
                falhas,
            )

            return {
                "status": "ok",
                "mensagem": "Atualizacao em lote concluida.",
                "acao_origem": acao_origem,
                "acao_destino": acao_destino,
                "total_encontrados": total_encontrados,
                "total_atualizados": total_atualizados,
                "falhas": falhas,
            }

        except Exception as error:
            logger.error(error)
            traceback.print_exc()
            raise error
        finally:
            if search_client:
                await search_client.close()

    async def buscar_por_acao_e_codigo_ged(
        self,
        acao_controle: str,
        codigo_ged: int,
        top: int = 2000,
    ):
        search_client: SearchClient = None
        try:
            search_client = self._get_search_client()
            filtro = (
                f"acao_controle eq '{self._escape_filter_string(acao_controle)}' "
                f"and codigo_arquivo_eletronico_catalogado eq {int(codigo_ged)}"
            )
            res = await search_client.search("", filter=filtro, top=top)
            return [doc async for doc in res]
        except Exception as error:
            logger.error(error)
            traceback.print_exc()
            raise error
        finally:
            if search_client:
                await search_client.close()

    async def excluir_documentos_por_acao_e_codigo_ged(
        self,
        acao_controle: str,
        codigo_ged: int,
        manter_versao: int | None = None,
    ) -> int:
        search_client: SearchClient = None
        try:
            search_client = self._get_search_client()
            filtro = (
                f"acao_controle eq '{self._escape_filter_string(acao_controle)}' "
                f"and codigo_arquivo_eletronico_catalogado eq {int(codigo_ged)}"
            )
            res = await search_client.search("", filter=filtro, top=5000)

            docs_para_excluir = []
            async for doc in res:
                versao_doc = doc.get("numero_versao")
                if manter_versao is not None and versao_doc == manter_versao:
                    continue
                docs_para_excluir.append({"id": doc["id"]})

            if not docs_para_excluir:
                return 0

            total = 0
            for i in range(0, len(docs_para_excluir), 100):
                lote = docs_para_excluir[i : i + 100]
                resultados = await search_client.delete_documents(documents=lote)
                total += len([r for r in resultados if r.succeeded])

            logger.info(
                "[E-Controle] Removidos %s docs para acao=%s e GED=%s",
                total,
                acao_controle,
                codigo_ged,
            )
            return total
        except Exception as error:
            logger.error(error)
            traceback.print_exc()
            raise error
        finally:
            if search_client:
                await search_client.close()

    @staticmethod
    def _is_throttling_error(error: Exception) -> bool:
        if isinstance(error, HttpResponseError):
            if getattr(error, "status_code", None) in (429, 503):
                return True

        msg = str(error).lower()
        return (
            "throttl" in msg
            or "reduce the rate of requests" in msg
            or "failed to execute request" in msg
            or "azure-search-throttling" in msg
        )

    async def _upload_documents_with_adaptive_retry(
        self,
        search_client: SearchClient,
        documents: list[dict],
        *,
        attempt: int = 1,
        max_retries: int = MAX_UPLOAD_RETRIES,
        min_batch_size: int = MIN_UPLOAD_BATCH_SIZE,
    ) -> int:
        """
        Faz upload com retry/backoff e redução automática de lote quando houver throttling.
        Retorna a quantidade de documentos com sucesso.
        """
        if not documents:
            return 0

        try:
            results = await search_client.upload_documents(documents=documents)
            return sum(1 for r in results if r.succeeded)

        except Exception as error:
            if not self._is_throttling_error(error):
                raise

            batch_len = len(documents)

            # Primeiro tenta reduzir o lote para aliviar o serviço
            if batch_len > min_batch_size:
                split = max(min_batch_size, batch_len // 2)
                left = documents[:split]
                right = documents[split:]

                wait = min(8.0, 0.2 * attempt + random.uniform(0.05, 0.3))
                logger.warning(
                    "[E-Controle] Throttling ao subir lote (%s docs). "
                    "Dividindo em %s + %s. tentativa=%s/%s espera=%.2fs",
                    batch_len,
                    len(left),
                    len(right),
                    attempt,
                    max_retries,
                    wait,
                )
                await asyncio.sleep(wait)

                ok_left = await self._upload_documents_with_adaptive_retry(
                    search_client,
                    left,
                    attempt=attempt + 1,
                    max_retries=max_retries,
                    min_batch_size=min_batch_size,
                )
                ok_right = await self._upload_documents_with_adaptive_retry(
                    search_client,
                    right,
                    attempt=attempt + 1,
                    max_retries=max_retries,
                    min_batch_size=min_batch_size,
                )
                return ok_left + ok_right

            # Se já está no lote mínimo, tenta retry com backoff
            if attempt >= max_retries:
                raise

            wait = min(45.0, (2 ** (attempt - 1)) + random.uniform(0.2, 0.8))
            logger.warning(
                "[E-Controle] Throttling persistente com lote mínimo (%s docs). "
                "Retry tentativa=%s/%s espera=%.2fs",
                batch_len,
                attempt,
                max_retries,
                wait,
            )
            await asyncio.sleep(wait)

            return await self._upload_documents_with_adaptive_retry(
                search_client,
                documents,
                attempt=attempt + 1,
                max_retries=max_retries,
                min_batch_size=min_batch_size,
            )

    @staticmethod
    def _truncar_por_tokens(texto: str, max_tokens: int = MAX_EMBEDDING_TOKENS) -> str:
        """Trunca o texto para não exceder o context window do modelo."""
        try:
            enc = tiktoken.get_encoding("cl100k_base")
            tokens = enc.encode(texto)
            if len(tokens) <= max_tokens:
                return texto
            return enc.decode(tokens[:max_tokens])
        except Exception:
            # fallback por caracteres se tiktoken falhar
            return texto[:MAX_CHARS_EMBEDDING_RETRY_2]

    @staticmethod
    def _is_openai_capacity_error(error: Exception) -> bool:
        msg = str(error).lower()
        return (
            "high demand" in msg
            or "cannot process your request" in msg
            or "maximum usage size" in msg
            or "peak load" in msg
            or "provisioned throughput" in msg
            or "rate limit" in msg
            or "429" in msg
            or "503" in msg
        )

    @staticmethod
    def _is_context_length_error(error: Exception) -> bool:
        msg = str(error).lower()
        return (
            "maximum context length" in msg
            or "context window" in msg
            or "requested" in msg
            or "'str' object has no attribute 'data'" in msg
            or "string length" in msg
            or "10m" in msg
        )

    @staticmethod
    def _backoff_seconds(attempt: int, ceiling: float = 30.0) -> float:
        return min(ceiling, (2 ** (attempt - 1)) + random.uniform(0.2, 0.8))

    @staticmethod
    def _dividir_texto_em_secoes(
        texto: str,
        max_tokens: int = MAX_SECTION_TOKENS,
        overlap_tokens: int = SECTION_OVERLAP_TOKENS,
    ) -> list[str]:
        """
        Divide o texto em seções por tokens para não perder conteúdo.
        Usa overlap para preservar contexto entre trechos.
        """
        if not texto:
            return [""]

        try:
            enc = tiktoken.get_encoding("cl100k_base")
            tokens = enc.encode(texto)

            if len(tokens) <= max_tokens:
                return [texto]

            secoes: list[str] = []
            step = max(1, max_tokens - overlap_tokens)

            inicio = 0
            while inicio < len(tokens):
                fim = min(inicio + max_tokens, len(tokens))
                secoes.append(enc.decode(tokens[inicio:fim]))
                if fim >= len(tokens):
                    break
                inicio += step

            return secoes
        except Exception:
            # fallback por caracteres (sem perder conteúdo)
            max_chars = 9000
            overlap_chars = 1000
            step = max(1, max_chars - overlap_chars)

            secoes: list[str] = []
            inicio = 0
            while inicio < len(texto):
                fim = min(inicio + max_chars, len(texto))
                secoes.append(texto[inicio:fim])
                if fim >= len(texto):
                    break
                inicio += step

            return secoes
