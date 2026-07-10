import json
import logging
import uuid
from abc import ABC, abstractmethod
from typing import Any, Optional, Union

import vertexai
import vertexai.preview.generative_models as generative_models
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from langchain_aws import ChatBedrockConverse
from langchain_core.callbacks import StreamingStdOutCallbackHandler
from langchain_core.language_models import BaseChatModel
from langchain_google_vertexai import ChatVertexAI
from langchain_openai import AzureChatOpenAI
from openai import AsyncAzureOpenAI

from src.conf.env import get_configs
from src.core.callbacks.quota_callback import QuotaCallback
from src.core.llm.azure_chattcu_model import AzureChatTCU
from src.core.llm.google_chattcu_model import ChatTCUComBuscaGoogle
from src.exceptions import ServiceException
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.roles import DESENVOLVEDOR
from src.infrastructure.security_tokens import DecodedToken

configs = get_configs()
logger = logging.getLogger(__name__)


class IModelCreator(ABC):
    def _get_max_tokens(self, max_tokens_out: Optional[int], model: dict) -> int:
        max_tokens = 4096

        if max_tokens_out is not None and max_tokens_out > 0:
            max_tokens = max_tokens_out
        elif max_tokens_out is None and model["max_tokens_out"] > 0:
            max_tokens = model["max_tokens_out"]

        return max_tokens

    @abstractmethod
    def create_model(
        self,
        model: dict,
        **kwargs,
    ) -> Any:
        pass


class ModelFactory(ABC):
    class _AzureModelCreator(IModelCreator):
        def _build_headers(self, token, execution_id):
            return {
                "usuario": token.login,
                "desenvol": str(DESENVOLVEDOR in token.siga_roles).lower(),
                "execution_id": str(execution_id),
            }

        def _create_azure_chat_openai(self, model, headers, **kwargs):
            streaming = kwargs.get("stream", False)
            disable_streaming = kwargs.get("disable_streaming", not streaming)
            temperature = kwargs.get("temperature", model.get("min_temperatura", 0))
            top_p = kwargs.get("top_p", model.get("min_top_p", 0.95))

            logger.info(Bcolors.string_bold_blue("Criando modelo AzureChatOpenAI "))

            model_kwargs = {
                "max_completion_tokens": self._get_max_tokens(
                    kwargs["max_tokens_out"], model
                ),
            }

            if model.get("reasoning_support", False) and kwargs.get(
                "raciocinio", False
            ):
                logger.info(
                    Bcolors.string_bold_orange(
                        f"Modelo {model['deployment_name']} suporta raciocínio, mas raciocínio foi desabilitado."
                    )
                )

                if model.get("min_reasoning_effort", None) is not None:
                    model_kwargs["reasoning"] = {
                        "effort": model.get("min_reasoning_effort", "none")
                    }

            temperature = max(temperature, model.get("min_temperatura", 0))
            top_p = max(top_p, model.get("min_top_p", 0))

            logger.info(
                Bcolors.string_bold_blue(
                    f"Modelo AzureChatOpenAI criado com os seguintes parâmetros: {model_kwargs}"
                )
            )

            return AzureChatOpenAI(
                azure_endpoint=kwargs["api_base"],
                azure_deployment=model["deployment_name"],
                api_version=model["version"],
                api_key=kwargs["api_key"],
                openai_api_type=(
                    kwargs["api_type"] if kwargs["api_type"] is not None else ""
                ),
                temperature=temperature,
                streaming=streaming,
                disable_streaming=disable_streaming,
                verbose=kwargs["verbose"],
                top_p=top_p,
                model_kwargs=model_kwargs,
                callbacks=kwargs["callbacks"],
                default_headers=headers,
            )

        def _create_azure_chattcu_model(
            self,
            model,
            headers,
            **kwargs,
        ):
            logger.info(Bcolors.string_bold_blue("Criando modelo AzureChatTCU"))

            temperature = kwargs.get("temperature", model.get("min_temperatura", 0))
            top_p = kwargs.get("top_p", model.get("min_top_p", 0.95))
            streaming = kwargs.get("stream", False)
            disable_streaming = kwargs.get("disable_streaming", not streaming)

            model_kwargs = {
                "max_completion_tokens": self._get_max_tokens(
                    kwargs["max_tokens_out"], model
                ),
            }

            if model.get("reasoning_support", False) and not kwargs.get(
                "raciocinio", True
            ):
                logger.info(
                    Bcolors.string_bold_orange(
                        f"Modelo {model['deployment_name']} suporta raciocínio, mas raciocínio foi desabilitado."
                    )
                )

                if model.get("min_reasoning_effort", None) is not None:
                    model_kwargs["reasoning"] = {
                        "effort": model.get("min_reasoning_effort", "none")
                    }
            elif model.get("reasoning_support", False):
                logger.info(
                    Bcolors.string_bold_green(
                        f"Modelo {model['deployment_name']} suporta raciocínio e raciocínio está habilitado."
                    )
                )
                model_kwargs["reasoning"] = {
                    # "effort": "high",
                    "effort": "medium",
                    "summary": "detailed",
                }

            temperature = max(temperature, model.get("min_temperatura", 0))
            # top_p = max(top_p, model.get("min_top_p", 0))
            top_p = None

            websearch = True
            if not kwargs.get("websearch", False):
                logger.info(
                    Bcolors.string_bold_orange(
                        f"Modelo {model['deployment_name']} suporta web search, mas web search foi desabilitada."
                    )
                )
                websearch = False

            logger.info(Bcolors.string_bold_red(json.dumps(model_kwargs, indent=4)))

            return AzureChatTCU(
                azure_endpoint=kwargs["api_base"],
                azure_deployment=model["deployment_name"],
                api_version=model["responses_api_version"],
                api_key=configs.APIM_OPENAI_API_KEY.get_secret_value(),
                azure_ad_token=get_bearer_token_provider(
                    DefaultAzureCredential(), "https://ai.azure.com/.default"
                )(),
                openai_api_type=configs.OPENAI_API_TYPE,
                temperature=temperature,
                top_p=top_p,
                streaming=streaming,
                disable_streaming=disable_streaming,
                verbose=True,
                default_headers={
                    **headers,
                    "model": model["deployment_name"],
                    "api-key": configs.APIM_OPENAI_API_KEY.get_secret_value(),
                },
                # model_kwargs=model_kwargs,
                callbacks=kwargs["callbacks"],
                use_responses_api=True,
                web_search=websearch,
                **model_kwargs,
            )

        def create_model(
            self,
            model: dict,
            **kwargs,
        ) -> Union[BaseChatModel, AsyncAzureOpenAI]:
            api_key = kwargs["api_key"]
            api_base = kwargs["api_base"]
            token: DecodedToken = kwargs["token"]
            execution_id = kwargs.get("execution_id")

            headers = self._build_headers(token, execution_id)

            if model["model_type"] == "LLM":
                if model.get("web_search_support", False):
                    return self._create_azure_chattcu_model(
                        model,
                        headers,
                        **kwargs,
                    )

                return self._create_azure_chat_openai(
                    model,
                    headers,
                    **kwargs,
                )

            if model["model_type"] == "ASR":
                return AsyncAzureOpenAI(
                    api_key=api_key,
                    api_version=model["version"],
                    azure_endpoint=api_base,
                    default_headers=headers,
                )

            raise ServiceException("Tipo de modelo não identificado!")

    class _VertexAIModelCreator(IModelCreator):
        def authenticate_vertex_ai(self, regiao="us-east1") -> bool:
            """Configura a autenticação para o Vertex AI SDK."""
            try:
                vertexai.init(location=regiao)
                logger.info(
                    "Vertex AI SDK inicializado (usado indiretamente pelo LangChain)."
                )
                return True
            except Exception as e:
                logger.info(
                    f"ERRO ao inicializar Vertex AI SDK ou definir credenciais: {e}"
                )
                return False

        def __get_model_config(self, model, **kwargs):
            model_config = {
                "location": model["regiao"],
                "model_name": model["deployment_name"],
                "temperature": kwargs.get("temperature", 0.5),
                "max_output_tokens": kwargs.get("max_tokens_out", 8192),
                "callbacks": kwargs.get(
                    "callbacks", [StreamingStdOutCallbackHandler()]
                ),
                "verbose": kwargs.get("verbose", True),
                "disable_streaming": (not kwargs.get("stream", False)),
                "top_p": kwargs.get("top_p", 0.95),
                "safety_settings": {
                    generative_models.HarmCategory.HARM_CATEGORY_HATE_SPEECH: generative_models.HarmBlockThreshold.OFF,
                    generative_models.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: generative_models.HarmBlockThreshold.OFF,
                    generative_models.HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: generative_models.HarmBlockThreshold.OFF,
                    generative_models.HarmCategory.HARM_CATEGORY_HARASSMENT: generative_models.HarmBlockThreshold.OFF,
                },
            }

            if (
                model.get("reasoning_support", False)
                and model.get("max_reasoning_tokens", 0) > 0
                and kwargs.get("raciocinio", False)
            ):
                logger.info(
                    Bcolors.string_bold_green(
                        f"Modelo {model['deployment_name']} tem suporte a raciocínio."
                        + f" Configurando budget de pensamento de {model.get('max_reasoning_tokens', 0)} tokens."
                    )
                )

                model_config["thinking_budget"] = model.get("max_reasoning_tokens", 0)
                model_config["include_thoughts"] = (
                    model.get("max_reasoning_tokens", 0) > 0
                )
            else:
                logger.info(
                    Bcolors.string_bold_orange(
                        f"Modelo {model['deployment_name']} não tem suporte a raciocínio ou raciocínio foi desabilitado."
                    )
                )
                model_config["thinking_budget"] = 0
                model_config["include_thoughts"] = False

            return model_config

        def create_model(
            self,
            model: dict,
            **kwargs,
        ) -> ChatVertexAI:
            logger.info(
                Bcolors.string_with_color(
                    Bcolors.WARNING,
                    f"Preparando para criar modelo Vertex AI {model['deployment_name']} na região {model['regiao']}",
                )
            )

            if not self.authenticate_vertex_ai(regiao=model["regiao"]):
                raise ServiceException(
                    "Erro ao autenticar no Vertex AI. Verifique as credenciais."
                )

            model_config = self.__get_model_config(model, **kwargs)

            if model.get("web_search_support", False) and kwargs.get(
                "websearch", False
            ):
                logger.info(
                    Bcolors.string_bold_green(
                        f"Modelo {model['deployment_name']} tem suporte a web search e web search está habilitada."
                        + " Criando modelo ChatTCUComBuscaGoogle."
                    )
                )
                return ChatTCUComBuscaGoogle(**model_config)

            logger.info(
                Bcolors.string_bold_orange(
                    f"Modelo {model['deployment_name']} não tem suporte a web search ou web search foi desabilitada."
                    + " Criando modelo ChatVertexAI padrão."
                )
            )
            return ChatVertexAI(**model_config)

    class _AWSModelCreator(IModelCreator):
        def create_model(
            self,
            model: dict,
            **kwargs,
        ) -> ChatBedrockConverse:
            temperature = kwargs["temperature"]
            top_p = kwargs["top_p"]
            stream = kwargs["stream"]
            verbose = kwargs["verbose"]
            callbacks = kwargs["callbacks"]
            max_tokens_out = kwargs["max_tokens_out"]
            is_with_tools = kwargs["is_with_tools"]

            max_output_tokens = self._get_max_tokens(max_tokens_out, model)

            try:
                for callback in callbacks:
                    if hasattr(callback, "set_is_with_tools"):
                        callback.set_is_with_tools(is_with_tools)
            except Exception as err:
                logger.error(err)

            if model.get("reasoning_support", False):
                additional_model_request_fields = {
                    "thinking": {
                        "type": "enabled",
                        "budget_tokens": model["max_reasoning_tokens"],
                    }
                }

                if not kwargs.get("raciocinio", True):
                    logger.info(
                        Bcolors.string_bold_orange(
                            f"Modelo {model['deployment_name']} tem suporte a raciocínio e raciocínio foi desabilitado."
                        )
                    )
                    if (
                        model.get("deployment_name", None)
                        != "us.anthropic.claude-opus-4-7"
                    ):
                        additional_model_request_fields = {
                            "thinking": {"type": "disabled"}
                        }
                    else:
                        # additional_model_request_fields = {
                        #     "thinking": {"type": "adaptive"},
                        #     "output_config": {"effort": "low"},
                        # }
                        additional_model_request_fields = None
                else:
                    logger.info(
                        Bcolors.string_bold_green(
                            f"Modelo {model['deployment_name']} tem suporte a raciocínio e raciocínio está habilitado."
                        )
                    )
                    if (
                        model.get("deployment_name", None)
                        == "us.anthropic.claude-opus-4-7"
                    ):
                        additional_model_request_fields = {
                            "thinking": {"type": "adaptive"},
                            "output_config": {"effort": "high"},
                        }

                if model["deployment_name"] in "us.deepseek.r1-v1:0":
                    return ChatBedrockConverse(
                        aws_access_key_id=configs.AWS_BEDROCK_ACCESS_KEY.get_secret_value(),
                        aws_secret_access_key=configs.AWS_BEDROCK_SECRET_ACCESS_KEY.get_secret_value(),
                        model=model["deployment_name"],
                        region_name=model["regiao"],
                        max_tokens=max_output_tokens,
                        temperature=1,
                        top_p=None,
                        verbose=verbose,
                        disable_streaming=(not stream),
                        callbacks=(callbacks),
                    )

                return ChatBedrockConverse(
                    aws_access_key_id=configs.AWS_BEDROCK_ACCESS_KEY.get_secret_value(),
                    aws_secret_access_key=configs.AWS_BEDROCK_SECRET_ACCESS_KEY.get_secret_value(),
                    model=model["deployment_name"],
                    region_name=model["regiao"],
                    max_tokens=max_output_tokens,
                    temperature=1,
                    top_p=None,
                    verbose=verbose,
                    disable_streaming=(not stream),
                    callbacks=(callbacks),
                    additional_model_request_fields=additional_model_request_fields,
                )

            logger.info(
                Bcolors.string_bold_red(
                    f"Modelo {model['deployment_name']} não tem suporte a raciocínio."
                )
            )

            return ChatBedrockConverse(
                aws_access_key_id=configs.AWS_BEDROCK_ACCESS_KEY.get_secret_value(),
                aws_secret_access_key=configs.AWS_BEDROCK_SECRET_ACCESS_KEY.get_secret_value(),
                model=model["deployment_name"],
                region_name=model["regiao"],
                max_tokens=max_output_tokens,
                temperature=temperature,
                top_p=top_p,
                verbose=verbose,
                disable_streaming=(not stream),
                callbacks=(callbacks),
            )

    @staticmethod
    def _validade_kwargs(token: DecodedToken, model: dict, kwargs: dict) -> dict:
        default_callbacks = [
            QuotaCallback(model, token.login, kwargs.get("prompt", None))
        ]

        newkwargs = {
            "temperature": kwargs.get("temperature", model.get("min_temperatura", 0)),
            "top_p": kwargs.get("top_p", model.get("min_top_p", 0.95)),
            "api_base": kwargs.get("api_base", configs.APIM_OPENAI_API_BASE),
            "api_key": kwargs.get(
                "api_key", configs.APIM_OPENAI_API_KEY.get_secret_value()
            ),
            "api_type": kwargs.get("api_type", None),
            "stream": kwargs.get("stream", False),
            "verbose": kwargs.get("verbose", False),
            "callbacks": kwargs.get("callbacks", None),
            "max_tokens_out": kwargs.get("max_tokens_out", 0),
            "is_with_tools": kwargs.get("is_with_tools", False),
            "websearch": kwargs.get("websearch", False),
            "raciocinio": kwargs.get("raciocinio", True),
        }

        if newkwargs["callbacks"] is None:
            newkwargs["callbacks"] = default_callbacks
        else:
            newkwargs["callbacks"].extend(default_callbacks)

        return newkwargs

    @staticmethod
    def get_model(
        token: DecodedToken,
        model: dict,
        **kwargs,
    ) -> Union[BaseChatModel, AsyncAzureOpenAI]:
        creators = {
            "AZURE": ModelFactory._AzureModelCreator(),
            # "GOOGLE": ModelFactory._GoogleModelCreator(),
            "AWS": ModelFactory._AWSModelCreator(),
            "VERTEXAI": ModelFactory._VertexAIModelCreator(),
        }

        if "fornecedora" not in model:
            raise ServiceException("Fornecedora do modelo não informada!")

        provider = model.get("fornecedora")
        if provider not in creators:
            raise ServiceException("Fornecedora do modelo desconhecida!")

        logger.info(
            f"Fabricando o modelo {model['deployment_name']} da fornecedora {model['fornecedora']}"
        )

        execution_id = uuid.uuid4()

        return creators[provider].create_model(
            model=model,
            token=token,
            execution_id=execution_id,
            **ModelFactory._validade_kwargs(token, model, kwargs),
        )

    @staticmethod
    def get_generic_azure_openai_model(
        token: DecodedToken,
        model: dict,
        api_key: str,
        api_base: str,
        verbose: Optional[bool] = False,
    ) -> AsyncAzureOpenAI:
        logger.info(
            (
                f"Fabricando de forma genérica o modelo {model['deployment_name']} "
                + f"da fornecedora {model['fornecedora']}"
            )
        )
        execution_id = uuid.uuid4()
        modelo = AsyncAzureOpenAI(
            api_key=api_key,
            api_version=model["version"],
            azure_endpoint=api_base,
            default_headers={
                "usuario": token.login,
                "desenvol": str(DESENVOLVEDOR in token.siga_roles).lower(),
                "execution_id": str(execution_id),
            },
        )

        return modelo
