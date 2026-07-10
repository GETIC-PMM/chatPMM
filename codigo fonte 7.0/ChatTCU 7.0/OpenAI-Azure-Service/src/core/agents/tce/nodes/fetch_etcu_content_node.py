import asyncio
import logging
import traceback
from datetime import datetime
from http.client import INTERNAL_SERVER_ERROR
from typing import Any, Dict, List

from src.core.agents.vote_2_state import Vote2State
from src.core.tools.etcu_tools import ETCUTools
from src.exceptions import BusinessException
from src.infrastructure.lang_graph.state.vote_states import DocumentoVoto
from src.infrastructure.lang_graph.utils.llm_streams_utils import LLMHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


class FetchContentFromETCUToolNode:
    def __init__(self, llm_handler: LLMHandler):
        self.llm_handler = llm_handler

    async def __call__(self, state: Vote2State) -> Dict[str, Any]:
        try:
            Bcolors.print_bold_blue("==========FetchContentFromETCUToolNode==========")
            await self.llm_handler.get_sse_handle().send_start_step(
                "Buscando peças no e-tcu.",
                node_name=self.__class__.__name__,
            )

            if not state.get("pecas_selected"):
                msg_erro = "Nenhuma peça selecionada para obter conteúdo via ETCU Tool"
                await self.llm_handler.get_sse_handle().send_business_error(
                    msg_erro,
                    node_name=self.__class__.__name__,
                )
                return {**state, "error": msg_erro}

            pecas_selected = state["pecas_selected"]
            tools = ETCUTools(state["token"]).get_tools()
            obter_tool = tools[1]

            pecas_final_list: List[DocumentoVoto] = []

            for peca_dto in pecas_selected:
                numero_peca = str(peca_dto.numero_documento)
                # Tratamento de adição de um caractere - no número da peça por causa da API do ETCU
                numero_peca = numero_peca + "-"
                try:
                    docs = await obter_tool.arun(numero_peca)
                except AttributeError:
                    loop = asyncio.get_event_loop()
                    docs = await loop.run_in_executor(
                        None, lambda: obter_tool.run(numero_peca)
                    )

                conteudo_bruto = str(docs)

                novo_documento = DocumentoVoto(
                    codigo=peca_dto.numero_documento,
                    tipo_documento=peca_dto.tipo_documento,
                    tipo_documento_equivalente=peca_dto.tipo_documento_equivalente,
                    numero_ordem_peca=peca_dto.numero_ordem_peca,
                    assunto=peca_dto.assunto,
                    conteudo_peca=conteudo_bruto,
                    data_hora_juntada=datetime.now(),
                    quantidade_paginas=0,
                    codigo_confidencialidade=0,
                    confidencialidade="",
                    link_documento="",
                )

                pecas_final_list.append(novo_documento)

            state["pecas"] = pecas_final_list

            return {**state, "generate_history": "generate_history"}

        except Exception as erro:
            logger.error(erro)
            traceback.print_exc()
            await self.llm_handler.get_sse_handle().send_business_error(
                "Erro ao obter conteúdo das peças via ETCU Tool",
                node_name=self.__class__.__name__,
            )
            raise BusinessException(
                "Erro ao obter conteúdo das peças via ETCU Tool",
                INTERNAL_SERVER_ERROR,
            ) from erro
