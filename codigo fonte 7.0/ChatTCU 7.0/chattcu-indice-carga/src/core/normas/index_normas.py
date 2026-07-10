# Funções para manipulação de índices e orquestração
import logging

from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    HnswAlgorithmConfiguration,
    SearchableField,
    SearchField,
    SearchIndex,
    SemanticConfiguration,
    SemanticField,
    SemanticPrioritizedFields,
    SemanticSearch,
    SimpleField,
    VectorSearch,
    VectorSearchProfile,
)

from src.config.logging_config import tracer
from src.core.indice import criar_indice_com_configuracao_comum, criar_search_client_comum, processar_lote_documentos_comum

logger = logging.getLogger(__name__)


def cria_index_normas(index_name, searchservice, search_credential):
    """Cria índice de normas no Azure Search."""
    with tracer.start_as_current_span("cria_index_normas"):
        logger.info(f"Criando índice '{index_name}' no serviço '{searchservice}'...")
        index_client = SearchIndexClient(
            endpoint=f"https://{searchservice}.search.windows.net/",
            credential=search_credential,
        )

        fields = [
            SimpleField(name="id", type="Edm.String", key=True, filterable=True),
            SimpleField(name="id_norma", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="key", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="tipo", type="Edm.String", filterable=True, facetable=True),
            SearchableField(name="titulo", type="Edm.String", analyzer_name="pt-Br.microsoft"),
            SearchableField(name="trecho", type="Edm.String", analyzer_name="pt-Br.microsoft"),
            SimpleField(name="unidade_basica_autora", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="origem", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="num_norma", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="ano_norma", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="numero_processo", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="numero_processo_formatado", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="assunto", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="data_inicio_vigencia", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="data_fim_vigencia", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="situacao", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="link_btcu", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="arquivo_norma", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="pagina_btcu", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="tema", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="tags_vce", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="norma_relacionada", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="num_dou", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="num_secao_dou", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="num_pagina_dou", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="data_dou", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="infos_gerais", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="linkPesquisaIntegrada", type="Edm.String", filterable=True, facetable=True),
            # SearchField(
            #     name="trechoVector",
            #     type="Collection(Edm.Single)",
            #     vector_search_dimensions=1536,
            #     searchable=True,
            #     vector_search_configuration="vectorConfig"
            # ),
        ]

        # """
        # vector_search = VectorSearch(
        #     algorithm_configurations=[
        #         HnswVectorSearchAlgorithmConfiguration(
        #             name="vectorConfig",
        #             kind="hnsw"
        #         )
        #     ]
        # )
        # """

        criar_indice_com_configuracao_comum(index_client, index_name, fields, ["trecho", "titulo"])
        print(f" {index_name} created")


def popula_indice_normas(index_name, batch, searchservice, search_credential):
    with tracer.start_as_current_span("popula_indice_normas") as span:
        # logger.info(f"Indexando documentos no índice '{index_name}'...")
        search_client = criar_search_client_comum(searchservice, index_name, search_credential)
        batch_size = 200
        total_docs = len(batch)
        rounds = total_docs // batch_size

        # Processa lotes completos
        for i in range(rounds):
            start_idx = i * batch_size
            end_idx = (i + 1) * batch_size
            processar_lote_documentos_comum(search_client, batch[start_idx:end_idx], index_name, f"(lote {i + 1})")

        # Processa documentos restantes
        remainder = total_docs % batch_size
        if remainder > 0:
            start_idx = rounds * batch_size
            processar_lote_documentos_comum(search_client, batch[start_idx:], index_name, "(restante)")

    span.add_event(f"Total de trechos indexados: {total_docs}")


# Nao usada
LENGTH_SMALL = 1536


def cria_index_normas_vetorial(index_name, length=LENGTH_SMALL, search_credential=None, searchservice=None):
    with tracer.start_as_current_span("cria_index_normas_vetorial") as span:
        logger.info(f"Criando índice vetorial '{index_name}' no serviço '{searchservice}'...")
        index_client = SearchIndexClient(endpoint=f"https://{searchservice}.search.windows.net/", credential=search_credential)

        vector_search = VectorSearch(
            profiles=[VectorSearchProfile(name="my-vector-config", algorithm_configuration_name="my-algorithms-config")],
            algorithms=[HnswAlgorithmConfiguration(name="my-algorithms-config")],
        )

        # Configure the vector search configuration
        fields = [
            SimpleField(name="id", type="Edm.String", key=True, filterable=True),
            SimpleField(name="id_norma", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="key", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="tipo", type="Edm.String", filterable=True, facetable=True),
            SearchableField(name="titulo", type="Edm.String", analyzer_name="pt-Br.microsoft"),
            SearchableField(name="trecho", type="Edm.String", analyzer_name="pt-Br.microsoft"),
            SimpleField(name="unidade_basica_autora", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="origem", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="num_norma", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="ano_norma", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="numero_processo", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="numero_processo_formatado", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="assunto", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="data_inicio_vigencia", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="data_fim_vigencia", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="situacao", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="link_btcu", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="arquivo_norma", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="pagina_btcu", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="tema", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="tags_vce", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="norma_relacionada", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="num_dou", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="num_secao_dou", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="num_pagina_dou", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="data_dou", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="infos_gerais", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="linkPesquisaIntegrada", type="Edm.String", filterable=True, facetable=True),
            SearchField(
                name="trechoVector",
                type="Collection(Edm.Single)",
                vector_search_dimensions=length,
                searchable=True,
                vector_search_profile_name="my-vector-config",
            ),
        ]

        semantic_config = SemanticConfiguration(
            name="normas-semantic-config",
            prioritized_fields=SemanticPrioritizedFields(
                title_field=None,
                content_fields=[
                    SemanticField(field_name="trecho"),
                    SemanticField(field_name="titulo"),
                ],
            ),
        )

        index = SearchIndex(
            name=index_name,
            fields=fields,
            semantic_search=SemanticSearch(configurations=[semantic_config]),
            vector_search=vector_search,
        )
        result = index_client.create_or_update_index(index)
        logger.info(f"Índice vetorial '{result.name}' criado/atualizado com sucesso.")
        span.add_event(f"Índice vetorial '{result.name}' criado/atualizado.")
        print(f" {result.name} created")


# Nao usada
def popula_indice_vector(sections, index_name, searchservice, search_credential):
    with tracer.start_as_current_span("popula_indice_vector") as span:
        logger.info(f"Indexando vetores no índice '{index_name}'...")
        search_client = SearchClient(
            endpoint=f"https://{searchservice}.search.windows.net",
            index_name=index_name,
            credential=search_credential,
        )
        i = 0
        batch = []
        for s in sections:
            batch.append(s)
            i += 1
            if i % 500 == 0:
                results = search_client.merge_documents(documents=batch)
                succeeded = sum(1 for r in results if r.succeeded)
                logger.info(f"\tIndexed {len(results)} sections, {succeeded} succeeded")
                print(f"\tIndexed {len(results)} sections, {succeeded} succeeded")
                batch = []
        if batch:
            results = search_client.merge_documents(documents=batch)
            succeeded = sum(1 for r in results if r.succeeded)
            logger.info(f"\tIndexed {len(results)} sections, {succeeded} succeeded (restante)")
            print(f"\tIndexed {len(results)} sections, {succeeded} succeeded")
        span.add_event(f"Total de seções processadas: {i}")
