import logging
import re
from typing import Any, Dict, List, Optional

from src.conf.env import get_configs
from src.core.agents.vote_2_state import Vote2State
from src.service.documento_service import obter_pecas_processo

configs = get_configs()
logger = logging.getLogger(__name__)


class ProcessoPecaTool:
    def __init__(self, auth_token: str, state: Optional[Vote2State] = None):
        token_str = getattr(auth_token, "raw_token", None)
        if token_str is None:
            token_str = str(auth_token)
        self._auth_token = token_str
        self._state = state

    async def fetch_pecas_processo(self, numero_processo: str) -> List[Dict[str, Any]]:
        login = None
        if self._state:
            login = self._state.get("token").login if self._state.get("token") else None

        digits = re.sub(r"\D", "", numero_processo)
        if len(digits) < 11:
            digits = digits.zfill(11)
        return await obter_pecas_processo(digits, login)
