import asyncio
import base64
import logging
import mimetypes
import uuid
from datetime import datetime
from typing import List, Literal, Optional

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from src.domain.enum.tasks_paralelas_core_enum import TasksParalelasCoreEnum
from src.domain.llm.base.llm_base_elasticsearch import LLMBaseElasticSearch
from src.domain.llm.callback.chat_async_iterator_callback_handler import (
    ChatAsyncIteratorCallbackHandler,
)
from src.domain.llm.tools.image_handler import (
    base64_to_blob_name,
)
from src.domain.mensagem import Mensagem
from src.domain.papel_enum import PapelEnum
from src.domain.schemas import ChatGptInput
from src.infrastructure.env import MODELOS
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedToken
from src.messaging.chatstop import ChatStop
from src.util.sagas.saga_maestro import SagaMaestro
from src.util.sagas.saga_step import SagaStep

logger = logging.getLogger(__name__)

# singleton
chat_stop = ChatStop()


class Part(BaseModel):
    text: Optional[str] = None
    image_base64: Optional[str] = None
    mime_type: Optional[str] = None
    image_url: Optional[str] = None


class Content(BaseModel):
    role: Literal["user", "model"]
    parts: List[Part]


class GenerationConfig(BaseModel):
    temperature: Optional[float] = 1
    maxOutputTokens: Optional[int] = 65535
    stream: Optional[bool] = False
    reasoning: Optional[Literal["none", "basic", "advanced"]] = "none"
    show_reasoning: Optional[bool] = False


class GeminiInput(BaseModel):
    model: str = Field(..., json_schema_extra={"example": "gemini-2.5-pro"})
    contents: List[Content]
    generationConfig: Optional[GenerationConfig] = None


class GalileuAuditService:
    def __init__(
        self,
        chatinput: GeminiInput,
        token: DecodedToken,
        chat_id: Optional[str] = None,
        app_origem: Optional[str] = None,
        sagas_maestro: Optional[SagaMaestro] = None,
        **kwargs,
    ):
        self.project_id = "gcp-tcu-chattcu-sandbox"
        self.location = "us-central1"
        self.chatinput = chatinput
        self.token = token
        self.chat_id = chat_id
        self.app_origem = app_origem
        self.agent_id = None
        self.historico = []
        self.chatinput_gpt = None
        self.msg = None
        self.msg1 = None
        self.msg2 = None
        self.callback = None
        self.modelo = None
        self.sagas_maestro = sagas_maestro or SagaMaestro(
            correlacao_id=str(uuid.uuid4()),
            chat_stop=chat_stop,
        )

    async def verify_and_create_chat(self):
        self.historico = []
        titulo_deterministico = ""

        # Converter GeminiInput para ChatGptInput
        prompt_usuario = ""
        for content in self.chatinput.contents:
            if content.role == "user":
                for part in content.parts:
                    if part.text:
                        prompt_usuario += part.text + "\n"

        self.chatinput_gpt = ChatGptInput(
            prompt_usuario=prompt_usuario.strip() or " ",
            prompt_sistema="",
            arquivos_selecionados=[],
            arquivos_selecionados_prontos=[],
            parametro_modelo_llm=self.chatinput.model,
            stream=self.chatinput.generationConfig.stream
            if self.chatinput.generationConfig
            else False,
            temperature=self.chatinput.generationConfig.temperature
            if self.chatinput.generationConfig
            else 0,
            tool_selecionada=None,
            top_p=0.95,
            top_documentos=15,
            correlacao_chamada_id=None,
            imagens=[],
            permitir_truncamento=True,
            thread_id_checkpoint=None,
            metadados=None,
            busca_web=False,
            raciocinio=True,
            output_schema=None,
        )

        (
            chat_id,
            _titulo_deterministico,
            saga_step_inferir_titulo,
        ) = await LLMBaseElasticSearch.criar_novo_chat_com_input(
            chatinput=self.chatinput_gpt,
            id_agente=self.agent_id.lower() if self.agent_id else "",
            app_origem=self.app_origem or "",
            token_usr=self.token,
        )
        titulo_deterministico = _titulo_deterministico
        self.chat_id = chat_id
        if saga_step_inferir_titulo:
            await self.sagas_maestro.add_step_e_registra_chatstop(
                saga_step_inferir_titulo
            )
        return titulo_deterministico

    async def _saga_compensation_verify_and_create_chat(self):
        logger.warning(
            Bcolors.string_bold_orange(
                "Iniciando compensação da etapa de verificação e criação de chat."
            )
        )
        if self.chat_id:
            if self.msg2:
                self.msg2.conteudo = "**cancelado pelo usuário**"
                await LLMBaseElasticSearch.adicionar_mensagens(
                    self.chat_id, [self.msg, self.msg1, self.msg2]
                )

        logger.warning(
            Bcolors.string_bold_orange(
                "Compensação da etapa de verificação e criação de chat concluída."
            )
        )

    async def _registrar_mensagens(self, chat_id: str, chatinput: ChatGptInput):
        logger.info(">> Registrando as mensagens")

        data_hora_atual = datetime.now()
        images_hash = []

        if hasattr(chatinput, "imagens") and chatinput.imagens:
            for img in chatinput.imagens:
                if img:
                    images_hash.append(await base64_to_blob_name(img))

        # Obter infos do modelo
        modelo_key = chatinput.parametro_modelo_llm or ""
        modelo_config = MODELOS.get(modelo_key)

        display_name = (
            modelo_config.get("display_name") if modelo_config else modelo_key
        )
        version = modelo_config.get("version") if modelo_config else "latest"
        self.modelo = modelo_config or {
            "version": version,
            "display_name": display_name,
        }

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
            especialista_utilizado=getattr(chatinput, "tool_selecionada", None),
            parametro_modelo_llm=display_name,
            imagens=images_hash,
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
            parametro_modelo_llm=display_name,
            parametro_versao_modelo_llm=version,
            especialista_utilizado=getattr(chatinput, "tool_selecionada", None),
        )

        self.callback = ChatAsyncIteratorCallbackHandler(
            chat_id,
            [self.msg1, self.msg2],
            LLMBaseElasticSearch.adicionar_mensagens,
            self.modelo,
        )

    def _gerar_codigo_mensagem(self, chat_id: str, historico, data_hora_atual, index):
        return (
            f"c_{chat_id}_"
            + f"{data_hora_atual.strftime('%Y%m%d%H%M')}_"
            + f"{len(historico) + index}"
        )

    async def generate_content(self, gemini_input: GeminiInput):
        client = genai.Client(
            vertexai=True,
            project=self.project_id,
            location=self.location,
        )
        model = gemini_input.model

        await self.sagas_maestro.executa_e_registra_step_bloqueante(
            SagaStep(
                name=TasksParalelasCoreEnum.VERIFY_AND_CREATE_CHAT.value,
                method_target=self.verify_and_create_chat,
                compensation=self._saga_compensation_verify_and_create_chat,
            )
        )

        await self._registrar_mensagens(
            chat_id=self.chat_id or "", chatinput=self.chatinput_gpt
        )

        contents = []
        for content in gemini_input.contents:
            parts = []
            for part in content.parts:
                if part.text:
                    parts.append(types.Part.from_text(text=part.text))

                if part.image_base64:
                    image_bytes = base64.b64decode(part.image_base64)

                    m_type = part.mime_type
                    if not m_type:
                        m_type = "image/png"

                    parts.append(
                        types.Part.from_bytes(data=image_bytes, mime_type=m_type)
                    )

                if part.image_url:
                    m_type = self._get_mime_type(part)

                    parts.append(
                        types.Part.from_uri(file_uri=part.image_url, mime_type=m_type)
                    )

            contents.append(types.Content(role=content.role, parts=parts))

        config = None
        if gemini_input.generationConfig:
            config = types.GenerateContentConfig(
                temperature=gemini_input.generationConfig.temperature,
                max_output_tokens=gemini_input.generationConfig.maxOutputTokens,
            )
        else:
            config = types.GenerateContentConfig(max_output_tokens=8192)

        try:
            if gemini_input.generationConfig and gemini_input.generationConfig.stream:
                stream_response = client.models.generate_content_stream(
                    model=model, contents=contents, config=config
                )

                async def generator(cl):
                    try:
                        for chunk in stream_response:
                            text_chunk = chunk.text or ""
                            # Atualiza o callback com o novo token
                            if self.callback:
                                await self.callback.on_llm_new_token(text_chunk)
                            yield chunk.model_dump_json() + "\n"

                        # Finaliza o callback
                        if self.callback:
                            from langchain_core.outputs import Generation, LLMResult

                            dummy_result = LLMResult(
                                generations=[[Generation(text=self.callback.acumulado)]]
                            )
                            await self.callback.on_llm_end(dummy_result)

                    except Exception as exc:
                        logger.error(f"Erro durante a iteração do stream: {exc}")
                        yield f"[ERROR_STREAM] {str(exc)}\n"

                return generator(client)

            else:
                loop = asyncio.get_event_loop()

                def call_sdk(cl):
                    return cl.models.generate_content(
                        model=model, contents=contents, config=config
                    )

                response = await loop.run_in_executor(None, call_sdk, client)

                # Registrar resposta final
                if response and response.text and self.chat_id:
                    self.msg2.conteudo = response.text
                    await LLMBaseElasticSearch.adicionar_mensagens(
                        self.chat_id, [self.msg1, self.msg2]
                    )

                return response.model_dump()

        except Exception as e:
            logger.error(f"Erro: {e}")

            if gemini_input.generationConfig and gemini_input.generationConfig.stream:

                async def error_gen():
                    yield f"[ERROR] {str(e)}"

                return error_gen()
            else:
                return {"status": "error", "message": str(e)}

    def _get_mime_type(self, part: Part) -> str:
        if part.mime_type:
            return part.mime_type

        if part.image_url:
            m_type, _ = mimetypes.guess_type(part.image_url)
            if m_type:
                return m_type

            url_lower = part.image_url.lower()
            if url_lower.endswith(".jpg") or url_lower.endswith(".jpeg"):
                return "image/jpeg"
            elif url_lower.endswith(".webp"):
                return "image/webp"
            elif url_lower.endswith(".heic"):
                return "image/heic"
            elif url_lower.endswith(".heif"):
                return "image/heif"

        return "image/png"
