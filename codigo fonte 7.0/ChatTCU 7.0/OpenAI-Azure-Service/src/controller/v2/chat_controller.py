import asyncio
import logging
import traceback
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse

from src.conf.env import get_configs
from src.decorator.langfuse_tracing import langfuse
from src.domain.enum.type_channel_redis_enum import TypeChannelRedisEnum
from src.domain.mensagem import MensagemEditadaInput
from src.domain.schemas import (
    ChatInput,
    FiltrosChatV2,
    ResponseException,
    ResponsePadrao,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.redis.redis_chattcu import RedisClient
from src.infrastructure.role_checker import RoleChecker
from src.infrastructure.roles import COMUM, DESENVOLVEDOR, PREVIEW
from src.messaging.mensagem_chatstop_redis import MensagemChatStopRedis
from src.service.chatgpt_service import (
    alterna_arquivar_por_ids,
    alterna_fixar_por_ids,
    apagar_todos,
    executar_prompt,
    listar_chats_paginados,
    processar_edicao_mensagem,
    regerar_mensagem,
)

configs = get_configs()

logger = logging.getLogger(__name__)

router = APIRouter()
client_redis = RedisClient()


@router.post(
    "/",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponsePadrao},
        status.HTTP_401_UNAUTHORIZED: {
            "model": ResponseException,
            "description": "Usuário não autenticado",
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ResponseException,
            "description": "Usuário Sem permissão para realizar operação",
        },
    },
    name="Realiza uma iteração simples com o LLM",
    description="Realiza uma iteração simples com o LLM",
)
@router.post(
    "/{chat_id}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponsePadrao},
        status.HTTP_401_UNAUTHORIZED: {
            "model": ResponseException,
            "description": "Usuário não autenticado",
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ResponseException,
            "description": "Usuário Sem permissão para realizar operação",
        },
        status.HTTP_200_OK: {
            "content": {
                "text/event-stream": {
                    "schema": {
                        "type": "string",
                        "example": """
                        {
                            \"chat_id\": \"string\",
                            \"chat_titulo\": \"string\",
                            \"codigo_prompt\": \"string\",
                            \"response\": "string",
                            \"codigo_response\": \"string\",
                            \"trechos\": [],
                            \"arquivos_busca\": \"string\",
                            \"raciocinio\": \"string\",
                        }\\n\\n
                        """,
                    }
                }
            },
            "description": """
                Esta rota retorna um stream de dados no formato media-type: `text/event-stream`.
                Obs.: O retorno é `text/event-stream` e os dados são separados por `\\n\\n` um split deste pode ser utilizado.
                É necessário criar um **acumulador** (buffer) para parsear corretamente sob demanda para **Json**,
                uma vez que o streaming pode não conter os objetos em sua totalidade no evento recém-chegado.
                [Exemplo em Javascript usando ReadableStream](https://developer.mozilla.org/en-US/docs/Web/API/ReadableStream)
                """,
            "media_type": "text/event-stream",
        },
    },
    name="Realiza uma iteração simples com o LLM",
)
@langfuse()
async def geracao(
    chatgpt_input: ChatInput, request: Request, chat_id: Optional[str] = None
):
    token = request.state.decoded_token
    app_origem = token.azp

    logger.info(
        Bcolors.string_bold_green(
            f">> Chat-V2: Login: '{token.login}' "
            + f"- App Origem: '{app_origem}' "
            + f"- Modelo sel.: '{chatgpt_input.llm}' "
            + f"- Base Con. Sel.: '{chatgpt_input.base_conhecimento_selecionada if chatgpt_input.base_conhecimento_selecionada else 'None (Seletor Automático)'}' "
            + f"- Stream: {chatgpt_input.stream} "
            + f"- WebSearch: {chatgpt_input.busca_web} "
            + f"- Raciocínio: {chatgpt_input.raciocinio} "
        )
    )

    client_app_header = request.headers.get("X-Client-App", "outros-clientes")

    is_accept_requested_applicationjson = (
        "application/json" in request.headers.get("Accept", "").lower()
    )

    if is_accept_requested_applicationjson:
        chatgpt_input.stream = False
        chatgpt_input.incluir_steps = False

    sse_handler = EventSseStreamHandler(
        is_accept_requested_applicationjson, include_steps=chatgpt_input.incluir_steps
    )

    task = asyncio.create_task(
        executar_prompt(
            chat_id=chat_id,
            chat_input=chatgpt_input.to_chat_gpt_input(),
            token=token,
            app_origem=app_origem,
            client_app_header=client_app_header,
            sse_handler=sse_handler,
            api_version="v2",
        )
    )

    # tatamento de exceções foi todo internalizado, pois exceções quando em text\event-stream
    # quebravam e não conseguiam ser capturadas para o envio no controlador
    return await sse_handler.send_stream_to_client(task=task)


@router.post(
    "/{chat_id}/regerar/{msg_id}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponsePadrao},
        status.HTTP_401_UNAUTHORIZED: {
            "model": ResponseException,
            "description": "Usuário não autenticado",
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ResponseException,
            "description": "Usuário Sem permissão para realizar operação",
        },
        status.HTTP_200_OK: {
            "content": {
                "text/event-stream": {
                    "schema": {
                        "type": "string",
                        "example": """
                        {
                            \"chat_id\": \"string\",
                            \"chat_titulo\": \"string\",
                            \"codigo_prompt\": \"string\",
                            \"response\": "string",
                            \"codigo_response\": \"string\",
                            \"trechos\": [],
                            \"arquivos_busca\": \"string\",
                            \"raciocinio\": \"string\",
                        }\\n\\n
                        """,
                    }
                }
            },
            "description": """
                Esta rota retorna um stream de dados no formato media-type: `text/event-stream`.
                Obs.: O retorno é `text/event-stream` e os dados são separados por `\\n\\n` um split deste pode ser utilizado.
                É necessário criar um **acumulador** (buffer) para parsear corretamente sob demanda para **Json**,
                uma vez que o streaming pode não conter os objetos em sua totalidade no evento recém-chegado.
                [Exemplo em Javascript usando ReadableStream](https://developer.mozilla.org/en-US/docs/Web/API/ReadableStream)
                """,
            "media_type": "text/event-stream",
        },
    },
    name="Realiza a edição de um prompt re-gerando a iteração com o LLM",
)
@langfuse()
async def regeracao(
    chat_id: str,
    msg_id: str,
    chatgpt_input: ChatInput,
    request: Request,
):
    client_app_header = request.headers.get("X-Client-App", "outros-clientes")
    app_origem = request.state.decoded_token.azp

    is_accept_requested_applicationjson = (
        "application/json" in request.headers.get("Accept", "").lower()
    )
    sse_handler = EventSseStreamHandler(is_accept_requested_applicationjson)

    task = asyncio.create_task(
        regerar_mensagem(
            chat_id=chat_id,
            msg_id=msg_id,
            chat_input=chatgpt_input,
            token=request.state.decoded_token,
            app_origem=app_origem,
            client_app_header=client_app_header,
            sse_handler=sse_handler,
        )
    )

    # tatamento de exceções foi todo internalizado, pois exceções quando em text\event-stream
    # quebravam e não conseguiam ser capturadas para o envio no controlador
    return await sse_handler.send_stream_to_client(task=task)


@router.delete(
    "/apagar-varios/",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    response_model=ResponsePadrao,
    responses={
        status.HTTP_400_BAD_REQUEST: {"model": ResponsePadrao},
        status.HTTP_401_UNAUTHORIZED: {
            "model": ResponseException,
            "description": "Usuário não autenticado",
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ResponseException,
            "description": "Usuário Sem permissão para realizar operação",
        },
    },
    name="Apaga as conversas do usuário informadas por filtros",
)
@langfuse()
async def apagar_chats_por_filtros(data: FiltrosChatV2, request: Request):
    app_origem = request.state.decoded_token.azp
    usuario = request.state.decoded_token.login

    try:
        data.pagina = None
        data.por_pagina = None
        chats_paginados = await listar_chats_paginados(
            usuario, app_origem, data.to_filtros_chat()
        )
        chat_ids = [chat.id for chat in chats_paginados.chats]
        await apagar_todos(usuario=usuario, app_origem=app_origem, chatids=chat_ids)

        return JSONResponse(
            content={"status": 1, "mensagem": "Histórico apagado com sucesso!"},
            status_code=status.HTTP_200_OK,
        )
    except Exception as erro:
        logger.error(f"Erro ao apagar histórico: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro ao apagar histórico: {erro}"},
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.put(
    "/atualizar-varios/",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    responses={
        status.HTTP_400_BAD_REQUEST: {"model": ResponsePadrao},
        status.HTTP_401_UNAUTHORIZED: {
            "model": ResponseException,
            "description": "Usuário não autenticado",
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ResponseException,
            "description": "Usuário Sem permissão para realizar operação",
        },
    },
    name="Atualiza as conversas do usuário com os ids informados",
)
@langfuse()
async def atualizar_chats_por_filtros(entrada: FiltrosChatV2, request: Request):
    app_origem = request.state.decoded_token.azp
    usuario = request.state.decoded_token.login
    entrada.pagina = None
    entrada.por_pagina = None
    chats_paginados = await listar_chats_paginados(
        usuario, app_origem, entrada.to_filtros_chat()
    )
    chat_ids = [chat.id for chat in chats_paginados.chats]
    try:
        logger.info(f"Entrada valores {entrada}")
        if entrada.fixados is not None:
            await alterna_fixar_por_ids(
                usuario=usuario,
                app_origem=app_origem,
                chatids=chat_ids,
                fixar=not entrada.fixados,
                query_string="refresh=true",
            )
            logger.info(f"Valor entrada fixar: {entrada.fixados}")
            return JSONResponse(
                content={
                    "status": 1,
                    "mensagem": f"Chats {'fixados' if entrada.fixados else 'desafixados'} com sucesso!",
                },
                status_code=status.HTTP_200_OK,
            )

        if entrada.arquivados is not None:
            logger.info(f"If arquivar {entrada.arquivados}")
            await alterna_arquivar_por_ids(
                usuario,
                app_origem=app_origem,
                chatids=chat_ids,
                arquivar=not entrada.arquivados,
            )
            logger.info(f"Valor entrada arquivar: {entrada.arquivados}")
            return JSONResponse(
                content={
                    "status": 1,
                    "mensagem": f"Chats {'arquivados' if entrada.arquivados else 'desarquivados'} com sucesso!",
                },
                status_code=status.HTTP_200_OK,
            )
    except Exception as erro:
        logger.error(f"Erro ao desafixar chats: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro ao desafixar chats: {erro}"},
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.put(
    "/{chat_id}/mensagem/{msg_id}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    response_model=ResponsePadrao,
    responses={
        status.HTTP_400_BAD_REQUEST: {"model": ResponsePadrao},
        status.HTTP_401_UNAUTHORIZED: {
            "model": ResponseException,
            "description": "Usuário não autenticado",
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ResponseException,
            "description": "Usuário sem permissão para realizar operação",
        },
    },
    name="Edita uma mensagem (Gera nova versão V2)",
)
async def editar_mensagem(
    chat_id: str, msg_id: str, msg: MensagemEditadaInput, request: Request
):
    app_origem = request.state.decoded_token.azp
    usuario = request.state.decoded_token.login

    try:
        if chat_id and msg_id:
            nova_msg = await processar_edicao_mensagem(
                chat_id=chat_id,
                msg_id_original=msg_id,
                novo_conteudo=msg.conteudo,
                app_origem=app_origem,
                usuario=usuario,
            )

            return JSONResponse(
                content={
                    "status": 1,
                    "mensagem": "Nova versão da mensagem criada com sucesso!",
                    "nova_versao": nova_msg.versao,
                    "novo_id": nova_msg.codigo,
                },
                status_code=status.HTTP_200_OK,
            )

        return JSONResponse(
            content={
                "status": 0,
                "mensagem": "Erro ao identificar o chat ou a mensagem.",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    except Exception as erro:
        logger.error(f"Erro ao editar mensagem (V2): {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={
                "status": 0,
                "mensagem": f"Erro ao processar edição: {str(erro)}",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.post(
    "/parar-resposta/{correlacao_chamada_id}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    response_model=ResponsePadrao,
    responses={
        status.HTTP_400_BAD_REQUEST: {"model": ResponsePadrao},
        status.HTTP_401_UNAUTHORIZED: {
            "model": ResponseException,
            "description": "Usuário não autenticado",
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ResponseException,
            "description": "Usuário Sem permissão para realizar operação",
        },
    },
    name="Cria evento de parada execução de processamento de resposta do chat.",
)
@langfuse()
async def parar_processamento_resposta(correlacao_chamada_id, request: Request):
    """
    Cria um evento broadcast no REDIS que irá parar o processamento de resposta do chat
    caso este ainda esteja em execução, parando o processamento do chat.
    """
    app_origem = request.state.decoded_token.azp
    usuario = request.state.decoded_token.login
    try:
        if not correlacao_chamada_id or correlacao_chamada_id == "undefined":
            return JSONResponse(
                content={
                    "status": status.HTTP_400_BAD_REQUEST,
                    "mensagem": "Atenção a requisição deve possuir correlacao_chamada_id!",
                },
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        logger.info(
            f"Recebido stop processamento de correlacao_chamada_id: {correlacao_chamada_id}"
        )

        mensagem = MensagemChatStopRedis(
            channel_subscricao=TypeChannelRedisEnum.CHAT_STOP_CHANNEL.value,
            correlacao_chamada_id=correlacao_chamada_id,
            usuario=usuario,
            origem=app_origem,
            data_hora=datetime.now(),
        )

        await client_redis.publish_message(
            TypeChannelRedisEnum.CHAT_STOP_CHANNEL, mensagem.model_dump_json()
        )

        return JSONResponse(
            content={
                "status": status.HTTP_200_OK,
                "mensagem": "Operação de cancelamento realizada com sucesso!",
            },
            status_code=status.HTTP_200_OK,
        )

    except Exception as erro:
        logger.error(f"Erro ao tentar parar chamada: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={
                "status": 0,
                "mensagem": f"Erro ao tentar parar chamada: {erro}",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )
