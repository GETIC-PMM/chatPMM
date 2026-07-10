from unittest.mock import patch

import pytest
from pytest_mock import MockerFixture

from src.infrastructure.roles import DESENVOLVEDOR
from tests.fixtures_modelos import MODELOS_MOCK


@pytest.fixture
def token_data():
    return {
        "siga_culs": "teste",
        "siga_nuls": "teste",
        "siga_clot": "teste",
        "siga_slot": "teste",
        "siga_lot": "teste",
        "siga_luls": "MOCKED_LOGIN",
        "siga_roles": [],
    }


@pytest.fixture(scope="session", autouse=True)
def setup_env(session_mocker: MockerFixture):
    session_mocker.patch("src.conf.env.get_configs")


@pytest.fixture(autouse=True)
def set_user_agent_env(monkeypatch):
    monkeypatch.setenv(
        "USER_AGENT",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    )


@pytest.fixture(scope="session", autouse=True)
def mock_modelos_session(session_mocker: MockerFixture):
    """
    Injeta dados de teste na variável MODELOS do env durante toda a sessão de testes.

    Por quê? A variável MODELOS em src/infrastructure/env.py fica vazia {} durante testes
    porque sincronizar_modelos_do_cosmosdb() não é executada (startup do FastAPI não roda).

    Este fixture automaticamente:
    1. Popula MODELOS com dados mock realistas
    2. Aplica a todos os testes (autouse=True)
    3. Roda uma única vez no escopo da sessão (scope="session")

    Dados incluem:
    - GPT-5.4-thinking, GPT-5.4-pro (Azure OpenAI)
    - Claude 4.7 Opus (AWS Bedrock)
    - Claude 3.7 Sonnet (AWS Bedrock)
    - GPT-4o (Azure OpenAI)
    - Whisper (Azure Speech-to-Text)
    - Gemini 2.5 Flash (Google VertexAI)
    """
    session_mocker.patch.dict(
        "src.infrastructure.env.MODELOS",
        MODELOS_MOCK,
        clear=True,
    )


@pytest.fixture
def decoded_token(token_data):
    from src.infrastructure.security_tokens import DecodedToken

    return DecodedToken.model_validate(token_data)


@pytest.fixture
def decoded_token_com_role(token_data):
    from src.infrastructure.security_tokens import DecodedToken

    token_data["siga_roles"] = [DESENVOLVEDOR]
    return DecodedToken.model_validate(token_data)


@pytest.fixture(autouse=True)
def mock_sleep_for_tests():
    """Mock sleep para evitar delays em testes.

    Mocka apenas:
    1. truncate_message_to_token_limit() - 15s sleep em gabi_util

    NÃO mocka asyncio.sleep porque alguns testes (ex: concorrência)
    precisam de delays reais para funcionarem corretamente.
    Para mockar RedisClient.subscribe_channel() e asyncio.sleep,
    use o fixture @mock_asyncio_sleep explicitamente.
    """
    with patch("src.util.gabi_util.sleep"):
        yield


@pytest.fixture
def mock_asyncio_sleep():
    """Fixture explícito para mockar asyncio.sleep quando necessário.

    Uso:
        @pytest.mark.asyncio
        async def test_algo(self, mock_asyncio_sleep):
            # asyncio.sleep será mockado neste teste
    """
    with patch("asyncio.sleep"):
        yield
