from enum import Enum


class TipoOperacao(Enum):
    ATUALIZAR_MUITOS = "ATUALIZAR_MUITOS"
    ATUALIZAR_UM = "ATUALIZAR_UM"
    SUBISTITUIR_UM = "SUBISTITUIR_UM"

    def __str__(self) -> str:
        """Retorna valor da enumeração"""
        return self.value
