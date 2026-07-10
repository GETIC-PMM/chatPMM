import logging
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from hypothesis import given
from hypothesis import strategies as st
from pydantic import ValidationError

from src.conf.env import get_configs
from src.infrastructure.security_tokens import AuthMethod, DecodedEntraIDToken


@st.composite
def fake_DecodedEntraIDToken(
    draw: st.DrawFn,
    com_campo_login=True,
    eh_frontend_autorizado=False,
    com_a_role_accesso_padrao=True,
    eh_apenas_tipo_confidential_client=False,
):
    login = draw(st.text(min_size=1)) if com_campo_login else draw(st.none())
    fake_frontends_autorizados = get_configs().AUTHORIZATED_FRONTENDS.get_list
    azp = (
        draw(st.sampled_from(fake_frontends_autorizados))
        if eh_frontend_autorizado
        else draw(st.uuids().map(str))
    )
    azpacr = (
        draw(st.sampled_from((AuthMethod.SystemWithSecret, AuthMethod.SystemWithCert)))
        if eh_apenas_tipo_confidential_client
        else draw(st.sampled_from(AuthMethod))
    )
    fake_token = {
        "raw_token": draw(st.text(min_size=1)),
        "aud": draw(st.uuids().map(str)),
        "azp": azp,
        "azpacr": azpacr,
    }
    if not eh_apenas_tipo_confidential_client:
        fake_token = fake_token | {
            "siga_culs": draw(st.text(min_size=1)),
            "siga_nuls": draw(st.text(min_size=1)),
            "siga_clot": draw(st.text(min_size=1)),
            "siga_slot": draw(st.text(min_size=1)),
            "siga_lot": draw(st.text(min_size=1)),
        }
    lsts = st.lists(st.text())
    if com_a_role_accesso_padrao:
        roles = draw(lsts.map(lambda lst: lst + ["acesso_padrao"]))
    else:
        # Gera uma lista de strings que NÃO contém 'acesso_padrao'
        roles = draw(
            st.one_of(
                lsts.map(lambda lst: [r for r in lst if r != "acesso_padrao"]),
                st.none(),
            )
        )

    if roles:
        fake_token["roles"] = roles
    if login:
        fake_token["siga_luls"] = login

    return fake_token


@given(fake_DecodedEntraIDToken(eh_apenas_tipo_confidential_client=True))
def test_DecodedEntraIDToken_ajusta_os_fields_siga_qdo_eh_Confidencial_Client(input):
    fake_token = DecodedEntraIDToken.model_validate(input)
    assert fake_token.codigo_usuario == ""
    assert fake_token.nome == ""
    assert fake_token.codigo_lotacao == ""
    assert fake_token.lotacao == ""
    assert fake_token.nome_lotacao_completo == ""


@given(
    fake_DecodedEntraIDToken(
        eh_apenas_tipo_confidential_client=True, com_campo_login=False
    )
)
def test_DecodedEntraIDToken_deve_exigir_o_login_qdo_eh_Confidencial_Client(input):
    with pytest.raises(ValidationError):
        DecodedEntraIDToken.model_validate(input)


@given(fake_DecodedEntraIDToken())
def test_DecodedEntraIDToken_quando_tiver_a_role_acesso_padrao(
    input,
):
    decoded_token = DecodedEntraIDToken.model_validate(input)
    assert (
        decoded_token.entraid_roles and "acesso_padrao" in decoded_token.entraid_roles
    )


@given(
    fake_DecodedEntraIDToken(
        com_a_role_accesso_padrao=False, eh_frontend_autorizado=False
    )
)
def test_DecodedEntraIDToken_quando_nao_tiver_a_role_acesso_padrao_e_nao_for_Frontend_Autorizado(
    input,
):
    fake_logger = logging.getLogger("src.infrastructure.security_tokens")
    fake_logger.error = MagicMock()
    with pytest.raises(HTTPException):
        DecodedEntraIDToken.model_validate(input)

    app = input["azp"]
    fake_logger.error.assert_called_with(
        f"O Acess Token do app '{app}' não possue a role 'acesso_padrao'!"
    )


@given(
    fake_DecodedEntraIDToken(
        eh_frontend_autorizado=True, com_a_role_accesso_padrao=False
    )
)
def test_DecodedEntraIDToken_ajusta_roles_apenas_para_Frontends_Autorizados(
    input,
):
    decoded_token = DecodedEntraIDToken.model_validate(input)
    assert (
        decoded_token.entraid_roles and "acesso_padrao" in decoded_token.entraid_roles
    )
