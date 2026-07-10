import logging
from abc import ABC, abstractmethod
from datetime import datetime

from fastapi.responses import StreamingResponse

from src.domain.llm.base.llm_base_elasticsearch import LLMBaseElasticSearch
from src.domain.llm.callback.chat_async_iterator_callback_handler import (
    ChatAsyncIteratorCallbackHandler,
)
from src.domain.llm.tools.image_handler import base64_to_blob_name
from src.domain.mensagem import Mensagem
from src.domain.papel_enum import PapelEnum
from src.domain.schemas import ChatGptInput
from src.infrastructure.env import MODELOS

logger = logging.getLogger(__name__)


class LLMBaseOperations(ABC):
    def __init__(self, **kwargs) -> None:
        self.msg = None
        self.msg1 = None
        self.msg2 = None
        self.callback = None
        self.modelo = None
        self.historico = []
        self.kwargs = kwargs

    @abstractmethod
    async def _get_response_by_streaming(self, chatinput: ChatGptInput, titulo: str):
        pass

    async def _registrar_mensagens(self, chat_id: str, chatinput: ChatGptInput):
        logger.info(">> Registrando as mensagens")

        data_hora_atual = datetime.now()
        images_hash = []

        for img in chatinput.imagens:
            # Use await
            images_hash.append(await base64_to_blob_name(img))

        modelo_utilizado = MODELOS.get(chatinput.parametro_modelo_llm, None)

        if modelo_utilizado is not None:
            modelo_utilizado = modelo_utilizado["display_name"]

        self.msg1 = Mensagem(
            chat_id=chat_id,
            conteudo=chatinput.prompt_usuario,
            data_envio=data_hora_atual,
            papel=PapelEnum.USER,
            codigo=self._gerar_codigo_mensagem(
                chat_id=chat_id,
                historico=self.historico,
                data_hora_atual=data_hora_atual,
                index=2,
            ),
            arquivos_selecionados=chatinput.arquivos_selecionados,
            arquivos_selecionados_prontos=chatinput.arquivos_selecionados_prontos,
            especialista_utilizado=chatinput.tool_selecionada,
            parametro_modelo_llm=modelo_utilizado,
            imagens=images_hash,
            arquivos_busca=self.msg.arquivos_busca,
        )

        self.msg2 = Mensagem(
            chat_id=chat_id,
            conteudo="",
            data_envio=data_hora_atual,
            papel=PapelEnum.ASSISTANT,
            codigo=self._gerar_codigo_mensagem(
                chat_id=chat_id,
                historico=self.historico,
                data_hora_atual=data_hora_atual,
                index=3,
            ),
            parametro_modelo_llm=modelo_utilizado,
            parametro_versao_modelo_llm=self.modelo["version"],
            arquivos_selecionados=chatinput.arquivos_selecionados,
            arquivos_selecionados_prontos=chatinput.arquivos_selecionados_prontos,
            especialista_utilizado=chatinput.tool_selecionada,
            arquivos_busca=self.msg.arquivos_busca,
        )

        self.callback = ChatAsyncIteratorCallbackHandler(
            chat_id,
            [self.msg, self.msg1, self.msg2],
            LLMBaseElasticSearch.adicionar_mensagens,
            self.modelo,
        )

    def _gerar_codigo_mensagem(self, chat_id, historico, data_hora_atual, index):
        return (
            f"c_{chat_id}_"
            + f"{data_hora_atual.strftime('%Y%m%d%H%M')}_"
            + f"{len(historico) + index}"
        )

    def _enviar_resposta_por_stream(self, chatinput, titulo):
        logger.info(">> Enviando resposta por stream!")

        return StreamingResponse(
            self._get_response_by_streaming(chatinput=chatinput, titulo=titulo),
            media_type="text/event-stream",
            headers={
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            },
        )
