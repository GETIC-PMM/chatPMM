import asyncio
import io
import logging
import mimetypes
import traceback
from typing import Any, Dict, List, Optional

from fastapi import Request, UploadFile

from src.core.agents.clima.clima_service import (
    baixa_blobs_zip_por_csv_id,
)
from src.core.agents.clima_brasil.clima_brasil import ClimaBrasil
from src.core.agents.climate_scanner.climate_scanner import ClimateScanner
from src.core.agents.e_controle.e_controle import EControleAgent, EControleConfig
from src.core.agents.gabi.gabi import Gabi
from src.core.agents.tic.tic_execucao import Tic
from src.domain.schemas import ChatGptInput
from src.exceptions import BusinessException, ServiceException
from src.infrastructure.azure_blob.azure_blob import AzureBlob
from src.infrastructure.env import MODELOS, get_modelo_padrao
from src.infrastructure.env_agent_config import get_agent_config
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedEntraIDToken
from src.messaging.chatstop import ChatStop
from src.service.e_controle_service import upload_files_e_controle
from src.service.quota_service import verify_quota
from src.util.modelos_validation import ModelosValidation
from src.util.upload_util import calcula_hash

logger = logging.getLogger(__name__)
chat_stop = ChatStop()


async def executar_agente(
    token: DecodedEntraIDToken,
    app_origem: Optional[str],
    agent_id: Optional[str],
    client_app_header: str,
    sse_handler: EventSseStreamHandler,
    chat_id: Optional[str] = None,
    chat_input: Optional[ChatGptInput] = None,
    files: Optional[List[UploadFile]] = None,
    max_concurrent_pdfs: Optional[int] = 2,
    max_concurrent_pecas: Optional[int] = 2,
    processamento=None,
    api_version: str = "v2",
):
    try:
        logger.info(f"chamou o executar agente, usuário: {token.login}")

        if not app_origem:
            raise ServiceException(
                "Não foi possível identificar o usuário! O app_origem não foi informado."
            )

        if not agent_id:
            raise ServiceException(
                "O ID do agente deve ser informado para executar o agente."
            )

        # FIXME ao encerrar o V1
        # ver regra completa na docstring da classe: ModelosValidation
        # não foi internalizado em ModelosValidation para não aumentar a dependencia com o modelo ChatInput, e classe ficar impura
        if api_version == "v1" and not chat_input.parametro_modelo_llm:
            chat_input.parametro_modelo_llm = get_modelo_padrao(token)

        ModelosValidation(token, MODELOS, api_version).validar_disponibilidade_modelo(
            chat_input.parametro_modelo_llm
        )

        # invoca o serviço de quota para verificar se a quota de uso do modelo foi atingida
        await verify_quota(chat_input.parametro_modelo_llm, token.login)

        await sse_handler.send_start_step(
            message="Executando agente",
            node_name="Executando agente",
        )

        agent = None
        if agent_id.lower() == "gabi":
            agent = Gabi(
                chat_id=chat_id,
                chatinput=chat_input,
                agent=(
                    get_agent_config()["LLM"]
                    if not chat_id
                    else get_agent_config()["RAGDocumentos"]
                ),
                app_origem=app_origem,
                token=token,
                client_app_header=client_app_header,
                sse_handler=sse_handler,
            )

        if agent_id.lower() == "climate_scanner":
            Bcolors.print_bold_red("EXECUTANDO o climate scanner")
            Bcolors.print_bold_green(f"INFORMAÇÕES chegadas no agente: {chat_input}")
            agent = ClimateScanner(
                chat_id=chat_id,
                chatinput=chat_input,
                agent=(get_agent_config()["LLM"]),
                app_origem=app_origem,
                token=token,
                client_app_header=client_app_header,
                sse_handler=sse_handler,
            )

        if agent_id.lower() == "clima_brasil":
            Bcolors.print_bold_red("EXECUTANDO o clima brasil")
            Bcolors.print_bold_green(f"INFORMAÇÕES chegadas no agente: {chat_input}")
            agent = ClimaBrasil(
                chat_id=chat_id,
                chatinput=chat_input,
                agent=(get_agent_config()["LLM"]),
                app_origem=app_origem,
                token=token,
                client_app_header=client_app_header,
                sse_handler=sse_handler,
            )

        if agent_id.lower() == "tic":
            Bcolors.print_bold_red("EXECUTANDO o agente TIC")
            agent = Tic(
                chat_input=chat_input,
                token=token,
                app_origem=app_origem,
                client_app_header=client_app_header,
                sse_handler=sse_handler,
                files=files,
                max_concurrent_pdfs=max_concurrent_pdfs,
                max_concurrent_pecas=max_concurrent_pecas,
            )

        if agent_id.lower() == "e_controle":
            Bcolors.print_bold_red("EXECUTANDO o agente E-Controle")
            config = EControleConfig(
                chat_id=chat_id,
                chatinput=chat_input,
                agent=get_agent_config()["RAGDocumentos"],
                app_origem=app_origem,
                token=token,
                sse_handler=sse_handler,
                client_app_header=client_app_header,
            )
            agent = EControleAgent(config=config)

        if not agent:
            logger.error(
                Bcolors.string_bold_red(f"Agente '{agent_id}' não encontrado.")
            )
            raise BusinessException(
                f"Agente '{agent_id}' não encontrado. Verifique se o ID do agente está correto e se o agente foi implementado."
            )

        task_execucao_agente = asyncio.create_task(
            agent.executar_prompt(),
            name=f"task_execucao_agente_{agent_id}_{chat_id if chat_id else 'NOVO'}",
        )
        await chat_stop.registra_task(
            correlacao_chamada_id=chat_input.correlacao_chamada_id,
            task_nova=task_execucao_agente,
        )

        await task_execucao_agente

    except asyncio.CancelledError:
        logger.warning(f"Execução do agente '{agent_id}' foi cancelada.")
        await sse_handler.send_end_step(
            message=f"Execução do agente '{agent_id}' foi cancelada pelo usuário.",
            node_name=f"executar_agente_cancelado-{chat_input.correlacao_chamada_id}",
        )

    except Exception as e:
        traceback.print_exc()
        raise


async def save_agent_files_to_blob(
    files: List[UploadFile],
    container_name: str,
) -> List[str]:
    """
    Salva uma lista de arquivos no Azure Blob Storage dentro do container especificado
    e retorna a lista de nomes/URLs dos blobs salvos.
    Faz upload concorrente dos arquivos.
    """
    blob = AzureBlob()

    async def upload_single_file(file: UploadFile) -> str:
        file_content = await file.read()
        logger.info(
            f"Lendo arquivo {file.filename} com tamanho {len(file_content)} bytes"
        )

        mime_type = file.content_type or "application/octet-stream"
        extensao = mimetypes.guess_extension(mime_type) or ""

        arquivo_simulado = io.BytesIO(file_content)

        hash_arquivo = await calcula_hash(arquivo_simulado)
        hash_arquivo = f"{hash_arquivo}-{len(file_content)}"

        nome_blob = f"{hash_arquivo}{extensao}"

        logger.info(f"Nome do Blob: {nome_blob}")
        logger.info(f"Hash: {hash_arquivo}")
        logger.info(f"Extensão: {extensao}")
        logger.info(f"Tamanho: {len(file_content)} bytes")

        upload_realizado = await blob.upload_blob(
            container_name, filename=nome_blob, data=file_content
        )

        if upload_realizado:
            logger.info(f"Arquivo salvo no container {container_name}: {nome_blob}")
        else:
            logger.warning(
                f"Arquivo já existente no container {container_name}: {nome_blob}"
            )

        return nome_blob

    upload_tasks = [upload_single_file(file) for file in files]
    saved_files = await asyncio.gather(*upload_tasks)
    Bcolors.print_bold_red(
        f"Arquivos salvos ou já existente no Azure Blob Storage-> {saved_files}!"
    )

    return saved_files


async def baixar_arquivos_zip_por_csv_id_service(
    file_id: str,
    container_name: Optional[str] = "climate-scanner",
) -> Optional[bytes]:
    """
    Serviço para baixar todos os blobs relacionados a um csv_id,
    montar um arquivo ZIP em memória e retornar os bytes do ZIP.

    :param csv_id: Id do CSV (com ou sem extensão)
    :param container_name: Nome do container no Azure Blob Storage
    :return: bytes do arquivo ZIP ou None se não encontrar blobs
    """
    logger.info(f"Iniciando download e zipagem dos arquivos para csv_id: {file_id}")

    try:
        zip_bytes = await baixa_blobs_zip_por_csv_id(file_id, container_name)
        if not zip_bytes:
            logger.warning(f"Nenhum arquivo encontrado para csv_id: {file_id}")
            return None

        logger.info(f"ZIP criado com sucesso para csv_id: {file_id}")
        return zip_bytes
    except Exception as e:
        logger.error(f"Erro ao baixar e zipar arquivos para csv_id {file_id}: {e}")
        raise


async def encaminha_agent(
    agent_id: str,
    files: Optional[List[UploadFile]],
    metadata: Optional[Dict[str, Any]],
    request: Request,
):
    """
    Dispatcher genérico. Roteia para o serviço específico do agente.
    Cada agente é responsável por sua própria lógica de upload/indexação.
    """
    agent_norm = str(agent_id).lower()
    token = request.state.decoded_token
    client_app_header = request.headers.get("X-Client-App")
    files = files or []
    metadata = metadata or {}

    # Roteia para o serviço específico do agente
    if agent_norm == "e_controle":
        return await upload_files_e_controle(
            token=token,
            client_app_header=client_app_header,
            metadados=metadata,
        )

    # Se agente não implementado, retorna mensagem
    raise ServiceException(
        f"Agente '{agent_id}' não possui serviço de upload implementado. "
        f"Agentes disponíveis: e_controle"
    )
