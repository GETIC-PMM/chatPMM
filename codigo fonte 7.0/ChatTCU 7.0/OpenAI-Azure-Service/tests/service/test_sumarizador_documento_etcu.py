from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.domain.llm.tools.sumarizador_documento_etcu import SumarizadorDocumentoETCU
from src.domain.mensagem import Mensagem
from src.domain.papel_enum import PapelEnum
from src.infrastructure.security_tokens import DecodedToken


class TestSumarizadorDocumentoETCU:
    @pytest.fixture
    def sumarizador_documento_etcu(self):
        stream = MagicMock()
        msg = Mensagem(
            chat_id="0123",
            codigo="c_0123_0123_1",
            conteudo="mensagem de teste",
            papel=PapelEnum.SYSTEM,
            data_envio=datetime.now(),
            especialista_utilizado=None,
        )
        llm = AsyncMock()
        token = DecodedToken(
            login="test_user",
            siga_culs="value1",
            siga_nuls="value2",
            siga_clot="value3",
            siga_slot="value4",
            siga_lot="value5",
            siga_luls="value6",
        )
        return SumarizadorDocumentoETCU(stream, msg, llm, token)

    @pytest.mark.asyncio
    async def test_get_tool_focado(self, sumarizador_documento_etcu):
        tool = sumarizador_documento_etcu.get_tool_focado()
        assert tool is not None
        assert tool.name == "sumarizar_documento_focado"
