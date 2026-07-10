import aiohttp

from src.conf.env import get_configs
from src.infrastructure.env import HEADERS
from src.service.auth_service import gerar_tonken_login_senha_usr_siga

configs = get_configs()

RECURSO_COMPUTACIONAL_APEX = "74"


async def buscar_contato_login(matricula: str):
    if matricula is not None:
        token_ufp = await gerar_tonken_login_senha_usr_siga(
            configs.SISTEMA_USUARIO.get_secret_value(),
            configs.SISTEMA_SENHA.get_secret_value(),
            [RECURSO_COMPUTACIONAL_APEX],
        )

        HEADERS["Authorization"] = f"Bearer {token_ufp['tokenJwt']}"

        HEADERS["X-UFP"] = token_ufp["userFingerPrint"]

        timeout = aiohttp.ClientTimeout(total=20)  # seconds
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"https://contas.tcu.gov.br/{configs.AMBIENTE_APEX}/apex_segep_indicador_p/indicador/celulares?NUM_MATRICULA={matricula}",
                headers=HEADERS,
                timeout=timeout,
            ) as result:
                # Lança uma exceção se o código de status não for 2xx
                result.raise_for_status()

                data = await result.json()

                return data
