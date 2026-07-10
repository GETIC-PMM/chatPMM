from unittest.mock import MagicMock, Mock, patch

import pytest
from google.api_core.exceptions import NotFound

from src.domain.llm.base.llm_base_utils import (
    AIMessage,
    HumanMessage,
    LLMBaseUtils,
    TiktokenTokenizer,
    VertexAITokenizer,
)
from src.domain.llm.callback.token_async_callback_handler import TokenStatsCallback


@pytest.fixture
def mock_encoding():
    encoding = MagicMock()
    encoding.encode = MagicMock(side_effect=lambda x: [ord(c) for c in x])
    encoding.decode = MagicMock(side_effect=lambda x: "".join([chr(c) for c in x]))
    return encoding


@pytest.fixture
def mock_llm_model_google():
    return {"fornecedora": "GOOGLE", "deployment_name": "test_deployment"}


@pytest.fixture
def mock_llm_model_vertexai():
    return {"fornecedora": "VERTEXAI", "deployment_name": "test_deployment"}


@pytest.fixture
def mock_llm_model_other():
    return {"fornecedora": "OTHER"}


def test_get_tokenizer_other(
    mock_llm_model_other: dict[str, str], mock_encoding: MagicMock
):
    tokenizer = LLMBaseUtils._get_tokenizer(mock_llm_model_other, mock_encoding)
    assert isinstance(tokenizer, TiktokenTokenizer)


@patch("src.domain.llm.base.llm_base_utils.VertexAITokenizer", autospec=True)
def test_get_tokenizer_vertexai(
    mock_tokenizer_class, mock_llm_model_vertexai, mock_encoding
):
    tokenizer_instance = mock_tokenizer_class.return_value
    tokenizer = LLMBaseUtils._get_tokenizer(mock_llm_model_vertexai, mock_encoding)

    mock_tokenizer_class.assert_called_once_with(mock_llm_model_vertexai)
    assert tokenizer == tokenizer_instance


@patch("src.domain.llm.base.llm_base_utils.TiktokenTokenizer.truncate_prompt")
def test_truncar_prompt_other(
    mock_truncate_prompt, mock_llm_model_other: dict[str, str], mock_encoding: MagicMock
):
    prompt = "This is a test prompt"
    msg_sistema = "System message"
    max_tokens = 100
    min_espaco_tokens_resposta = 10

    LLMBaseUtils.truncar_prompt(
        prompt,
        msg_sistema,
        mock_encoding,
        max_tokens,
        min_espaco_tokens_resposta,
        mock_llm_model_other,
        0,
        use_truncation=True,
    )
    mock_truncate_prompt.assert_called_once()


@patch("src.domain.llm.base.llm_base_utils.VertexAITokenizer")
def test_truncar_prompt_vertexai(
    mock_tokenizer_class,
    mock_llm_model_vertexai,
    mock_encoding,
):
    mock_instance = MagicMock()
    mock_tokenizer_class.return_value = mock_instance

    prompt = "This is a test prompt"
    msg_sistema = "System message"
    max_tokens = 100
    min_espaco_tokens_resposta = 10

    LLMBaseUtils.truncar_prompt(
        prompt,
        msg_sistema,
        mock_encoding,
        max_tokens,
        min_espaco_tokens_resposta,
        mock_llm_model_vertexai,
        0,
        use_truncation=True,
    )

    mock_instance.truncate_prompt.assert_called_once()


def test_truncar_historico(mock_encoding: MagicMock):
    mensagem_usuario = "User message"
    msg_sistema = "System message"
    historico = [
        {"role": "user", "content": "Hello"},
        {"role": "system", "content": "System message"},
    ]
    max_tokens = 50
    min_espaco_tokens_resposta = 10

    LLMBaseUtils.truncar_historico(
        mensagem_usuario,
        msg_sistema,
        historico,
        mock_encoding,
        max_tokens,
        min_espaco_tokens_resposta,
        use_truncation=True,
    )
    assert len(historico) == 2


def test_tratar_historico():
    user_prefix = "User: "
    assistant_prefix = "Assistant: "
    msg_sufix = "\n"
    historico = [
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hi there!"},
    ]

    result, result_str = LLMBaseUtils.tratar_historico(
        user_prefix, assistant_prefix, msg_sufix, historico
    )
    assert result_str == "User: Hello\nAssistant: Hi there!\n"
    assert len(result) == 2
    assert isinstance(result[0], HumanMessage)
    assert isinstance(result[1], AIMessage)


def test_retorna_callback_quando_callback_presente():
    mock_callback = Mock(spec=TokenStatsCallback)
    callbacks = [Mock(), Mock(), mock_callback]
    resultado = LLMBaseUtils._retornar_callback_contador_tokens(callbacks)
    assert resultado == mock_callback


def test_retorna_none_quando_lista_de_callbacks_vazia():
    callbacks = []
    resultado = LLMBaseUtils._retornar_callback_contador_tokens(callbacks)
    assert resultado is None


def test_retorna_none_quando_callback_nao_encontrado():
    callbacks = [Mock(), Mock()]
    resultado = LLMBaseUtils._retornar_callback_contador_tokens(callbacks)
    assert resultado is None


def test_retorna_primeiro_callback_quando_varios_presentes():
    primeiro_callback = Mock(spec=TokenStatsCallback)
    segundo_callback = Mock(spec=TokenStatsCallback)
    callbacks = [primeiro_callback, segundo_callback]
    resultado = LLMBaseUtils._retornar_callback_contador_tokens(callbacks)
    assert resultado == primeiro_callback


def test_num_tokens_from_messages_with_string_content(mock_encoding):
    mensagens = [
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hi there!"},
    ]
    num_tokens = LLMBaseUtils._num_tokens_from_messages(mensagens, mock_encoding)
    assert num_tokens > 0


def test_num_tokens_from_messages_with_image_url(mock_encoding):
    mensagens = [
        {"role": "user", "content": {"image_url": "http://example.com/image.png"}},
    ]
    num_tokens = LLMBaseUtils._num_tokens_from_messages(mensagens, mock_encoding)
    assert num_tokens > 0


def test_num_tokens_from_messages_with_name_field(mock_encoding):
    mensagens = [
        {"role": "user", "content": "Hello", "name": "John"},
    ]
    num_tokens = LLMBaseUtils._num_tokens_from_messages(mensagens, mock_encoding)
    assert num_tokens > 0


def test_truncar_prompt_without_truncation(mock_llm_model_other, mock_encoding):
    prompt = "This is a test prompt"
    msg_sistema = "System message"
    max_tokens = 100
    min_espaco_tokens_resposta = 10

    result = LLMBaseUtils.truncar_prompt(
        prompt,
        msg_sistema,
        mock_encoding,
        max_tokens,
        min_espaco_tokens_resposta,
        mock_llm_model_other,
        0,
        use_truncation=False,
    )
    assert result == prompt


def test_truncar_historico_without_truncation(mock_encoding):
    mensagem_usuario = "User message"
    msg_sistema = "System message"
    historico = [
        {"role": "user", "content": "Hello"},
        {"role": "system", "content": "System message"},
    ]

    result = LLMBaseUtils.truncar_historico(
        mensagem_usuario,
        msg_sistema,
        historico,
        mock_encoding,
        50,
        10,
        use_truncation=False,
    )
    assert result == historico
    assert len(historico) == 2


def test_truncar_historico_removes_old_messages():
    encoding = MagicMock()
    encoding.encode = MagicMock(side_effect=lambda x: list(range(len(x))))

    mensagem_usuario = "User message"
    msg_sistema = "System message"
    historico = [
        {"role": "user", "content": "First message"},
        {"role": "assistant", "content": "Response"},
        {"role": "user", "content": "Second message"},
        {"role": "assistant", "content": "Another response"},
    ]

    LLMBaseUtils.truncar_historico(
        mensagem_usuario,
        msg_sistema,
        historico,
        encoding,
        30,
        10,
        use_truncation=True,
    )
    assert len(historico) <= 4


def test_tratar_historico_with_list_content():
    user_prefix = "User: "
    assistant_prefix = "Assistant: "
    msg_sufix = "\n"
    historico = [
        {
            "role": "user",
            "content": [
                {"text": "Hello "},
                {"text": "world"},
            ],
        },
        {"role": "assistant", "content": "Hi there!"},
    ]

    result, result_str = LLMBaseUtils.tratar_historico(
        user_prefix, assistant_prefix, msg_sufix, historico
    )
    assert "Hello world" in result_str
    assert len(result) == 2


def test_tiktoken_tokenizer_truncate_prompt(mock_encoding):
    tokenizer = TiktokenTokenizer()
    prompt = "This is a test prompt that needs to be truncated"
    msg_sistema = "System message"
    max_tokens = 20
    min_espaco_tokens_resposta = 5

    result = tokenizer.truncate_prompt(
        prompt, msg_sistema, mock_encoding, max_tokens, min_espaco_tokens_resposta
    )
    assert len(result) <= len(prompt)


def test_tiktoken_tokenizer_with_top_documentos(mock_encoding):
    tokenizer = TiktokenTokenizer()
    prompt = "This is a test prompt"
    msg_sistema = "System message"
    max_tokens = 100
    min_espaco_tokens_resposta = 10
    top_documentos = 3

    result = tokenizer.truncate_prompt(
        prompt,
        msg_sistema,
        mock_encoding,
        max_tokens,
        min_espaco_tokens_resposta,
        top_documentos,
    )
    assert result is not None


@patch("src.domain.llm.base.llm_base_utils.genai.Client")
def test_vertexai_tokenizer_init(mock_client):
    model = {"deployment_name": "test-model", "regiao": "us-central1"}
    tokenizer = VertexAITokenizer(model)
    assert tokenizer.model == model
    mock_client.assert_called_once_with(vertexai=True, location="us-central1")


@patch("src.domain.llm.base.llm_base_utils.genai.Client")
def test_vertexai_estimate_char_limit(mock_client):
    model = {"deployment_name": "test-model", "regiao": "us-central1"}
    tokenizer = VertexAITokenizer(model)

    current_text = "This is a test text"
    current_tokens = 10
    target_tokens = 5

    result = tokenizer._estimate_char_limit(current_text, current_tokens, target_tokens)
    assert result > 0
    assert result < len(current_text)


@patch("src.domain.llm.base.llm_base_utils.genai.Client")
def test_vertexai_estimate_char_limit_with_zero_tokens(mock_client):
    model = {"deployment_name": "test-model", "regiao": "us-central1"}
    tokenizer = VertexAITokenizer(model)

    result = tokenizer._estimate_char_limit("text", 0, 5)
    assert result == 0


@patch("src.domain.llm.base.llm_base_utils.genai.Client")
def test_vertexai_truncate_prompt_within_limit(mock_client, mock_encoding):
    model = {"deployment_name": "test-model", "regiao": "us-central1"}
    mock_response = Mock()
    mock_response.total_tokens = 10
    mock_client_instance = mock_client.return_value
    mock_client_instance.models.count_tokens.return_value = mock_response

    tokenizer = VertexAITokenizer(model)
    prompt = "Short prompt"
    msg_sistema = "System"

    result = tokenizer.truncate_prompt(prompt, msg_sistema, mock_encoding, 100, 10)
    assert result == prompt


@patch("src.domain.llm.base.llm_base_utils.genai.Client")
def test_vertexai_truncate_prompt_exceeds_limit(mock_client, mock_encoding):
    model = {"deployment_name": "test-model", "regiao": "us-central1"}
    mock_client_instance = mock_client.return_value

    mock_response_1 = Mock()
    mock_response_1.total_tokens = 150
    mock_response_2 = Mock()
    mock_response_2.total_tokens = 30

    mock_client_instance.models.count_tokens.side_effect = [
        mock_response_1,
        mock_response_2,
    ]

    tokenizer = VertexAITokenizer(model)
    prompt = "This is a very long prompt that exceeds the token limit"
    msg_sistema = "System"

    result = tokenizer.truncate_prompt(prompt, msg_sistema, mock_encoding, 100, 10)
    assert len(result) <= len(prompt)


@patch("src.domain.llm.base.llm_base_utils.genai.Client")
def test_vertexai_truncate_prompt_multiple_attempts(mock_client, mock_encoding):
    model = {"deployment_name": "test-model", "regiao": "us-central1"}
    mock_client_instance = mock_client.return_value

    mock_response_1 = Mock()
    mock_response_1.total_tokens = 150
    mock_response_2 = Mock()
    mock_response_2.total_tokens = 90
    mock_response_3 = Mock()
    mock_response_3.total_tokens = 40

    mock_client_instance.models.count_tokens.side_effect = [
        mock_response_1,
        mock_response_2,
        mock_response_3,
    ]

    tokenizer = VertexAITokenizer(model)
    prompt = (
        "This is a very long prompt that needs multiple attempts to truncate properly"
    )
    msg_sistema = "System"

    result = tokenizer.truncate_prompt(prompt, msg_sistema, mock_encoding, 100, 10)
    assert len(result) <= len(prompt)


@patch("src.domain.llm.base.llm_base_utils.genai.Client")
def test_vertexai_truncate_prompt_aggressive_fallback(mock_client, mock_encoding):
    model = {"deployment_name": "test-model", "regiao": "us-central1"}
    mock_client_instance = mock_client.return_value

    mock_response = Mock()
    mock_response.total_tokens = 150

    mock_client_instance.models.count_tokens.return_value = mock_response

    tokenizer = VertexAITokenizer(model)
    prompt = "This is a very long prompt that always exceeds limits"
    msg_sistema = "System"

    result = tokenizer.truncate_prompt(prompt, msg_sistema, mock_encoding, 100, 10)
    assert len(result) < len(prompt)


@patch("src.domain.llm.base.llm_base_utils.genai.Client")
@patch(
    "src.domain.llm.base.llm_base_utils.MODELOS",
    {"Gemini 2.5 Pro": {"deployment_name": "gemini-2.5-pro"}},
)
def test_vertexai_truncate_prompt_not_found_exception(mock_client, mock_encoding):
    model = {"deployment_name": "test-model", "regiao": "us-central1"}
    mock_client_instance = mock_client.return_value
    mock_client_instance.models.count_tokens.side_effect = [
        NotFound("Model not found"),
        Mock(total_tokens=10),
    ]

    tokenizer = VertexAITokenizer(model)
    prompt = "Test prompt"
    msg_sistema = "System"

    result = tokenizer.truncate_prompt(prompt, msg_sistema, mock_encoding, 100, 10)
    assert result is not None


@patch("src.domain.llm.base.llm_base_utils.genai.Client")
@patch(
    "src.domain.llm.base.llm_base_utils.MODELOS",
    {"Gemini 2.5 Pro": {"deployment_name": "gemini-2.5-pro"}},
)
def test_vertexai_truncate_prompt_fallback_exception(mock_client, mock_encoding):
    model = {"deployment_name": "test-model", "regiao": "us-central1"}
    mock_client_instance = mock_client.return_value
    mock_client_instance.models.count_tokens.side_effect = [
        NotFound("Model not found"),
        Exception("Fallback error"),
    ]

    tokenizer = VertexAITokenizer(model)
    prompt = "Test prompt" * 100
    msg_sistema = "System"

    result = tokenizer.truncate_prompt(prompt, msg_sistema, mock_encoding, 100, 10)
    assert result is not None
    assert len(result) > 0


@patch("src.domain.llm.base.llm_base_utils.genai.Client")
def test_vertexai_truncate_prompt_generic_exception(mock_client, mock_encoding):
    model = {"deployment_name": "test-model", "regiao": "us-central1"}
    mock_client_instance = mock_client.return_value
    mock_client_instance.models.count_tokens.side_effect = Exception("Generic error")

    tokenizer = VertexAITokenizer(model)
    prompt = "Test prompt"
    msg_sistema = "System"

    result = tokenizer.truncate_prompt(prompt, msg_sistema, mock_encoding, 100, 10)
    assert result is not None


@patch("src.domain.llm.base.llm_base_utils.genai.Client")
def test_vertexai_truncate_prompt_with_none_encoding(mock_client):
    model = {"deployment_name": "test-model", "regiao": "us-central1"}
    mock_response = Mock()
    mock_response.total_tokens = 10
    mock_client_instance = mock_client.return_value
    mock_client_instance.models.count_tokens.return_value = mock_response

    tokenizer = VertexAITokenizer(model)
    prompt = "Short prompt"
    msg_sistema = "System message"

    result = tokenizer.truncate_prompt(prompt, msg_sistema, None, 100, 10)
    assert result == prompt


@patch("src.domain.llm.base.llm_base_utils.genai.Client")
def test_vertexai_truncate_prompt_with_top_documentos(mock_client, mock_encoding):
    model = {"deployment_name": "test-model", "regiao": "us-central1"}
    mock_response = Mock()
    mock_response.total_tokens = 10
    mock_client_instance = mock_client.return_value
    mock_client_instance.models.count_tokens.return_value = mock_response

    tokenizer = VertexAITokenizer(model)
    prompt = "Short prompt"
    msg_sistema = "System"

    result = tokenizer.truncate_prompt(
        prompt, msg_sistema, mock_encoding, 10000, 100, top_documentos=5
    )
    assert result == prompt
