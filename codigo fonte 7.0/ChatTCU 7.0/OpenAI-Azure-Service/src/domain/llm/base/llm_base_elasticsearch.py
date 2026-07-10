import copy
import logging
import re
import traceback
from abc import ABC
from datetime import datetime
from typing import List

from fastapi import status

from src.conf.env import get_configs
from src.domain.chat import Chat, Credencial
from src.domain.enum.tasks_paralelas_core_enum import TasksParalelasCoreEnum
from src.domain.mensagem import Mensagem
from src.domain.papel_enum import PapelEnum
from src.domain.schemas import ChatGptInput, ChatOut, FiltrosChat
from src.exceptions import BusinessException
from src.infrastructure.cognitive_search.documentos_cs import DocumentoCS
from src.infrastructure.elasticsearch.elasticsearch import ElasticSearch
from src.infrastructure.env import (
    CHUNK_SIZE,
    INDEX_NAME_DOCUMENTOS,
    INDICE_ELASTIC,
    MODELO_PADRAO_TOOL_ROUTER,
    QTD_MAX_CARACTERES_TITULO,
)
from src.infrastructure.lang_graph.utils import llm_streams_utils
from src.infrastructure.lang_graph.utils.llm_streams_utils import LLMHandler
from src.infrastructure.mongo.upload_mongo import UploadMongo
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.roles import DESENVOLVEDOR, PREVIEW
from src.infrastructure.security_tokens import DecodedToken
from src.service import documento_service
from src.service.image_service import binario_to_base64, get_imagem_do_blob
from src.util.app_verification import verificar_app_origem
from src.util.sagas.saga_step import SagaStep

configs = get_configs()
logger = logging.getLogger(__name__)


async def _processar_mensagem(msg):
    if msg.papel == PapelEnum.SYSTEM.name:
        return None

    content = [{"type": "text", "text": msg.conteudo}] if msg.conteudo else []

    if msg.imagens:
        for img in msg.imagens:
            try:
                image_binario = await get_imagem_do_blob(img)
                image_base64 = binario_to_base64(image_binario)
                content.append(
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{image_base64}",
                            "detail": "high",
                        },
                    }
                )
            except Exception as e:
                logger.error(f"Erro ao processar imagem {img}: {e}")

    return {"role": f"{msg.papel}".lower(), "content": content}


class LLMBaseElasticSearch(ABC):
    @staticmethod
    async def criar_novo_chat_com_input(
        chatinput: ChatGptInput,
        id_agente: str,
        token_usr: DecodedToken,
        app_origem: str,
    ):
        saga_step_inferir_titulo = None
        data_hora_atual = datetime.now()
        logger.info(">> Criando um novo registro de chat")
        titulo_deterministico = LLMBaseElasticSearch.get_titulo_deterministico(
            chatinput
        )
        has_role_dev_or_preview = (
            DESENVOLVEDOR in token_usr.siga_roles or PREVIEW in token_usr.siga_roles
        )
        agente_upper = id_agente.upper() if id_agente and id_agente.strip() else None
        agentes_minuta = {"VOTO", "EMBARGO_DECLARACAO", "ACORDAO", "TCE", "AC", "CC"}

        try:
            elastic = LLMBaseElasticSearch.get_cliente_elastic()

            chat = Chat(
                data_criacao=data_hora_atual,
                data_ultima_iteracao=data_hora_atual,
                titulo=titulo_deterministico,
                usuario=token_usr.login,
                credencial=Credencial(
                    aplicacao_origem=app_origem, usuario=token_usr.login
                ),
                mensagens=[],
                id_agente=id_agente,
                thread_id_checkpoint=chatinput.thread_id_checkpoint,
            )

            chat = await elastic.criar_novo_chat(chat)

            target_params = {
                "chatinput": chatinput,
                "token_usr": token_usr,
                "app_origem": app_origem,
                "elastic": elastic,
                "chat_id": chat.id,
            }
            logger.info(">> Chat registrado!")
        except Exception as e:
            traceback.print_exc()
            logger.error(f"Erro ao criar novo chat: {e}")
            raise e

        if has_role_dev_or_preview:
            try:
                if not agente_upper:
                    method = LLMBaseElasticSearch._inferir_atualizar_titulo_chat
                elif agente_upper == "GABI":
                    method = LLMBaseElasticSearch._inferir_atualizar_titulo_chat_gabi
                elif agente_upper in agentes_minuta:
                    method = LLMBaseElasticSearch._inferir_atualizar_titulo_chat_agente_minuta
                else:
                    method = None

                if method:
                    saga_step_inferir_titulo = SagaStep(
                        name=TasksParalelasCoreEnum.INFERIR_TITULO_CHAT.value,
                        method_target=method,
                        target_params=target_params,
                    )
                    # cria lança em background sem esperar.
                    saga_step_inferir_titulo.start()

                    logger.info(
                        f">> Task de inferir título do chat iniciada: {saga_step_inferir_titulo.name}"
                    )
            except Exception as e:
                traceback.print_exc()
                logger.error(f"Erro ao iniciar task de inferir título do chat: {e}")
                # segue sem a task de inferência, mantendo o título determinístico inicial

        # título é um fallback para caso de problemas com a task de inferência
        # uma vez que essa pode depender de integrações externas (ex.: AISearch, e-TCU)
        # além de atender demanda legada do v1
        return chat.id, titulo_deterministico, saga_step_inferir_titulo

    @staticmethod
    def get_titulo_deterministico(chatinput):
        try:
            if (
                chatinput.prompt_usuario is None
                or not isinstance(chatinput.prompt_usuario, str)
                or not chatinput.prompt_usuario.strip()
            ):
                return (
                    "Valor do prompt_usuario vazio ou inválido para estabelecer título."
                )

            titulo_deterministico = chatinput.prompt_usuario

            if len(titulo_deterministico) > QTD_MAX_CARACTERES_TITULO:
                titulo_deterministico = (
                    titulo_deterministico[0:QTD_MAX_CARACTERES_TITULO] + "..."
                )

            return titulo_deterministico
        except Exception as e:
            traceback.print_exc()
            logger.error(f"Erro ao gerar título determinístico: {e}")
            return f"Título Prejudicado Erro {str(e)[:50]}..."

    @staticmethod
    async def _inferir_atualizar_titulo_chat_gabi(
        chatinput, token_usr, app_origem, elastic, chat_id: str
    ):
        logger.info(">> Iniciando inferência de título do chat para GABI")
        aisearch_client = DocumentoCS(
            INDEX_NAME_DOCUMENTOS,
            CHUNK_SIZE,
            azure_search_key=configs.AZURE_SEARCH_DOCS_KEY.get_secret_value(),
            azure_search_url=configs.AZURE_SEARCH_DOCS_URL,
            usr_roles=token_usr.siga_roles,
            login=token_usr.login,
        )
        hash_id_arquivo_cosmos = chatinput.arquivos_selecionados_prontos[0]

        # busca no nome do Cosmos pelo hash do arquivo prontos
        metadado_arquivo_cosmos = await UploadMongo.buscar_arquivo_existente(
            hash_id_arquivo_cosmos, token_usr.login.lower()
        )

        # montado conforme análise nos códigos do AISearch
        id_secao_aisearch = (
            re.sub("[^0-9a-zA-Z_-]", "_", metadado_arquivo_cosmos.nome_blob) + "-RESUMO"
        )

        # com o id da seção busca o resumo no AI Search
        chatinput_aux = copy.deepcopy(chatinput)
        chatinput_aux.prompt_usuario = await aisearch_client.buscar_resumo_por_id_secao(
            id_secao_aisearch
        )

        # resumo alimenta a inferência do título para o gabi
        titulo = await LLMBaseElasticSearch._inferir_atualizar_titulo_chat(
            chatinput_aux, token_usr, app_origem, elastic=elastic, chat_id=chat_id
        )
        return titulo

    @staticmethod
    async def _inferir_atualizar_titulo_chat_agente_minuta(
        chatinput: ChatGptInput,
        token_usr: DecodedToken,
        app_origem,
        elastic,
        chat_id: str,
    ):
        logger.info(">> Iniciando inferência de título do chat para agente de minuta")
        # busca pelo assunto do processo junto ao e-tcu
        assunto = await documento_service.obter_assunto_processo(
            chatinput.prompt_usuario, token_usr
        )

        # assunto alimenta a inferência do título para o voto
        chatinput_aux = copy.deepcopy(chatinput)
        chatinput_aux.prompt_usuario = chatinput.prompt_usuario + assunto
        titulo = (
            chatinput.prompt_usuario
            + " - "
            + await LLMBaseElasticSearch._inferir_atualizar_titulo_chat(
                chatinput_aux, token_usr, app_origem, elastic=elastic, chat_id=chat_id
            )
        )
        return titulo

    @staticmethod
    async def _inferir_atualizar_titulo_chat(
        chatinput: ChatGptInput,
        token_usr: DecodedToken,
        app_origem,
        elastic: ElasticSearch,
        chat_id: str,
    ):
        """A inferência de título trabalha a geração de título a partir da
        dos caracteres de borda da entrada oferecida no prompt do usuário
        **entrada_usuario**. Também são considerados os últimos títulos gerados
        para evitar repetições.
        Como forma de execução desatachada do fluxo principal, essa função
        providencia a atualização do título do chat de forma assíncrona.
        E modifica o título, podendo ser aguardada para retorno do título ou não.
        """

        logger.info(
            ">> Iniciando inferência de título do chat padrão, chamado por todos inferir_titulo_chat_..."
        )
        entrada_usuario = chatinput.prompt_usuario
        prompt = LLMBaseElasticSearch._captura_insumo_janela_inferencia(
            1000, entrada_usuario
        )
        filtros = LLMBaseElasticSearch._get_filtro_inferencia()

        list_app_origem = await verificar_app_origem(app_origem)
        lista_ultimos_chats = await elastic.listar_chats_paginado(
            login=token_usr.login,
            app_origem=list_app_origem,
            com_msgs=False,
            filtros=filtros,
        )

        llm_padrao = LLMHandler(
            entraid_token=token_usr,
            model_name=MODELO_PADRAO_TOOL_ROUTER,
            verbose=False,
            temperature=0,
            stream=False,
            sse_handler=None,
        )
        msgs = LLMBaseElasticSearch._monta_prompt_inferencia(
            chatinput, prompt, lista_ultimos_chats.chats
        )
        resp = await llm_padrao.call_llm_structured_without_event(messages=msgs)

        await elastic.renomear(
            chat_id=chat_id,
            novo_titulo=resp.content,
            usuario=token_usr.login,
            app_origem=[app_origem],
            query_string="refresh=true",
        )
        return resp.content

    @staticmethod
    def _monta_prompt_inferencia(
        chatinput: ChatGptInput, prompt: str, chats: List[ChatOut]
    ):
        chats = chats[:10]
        titulos_ultimos_chats_str = ""
        if chats and len(chats) > 0:
            titulos_ultimos_chats_str = "\n".join(
                chat.titulo for chat in chats if chat.titulo
            )

        msgs = llm_streams_utils.build_msgs_sys_user_prompt(
            content_system=f"""
                Modo de Operação: Execução em tempo real. Proibido processamento de Chain-of-Thought (Cadeia de Pensamento). Gere a saída final imediatamente sem preâmbulos.
                Você é um gerador de títulos ultra-concisos (máx {QTD_MAX_CARACTERES_TITULO} caracteres).
                Sua missão: Resumir a intenção do usuário em um título único.

                REGRAS CRÍTICAS:
                1. RESPONDA APENAS COM O TÍTULO. Não forneça explicações, desculpas ou pedidos de contexto.
                2. UNICIDADE: Se o título pretendido colidir com a lista abaixo, use sinônimos, ou mude a estrutura (ex: de "Saudação" para "Início de conversa").
                3. Seja criativo para evitar repetições, porém não perca a essência do que o usuário deseja expressar.
                4. Nunca escreva palavras ofensivas ou de baixo calão.
                Títulos proibidos (já utilizados):
                {titulos_ultimos_chats_str}

                Saída esperada: Apenas o texto do título.""",
            content_human=prompt,
        )
        return msgs

    @staticmethod
    def _get_filtro_inferencia():
        filtros = FiltrosChat()
        filtros.page = 1
        filtros.arquivados = False
        filtros.fixados = False
        filtros.per_page = 7
        filtros.searchText = None
        return filtros

    @staticmethod
    def _captura_insumo_janela_inferencia(limite_caracteres_bordas, entrada_usuario):
        if (
            entrada_usuario is None
            or not isinstance(entrada_usuario, str)
            or not entrada_usuario.strip()
        ):
            raise BusinessException(
                "O prompt do usuário não pode ser vazio.", status.HTTP_400_BAD_REQUEST
            )

        total_chars = len(entrada_usuario)
        if total_chars > (2 * limite_caracteres_bordas):
            # pega os primeiros X e os últimos X caracteres
            first_part = entrada_usuario[:limite_caracteres_bordas]
            last_part = entrada_usuario[total_chars - limite_caracteres_bordas :]
            prompt = first_part + "\n...\n" + last_part
        else:
            # senão, é pq cabe já janela, então pega tudo
            prompt = entrada_usuario
        return prompt

    @staticmethod
    async def carregar_historico_para_prompt(chat_id: str, login: str, app_origem: str):
        list_app_origem = await verificar_app_origem(app_origem)
        chat = await LLMBaseElasticSearch._buscar_chat(chat_id, login, list_app_origem)

        if not chat or not chat.mensagens:
            return []

        historico = [
            mensagem
            for msg in chat.mensagens
            if (mensagem := await _processar_mensagem(msg)) is not None
        ]

        return historico

    @staticmethod
    async def _buscar_chat(chat_id, login, app_origem):
        elastic = LLMBaseElasticSearch.get_cliente_elastic()
        return await elastic.buscar_chat(
            chat_id=chat_id, login=login, app_origem=app_origem
        )

    @staticmethod
    async def adicionar_mensagem(cod_chat: str, mensagem: Mensagem):
        elastic = LLMBaseElasticSearch.get_cliente_elastic()
        await elastic.adicionar_mensagem(cod_chat=cod_chat, mensagem=mensagem)

    @staticmethod
    async def adicionar_mensagens(cod_chat: str, mensagens: List[Mensagem]):
        mensagem_system = next(
            (msg for msg in mensagens if msg.papel == PapelEnum.SYSTEM), None
        )

        if mensagem_system and mensagem_system.data_atualizacao_base_conhecimento:
            data_atualizacao = mensagem_system.data_atualizacao_base_conhecimento

            for msg in mensagens:
                if msg.papel != PapelEnum.SYSTEM:
                    msg.data_atualizacao_base_conhecimento = data_atualizacao

        for msg in mensagens:
            await LLMBaseElasticSearch.adicionar_mensagem(
                cod_chat=cod_chat, mensagem=msg
            )

        logger.info(Bcolors.string_bold_green(">> MENSAGENS ADICIONADAS COM SUCESSO"))

    @staticmethod
    def get_cliente_elastic() -> ElasticSearch:
        return ElasticSearch(
            configs.ELASTIC_LOGIN.get_secret_value(),
            configs.ELASTIC_PASSWORD.get_secret_value(),
            configs.ELASTIC_URL,
            INDICE_ELASTIC,
        )
