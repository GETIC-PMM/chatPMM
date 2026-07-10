import base64
import json
import logging
from unittest.mock import AsyncMock, MagicMock, patch

import jwt
import pytest
from aiohttp import ClientResponseError, RequestInfo
from fastapi import HTTPException, status
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials
from yarl import URL

from src.infrastructure.security_tokens import AuthMethod
from src.service.auth_service import (
    _get_msal_app,
    atualizar_access_token_por_refresh_token,
    autenticar_por_azure_jwt,
    autenticar_por_tkn_java,
    autenticar_por_tkn_portal,
    autenticar_servico,
    buscar_tokens_no_redis,
    efetuar_logoff,
    gerar_link_login,
    gerar_tonken_login_senha_usr_siga,
    gerar_tonken_login_senha_usr_siga_com_cache_redis,
    get_token,
    obter_obo_token,
    persiste_autenticacao_no_redis,
    verify_decode_entraid_token,
    verify_decode_siga_token,
)

logger = logging.getLogger(__name__)


class TestAuthService:
    @pytest.mark.asyncio
    async def test_verify_decode_entraid_token_valid(self):
        with patch(
            "src.service.auth_service.verify_decode_siga_token",
            return_value=MagicMock(login="test_login"),
        ) as mock_siga:
            with patch("jwt.PyJWKClient.get_signing_key_from_jwt") as mock_jwks:
                mock_jwks.return_value = MagicMock(key="testkey")
                with patch(
                    "jwt.decode",
                    return_value={
                        "azpacr": AuthMethod.SystemWithSecret,
                        "raw_token": "test_token",
                        "siga_culs": "teste",
                        "siga_nuls": "value2",
                        "siga_clot": "value3",
                        "siga_slot": "value4",
                        "siga_lot": "value5",
                        "siga_luls": "test_login",
                        "aud": "testeaud",
                        "azp": "test",
                        "roles": ["acesso_padrao"],
                    },
                ) as mock_decode:
                    result = await verify_decode_entraid_token(
                        "fake_token", "x_tkn", "x_ufp"
                    )
                    assert result is not None
                    mock_decode.assert_called_once()
                    mock_siga.assert_called_once()

    @pytest.mark.asyncio
    async def test_verify_decode_entraid_token_invalid(self):
        with patch("jwt.decode", side_effect=jwt.DecodeError("Not enough segments")):
            with pytest.raises(Exception):
                await verify_decode_entraid_token("fake_token", "x_tkn", "x_ufp")

    @pytest.mark.asyncio
    async def test_get_token_valid(self):
        with patch(
            "src.service.auth_service.verify_decode_entraid_token",
            return_value=MagicMock(),
        ) as mock_verify:
            request_mock = MagicMock()
            request_mock.scope = {"route": None}

            credentials_mock = MagicMock(spec=HTTPAuthorizationCredentials)
            credentials_mock.scheme = "Bearer"
            credentials_mock.credentials = "fake_token"

            mock_verify.return_value = MagicMock(raw_token="valid_token")

            result = await get_token(
                request=request_mock,
                authorization=credentials_mock,
                x_tkn="x_tkn",
                x_ufp="x_ufp",
            )
            assert result is not None
            mock_verify.assert_called_once_with(
                "fake_token", "x_tkn", "x_ufp", audit=True
            )

    @pytest.mark.asyncio
    async def test_get_token_invalid(self):
        with patch(
            "src.service.auth_service.verify_decode_entraid_token",
            side_effect=HTTPException(status_code=401),
        ):
            request_mock = MagicMock()
            request_mock.scope = {"route": None}

            credentials_mock = MagicMock(spec=HTTPAuthorizationCredentials)
            credentials_mock.scheme = "Bearer"
            credentials_mock.credentials = "fake_token"

            with pytest.raises(HTTPException):
                await get_token(
                    request=request_mock,
                    authorization=credentials_mock,
                    x_tkn="x_tkn",
                )

    @pytest.mark.asyncio
    async def test_autenticar_servico_success(self):
        with patch("aiohttp.ClientSession.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(return_value={"tokenJwt": "jwt_token"})
            mock_post.return_value.__aenter__.return_value = mock_response

            result = await autenticar_servico("user_logged", "recurso_computacional")
            assert result == "jwt_token"
            mock_post.assert_called_once()

    @pytest.mark.asyncio
    async def test_autenticar_servico_failure(self):
        with patch("aiohttp.ClientSession.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status = 400
            mock_response.json = MagicMock(return_value={"error": "invalid_request"})
            mock_post.return_value.__aenter__.return_value = mock_response

            with pytest.raises(Exception):
                await autenticar_servico("user_logged", "recurso_computacional")

    @pytest.mark.asyncio
    async def test_verify_decode_siga_token(self):
        with patch("aiohttp.ClientSession.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(
                return_value={
                    "login": "test_login",
                    "other_field": "value",
                    "mensagens": [
                        {
                            "codigoParaUsoCliente": base64.b64encode(
                                json.dumps(
                                    {
                                        "login": "test_login",
                                        "siga_culs": "teste",
                                        "siga_nuls": "value2",
                                        "siga_clot": "value3",
                                        "siga_slot": "value4",
                                        "siga_lot": "value5",
                                        "siga_luls": "test_login",
                                    }
                                ).encode()
                            ).decode(),
                            "mensagem": "Token JWT validado com sucesso",
                        }
                    ],
                }
            )
            mock_post.return_value.__aenter__.return_value = mock_response

            result = await verify_decode_siga_token(
                "fake_token_jwt", "fake_user_fingerprint"
            )
            assert result is not None
            assert result.login == "test_login"
            mock_post.assert_called_once()

    @pytest.mark.asyncio
    async def test_gerar_link_login(self):
        result = await gerar_link_login("/path", "localhost")
        assert "localhost" in result

    @pytest.mark.asyncio
    async def test_autenticar_por_azure_jwt(self):
        with patch("aiohttp.ClientSession.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status = 200
            mock_response.text = AsyncMock(return_value='{"tkn": "token"}')
            mock_response.json = AsyncMock(return_value={"tkn": "token"})
            mock_post.return_value.__aenter__.return_value = mock_response

            result = await autenticar_por_azure_jwt("id_token", "client_id")
            assert result == "token"
            mock_post.assert_called_once()

    @pytest.mark.asyncio
    async def test_autenticar_por_tkn_portal(self):
        with patch("aiohttp.ClientSession.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(
                return_value={
                    "userFingerPrint": "fingerprint",
                    "tokenJwt": "tokenTest",
                    "refreshToken": "refreshTest",
                    "mensagens": [
                        {
                            "codigoParaUsoCliente": "autenticacao-persistida",
                            "mensagem": "Token JWT validado com sucesso",
                        }
                    ],
                }
            )
            mock_post.return_value.__aenter__.return_value = mock_response

            result = await autenticar_por_tkn_portal("tkn")
            assert result["userFingerPrint"] == "fingerprint"

    @pytest.mark.asyncio
    async def test_autenticar_por_tkn_java(self):
        with patch("aiohttp.ClientSession.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(
                return_value={
                    "userFingerPrint": "fingerprint",
                    "tokenJwt": "tokenTest",
                    "refreshToken": "refreshTest",
                    "mensagens": [
                        {
                            "codigoParaUsoCliente": "autenticacao-persistida",
                            "mensagem": "Token JWT validado com sucesso",
                        }
                    ],
                }
            )
            mock_post.return_value.__aenter__.return_value = mock_response

            result = await autenticar_por_tkn_java("tkn")
            assert result["userFingerPrint"] == "fingerprint"

    @pytest.mark.asyncio
    async def test_atualizar_access_token_por_refresh_token(self):
        with (
            patch("aiohttp.ClientSession.post") as mock_post,
            patch("aiohttp.ClientSession.get") as mock_get,
        ):
            mock_post_response = MagicMock()
            mock_post_response.status = 200
            mock_post_response.json = AsyncMock(
                return_value={
                    "userFingerPrint": "fingerprint",
                    "tokenJwt": "tokenTest",
                    "refreshToken": "refreshTest",
                    "mensagens": [
                        {
                            "codigoParaUsoCliente": "autenticacao-persistida",
                            "mensagem": "Token JWT validado com sucesso",
                        }
                    ],
                }
            )
            mock_post.return_value.__aenter__.return_value = mock_post_response

            mock_get_response = MagicMock()
            mock_get_response.status = 200
            mock_get_response.json = AsyncMock(
                return_value={
                    "accessToken": "jwt_token",
                    "userFingerPrint": "fingerprint",
                    "refreshToken": "refresh_token",
                }
            )
            mock_get.return_value.__aenter__.return_value = mock_get_response

            result = await atualizar_access_token_por_refresh_token("fingerprint")
            assert result["userFingerPrint"] == "fingerprint"

    @pytest.mark.asyncio
    async def test_gerar_tonken_login_senha_usr_siga(self):
        with patch("aiohttp.ClientSession.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(
                return_value={
                    "userFingerPrint": "fingerprint",
                    "tokenJwt": "jwt_token",
                    "refreshToken": "refreshTest",
                    "mensagens": [
                        {
                            "codigoParaUsoCliente": "autenticacao-persistida",
                            "mensagem": "Token JWT validado com sucesso",
                        }
                    ],
                }
            )
            mock_post.return_value.__aenter__.return_value = mock_response

            result = await gerar_tonken_login_senha_usr_siga(
                "login", "senha", ["recurso"]
            )
            assert result["tokenJwt"] == "jwt_token"
            mock_post.assert_called_once()

    @pytest.mark.asyncio
    async def test_gerar_tonken_login_senha_usr_siga_com_cache_redis(self):
        with patch("aiohttp.ClientSession.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(
                return_value={
                    "tokenJwt": "jwt_token",
                    "userFingerPrint": "fingerprint",
                    "refreshToken": "refresh_token",
                    "mensagens": [
                        {
                            "codigoParaUsoCliente": "autenticacao-persistida",
                            "mensagem": "Token JWT validado com sucesso",
                        }
                    ],
                }
            )
            mock_post.return_value.__aenter__.return_value = mock_response

            result = await gerar_tonken_login_senha_usr_siga_com_cache_redis(
                "login", "senha"
            )
            assert result["tokenJwt"] == "jwt_token"

    @pytest.mark.asyncio
    async def test_autenticar_por_tkn_java_exception(self):
        """
        Testa o bloco except da função `autenticar_por_tkn_java` ao simular uma exceção.
        """
        with patch(
            "aiohttp.ClientSession.post", side_effect=Exception("Erro simulado")
        ):
            with patch("traceback.print_exc") as mock_traceback:
                result = await autenticar_por_tkn_java("tkn_invalido")

                # Verifica se o traceback foi chamado
                mock_traceback.assert_called_once()

                # Verifica o conteúdo da resposta
                assert isinstance(result, JSONResponse)
                assert result.status_code == status.HTTP_400_BAD_REQUEST
                assert (
                    result.body.decode()
                    == '{"status":null,"mensagemErro":"Erro simulado"}'
                )

    @pytest.mark.asyncio
    async def test_atualizar_access_token_por_refresh_token_client_response_error(self):
        """
        Testa o bloco except da função `atualizar_access_token_por_refresh_token`
        ao simular um `ClientResponseError`.
        """
        # Configurando um objeto RequestInfo simulado
        request_info = RequestInfo(
            url=URL("http://propriedade-teste/api/v1/token-jwt/por-refresh-token"),
            method="POST",
            headers={},
        )

        # Configurando o ClientResponseError com o request_info
        client_response_error = ClientResponseError(
            request_info=request_info,
            history=(),
            status=401,
            message="Unauthorized",
        )

        with (
            patch(
                "src.service.auth_service.buscar_tokens_no_redis",
                return_value={"refreshToken": "mock_refresh_token"},
            ),
            patch(
                "aiohttp.ClientSession.post", side_effect=client_response_error
            ) as mock_post,
            patch("traceback.print_exc") as mock_traceback,
        ):
            result = await atualizar_access_token_por_refresh_token("mock_fingerprint")

            # Verifica se o traceback foi chamado
            mock_traceback.assert_called_once()

            # Verifica o conteúdo da resposta
            assert isinstance(result, JSONResponse)
            assert result.status_code == status.HTTP_401_UNAUTHORIZED
            assert (
                result.body.decode()
                == '{"status":null,"mensagemErro":"Usuário não autenticado!"}'
            )

    @pytest.mark.asyncio
    async def test_atualizar_access_token_por_refresh_token_generic_exception(self):
        """
        Testa o bloco except da função `atualizar_access_token_por_refresh_token`
        ao simular uma exceção genérica.
        """
        with (
            patch(
                "src.service.auth_service.buscar_tokens_no_redis",
                return_value={"refreshToken": "mock_refresh_token"},
            ),
            patch(
                "aiohttp.ClientSession.post", side_effect=Exception("Erro genérico")
            ) as mock_post,
            patch("traceback.print_exc") as mock_traceback,
        ):
            result = await atualizar_access_token_por_refresh_token("mock_fingerprint")

            # Verifica se o traceback foi chamado
            mock_traceback.assert_called_once()

            # Verifica o conteúdo da resposta
            assert isinstance(result, JSONResponse)
            assert result.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
            assert (
                result.body.decode() == '{"status":null,"mensagemErro":"Erro genérico"}'
            )

    @pytest.mark.asyncio
    async def test_efetuar_logoff_sucesso(self):
        """
        Testa o cenário de sucesso da função `efetuar_logoff`.
        """
        # Mock para buscar_tokens_no_redis
        with (
            patch(
                "src.service.auth_service.buscar_tokens_no_redis",
                return_value={
                    "tokenJwt": "mock_token",
                    "userFingerPrint": "mock_fingerprint",
                },
            ),
            patch("aiohttp.ClientSession.post") as mock_post,
        ):
            # Configurando a resposta simulada
            mock_response = MagicMock()
            mock_response.status = 200
            mock_post.return_value.__aenter__.return_value = mock_response

            # Chamada da função
            result = await efetuar_logoff("mock_fingerprint")

            # Verificações
            assert result is None
            mock_post.assert_called_once()

    @pytest.mark.asyncio
    async def test_efetuar_logoff_falha(self):
        """
        Testa o cenário de falha da função `efetuar_logoff`.
        """
        # Mock para buscar_tokens_no_redis
        with (
            patch(
                "src.service.auth_service.buscar_tokens_no_redis",
                return_value={
                    "tokenJwt": "mock_token",
                    "userFingerPrint": "mock_fingerprint",
                },
            ),
            patch("aiohttp.ClientSession.post") as mock_post,
        ):
            # Configurando a resposta simulada com erro
            mock_response = MagicMock()
            mock_response.status = 400
            mock_response.json = AsyncMock(
                return_value={"statusCode": 400, "mensagem": "Erro ao efetuar logoff"}
            )
            mock_post.return_value.__aenter__.return_value = mock_response

            # Chamada da função
            result = await efetuar_logoff("mock_fingerprint")

            # Verificações
            assert isinstance(result, JSONResponse)
            assert result.status_code == status.HTTP_400_BAD_REQUEST
            assert (
                result.body.decode()
                == '{"status":400,"mensagemErro":"Erro ao efetuar logoff"}'
            )
            mock_post.assert_called_once()

    @pytest.mark.asyncio
    async def test_buscar_tokens_no_redis_exception(self):
        """
        Testa o bloco except da função `buscar_tokens_no_redis` ao simular uma exceção.
        """
        with (
            patch(
                "src.service.auth_service.gerar_tonken_login_senha_usr_siga",
                return_value={
                    "tokenJwt": "mock_token",
                    "userFingerPrint": "mock_fingerprint",
                },
            ),
            patch("aiohttp.ClientSession.get", side_effect=Exception("Erro simulado")),
            patch("traceback.print_exc") as mock_traceback,
        ):
            with pytest.raises(Exception) as exc_info:
                await buscar_tokens_no_redis("mock_fingerprint")

            # Verifica se o traceback foi chamado
            mock_traceback.assert_called_once()

            # Verifica se a exceção foi levantada corretamente
            assert str(exc_info.value) == "Erro simulado"

    @pytest.mark.asyncio
    async def test_buscar_tokens_no_redis_invalid_user_finger_print(self):
        """
        Testa o caso em que `user_finger_print` é inválido ou "undefined".
        """
        with pytest.raises(HTTPException) as exc_info:
            await buscar_tokens_no_redis("undefined")  # Testa com None

        assert exc_info.value.status_code == 401
        assert exc_info.value.detail == "Usuário não autenticado."

        with pytest.raises(HTTPException) as exc_info:
            await buscar_tokens_no_redis("undefined")  # Testa com "undefined"

        assert exc_info.value.status_code == 401
        assert exc_info.value.detail == "Usuário não autenticado."

    @pytest.mark.asyncio
    async def test_persiste_autenticacao_no_redis_exception(self):
        """
        Testa o bloco except da função `persiste_autenticacao_no_redis` ao simular uma exceção.
        """
        with (
            patch(
                "src.service.auth_service.gerar_tonken_login_senha_usr_siga",
                return_value={
                    "tokenJwt": "mock_token",
                    "userFingerPrint": "mock_fingerprint",
                },
            ),
            patch("aiohttp.ClientSession.post", side_effect=Exception("Erro simulado")),
            patch("traceback.print_exc") as mock_traceback,
        ):
            with pytest.raises(Exception) as exc_info:
                await persiste_autenticacao_no_redis(
                    "mock_token", "mock_refresh", "mock_fingerprint"
                )

            # Verifica se o traceback foi chamado
            mock_traceback.assert_called_once()

            # Verifica se a exceção foi levantada corretamente
            assert str(exc_info.value) == "Erro simulado"

    @pytest.mark.asyncio
    async def test_gerar_tonken_login_senha_usr_siga_com_cache_redis_exception(self):
        """
        Testa o bloco except da função `gerar_tonken_login_senha_usr_siga_com_cache_redis`
        ao simular uma exceção.
        """
        with (
            patch(
                "src.service.auth_service.gerar_tonken_login_senha_usr_siga",
                side_effect=Exception("Erro simulado"),
            ),
            patch("traceback.print_exc") as mock_traceback,
        ):
            result = await gerar_tonken_login_senha_usr_siga_com_cache_redis(
                "login", "senha"
            )

            # Verifica se o traceback foi chamado
            mock_traceback.assert_called_once()

            # Verifica o conteúdo da resposta
            assert isinstance(result, JSONResponse)
            assert result.status_code == 400
            assert result.body.decode() == '{"status":0,"mensagemErro":"Erro simulado"}'

    @pytest.mark.asyncio
    async def test_obter_obo_token_do_cache_com_successo(self):
        """
        Testa o cenário de sucesso quando o token é encontrado no cache.
        """
        user_token = "fake_user_token"
        scopes = ["https://fake_api.fake_domain.com/.default"]

        # Mock do jwt.decode
        with patch("jwt.decode") as mock_decode:
            mock_decode.return_value = {"preferred_username": "test@example.com"}

            # Mock do _get_msal_app
            with patch("src.service.auth_service._get_msal_app") as mock_get_msal_app:
                mock_app = MagicMock()
                mock_get_msal_app.return_value = mock_app

                mock_app.get_accounts.return_value = [
                    {"username": "test@example.com", "account_id": "123"}
                ]
                mock_app.acquire_token_silent.return_value = {
                    "access_token": "cached_access_token"
                }

                result = await obter_obo_token(user_token, scopes)

                assert result == "cached_access_token"
                mock_decode.assert_called_once_with(
                    user_token, options={"verify_signature": False}
                )
                mock_app.get_accounts.assert_called_once()
                mock_app.acquire_token_silent.assert_called_once_with(
                    scopes,
                    account={"username": "test@example.com", "account_id": "123"},
                )

    @pytest.mark.asyncio
    async def test_obter_obo_token_via_fluxo_obo_com_sucesso(self):
        """
        Testa o cenário de sucesso quando não há cache e usa OBO flow.
        """
        user_token = "fake_user_token"
        scopes = ["https://fake_api.fake_domain.com/.default"]

        # Mock do jwt.decode
        with patch("jwt.decode") as mock_decode:
            mock_decode.return_value = {"preferred_username": "test@example.com"}

            # Mock do _get_msal_app
            with patch("src.service.auth_service._get_msal_app") as mock_get_msal_app:
                mock_app = MagicMock()
                mock_get_msal_app.return_value = mock_app

                mock_app.get_accounts.return_value = [
                    {"username": "other@example.com", "account_id": "456"}
                ]
                mock_app.acquire_token_on_behalf_of.return_value = {
                    "access_token": "obo_access_token"
                }

                result = await obter_obo_token(user_token, scopes)

                assert result == "obo_access_token"
                mock_decode.assert_called_once_with(
                    user_token, options={"verify_signature": False}
                )
                mock_app.get_accounts.assert_called_once()
                mock_app.acquire_token_on_behalf_of.assert_called_once_with(
                    user_assertion=user_token, scopes=scopes
                )

    @pytest.mark.asyncio
    async def test_obter_obo_token_com_successo_quando_cache_estiver_vazio(self):
        """
        Testa o cenário quando não há contas no cache (lista vazia).
        """
        user_token = "fake_user_token"
        scopes = ["https://fake_api.fake_domain.com/.default"]

        # Mock do jwt.decode
        with patch("jwt.decode") as mock_decode:
            mock_decode.return_value = {"preferred_username": "test@example.com"}

            # Mock do _get_msal_app
            with patch("src.service.auth_service._get_msal_app") as mock_get_msal_app:
                mock_app = MagicMock()
                mock_get_msal_app.return_value = mock_app

                mock_app.get_accounts.return_value = []
                mock_app.acquire_token_on_behalf_of.return_value = {
                    "access_token": "obo_access_token"
                }

                result = await obter_obo_token(user_token, scopes)

                assert result == "obo_access_token"
                mock_decode.assert_called_once_with(
                    user_token, options={"verify_signature": False}
                )
                mock_app.get_accounts.assert_called_once()
                mock_app.acquire_token_on_behalf_of.assert_called_once_with(
                    user_assertion=user_token, scopes=scopes
                )

    @pytest.mark.asyncio
    async def test_obter_obo_token_quando_jwt_decode_falha(self):
        """
        Testa o cenário quando jwt.decode falha.
        """
        user_token = "invalid_token"
        scopes = ["https://fake_api.fake_domain.com/.default"]

        # Mock do jwt.decode para lançar exceção
        with patch("jwt.decode") as mock_decode:
            mock_decode.side_effect = jwt.DecodeError("Token inválido")

            # Mock do _get_msal_app para evitar conexão real
            with patch("src.service.auth_service._get_msal_app") as mock_get_msal_app:
                mock_app = MagicMock()
                mock_get_msal_app.return_value = mock_app

                with pytest.raises(jwt.DecodeError) as exc_info:
                    await obter_obo_token(user_token, scopes)

                assert str(exc_info.value) == "Token inválido"
                mock_decode.assert_called_once_with(
                    user_token, options={"verify_signature": False}
                )

    @pytest.mark.asyncio
    async def test_obter_obo_quando_token_silent_falha_e_faz_fallback_para_fluxo_obo(
        self,
    ):
        """
        Testa o cenário quando o token silent falha e faz fallback para OBO.
        """
        user_token = "fake_user_token"
        scopes = ["https://fake_api.fake_domain.com/.default"]

        # Mock do jwt.decode
        with patch("jwt.decode") as mock_decode:
            mock_decode.return_value = {"preferred_username": "test@example.com"}

            # Mock do _get_msal_app
            with patch("src.service.auth_service._get_msal_app") as mock_get_msal_app:
                mock_app = MagicMock()
                mock_get_msal_app.return_value = mock_app

                mock_app.get_accounts.return_value = [
                    {"username": "test@example.com", "account_id": "123"}
                ]
                mock_app.acquire_token_silent.return_value = None
                mock_app.acquire_token_on_behalf_of.return_value = {
                    "access_token": "obo_access_token"
                }

                result = await obter_obo_token(user_token, scopes)

                assert result == "obo_access_token"
                mock_app.acquire_token_on_behalf_of.assert_called_once_with(
                    user_assertion=user_token, scopes=scopes
                )

    @pytest.mark.asyncio
    async def test_obter_obo_token_quando_acquire_obo_retorna_com_erro(self):
        """
        Testa o cenário quando 'acquire_token_on_behalf_of' retorna com erro.
        """
        user_token = "fake_user_token"
        scopes = ["https://fake_api.fake_domain.com/.default"]

        # Mock do jwt.decode
        with patch("jwt.decode") as mock_decode:
            mock_decode.return_value = {"preferred_username": "test@example.com"}

            # Mock do _get_msal_app
            with patch("src.service.auth_service._get_msal_app") as mock_get_msal_app:
                mock_app = MagicMock()
                mock_get_msal_app.return_value = mock_app

                mock_app.get_accounts.return_value = []
                error_result = {
                    "error": "invalid_request",
                    "error_description": "Invalid request",
                }
                mock_app.acquire_token_on_behalf_of.return_value = error_result

                with pytest.raises(Exception) as exc_info:
                    await obter_obo_token(user_token, scopes)

                expected_msg = f"Falha ao obter token: {error_result}"
                assert exc_info.value.args[0] == expected_msg

    @pytest.mark.asyncio
    async def test_obter_obo_token_quando_acquire_obo_retorna_none_ou_vazio(self):
        """
        Testa o cenário quando 'acquire_token_on_behalf_of' retorna None ou vazio.
        """
        user_token = "fake_user_token"
        scopes = ["https://fake_api.fake_domain.com/.default"]

        # Mock do jwt.decode
        with patch("jwt.decode") as mock_decode:
            mock_decode.return_value = {"preferred_username": "test@example.com"}

            # Mock do _get_msal_app
            with patch("src.service.auth_service._get_msal_app") as mock_get_msal_app:
                mock_app = MagicMock()
                mock_get_msal_app.return_value = mock_app

                mock_app.get_accounts.return_value = []
                mock_app.acquire_token_on_behalf_of.return_value = None

                with pytest.raises(Exception) as exc_info:
                    await obter_obo_token(user_token, scopes)

                assert exc_info.value.args[0] == "Falha ao obter token: None"

                mock_app.acquire_token_on_behalf_of.return_value = ""

                with pytest.raises(Exception) as exc_info:
                    await obter_obo_token(user_token, scopes)

                assert exc_info.value.args[0] == "Falha ao obter token: "

    @pytest.mark.asyncio
    async def test_obter_obo_token_quando_preferred_username_eh_none(self):
        """
        Testa o cenário quando preferred_username é None no token decodificado.

        Esse cenário pode acontecer quando se trata de tokens do tipo 'App-Only'.

        E por ser 'App-Only' o fluxo OBO provavelmente retornará com erro.
        """
        user_token = "fake_user_token"
        scopes = ["https://fake_api.fake_domain.com/.default"]

        # Mock do jwt.decode para retornar token sem preferred_username
        with patch("jwt.decode") as mock_decode:
            mock_decode.return_value = {"other_field": "value"}

            # Mock do _get_msal_app
            with patch("src.service.auth_service._get_msal_app") as mock_get_msal_app:
                mock_app = MagicMock()
                mock_get_msal_app.return_value = mock_app

                mock_app.get_accounts.return_value = [
                    {"username": "test@example.com", "account_id": "123"}
                ]
                mock_app.acquire_token_on_behalf_of.return_value = {
                    "access_token": "obo_access_token"
                }

                result = await obter_obo_token(user_token, scopes)

                # Como preferred_username é None, não encontrará match no cache e usará OBO
                assert result == "obo_access_token"
                mock_app.acquire_token_on_behalf_of.assert_called_once_with(
                    user_assertion=user_token, scopes=scopes
                )

    @pytest.mark.asyncio
    async def test_obter_obo_token_quando_ocorre_hit_em_uma_das_entradas_no_cache(self):
        """
        Testa o cenário quando ocorre hit em um das entradas no cache.
        """
        user_token = "fake_user_token"
        scopes = ["https://fake_api.fake_domain.com/.default"]

        # Mock do jwt.decode
        with patch("jwt.decode") as mock_decode:
            mock_decode.return_value = {"preferred_username": "test@example.com"}

            # Mock do _get_msal_app
            with patch("src.service.auth_service._get_msal_app") as mock_get_msal_app:
                mock_app = MagicMock()
                mock_get_msal_app.return_value = mock_app

                accounts = [
                    {"username": "test@example.com", "account_id": "123"},
                    {"username": "other@example.com", "account_id": "456"},
                    {
                        "username": "test@example.com",
                        "account_id": "789",
                    },  # Duplicata, mas pega o primeiro
                ]
                mock_app.get_accounts.return_value = accounts
                mock_app.acquire_token_silent.return_value = {
                    "access_token": "cached_access_token"
                }

                result = await obter_obo_token(user_token, scopes)

                assert result == "cached_access_token"
                # Deve usar o primeiro account que fez match (index 0)
                mock_app.acquire_token_silent.assert_called_once_with(
                    scopes, account=accounts[0]
                )

    def test_get_msal_app_se_comportamento_singleton_funciona(self):
        """
        Testa o comportamento singleton da função _get_msal_app com lru_cache.

        Verifica se:
        1. A mesma instância é retornada em múltiplas chamadas
        2. O construtor MSAL é chamado apenas uma vez
        """
        # Limpar cache antes do teste
        _get_msal_app.cache_clear()

        with patch(
            "src.service.auth_service.msal.ConfidentialClientApplication"
        ) as mock_msal_class:
            # Mock instance que será retornado pelo construtor
            mock_instance = MagicMock()
            mock_msal_class.return_value = mock_instance

            # Primeira chamada
            app1 = _get_msal_app()
            assert app1 is mock_instance
            assert mock_msal_class.call_count == 1

            # Segunda chamada - deve retornar a mesma instância do cache
            app2 = _get_msal_app()
            assert app2 is mock_instance
            assert app1 is app2  # Mesma instância
            assert mock_msal_class.call_count == 1  # Construtor chamado apenas uma vez

            # Terceira chamada - confirma cache funcionando
            app3 = _get_msal_app()
            assert app3 is mock_instance
            assert app1 is app2 is app3  # Todas são a mesma instância
            assert (
                mock_msal_class.call_count == 1
            )  # Ainda apenas uma chamada ao construtor

            # Verificar informações do cache
            cache_info = _get_msal_app.cache_info()
            assert cache_info.hits == 2  # 2 hits (segunda e terceira chamadas)
            assert cache_info.misses == 1  # 1 miss (primeira chamada)
            assert cache_info.currsize == 1  # 1 item no cache
            assert cache_info.maxsize == 1  # Tamanho máximo do cache

    def test_get_msal_app_se_eh_chamado_com_os_parameters_corretos(self):
        """
        Testa se _get_msal_app chama o construtor MSAL com os parâmetros corretos.
        """
        # Limpar cache antes do teste
        _get_msal_app.cache_clear()

        with patch(
            "src.service.auth_service.msal.ConfidentialClientApplication"
        ) as mock_msal_class:
            with patch("src.service.auth_service.configs") as mock_configs:
                # Configurar mocks
                mock_configs.CHATTCU_BACK_CLIENT_ID = "test-client-id"
                mock_configs.TENANT_ID = "test-tenant-id"
                mock_configs.CHATTCU_BACK_CLIENT_SECRET.get_secret_value.return_value = "test-secret"

                mock_instance = MagicMock()
                mock_msal_class.return_value = mock_instance

                # Chamar função
                app = _get_msal_app()

                # Verificar se foi chamado com parâmetros corretos
                mock_msal_class.assert_called_once_with(
                    "test-client-id",
                    authority="https://login.microsoftonline.com/test-tenant-id",
                    client_credential="test-secret",
                )
                assert app is mock_instance

    @pytest.mark.asyncio
    async def test_get_msal_app_se_obter_obo_token_estah_bem_integrado_com__get_msal_app(
        self,
    ):
        """
        Testa a integração de _get_msal_app com obter_obo_token.

        Verifica se a função obter_obo_token usa corretamente a instância singleton.
        """
        # Limpar cache antes do teste
        _get_msal_app.cache_clear()

        user_token = "fake_user_token"
        scopes = ["https://fake_api.fake_domain.com/.default"]

        with patch("jwt.decode") as mock_decode:
            mock_decode.return_value = {"preferred_username": "test@example.com"}

            with patch(
                "src.service.auth_service.msal.ConfidentialClientApplication"
            ) as mock_msal_class:
                mock_app = MagicMock()
                mock_msal_class.return_value = mock_app

                mock_app.get_accounts.return_value = []
                mock_app.acquire_token_on_behalf_of.return_value = {
                    "access_token": "obo_access_token"
                }

                # Primeira chamada a obter_obo_token
                result1 = await obter_obo_token(user_token, scopes)
                assert result1 == "obo_access_token"
                assert mock_msal_class.call_count == 1  # MSAL app criado uma vez

                # Segunda chamada a obter_obo_token
                result2 = await obter_obo_token(user_token, scopes)
                assert result2 == "obo_access_token"
                assert (
                    mock_msal_class.call_count == 1
                )  # Ainda apenas uma criação (cache)

                # Verificar cache do _get_msal_app
                cache_info = _get_msal_app.cache_info()
                assert cache_info.hits == 1  # Segunda chamada foi hit
                assert cache_info.misses == 1  # Primeira chamada foi miss
