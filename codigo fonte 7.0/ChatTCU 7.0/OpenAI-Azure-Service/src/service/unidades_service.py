import logging
from typing import List

import aiohttp

from src.conf.env import get_configs
from src.domain.schemas import DestinatarioOut
from src.domain.unidade import Unidade
from src.infrastructure.env import HEADERS
from src.infrastructure.security_tokens import DecodedToken
from src.service.auth_service import autenticar_servico

configs = get_configs()
logger = logging.getLogger(__name__)


RECURSO_COMPUTACIONAL_GRH = 23


async def busca_arvore_unidades(tkn: DecodedToken):
    HEADERS["Authorization"] = (
        f"Bearer {await autenticar_servico(tkn.login, RECURSO_COMPUTACIONAL_GRH)}"
    )

    timeout = aiohttp.ClientTimeout(total=20)  # seconds
    async with aiohttp.ClientSession() as session:
        async with session.get(
            f"{configs.BASE_UNIDADES_URL}/api/v1/unidades/arvore",
            headers=HEADERS,
            timeout=timeout,
        ) as result:
            # Lança uma exceção se o código de status não for 2xx
            result.raise_for_status()

            data = await result.json()

            return data

            # > A função filter() retorna um objeto de filtro
            # que precisamos converter em uma lista

            # > A função lambda é usada para verificar se a chave
            # de busca está contida na chave 'sigla' do dicionário

            # > Ambas as strings são convertidas para minúsculas para
            # tornar a busca insensível a maiúsculas e minúsculas
            # return list(filter(lambda d: parametro.lower() in d['sigla'].lower(), data))


async def get_cod_unidades_ate(
    tkn: DecodedToken, unidade_alvo: str
) -> List[str] | None:
    # Resgata a árvore de unidades
    lista = await busca_arvore_unidades(tkn)

    # Converte a lista de dict em lista de instancias de Unidades
    arvore = [Unidade.model_validate(un) for un in lista]

    caminho_ascendente = None

    # Itera pelas raízes até encontrar o caminho ascendente desejado
    for raiz in arvore:
        caminho_ascendente = await raiz.obter_codigos_ascendentes(unidade_alvo)

        if caminho_ascendente:
            break

    return caminho_ascendente


async def get_dados_unidades_ate(
    tkn: DecodedToken, unidade_alvo: str
) -> List[DestinatarioOut] | None:
    # Resgata a árvore de unidades
    lista = await busca_arvore_unidades(tkn)

    # Converte a lista de dict em lista de instancias de Unidades
    arvore = [Unidade.model_validate(un) for un in lista]

    caminho_ascendente = None

    # Itera pelas raízes até encontrar o caminho ascendente desejado
    for raiz in arvore:
        caminho_ascendente = await raiz.obter_dados_ascendentes(unidade_alvo)

        if caminho_ascendente:
            break

    return caminho_ascendente
