# Funções para manipulação de índices e orquestração
import logging

from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import SearchableField, SimpleField

from src.config.logging_config import tracer
from src.core.indice import criar_indice_com_configuracao_comum, criar_search_client_comum, processar_lote_documentos_comum

logger = logging.getLogger(__name__)


def cria_index_jurisprudencia(index_name, searchservice, search_credential):
    with tracer.start_as_current_span("cria_index_normas"):
        logger.info(f"Criando índice '{index_name}' no serviço '{searchservice}'...")
        index_client = SearchIndexClient(endpoint=f"https://{searchservice}.search.windows.net/", credential=search_credential)

        fields = [
            SimpleField(name="id", type="Edm.String", key=True, filterable=True),
            SimpleField(name="id_jurisprudencia", type="Edm.String", filterable=True, facetable=True),
            SearchableField(name="enunciado", type="Edm.String", analyzer_name="pt-Br.microsoft"),
            SearchableField(name="excerto", type="Edm.String", analyzer_name="pt-Br.microsoft"),
            SearchableField(name="trecho", type="Edm.String", analyzer_name="pt-Br.microsoft"),
            SimpleField(name="numacordao", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="anoacordao", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="colegiado", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="area", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="tema", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="subtema", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="numsumula", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="datasessaoformatada", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="autortese", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="funcaoautortese", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="tipoprocesso", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="tiporecurso", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="indexacao", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="indexadoresconsolidados", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="paragrafolc", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="referencialegal", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="publicacaoapresentacao", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="paradigmatico", type="Edm.String", filterable=True, facetable=True),
            SimpleField(name="linkPesquisaIntegrada", type="Edm.String", filterable=True, facetable=True),
        ]

        # vector_search = VectorSearch(
        #     algorithm_configurations=[
        #         HnswVectorSearchAlgorithmConfiguration(
        #             name="vectorConfig",
        #             kind="hnsw"
        #         )
        #     ]
        # )

        criar_indice_com_configuracao_comum(index_client, index_name, fields, ["enunciado", "excerto"])
        # print(f' {index_name} created')


def processar_lote(search_client, docs, desc):
    return processar_lote_documentos_comum(search_client, docs, desc)


def popula_indice_jurisprudencia(index_name, batch, searchservice, search_credential):
    with tracer.start_as_current_span("popula_indice_normas") as span:
        search_client = criar_search_client_comum(searchservice, index_name, search_credential)
        n = 200
        l = len(batch)
        rounds = l // n
        lower_boundary = 0
        upper_bondary = n
        i = 0
        total_sucesso = 0

        # Refatoração para reduzir variáveis locais

        while 0 <= i < rounds:
            i += 1
            total_sucesso += processar_lote(
                search_client, batch[lower_boundary:upper_bondary], f"batch {i} (docs {lower_boundary}:{upper_bondary})"
            )
            lower_boundary = upper_bondary
            upper_bondary += n

        reminder = l % n
        if reminder > 0:
            total_sucesso += processar_lote(search_client, batch[lower_boundary:], f"batch final (docs {lower_boundary}:{l})")

        span.add_event(f"Total de trechos indexados: {l}, total bem-sucedidos: {total_sucesso}")
