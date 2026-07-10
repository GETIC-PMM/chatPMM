from enum import Enum


class TipoEntidade(Enum):
    """Tipos de entidades que podem ter histórico"""

    SOLICITACAO = "solicitacao"
    FEEDBACK = "feedback"


class TipoAcao(Enum):
    """Tipos de ações registradas no histórico"""

    CRIACAO = ("criacao", "Criou solicitação")
    ADICIONAR_CRITICO = ("adicionar_critico", "Adicionou ponto crítico")
    REMOVER_CRITICO = ("remover_critico", "Removeu ponto crítico")
    ADICIONAR_OBSERVACAO = ("adicionar_observacao", "Adicionou observação")
    REMOVER_OBSERVACAO = ("remover_observacao", "Removeu observação")
    ADICIONAR_RESOLUCAO = ("adicionar_resolucao", "Marcou como resolvido")
    REMOVER_RESOLUCAO = ("remover_resolucao", "Removeu resolução")
    ALTERAR_SITUACAO = ("alterar_situacao", "Alterou situação")

    def __init__(self, valor: str, descricao: str):
        self._valor = valor
        self._descricao = descricao

    @property
    def value(self) -> str:
        """Retorna o valor do enum"""
        return self._valor

    @property
    def descricao(self) -> str:
        """Retorna a descrição legível da ação"""
        return self._descricao
