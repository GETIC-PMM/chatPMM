from src.infrastructure.lang_graph.utils.vote_utils import (
    filtrar_ultimas_pecas_por_tipo,
)


def filtrar_pecas_para_envio(pecas, tipo_geracao):
    """
    Filtra e ordena as peças para envio ao front-end, conforme o tipo de geração.
    Para CONSULTA_CONSOLIDADO, filtra só 'Instrução' e 'Parecer do MPTCU'.
    Para os demais, retorna todas as peças.
    """
    # Teste de Retirada de Filtros, caso o Thiago queira definir quais peças estarão disponíveis para determinado Agente deverá ser definido aqui
    # if tipo_geracao == TipoGeracaoEnum.TCE:
    #     pecas_filtradas = filtrar_ultimas_pecas_por_tipo(
    #         pecas,
    #         1,
    #         ["Instrução", "Parecer do Ministério Público"],
    #     )
    # else:
    pecas_filtradas = filtrar_ultimas_pecas_por_tipo(pecas, None, [])

    pecas_filtradas.sort(key=lambda p: p.numero_ordem_peca, reverse=True)
    return pecas_filtradas
