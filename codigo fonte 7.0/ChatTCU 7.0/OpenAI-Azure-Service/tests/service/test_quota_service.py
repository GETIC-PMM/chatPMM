from unittest.mock import AsyncMock, patch

import pytest
from aiohttp import ClientResponseError
from aioresponses import aioresponses

from src.conf.env import get_configs
from src.exceptions import QuotaException
from src.service.quota_service import get_quota, update_quota, verify_quota

configs = get_configs()


class TestQuotaService:
    @pytest.mark.asyncio
    async def test_get_quota_success(self):
        user_account = "user123"
        quota_url = configs.QUOTA_GET_URL
        quota_query_key = configs.QUOTA_QUERY_KEY.get_secret_value()

        expected_response = {"quota": 100}

        with aioresponses() as m:
            m.get(
                f"{quota_url}/{user_account.upper()}",
                payload=expected_response,
                status=200,
                headers={"x-functions-key": quota_query_key},
            )

            result = await get_quota(user_account)

        assert result == expected_response

    @pytest.mark.asyncio
    async def test_get_quota_failure(self):
        user_account = "user123"
        quota_url = configs.QUOTA_GET_URL
        quota_query_key = configs.QUOTA_QUERY_KEY.get_secret_value()

        with aioresponses() as m:
            m.get(
                f"{quota_url}/{user_account.upper()}",
                status=500,
                headers={"x-functions-key": quota_query_key},
            )

            try:
                result = await get_quota(user_account)
            except ClientResponseError as e:
                assert e.status == 500
                assert e.message == "Internal Server Error"
            else:
                pytest.fail("ClientResponseError not raised")

    @pytest.mark.asyncio
    async def test_update_quota_success(self):
        user_account = "user123"
        chatgpt_input = "Qual é a sua cota?"
        resposta = "A cota é de 100."
        model = "gpt-4"
        update_url = configs.QUOTA_UPDATE_URL
        quota_query_key = configs.QUOTA_QUERY_KEY.get_secret_value()

        expected_response = {"status": "success"}

        with aioresponses() as m:
            m.post(
                update_url,
                payload=expected_response,
                status=200,
                headers={
                    "x-functions-key": quota_query_key,
                    "Content-Type": "application/json",
                },
            )

            result = await update_quota(user_account, chatgpt_input, resposta, model)

        assert result == expected_response

    @pytest.mark.asyncio
    async def test_update_quota_failure(self):
        user_account = "user123"
        chatgpt_input = "Qual é a sua cota?"
        resposta = "A cota é de 100."
        model = "gpt-4"
        update_url = configs.QUOTA_UPDATE_URL
        quota_query_key = configs.QUOTA_QUERY_KEY.get_secret_value()

        with aioresponses() as m:
            m.post(
                update_url,
                status=500,
                headers={
                    "x-functions-key": quota_query_key,
                    "Content-Type": "application/json",
                },
            )

            try:
                result = await update_quota(
                    user_account, chatgpt_input, resposta, model
                )
            except ClientResponseError as e:
                assert e.status == 500
                assert e.message == "Internal Server Error"
            else:
                pytest.fail("ClientResponseError not raised")

    @pytest.mark.asyncio
    @patch("src.service.quota_service.get_quota", new_callable=AsyncMock)
    async def test_verify_quota_claude_quota_atingida(self, mock_get_quota):
        """
        Testa se a função `verify_quota` levanta uma exceção quando a quota de Claude é atingida.
        """
        mock_get_quota.return_value = {"Amount": 0}

        with pytest.raises(
            QuotaException, match="Quota para uso do modelo selecionado foi atingida."
        ):
            await verify_quota(modelo="Claude-v1", login="teste")

    @pytest.mark.asyncio
    @patch("src.service.quota_service.get_quota", new_callable=AsyncMock)
    async def test_verify_quota_gemini_quota_atingida(self, mock_get_quota):
        """
        Testa se a função `verify_quota` levanta uma exceção quando a quota de Gemini é atingida.
        """
        mock_get_quota.return_value = {"Amount": 0}

        with pytest.raises(
            QuotaException, match="Quota para uso do modelo selecionado foi atingida."
        ):
            await verify_quota(modelo="Gemini-v1", login="teste")


@pytest.mark.asyncio
@patch("aiohttp.ClientSession.get")
async def test_get_quota_else_block(mock_get):
    # Mock da resposta com status diferente de 200
    mock_response = AsyncMock()
    mock_response.__aenter__.return_value = mock_response
    mock_response.status = 400
    mock_response.text = AsyncMock(return_value="Erro no serviço de quota")
    mock_response.json = AsyncMock(return_value={"Amount": 0})

    mock_get.return_value.__aenter__.return_value = mock_response

    result = await get_quota("user123")
    assert result == {"Amount": 0}


@pytest.mark.asyncio
@patch("aiohttp.ClientSession.post")
async def test_update_quota_else_block(mock_post):
    # Mock da resposta com status diferente de 200
    mock_response = AsyncMock()
    mock_response.__aenter__.return_value = mock_response
    mock_response.status = 400
    mock_response.text = AsyncMock(return_value="Erro ao atualizar quota")

    mock_post.return_value.__aenter__.return_value = mock_response

    result = await update_quota("user123", "prompt", "resposta", "gpt-4")
    assert result == {"status": "error"}
