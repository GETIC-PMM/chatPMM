import json
import traceback

import httpx

from src.conf.env import _PROFILE
from src.domain.schemas import ChatInput
from src.infrastructure.realtimeaudio.util_realtime import Bcolors


class BenchmarkRequests:
    @staticmethod
    async def _fazer_requisicao(
        client: httpx.AsyncClient, chat_input: ChatInput, headers: dict
    ):
        try:
            headers["Accept"] = "application/json"
            headers["Content-Type"] = "application/json"
            headers["X-Client-App"] = "chat-tcu-playground"

            if _PROFILE == "prod":
                url = "http://chat-tcu.producao.rancher.tcu.gov.br/api/v2/chats/"
            else:
                url = "http://localhost:3030/api/v2/chats/"

            response = await client.post(
                url,
                json=chat_input.model_dump(),
                headers=headers,
                timeout=60 * 7,
            )
            response.raise_for_status()

            if not response.content:
                return "Erro: Resposta vazia do servidor."

            # está retornando b'' no content...
            text_content = await response.aread()
            data_lines = [
                line
                for line in text_content.decode("utf-8").split("\n")
                if line.startswith("data:")
            ]

            if not data_lines:
                return "Erro: Nenhuma linha de dados encontrada na resposta."

            resposta_llm = None
            print(f"data_lines: {data_lines}")
            for line in reversed(data_lines):
                try:
                    json_str = line[len("data: ") :]
                    print(f"json_str: {json_str}")
                    chunk = json.loads(json_str)
                    if chunk.get("type_msg") == "CHAT_CONTENT":
                        resposta_llm = chunk.get("content", "")
                        break
                except json.JSONDecodeError:
                    continue

            Bcolors.print_bold_pink(f"Resposta LLM: {resposta_llm}")
            return resposta_llm
        except httpx.HTTPStatusError as e:
            traceback.print_exc()
            return f"Erro na requisição: {e.response.status_code} - {e.response.text}"
        except Exception as e:
            traceback.print_exc()
            return f"Ocorreu um erro: {str(e)}"
