import logging

from langchain.schema import LLMResult

logger = logging.getLogger(__name__)


class ChatTCUBaseCallbackHandler:
    def _extrair_reasoning_content(self, content_list):
        reasoning_content = ""
        for block in content_list:
            if isinstance(block, dict):
                if block["type"] == "reasoning_content":
                    reasoning_content += block.get("reasoning_content", {}).get(
                        "text", ""
                    )

                if block["type"] == "thinking":
                    reasoning_content += "\n" + block.get("thinking", "")

        return reasoning_content if len(reasoning_content) > 0 else None

    def _extrair_reasoning(self, response: LLMResult) -> str | None:
        reasonig = ""
        if response and response.generations and response.generations[0]:
            generation = response.generations[0][0]
            if hasattr(generation, "message") and hasattr(
                generation.message, "content"
            ):
                for item in generation.message.content:
                    if "reasoning_content" in item:
                        reasonig += "\n" + item["reasoning_content"]["text"]

                    if "thinking" in item:
                        reasonig += "\n" + item["thinking"]
        return reasonig if reasonig else None

    async def _get_stop_reason(self, response: LLMResult) -> str | None:
        if response and response.generations and response.generations[0]:
            generation = response.generations[0][0]

        # Bcolors.print_bold_color(Bcolors.WARNING, f">> Generation para extrair stop reason: {generation}")

        if hasattr(generation, "message") and hasattr(
            generation.message, "response_metadata"
        ):
            response_metadata = generation.message.response_metadata
            return response_metadata.get("stopReason") or response_metadata.get(
                "finish_reason"
            )
        return None
