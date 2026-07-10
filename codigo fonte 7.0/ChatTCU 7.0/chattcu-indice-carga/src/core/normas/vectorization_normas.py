"""Funções de vetorização específicas para normas."""

from src.core.vectorization import VectorizationParams, create_normas_vectorization_config, create_sections_vector_with_config


def create_sections_vector(index_name, search_config, *, k=5000, inicio=0, embeddings_openai=None):
    """
    Cria vetores para os trechos de normas.

    Args:
        index_name: Nome do índice
        search_config: Dict com 'searchservice' e 'search_credential'
        k: Número máximo de resultados
        inicio: Posição inicial para busca
        embeddings_openai: Cliente de embeddings OpenAI
    """
    params = VectorizationParams(k=k, inicio=inicio, embeddings_openai=embeddings_openai)
    return create_sections_vector_with_config(
        index_name=index_name,
        search_config=search_config,
        config_factory=create_normas_vectorization_config,
        params=params,
    )
