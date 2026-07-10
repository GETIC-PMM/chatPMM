from typing import AsyncGenerator, Dict

from opentelemetry import trace

from src.infrastructure.env import GABI_PROMPTS_FUNCTIONS as PROMPTS_FUNCTIONS

tracer = trace.get_tracer(__name__)


class PromptGenerator:
    @tracer.start_as_current_span("__init__PromptGenerator")
    def __init__(self, tipo_media: str):
        self.type_of_media = tipo_media  ## tipo_media pode ser "geral" ou "reuniao"

    def get_size_of(self):
        if self.type_of_media not in PROMPTS_FUNCTIONS:
            raise ValueError(
                f"Invalid media type: {self.type_of_media}. "
                + f"Valid types are: {', '.join(PROMPTS_FUNCTIONS.keys())}"
            )

        return len(PROMPTS_FUNCTIONS[self.type_of_media])

    def get_prompts_and_functions(self) -> Dict[str, str]:
        if self.type_of_media not in PROMPTS_FUNCTIONS:
            raise ValueError(
                f"Invalid media type: {self.type_of_media}. "
                + f"Valid types are: {', '.join(PROMPTS_FUNCTIONS.keys())}"
            )

        return PROMPTS_FUNCTIONS[self.type_of_media]

    @tracer.start_as_current_span("get_async_generator_prompts_and_functions")
    async def get_async_generator_prompts_and_functions(
        self,
    ) -> AsyncGenerator[Dict[str, str], None]:
        if self.type_of_media not in PROMPTS_FUNCTIONS:
            raise ValueError(
                f"Invalid media type: {self.type_of_media}. "
                + f"Valid types are: {', '.join(PROMPTS_FUNCTIONS.keys())}"
            )

        for pf in PROMPTS_FUNCTIONS[self.type_of_media]:
            yield pf
