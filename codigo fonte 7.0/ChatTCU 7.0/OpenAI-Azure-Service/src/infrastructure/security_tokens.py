import logging
import unicodedata
from enum import Enum
from typing import Any, Optional, Self

from fastapi import HTTPException, status
from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from src.conf.env import get_configs

# from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.roles import COMUM, DESENVOLVEDOR, PREVIEW

configs = get_configs()
_logger = logging.getLogger(__name__)


class AuthMethod(str, Enum):
    """
    Representa o método de autenticação utilizado.

    Ref.: https://learn.microsoft.com/en-us/entra/identity-platform/access-token-claims-reference#payload-claims
    """

    NotEntraID = "-1"
    """
    Não autenticado via `MS EntraID`.
    """
    BrowserOrTeams = "0"
    """
    `Public Client`. P. ex., usuário autenticado via Browser ou Teams.
    """
    SystemWithSecret = "1"
    """
    `Confidencial Client` usando um Secret. P. ex., sistema autenticado.
    """
    SystemWithCert = "2"
    """
    `Confidencial Client` usando um Certificado.
    """


class RolesDeAcesso(str, Enum):
    """
    Contém as roles de acesso autorizadas no ChatTCU.
    """

    ACESSO_PADRAO = "acesso_padrao"
    """
    Role reservado para permitir acesso ao ChatTCU quando há participação direta de um
    usuário.
    """
    ACESSO_COMO_SISTEMA = "acesso_como_sistema"
    """
    Role reservado para permitir acesso ao ChatTCU diretamente via sistema (como
    tarefas/jobs agendados), sem interação/participação de usuário.
    """


class DecodedToken(BaseModel):
    raw_token: Optional[str] = None
    model_config = ConfigDict(frozen=True)

    # Campos originalmente vindos do SIGA (TCU). Fora do TCU não há SIGA, então
    # tornamos opcionais e preenchemos com os claims padrão do Entra ID quando
    # os campos siga_*/* não existem (login, nome, id do usuário).
    codigo_usuario: str = Field(
        default="", validation_alias=AliasChoices("siga_culs", "culs", "oid", "sub")
    )
    nome: str = Field(
        default="",
        validation_alias=AliasChoices("siga_nuls", "nuls", "name", "preferred_username"),
    )
    codigo_lotacao: str = Field(
        default="", validation_alias=AliasChoices("siga_clot", "clot")
    )
    lotacao: str = Field(default="", validation_alias=AliasChoices("siga_slot", "slot"))
    nome_lotacao_completo: str = Field(
        default="", validation_alias=AliasChoices("siga_lot", "lot")
    )
    login: str = Field(
        default="",
        validation_alias=AliasChoices(
            "siga_luls", "luls", "preferred_username", "upn", "sub"
        ),
    )
    siga_roles: list[str] = Field(default=[COMUM], validation_alias="siga_roles")
    ufp: Optional[str] = None

    @field_validator("nome")
    @classmethod
    def remover_acentos_nome(cls, nome: str) -> str:
        if nome:
            # Normaliza a string para a forma NFKD, separando os caracteres dos seus acentos
            nfkd = unicodedata.normalize("NFKD", nome)
            # Remove os caracteres de acentuação (diacríticos)
            nome_sem_acentos = "".join(
                [c for c in nfkd if not unicodedata.combining(c)]
            )

            return nome_sem_acentos
        return nome

    @field_validator("siga_roles")
    @classmethod
    def local_siga_roles(cls, v: list[str]) -> list[str]:
        roles = v
        if configs.PROFILE == "local":
            match configs.SIGA_PROFILE:
                case "PERFIL_COMUM":
                    roles = [COMUM]
                case "PERFIL_PREVIEW":
                    roles = [PREVIEW]
                case "PERFIL_DEV":
                    roles = [DESENVOLVEDOR]
        return roles


class DecodedEntraIDToken(DecodedToken):
    raw_token: str
    aud: str
    azp: str
    azpacr: AuthMethod = Field(
        default=AuthMethod.NotEntraID,
        description="Identifica o método de autenticação utilizado",
    )
    entraid_roles: Optional[list[str]] = Field(default=None, validation_alias="roles")

    @model_validator(mode="before")
    @classmethod
    def ajusta_os_fields_siga(cls, data: Any) -> Any:
        if isinstance(data, dict):
            # Força valores para os fields 'siga_*' no caso de 'Confidential Clients',
            # a fim de que o seu processo de validacao pode ser bem-sucedido.
            # Já que os 'Confidential Clients' não possuem informações de usuário e não
            # sincronizam dados com o SIGA.
            if data["azpacr"] in [
                AuthMethod.SystemWithSecret,
                AuthMethod.SystemWithCert,
            ]:
                data["siga_culs"] = ""
                data["siga_nuls"] = ""
                data["siga_clot"] = ""
                data["siga_slot"] = ""
                data["siga_lot"] = ""
        return data

    @model_validator(mode="before")
    @classmethod
    def ajusta_roles_para_frontends_autorizados(cls, data: Any) -> Any:
        if isinstance(data, dict):
            # No caso desses Frontends Autorizados, todos os usuários válidos no TCU têm
            # permissão de acesso.
            # Essa abordagem está sendo utilizada, porque não foi possível identificar
            # no EntraID um modo simples para setar a role 'acesso_padrao'
            # para todos os usuários válidos.
            if data["azp"] in configs.AUTHORIZATED_FRONTENDS.get_list:
                roles = data.get("roles")
                if roles:
                    roles.append("acesso_padrao")
                else:
                    roles = ["acesso_padrao"]
                data["roles"] = roles
        return data

    @model_validator(mode="after")
    def check_entraid_roles(self) -> Self:
        if self.entraid_roles and "acesso_padrao" in self.entraid_roles:
            return self

        current_app_registration = configs.AUTHORIZED_APP_REGISTRATION.get(
            self.azp, self.azp
        )
        _logger.error(
            f"O Acess Token do app '{current_app_registration}' não possue a role 'acesso_padrao'!"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sem permissão para realizar operação.",
        )
