import asyncio
import logging

# import ssl
import traceback
from typing import Awaitable, List

from langchain.agents import AgentExecutor
from langchain_community.callbacks import OpenAICallbackHandler
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.language_models import BaseChatModel
from langchain_core.messages.base import BaseMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from src.domain.schemas import ChatGptInput

# from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.messaging.chatstop import ChatStop

logger = logging.getLogger(__name__)
chat_stop = ChatStop()


class StreamProcessUtils:
    async def _wrap_done(self, function: Awaitable, event: asyncio.Event):
        """Wrap an awaitable with a event to signal when it's done or an exception is raised."""
        try:
            # certify = ssl.get_server_certificate(
            #     ("bedrock-runtime.us-east-1.amazonaws.com", 443)
            # )
            # Bcolors.print_bold_green(certify)
            await function
        except Exception as error:
            if isinstance(error, TimeoutError) or getattr(error, "code", None) == 408:
                logger.error(
                    "Estamos enfrentando temporariamente problema de conexão com o modelo selecionado. "
                    "Estamos trabalhando para restabelecer o serviço."
                )
                raise asyncio.TimeoutError("Timeout ao se comunicar com o modelo.")
            else:
                logger.error(f"Caught exception: {error}")
            traceback.print_exc()
            raise error
        finally:
            event.set()

    async def handle_events(
        self,
        prompt: ChatPromptTemplate,
        chatinput: str,
        historico: List[BaseMessage],
        llm: BaseChatModel,
    ):
        chain = prompt | llm | StrOutputParser()

        chain = chain.with_config(verbose=True)

        entrada = {"input": chatinput}

        if historico:
            entrada["chat_history"] = historico

        ## para funcionar o streaming. já tentei remover o loop e quebrou a aplicação
        async for event in chain.astream_events(
            entrada,
            version="v2",
        ):
            kind = event["event"]

            if kind == "on_llm_start":
                print("O modelo começou a responder.")

            elif kind == "on_llm_end":
                print("Resposta completa:")

    def _get_task_llm(
        self,
        llm: BaseChatModel,
        prompt: ChatPromptTemplate,
        chatinput: ChatGptInput,
        historico: List[BaseMessage],
        callback: BaseCallbackHandler,
    ):
        entrada = {"input": chatinput.prompt_usuario}

        if historico:
            entrada["chat_history"] = historico

        promptstr = prompt.format(**entrada)

        if hasattr(callback, "set_prompt"):
            callback.set_prompt(promptstr)

        task = asyncio.create_task(
            self._wrap_done(
                self.handle_events(prompt, chatinput.prompt_usuario, historico, llm),
                callback.done,
            ),
            name=f"legado_get_task_llm-{chatinput.correlacao_chamada_id}",
        )

        asyncio.create_task(
            chat_stop.registra_task(chatinput.correlacao_chamada_id, task)
        )
        return task

    def get_task_llm(
        self,
        llm: BaseChatModel,
        prompt: ChatPromptTemplate,
        chatinput: ChatGptInput,
        historico: List[BaseMessage],
        callback: BaseCallbackHandler,
    ):
        return self._get_task_llm(
            llm,
            prompt,
            chatinput,
            historico,
            callback,
        )

    def _get_task_executor(
        self,
        executor: AgentExecutor,
        prompt: ChatPromptTemplate,
        chatinput: ChatGptInput,
        historico: List[BaseMessage],
        callback: OpenAICallbackHandler,
    ):
        entrada = {"input": chatinput.prompt_usuario}

        if chatinput.imagens:
            image_urls = []

            for img in chatinput.imagens:
                image_urls.append({"url": f"data:image/jpeg;base64,{img}"})

            entrada["image_urls"] = image_urls

        if historico:
            entrada["chat_history"] = historico

        promptstr = prompt.format(**entrada)

        if hasattr(callback, "set_prompt"):
            callback.set_prompt(promptstr)

        task = asyncio.create_task(
            self._wrap_done(
                executor.ainvoke(entrada),
                callback.done,
            ),
            name=f"legado_get_task_executor-{chatinput.correlacao_chamada_id}",
        )

        asyncio.create_task(
            chat_stop.registra_task(chatinput.correlacao_chamada_id, task)
        )

        return task

    def get_task_executor(
        self,
        executor: AgentExecutor,
        prompt: ChatPromptTemplate,
        chatinput: ChatGptInput,
        historico: List[BaseMessage],
        callback: OpenAICallbackHandler,
    ):
        return self._get_task_executor(
            executor,
            prompt,
            chatinput,
            historico,
            callback,
        )
