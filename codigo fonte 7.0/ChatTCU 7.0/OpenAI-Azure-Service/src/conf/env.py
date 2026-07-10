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
    if _PROFILE == "prod"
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
if _PROFILE in ["local", "dev"]:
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


# pyright: ignore [reportCallIssue]
_preconfigs = _PreConfigs()

serializer_uuid = Annotated[UUID, PlainSerializer(lambda v: str(v), return_type=str)]


class AuthorizatedFrontends(BaseModel):
    model_config = ConfigDict(serialize_by_alias=True, frozen=True)

    CHATTCU_BROWSER: serializer_uuid = Field(alias="chattcu-browser")
    CHATTCU_BROWSER_DEV: serializer_uuid = Field(alias="chattcu-browser-dev")
    MS_TEAMSAPP_MOBILE_DESK: serializer_uuid = Field(alias="ms-teamsapp-mobile-desk")
    MS_TEAMSAPP_WEB: serializer_uuid = Field(alias="ms-teamsapp-web")
    N8N_WORKFLOW_CHATTCU: serializer_uuid = Field(alias="n8n-workflow-chattcu")
    LABCONTAS_ASSIST_USER: serializer_uuid = Field(alias="labcontas-assist-user")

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
    if cache_estah_ativo() and cache_file_eh_valido():
        return True

    return False


def cache_estah_ativo():
    if _PROFILE == "local":
        return True
    return False


def cache_file_eh_valido(file_path=cache_file, elapsed_time_hours=12):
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


def __escrever_arquivo_cache(configs, campos_excluidos):
    """Função auxiliar para escrever configurações no arquivo de cache."""
    with open(cache_file, "a", encoding="utf-8") as arquivo:
        for chave, valor in configs.model_dump(exclude=campos_excluidos).items():
            if isinstance(valor, SecretStr):
                valor = valor.get_secret_value()
            valor = json.dumps(valor, ensure_ascii=False)
            arquivo.write(f"{chave}={valor}{os.linesep}")
    os.chmod(cache_file, 0o600)


@lru_cache(maxsize=1)
def get_configs():
    """Obtém as configurações, utilizando cache se disponível."""
    if not cache_estah_ativo():
        # pyright: ignore [reportCallIssue]
        return _Configs()

    _env_file.append(cache_file)
    # pyright: ignore [reportCallIssue]
    configs = _Configs()
    if not cache_file_eh_valido():
        __escrever_arquivo_cache(configs, exclude_fields)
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

    APIM_SCOPES: list[str] = ["api://6c4b3e6b-50d4-4454-8850-4c55401c1159/.default"]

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
    BASE_ECONTROLE_URL: str
    BASE_URL_COMUNICACOES_NOVO: str

    BASE_DOMAIN: str

    BASE_PROCESSO_URL: str
    BASE_PROCESSO_NOVO_URL: str
    BASE_PROCESSO_ADMINISTRATIVO_URL: str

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

    CHATTCU_BACK_CLIENT_ID: str
    N8N_CLIENTE_ID: str
    CHATTCU_BACK_CLIENT_SECRET: SecretStr = Field(
        validation_alias=AliasChoices(
            "CHATTCU_BACK_CLIENT_SECRET", "CHATTCU-BACK-CLIENT-SECRET"
        )
    )

    TENANT_ID: str = "bf158188-9a11-44c2-b7fc-21e85613ba27"

    CHATTCU_MCP_SERVER: str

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

    SIGA_PROFILE: Optional[str] = None

    SIGA_EXTERNO_URL: str

    SISTEMA_GER_DOC_URL: str

    SSO_URL: str
    AMBIENTE_APEX: str

    SISTEMA_USUARIO: SecretStr = Field(
        validation_alias=AliasChoices("SISTEMA_USUARIO", "USUARIO-SISTEMA")
    )
    SISTEMA_SENHA: SecretStr = Field(
        validation_alias=AliasChoices("SISTEMA_SENHA", "SENHA-SISTEMA")
    )

    AUTHORIZED_APP_REGISTRATION: Annotated[
        dict[str, str],
        Field(
            description="""
                Mapa client_id -> display_name dos Apps com acesso autorizado
                à API do ChatTCU.

                Campo de caráter **apenas consultivo**: não participa do
                fluxo de autenticação/autorização.

                Sua única finalidade é facilitar análises de telemetria
                (logs e traces), permitindo identificar cada app pelo
                display_name em vez do client_id (UUID opaco).
            """
        ),
    ] = {
        # acompanhamento-compras
        "4a4ce56f-6c43-4c38-8e04-2b166400aed3": "acompanhamento-compras",
        "cec7bbde-8cd2-47f5-b25c-adb5ee3f9108": "acompanhamento-compras-dev",
        # APEX
        "01e02658-b7bd-431c-85fe-af95f6d4858b": "APEX_ASPAR_SISPAR_P - DEV",
        "a21cb3b1-521b-41be-bda8-b9dc341a1439": "APEX_ASPAR_SISPAR_P - PROD",
        "ddf9955b-b56d-43db-91ad-b6c823b5b81f": "APEX_DESENV_RECLAME_BRASIL - DEV",
        "374e4164-f6ed-422b-80e8-c8408abd2788": "APEX_DESENV_RECLAME_BRASIL - PROD",
        "59d2af8f-ad96-49ed-baac-180654cc8cce": "APEX_ISC_ISCNET2_P - DEV",
        "22b4e815-20a8-48b0-bfab-7477d83840f9": "APEX_ISC_ISCNET2_P - PROD",
        "1e6255ec-20f6-4e57-99f9-1d71808ecac5": "APEX_SEGEDAM_AQUISICOES - DEV",
        "93bc421a-9e3a-4226-9275-06a0d37286f7": "APEX_SEGEDAM_AQUISICOES - PROD",
        "349d6cea-661e-4fd4-ac22-96b392a0d1b4": "APEX_SEGEDAM_CAS_P - DEV",
        "8950a743-4c15-4f70-b8f7-39cf36d05a1d": "APEX_SEGEDAM_CAS_P - PROD",
        "316e80c7-9ba1-4bd9-9ceb-73ef4a041db2": "APEX_SEGEDAM_SGDP - DEV",
        "017fd188-99ed-4d87-a04a-81a6bf48e601": "APEX_SEGEDAM_SGDP - PROD",
        "d30b58dd-130a-4791-a16e-54aefac4581d": "APEX_SEGEDAM_TIC - DEV",
        "3945bb4e-9279-4789-950b-e928293fb4de": "APEX_SEGEDAM_TIC - PROD",
        "efeb7fa8-2b15-4ad1-aff8-0bca24ff83d8": "APEX_SEGEP_FORMULARIOS_P - DEV",
        "2006f9a0-8834-4d52-aff4-63a13894fdb2": "APEX_SEGEP_FORMULARIOS_P - PROD",
        "b47eed70-613d-4a7d-a315-e718d4fb1d40": "APEX_SEGEP_MOVIMENTACAO2_P - DEV",
        "cd951780-9be6-4283-944c-55f720d023c1": "APEX_SEGEP_MOVIMENTACAO2_P - PROD",
        "a362af00-a369-49e6-b973-6a997886198a": "APEX_SELIP_FISCALIZA - DEV",
        "f62843a8-b4f8-4344-b718-edb57ac33287": "APEX_SELIP_FISCALIZA - PROD",
        "d07b47f2-ac47-4349-9ad2-98daaa577e4c": "APEX_SEPROD_CERTIDAO_P - DEV",
        "7b23050b-860d-4cd0-8050-5e9289adbda3": "APEX_SEPROD_CERTIDAO_P - PROD",
        "74d40a56-0bbd-4299-97cf-1b4dd1d78a1f": "APEX_STI_API - DEV",
        "030fcd85-c99d-408d-b65b-74ef62a7bfce": "APEX_STI_API - PROD",
        "00b807ee-47e6-4918-94d7-f53da0fe04eb": "APEX_STI_ENEM - DEV",
        "1cca0bb8-887d-4c95-9e3e-d1edd7ac4034": "APEX_STI_ENEM - PROD",
        "632a6767-eb9a-45f5-b686-0c05fab04862": "APEX_TCU_AVALIACAO_CORRUPCAO - DEV",
        "a0549ef6-4490-40ab-958c-507f4f332653": "APEX_TCU_AVALIACAO_CORRUPCAO - PROD",
        # Auditoria Contínua
        "6cb5058d-6096-49ce-8cec-f8fa2ee8e8a3": "Auditoria Contínua de Editais de Obras Públicas (Dev)",
        # Buscador-NFE
        "ba13ea49-f13b-4774-8c0d-e0f8c87c4d00": "Buscador-NFE [svc]",
        "935db948-582c-4733-81c2-16d7f0a0d717": "Buscador-NFE [svc] (Dev)",
        # ChatTCU
        "d17f9b30-94ec-4e8b-8ff8-998c1bf741cd": "ChatTCU",
        "962174c6-13c1-446e-a736-79ddf3ec57d9": "ChatTCU (Dev)",
        "64982b81-d0a9-433b-b4c8-b1769b9c90e1": "ChatTCU Indice Carga",
        "91bc5742-8028-4774-b801-3a1aacb253d3": "ChatTCU Indice Carga (DEV)",
        "2acacabe-783e-4fd2-a9d8-cb2d783d55f0": "chattcu-api",
        "7737c503-46ac-497a-8f2c-85f25d61dbee": "chattcu-browser",
        "d99f3abb-7682-4c0a-9bc9-b6d1a564d6ad": "chattcu-browser-dev",
        "d5bd2a8c-1245-44eb-a8a0-0262c2f119b7": "chattcu-mcp-servers",
        "c7ce75b8-e888-4e3d-93de-e451f91695a6": "chattcu-mcp-servers-dev",
        "49a78e66-e0f6-4490-b1f3-d73ea4456151": "chattcu-teamsapp",
        "94622703-6692-4706-a33c-7ac010d204c9": "chattcu-teamsapp-dev",
        "8813352f-08df-4765-96c4-f72fc30e9231": "chattcu-teamsapp-homol",
        "382c6858-c39a-48e4-8eee-d6c475904e90": "chattcu-teamsapp-local",
        # CopilotTCU
        "df44fc63-bf2e-4eae-935e-1a5635c704b5": "CopilotTCU - API do ChatTCU",
        # detecta
        "cbf7893c-cec5-4550-b9c9-892183a39865": "detecta",
        "7aeeb98b-da49-44c5-9631-9844c8044d3a": "detecta-dev",
        # e-TCU
        "95934787-89ca-4bf5-bfaf-8fa1449d4430": "e-TCU",
        "2f203c17-496e-4a38-9804-1f6691d43b9f": "e-TCU Administrativo",
        "dbcf1728-9c95-4100-ac61-c308496a8e0e": "e-TCU Administrativo - Dev",
        # eControle
        "feb204f6-eb72-40e7-b871-b851989e5891": "eControle [svc]",
        "e6340b51-267b-4f81-8cf8-8a502b6f9c2f": "eControle [svc] (Aceite)",
        "a6914407-b1dd-4416-93dd-5e379563dbe7": "eControle [svc] (Dev)",
        "01ff85bd-01e9-485e-b8b3-169f550dc4fb": "eControle [user]",
        "87ace3ff-ab6f-42a7-8426-ebb4d81bac80": "eControle [user] (Aceite)",
        "dec681ae-9eb6-41b2-9f80-e5c2cf9e2478": "eControle [user] (Dev)",
        # Instrução Assistida
        "11b8dba2-322c-4657-a1c5-c99d2fafee76": "Instrução Assistida",
        "0450468c-c0b1-4c40-b2b7-4aef93d29302": "Instrução Assistida - Dev",
        # LabContas Assist
        "6f6e349e-53e0-4b8f-a196-7f54d97e4da0": "LabContas Assist [svc]",
        "fd196845-1bef-49cd-996c-c1500010b8dc": "LabContas Assist [user]",
        # Leitora Inteligente de Anexos (LIA)
        "b6294edf-52f3-47d1-bddb-7fe1a8890148": "Leitora Inteligente de Anexos (LIA)",
        "26070406-8733-4b37-9453-119a87dd5282": "Leitora Inteligente de Anexos (LIA) - Dev",
        # Licenciamento Ambiental Federal (LAF)
        "1b194b6a-4d0b-438a-a29b-ab562d58cdaf": "Licenciamento Ambiental Federal (LAF)",
        "89e97b5f-0431-441e-b477-844824bc39d2": "Licenciamento Ambiental Federal (LAF) - Dev",
        # LlmWrapper
        "9ec30ef9-5f7b-4e4f-97f7-8ebebf5e8f7a": "LlmWrapper",
        # Microsoft Teams
        "1fec8e78-bce4-4aaf-ab1b-5451cc387264": "Microsoft Teams",
        "5e3ce6c0-2b1f-4285-8d4b-75ee78787346": "Microsoft Teams Web Client",
        # n8n
        "8ec6db1f-0f0d-46bf-adca-0dc36319f13f": "n8n-workflow-chattcu",
        # Normas
        "1ddc98c7-25c0-4daf-ab44-d8fd24483da9": "Normas [svc]",
        "589681d3-2021-4492-ad2f-417bef4f3286": "Normas [svc] (Dev)",
        "c8286652-e5a2-4eac-8930-61f917fbad2a": "Normas [user]",
        "5c2f383a-9da3-4f77-a27e-31ee5ee4d93f": "Normas [user] (Dev)",
        # Parecer-Assistido-MPTCU
        "b889522c-573e-4938-9f2f-ec58864914d0": "Parecer-Assistido-MPTCU",
        "eeb0da8a-15c0-4187-a613-5638ca9da46a": "Parecer-Assistido-MPTCU - Dev",
        # Pesquisa Integrada
        "39cee269-2bdb-46a8-9bb8-9c5b6bf81327": "Pesquisa Integrada [svc]",
        "6a82952c-9799-4d32-9b0e-0862f2b85d14": "Pesquisa Integrada [svc] (Dev)",
        "c4ea9404-3fb4-4555-b3f7-622dfebffe9a": "Pesquisa Integrada [user]",
        "9faed3e0-8910-4fea-b048-606cebc6786a": "Pesquisa Integrada [user] (Dev)",
        # SAGAS
        "71d8cb28-8db1-44c3-ad19-a6e5b10752bf": "SAGAS",
        "3b433970-401d-427f-9d1e-bc59d62a7fed": "SAGAS - Dev",
        # TCU Mobile
        "265604f9-9277-4406-843b-d112a9b8f099": "TCU Mobile",
        # Zabbix-ChatTCU
        "42840877-6985-4307-955f-333d48c29c12": "Zabbix-ChatTCU",
        "434ac768-1bc1-4eb2-81c5-02b666797335": "Zabbix-ChatTCU (Dev)",
        # Zello
        "b8f5a697-d25e-4624-baea-25dd794eaaa4": "Zello",
        "6f46626b-145e-43da-bde2-74e7d6901f6b": "Zello - Dev",
    }
