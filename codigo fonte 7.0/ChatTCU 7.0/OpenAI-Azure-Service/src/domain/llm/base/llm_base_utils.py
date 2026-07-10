import logging
from abc import ABC, abstractmethod

from google import genai
from google.api_core.exceptions import NotFound
from langchain_core.messages import AIMessage, HumanMessage

from src.domain.llm.callback.token_async_callback_handler import TokenStatsCallback
from src.domain.papel_enum import PapelEnum
from src.infrastructure.env import CHUNK_SIZE, MODELOS
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.util.format_utils import format_message_content

logger = logging.getLogger(__name__)

# de acordo com a openai aprox. 4 caracteres são 1 token
TOKENS_CHUNK_SIZE = int(CHUNK_SIZE / 4)


class ITokenizer(ABC):
    """Interface para truncadores de tokens."""

    @abstractmethod
    def truncate_prompt(
        self,
        prompt: str,
        msg_sistema: str,
        encoding,
        max_tokens: int,
        min_espaco_tokens_resposta: int,
        top_documentos: int = 0,
    ) -> str:
        """Trunca o prompt para caber dentro do limite de tokens."""
        pass


class VertexAITokenizer(ITokenizer):
    """Truncador de tokens usando Vertex AI."""

    def __init__(self, model: dict):
        # self.deployment_name = deployment_name
        self.model = model
        self.client = genai.Client(vertexai=True, location=model["regiao"])

    def _estimate_char_limit(
        self, current_text: str, current_tokens: int, target_tokens: int
    ) -> int:
        """Calcula o novo limite de caracteres baseado na densidade real de tokens do texto."""
        if current_tokens == 0:
            return 0

        # Calcula chars por token no texto atual
        chars_per_token = len(current_text) / current_tokens

        # Define o novo tamanho em caracteres (com margem de segurança de 5%)
        # A margem evita ter que fazer múltiplas requisições se a estimativa errar por pouco
        safe_margin = 0.95
        new_char_limit = int(target_tokens * chars_per_token * safe_margin)

        return new_char_limit

    def truncate_prompt(
        self,
        prompt,
        msg_sistema,
        encoding,
        max_tokens,
        min_espaco_tokens_resposta,
        top_documentos=0,
    ) -> str:
        try:
            num_wrap_tokens = 4
            num_reply_tokens = 2

            if encoding:
                len_sys = len(
                    encoding.encode(
                        PapelEnum.SYSTEM.name.lower()
                        if hasattr(PapelEnum, "name")
                        else "system"
                    )
                )
                len_msg = len(encoding.encode(msg_sistema))
                num_tokens_sistema = len_sys + len_msg + num_wrap_tokens
            else:
                # Fallback estimativo se encoding for None
                num_tokens_sistema = int(len(msg_sistema) / 3.5) + 10

            max_num_tokens_rag = TOKENS_CHUNK_SIZE * top_documentos

            limit_prompt = (
                max_tokens
                - num_tokens_sistema
                - num_wrap_tokens
                - num_reply_tokens
                - min_espaco_tokens_resposta
                - max_num_tokens_rag
            )

            # 1. Primeira verificação (API Call via google-genai)
            prompt_truncated = prompt
            response = self.client.models.count_tokens(
                model=self.model["deployment_name"], contents=prompt_truncated
            )
            token_count = response.total_tokens

            # Se já estiver dentro do limite, retorna imediatamente
            if token_count <= limit_prompt:
                logger.info(
                    Bcolors.string_bold_green(
                        f"(Vertex AI) Prompt dentro do limite: {token_count} tokens."
                    )
                )
                return prompt_truncated

            logger.info(
                Bcolors.string_with_bold_color(
                    Bcolors.WARNING,
                    f"(Vertex AI) Prompt excede limite: {token_count}/{limit_prompt} tokens. Iniciando truncamento otimizado.",
                )
            )

            # 2. Otimização Algorítmica (Evita o Loop While API Call)
            attempts = 0
            max_attempts = 3

            while token_count > limit_prompt and attempts < max_attempts:
                # Estima onde cortar a string
                new_char_limit = self._estimate_char_limit(
                    prompt_truncated, token_count, limit_prompt
                )

                # Corta o texto
                prompt_truncated = prompt_truncated[:new_char_limit]

                # Recalcula tokens (API Call via google-genai)
                response = self.client.models.count_tokens(
                    model=self.model["deployment_name"], contents=prompt_truncated
                )
                token_count = response.total_tokens
                attempts += 1

            # 3. Fallback final
            if token_count > limit_prompt:
                chars_to_remove = int((token_count - limit_prompt) * 4)
                prompt_truncated = prompt_truncated[: -(chars_to_remove + 10)]
                logger.warning(
                    Bcolors.string_with_bold_color(
                        Bcolors.WARNING,
                        "(Vertex AI) Truncamento agressivo final aplicado.",
                    )
                )

            logger.info(
                Bcolors.string_bold_green(
                    f"(Vertex AI) Truncado: {token_count} tokens finais."
                )
            )
            return prompt_truncated
        except NotFound as e:
            logger.error(
                Bcolors.string_bold_red(f"Erro ao truncar prompt com Vertex AI: {e}")
            )

            try:
                logger.warning(
                    Bcolors.string_with_bold_color(
                        Bcolors.WARNING,
                        f"Truncando prompt como modelo {MODELOS['Gemini 2.5 Pro']['deployment_name']}",
                    )
                )

                self.model = MODELOS["Gemini 2.5 Pro"]
                return self.truncate_prompt(
                    prompt,
                    msg_sistema,
                    encoding,
                    max_tokens,
                    min_espaco_tokens_resposta,
                    top_documentos,
                )
            except Exception as e_fallback:
                logger.error(
                    Bcolors.string_bold_red(
                        f"Falha fatal no fallback de truncamento: {e_fallback}"
                    )
                )
                return prompt[: int(limit_prompt * 3)]
        except Exception as e:
            logger.error(
                Bcolors.string_bold_red(f"Erro inesperado no truncamento: {e}")
            )
            # Retorno de segurança
            return prompt[:CHUNK_SIZE]


class TiktokenTokenizer(ITokenizer):
    """Truncador de tokens usando Tiktoken."""

    def truncate_prompt(
        self,
        prompt,
        msg_sistema,
        encoding,
        max_tokens,
        min_espaco_tokens_resposta,
        top_documentos=0,
    ) -> str:
        num_wrap_tokens = 4
        num_reply_tokens = 2

        num_tokens_sistema = (
            len(encoding.encode(PapelEnum.SYSTEM.name.lower()))
            + len(encoding.encode(msg_sistema))
            + num_wrap_tokens
        )

        max_num_tokens_rag = TOKENS_CHUNK_SIZE * top_documentos

        # print(f"\n\nMax tokens RAG: {max_num_tokens_rag}\n\n")

        limit_prompt = (
            max_tokens
            - num_tokens_sistema
            - num_wrap_tokens
            - num_reply_tokens
            - min_espaco_tokens_resposta
            - max_num_tokens_rag
        )

        logger.info(f"\n\nLimit prompt: {limit_prompt}\n\n")

        logger.info(
            f"Quantidade de tokens do prompt total: {len(encoding.encode(prompt))}"
        )
        logger.info(
            f"Quantidade de tokens do prompt limitado: {len(encoding.encode(prompt)[:limit_prompt])}"
        )

        prompt_truncated = encoding.decode(encoding.encode(prompt)[:limit_prompt])

        # logger.info(f"Truncado (Tiktoken): {prompt_truncated}")
        return prompt_truncated


class LLMBaseUtils(ABC):
    @staticmethod
    def _num_tokens_from_messages(mensagens, encoding):
        """Returns the number of tokens used by a list of messages, including image URLs."""
        num_tokens = 0
        for message in mensagens:
            num_tokens += 4

            for key, value in message.items():
                if isinstance(value, str):
                    num_tokens += len(encoding.encode(value))
                elif isinstance(value, dict) and "image_url" in value:
                    num_tokens += 1
                    logger.info(f"Image URL found: {value['image_url']}")

                if key == "name":
                    num_tokens += -1

        num_tokens += 2
        return num_tokens

    @staticmethod
    def _get_tokenizer(llm_model, encoding):
        if llm_model.get("fornecedora") in ["VERTEXAI"]:
            return VertexAITokenizer(model=llm_model)

        return TiktokenTokenizer()

    @staticmethod
    def truncar_prompt(
        prompt,
        msg_sistema,
        encoding,
        max_tokens,
        min_espaco_tokens_resposta,
        llm_model,
        top_documentos=0,
        use_truncation=True,
    ):
        # # Retorna o prompt original sem truncagem
        if not use_truncation:
            logger.info("Prompt não está sendo Truncado...")
            return prompt

        tokenizer = LLMBaseUtils._get_tokenizer(llm_model, encoding)
        return tokenizer.truncate_prompt(
            prompt,
            msg_sistema,
            encoding,
            max_tokens,
            min_espaco_tokens_resposta,
            top_documentos,
        )

    @staticmethod
    def truncar_historico(
        mensagem_usuario,
        msg_sistema,
        historico,
        encoding,
        max_tokens,
        min_espaco_tokens_resposta,
        use_truncation,
    ):
        ## Retorna o histórico original sem truncagem
        if not use_truncation:
            logger.info("Histórico não está sendo Truncado...")
            return historico
        logger.info("Truncando histórico...")
        base_index = 1

        def num_tokens_in_historico():
            return LLMBaseUtils._num_tokens_from_messages(
                [{"role": PapelEnum.SYSTEM.name.lower(), "content": msg_sistema}]
                + historico
                + [{"role": PapelEnum.USER.name.lower(), "content": mensagem_usuario}],
                encoding,
            )

        while num_tokens_in_historico() + min_espaco_tokens_resposta > max_tokens:
            if base_index >= len(historico):
                break

            historico = historico[base_index:]

    @staticmethod
    def tratar_historico(user_prefix, assistant_prefix, msg_sufix, historico):
        # para cod antigo
        result_str = ""

        for registro in historico:
            prefix = user_prefix if registro["role"] == "user" else assistant_prefix
            content = registro["content"]
            if isinstance(content, list):
                content = "".join(
                    [item.get("text", "") for item in content if isinstance(item, dict)]
                )
            result_str += prefix + content + msg_sufix

        # para cod novo
        result = []

        for registro in historico:
            msg = None
            if registro["role"] == "user":
                msg = HumanMessage(content=format_message_content(registro["content"]))
            else:
                msg = AIMessage(content=format_message_content(registro["content"]))

            result.append(msg)
        return result, result_str

    @staticmethod
    def _retornar_callback_contador_tokens(callbacks: list):
        """
        Retorna o primeiro callback do tipo TokenStatsCallback presente na lista de callbacks.

        Esta função percorre a lista de callbacks fornecida e retorna o primeiro objeto
        que seja uma instância da classe TokenStatsCallback. Caso nenhum objeto do tipo
        seja encontrado, retorna None.

        Args:
            callbacks (list): Lista de callbacks a ser verificada.

        Returns:
            TokenStatsCallback | None: O primeiro objeto do tipo TokenStatsCallback encontrado na lista,
            ou None caso nenhum seja encontrado.
        """
        return next(
            (cb for cb in callbacks if isinstance(cb, TokenStatsCallback)), None
        )
