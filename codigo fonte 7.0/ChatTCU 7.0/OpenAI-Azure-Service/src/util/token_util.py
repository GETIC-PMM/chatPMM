from src.domain.schemas import ChatTokenResponse


def adicionar_atualizar_quantidade_tokens(
    contador_tokens: ChatTokenResponse, novo_registro: ChatTokenResponse
) -> ChatTokenResponse:
    """
    Atualiza os atributos de contagem de tokens do objeto contador_tokens.
    Se o valor do novo_registro for menor que o valor atual, incrementa o atributo.
    Caso contrário, atualiza para o novo valor.

    Args:
        contador_tokens (ChatTokenResponse): Objeto que armazena a contagem acumulada de tokens.
        novo_registro (ChatTokenResponse): Objeto com os novos valores de tokens a serem considerados.

    Returns:
        ChatTokenResponse: O objeto contador_tokens atualizado.
    """
    atributos = [
        "completion_tokens",
        "prompt_tokens",
        "total_tokens",
        "reasoning_tokens",
    ]

    for atributo in atributos:
        valor_atual = getattr(contador_tokens, atributo, 0)
        valor_novo = getattr(novo_registro, atributo, 0)
        if valor_novo < valor_atual:
            setattr(contador_tokens, atributo, valor_atual + valor_novo)
        else:
            setattr(contador_tokens, atributo, valor_novo)

    return contador_tokens
