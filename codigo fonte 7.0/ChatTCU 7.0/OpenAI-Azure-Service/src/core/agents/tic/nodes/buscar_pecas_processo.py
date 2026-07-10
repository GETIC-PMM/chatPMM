import asyncio
import logging
import os
import time
from datetime import datetime
from tempfile import NamedTemporaryFile
from uuid import uuid4

from src.core.agents.sumarizador_etcu.sumarizador_peca_processo_etcu import (
    SumarizadorPecaProcessoETCU,
)
from src.core.agents.tic.tic_state import TicStateDTO
from src.core.agents.tic.tic_utils import (
    adicionar_msg_state,
    setar_nome_matricula_xlsx_no_state,
)
from src.core.tools.pdf_processing_async import clean_text
from src.domain.mensagem import Mensagem
from src.domain.papel_enum import PapelEnum
from src.domain.schemas import ChatGptInput
from src.infrastructure.cognitive_search.local_file_processor import LocalFileProcessor
from src.infrastructure.lang_graph.dto.vote_request import TipoDocumentoEquivalenteEnum
from src.infrastructure.lang_graph.state.vote_states import DocumentoVoto
from src.infrastructure.lang_graph.utils.llm_streams_utils import (
    EventSseStreamHandler,
    LLMHandler,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.service.documento_service import obter_pecas_processo, obter_stream_documento
from src.util.decorators_utils import monitorar_tempo_e_memoria

try:
    import magic
except ImportError:
    magic = None

logger = logging.getLogger(__name__)


class BuscarPecasProcesso:
    def __init__(
        self,
        sse_handler: EventSseStreamHandler,
        llm_handler: LLMHandler,
        num_processo: str,
        pecas_processadas: list[DocumentoVoto],
        max_concurrent_pecas: int,
        max_concurrent_pdfs: int,
    ):
        self.num_processo = num_processo
        self.sse_handler = sse_handler
        self.llm_handler = llm_handler
        self.pecas_processadas = pecas_processadas
        self.max_concurrent_pecas = max_concurrent_pecas
        self.max_concurrent_pdfs = max_concurrent_pdfs

    @monitorar_tempo_e_memoria
    async def __call__(self, state: TicStateDTO):
        logger.info(
            f"TIC: Max Concurrent Pecas: {self.max_concurrent_pecas}, Max Concurrent PDFs: {self.max_concurrent_pdfs}"
        )
        try:
            Bcolors.print_bold_pink(
                f"==========iniciando análise {self.num_processo}=========="
            )
            state["current_node"] = "buscar_pecas_processo"

            Bcolors.print_bold_red("==========buscar_pecas_processo==========")

            await self.sse_handler.send_chatcontent_processing(
                "Buscando peças no e-tcu.", self.__class__.__name__
            )

            pecas = await obter_pecas_processo(self.num_processo, state["token"].login)

            if pecas:
                await self.sse_handler.send_chatcontent_processing(
                    f"Encontrado {len(pecas)} peças para o processo {self.num_processo}",
                    self.__class__.__name__,
                )
                logger.info(
                    f"[AGENTE TIC]: Encontrado {len(pecas)} peças para o processo {self.num_processo}"
                )
            else:
                adicionar_msg_state(
                    state,
                    "Busca de peças no processo",
                    f"Nenhuma peça encontrada para o processo {self.num_processo}.",
                )

            # Criar semáforo para controlar concorrência
            semaphore = asyncio.Semaphore(self.max_concurrent_pecas)

            async def processar_peca_com_semaforo(peca):
                async with semaphore:
                    return await self._processar_peca_impl(peca, state)

            tarefas = [processar_peca_com_semaforo(peca) for peca in pecas]
            logger.info(
                f"[AGENTE TIC]: Iniciando processamento de {len(tarefas)} "
                f"peças com limite de {self.max_concurrent_pecas} PDFs simultâneos."
            )
            pecas_final_list = await asyncio.gather(*tarefas, return_exceptions=True)

            # Log de progresso
            sucesso = sum(1 for p in pecas_final_list if not isinstance(p, Exception))
            logger.info(f"[AGENTE TIC]: Processadas {sucesso}/{len(pecas)} peças)")

            # Filtrar exceções e manter apenas resultados válidos
            pecas_final_list_filtradas = []
            for i, resultado in enumerate(pecas_final_list):
                if isinstance(resultado, Exception):
                    logger.error(
                        f"[AGENTE TIC]: Erro ao processar peça {pecas[i].codigo}: {resultado}"
                    )
                else:
                    pecas_final_list_filtradas.append(resultado)

            pecas_final_list = pecas_final_list_filtradas

            arquivos_xlsx = [
                arquivo
                for arquivo in pecas_final_list
                if arquivo.extensao_arquivo == "xlsx"
            ]

            # if len(arquivos_xlsx) < 2:
            #     raise BusinessException(
            #         """Para realizar a análise de prestações de conta, são necessários dois formulários em planilhas (xlsx).
            #            Foi encontrado apenas um ou nenhum.
            #            Por favor, verifique se ambos os formulários foram preenchidos e juntados ao processo.""",
            #         status.HTTP_400_BAD_REQUEST,
            #     )

            # Armazenar peças na referência compartilhada (fora do estado)
            self.pecas_processadas.clear()
            self.pecas_processadas.extend(pecas_final_list)
            return state
        except Exception as erro:
            adicionar_msg_state(state, "Erro na execução do agente TIC", f"{erro}")
            state["is_pecas_processo"] = False
            return state

    async def _processar_peca_impl(self, peca, state):
        """Implementação da lógica de processamento de peça com controle de threads."""
        inicio = time.time()
        conteudo_peca = ""
        extensao = ""
        retorno = None

        try:
            await self.sse_handler.send_chatcontent_processing(
                f"Baixando  {peca.codigo} do processo {self.num_processo}",
                self.__class__.__name__,
            )

            retorno = await obter_stream_documento(peca.codigo, state["token"].login)

            retorno.seek(0)
            first_bytes = retorno.read(4)
            retorno.seek(0)
            if first_bytes == b"%PDF":
                extensao = "pdf"
                retorno.seek(0, os.SEEK_END)
                tamanho_pdf = retorno.tell()
                retorno.seek(0)
                if tamanho_pdf > 700 * 1024:
                    Bcolors.print_bold_red(
                        f"ALERTA: O documento PDF {peca.codigo} possui {tamanho_pdf / 1024:.2f} KB,"
                        f" o que supera o limite de 700 KB. Sumarizando..."
                    )
                    await self.sse_handler.send_chatcontent_processing(
                        f"ALERTA: O documento PDF {peca.codigo} possui {tamanho_pdf / 1024:.2f} KB,"
                        f" o que supera o limite de 700 KB. Sumarizando...",
                        self.__class__.__name__,
                    )
                    chatinput = ChatGptInput(
                        prompt_usuario=f"Sumarize a peça {peca.codigo} do processo {self.num_processo}",
                        stream=False,
                    )
                    mensagem_sistema = Mensagem(
                        codigo=str(uuid4()),
                        papel=PapelEnum.SYSTEM,
                        conteudo="Você é um assistente especializado em processos do TCU.",
                        data_envio=datetime.now(),
                    )
                    mensagem_ia = Mensagem(
                        codigo=str(uuid4()),
                        papel=PapelEnum.ASSISTANT,
                        conteudo="",
                        data_envio=datetime.now(),
                    )

                    sumarizador = SumarizadorPecaProcessoETCU(
                        chatinput=chatinput,
                        mensagem_sistema=mensagem_sistema,
                        mensagem_ia=mensagem_ia,
                        llm=self.llm_handler.llm,
                        sse_handler=self.sse_handler,
                        token=state["token"],
                    )

                    resumo = await sumarizador.sumarizar(
                        numero_peca=peca.numero_ordem_peca,
                        numero_processo=self.num_processo,
                        prompt_usuario=chatinput.prompt_usuario,
                    )
                    conteudo_peca = resumo
            elif first_bytes[:2] == b"PK":
                extensao = "xlsx"
                state["codigo_formulario_preenchido"] = peca.codigo
            else:
                extensao = "pdf"

            if not conteudo_peca:
                with NamedTemporaryFile(
                    delete=False, suffix=f".{extensao}"
                ) as temp_file:
                    # Escrever em chunks para evitar duplicação de memória
                    # 512KB chunks é seguro com 3 PDFs em paralelo
                    chunk_size = 512 * 1024
                    retorno.seek(0)
                    while True:
                        chunk = retorno.read(chunk_size)
                        if not chunk:
                            break
                        temp_file.write(chunk)
                    temp_file.flush()
                    temp_file.seek(0)

                    if extensao == "xlsx":
                        setar_nome_matricula_xlsx_no_state(state, retorno)

                    # Liberar memória do stream imediatamente
                    try:
                        retorno.close()
                    except Exception as e:
                        logger.warning(
                            f"Erro ao fechar stream durante processamento: {e}"
                        )
                    retorno = None

                    await self.sse_handler.send_chatcontent_processing(
                        f"Processando  {peca.codigo} do processo {self.num_processo}",
                        self.__class__.__name__,
                    )

                    documentos = await LocalFileProcessor.load_document(
                        temp_file=temp_file,
                        filename=peca.assunto or f"documento_{peca.codigo}",
                        extensao=extensao,
                        versao="v2",
                        max_concurrent_requests=self.max_concurrent_pdfs,
                    )

                    for doc in documentos or []:
                        page_content = getattr(doc, "page_content", None)
                        if page_content:
                            if conteudo_peca:
                                conteudo_peca += "\n"
                            conteudo_peca += page_content

                # Limpar arquivo temporário após sair do contexto 'with'
                try:
                    if os.path.exists(temp_file.name):
                        os.unlink(temp_file.name)
                except Exception as e:
                    logger.warning(
                        f"Erro ao deletar arquivo temporário de {peca.codigo}: {e}"
                    )

        except Exception as erro:
            explicacao = f"codigo {peca.codigo},  ordem {peca.numero_ordem_peca}, link {peca.link_documento}"
            adicionar_msg_state(
                state, "Erro na busca do conteudo da peça: ", explicacao
            )
            raise
        finally:
            fim = time.time()
            logger.info(
                f"Finalizado  {peca.codigo} do processo {self.num_processo} em {fim - inicio:.4f} segundos"
            )
            await self.sse_handler.send_chatcontent_processing(
                f"Finalizado  {peca.codigo} do processo {self.num_processo} em {fim - inicio:.4f} segundos",
                self.__class__.__name__,
            )
            # Garantir fechamento de streams mesmo em caso de erro
            if retorno is not None:
                try:
                    retorno.close()
                except Exception as e:
                    logger.warning(
                        f"Erro ao fechar stream do documento {peca.codigo}: {e}"
                    )

        return DocumentoVoto(
            tipo_documento=peca.tipo_documento,
            assunto=peca.assunto,
            data_hora_juntada=datetime.now(),
            quantidade_paginas=0,
            codigo_confidencialidade=0,
            confidencialidade="",
            link_documento="",
            codigo=peca.codigo,
            conteudo_peca=clean_text(conteudo_peca) if conteudo_peca else conteudo_peca,
            numero_ordem_peca=peca.numero_ordem_peca,
            tipo_documento_equivalente=TipoDocumentoEquivalenteEnum.NONE,
            extensao_arquivo=extensao,
        )
