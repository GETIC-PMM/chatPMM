from unittest.mock import MagicMock, call, patch

import pytest
from langchain_core.messages import SystemMessage

from src.conf.env import get_configs
from src.domain.llm.base.llm_base import LLMBase
from src.domain.schemas import ChatGptInput
from src.infrastructure.env import VERBOSE
from src.infrastructure.roles import DESENVOLVEDOR

configs = get_configs()


class LLMBaseMock(LLMBase):
    async def _buscar_docs_relevantes(self, chatinput: ChatGptInput, resp=None):
        return []

    async def _get_response(self, chatinput: ChatGptInput):
        return "mocked_response"

    async def _get_response_by_streaming(self, chatinput: ChatGptInput, titulo: str):
        async def gen():
            yield "mocked_streaming_response"

        return gen()

    async def _prepara_prompt(self):
        pass


@pytest.fixture
def llm_base(decoded_token_com_role):
    return LLMBaseMock(
        chat_id="teste123",
        token_usr=decoded_token_com_role,
        verbose=VERBOSE,
        chatinput=ChatGptInput(stream=False, temperature=0.5, prompt_usuario=""),
    )


@pytest.mark.asyncio
class TestLLMBase:
    @patch("src.core.llm.model_factory.QuotaCallback")
    @patch("src.core.llm.model_factory.AzureChatOpenAI")
    @patch("src.core.llm.model_factory.uuid")
    def test_get_llm(
        self,
        mock_uuid,
        MockAzureChatOpenAI,
        MockQuotaCallback,
        llm_base,
        decoded_token_com_role,
        mocker,
    ):
        mock_uuid.uuid4 = mocker.Mock(return_value="teste")
        mock_llm_instance = MagicMock()
        mock_quota_callback = MagicMock()

        MockQuotaCallback.return_value = mock_quota_callback
        MockAzureChatOpenAI.return_value = mock_llm_instance

        llm_base.modelo["web_search_support"] = False

        llm = llm_base._get_llm()

        assert llm is mock_llm_instance

        MockAzureChatOpenAI.assert_called_once_with(
            azure_endpoint=llm_base.api_base,
            azure_deployment=llm_base.modelo["deployment_name"],
            api_version=llm_base.modelo["version"],
            api_key=llm_base.api_key,
            openai_api_type=configs.OPENAI_API_TYPE,
            temperature=1,
            streaming=llm_base.stream,
            verbose=llm_base.verbose,
            top_p=1,
            disable_streaming=(not llm_base.stream),
            model_kwargs={"max_completion_tokens": 16384},
            callbacks=[
                llm_base.callback,
                llm_base.callback_token_count,
                mock_quota_callback,
            ],
            default_headers={
                "usuario": decoded_token_com_role.login,
                "desenvol": str(
                    DESENVOLVEDOR in decoded_token_com_role.siga_roles
                ).lower(),
                "execution_id": "teste",
            },
        )

    @patch("src.core.llm.model_factory.configs")
    @patch("src.core.llm.model_factory.get_bearer_token_provider")
    @patch("src.core.llm.model_factory.DefaultAzureCredential")
    @patch("src.core.llm.model_factory.QuotaCallback")
    @patch("src.core.llm.model_factory.AzureChatTCU")
    @patch("src.core.llm.model_factory.uuid")
    def test_get_llm_with_web_search_support(
        self,
        mock_uuid,
        MockAzureChatTCU,
        MockQuotaCallback,
        MockDefaultAzureCredential,
        mock_get_bearer_token_provider,
        mock_configs,
        llm_base,
        decoded_token_com_role,
        mocker,
    ):
        mock_uuid.uuid4 = mocker.Mock(return_value="teste")
        mock_llm_instance = MagicMock()
        mock_quota_callback = MagicMock()
        mock_bearer_token = "mocked-bearer-token"
        mock_api_key_value = "mocked-api-key"

        MockQuotaCallback.return_value = mock_quota_callback
        MockAzureChatTCU.return_value = mock_llm_instance
        mock_get_bearer_token_provider.return_value = MagicMock(
            return_value=mock_bearer_token
        )
        mock_configs.APIM_OPENAI_API_KEY.get_secret_value.return_value = (
            mock_api_key_value
        )

        llm_base.modelo["web_search_support"] = True

        llm = llm_base._get_llm()

        assert llm is mock_llm_instance

        MockAzureChatTCU.assert_called_once_with(
            azure_endpoint=llm_base.api_base,
            azure_deployment=llm_base.modelo["deployment_name"],
            api_version=llm_base.modelo["responses_api_version"],
            api_key=mock_api_key_value,
            azure_ad_token=mock_bearer_token,
            openai_api_type=mock_configs.OPENAI_API_TYPE,
            temperature=1,
            top_p=None,
            streaming=llm_base.stream,
            disable_streaming=(not llm_base.stream),
            verbose=True,
            default_headers={
                "usuario": decoded_token_com_role.login,
                "desenvol": str(
                    DESENVOLVEDOR in decoded_token_com_role.siga_roles
                ).lower(),
                "execution_id": "teste",
                "model": llm_base.modelo["deployment_name"],
                "api-key": mock_api_key_value,
            },
            callbacks=[
                llm_base.callback,
                llm_base.callback_token_count,
                mock_quota_callback,
            ],
            use_responses_api=True,
            web_search=False,
            max_completion_tokens=16384,
        )

    @patch("src.domain.llm.base.llm_base.ToolsFactory")
    @patch("src.domain.llm.base.llm_base.TypeToolsEnum")
    def test_get_tools(self, MockTypeToolsEnum, MockToolsFactory, llm_base):
        mock_tool = MagicMock()
        MockToolsFactory.create_tools.return_value = mock_tool

        MockTypeToolsEnum.get_tool.return_value = "mocked_tool_value"
        MockTypeToolsEnum._member_map_ = {
            "tool1": MagicMock(value="mocked_tool_value"),
            "tool2": MagicMock(value="mocked_tool_value"),
        }

        tools = ["tool1", "tool2"]
        system_message = MagicMock(SystemMessage)
        chatinput = MagicMock(ChatGptInput)

        result = llm_base._get_tools(tools, system_message, chatinput)

        assert result == [mock_tool, mock_tool]
        MockTypeToolsEnum.get_tool.assert_has_calls([call("tool1"), call("tool2")])
        MockToolsFactory.create_tools.assert_has_calls(
            [
                call("mocked_tool_value", system_message, llm_base, chatinput),
                call("mocked_tool_value", system_message, llm_base, chatinput),
            ]
        )
