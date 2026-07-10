from enum import Enum


class ReacaoEnum(str, Enum):
    """Enum para tipos de reação do usuário"""

    LIKED = "LIKED"
    DISLIKED = "DISLIKED"


class MotivoFeedbackNegativo(str, Enum):
    """Motivos para feedback negativo (DISLIKED)"""

    OFENSIVO = "ofensivo"
    INVERIDICO = "inveridico"
    NAO_AJUDOU = "nao_ajudou"
    DESATUALIZADO = "desatualizado"


class MotivoFeedbackPositivo(str, Enum):
    """Motivos para feedback positivo (LIKED)"""

    AJUDOU = "ajudou"
    CLARA = "clara"
    ATUALIZADA = "atualizada"
    EXATA = "exata"


class MotivoFeedbackCompartilhado(str, Enum):
    """Motivos compartilhados entre LIKED e DISLIKED"""

    OUTRA = "outra"
    PONTO_CRITICO = "ponto_critico"


DESCRICOES_MOTIVOS = {
    "ofensivo": "Resposta ofensiva/inapropriada",
    "inveridico": "Resposta incorreta/incompleta",
    "nao_ajudou": "Não entendi a explicação",
    "desatualizado": "Informação desatualizada",
    "ajudou": "Ajudou a resolver meu problema",
    "clara": "Foi clara e fácil de entender",
    "exata": "Respondeu exatamente ao que perguntei",
    "atualizada": "Informação atualizada e precisa",
    "outra": "Outro motivo",
    "ponto_critico": "Ponto crítico identificado",
}


def obter_descricao_motivo(motivo: str) -> str:
    """
    Retorna a descrição de um motivo de feedback.

    Args:
        motivo: Código do motivo (ex: "ajudou", "ofensivo")

    Returns:
        str: Descrição do motivo
    """
    return DESCRICOES_MOTIVOS.get(motivo, "Motivo desconhecido")


def validar_motivo_por_reacao(motivo: str, reacao: str) -> bool:
    """
    Valida se um motivo é compatível com a reação.

    Args:
        motivo: Código do motivo
        reacao: Tipo de reação (LIKED ou DISLIKED)

    Returns:
        bool: True se o motivo é válido para a reação

    Examples:
        >>> validar_motivo_por_reacao("ajudou", "LIKED")
        True
        >>> validar_motivo_por_reacao("ajudou", "DISLIKED")
        False
        >>> validar_motivo_por_reacao("outra", "LIKED")
        True
        >>> validar_motivo_por_reacao("outra", "DISLIKED")
        True
    """
    # Motivos compartilhados são válidos para ambas reações
    motivos_compartilhados = [m.value for m in MotivoFeedbackCompartilhado]

    if motivo in motivos_compartilhados:
        return True

    # Motivos específicos por reação
    if reacao == ReacaoEnum.LIKED.value:
        motivos_positivos = [m.value for m in MotivoFeedbackPositivo]
        return motivo in motivos_positivos

    if reacao == ReacaoEnum.DISLIKED.value:
        motivos_negativos = [m.value for m in MotivoFeedbackNegativo]
        return motivo in motivos_negativos

    return False


def obter_todos_motivos() -> dict:
    """
    Retorna todos os motivos organizados por tipo.

    Returns:
        dict: Motivos organizados por categoria
    """
    return {
        "negativos": {
            m.value: DESCRICOES_MOTIVOS[m.value] for m in MotivoFeedbackNegativo
        },
        "positivos": {
            m.value: DESCRICOES_MOTIVOS[m.value] for m in MotivoFeedbackPositivo
        },
        "compartilhados": {
            m.value: DESCRICOES_MOTIVOS[m.value] for m in MotivoFeedbackCompartilhado
        },
    }
