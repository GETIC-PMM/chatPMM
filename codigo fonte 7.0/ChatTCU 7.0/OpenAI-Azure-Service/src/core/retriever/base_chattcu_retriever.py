import traceback
from abc import ABC, abstractmethod
from typing import List, Optional

from langchain_core.messages.base import BaseMessage

from src.domain.mensagem import Mensagem
from src.service.base_conhecimento_service import obter_por_value


class BaseChatTCURetriever(ABC):
    @abstractmethod
    async def execute(self, historico: Optional[List[BaseMessage]] = None): ...

    @staticmethod
    async def set_data_atualizacao_base_conhecimento(
        tool_selecionada: str, msg: Mensagem
    ):
        if tool_selecionada and msg:
            try:
                base_conhecimento = await obter_por_value(tool_selecionada)
                msg.data_atualizacao_base_conhecimento = base_conhecimento.get(
                    "data_atualizacao", None
                )
            except Exception:
                traceback.print_exc()
