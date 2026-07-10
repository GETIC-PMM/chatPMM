import base64
import json
import logging
import traceback
from datetime import datetime, timedelta
from functools import lru_cache
from typing import Annotated, List

import aiohttp
import jwt
import msal
from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from src.conf.env import get_configs
from src.infrastructure.env import (
    HEADERS,
    PADDING,
    RECURSO_COMPUTACIONAL,
    RECURSO_COMPUTACIONAL_AUTHJWT,
    VALIDADE_REFRESH_TOKEN,
)
from src.infrastructure.observability_user import enriquecer_span_com_usuario
from src.infrastructure.security_tokens import (
    AuthMethod,
    DecodedEntraIDToken,
    DecodedToken,
    RolesDeAcesso,
)

configs = get_configs()
logger = logging.getLogger(__name__)


security = HTTPBearer()


def _log_siga_system_token_usage(
    entraid_client_id: str | None, entraid_roles: list[str] | None, siga_tus: str | None
) -> None:
    app_label = configs.AUTHORIZED_APP_REGISTRATION.get(
        entraid_client_id or "", entraid_client_id
    )

    logger.info(
        "Token SIGA utilizado para autenticação. app_label=%s tus=%s",
        app_label,
        siga_tus,
    )

    if (siga_tus or "").strip().upper() != "SISTEMA":
        return

    logger.warning(
        "Token SIGA de sistema recebido. app_label=%s entraid_roles=%s",
        app_label,
        entraid_roles or [],
    )


async def verify_decode_entraid_token(
    token: str,
    x_tkn: str | None,
    x_ufp: str | None,
    x_owner_info: str | None = Header(None),
    audit: bool = True,
) -> DecodedEntraIDToken:
    try:
        jwks_client = PyJWKClient(
            configs.PYJWT_CONFIGS.jwks_url,
        )
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        data = jwt.decode(
            token,
            signing_key.key,
            algorithms=configs.PYJWT_CONFIGS.algorithms,
            options=configs.PYJWT_CONFIGS.options.model_dump(),
            audience=configs.PYJWT_CONFIGS.audience,
        )

        logger.info("Token EntraID validado com sucesso!")

        if data:
            data["raw_token"] = token

            if (
                data["azpacr"]
                in [
                    AuthMethod.SystemWithSecret,
                    AuthMethod.SystemWithCert,
                ]
                and "roles" in data
            ):
                if data["azp"] in [configs.N8N_CLIENTE_ID]:
                    if audit:
                        await validar_acesso_n8n(data, x_owner_info)
                    else:
                        data["luls"] = data["azp"]
                else:
                    if RolesDeAcesso.ACESSO_COMO_SISTEMA in data["roles"]:
                        data["luls"] = data["azp"]
                    elif x_ufp and x_tkn:
                        siga_decoded = await verify_decode_siga_token(
                            x_tkn, x_ufp, data["azp"], data["roles"]
                        )

                        data["siga_luls"] = siga_decoded.login

            return DecodedEntraIDToken(**data)
    except jwt.ExpiredSignatureError as exc:
        traceback.print_exc()
        raise jwt.ExpiredSignatureError("Token Entra ID expirado!")
    except jwt.InvalidAudienceError as aud_error:
        raise aud_error
    except Exception:
        traceback.print_exc()
        raise jwt.InvalidTokenError("Token EntraID inválido!")

    raise jwt.InvalidTokenError("Token EntraID inválido!")


async def verify_decode_siga_token(
    token_jwt: str,
    user_fingerprint: str,
    entraid_client_id: str | None = None,
    entraid_roles: list[str] | None = None,
) -> DecodedToken:
    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession(raise_for_status=True) as session:
        async with session.post(
            f"{configs.AUTH_JWT_MS_URL}/api/v1/token-jwt/validar",
            headers=HEADERS,
            json={"tokenJwt": token_jwt, "userFingerPrint": user_fingerprint},
            timeout=timeout,
        ) as response:
            data = await response.json()
            if (
                response.status != 200
                or data["mensagens"][0]["mensagem"] != "Token JWT validado com sucesso"
            ):
                raise jwt.InvalidTokenError("Token Siga inválido!")

            data = json.loads(
                base64.b64decode(
                    f"{data['mensagens'][0]['codigoParaUsoCliente']}{PADDING}"
                )
            )
            _log_siga_system_token_usage(
                entraid_client_id,
                entraid_roles,
                data.get("tus"),
            )
            logger.info("Token Siga validado com sucesso!")
            decoded_token = DecodedToken(**data)

            # Eric soliciou para verificar se há o registro do usuário logado
            if not decoded_token.login:
                raise jwt.InvalidTokenError("Token Siga inválido!")

            return decoded_token


async def get_token(
    # authorization: Annotated[str, Header(alias="Authorization", example="Bearer <token>")],
    request: Request,
    authorization: HTTPAuthorizationCredentials = Depends(security),
    x_ufp: Annotated[
        str | None,
        Header(
            alias="X-UFP",
        ),
    ] = None,
    x_tkn: Annotated[
        str | None,
        Header(
            alias="X-TKN",
        ),
    ] = None,
    x_owner_info: Annotated[str | None, Header(alias="X-Owner-Info")] = None,
) -> DecodedToken | None:
    try:
        # token = authorization.split()[1]
        token = authorization.credentials

        is_audit_enabled = True
        route = request.scope.get("route")
        openapi_extra = getattr(route, "openapi_extra", None) if route else None
        if isinstance(openapi_extra, dict) and openapi_extra.get("audit") is False:
            is_audit_enabled = False

        logger.info("Autenticação via EntraID")

        if x_owner_info is None:
            decoded_entraid_token = await verify_decode_entraid_token(
                token, x_tkn, x_ufp, audit=is_audit_enabled
            )
        else:
            decoded_entraid_token = await verify_decode_entraid_token(
                token, x_tkn, x_ufp, x_owner_info, audit=is_audit_enabled
            )
        enriquecer_span_com_usuario(decoded_entraid_token)
        return decoded_entraid_token
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Unauthorized") from exc


@lru_cache(maxsize=1)
def _get_msal_app():
    """Retorna instância singleton do MSAL app com lazy initialization usando lru_cache"""
    return msal.ConfidentialClientApplication(
        configs.CHATTCU_BACK_CLIENT_ID,
        authority=f"https://login.microsoftonline.com/{configs.TENANT_ID}",
        client_credential=configs.CHATTCU_BACK_CLIENT_SECRET.get_secret_value(),
    )


async def obter_obo_token(user_token: str, scopes: list[str]) -> str:
    app = _get_msal_app()

    try:
        decoded_token = jwt.decode(user_token, options={"verify_signature": False})
        preferred_username = decoded_token.get("preferred_username")
    except Exception as e:
        raise e

    # Tenta buscar do cache primeiro
    accounts = app.get_accounts()
    result = None

    # Busca account no cache se existir
    for account in accounts:
        if account["username"] == preferred_username:
            result = app.acquire_token_silent(scopes, account=account)
            break

    # Se não achou no cache ou silent falhou, usa OBO
    if not result or "access_token" not in result:
        result = app.acquire_token_on_behalf_of(
            user_assertion=user_token, scopes=scopes
        )

    if result and "access_token" in result:
        return result["access_token"]
    else:
        raise Exception(f"Falha ao obter token: {result}")


async def autenticar_servico(usuario_logado_servico_origem: str, recurso_computacional):
    logger.info(f"usuário logado na origem: {usuario_logado_servico_origem}")

    body = {
        "username": configs.SISTEMA_USUARIO.get_secret_value(),
        "password": configs.SISTEMA_SENHA.get_secret_value(),
        "codRecursoComputacional": recurso_computacional,
        "usuarioLogadoServicoOrigem": usuario_logado_servico_origem,
    }

    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{configs.AUTENTICACAO_REST_URL}/auth/token-jwt",
            json=body,
            timeout=timeout,
        ) as response:
            # Lança uma exceção se o código de status não for 2xx
            response.raise_for_status()

            json_result = await response.json()

            if "tokenJwt" not in json_result or not json_result["tokenJwt"]:
                logger.info("Não foi gerado o token solicitado!")

            return json_result["tokenJwt"]


async def gerar_link_login(pathname: str, origin: str, context: bool = True):
    # fixedEncodeURIComponent
    ambiente = (
        "LOCAL"
        if "localhost" in origin
        else "prod"
        if "prod" in configs.PROFILE
        else "dev"
    )
    contexto = "/login?" if context else "?"

    return (
        f"{configs.SIGA_EXTERNO_URL}/?ambiente={ambiente}"
        + f"&contexto={contexto}&maquina={origin}&URL={pathname}"
    )


async def autenticar_por_azure_jwt(id_token: str, client_id: str):
    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession(raise_for_status=True) as session:
        async with session.post(
            "https://sso.apps.tcu.gov.br/rest/tkn/converter-azure-jwt-para-tkn-portal",
            json={"id_token": id_token, "client_id": client_id},
            timeout=timeout,
        ) as result:
            logger.info(
                "https://sso.apps.tcu.gov.br/rest/tkn/converter-azure-jwt-para-tkn-portal"
            )
            logger.info({"id_token": id_token, "client_id": client_id})

            logger.info(await result.text())

            json_result = await result.json()

            return json_result["tkn"]


async def autenticar_por_tkn_portal(tkn: str):
    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession(raise_for_status=True) as session:
        async with session.post(
            "http://auth-jwt.producao.rancher.tcu.gov.br/api/v1/token-jwt/por-token-portal-tcu",
            json={
                "cifrar": True,
                "tokenPortalTcu": tkn,
                "listaRecursosComputacionais": RECURSO_COMPUTACIONAL,
            },
            timeout=timeout,
        ) as result:
            json_result = await result.json()
            await persiste_autenticacao_no_redis(
                token_jwt=json_result["tokenJwt"],
                user_finger_print=json_result["userFingerPrint"],
                refresh_token=json_result["refreshToken"],
            )

            return {"userFingerPrint": json_result["userFingerPrint"]}


async def autenticar_por_tkn_java(tkn: str):
    try:
        # 20 seconds
        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{configs.AUTH_JWT_MS_URL}/api/v1/token-jwt/por-tkn-login-integrado",
                json={
                    "cifrar": True,
                    "tkn": tkn,
                    "listaRecursosComputacionais": RECURSO_COMPUTACIONAL,
                },
                timeout=timeout,
            ) as result:
                # Lança uma exceção se o código de status não for 2xx
                result.raise_for_status()

                json_result = await result.json()

                await persiste_autenticacao_no_redis(
                    token_jwt=json_result["tokenJwt"],
                    user_finger_print=json_result["userFingerPrint"],
                    refresh_token=json_result["refreshToken"],
                )

                return {"userFingerPrint": json_result["userFingerPrint"]}
    except Exception as err:
        logger.error(f"Erro ao fazer a requisição: {err}")
        logger.error(traceback.print_exc())

        return JSONResponse(
            content={"status": None, "mensagemErro": str(err)},
            status_code=status.HTTP_400_BAD_REQUEST,
        )


async def atualizar_access_token_por_refresh_token(user_finger_print: str):
    try:
        tokens = await buscar_tokens_no_redis(user_finger_print)

        assert tokens and "refreshToken" in tokens

        # 20 seconds
        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{configs.AUTH_JWT_MS_URL}/api/v1/token-jwt/por-refresh-token",
                json={
                    "refreshToken": tokens["refreshToken"],
                    "userFingerPrint": user_finger_print,
                },
                timeout=timeout,
            ) as result:
                # Lança uma exceção se o código de status não for 2xx
                result.raise_for_status()

                json_result = await result.json()

                await persiste_autenticacao_no_redis(
                    token_jwt=json_result["tokenJwt"],
                    user_finger_print=json_result["userFingerPrint"],
                    refresh_token=json_result["refreshToken"],
                )

                return {"userFingerPrint": json_result["userFingerPrint"]}
    except aiohttp.ClientResponseError as err:
        logger.error(f"Erro ao fazer a requisição: {err}")
        logger.error(traceback.print_exc())

        return JSONResponse(
            content={"status": None, "mensagemErro": "Usuário não autenticado!"},
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    except Exception as err:
        logger.error(f"Erro ao fazer a requisição: {err}")
        logger.error(traceback.print_exc())

        return JSONResponse(
            content={"status": None, "mensagemErro": str(err)},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


async def gerar_tonken_login_senha_usr_siga(
    login: str, senha: str, recurso_computacional: List[str]
):
    # 20 seconds
    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{configs.AUTH_JWT_MS_URL}/api/v1/token-jwt/por-login-senha-usuario-siga",
            headers=HEADERS,
            json={
                "login": login,
                "senha": senha,
                "listaRecursosComputacionais": recurso_computacional,
                "cifrar": True,
            },
            timeout=timeout,
        ) as response:
            # logger.info(response.text)
            # logger.info(response.status)

            # Lança uma exceção se o código de status não for 2xx
            response.raise_for_status()

            json_result = await response.json()

            return {
                "tokenJwt": json_result["tokenJwt"],
                "refreshToken": json_result["refreshToken"],
                "userFingerPrint": json_result["userFingerPrint"],
            }


async def gerar_tonken_login_senha_usr_siga_com_cache_redis(login: str, senha: str):
    try:
        tokens = await gerar_tonken_login_senha_usr_siga(
            login, senha, RECURSO_COMPUTACIONAL
        )

        await persiste_autenticacao_no_redis(
            token_jwt=tokens["tokenJwt"],
            user_finger_print=tokens["userFingerPrint"],
            refresh_token=tokens["refreshToken"],
        )

        return tokens
    except Exception as error:
        logger.error(traceback.print_exc())

        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"status": 0, "mensagemErro": str(error)},
        )


async def persiste_autenticacao_no_redis(
    token_jwt: str, refresh_token: str, user_finger_print: str
) -> None:
    try:
        logger.info(">> Persistindo tokens no Redis")

        tokens_auth_jwt = await gerar_tonken_login_senha_usr_siga(
            configs.SISTEMA_USUARIO.get_secret_value(),
            configs.SISTEMA_SENHA.get_secret_value(),
            [f"{RECURSO_COMPUTACIONAL_AUTHJWT}"],
        )

        # Obter a data e hora atual
        data_atual = datetime.now().replace(microsecond=0)
        expiracao = data_atual + timedelta(hours=VALIDADE_REFRESH_TOKEN)
        # expiracao_milis = int(expiracao.timestamp() * 1000)

        expiracao_segundos = int(expiracao.timestamp())

        expiracao_ = datetime.fromtimestamp(expiracao_segundos)

        logger.info(f"Data atual:{data_atual}")
        logger.info(
            f"Nova data após adicionar {VALIDADE_REFRESH_TOKEN} horas: {expiracao_}"
        )

        parametros = {
            "accessToken": token_jwt,
            "refreshToken": refresh_token,
            "userFingerPrint": user_finger_print,
            "dataHoraExpiracaoRefreshToken": expiracao_segundos,
        }

        # 20 seconds
        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{configs.AUTH_REDIS_URL}/api/cache-jwt-no-backend/adiciona-autenticacao",
                headers={
                    "Authorization": f"Bearer {tokens_auth_jwt['tokenJwt']}",
                    "X-UFP": tokens_auth_jwt["userFingerPrint"],
                },
                json=parametros,
                timeout=timeout,
            ) as response:
                json_result = await response.json()

                assert (
                    json_result["mensagens"][0]["codigoParaUsoCliente"]
                    == "autenticacao-persistida"
                )

                logger.info(">> Tokens persistidos no Redis")
    except Exception as error:
        logger.error(error)
        traceback.print_exc()

        raise error


async def buscar_tokens_no_redis(user_finger_print: str):
    if not user_finger_print or user_finger_print == "undefined":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário não autenticado.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        logger.info(">> Buscando tokens no Redis")

        tokens_auth_jwt = await gerar_tonken_login_senha_usr_siga(
            configs.SISTEMA_USUARIO.get_secret_value(),
            configs.SISTEMA_SENHA.get_secret_value(),
            [f"{RECURSO_COMPUTACIONAL_AUTHJWT}"],
        )

        # 20 seconds
        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession() as session:
            async with session.get(
                (
                    f"{configs.AUTH_REDIS_URL}"
                    + f"/api/cache-jwt-no-backend/recupera-autenticacao/{user_finger_print}"
                ),
                headers={
                    "Authorization": f"Bearer {tokens_auth_jwt['tokenJwt']}",
                    "X-UFP": tokens_auth_jwt["userFingerPrint"],
                },
                timeout=timeout,
            ) as response:
                # Lança uma exceção se o código de status não for 2xx
                response.raise_for_status()

                json_result = await response.json()

                logger.info(">> Tokens resgatados do Redis com sucesso")
                return {
                    "tokenJwt": json_result["accessToken"],
                    "userFingerPrint": json_result["userFingerPrint"],
                    "refreshToken": json_result["refreshToken"],
                }
    except Exception as error:
        logger.error(error)
        logger.error(traceback.print_exc())

        raise error


async def efetuar_logoff(user_finger_print: str):
    tokens = await buscar_tokens_no_redis(user_finger_print)

    # 20 seconds
    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{configs.AUTH_JWT_MS_URL}/api/v1/token-jwt/logoff",
            json={"tokenJwt": tokens["tokenJwt"], "userFingerPrint": user_finger_print},
            timeout=timeout,
        ) as response:
            if response.status != 200:
                json_result = await response.json()

                return JSONResponse(
                    content={
                        "status": json_result["statusCode"],
                        "mensagemErro": json_result["mensagem"],
                    },
                    status_code=status.HTTP_400_BAD_REQUEST,
                )


async def validar_acesso_n8n(data, x_owner_info: str):
    owner = json.loads(x_owner_info)
    # user_id = owner["id"]
    # name = owner["name"]
    email = owner["email"]
    logger.info(f"EMAIL recebido pelo N8N {owner['email']}")
    email_norm = email.strip().lower()
    is_tcu = email_norm.endswith("@tcu.gov.br")
    # is_tcu = email_norm.endswith("@gmail.com")
    login = email_norm.split("@", 1)[0]
    if is_tcu:
        data["luls"] = login


async def autenticar_servico_usuario_svc(recurso_computacional):
    body = {
        "username": configs.SISTEMA_USUARIO.get_secret_value(),
        "password": configs.SISTEMA_SENHA.get_secret_value(),
        "codRecursoComputacional": recurso_computacional,
    }

    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{configs.AUTENTICACAO_REST_URL}/auth/token-jwt",
            json=body,
            timeout=timeout,
        ) as response:
            # Lança uma exceção se o código de status não for 2xx
            response.raise_for_status()

            json_result = await response.json()

            if "tokenJwt" not in json_result or not json_result["tokenJwt"]:
                logger.info("Não foi gerado o token solicitado!")

            return json_result["tokenJwt"]
