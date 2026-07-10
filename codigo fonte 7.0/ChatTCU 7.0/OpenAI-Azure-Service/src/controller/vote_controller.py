import asyncio
import logging
import shutil
import traceback
import uuid
from http.client import INTERNAL_SERVER_ERROR
from typing import Optional

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse

from src.core.agents.agent_factory import get_agent_executor
from src.decorator.langfuse_tracing import langfuse
from src.domain.schemas import ResponseException, ResponsePadrao
from src.exceptions import BusinessException
from src.infrastructure.lang_graph.command.factory_command import CommandFactory
from src.infrastructure.lang_graph.dto.chunk_response import (
    ChunkResponseDTO,
)
from src.infrastructure.lang_graph.dto.command_dtos import CommandDTO
from src.infrastructure.lang_graph.dto.vote_request import VoteRequestDTO
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.role_checker import RoleChecker
from src.infrastructure.roles import COMUM, DESENVOLVEDOR, PREVIEW
from src.messaging.chatstop import ChatStop

logger = logging.getLogger(__name__)


router = APIRouter()

chat_stop = ChatStop()

descricao_api_voto = """Realiza iterações com endpoint Vote
        Default deste endpoint é fornecer um media-type text/event-stream, que poder ser consumido por clientes que implementam
        o padrão Server-Sent Events (SSE).

        Para obter uma resposta em JSON, o cliente deve enviar no header da requisição o Accept: application/json.

        Obs.:
        1 - uma fila que contabiliza todos eventos e se Accept for application/json envia tudo de uma vez com um JSONResponse,
        ao final da execução corrente em que se encontra o grafo;

        2 - se a chamada Accept: "application/json" não há a possibilidade de streaming, somente é enviado o json de todos
        eventos em uma lista.

        3 - se o cliente necessita de stream, deve ser implentado o consumo do SSE (via text/event-stream),
        menos complexo e mais eficiente.
        https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events

        stream: -> Para o media-type application/json
        thread_id_checkpoint: null -> para iniciar um voto novos
        thread_id_checkpoint: "id" -> para continuar um voto existente a partir da parada, com o id do checkpoint do voto.
        correlacao_chamada_id: id de correlação da chamada
        prompt_usuario ->
        - 1º iteração de mensagem nº do processo do E-TCU,
        - 2º iteração de mensagem -> lista de peças do processo.
        - exemplo: [{
                    numero_documento: 123,
                    tipo_documento_equivalente: 'INSTRUCAO',
                    numero_ordem_peca: 1,
                    tipo_documento: 'XYZ',
                    assunto: "ABC"
                }, ...]

    """


@router.post(
    "/command/",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    include_in_schema=False,
    name="Interage com endpoint genérico que implementa o pattern Command, possibilitando a execução de comandos customizados",
    description="""Excecuta commando pré-definido de forma genérica, utilizando prioritariamente
                    com o objetivo de realizar comandos relacionados a configuração de componentes,
                    como persistência de estados e resgate de dados de configuração.""",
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
)
@langfuse()
async def do_command(command_dto: CommandDTO, request: Request):
    try:
        try:
            caminho = shutil.which("pdftotext")
            if caminho:
                logger.info(f"'pdftotext' encontrado no caminho: {caminho}")
            else:
                logger.error(
                    "'pdftotext' não foi encontrado no container. Instale o pacote 'poppler-utils'."
                )
        except Exception as e:
            logger.error(f"Erro ao verificar 'pdftotext': {e}")

        # fabrica comando genérico, que construirá a referida classe.
        clazz_command = CommandFactory.create_command(
            command_type_clazz=command_dto.command,
            content_object=command_dto.content_object,
            decoded_token=request.state.decoded_token,
        )

        result_cmd = await clazz_command.execute()

        # é responsabildiade do comando retornar o objeto do tipo do seu uso.
        return result_cmd

    except BusinessException as be:
        logger.error(f"Erro ao enviar prompt com log: {be}")
        traceback.print_exc()
        return {"status": be.code, "data": f"Atenção: {be.message}"}

    except Exception as erro:
        logger.error(f"Erro ao enviar prompt com log: {erro}")
        traceback.print_exc()
        return {
            "status": INTERNAL_SERVER_ERROR,
            "data": f"{erro}",
        }


@router.post(
    "/",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    include_in_schema=True,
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
    name="Realiza uma iteração com endpoint Vote",
    description=descricao_api_voto,
)
@router.post(
    "/{chat_id}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    include_in_schema=True,
    name="Realiza uma iteração com endpoint Vote com chat_id passado",
    description=descricao_api_voto,
    response_model=ChunkResponseDTO,
    response_class=JSONResponse,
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
                "application/json": {},
                "text/event-stream": {},
            },
            "description": "Successful Response",
        },
    },
)
@langfuse()
async def vote_chat(
    vote_request: VoteRequestDTO,
    request: Request,
    chat_id: Optional[str] = None,
    thread_id_checkpoint: Optional[str] = None,
):
    token = request.state.decoded_token
    app_origem = token.azp
    client_app_header = request.headers.get("X-Client-App", "outros-clientes")

    if vote_request.correlacao_chamada_id is None:
        vote_request.correlacao_chamada_id = str(uuid.uuid4())
        logger.warning(
            f"Nenhuma correlação de chamada fornecida, gerando um novo para rastreio: {vote_request.correlacao_chamada_id}"
        )

    logger.info(
        Bcolors.string_bold_green(
            f">> Voto-V1: Login: '{token.login}' "
            + f"- App Origem: '{app_origem}' "
            + f"- Modelo sel.: '{vote_request.parametro_modelo_llm}' "
            + f"- Stream: {vote_request.stream}"
        )
    )

    if thread_id_checkpoint:
        vote_request.thread_id_checkpoint = thread_id_checkpoint

    is_accept_requested_applicationjson = (
        "application/json" in request.headers.get("Accept", "").lower()
    )

    if is_accept_requested_applicationjson:
        vote_request.stream = False
        vote_request.incluir_steps = False

    sse_handler = EventSseStreamHandler(
        is_accept_requested_applicationjson, include_steps=vote_request.incluir_steps
    )

    executor_fn = get_agent_executor(vote_request.tipo_geracao)

    task = asyncio.create_task(
        executor_fn(
            chat_id=chat_id,
            vote_request=vote_request,
            token=token,
            app_origem=app_origem,
            client_app_header=client_app_header,
            sse_handler=sse_handler,
        )
    )
    # tatamento de exceções foi todo internalizado, pois exceções quando em text\event-stream
    # quebravam e não conseguiam ser capturadas para o envio no controlador
    return await sse_handler.send_stream_to_client(task=task)
