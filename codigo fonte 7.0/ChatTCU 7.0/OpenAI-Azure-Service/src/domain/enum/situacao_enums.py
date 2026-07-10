from enum import Enum


class SituacaoEnum(str, Enum):
    PENDENTE = "pendente"
    VERIFICADO = "verificado"
    BUG = "bug"
    MELHORIA = "melhoria"
    ARQUIVADO = "arquivado"
