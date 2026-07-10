import asyncio
import logging

from src.core.agents.tic.tic_state import TicStateDTO
from src.core.agents.tic.tic_utils import (
    adicionar_msg_state,
    is_documentos_assinados,
    normalizar_coluna,
    normalizar_telefone,
)
from src.exceptions.tic_exception import TicException
from src.infrastructure.lang_graph.state.vote_states import DocumentoVoto
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.service.apex_service import buscar_contato_login
from src.service.documento_service import (
    obter_dados_assinatura_documento,
    obter_dados_eventos_documento,
)
from src.service.pessoas_service import buscar_pessoa_por_matricula
from src.service.unidades_service import get_dados_unidades_ate
from src.util.decorators_utils import monitorar_tempo_e_memoria

logger = logging.getLogger(__name__)


class VerificacaoPreenchimentoPlanilhaCustos:
    def __init__(
        self,
        sse_handler: EventSseStreamHandler,
        pecas_processadas: list[DocumentoVoto],
    ):
        self.sse_handler = sse_handler
        self.pecas_processadas = pecas_processadas

    @monitorar_tempo_e_memoria
    async def __call__(self, state: TicStateDTO):
        logger.info(
            f"TIC: Verificacao Preenchimento: Peças adicionadas: {len(self.pecas_processadas)}"
        )
        if state["is_pecas_processo"]:
            try:
                state["current_node"] = "verificacao_preenchimento_planilha_custos"

                await self.sse_handler.send_chatcontent_processing(
                    "Verificando preenchimento do formulário", self.__class__.__name__
                )

                # Obter peças da referência compartilhada
                pecas_filtradas = [
                    peca
                    for peca in self.pecas_processadas
                    if peca.numero_ordem_peca > 2
                ]

                tasks = [
                    obter_dados_assinatura_documento(peca.codigo, state["token"].login)
                    for peca in pecas_filtradas
                ]

                assinaturas_por_peca = await asyncio.gather(*tasks)
                await validar_assinatura_documentos(
                    state, pecas_filtradas, assinaturas_por_peca
                )
                regra_preenchimento = "Verificação preenchimento do formulário"
                if not state.get("ano_exercicio", None):
                    adicionar_msg_state(
                        state,
                        regra_preenchimento,
                        "Ano Exercício não informado no formulário.",
                    )

                if not state.get("nome_beneficiario", None):
                    adicionar_msg_state(
                        state,
                        regra_preenchimento,
                        "Nome do Beneficiário não informado no formulário.",
                    )

                if state.get("matricula_beneficiario", None):
                    matricula = state["matricula_beneficiario"]

                    try:
                        dados_pessoa = await buscar_pessoa_por_matricula(
                            matricula, state["token"].login
                        )
                        if dados_pessoa:
                            state["cpf_beneficiario"] = dados_pessoa.get("numeroCpf")
                    except Exception as e:
                        logger.error(f"Erro ao buscar pessoa por matrícula: {e}")

                await validar_contato_beneficiario(state, regra_preenchimento)
                logger.info(f"Checagem dos documentos fiscais: {state['current_node']}")
                Bcolors.print_bold_red(
                    "==========checagem_documentos_fiscais=========="
                )
                return state
            except Exception as erro:
                raise TicException(erro.args[0]) from erro
        return state


async def validar_assinatura_documentos(state, pecas_filtradas, assinaturas_por_peca):
    nome_beneficiario = normalizar_coluna(state.get("nome_beneficiario", ""))
    possui_beneficiario = any(
        normalizar_coluna(assinatura.nome_signatario) == nome_beneficiario
        for lista_assinatura in assinaturas_por_peca
        for assinatura in lista_assinatura
    )
    regra_assinatura = "VERIFICAÇÃO DE ASSINATURA DOS DOCUMENTOS"
    explicacao_sucesso = "Todos os documentos estão assinados corretamente"

    if not possui_beneficiario:
        dados = await get_dados_unidades_ate(tkn=state["token"], unidade_alvo="300273")

        unidades = [dado.model_dump() for dado in dados]
        unidade_secfinancas = unidades[-1]
        tasks = [
            obter_dados_eventos_documento(peca.codigo, state["token"].login)
            for peca in pecas_filtradas
        ]

        eventos_por_peca = await asyncio.gather(*tasks)
        eventos_filtrados = [
            evento
            for sublista in eventos_por_peca
            for evento in sublista
            if evento.descr_tipo_evento == "Assinar documento"
        ]

        todos_validos = is_documentos_assinados(eventos_filtrados, unidade_secfinancas)
        if not todos_validos:
            adicionar_msg_state(
                state,
                regra_assinatura,
                "Todos os documentos Não estão assinados pelo beneficiário",
            )
        else:
            adicionar_msg_state(state, regra_assinatura, explicacao_sucesso, True)
    else:
        adicionar_msg_state(state, regra_assinatura, explicacao_sucesso, True)
    logger.info(f"Nome do beneficiário presente nas assinaturas? {possui_beneficiario}")


async def validar_contato_beneficiario(state, regra_preenchimento):
    if state.get("matricula_beneficiario", None):
        matricula_beneficiario = state.get("matricula_beneficiario", None)
        if matricula_beneficiario:
            matricula_formatada = matricula_beneficiario.split("-")[0]
        else:
            matricula_formatada = None

        contatos = await buscar_contato_login(matricula_formatada)

        contatos_indicador = ",".join(
            normalizar_telefone(contato["num_ddd"])
            + normalizar_telefone(contato["num_telefone"])
            for contato in contatos
        )

        state["contatos_indicador"] = contatos_indicador
    else:
        adicionar_msg_state(
            state,
            regra_preenchimento,
            "Matrícula do Beneficiário não informada no formulário.",
        )
