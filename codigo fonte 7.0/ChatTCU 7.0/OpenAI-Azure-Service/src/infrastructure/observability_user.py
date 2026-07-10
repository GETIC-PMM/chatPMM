from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from opentelemetry import trace

from src.conf.env import get_configs

if TYPE_CHECKING:
    from src.infrastructure.security_tokens import DecodedToken

logger = logging.getLogger(__name__)
configs = get_configs()


def enriquecer_span_com_usuario(token: "DecodedToken") -> None:
    """
    Anexa usuário/app autenticado ao span HTTP raiz do request.

    Usa convenções OTel semânticas (user.id, user.name, user.roles)
    mais `app.id`/`app.name` para que o Signoz exiba o usuário/app
    associado ao trace.

    Chamado em `get_token` (FastAPI dependency): o span HTTP raiz criado
    pelo FastAPIInstrumentor já está ativo quando dependencies rodam.
    """
    try:
        span = trace.get_current_span()
        login = getattr(token, "login", None)

        if login:
            span.set_attribute("user.id", login)
            span.set_attribute("user.name", login)

        roles: list[str] = list(getattr(token, "siga_roles", None) or [])
        entraid_roles = getattr(token, "entraid_roles", None) or []
        for role in entraid_roles:
            if role not in roles:
                roles.append(role)
        if roles:
            span.set_attribute("user.roles", roles)

        azp = getattr(token, "azp", None)
        if azp:
            app_label = configs.AUTHORIZED_APP_REGISTRATION.get(azp, azp)
            span.set_attribute("app.id", azp)
            span.set_attribute("app.name", app_label)
    except Exception:
        logger.debug("Falha ao enriquecer span com dados do usuário", exc_info=True)
