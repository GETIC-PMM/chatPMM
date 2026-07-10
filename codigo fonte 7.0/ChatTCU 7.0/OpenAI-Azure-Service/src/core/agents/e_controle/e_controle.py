import json
import logging
import time
import traceback
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, Optional

from langchain_core.messages import AIMessage, HumanMessage

from src.core.agents.e_controle.e_controle_all import gerar_todas_informacoes_por_id
from src.core.agents.e_controle.e_controle_descricao import gerar_descricao_por_id
from src.core.agents.e_controle.e_controle_input import EControleInput
from src.core.agents.e_controle.e_controle_resumo import gerar_resumo_por_id
from src.core.agents.e_controle.e_controle_tipo import classificar_tipo_por_id
from src.core.retriever.e_controle_retriever import EControleRetriever
from src.domain.agent import Agent
from src.domain.agent_core import AgentCore
from src.domain.mensagem import Mensagem
from src.domain.papel_enum import PapelEnum
from src.domain.schemas import ChatGptInput
from src.domain.trecho import trecho_para_dict
from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkResponseDTO,
    ChunkResponseTypeEnum,
    ChunkStatusTypeEnum,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedEntraIDToken

logger = logging.getLogger(__name__)


@dataclass
class EControleConfig:
    """Configuração para inicialização do agente E-Controle."""

    chat_id: Optional[str]
    chatinput: ChatGptInput
    agent: Agent
    app_origem: str
    token: DecodedEntraIDToken
    sse_handler: EventSseStreamHandler
    client_app_header: str = "chat-tcu-playground"
    agent_id: str = "E_CONTROLE"
    acao_controle: Optional[str] = None
    top_k: int = 5


class EControleAgent(AgentCore):
    def __init__(self, config: EControleConfig, **kwargs):
        self._acao_controle = kwargs.pop("acao_controle", config.acao_controle)
        self._top_k = kwargs.pop("top_k", config.top_k)

        # Prioriza metadados do chatinput
        try:
            metadados = getattr(config.chatinput, "metadados", None)
            if metadados and isinstance(metadados, dict):
                if not self._acao_controle:
                    # Aceita int ou str, sempre normaliza para str
                    raw = metadados.get("acao_controle")
                    self._acao_controle = str(raw).strip() if raw is not None else None

                if not self._top_k or self._top_k == 5:
                    self._top_k = metadados.get(
                        "top_k", metadados.get("top_documentos", self._top_k)
                    )

                if self._acao_controle or self._top_k:
                    logger.info(
                        f"Extraído de metadados: acao_controle={self._acao_controle} (tipo={type(self._acao_controle).__name__}), top_k={self._top_k}"
                    )
        except (ValueError, TypeError) as e:
            logger.error(f"Erro ao processar metadados: {e}")

        logger.info(
            f"EControleAgent inicializado com acao_controle={self._acao_controle}, top_k={self._top_k}"
        )

        # Chama o construtor da classe pai
        super().__init__(
            chat_id=config.chat_id,
            chatinput=config.chatinput,
            agent=config.agent,
            app_origem=config.app_origem,
            token=config.token,
            client_app_header=config.client_app_header,
            agent_id=config.agent_id,
            sse_handler=config.sse_handler,
            **kwargs,
        )

        # Inicializa atributos específicos
        self.llm = None
        self.retriever = None
        self._documents = None
        self.decoded_token = config.token

    async def _initialize_llm(self):
        """
        Inicializa o modelo LLM para o agente.
        """
        if self.llm is None:
            # Passa arg_callback=[] para evitar uso de self.callback que pode ser None
            self.llm = self._get_llm(
                arg_model=self.chatinput.parametro_modelo_llm,
                arg_callback=[],
                arg_websearch=self.chatinput.busca_web,
                arg_raciocinio=self.chatinput.raciocinio,
            )

    async def _initialize_retriever(self, acao_controle: str, top_k: Optional[int] = 5):
        if not acao_controle or acao_controle == "ACAO_CONTROLE_DEFAULT":
            raise ValueError(
                "acao_controle é obrigatório e não pode ser vazio. "
                "Informe um ID válido da ação de controle (ex: '881')"
            )

        if not top_k or top_k <= 0:
            top_k = 5

        logger.info(
            f"Inicializando retriever com acao_controle={acao_controle}, top_k={top_k}"
        )

        data_hora_atual = datetime.now()

        # Segue o padrão de MessageProcessUtils para criar Mensagem
        # Garante consistência com outros agentes (Voto, Normas, etc)
        # Garantir que chat_id seja uma string válida (Mensagem exige str)
        chat_id_for_msg = (
            self.chat_id
            or getattr(self.chatinput, "correlacao_chamada_id", None)
            or getattr(self.token, "login", None)
            or f"e-controle-{data_hora_atual.strftime('%Y%m%d%H%M%S')}"
        )

        system_message = Mensagem(
            chat_id=str(chat_id_for_msg),
            codigo=(
                f"c_{self.chat_id or 'e-controle'}_"
                + f"{data_hora_atual.strftime('%Y%m%d%H%M')}_"
                + f"{acao_controle}"
            ),
            papel=PapelEnum.SYSTEM,
            conteudo=self.agent.msg_sistema,
            data_envio=data_hora_atual,
            especialista_utilizado=self.chatinput.tool_selecionada or "E-Controle",
            arquivos_busca=self.agent.arquivos_busca or "E-Controle",
            parametro_tipo_busca=self.agent.parametro_tipo_busca,
            parametro_nome_indice_busca=self.agent.parametro_nome_indice_busca,
        )

        self.retriever = EControleRetriever(
            system_message=system_message,
            usr_roles=self.token.siga_roles,
            login=self.token.login,
            llm=self.llm,
            prompt_usuario=self.chatinput.prompt_usuario,
            acao_controle=acao_controle,
            top_k=top_k,
        )

    async def _build_context_from_documents(self, documents):
        if not documents:
            return "Nenhum documento relevante encontrado."

        context_parts = []
        for i, doc in enumerate(documents, 1):
            metadata = doc.metadata
            context_parts.append(
                f"[Documento {i}]\n"
                f"Fonte: {metadata.get('source', 'N/A')}\n"
                f"Ação de Controle: {metadata.get('acao_controle', 'N/A')}\n"
                f"Conteúdo:\n{doc.page_content}\n"
            )

        return "\n---\n".join(context_parts)

    async def _generate_response(self, context: str, query: str):
        prompt_padrao = (
            "Você é um assistente especializado em E-Controle do TCU.\n"
            "Use o contexto abaixo para responder à pergunta do usuário de forma clara e precisa.\n"
            "Se o contexto não contiver informações suficientes para responder, informe isso ao usuário."
        )

        instrucoes_sistema = (
            (self.chatinput.prompt_sistema or "").strip()
            if hasattr(self.chatinput, "prompt_sistema")
            else ""
        ) or prompt_padrao

        prompt = f"""{instrucoes_sistema}

            Contexto:
            {context}

            Pergunta do usuário: {query}

            Resposta:
        """

        try:
            messages = [HumanMessage(content=prompt)]
            response = await self.llm.ainvoke(messages)

            if isinstance(response, AIMessage):
                conteudo = response.content
            elif hasattr(response, "content"):
                conteudo = response.content
            else:
                conteudo = str(response)

            return json.dumps(
                {
                    "resumo": conteudo,
                    "tipo de documento": conteudo,
                    "descrição": conteudo,
                }
            )

        except Exception as e:
            logger.error(f"Erro ao gerar resposta com LLM: {e}")
            traceback.print_exc()
            raise

    async def _processar_comando_se_existir(self, inicio: float) -> bool:
        """
        Verifica e processa operação de comando.
        Retorna True se comando foi processado (e deve parar), False caso contrário.
        """
        try:
            command_result = await self._handle_command_operation()
            if command_result is None:
                return False

            await self.sse_handler.send_start_step(
                message="Executando operação de comando E-Controle",
                node_name="e_controle_command",
            )

            content = (
                json.dumps(command_result, default=str, ensure_ascii=False)
                if isinstance(command_result, dict)
                else str(command_result)
            )

            await self.sse_handler.send_event(
                ChunkResponseDTO(
                    type_msg=ChunkResponseTypeEnum.CHAT_CONTENT.value,
                    status_node=ChunkStatusTypeEnum.STREAMING.value,
                    node_name="e_controle_command",
                    content=content,
                )
            )

            fim = time.time()
            logger.info(
                f"Tempo total de processamento E-Controle (comando): {fim - inicio:.2f}s"
            )

            await self.sse_handler.send_stop_stream()
            return True

        except ValueError as ve:
            logger.error(f"Erro ao processar operação de comando: {ve}")
            await self.sse_handler.send_event(
                ChunkResponseDTO(
                    type_msg=ChunkResponseTypeEnum.MESSAGE.value,
                    status_node=ChunkStatusTypeEnum.ERROR.value,
                    node_name="e_controle_command_error",
                    content=f"Erro na operação de comando: {str(ve)}",
                )
            )
            await self.sse_handler.send_stop_stream()
            raise

    async def _extrair_parametros_controle(self) -> tuple[str, int]:
        """Extrai e valida acao_controle e top_k dos atributos ou chatinput."""
        acao_controle = self._acao_controle
        top_k = self._top_k

        if not acao_controle:
            if isinstance(self.chatinput, EControleInput):
                acao_controle = self.chatinput.acao_controle
                top_k = self.chatinput.top_k or 5
            else:
                acao_controle = getattr(self.chatinput, "acao_controle", None)
                top_k = getattr(self.chatinput, "top_k", 5)

        logger.info(
            f"Parâmetros extraídos: acao_controle={acao_controle}, top_k={top_k}"
        )

        if not acao_controle or acao_controle == "ACAO_CONTROLE_DEFAULT":
            error_msg = (
                "Ação de controle não informada. "
                "Informe o 'acao_controle' na requisição (ex: '881')"
            )
            logger.error(error_msg)
            await self.sse_handler.send_event(
                ChunkResponseDTO(
                    type_msg=ChunkResponseTypeEnum.MESSAGE.value,
                    status_node=ChunkStatusTypeEnum.ERROR.value,
                    node_name="e_controle_validation",
                    content=error_msg,
                )
            )
            await self.sse_handler.send_stop_stream()
            raise ValueError(error_msg)

        return acao_controle, top_k

    async def _buscar_e_gerar_resposta(self, acao_controle: str) -> str:
        """Busca documentos e gera resposta usando LLM."""
        await self.sse_handler.send_event(
            ChunkResponseDTO(
                type_msg=ChunkResponseTypeEnum.MESSAGE.value,
                status_node=ChunkStatusTypeEnum.INFO.value,
                node_name="e_controle_search",
                content=f"Buscando documentos para ação de controle '{acao_controle}'...",
            )
        )

        documents = await self.retriever.aget_relevant_documents(
            query=self.chatinput.prompt_usuario,
        )

        logger.info(f"Documentos recuperados: {len(documents)}")
        self._documents = documents

        context = await self._build_context_from_documents(documents)

        await self.sse_handler.send_event(
            ChunkResponseDTO(
                type_msg=ChunkResponseTypeEnum.MESSAGE.value,
                status_node=ChunkStatusTypeEnum.INFO.value,
                node_name="e_controle_generation",
                content="Gerando resposta...",
            )
        )

        return await self._generate_response(
            context=context,
            query=self.chatinput.prompt_usuario,
        )

    async def _enviar_metadata_final(self):
        """Envia metadados finais com trechos e informações de busca."""
        trechos_dict = []
        sm = getattr(self.retriever, "system_message", None)

        if sm and getattr(sm, "trechos", None):
            base_trechos = [trecho_para_dict(t) for t in sm.trechos]
            if self._documents and len(self._documents) == len(base_trechos):
                for td, doc in zip(base_trechos, self._documents):
                    td["file_name"] = doc.metadata.get("source")
                    trechos_dict.append(td)
            else:
                trechos_dict = base_trechos

        arquivos_busca = getattr(sm, "arquivos_busca", None) or "E-Controle"
        data_atualizacao = (
            getattr(sm, "data_atualizacao_base_conhecimento", None) if sm else None
        )

        await self.sse_handler.send_event(
            ChunkResponseDTO(
                type_msg=ChunkResponseTypeEnum.METADATA.value,
                status_node=ChunkStatusTypeEnum.DONE.value,
                node_name="e_controle_metadata",
                content=json.dumps(
                    {
                        "codigo_prompt": (
                            getattr(self, "msg1", None).codigo
                            if getattr(self, "msg1", None)
                            else None
                        ),
                        "codigo_response": (
                            getattr(self, "msg2", None).codigo
                            if getattr(self, "msg2", None)
                            else None
                        ),
                        "arquivos_busca": arquivos_busca,
                        "trechos": trechos_dict,
                        "data_atualizacao_base_conhecimento": data_atualizacao,
                    },
                    default=str,
                ),
            )
        )

    async def _processar_erro(self, erro: Exception, tipo_erro: str = "geral"):
        """Processa e envia notificação de erro."""
        if tipo_erro == "validacao":
            logger.error(f"Erro de validação no E-Controle: {erro}")
            mensagem = f"Erro de validação: {str(erro)}"
        else:
            logger.error(f"Erro no processamento E-Controle: {erro}")
            traceback.print_exc()
            mensagem = f"Erro ao processar consulta E-Controle: {str(erro)}"

        await self.sse_handler.send_event(
            ChunkResponseDTO(
                type_msg=ChunkResponseTypeEnum.MESSAGE.value,
                status_node=ChunkStatusTypeEnum.ERROR.value,
                node_name="e_controle_error",
                content=mensagem,
            )
        )
        await self.sse_handler.send_stop_stream()

    async def executar_prompt(self):
        try:
            Bcolors.print_bold_green("INÍCIO DO PROCESSO E-CONTROLE")
            logger.info(
                f">> {self.token.login} - Iniciando processamento do prompt E-Controle"
            )
            inicio = time.time()

            # Verifica se é comando e processa
            comando_processado = await self._processar_comando_se_existir(inicio)
            if comando_processado:
                return

            # Fluxo normal: busca e resposta
            await self.sse_handler.send_start_step(
                message="Iniciando busca no E-Controle",
                node_name="e_controle_search",
            )

            await self._initialize_llm()

            acao_controle, top_k = await self._extrair_parametros_controle()

            await self._initialize_retriever(acao_controle=acao_controle, top_k=top_k)

            response = await self._buscar_e_gerar_resposta(acao_controle)

            # Envia resposta
            await self.sse_handler.send_event(
                ChunkResponseDTO(
                    type_msg=ChunkResponseTypeEnum.CHAT_CONTENT.value,
                    status_node=ChunkStatusTypeEnum.STREAMING.value,
                    node_name="e_controle_response",
                    content=response,
                )
            )

            await self._enviar_metadata_final()

            fim = time.time()
            logger.info(f"Tempo total de processamento E-Controle: {fim - inicio:.2f}s")

            await self.sse_handler.send_stop_stream()

        except ValueError as ve:
            await self._processar_erro(ve, tipo_erro="validacao")
            raise

        except Exception as e:
            await self._processar_erro(e, tipo_erro="geral")
            raise

    async def _handle_command_operation(self) -> Optional[Dict[str, Any]]:
        metadados = getattr(self.chatinput, "metadados", None)
        if not isinstance(metadados, dict) or "operacao" not in metadados:
            return None

        operacao = metadados.get("operacao", "").lower()
        doc_id = metadados.get("doc_id") or metadados.get("id_registro")

        # Obtém prompt_usuario de forma segura
        prompt_usuario = ""
        if hasattr(self.chatinput, "prompt_usuario") and self.chatinput.prompt_usuario:
            prompt_usuario = self.chatinput.prompt_usuario.strip()

        # Validações
        if not doc_id:
            raise ValueError("metadados.doc_id ou id_registro é obrigatório")

        if operacao not in {"resumo", "tipo", "descricao", "todas"}:
            raise ValueError(
                f"Operação '{operacao}' inválida. "
                "Use: 'resumo', 'tipo', 'descricao' ou 'todas'"
            )

        # Para resumo e todas, fornece prompt padrão se vazio
        if operacao in {"resumo", "todas"} and not prompt_usuario:
            prompt_usuario = (
                "Resuma o documento de forma clara e objetiva, destacando os "
                "principais pontos e possíveis indícios de irregularidades."
            )
            logger.info(
                "prompt_usuario vazio para operação '%s'. Usando prompt padrão.",
                operacao,
            )

        logger.info(
            "Executando operação de comando: %s para doc_id=%s",
            operacao,
            doc_id,
        )

        token = self.decoded_token
        usr_roles = getattr(self.token, "siga_roles", [])
        login = getattr(self.token, "login", None)

        operacoes = {
            "resumo": lambda: gerar_resumo_por_id(
                doc_id=doc_id,
                prompt_usuario=prompt_usuario,
                token=token,
                usr_roles=usr_roles,
                login=login,
            ),
            "tipo": lambda: classificar_tipo_por_id(
                doc_id=doc_id,
                token=token,
                usr_roles=usr_roles,
                login=login,
            ),
            "descricao": lambda: gerar_descricao_por_id(
                doc_id=doc_id,
                token=token,
                usr_roles=usr_roles,
                login=login,
            ),
            "todas": lambda: gerar_todas_informacoes_por_id(
                doc_id=doc_id,
                prompt_usuario=prompt_usuario,
                token=token,
                usr_roles=usr_roles,
                login=login,
            ),
        }

        return await operacoes[operacao]()
