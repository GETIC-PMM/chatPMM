from enum import Enum


class StatusProcessamento(Enum):
    PROCESSANDO = "PROCESSANDO"
    FINALIZADO = "FINALIZADO"
    FALHA = "FALHA"
