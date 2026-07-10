"""
Enumeração dos tipos de migrações suportadas
"""

from enum import Enum


class TipoMigracao(Enum):
    """
    Tipos de migrações executáveis pelo motor de migrações.

    Valores:
    - CRIAR_INDICES: migração de criação de índices
    - ADICIONAR_DADOS: migração de inserção dados
    - ATUALIZAR_DADOS: migração deatualizacao dados
    """

    CRIAR_INDICES = "CRIAR_INDICES"
    ADICIONAR_DADOS = "ADICIONAR_DADOS"
    ATUALIZAR_DADOS = "ATUALIZAR_DADOS"

    def __str__(self) -> str:
        """Retorna valor da enumeração"""
        return self.value
