import logging
import traceback
from datetime import datetime
from http.client import INTERNAL_SERVER_ERROR, NOT_FOUND

import pdfplumber

from src.exceptions import BusinessException
from src.infrastructure.lang_graph.state.vote_states import (
    DocumentoVoto,
    SumarizerState,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.service.documento_service import obter_documento_pdf
from src.util.decorators_utils import monitorar_tempo_e_memoria

logger = logging.getLogger(__name__)


class StaticVoteNodes:
    @staticmethod
    @monitorar_tempo_e_memoria
    async def fetch_content_parts(state: SumarizerState):
        try:
            pecas_selected = [
                (
                    peca.numero_documento,
                    peca.tipo_documento_equivalente,
                    peca.numero_ordem_peca,
                    peca.tipo_documento,
                    peca.assunto,
                )
                for peca in state["pecas_selected"]
            ]
            # Bcolors.print_bold_blue(f"Resposta do usuário: {pecas_selected}")

            pecas_final_list = []
            for peca in pecas_selected:
                retorno = await obter_documento_pdf(peca[0], state["token"].login)
                with pdfplumber.open(retorno) as pdf:
                    text = "\n".join(page.extract_text() for page in pdf.pages)

                pecas_final_list.append(
                    DocumentoVoto(
                        tipo_documento=peca[3],
                        assunto=peca[4],
                        data_hora_juntada=datetime.now(),
                        quantidade_paginas=0,
                        codigo_confidencialidade=0,
                        confidencialidade="",
                        link_documento="",
                        codigo=peca[0],
                        conteudo_peca=text,
                        tipo_documento_equivalente=peca[1],
                        numero_ordem_peca=peca[2],
                    )
                )
                # Bcolors.print_bold_green(text)

            state["pecas"] = pecas_final_list

            return state
        except AssertionError as erro:
            logger.error(erro)
            traceback.print_exc()
            raise BusinessException(
                "Conteúdo da peça não encontrada!", NOT_FOUND
            ) from erro
        except Exception as erro:
            logger.error(erro)
            traceback.print_exc()
            raise BusinessException(
                "Impossibilidade de obter conteúdo das peças do processo",
                INTERNAL_SERVER_ERROR,
            ) from erro

    @staticmethod
    @monitorar_tempo_e_memoria
    def failure(state: SumarizerState):
        Bcolors.print_bold_red("==========failure==========")

        state["current_node"] = "failure"
        state["errors"].append(
            "Ocorreu uma falha no processamento do grafo de execução."
        )

        return state
