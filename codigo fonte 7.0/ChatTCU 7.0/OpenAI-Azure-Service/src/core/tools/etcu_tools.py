import asyncio
import gc
import logging
import re

from langchain_core.tools import tool

from src.exceptions import ServiceException
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedToken
from src.service import documento_service

logger = logging.getLogger(__name__)


class ETCUTools:
    def __init__(
        self, token: DecodedToken, max_length_chunk_size_docpage: int = 100_000
    ):
        self.token = token
        self.max_length_chunk_size_docpage = max_length_chunk_size_docpage

    def get_tools(self):
        @tool
        async def obter_insumos_sumarizacao_peca_por_processo_e_numero_peca(
            numero_peca: str, numero_processo: str
        ):
            """Retorna os insumos de uma peça de processo do sitema 'Processos e-TCU', em lista de objetos estruturados.

                Recuperar os insumos com base no número do processo e número da peça fornecidos.

                Args:
                    :param numero_processo: Número do processo a ser consultado. \
                    (Pode aparecer com ou sem pontos e traços e é formado por número + ano + digito verificador)
                    :param numero_peca: Número da peça a ser consultada. (Também é conhecido como numero de ordem da peça)

                :return: Lista de Objetos estruturados condizentes para o Agente de Sumarização.
            """

            try:
                peca = await documento_service.recuperar_peca_processo(
                    numero_peca, numero_processo, self.token.login
                )
                stream = await documento_service.obter_stream_documento(
                    peca.codigo, self.token.login
                )

                loader = documento_service.StreamPyMUPDFLoader(stream)

                loop = asyncio.get_event_loop()

                # joga para executar em thread separada
                docs = await loop.run_in_executor(
                    None, loader.load, self.max_length_chunk_size_docpage
                )

                # libera memória ao invocar o garbage collector
                gc.collect()

                logger.info(">> Load do documento efetuado e transformado em docs")

                return docs
            except Exception as e:
                logger.error(
                    Bcolors.string_bold_red(
                        f"Erro ao obter documento da peça {numero_peca} do processo {numero_processo}: {e}"
                    )
                )
                raise ServiceException(
                    f"Erro ao obter documento da peça {numero_peca} do processo {numero_processo}: {e}"
                ) from e

        @tool
        async def obter_insumos_sumarizacao_peca_por_id_documento(
            numero_documento: str,
        ):
            """
                Retorna os insumos de uma peça de processo do sitema 'Processos e-TCU', em lista de objetos estruturados.

                Recuperar os insumos com base no NUMERO_DOCUMENTO da peça.

                Args:
                    :param numero_documento: Número do documento a ser consultado.

                :return: Documento em lista de Objetos estruturados condizentes para o Agente de Sumarização.

                Observação 1:
                Caso receber um objeto oriundo da lista de peças do processo o numero_documento é igual ao código \
                do seguinte objeto de exemplo:
                {
                    codigo: 74860688
                    numero_ordem_peca: 109
                    tipo_documento: "Atestado de Trânsito em Julgado"
                    assunto: "Posicionamento do MPTCU"
                    ...
                }

                Observação 2: Objetos acima descrito como exemplo, é o retorno da tool obter_pecas_processo_etcu.
            """

            try:
                # TODO se chegar algum numero de documento ja tratado sem o dv ira gerar erro de acesso ao documento
                numero_documento = numero_documento[: numero_documento.rfind("-")]
                numero_documento = re.sub(r"\D", "", numero_documento)

                logger.info(f">> Obtendo stream do documento Nº {numero_documento}")
                stream = await documento_service.obter_documento_pdf(
                    numero_documento, self.token.login
                )

                logger.info(f">> Stream obtido com sucesso ({len(stream.getbuffer())})")

                loader = documento_service.StreamPyMUPDFLoader(stream)

                loop = asyncio.get_event_loop()

                # joga para executar em thread separada
                docs = await loop.run_in_executor(
                    None, loader.load, self.max_length_chunk_size_docpage
                )

                # libera memória ao invocar o garbage collector
                gc.collect()

                logger.info(">> Load do documento efetuado e transformado em docs")

                return docs
            except Exception as e:
                logger.error(
                    Bcolors.string_bold_red(
                        f"Erro ao obter documento Nº {numero_documento}: {e}"
                    )
                )

                raise ServiceException(
                    f"Erro ao obter documento Nº {numero_documento}: {e}"
                ) from e

        return [
            obter_insumos_sumarizacao_peca_por_processo_e_numero_peca,
            obter_insumos_sumarizacao_peca_por_id_documento,
        ]
