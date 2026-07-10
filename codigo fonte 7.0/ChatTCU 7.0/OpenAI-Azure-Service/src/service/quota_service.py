import json
import logging

import aiohttp

from src.conf.env import get_configs
from src.exceptions import QuotaException
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

configs = get_configs()
logger = logging.getLogger(__name__)


async def verify_quota(modelo, login: str):
    # invoca o serviço de quota para verificar se a quota de uso do modelo foi atingida
    if modelo and modelo.lower().startswith("claude"):
        response = await get_quota(login.upper())
        amount = response["Amount"]

        if amount in (0, "0"):
            logger.error(
                Bcolors.string_bold_red(f">>> {login} - Quota de Claude atingida. <<<")
            )
            raise QuotaException("Quota para uso do modelo selecionado foi atingida.")

    if modelo and modelo.lower().startswith("gemini"):
        response = await get_quota(login.upper())
        amount = response["Amount"]

        if amount in (0, "0"):
            logger.error(
                Bcolors.string_bold_red(f">>> {login} - Quota de Gemini atingida. <<<")
            )
            raise QuotaException("Quota para uso do modelo selecionado foi atingida.")


async def get_quota(user_account: str):
    quota_url = configs.QUOTA_GET_URL
    quota_query_key = configs.QUOTA_QUERY_KEY.get_secret_value()

    headers = {"x-functions-key": quota_query_key}

    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession(raise_for_status=True) as session:
        async with session.get(
            f"{quota_url}/{user_account.upper()}", headers=headers, timeout=timeout
        ) as response:
            if response.status == 200:
                logger.info("Request was successful.")
                response_text = await response.text()
                logger.info(f"Response data: {response_text}")
            else:
                logger.info("Request failed.")
                logger.info(f"Status code: {response.status}")
                response_text = await response.text()
                logger.info(f"Response data: {response_text}")

            return await response.json()


async def update_quota(user_account: str, chatgpt_input, resposta, model):
    quota_url = configs.QUOTA_UPDATE_URL
    quota_query_key = configs.QUOTA_QUERY_KEY.get_secret_value()

    headers = {
        "x-functions-key": quota_query_key,
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
        "Connection": "keep-alive",
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
    }

    resposta = json.dumps({"model": model, "resposta": resposta}, ensure_ascii=False)

    json_payload = {
        "SubscriptionKey": user_account.upper(),
        "prompt": str(chatgpt_input),
        "responseBody": str(resposta),
    }

    async with aiohttp.ClientSession(raise_for_status=True) as session:
        async with session.post(
            quota_url, headers=headers, json=json_payload
        ) as response:
            if response.status == 200:
                logger.info("Quota Update Request was successful.")

                response_text = await response.text()

                logger.info(f"Response data: {response_text}")
                return {"status": "success"}

            logger.error("Quota Update Request failed.")
            logger.error(f"Status code: {response.status}")

            response_text = await response.text()

            logger.error(f"Response data: {response_text}")
            return {"status": "error"}
