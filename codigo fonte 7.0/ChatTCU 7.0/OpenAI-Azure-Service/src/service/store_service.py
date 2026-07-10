import logging

from src.domain.schemas import FiltrosAgentes, PaginatedAgenteResponse
from src.domain.store import Agente, Categoria, TotalAgentesPorCategoria
from src.infrastructure.mongo.agente_mongo import AgenteMongo
from src.infrastructure.mongo.categoria_mongo import CategoriaMongo

logger = logging.getLogger(__name__)


VERBOSE = True


async def listar_agentes_por(
    login: str, filtros: FiltrosAgentes
) -> PaginatedAgenteResponse:
    if not login:
        raise Exception("Usuário não identificado")

    if filtros.categoria == "Meus Agentes":
        filtros.usuario_logado = login
        filtros.categoria = None

    agente_list = await AgenteMongo.listar_agentes_por(filtros=filtros)
    total_agentes = await AgenteMongo.total_agentes_por(filtros=filtros)
    retorno = PaginatedAgenteResponse(total=total_agentes, agentes=[])
    for agente in agente_list:
        retorno.agentes.append(
            Agente(
                id=str(agente.get("_id")),
                label=agente["label"],
                value=agente.get("value"),
                selected=agente["selected"],
                quebra_gelo=agente["quebra_gelo"],
                autor=agente["autor"],
                descricao=agente["descricao"],
                icon=agente["icon"],
                instrucoes=agente.get("instrucoes"),
                categoria=agente.get("categoria"),
            )
        )
    return retorno


async def inserir_agente(agente: Agente, login: str):
    logger.info("Inserindo novo Agente")

    if not login:
        raise Exception("Usuário não identificado")

    agente_existe = await AgenteMongo.verificar_agente_existe(agente.label)
    if agente_existe:
        raise Exception(f"Já existe um agente com o nome '{agente.label}'")

    categoria = await CategoriaMongo.get_categoria(agente.categoria.nome)
    if categoria:
        agente.categoria = categoria

    agente.autor = login
    agente.icon = agente.icon or "icon-chat-tcu"
    novo_agente = await AgenteMongo.inserir_agente(agente=agente)

    logger.info("finalizou a inserção de um novo Agente")

    return novo_agente


async def listar_categorias_disponiveis(login: str):
    if not login:
        raise Exception("Usuário não identificado")

    categorias = await CategoriaMongo.listar_categorias_disponiveis()
    retorno = []
    for categoria in categorias:
        retorno.append(
            Categoria(
                id=categoria.get("id_"),
                nome=categoria.get("nome"),
                descricao=categoria.get("descricao"),
            )
        )
    return retorno


async def contador_agentes_por_categoria(login: str):
    if not login:
        raise Exception("Usuário não identificado")

    totais_por_tipo = await AgenteMongo.obter_contador_agentes_por_categoria()

    totais_usr_logado = await AgenteMongo.obter_contador_agentes_usuario_logado(login)

    totais_dict = {}

    for total in totais_por_tipo:
        categoria = total.get("_id")
        if categoria:
            totais_dict[categoria] = total.get("total_agentes", 0)

    total_meus_agentes = sum(
        total.get("total_agentes", 0) for total in totais_usr_logado
    )
    totais_dict["Meus Agentes"] = total_meus_agentes

    retorno = [
        TotalAgentesPorCategoria(categoria=str(categoria), total=total)
        for categoria, total in totais_dict.items()
    ]

    return retorno


async def excluir_agente(id_agente: str, login: str) -> bool:
    logger.info(f"Excluindo Agente: {id_agente}")

    if not login:
        raise Exception("Usuário não identificado")

    resultado = await AgenteMongo.excluir_agente(id_agente=id_agente, login=login)

    if not resultado:
        raise Exception(
            f"Não foi possível excluir o agente com ID '{id_agente}' ou você não tem permissão para esta operação"
        )

    logger.info(f"Finalizou a exclusão do Agente: {id_agente}")

    return resultado


async def obter_agente_por_id(id_agente: str, login: str) -> Agente:
    logger.info(f"Obtendo Agente por ID: {id_agente}")

    if not login:
        raise Exception("Usuário não identificado")

    agente_dict = await AgenteMongo.obter_agente_por_id(id_agente=id_agente)

    if not agente_dict:
        raise Exception(f"Agente não encontrado com ID '{id_agente}'")
    prompts = agente_dict.get("prompts")
    if prompts is None:
        logger.debug(
            f"Agente {id_agente} não possui campo 'prompts'; atribuindo valor padrão."
        )
        prompts = []
    agente = Agente(
        id=str(agente_dict.get("_id")),
        label=agente_dict["label"],
        value=agente_dict.get("value"),
        selected=agente_dict.get("selected", False),
        quebra_gelo=agente_dict["quebra_gelo"],
        autor=agente_dict["autor"],
        descricao=agente_dict["descricao"],
        icon=agente_dict["icon"],
        instrucoes=agente_dict.get("instrucoes"),
        categoria=agente_dict.get("categoria"),
        prompts=prompts,
    )

    logger.info(f"Agente obtido com sucesso: {id_agente}")

    return agente


async def atualizar_agente(id_agente: str, agente: Agente, login: str) -> bool:
    logger.info(f"Atualizando Agente: {id_agente}")

    if not login:
        raise Exception("Usuário não identificado")

    agente_existente = await AgenteMongo.obter_agente_por_id(id_agente)
    if not agente_existente:
        raise Exception(f"Agente não encontrado com ID '{id_agente}'")

    if agente.categoria and agente.categoria.nome != agente_existente.get(
        "categoria", {}
    ).get("nome"):
        categoria = await CategoriaMongo.get_categoria(agente.categoria.nome)
        if categoria:
            agente.categoria = categoria

    agente.autor = agente_existente["autor"]

    resultado = await AgenteMongo.atualizar_agente(
        id_agente=id_agente, agente=agente, login=login
    )

    if not resultado:
        raise Exception(
            f"Não foi possível atualizar o agente com ID '{id_agente}' ou você não tem permissão para esta operação"
        )

    logger.info(f"Finalizou a atualização do Agente: {id_agente}")

    return resultado
