"""
Utilitários para localização e manipulação de modelos LLM.
"""

from typing import Any, Dict, Optional

from src.infrastructure.env import MODELOS


def buscar_modelo_por_nome(nome_modelo: str) -> Optional[Dict[str, Any]]:
    """
    Localiza um modelo na estrutura MODELOS por seu nome (chave).

    Args:
        nome_modelo: Nome/chave do modelo a localizar (ex: 'gpt-5.5-thinking', 'GPT-4o')

    Returns:
        Dict com configuração do modelo se encontrado, None caso contrário

    Exemplo:
        >>> modelo = buscar_modelo_por_nome("gpt-5.5-thinking")
        >>> if modelo:
        ...     print(modelo["display_name"])
    """
    return MODELOS.get(nome_modelo, None)


def buscar_modelo_por_display_name(
    display_name: str,
) -> Optional[tuple[str, Dict[str, Any]]]:
    """
    Localiza um modelo por seu nome de exibição (display_name).

    Args:
        display_name: Nome de exibição do modelo (ex: 'GPT-5.5 Thinking')

    Returns:
        Tupla (chave, configuração) se encontrado, None caso contrário

    Exemplo:
        >>> resultado = buscar_modelo_por_display_name("GPT-5.5 Thinking")
        >>> if resultado:
        ...     chave, config = resultado
        ...     print(f"Chave: {chave}")
    """
    for chave, config in MODELOS.items():
        if config.get("display_name") == display_name:
            return (chave, config)
    return None


def buscar_modelo(termo_busca: str) -> Optional[str]:
    """
    Busca um modelo primeiro pelo nome (chave), e se não encontrar, busca pelo display_name.
    Sempre retorna o nome (chave) do modelo.

    Args:
        termo_busca: Termo de busca que pode ser um nome (chave) ou display_name do modelo
                     (ex: 'gpt-5.5-thinking' ou 'GPT-5.5 Thinking')

    Returns:
        Nome/chave do modelo se encontrado (ex: 'gpt-5.5-thinking'), None caso contrário

    Exemplo:
        >>> # Busca por nome retorna o nome
        >>> nome = buscar_modelo("gpt-5.5-thinking")
        >>> # Retorna: 'gpt-5.5-thinking'
        >>>
        >>> # Busca por display_name retorna o nome
        >>> nome = buscar_modelo("GPT-5.5 Thinking")
        >>> # Retorna: 'gpt-5.5-thinking'
    """
    # Prioridade 1: Buscar por nome (chave)
    if termo_busca in MODELOS:
        return termo_busca

    # Prioridade 2: Buscar por display_name
    for chave, config in MODELOS.items():
        if config.get("display_name") == termo_busca:
            return chave

    return None
