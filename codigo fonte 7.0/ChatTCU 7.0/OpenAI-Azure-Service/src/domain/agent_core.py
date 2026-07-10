import ast
import asyncio
import json
import logging
import traceback
import uuid
from typing import List, Optional, Union, override

from langchain_core.messages import BaseMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from openai import RateLimitError
from starlette.responses import StreamingResponse

from src.core.agents.seletor_automatico.tool_manager_agent import ToolManagerAgent
from src.core.agents.sumarizador_etcu.sumarizador_etcu import Sumarizador
from src.core.retriever.arquivos_retriever import ArquivosUploadRetriever
from src.core.retriever.base_chattcu_retriever import BaseChatTCURetriever
from src.decorator.timer import timer
from src.domain.agent import Agent
from src.domain.enum.tasks_paralelas_core_enum import TasksParalelasCoreEnum
from src.domain.enum.type_tools_enum import TypeToolsEnum
from src.domain.llm.base.llm_base import LLMBase
from src.domain.llm.base.llm_base_elasticsearch import LLMBaseElasticSearch
from src.domain.llm.rag.retriever_relevant_documents_factory import (
    RetrieverRelevantDocumentsFactory,
)
from src.domain.llm.tools.image_handler import verifica_mensagem_com_imagem
from src.domain.llm.tools.sumarizacao_peca_processo import SumarizacaoPecaProcesso
from src.domain.llm.tools.sumarizador import Sumarizador as SumarizadorLegado
from src.domain.llm.tools.sumarizador_documento_etcu import SumarizadorDocumentoETCU
from src.domain.mensagem import WebSearchMetadata
from src.domain.schemas import ChatGptInput, ChatLLMResponse
from src.domain.trecho import trecho_para_dict
from src.exceptions import BusinessException, TaskCanceladaPorUsuarioException
from src.infrastructure.env import INTEIRO_TEOR, MODELOS, VERBOSE
from src.infrastructure.lang_graph.dto.chunk_response import ChunkStatusTypeEnum
from src.infrastructure.lang_graph.utils.llm_streams_utils import (
    EventSseStreamHandler,
    LLMHandler,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedEntraIDToken
from src.messaging.chatstop import ChatStop
from src.util.format_utils import format_message_content
from src.util.sagas.saga_maestro import SagaMaestro
from src.util.sagas.saga_step import SagaStep

logger = logging.getLogger(__name__)

# singleton
chat_stop = ChatStop()


class AgentCore(LLMBase):
    def __init__(
        self,
        chat_id: Optional[str],
        chatinput: ChatGptInput,
        agent: Agent,
        app_origem: str,
        token: DecodedEntraIDToken,
        client_app_header: str = "chat-tcu-playground",
        agent_id: Optional[str] = None,
        sagas_maestro: Optional[SagaMaestro] = None,
        **kwargs,
    ):
        super().__init__(
            chat_id=chat_id,
            chatinput=chatinput,
            verbose=VERBOSE,
            token_usr=token,
            **kwargs,
        )

        self.agent = agent
        self.app_origem = app_origem
        self.token = token
        self.client_app_header = client_app_header
        self.agent_id = agent_id
        self.sse_handler: EventSseStreamHandler = kwargs.get("sse_handler", None)
        self.sagas_maestro = sagas_maestro or SagaMaestro(
            correlacao_id=chatinput.correlacao_chamada_id or str(uuid.uuid4()),
            chat_stop=chat_stop,
        )

    async def __enviar_mensagem_steps(self, step: str):
        if self.sse_handler:
            await self.sse_handler.send_start_step(
                step,
                self.__class__.__name__,
            )

    async def _prepara_prompt(self):
        if (
            self.chatinput.arquivos_selecionados_prontos
            and len(self.chatinput.arquivos_selecionados_prontos) > 0
            and self.chatinput.tool_selecionada is None
            and not self.agent_id
        ) or (
            self.chatinput.arquivos_selecionados
            and len(self.chatinput.arquivos_selecionados) > 0
            and self.chatinput.tool_selecionada is None
            and not self.agent_id
        ):
            await self._prepara_prompt_documentos()
        else:
            self.msg = self.message_process_utils.create_mensagem(
                chat_id=self.chat_id,
                chatinput=self.chatinput,
                agent=self.agent,
                modelo=self.modelo,
                historico=self.historico,
            )

            if (self.chatinput.tool_selecionada is not None) and (
                self.chatinput.tool_selecionada
                not in ["CONHECIMENTOGERAL", "SUMARIZACAO"]
            ):
                await self._prepara_prompt_tool_especifica()

        self._acoes_ao_preparar_prompt(self.chatinput, self.agent)
        return self.msg

    async def _buscar_docs_relevantes(self, chatinput: ChatGptInput, resp=None):
        logger.info("Buscando documentos do RAG DOCUMENTOS")

        docs_recover = ArquivosUploadRetriever(
            system_message=self.msg,
            chatinput=chatinput,
            token=self.token,
        )

        return await docs_recover.get_trechos_relevantes()

    @override
    async def _get_response(self, chatinput: ChatGptInput):
        try:
            if not self.chatinput.tool_selecionada:
                logger.info(
                    Bcolors.string_bold_blue(
                        f">> {self.token.login} - invocando seletor automático de ferramentas"
                    )
                )

                executor = self._get_agent_executor(
                    self.agent.tools,
                    self.prompt,
                    self.chatinput,
                )
                task = self.stream_process_utils.get_task_executor(
                    executor,
                    self.prompt,
                    self.chatinput,
                    self.historico,
                    self.callback,
                )

                await task

                return self.msg2.conteudo

            logger.info(
                Bcolors.string_bold_blue(
                    f">> {self.token.login} - invocando ferramenta específica: {self.chatinput.tool_selecionada}"
                    + f" - Websearch: {chatinput.busca_web} - Raciocínio: {chatinput.raciocinio}"
                )
            )

            if chatinput.tool_selecionada == "SUMARIZACAO":
                task = asyncio.create_task(self.__executar_sumarizador_legado())
                return await task

            entrada = {"input": chatinput.prompt_usuario}

            if self.historico:
                entrada["chat_history"] = self.historico

            llm = self._get_llm(
                arg_model=chatinput.parametro_modelo_llm,
                arg_websearch=chatinput.busca_web,
                arg_raciocinio=chatinput.raciocinio,
                prompt=self.prompt.format(**entrada),
            )

            if self.kwargs.get("structured_output", None):
                schema = self.kwargs.get("structured_output")
                llm = llm.with_structured_output(schema, method="function_calling")

                chain = self.prompt | llm
            else:
                chain = self.prompt | llm | StrOutputParser()

            chain = chain.with_config(verbose=VERBOSE)

            if hasattr(self.callback, "set_prompt"):
                self.callback.set_prompt(self.prompt.format(**entrada))

            task = asyncio.create_task(
                chain.ainvoke(entrada), name=chatinput.correlacao_chamada_id
            )

            logger.info(
                Bcolors.string_bold_blue(
                    f"Aguardando a Task {chatinput.correlacao_chamada_id} registrada."
                )
            )

            print("chat_stop agent_core", chat_stop)

            return await task
        except asyncio.CancelledError:
            logger.info(
                Bcolors.string_with_bold_color(
                    Bcolors.WARNING,
                    f"Tarefa {chatinput.correlacao_chamada_id} foi cancelada.",
                )
            )
            return ""
        except Exception as error:
            traceback.print_exc()
            logger.error(
                Bcolors.string_bold_red(f"Erro ao processar a resposta: {error}")
            )
            raise error

    async def __executar_sumarizador_legado(self):
        logger.info(Bcolors.string_bold_blue(">> Chamando o agente sumarizador"))

        self.msg.arquivos_busca = "Processos e-TCU"

        llm_instance = self._get_llm(
            arg_model=MODELOS[self.chatinput.parametro_modelo_llm],
            arg_streaming=False,
            arg_verbose=VERBOSE,
            arg_websearch=self.chatinput.busca_web,
            arg_raciocinio=self.chatinput.raciocinio,
        )

        sumarizar_peca_processo_tool = SumarizacaoPecaProcesso(
            stream=self.stream,
            msg=self.msg,
            llm=llm_instance,
            token=self.token,
        )

        sumarizador_documento_etcu_tool = SumarizadorDocumentoETCU(
            stream=self.stream,
            msg=self.msg,
            llm=llm_instance,
            token=self.token,
        )

        agente = SumarizadorLegado(
            sumarizar_peca_processo_tool=(
                sumarizar_peca_processo_tool.get_tool_focado()
            ),
            sumarizador_documento_etcu_tool=(
                sumarizador_documento_etcu_tool.get_tool_focado()
            ),
            modelo=llm_instance,
            system_message=SystemMessage(content=self.msg.conteudo),
            prompt_usuario=self.chatinput.prompt_usuario,
            usr_roles=self.token.siga_roles,
        )

        resposta = await agente.execute(self.historico)

        Bcolors.print_bold_pink(str(resposta))

        if isinstance(resposta, dict) and "output" in resposta:
            resposta = resposta["output"]

            if isinstance(resposta, list):
                resposta = resposta[1]

        Bcolors.print_bold_green(str(resposta))

        return resposta

    @override
    @timer(logger)
    async def _get_response_by_streaming(self, chatinput: ChatGptInput, titulo: str):
        logger.info(
            Bcolors.string_bold_blue(
                f">> {self.token.login} - Enviando o prompt e solicitando a resposta por streaming v1"
            )
        )

        entrada = {"input": chatinput.prompt_usuario}

        if self.historico:
            entrada["chat_history"] = self.historico

        try:
            if chatinput.tool_selecionada == "SUMARIZACAO":
                result = await self.__executar_sumarizador_legado()
                resp = {
                    "chat_id": self.chat_id,
                    "chat_titulo": titulo,
                    "codigo_prompt": self.msg1.codigo,
                    "response": result,
                    "codigo_response": self.msg2.codigo,
                    "trechos": (
                        [trecho_para_dict(trecho) for trecho in self.msg2.trechos]
                        if len(self.msg2.trechos) > 0
                        else []
                    ),
                    "arquivos_busca": self.msg.arquivos_busca,
                    "raciocinio": self.msg2.raciocinio,
                    "data_atualizacao_base_conhecimento": self.msg.data_atualizacao_base_conhecimento,
                }

                if resp["raciocinio"]:
                    logger.debug(f"Raciocínio: {resp['raciocinio']}")

                yield f"{json.dumps(resp)}\n\n"

                return

            if self.agent.use_llm_chain:
                task = self.stream_process_utils.get_task_llm(
                    self._get_llm(
                        arg_model=chatinput.parametro_modelo_llm,
                        prompt=self.prompt.format(**entrada),
                        arg_websearch=self.chatinput.busca_web,
                        arg_raciocinio=self.chatinput.raciocinio,
                    ),
                    self.prompt,
                    self.chatinput,
                    self.historico,
                    self.callback,
                )
            else:
                executor = self._get_agent_executor(
                    self.agent.tools,
                    self.prompt,
                    self.chatinput,
                    (not self.agent.use_llm_chain),
                )
                task = self.stream_process_utils.get_task_executor(
                    executor,
                    self.prompt,
                    self.chatinput,
                    self.historico,
                    self.callback,
                )

            async for chunk in self.callback.aiter():
                resp = {
                    "chat_id": self.chat_id,
                    "chat_titulo": titulo,
                    "codigo_prompt": self.msg1.codigo,
                    "response": chunk,
                    "codigo_response": self.msg2.codigo,
                    "trechos": (
                        [trecho_para_dict(trecho) for trecho in self.msg2.trechos]
                        if len(self.msg2.trechos) > 0
                        else []
                    ),
                    "arquivos_busca": self.msg.arquivos_busca,
                    "raciocinio": self.msg2.raciocinio,
                    "data_atualizacao_base_conhecimento": self.msg.data_atualizacao_base_conhecimento,
                    "web_search_metadados": (
                        self.msg2.web_search_metadados.model_dump()
                        if self.msg2.web_search_metadados
                        else None
                    ),
                }

                if resp["raciocinio"]:
                    logger.debug(f"Raciocínio: {resp['raciocinio']}")

                yield f"{json.dumps(resp)}\n\n"

            await task

            # envia os metadados finais após o término do streaming
            yield f"{
                json.dumps(
                    {
                        'chat_id': self.chat_id,
                        'chat_titulo': titulo,
                        'codigo_prompt': self.msg1.codigo,
                        'response': '',
                        'codigo_response': self.msg2.codigo,
                        'trechos': (
                            [trecho_para_dict(trecho) for trecho in self.msg2.trechos]
                            if len(self.msg2.trechos) > 0
                            else []
                        ),
                        'arquivos_busca': self.msg.arquivos_busca,
                        'raciocinio': self.msg2.raciocinio,
                        'data_atualizacao_base_conhecimento': self.msg.data_atualizacao_base_conhecimento,
                        'web_search_metadados': (
                            self.msg2.web_search_metadados.model_dump()
                            if self.msg2.web_search_metadados
                            else None
                        ),
                    }
                )
            }\n\n"
        except RateLimitError as error:
            error_message = error.message.replace("Error code: 429 - ", "")
            error_message = ast.literal_eval(error_message)

            logger.error(Bcolors.string_bold_red(error_message["message"]))

            error_resp = {
                "status": error.code,
                "message": f"Erro durante a transmissão: {error_message['message']}",
            }

            yield json.dumps(error_resp)
        except Exception as error:
            traceback.print_exc()
            error_resp = {
                "status": 0,
                "message": f"Erro durante a transmissão: {error}",
            }

            yield json.dumps(error_resp)

    async def verify_and_create_chat(self):
        self.historico = []
        titulo_deterministico = ""
        if not self.chat_id:
            (
                chat_id,
                _titulo_deterministico,
                saga_step_inferir_titulo,
            ) = await LLMBaseElasticSearch.criar_novo_chat_com_input(
                chatinput=self.chatinput,
                id_agente=self.agent_id.lower() if self.agent_id else None,
                app_origem=self.app_origem,
                token_usr=self.token,
            )
            titulo_deterministico = _titulo_deterministico
            self.chat_id = chat_id
            # necessário registrar manualmente p/ não levar o SagaMaestro para camadas internas e aumentar o acomplamento
            if saga_step_inferir_titulo:
                await self.sagas_maestro.add_step_e_registra_chatstop(
                    saga_step_inferir_titulo
                )

        else:
            await self.__enviar_mensagem_steps(
                "Carregando histórico do chat para contextualização"
            )

            self.historico = await LLMBaseElasticSearch.carregar_historico_para_prompt(
                chat_id=self.chat_id, login=self.token.login, app_origem=self.app_origem
            )

            if not await verifica_mensagem_com_imagem(
                self.historico, self.chatinput.parametro_modelo_llm
            ):
                logger.error(
                    f"Historico possui imagens, modelo selecionado sem recurso a imagem:{self.chatinput.parametro_modelo_llm}"
                )
                raise BusinessException(
                    f"Historico com imagens não suporta uso do modelo: {self.chatinput.parametro_modelo_llm} .",
                    101,
                )
        # só permace para uso das heranças, no fluxo so agent core normal não é aproveitado,
        # pois a task verify roda em background.
        return titulo_deterministico

    async def __call_seletor_automatico(
        self,
        titulo: str,
        messages: List[BaseMessage] = None,
        prompt_str: Optional[str] = None,
    ):
        logger.info(">> Chamando o seletor automático")

        await self.__enviar_mensagem_steps(
            "Invocando o seletor automático para a geração da resposta",
        )

        config_graph = {
            "configurable": {
                "thread_id": self.chat_id if self.chat_id else str(uuid.uuid4()),
            },
        }
        initial_graph_state = {"messages": messages}

        # llm = self._get_llm(
        #     arg_model=self.chatinput.parametro_modelo_llm,
        #     prompt=prompt_str,
        #     arg_desabilitar_websearch=self.chatinput.desabilitar_websearch,
        #     arg_desabilitar_raciocinio=self.chatinput.desabilitar_raciocinio,
        # )
        # llm_tool_call = self._get_llm(
        #     arg_model=MODELOS["TOOL_ROUTER"], prompt=prompt_str
        # )

        # # remove o callback de stream antigo
        # llm.callbacks = [cb for cb in llm.callbacks if cb != self.callback]
        # llm_tool_call.callbacks = [
        #     cb for cb in llm_tool_call.callbacks if cb != self.callback
        # ]

        app = await ToolManagerAgent(
            # llm=llm,
            # llm_tool_call=llm_tool_call,
            llm_builder=self._get_llm,
            chatinput=self.chatinput,
            sse_handler=self.sse_handler,
            mensagem_sistema=self.msg,
            mensagem_ia=self.msg2,
            prompt=prompt_str,
            token=self.token,
            historico=self.historico,
            output_schema=self.kwargs.get("structured_output", None),
        ).monta_agente()

        await app.ainvoke(initial_graph_state, config_graph)

    async def resgate_task_inferencia_titulo(self):
        titulo = "prejudicado na inferência."
        for saga_step in self.sagas_maestro.steps:
            if (
                saga_step.task.get_name()
                == TasksParalelasCoreEnum.INFERIR_TITULO_CHAT.value
            ):
                logger.info("capturando a task de inferência de título do chat")
                task_result = await saga_step.task
                self.sagas_maestro.steps.remove(saga_step)
                if task_result:
                    titulo = task_result
                    logger.info(f"resultado inferencia, título: {titulo}")
                break
        return titulo

    async def _call_llm_with_tool_sources(
        self, messages: List[BaseMessage], prompt_str: Optional[str] = None
    ):
        logger.info(
            Bcolors.string_bold_green(
                f"Tool selecionada: {self.chatinput.tool_selecionada}"
            )
        )

        output_parser = StrOutputParser()

        if self.chatinput.tool_selecionada == "SUMARIZACAO":
            logger.info(Bcolors.string_bold_blue(">> Chamando o agente sumarizador"))

            await self.__enviar_mensagem_steps("Gerando a resposta com o sumarizador")

            agent = Sumarizador(
                chatinput=self.chatinput,
                token=self.token,
                historico=self.historico,
                mensagem_sistema=self.msg,
                mensagem_ia=self.msg2,
                sse_handler=self.sse_handler,
                output_schema=self.kwargs.get("structured_output", None),
            )

            await agent.sumarizar()
            return

        logger.info(
            Bcolors.string_bold_blue(">> Chamando o LLM com fontes de ferramenta")
        )
        try:
            await self.__enviar_mensagem_steps(
                "Gerando resposta com base nas fontes fornecidas"
            )

            llm = self._get_llm(
                arg_model=self.chatinput.parametro_modelo_llm,
                prompt=prompt_str,
                arg_websearch=self.chatinput.busca_web,
                arg_raciocinio=self.chatinput.raciocinio,
            )

            if self.kwargs.get("structured_output", None):
                logger.info(
                    Bcolors.string_bold_blue(
                        ">> Configurando saída estruturada para o LLM"
                    )
                )

                schema = self.kwargs.get("structured_output")

                llm = llm.with_structured_output(schema, method="function_calling")

            (
                full_response,
                reasoning_content,
                trechos_utilizados,
                response,
            ) = await LLMHandler.send(
                absolute_stream=self.chatinput.stream,
                sse_handler=self.sse_handler,
                llm=llm,
                node_name="agent_core",
                output_parser=output_parser,
                trechos=self.msg.trechos,
                status_node=ChunkStatusTypeEnum.STREAMING.value,
                messages=messages,
            )

            self.msg2.conteudo = full_response
            self.msg2.trechos = trechos_utilizados
            self.msg2.raciocinio = reasoning_content if reasoning_content else None
            self.msg2.web_search_metadados = (
                WebSearchMetadata.model_validate(
                    response.response_metadata.get("web_search_metadata")
                )
                if hasattr(response, "response_metadata")
                and response.response_metadata
                and "web_search_metadata" in response.response_metadata
                else None
            )
        except Exception as e:
            traceback.print_exc()
            logger.error(
                Bcolors.string_bold_red(
                    f"Erro ao chamar LLM com fontes de ferramenta: {e}"
                )
            )
            raise e

    async def _send_response_with_sse_handler(self, titulo: str):
        try:
            logger.info(Bcolors.string_bold_green("INÍCIO REQUISIÇÃO AO MODELO"))

            entrada = {"input": self.chatinput.prompt_usuario}
            if self.historico:
                entrada["chat_history"] = self.historico

            formatted_prompt = self.prompt.format_prompt(**entrada)
            messages = formatted_prompt.to_messages()
            prompt_str = self.prompt.format(**entrada)

            if hasattr(self.callback, "set_prompt"):
                self.callback.set_prompt(prompt_str)

            if hasattr(self.callback, "acao"):
                logger.info(Bcolors.string_bold_green("Definindo ação no callback"))
                self.callback.acao = None

            await self.sse_handler.send_metadata_as_done(
                {"arquivos_busca": ""},
                self.__class__.__name__,
            )

            await self.sagas_maestro.verificar_cancelamento(
                "criar_saga_tool_ou_seletor"
            )
            if (
                self.chatinput.tool_selecionada
                or self.chatinput.arquivos_selecionados_prontos
            ):
                await self.sagas_maestro.executa_e_registra_step(
                    SagaStep(
                        name=TasksParalelasCoreEnum.COM_TOOL_SELECIONADA.value,
                        method_target=self._call_llm_with_tool_sources,
                        target_params={"messages": messages, "prompt_str": prompt_str},
                    )
                )

            else:
                await self.sagas_maestro.executa_e_registra_step(
                    SagaStep(
                        name=TasksParalelasCoreEnum.SELETOR_AUTOMATICO.value,
                        method_target=self.__call_seletor_automatico,
                        target_params={
                            "titulo": titulo,
                            "messages": messages,
                            "prompt_str": prompt_str,
                        },
                    )
                )

            await self.aguardar_tasks_paralelas()

            await self.sagas_maestro.verificar_cancelamento("adicionar_mensagens")
            await LLMBaseElasticSearch.adicionar_mensagens(
                self.chat_id, [self.msg, self.msg1, self.msg2]
            )

            await self.finalizacao_envio_chunk()

        except TaskCanceladaPorUsuarioException as ce:
            # caso tenha sido lançada antes de aguardar as tasks... fazer devidas compensações.
            await self.aguardar_tasks_paralelas()
            await self.sagas_maestro.compensate()

        except Exception as e:
            traceback.print_exc()
            await self.sse_handler.send_business_error(
                f"Erro ao processar a resposta: {e}", self.__class__.__name__
            )
            logger.error(
                Bcolors.string_bold_red(f"Erro ao enviar resposta por SSE: {e}")
            )
        finally:
            # apesar dele ser auto-limpante, chamo o método para economizar memória.
            await chat_stop.limpar_cancelamento(self.chatinput.correlacao_chamada_id)
            await self.sse_handler.send_stop_stream()

    async def finalizacao_envio_chunk(self):
        logger.info(Bcolors.string_bold_green("Enviando Metadados da Resposta Final"))
        await self.sse_handler.send_metadata_as_done(
            {
                "chat_id": self.chat_id,
                "codigo_prompt": self.msg1.codigo,
                "codigo_response": self.msg2.codigo,
                "arquivos_busca": self.msg.arquivos_busca,
                "stream_finalizado": True,
                "data_atualizacao_base_conhecimento": self.msg.data_atualizacao_base_conhecimento,
            },
            self.__class__.__name__,
        )

    async def aguardar_tasks_paralelas(self):
        """Esse é uma passo necessário, pois sem ele uma corotina em background pode ainda estar executando
        ou até mesmo represada por alguma operação de cpu-bound.
        """
        _tasks = [saga.task for saga in self.sagas_maestro.steps]
        _tasks = await asyncio.gather(*_tasks, return_exceptions=True)
        for t in _tasks:
            if isinstance(t, Exception):
                traceback.print_exception(t)

    async def send_response(self, titulo: str):
        if self.sse_handler:
            logger.info(
                Bcolors.string_bold_blue(
                    f">> {self.token.login} - Enviando a resposta por streaming via SSE Handler"
                )
            )

            return await self._send_response_with_sse_handler(titulo=titulo)

        logger.info(
            Bcolors.string_bold_blue(
                f">> {self.token.login} - Enviando o prompt SEM SSE HANDLER e solicitando a resposta"
            )
        )

        # chat-tcu-playground nunca processa o o1-* sem streaming, pois o front é dependente de streaming.
        # para conversação, mesmo o o1-* não possui streaming da openai... se mudar FIXME.
        if (
            self.chatinput.parametro_modelo_llm
            and self.chatinput.parametro_modelo_llm in ["o1", "o1-mini"]
            and self.client_app_header == "chat-tcu-playground"
        ):
            logger.info(
                Bcolors.string_bold_blue(
                    ">> Enviando a resposta com streaming via adapter"
                )
            )

            return await self._processar_resposta_adapter_stream(
                chat_id=self.chat_id, chatinput=self.chatinput, titulo=titulo
            )

        if not self.chatinput.stream:
            logger.info(
                Bcolors.string_bold_blue(">> Enviando a resposta sem streaming")
            )

            return await self._processar_resposta(
                chat_id=self.chat_id, chatinput=self.chatinput, titulo=titulo
            )

        logger.info(Bcolors.string_bold_blue(">> Enviando a resposta por streaming v1"))

        return self._enviar_resposta_por_stream(chatinput=self.chatinput, titulo=titulo)

    async def executar_prompt(self) -> Union[StreamingResponse, ChatLLMResponse]:
        logger.info(
            "Definindo o modelo selecionado para a devida adição ao registro da mensagem"
        )

        self._define_model(arg_model=self.chatinput.parametro_modelo_llm)

        await self.sagas_maestro.executa_e_registra_step_bloqueante(
            SagaStep(
                name=TasksParalelasCoreEnum.VERIFY_AND_CREATE_CHAT.value,
                method_target=self.verify_and_create_chat,
                compensation=self._saga_compensation_verify_and_create_chat,
            )
        )

        await self._prepara_prompt()

        await self._registrar_mensagens(chat_id=self.chat_id, chatinput=self.chatinput)

        titulo_deterministico = LLMBaseElasticSearch.get_titulo_deterministico(
            self.chatinput
        )
        return await self.send_response(titulo=titulo_deterministico)

    async def _prepara_prompt_documentos(self):
        await self.__enviar_mensagem_steps("Buscando dados de contextualização")

        sources, inteiro_teor = await self._buscar_docs_relevantes(self.chatinput)
        if inteiro_teor and not getattr(self.chatinput, "prompt_sistema", None):
            inteiro_teor_prompt = INTEIRO_TEOR
            self.agent.msg_sistema = inteiro_teor_prompt
        try:
            # Comportamento uniforme para TODOS os usuários, sem restrição de perfil
            # Remove a seção de sources do prompt de sistema
            self.agent.msg_sistema = self.agent.msg_sistema.format(sources="")
            self.agent.msg_sistema = self.agent.msg_sistema.replace("###Sources:", "")

            # Adiciona os sources ao prompt do usuário nas tags sourceschattcu
            self.chatinput.prompt_usuario += (
                "\n <sourceschattcu>\n"
                + format_message_content(sources["content"])
                + "\n </sourceschattcu>"
            )

            self.msg = self.message_process_utils.create_mensagem(
                self.chatinput, self.agent, self.modelo, self.historico, self.chat_id
            )
            self.msg.trechos = sources["trechos"]
        except Exception as e:
            raise BusinessException(
                f"Erro ao preparar prompt de documentos: {e}"
            ) from e

    async def _prepara_prompt_tool_especifica(self):
        tool_selecionada = TypeToolsEnum.get_tool(self.chatinput.tool_selecionada)

        logger.info(
            Bcolors.string_bold_blue(
                f"Preparando prompt para a tool específica: {tool_selecionada}"
            )
        )

        await self.__enviar_mensagem_steps("Buscando dados de contextualização")

        retriver: BaseChatTCURetriever = (
            RetrieverRelevantDocumentsFactory.create_retriever(
                tool_selecionada, self.chatinput, self
            )
        )

        trechos = await retriver.execute(
            historico=ChatPromptTemplate.from_messages(
                [(item["role"], item["content"]) for item in self.historico]
            )
            .invoke({})
            .to_messages()
        )

        # verificar aqui a LABEL dos outros retrivers
        trecho_conteudo = [f"{doc.page_content}" for doc in trechos]

        content = (
            "\n\n".join(trecho_conteudo)
            if isinstance(trecho_conteudo, list)
            else f"\n\n{trecho_conteudo}"
        )

        sources = {"content": content}

        Bcolors.print_bold_pink(self.agent.msg_sistema)
        self.agent.msg_sistema = self.agent.msg_sistema.format(
            sources=sources["content"].replace("{", "{{").replace("}", "}}")
        )

    async def _saga_compensation_verify_and_create_chat(self):
        """compensação para a etapa de verificação e criação de chat, caso seja necessário reverter a
        criação do chat em caso de cancelamento em etapas posteriores."""

        logger.warning(
            Bcolors.string_bold_orange(
                "Iniciando compensação da etapa de verificação e criação de chat."
            )
        )
        if self.chat_id:
            self.msg2.conteudo = "**cancelado pelo usuário**"
            await LLMBaseElasticSearch.adicionar_mensagens(
                self.chat_id, [self.msg, self.msg1, self.msg2]
            )

        logger.warning(
            Bcolors.string_bold_orange(
                "Compensação da etapa de verificação e criação de chat concluída."
            )
        )
