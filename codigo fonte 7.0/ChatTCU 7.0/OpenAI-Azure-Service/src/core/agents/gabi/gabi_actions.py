import logging
import unicodedata
from typing import Literal

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser

from src.core.agents.gabi.file_handler import FileHandler
from src.core.agents.gabi.gabi_state import GabiState
from src.core.agents.gabi.report_handler import ReportHandler
from src.core.agents.gabi.summarize_handler import SummarizeHandler
from src.core.retriever.arquivos_retriever import ArquivosUploadRetriever
from src.domain.agent import Agent
from src.domain.agent_core import AgentCore
from src.domain.schemas import ChatGptInput, ItemSistema
from src.infrastructure.azure_blob.azure_blob import AzureBlob
from src.infrastructure.env import CONTAINER_NAME
from src.infrastructure.lang_graph.dto.chunk_response import ChunkStatusTypeEnum
from src.infrastructure.lang_graph.utils.llm_streams_utils import (  # LLMHandler,
    EventSseStreamHandler,
    LLMHandler,
)
from src.infrastructure.mongo.upload_mongo import UploadMongo
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedEntraIDToken
from src.service.unidades_service import get_dados_unidades_ate

logger = logging.getLogger(__name__)


class GabiActions(AgentCore):
    def __init__(
        self,
        chat_id: str,
        chatinput: ChatGptInput,
        agent: Agent,
        app_origem: str,
        token: DecodedEntraIDToken,
        sse_handler: EventSseStreamHandler,
        client_app_header: str = "chat-tcu-playground",
        agent_id: str = "GABI",
        **kwargs,
    ):
        super().__init__(
            chat_id,
            chatinput,
            agent,
            app_origem,
            token,
            client_app_header,
            agent_id=agent_id,
        )
        self.llm = None
        self.system_msg = SystemMessage(content="Você é um agente útil!")
        self.token = token
        self.chatinput = chatinput
        self.sse_handler = sse_handler

        self.mongo = UploadMongo()
        self.azb = AzureBlob()
        self.summarize_handler = SummarizeHandler(
            self.sse_handler, self.chatinput.parametro_modelo_llm
        )

    def __remover_acentos(self, texto):
        # Normaliza a string para a forma NFKD, separando os caracteres dos seus acentos
        nfkd = unicodedata.normalize("NFKD", texto)
        # Remove os caracteres de acentuação (diacríticos)
        texto_sem_acentos = "".join([c for c in nfkd if not unicodedata.combining(c)])
        texto_sem_acentos = texto_sem_acentos.replace(" ", "_")

        Bcolors.print_bold_red(f"Texto sem acentos: {texto_sem_acentos}")
        return texto_sem_acentos

    async def __get_unidades(self):
        """
        Método responsável por retornar todas as unidades até a unidade alvo,
        percorrendo toda a árvore até a unidade alvo.

        Considerando que o controller receba como parametro:
            http_request: Request

        O método será invocado passando os parâmetros da seguinte forma:
        unidades = await get_unidades(
            tkn=http_request.state.token,
            ufp=http_request.state.ufp,
            unidade_alvo=http_request.state.plainToken.get_codigo_lotacao()
        )
        """
        unidades = []

        try:
            dados = await get_dados_unidades_ate(
                tkn=self.token,
                # unidade_alvo=self.token.codigo_lotacao,
                # "199391",  # sesin,
                unidade_alvo=self.token.codigo_lotacao,
            )

            unidades = [dado.model_dump() for dado in dados]
        except Exception as e:
            logger.error(f"Erro ao obter as unidades: {e}")
            return [], f"Erro ao obter as unidades: {e}"

        # Obtém os dois últimos elementos invertidos
        # [-3:] retorna os 3 ultimos
        # [::-1] inverte a lista
        return unidades[-3:][::-1], None

    async def get_additional_data(
        self,
        # state: MessagesState
    ):
        """
        Obtém dados adicionais da reunião
        """

        node_name = "Dados Unidade"

        await self.sse_handler.send_start_step(
            "Obtendo dados da sua unidade",
            node_name,
        )

        try:
            logger.info("Obtendo dados adicionais da reunião...")

            unidades, _ = await self.__get_unidades()

            top_level_unit = "Desconhecida"
            second_level_unit = "Desconhecida"

            if unidades:
                top_level_unit = unidades[0]["denominacao"]
                second_level_unit = unidades[1]["denominacao"]

            additional_data = {
                "organization_name": "Tribunal de Contas da União",
                "date": "2024-08-01",
                "superior_unit": top_level_unit,
                "intermediary_unit": second_level_unit,
            }

            await self.sse_handler.send_end_step(
                "Dados da sua unidade obtidos.",
                node_name,
            )

            return additional_data
        except Exception as e:
            await self.sse_handler.send_business_error(
                "Erro ao obter dados adicionais da reunião.",
                node_name,
            )
            logger.error(f"Erro ao obter dados adicionais da reunião: {e}")
            raise e

    async def get_transcription(self, state: GabiState):
        """
        Obtém a transcrição da mídia
        """

        node_name = "Obtem Transcricao"

        await self.sse_handler.send_start_step(
            "Obtendo a transcrição da mídia",
            node_name,
        )

        try:
            logger.info("Obtendo a transcrição da mídia...")

            logger.info(self.chatinput.arquivos_selecionados_prontos[0])

            # a partir do id de arquivo selecionado, obter no cosmos o nome blob da midia
            midia: ItemSistema = await self.mongo.busca_por_id(
                object_id=self.chatinput.arquivos_selecionados_prontos[0],
                removido=False,
                usr=self.token.login.lower(),
            )

            logger.info(midia)

            # a partir do nome blob da midia montar o nome_blob da transcricao para download
            nome_blob_transcricao = await FileHandler.name_file(
                original_blob_name=midia.nome_blob,
                description="total_transcript",
                extension=".txt",
            )

            transcription = None

            # realiza o download do arquivo de transcrição
            transcription = await self.azb.download_blob(
                container_name=CONTAINER_NAME, filename=nome_blob_transcricao
            )

            if transcription:
                await self.sse_handler.send_end_step(
                    "Transcrição da mídia obtida.",
                    node_name,
                )

                logger.info("Transcrição da mídia obtida com sucesso.")

                return {
                    **state.model_dump(),
                    "transcription": transcription,
                    "original_midia_name": midia.nome_blob,
                }

            raise ValueError("Conteúdo da transcrição não encontrado.")

        except Exception as e:
            await self.sse_handler.send_business_error(
                "Erro ao obter a transcrição da mídia.",
                node_name,
            )
            logger.error(f"Erro ao obter a transcrição da mídia: {e}")
            raise e

    async def gerar_ata(
        self,
        state: GabiState,
    ):
        """
        Gera a ata da reunião
        """

        node_name = "Gerar Ata"

        Bcolors.print_bold_red(f"Gerando a ata da reunião: {state.type_content}")

        if state.type_content.lower() == "reunião":
            await self.sse_handler.send_start_step(
                "Gerando a ata da reunião",
                node_name,
            )

            try:
                logger.info("Gerando a ata da reunião...")

                # Último nó executado
                summary = state.summary

                logger.info(summary)

                if not state.transcription:
                    return {
                        "messages": state.messages
                        + [
                            AIMessage(
                                content=(
                                    "Não foi possível gerar a ata da reunião por conseguir "
                                    + "carregar o arquivo de transcrição. Por favor, tente novamente."
                                )
                            )
                        ]
                    }

                additional_data = await self.get_additional_data()

                report = ReportHandler()

                # Gera o relatório
                # report, report_filename, error =
                ata_file_name = await report.generate(
                    chat_id=self.chat_id,
                    summary=summary,
                    additional_data=additional_data,
                    original_midia_name=state.original_midia_name,
                )

                if not ata_file_name:
                    summary += "\n\n#### ATENÇÃO ####\n**Erro ao gerar o arquivo da ata da reunião.**\n\n"

                    await self.sse_handler.send_end_step(
                        "Erro ao gerar o arquivo da ata da reunião.",
                        node_name,
                    )
                else:
                    await self.sse_handler.send_end_step(
                        "Ata da reunião gerada.",
                        node_name,
                    )

                return {
                    **state.model_dump(),
                    "report_filename": ata_file_name,
                    "additional_data": additional_data,
                    "messages": (
                        state.messages + [AIMessage(content=summary)]
                        if state.summary
                        else []
                    ),
                }
            except Exception as e:
                await self.sse_handler.send_business_error(
                    "Erro ao gerar a ata da reunião.",
                    node_name,
                )
                logger.error(f"Erro ao gerar a ata da reunião: {e}")
                raise e

        return {
            **state.model_dump(),
            "report_filename": None,
            "additional_data": None,
            "messages": (
                state.messages + [AIMessage(content=state.summary)]
                if state.summary
                else []
            ),
        }

    async def check(self, state: GabiState) -> Literal["Q&A", "Get_Transcription"]:
        """
        Verifica se a ata da reunião foi gerada
        """
        logger.info("Verificando se a ata já foi gerada.")

        if len(state.messages) >= 3:
            logger.info("A ata já foi gerada.")
            return "Q&A"

        return "Get_Transcription"

    async def qa(self, state: GabiState):
        """
        Realiza uma pergunta e resposta com base no conteúdo da reunião
        """
        node_name = "Q&A"
        retriever = ArquivosUploadRetriever(self.msg, self.chatinput, self.token)

        await self.sse_handler.send_start_step(
            "Buscando contexto",
            node_name,
        )

        doc = await retriever.get_trechos_relevantes()
        sources = doc[0]["content"]
        trechos = doc[0]["trechos"]

        sysmsg_content = self.prompt.messages[0].prompt.template

        self.msg.trechos = trechos
        self.msg.arquivos_busca = "Gabi"
        self.msg.conteudo = sysmsg_content

        state.messages.extend(
            [
                SystemMessage(content=sysmsg_content.replace("{{sources}}", sources)),
                HumanMessage(content=self.chatinput.prompt_usuario),
            ]
        )

        response = ""
        output_parser = StrOutputParser()

        await self.sse_handler.send_start_step(
            "Gerando a resposta",
            node_name,
        )

        response, reasoning, trechos_utilizados, _ = await LLMHandler.send(
            self.chatinput.stream,
            self.sse_handler,
            self.llm,
            state.messages,
            ("Q&A" if "Q&A" else self.qa.__name__),
            ChunkStatusTypeEnum.STREAMING.value,
            output_parser,
            trechos,
        )

        self.msg2.conteudo = response
        self.msg2.trechos = trechos_utilizados
        self.msg2.raciocinio = reasoning if reasoning else None

        state.messages.append(AIMessage(content=response))

        logger.info("Realizando uma pergunta e resposta...")

        return {**state.model_dump(), "messages": state.messages}

    async def processa_transcricao(self, state: GabiState):
        """
        Processa a transcrição da reunião
        """
        node_name = "Processa Transcrição"

        await self.sse_handler.send_start_step(
            "Processando a transcrição da reunião",
            node_name,
        )

        try:
            logger.info("Processando a transcrição da reunião...")

            # Acessar a mensagem de transcrição do nó anterior
            transcription = state.transcription

            summary = None

            if transcription:
                logger.info(transcription[:100])

                tipo_conteudo = self.__remover_acentos(
                    self.chatinput.prompt_usuario.lower()
                )

                summary = await self.summarize_handler.summarize_transcription(
                    total_transcript=transcription,
                    token=self.token,
                    tipo_conteudo=tipo_conteudo,
                )
                # summary = "teste"

                await self.sse_handler.send_end_step(
                    "Transcrição da reunião processada.",
                    node_name,
                )
            else:
                logger.info("Conteúdo da transcrição não encontrado.")
                raise ValueError("Conteúdo da transcrição não encontrado.")

            return {**state.model_dump(), "summary": summary}
        except Exception as e:
            await self.sse_handler.send_business_error(
                "Erro ao processar a transcrição da reunião.",
                node_name,
            )
            logger.error(f"Erro ao processar a transcrição da reunião: {e}")
            raise e
