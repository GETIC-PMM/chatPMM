from unittest.mock import MagicMock, Mock, patch

import pytest
from langchain_core.outputs import LLMResult

from src.domain.llm.callback.token_async_callback_handler import (
    TokenStatsCallback,
    token_cache,
    token_cache_count,
)
from src.domain.schemas import ChatTokenResponse


@pytest.fixture(autouse=True)
def clear_caches():
    token_cache.clear()
    token_cache_count.clear()
    yield
    token_cache.clear()
    token_cache_count.clear()


@pytest.fixture
def mock_modelo_anthropic():
    return {
        "deployment_name": "us.anthropic.claude-sonnet-4-20250514-v1:0",
        "fornecedora": "AWS",
    }


@pytest.fixture
def mock_modelo_gemini():
    return {
        "deployment_name": "gemini-2.5-pro",
        "fornecedora": "VERTEXAI",
    }


@pytest.fixture
def mock_modelo_openai():
    return {
        "deployment_name": "gpt-4o",
        "fornecedora": "AZURE",
    }


@pytest.fixture
def mock_modelo_other():
    return {
        "deployment_name": "unknown-model",
        "fornecedora": "OTHER",
    }


class TestTokenStatsCallbackInit:
    def test_init_creates_callback_with_correct_attributes(self, mock_modelo_openai):
        callback = TokenStatsCallback(
            verbose=True, modelo=mock_modelo_openai, chave="test_key"
        )

        assert callback._modelo == mock_modelo_openai
        assert callback._chave == "test_key"
        assert callback._verbose is True
        assert isinstance(callback._tokens, ChatTokenResponse)
        assert callback._tokens.completion_tokens == 0
        assert callback._tokens.prompt_tokens == 0
        assert callback._tokens.total_tokens == 0
        assert callback._tokens.reasoning_tokens == 0

    def test_init_with_verbose_false(self, mock_modelo_openai):
        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_openai, chave="test_key"
        )

        assert callback._verbose is False


class TestTokenStatsCallbackOnLLMEnd:
    def test_on_llm_end_calls_extrair_contator_tokens(self, mock_modelo_openai):
        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_openai, chave="test_key"
        )

        mock_response = MagicMock(spec=LLMResult)
        mock_response.llm_output = {"token_usage": {"total_tokens": 100}}
        mock_response.generations = []

        with patch.object(callback, "_extrair_contator_tokens") as mock_extrair:
            callback.on_llm_end(mock_response)
            mock_extrair.assert_called_once_with(mock_response)


class TestTokenStatsCallbackAnthropicModels:
    @pytest.mark.parametrize(
        "deployment_name",
        [
            "us.deepseek.r1-v1:0",
            "us.anthropic.claude-sonnet-4-20250514-v1:0",
            "us.anthropic.claude-opus-4-1-20250805-v1:0",
            "us.anthropic.claude-3-7-sonnet-20250219-v1:0",
            "us.anthropic.claude-opus-4-20250514-v1:0",
            "us.anthropic.claude-sonnet-4-5-20250929-v1:0",
            "us.anthropic.claude-opus-4-5-20251101-v1:0",
        ],
    )
    def test_extrair_contator_tokens_anthropic_models(self, deployment_name):
        modelo = {"deployment_name": deployment_name, "fornecedora": "AWS"}
        callback = TokenStatsCallback(
            verbose=False, modelo=modelo, chave="anthropic_key"
        )

        mock_message = Mock()
        mock_message.usage_metadata = {
            "input_tokens": 50,
            "output_tokens": 100,
            "total_tokens": 150,
        }

        mock_generation = Mock()
        mock_generation.message = mock_message

        mock_response = MagicMock(spec=LLMResult)
        mock_response.generations = [[mock_generation]]
        mock_response.llm_output = None

        callback._extrair_contator_tokens(mock_response)

        assert callback._tokens.completion_tokens == 50
        assert callback._tokens.prompt_tokens == 100
        assert callback._tokens.total_tokens == 150
        assert callback._tokens.reasoning_tokens == 0

    def test_extrair_contator_tokens_anthropic_multiple_generations(self):
        modelo = {
            "deployment_name": "us.anthropic.claude-sonnet-4-20250514-v1:0",
            "fornecedora": "AWS",
        }
        callback = TokenStatsCallback(
            verbose=False, modelo=modelo, chave="anthropic_key"
        )

        mock_message1 = Mock()
        mock_message1.usage_metadata = {
            "input_tokens": 30,
            "output_tokens": 70,
            "total_tokens": 100,
        }

        mock_message2 = Mock()
        mock_message2.usage_metadata = {
            "input_tokens": 20,
            "output_tokens": 30,
            "total_tokens": 50,
        }

        mock_generation1 = Mock()
        mock_generation1.message = mock_message1

        mock_generation2 = Mock()
        mock_generation2.message = mock_message2

        mock_response = MagicMock(spec=LLMResult)
        mock_response.generations = [[mock_generation1, mock_generation2]]
        mock_response.llm_output = None

        callback._extrair_contator_tokens(mock_response)

        assert callback._tokens.completion_tokens == 50
        assert callback._tokens.prompt_tokens == 100
        assert callback._tokens.total_tokens == 150

    def test_extrair_contator_tokens_anthropic_missing_usage_metadata(self):
        modelo = {
            "deployment_name": "us.anthropic.claude-sonnet-4-20250514-v1:0",
            "fornecedora": "ANTHROPIC",
        }
        callback = TokenStatsCallback(
            verbose=False, modelo=modelo, chave="anthropic_key"
        )

        mock_message = Mock()
        mock_message.usage_metadata = None

        mock_generation = Mock()
        mock_generation.message = mock_message

        mock_response = MagicMock(spec=LLMResult)
        mock_response.generations = [[mock_generation]]
        mock_response.llm_output = None

        callback._extrair_contator_tokens(mock_response)

        assert callback._tokens.completion_tokens == 0
        assert callback._tokens.prompt_tokens == 0
        assert callback._tokens.total_tokens == 0


class TestTokenStatsCallbackGeminiModels:
    @pytest.mark.parametrize(
        "deployment_name",
        [
            "gemini-2.5-pro",
            "gemini-2.5-flash",
            "gemini-3-pro-preview",
        ],
    )
    def test_extrair_contator_tokens_gemini_models(self, deployment_name):
        modelo = {"deployment_name": deployment_name, "fornecedora": "VERTEXAI"}
        callback = TokenStatsCallback(verbose=False, modelo=modelo, chave="gemini_key")

        mock_message = Mock()
        mock_message.usage_metadata = {
            "input_tokens": 60,
            "output_tokens": 120,
            "total_tokens": 180,
            "output_token_details": {"reasoning": 40},
        }

        mock_generation = Mock()
        mock_generation.message = mock_message

        mock_response = MagicMock(spec=LLMResult)
        mock_response.generations = [[mock_generation]]
        mock_response.llm_output = None

        callback._extrair_contator_tokens(mock_response)

        assert callback._tokens.completion_tokens == 60
        assert callback._tokens.prompt_tokens == 120
        assert callback._tokens.total_tokens == 180
        assert callback._tokens.reasoning_tokens == 40

    def test_extrair_contator_tokens_gemini_without_reasoning(self):
        modelo = {"deployment_name": "gemini-2.5-pro", "fornecedora": "VERTEXAI"}
        callback = TokenStatsCallback(verbose=False, modelo=modelo, chave="gemini_key")

        mock_message = Mock()
        mock_message.usage_metadata = {
            "input_tokens": 60,
            "output_tokens": 120,
            "total_tokens": 180,
        }

        mock_generation = Mock()
        mock_generation.message = mock_message

        mock_response = MagicMock(spec=LLMResult)
        mock_response.generations = [[mock_generation]]
        mock_response.llm_output = None

        callback._extrair_contator_tokens(mock_response)

        assert callback._tokens.completion_tokens == 60
        assert callback._tokens.prompt_tokens == 120
        assert callback._tokens.total_tokens == 180
        assert callback._tokens.reasoning_tokens == 0

    def test_extrair_contator_tokens_gemini_empty_output_token_details(self):
        modelo = {"deployment_name": "gemini-2.5-flash", "fornecedora": "VERTEXAI"}
        callback = TokenStatsCallback(verbose=False, modelo=modelo, chave="gemini_key")

        mock_message = Mock()
        mock_message.usage_metadata = {
            "input_tokens": 60,
            "output_tokens": 120,
            "total_tokens": 180,
            "output_token_details": {},
        }

        mock_generation = Mock()
        mock_generation.message = mock_message

        mock_response = MagicMock(spec=LLMResult)
        mock_response.generations = [[mock_generation]]
        mock_response.llm_output = None

        callback._extrair_contator_tokens(mock_response)

        assert callback._tokens.reasoning_tokens == 0


class TestTokenStatsCallbackOpenAIModels:
    @pytest.mark.parametrize(
        "deployment_name",
        [
            "gpt-4o",
            "gpt-4.1",
            "o1",
            "o3",
            "o3-deep-research",
            "o4-mini",
            "gpt-5",
            "gpt-5-chat",
            "gpt-5.1",
            "gpt-5.1-chat",
            "gpt-5.1-codex",
            "gpt-5.1-codex-mini",
        ],
    )
    def test_extrair_contator_tokens_openai_models(self, deployment_name):
        modelo = {"deployment_name": deployment_name, "fornecedora": "AZURE"}
        callback = TokenStatsCallback(verbose=False, modelo=modelo, chave="openai_key")

        mock_response = MagicMock(spec=LLMResult)
        mock_response.llm_output = {
            "token_usage": {
                "total_tokens": 200,
                "prompt_tokens": 80,
                "completion_tokens": 120,
                "completion_tokens_details": {"reasoning_tokens": 30},
            }
        }
        mock_response.generations = []

        callback._extrair_contator_tokens(mock_response)

        assert callback._tokens.completion_tokens == 120
        assert callback._tokens.prompt_tokens == 80
        assert callback._tokens.total_tokens == 200
        assert callback._tokens.reasoning_tokens == 30

    def test_extrair_contator_tokens_openai_without_reasoning(self):
        modelo = {"deployment_name": "gpt-4o", "fornecedora": "AZURE"}
        callback = TokenStatsCallback(verbose=False, modelo=modelo, chave="openai_key")

        mock_response = MagicMock(spec=LLMResult)
        mock_response.llm_output = {
            "token_usage": {
                "total_tokens": 200,
                "prompt_tokens": 80,
                "completion_tokens": 120,
            }
        }
        mock_response.generations = []

        callback._extrair_contator_tokens(mock_response)

        assert callback._tokens.completion_tokens == 120
        assert callback._tokens.prompt_tokens == 80
        assert callback._tokens.total_tokens == 200
        assert callback._tokens.reasoning_tokens == 0

    def test_extrair_contator_tokens_openai_no_llm_output(self):
        modelo = {"deployment_name": "gpt-4o", "fornecedora": "AZURE"}
        callback = TokenStatsCallback(verbose=False, modelo=modelo, chave="openai_key")

        mock_response = MagicMock(spec=LLMResult)
        mock_response.llm_output = None
        mock_response.generations = []

        callback._extrair_contator_tokens(mock_response)

        assert callback._tokens.completion_tokens == 0
        assert callback._tokens.prompt_tokens == 0
        assert callback._tokens.total_tokens == 0
        assert callback._tokens.reasoning_tokens == 0

    def test_extrair_contator_tokens_openai_no_token_usage(self):
        modelo = {"deployment_name": "gpt-4o", "fornecedora": "AZURE"}
        callback = TokenStatsCallback(verbose=False, modelo=modelo, chave="openai_key")

        mock_response = MagicMock(spec=LLMResult)
        mock_response.llm_output = {"other_field": "value"}
        mock_response.generations = []

        callback._extrair_contator_tokens(mock_response)

        assert callback._tokens.completion_tokens == 0
        assert callback._tokens.prompt_tokens == 0
        assert callback._tokens.total_tokens == 0


class TestTokenStatsCallbackCache:
    def test_cache_tokens_for_first_call(self, mock_modelo_openai):
        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_openai, chave="cache_key"
        )

        mock_response = MagicMock(spec=LLMResult)
        mock_response.llm_output = {
            "token_usage": {
                "total_tokens": 100,
                "prompt_tokens": 40,
                "completion_tokens": 60,
            }
        }
        mock_response.generations = []

        callback._extrair_contator_tokens(mock_response)

        cached_tokens = token_cache.get("cache_key")
        assert cached_tokens is not None
        assert cached_tokens.completion_tokens == 60
        assert cached_tokens.prompt_tokens == 40
        assert cached_tokens.total_tokens == 100

        assert token_cache_count.get("cache_key") == 1

    def test_cache_accumulates_tokens(self, mock_modelo_openai):
        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_openai, chave="accum_key"
        )

        mock_response1 = MagicMock(spec=LLMResult)
        mock_response1.llm_output = {
            "token_usage": {
                "total_tokens": 100,
                "prompt_tokens": 40,
                "completion_tokens": 60,
            }
        }
        mock_response1.generations = []

        callback._extrair_contator_tokens(mock_response1)

        mock_response2 = MagicMock(spec=LLMResult)
        mock_response2.llm_output = {
            "token_usage": {
                "total_tokens": 150,
                "prompt_tokens": 50,
                "completion_tokens": 100,
            }
        }
        mock_response2.generations = []

        callback._extrair_contator_tokens(mock_response2)

        cached_tokens = token_cache.get("accum_key")
        assert cached_tokens.completion_tokens == 160
        assert cached_tokens.prompt_tokens == 90
        assert cached_tokens.total_tokens == 250

        assert token_cache_count.get("accum_key") == 2

    def test_cache_different_keys_independent(self, mock_modelo_openai):
        callback1 = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_openai, chave="key1"
        )
        callback2 = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_openai, chave="key2"
        )

        mock_response = MagicMock(spec=LLMResult)
        mock_response.llm_output = {
            "token_usage": {
                "total_tokens": 100,
                "prompt_tokens": 40,
                "completion_tokens": 60,
            }
        }
        mock_response.generations = []

        callback1._extrair_contator_tokens(mock_response)
        callback2._extrair_contator_tokens(mock_response)

        cached_tokens1 = token_cache.get("key1")
        cached_tokens2 = token_cache.get("key2")

        assert cached_tokens1.total_tokens == 100
        assert cached_tokens2.total_tokens == 100
        assert token_cache_count.get("key1") == 1
        assert token_cache_count.get("key2") == 1


class TestTokenStatsCallbackGetters:
    def test_get_tokens_returns_cached_tokens(self, mock_modelo_openai):
        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_openai, chave="getter_key"
        )

        mock_response = MagicMock(spec=LLMResult)
        mock_response.llm_output = {
            "token_usage": {
                "total_tokens": 100,
                "prompt_tokens": 40,
                "completion_tokens": 60,
            }
        }
        mock_response.generations = []

        callback._extrair_contator_tokens(mock_response)

        tokens = callback.get_tokens()
        assert tokens is not None
        assert tokens.completion_tokens == 60
        assert tokens.prompt_tokens == 40
        assert tokens.total_tokens == 100

    def test_get_tokens_returns_none_when_not_cached(self, mock_modelo_openai):
        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_openai, chave="nonexistent_key"
        )

        tokens = callback.get_tokens()
        assert tokens is None

    def test_get_chave_returns_correct_key(self, mock_modelo_openai):
        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_openai, chave="my_test_key"
        )

        assert callback.get_chave() == "my_test_key"


class TestTokenStatsCallbackUnknownModel:
    def test_unknown_model_does_not_extract_tokens(self, mock_modelo_other):
        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_other, chave="unknown_key"
        )

        mock_response = MagicMock(spec=LLMResult)
        mock_response.llm_output = {
            "token_usage": {
                "total_tokens": 100,
                "prompt_tokens": 40,
                "completion_tokens": 60,
            }
        }
        mock_response.generations = []

        callback._extrair_contator_tokens(mock_response)

        assert callback._tokens.completion_tokens == 0
        assert callback._tokens.prompt_tokens == 0
        assert callback._tokens.total_tokens == 0
        assert callback._tokens.reasoning_tokens == 0


class TestTokenStatsCallbackEdgeCases:
    def test_empty_generations_list(self, mock_modelo_anthropic):
        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_anthropic, chave="empty_gen_key"
        )

        mock_response = MagicMock(spec=LLMResult)
        mock_response.generations = []
        mock_response.llm_output = None

        callback._extrair_contator_tokens(mock_response)

        assert callback._tokens.completion_tokens == 0
        assert callback._tokens.prompt_tokens == 0
        assert callback._tokens.total_tokens == 0

    def test_missing_token_fields_in_usage_metadata(self, mock_modelo_anthropic):
        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_anthropic, chave="missing_fields_key"
        )

        mock_message = Mock()
        mock_message.usage_metadata = {}

        mock_generation = Mock()
        mock_generation.message = mock_message

        mock_response = MagicMock(spec=LLMResult)
        mock_response.generations = [[mock_generation]]
        mock_response.llm_output = None

        callback._extrair_contator_tokens(mock_response)

        assert callback._tokens.completion_tokens == 0
        assert callback._tokens.prompt_tokens == 0
        assert callback._tokens.total_tokens == 0

    def test_reasoning_tokens_accumulate_correctly(self, mock_modelo_gemini):
        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_gemini, chave="reasoning_accum_key"
        )

        mock_message1 = Mock()
        mock_message1.usage_metadata = {
            "input_tokens": 50,
            "output_tokens": 100,
            "total_tokens": 150,
            "output_token_details": {"reasoning": 20},
        }

        mock_generation1 = Mock()
        mock_generation1.message = mock_message1

        mock_response1 = MagicMock(spec=LLMResult)
        mock_response1.generations = [[mock_generation1]]
        mock_response1.llm_output = None

        callback._extrair_contator_tokens(mock_response1)

        mock_message2 = Mock()
        mock_message2.usage_metadata = {
            "input_tokens": 30,
            "output_tokens": 70,
            "total_tokens": 100,
            "output_token_details": {"reasoning": 15},
        }

        mock_generation2 = Mock()
        mock_generation2.message = mock_message2

        mock_response2 = MagicMock(spec=LLMResult)
        mock_response2.generations = [[mock_generation2]]
        mock_response2.llm_output = None

        callback._extrair_contator_tokens(mock_response2)

        cached_tokens = token_cache.get("reasoning_accum_key")
        assert cached_tokens.reasoning_tokens == 35

    def test_tokens_reset_on_each_extraction(self, mock_modelo_openai):
        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_openai, chave="reset_key"
        )

        mock_response1 = MagicMock(spec=LLMResult)
        mock_response1.llm_output = {
            "token_usage": {
                "total_tokens": 100,
                "prompt_tokens": 40,
                "completion_tokens": 60,
            }
        }
        mock_response1.generations = []

        callback._extrair_contator_tokens(mock_response1)
        first_call_tokens = callback._tokens

        mock_response2 = MagicMock(spec=LLMResult)
        mock_response2.llm_output = {
            "token_usage": {
                "total_tokens": 50,
                "prompt_tokens": 20,
                "completion_tokens": 30,
            }
        }
        mock_response2.generations = []

        callback._extrair_contator_tokens(mock_response2)
        second_call_tokens = callback._tokens

        assert second_call_tokens.completion_tokens == 30
        assert second_call_tokens.prompt_tokens == 20
        assert second_call_tokens.total_tokens == 50


class TestTokenStatsCallbackTracingIntegration:
    """Testa integração com OpenTelemetry tracing."""

    @patch(
        "src.domain.llm.callback.token_async_callback_handler.trace.get_current_span"
    )
    def test_set_gen_ai_attributes_with_active_span(
        self, mock_get_span, mock_modelo_openai
    ):
        """Testa que atributos gen_ai são setados quando há span ativo."""
        mock_span = MagicMock()
        mock_span.is_recording.return_value = True
        mock_get_span.return_value = mock_span

        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_openai, chave="trace_key"
        )
        callback._set_gen_ai_attributes()

        mock_span.set_attribute.assert_any_call("gen_ai.request.model", "gpt-4o")
        mock_span.set_attribute.assert_any_call("gen_ai.response.model", "gpt-4o")
        assert mock_span.set_attribute.call_count == 2

    @patch(
        "src.domain.llm.callback.token_async_callback_handler.trace.get_current_span"
    )
    def test_set_gen_ai_attributes_with_non_recording_span(
        self, mock_get_span, mock_modelo_openai
    ):
        """Testa que atributos não são setados quando span não está gravando."""
        mock_span = MagicMock()
        mock_span.is_recording.return_value = False
        mock_get_span.return_value = mock_span

        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_openai, chave="trace_key"
        )
        callback._set_gen_ai_attributes()

        mock_span.set_attribute.assert_not_called()

    @patch(
        "src.domain.llm.callback.token_async_callback_handler.trace.get_current_span"
    )
    def test_set_gen_ai_attributes_without_span(
        self, mock_get_span, mock_modelo_openai
    ):
        """Testa que método não falha quando não há span."""
        mock_get_span.return_value = None

        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_openai, chave="trace_key"
        )
        # Não deve levantar exceção
        callback._set_gen_ai_attributes()

    @patch(
        "src.domain.llm.callback.token_async_callback_handler.trace.get_current_span"
    )
    def test_set_gen_ai_attributes_handles_exception(
        self, mock_get_span, mock_modelo_openai
    ):
        """Testa que exceções durante tracing são ignoradas."""
        mock_get_span.side_effect = Exception("Tracing error")

        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_openai, chave="trace_key"
        )
        # Não deve levantar exceção
        callback._set_gen_ai_attributes()

    @patch(
        "src.domain.llm.callback.token_async_callback_handler.trace.get_current_span"
    )
    def test_set_gen_ai_attributes_with_unknown_deployment(self, mock_get_span):
        """Testa setagem de atributos com deployment desconhecido."""
        mock_span = MagicMock()
        mock_span.is_recording.return_value = True
        mock_get_span.return_value = mock_span

        modelo_sem_deployment = {}
        callback = TokenStatsCallback(
            verbose=False, modelo=modelo_sem_deployment, chave="trace_key"
        )
        callback._set_gen_ai_attributes()

        mock_span.set_attribute.assert_any_call("gen_ai.request.model", "unknown")
        mock_span.set_attribute.assert_any_call("gen_ai.response.model", "unknown")

    @patch(
        "src.domain.llm.callback.token_async_callback_handler.trace.get_current_span"
    )
    def test_on_llm_start_calls_set_gen_ai_attributes(
        self, mock_get_span, mock_modelo_openai
    ):
        """Testa que on_llm_start chama _set_gen_ai_attributes."""
        mock_span = MagicMock()
        mock_span.is_recording.return_value = True
        mock_get_span.return_value = mock_span

        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_openai, chave="trace_key"
        )

        callback.on_llm_start(serialized={"name": "test"}, prompts=["test prompt"])

        mock_span.set_attribute.assert_called()
        assert mock_span.set_attribute.call_count == 2

    @patch(
        "src.domain.llm.callback.token_async_callback_handler.trace.get_current_span"
    )
    def test_on_chat_model_start_calls_set_gen_ai_attributes(
        self, mock_get_span, mock_modelo_openai
    ):
        """Testa que on_chat_model_start chama _set_gen_ai_attributes."""
        mock_span = MagicMock()
        mock_span.is_recording.return_value = True
        mock_get_span.return_value = mock_span

        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_openai, chave="trace_key"
        )

        from langchain_core.messages import HumanMessage

        callback.on_chat_model_start(
            serialized={"name": "test"}, messages=[[HumanMessage(content="test")]]
        )

        mock_span.set_attribute.assert_called()
        assert mock_span.set_attribute.call_count == 2

    @patch(
        "src.domain.llm.callback.token_async_callback_handler.trace.get_current_span"
    )
    def test_on_llm_start_handles_tracing_exception(
        self, mock_get_span, mock_modelo_openai
    ):
        """Testa que on_llm_start não falha mesmo se tracing falhar."""
        mock_get_span.side_effect = Exception("Tracing error")

        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_openai, chave="trace_key"
        )

        # Não deve levantar exceção
        callback.on_llm_start(serialized={"name": "test"}, prompts=["test prompt"])

    @patch(
        "src.domain.llm.callback.token_async_callback_handler.trace.get_current_span"
    )
    def test_on_chat_model_start_handles_tracing_exception(
        self, mock_get_span, mock_modelo_openai
    ):
        """Testa que on_chat_model_start não falha mesmo se tracing falhar."""
        mock_get_span.side_effect = Exception("Tracing error")

        callback = TokenStatsCallback(
            verbose=False, modelo=mock_modelo_openai, chave="trace_key"
        )

        from langchain_core.messages import HumanMessage

        # Não deve levantar exceção
        callback.on_chat_model_start(
            serialized={"name": "test"}, messages=[[HumanMessage(content="test")]]
        )
