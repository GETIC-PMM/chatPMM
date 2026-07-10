import json
import logging
import os
import sys
import time
from functools import lru_cache
from typing import Optional
from uuid import UUID

import hvac
from azure.identity import DefaultAzureCredential
from azure.monitor.opentelemetry import configure_azure_monitor
from hvac.api.auth_methods import Kubernetes
from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    PlainSerializer,
    SecretStr,
    computed_field,
)
from pydantic_settings import (
    AzureKeyVaultSettingsSource,
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)
from typing_extensions import Annotated

_logger = logging.getLogger(__name__)

_PROFILE = os.environ["PROFILE"]

os.environ["BASE_DOMAIN"] = (
    "producao.rancher.tcu.gov.br"
    if _PROFILE in ["prod", "homol"]
    else "desenvol.rancher.tcu.gov.br"
)


def _get_credential(profile: str):
    token_file = "/var/run/secrets/kubernetes.io/serviceaccount/token"
    if profile == "prod" and os.path.isfile(token_file):
        with open(token_file, encoding="utf-8") as file:
            try:
                jwt = file.read()
                hv_client = hvac.Client(url="http://vault.vault:8200", verify=False)
                Kubernetes(hv_client.adapter).login(role="openai-azure", jwt=jwt)

                response = hv_client.secrets.kv.read_secret_version(
                    path=f"NIA/chattcu/{profile}"
                )
                os.environ["AZURE_TENANT_ID"] = response["data"]["data"][
                    "AZURE_TENANT_ID"
                ]
                os.environ["AZURE_CLIENT_ID"] = response["data"]["data"][
                    "AZURE_CLIENT_ID"
                ]
                os.environ["AZURE_CLIENT_SECRET"] = response["data"]["data"][
                    "AZURE_CLIENT_SECRET"
                ]

            # pylint: disable=broad-exception-caught
            except Exception as e:
                _logger.error(e)
                sys.exit(1)
    return DefaultAzureCredential()


_ENV_PATH = "src/conf"
_env_file = [f"{_ENV_PATH}/.env.shared"]
if _PROFILE == "local":
    _env_file = _env_file + [
        f"{_ENV_PATH}/.env.local.shared",
        ".env.local",
    ]
else:
    _env_file = _env_file + [
        f"{_ENV_PATH}/.env.{_PROFILE}",
    ]


class _PreConfigs(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_env_file,
        env_file_encoding="utf-8",
        case_sensitive=True,
        frozen=True,
        extra="ignore",
    )

    AZURE_KEYVAULT_URL: str


_preconfigs = _PreConfigs()  # pyright: ignore [reportCallIssue]


serializer_uuid = Annotated[UUID, PlainSerializer(lambda v: str(v), return_type=str)]


class AuthorizatedFrontends(BaseModel):
    model_config = ConfigDict(serialize_by_alias=True, frozen=True)

    CHATTCU_BROWSER: serializer_uuid = Field(alias="chattcu-browser")
    CHATTCU_BROWSER_DEV: serializer_uuid = Field(alias="chattcu-browser-dev")
    # Source: https://learn.microsoft.com/en-us/microsoftteams/platform/tabs/how-to/authentication/tab-sso-register-aad#to-configure-authorized-client-application
    MS_TEAMSAPP_MOBILE_DESK: serializer_uuid = Field(alias="ms-teamsapp-mobile-desk")
    MS_TEAMSAPP_WEB: serializer_uuid = Field(alias="ms-teamsapp-web")

    @computed_field()
    @property
    def get_list(self) -> list[str]:
        values = dict(self).values()
        return [str(v) for v in values if v]


class AuthorizatedAudiences(BaseModel):
    model_config = ConfigDict(serialize_by_alias=True, frozen=True)

    CHATTCU_BACK: serializer_uuid = Field(alias="chattcu")
    CHATTCU_BACK_DEV: serializer_uuid = Field(alias="chattcu-dev")
    CHATTCU_TEAMSAPP: serializer_uuid = Field(alias="chattcu-teamsapp")
    CHATTCU_TEAMSAPP_DEV: serializer_uuid = Field(alias="chattcu-teamsapp-dev")
    CHATTCU_TEAMSAPP_HOMOL: Annotated[
        Optional[serializer_uuid], Field(alias="chattcu-teamsapp-homol")
    ] = None
    CHATTCU_TEAMSAPP_LOCAL: Annotated[
        Optional[serializer_uuid], Field(alias="chattcu-teamsapp-local")
    ] = None

    @computed_field()
    @property
    def LIST_OF_AUTHORIZATED_AUDIENCES(self) -> list[str]:
        values = dict(self).values()
        return [str(v) for v in values if v]


class PyJWTConfigs(BaseModel):
    model_config = ConfigDict(serialize_by_alias=True, frozen=True)

    class PyJWTOptions(BaseModel):
        verify_exp: bool
        verify_signature: bool
        verify_aud: bool

    authorized_audiencies: AuthorizatedAudiences
    jwks_url: str
    algorithms: list[str]
    options: PyJWTOptions

    @computed_field()
    @property
    def audience(self) -> list[str]:
        return self.authorized_audiencies.LIST_OF_AUTHORIZATED_AUDIENCES


cache_file = ".env.local.cached"


def cache_estah_ativo_e_valido():
    if cache_estah_ativo() and cache_eh_valido(cache_file, 12):
        return True

    return False


def cache_estah_ativo():
    if _PROFILE == "local":
        return True
    return False


def cache_eh_valido(file_path, elapsed_time_hours):
    if not os.path.exists(file_path):
        return False

    modified_time = os.path.getmtime(file_path)
    current_time = time.time()
    if (current_time - modified_time) > elapsed_time_hours * 3600:
        os.remove(file_path)
        return False

    return True


exclude_fields = {
    "AUTHORIZATED_FRONTENDS": {
        "get_list": True,
    },
    "PYJWT_CONFIGS": {
        "authorized_audiencies": {
            "LIST_OF_AUTHORIZATED_AUDIENCES": True,
        },
        "audience": True,
    },
}


@lru_cache(maxsize=1)
def get_configs():
    configs = None
    if cache_estah_ativo():
        _env_file.append(cache_file)
        configs = _Configs()  # pyright: ignore [reportCallIssue]
        if not cache_eh_valido(cache_file, 12):
            with open(cache_file, "a", encoding="utf-8") as file:
                for key, value in configs.model_dump(exclude=exclude_fields).items():
                    if isinstance(value, SecretStr):
                        value = value.get_secret_value()

                    value = json.dumps(value, ensure_ascii=False)
                    file.write(f"{key}={value}{os.linesep}")

            os.chmod(cache_file, 0o600)

    else:
        configs = _Configs()  # pyright: ignore [reportCallIssue]

    if not _PROFILE in ["test", "local"]:
        os.environ["OTEL_PYTHON_EXCLUDED_URLS"] = "api/health/.*"
        configure_azure_monitor(
            connection_string=configs.APPLICATIONINSIGHTS_CONNECTION_STRING.get_secret_value(),
            logger_name="src",
        )
    return configs


class _Configs(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_env_file,
        env_file_encoding="utf-8",
        case_sensitive=True,
        frozen=True,
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        if _PROFILE == "test" or cache_estah_ativo_e_valido():
            return (init_settings, env_settings, dotenv_settings, file_secret_settings)

        az_key_vault_settings = AzureKeyVaultSettingsSource(
            settings_cls, _preconfigs.AZURE_KEYVAULT_URL, _get_credential(_PROFILE)
        )
        return (
            init_settings,
            env_settings,
            dotenv_settings,
            file_secret_settings,
            az_key_vault_settings,
        )

    APIM_OPENAI_API_BASE: str
    APIM_OPENAI_API_KEY: SecretStr = Field(
        validation_alias=AliasChoices("APIM_OPENAI_API_KEY", "APIM-OPENAI-API-KEY")
    )

    APPLICATIONINSIGHTS_CONNECTION_STRING: SecretStr = Field(
        validation_alias=AliasChoices(
            "APPLICATIONINSIGHTS_CONNECTION_STRING",
            "APPLICATIONINSIGHTS-CONNECTION-STRING",
        )
    )

    AUTENTICACAO_REST_URL: str
    AUTH_JWT_MS_URL: str
    AUTH_REDIS_URL: str

    AUTHORIZATED_FRONTENDS: AuthorizatedFrontends = Field(
        validation_alias=AliasChoices(
            "AUTHORIZATED_FRONTENDS", "AUTHORIZATED-FRONTENDS"
        )
    )

    AWS_BEDROCK_ACCESS_KEY: SecretStr = Field(
        validation_alias=AliasChoices(
            "AWS_BEDROCK_ACCESS_KEY", "AWS-BEDROCK-ACCESS-KEY"
        )
    )
    AWS_BEDROCK_SECRET_ACCESS_KEY: SecretStr = Field(
        validation_alias=AliasChoices(
            "AWS_BEDROCK_SECRET_ACCESS_KEY", "AWS-BEDROCK-SECRET-ACCESS-KEY"
        )
    )

    AZURE_BLOB_STG_KEY: SecretStr = Field(
        validation_alias=AliasChoices("AZURE_BLOB_STG_KEY", "AZURE-BLOB-STG-KEY")
    )
    AZURE_BLOB_STG_NAME: str
    AZURE_COSMOS_CONNECT_STR: SecretStr = Field(
        validation_alias=AliasChoices(
            "AZURE_COSMOS_CONNECT_STR", "AZURE-COSMOS-CONNECT-STR"
        )
    )
    AZURE_FUNC_INDEX_TRECHOS: str
    AZURE_FUNC_INDEX_RESUMO: str
    AZURE_KEYVAULT_URL: str
    AZURE_OPENAI_POC_EASTUS2_API_KEY: SecretStr = Field(
        validation_alias=AliasChoices(
            "AZURE_OPENAI_POC_EASTUS2_API_KEY", "AZURE-OPENAI-POC-EASTUS2-API-KEY"
        )
    )
    AZURE_OPENAI_POC_EASTUS2_ENDPOINT: str
    AZURE_SEARCH_DOCS_URL: str
    AZURE_SEARCH_DOCS_KEY: SecretStr = Field(
        validation_alias=AliasChoices("AZURE_SEARCH_DOCS_KEY", "AZURE-SEARCH-DOCS-KEY")
    )

    AZURE_SEARCH_SISTEMAS_URL: str
    AZURE_SEARCH_SISTEMAS_KEY: SecretStr = Field(
        validation_alias=AliasChoices(
            "AZURE_SEARCH_SISTEMAS_KEY", "AZURE-SEARCH-SISTEMAS-KEY"
        )
    )

    BASE_DOCUMENTO_URL: str
    BASE_DOCUMENTO_NOVO_URL: str

    BASE_DOMAIN: str

    BASE_PROCESSO_URL: str
    BASE_PROCESSO_NOVO_URL: str

    BASE_GRH_URL: str

    BASE_UNIDADES_URL: str

    ELASTIC_LOGIN: SecretStr = Field(
        validation_alias=AliasChoices("ELASTIC_LOGIN", "ELASTIC-LOGIN")
    )

    ELASTIC_PASSWORD: SecretStr = Field(
        validation_alias=AliasChoices("ELASTIC_PASSWORD", "ELASTIC-PASSWORD")
    )
    ELASTIC_URL: str

    GABI_URL: str

    GCP_GEMINI_SECRET: SecretStr = Field(
        validation_alias=AliasChoices("GCP_GEMINI_SECRET", "GCP-GEMINI-SECRET")
    )

    OPENAI_API_BASE: str
    OPENAI_API_KEY: SecretStr = Field(
        validation_alias=AliasChoices("OPENAI_API_KEY", "OPENAI-API-KEY")
    )
    OPENAI_API_REALTIME_KEY: SecretStr = Field(
        validation_alias=AliasChoices(
            "OPENAI_API_REALTIME_KEY", "OPENAI-API-REALTIME-KEY"
        )
    )
    OPENAI_API_TYPE: str
    OPENAI_API_VERSION: str

    PROFILE: str = _PROFILE

    PYJWT_CONFIGS: PyJWTConfigs = Field(
        validation_alias=AliasChoices("PYJWT_CONFIGS", "PYJWT-CONFIGS")
    )

    QUOTA_GET_URL: str
    QUOTA_QUERY_KEY: SecretStr = Field(
        validation_alias=AliasChoices("QUOTA_QUERY_KEY", "QUOTA-QUERY-KEY")
    )
    QUOTA_UPDATE_URL: str

    REDIS_MESSAGE_URL: str
    REDIS_MESSAGE_PASSWORD: SecretStr = Field(
        validation_alias=AliasChoices(
            "REDIS_MESSAGE_PASSWORD", "REDIS-MESSAGE-PASSWORD"
        )
    )

    SIGA_PROFILE: Optional[str] = None

    SIGA_EXTERNO_URL: str

    SISTEMA_GER_DOC_URL: str

    SSO_URL: str

    SISTEMA_USUARIO: SecretStr = Field(
        validation_alias=AliasChoices("SISTEMA_USUARIO", "USUARIO-SISTEMA")
    )
    SISTEMA_SENHA: SecretStr = Field(
        validation_alias=AliasChoices("SISTEMA_SENHA", "SENHA-SISTEMA")
    )

    if PROFILE not in ["test", "aceite"]:
        LANGFUSE_SECRET_KEY: str = Field(
            validation_alias=AliasChoices("LANGFUSE_SECRET_KEY", "LANGFUSE-SECRET-KEY")
        )

        LANGFUSE_PUBLIC_KEY: str = Field(
            validation_alias=AliasChoices("LANGFUSE_PUBLIC_KEY", "LANGFUSE-PUBLIC-KEY")
        )

        LANGFUSE_HOST: str = Field(
            validation_alias=AliasChoices("LANGFUSE_HOST", "LANGFUSE-HOST")
        )

    AUTHORIZED_APP_REGISTRATION: Annotated[
        dict[str, str],
        Field(
            description="""
                Até o momento, esse campo é apenas de caráter consultivo e visa apenas
                manter versionado todos os 'Apps Registrations' com acesso autorizados
                a API do ChatTCU
            """
        ),
    ] = {
        "95934787-89ca-4bf5-bfaf-8fa1449d4430": "e-TCU",
        "2f203c17-496e-4a38-9804-1f6691d43b9f": "e-TCU Administrativo",
        "dbcf1728-9c95-4100-ac61-c308496a8e0e": "e-TCU Administrativo - Dev",
        "87ace3ff-ab6f-42a7-8426-ebb4d81bac80": "eControle - Aceite",
        "dec681ae-9eb6-41b2-9f80-e5c2cf9e2478": "eControle - Dev",
        "265604f9-9277-4406-843b-d112a9b8f099": "TCU Mobile",
        "b889522c-573e-4938-9f2f-ec58864914d0": "Parecer-Assistido-MPTCU",
        "eeb0da8a-15c0-4187-a613-5638ca9da46a": "Parecer-Assistido-MPTCU - Dev",
        "b8f5a697-d25e-4624-baea-25dd794eaaa4": "Zello",
        "6f46626b-145e-43da-bde2-74e7d6901f6b": "Zello - Dev",
        "11b8dba2-322c-4657-a1c5-c99d2fafee76": "Instrução Assistida",
        "0450468c-c0b1-4c40-b2b7-4aef93d29302": "Instrução Assistida - Dev",
        "2acacabe-783e-4fd2-a9d8-cb2d783d55f0": "chattcu-api",
        "7737c503-46ac-497a-8f2c-85f25d61dbee": "chattcu-browser",
        "d99f3abb-7682-4c0a-9bc9-b6d1a564d6ad": "chattcu-browser-dev",
        "49a78e66-e0f6-4490-b1f3-d73ea4456151": "chattcu-teamsapp",
        "94622703-6692-4706-a33c-7ac010d204c9": "chattcu-teamsapp-dev",
        "8813352f-08df-4765-96c4-f72fc30e9231": "chattcu-teamsapp-homol",
        "382c6858-c39a-48e4-8eee-d6c475904e90": "chattcu-teamsapp-local",
        "df44fc63-bf2e-4eae-935e-1a5635c704b5": "CopilotTCU - API do ChatTTCU",
        "9ec30ef9-5f7b-4e4f-97f7-8ebebf5e8f7a": "LlmWrapper",
        "1fec8e78-bce4-4aaf-ab1b-5451cc387264": "Microsoft Teams",
        "5e3ce6c0-2b1f-4285-8d4b-75ee78787346": "Microsoft Teams Web Client",
        "71d8cb28-8db1-44c3-ad19-a6e5b10752bf": "SAGAS",
        "3b433970-401d-427f-9d1e-bc59d62a7fed": "SAGAS - Dev",
        "a21cb3b1-521b-41be-bda8-b9dc341a1439": "APEX_ASPAR_SISPAR_P - PROD",
        "3b433970-401d-427f-9d1e-bc59d62a7fed": "APEX_ASPAR_SISPAR_P - DEV",
        "74d40a56-0bbd-4299-97cf-1b4dd1d78a1f": "APEX_STI_API - DEV",
        "030fcd85-c99d-408d-b65b-74ef62a7bfce": "APEX_STI_API - PROD",
        "7aeeb98b-da49-44c5-9631-9844c8044d3a": "detecta-dev",
        "cec7bbde-8cd2-47f5-b25c-adb5ee3f9108": "acompanhamento-compras-dev",
        "9faed3e0-8910-4fea-b048-606cebc6786a": "pesquisa-integrada-dev",
        "cbf7893c-cec5-4550-b9c9-892183a39865": "detecta",
        "4a4ce56f-6c43-4c38-8e04-2b166400aed3": "acompanhamento-compras",
        "c4ea9404-3fb4-4555-b3f7-622dfebffe9a": "pesquisa-integrada",
    }
