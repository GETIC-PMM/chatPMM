import asyncio
import io
import json
import logging
import os
import re
import zipfile
from datetime import datetime
from typing import BinaryIO, List, Literal, Optional

import aiohttp
import yt_dlp
from fastapi import HTTPException, UploadFile, status
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from starlette.responses import StreamingResponse

from src.conf.env import get_configs
from src.domain.enum.agente_rudi_enum import AgpRudiEnum
from src.domain.schemas import GabiResponse, ItemSistema, ItemSistemaComErro
from src.domain.status_arquivo_enum import StatusArquivoEnum
from src.exceptions import BusinessException, ServiceException
from src.infrastructure import env
from src.infrastructure.azure_blob.azure_blob import AzureBlob
from src.infrastructure.cognitive_search.assistente_gestao_processos_cs import (
    AssistenteGestaoProcessosCS,
)
from src.infrastructure.cognitive_search.documentos_cs import DocumentoCS
from src.infrastructure.cognitive_search.local_file_processor import LocalFileProcessor
from src.infrastructure.env import (
    CHUNK_OVERLAP,  # TAM_MAXIMO_ARQUIVO,
    CHUNK_SIZE,
    CONTAINER_NAME,
    EXT_ALVOS_GABI,
    INDEX_NAME_AGENTE_AGP_CONECTA,
    INDEX_NAME_AGENTE_AGP_RUDI,
    INDEX_NAME_DOCUMENTOS,
    MIME_TYPES_PERMITIDOS,
    NOME_PASTA_PADRAO,
    PERMITIDOS,
)
from src.infrastructure.mongo.upload_mongo import UploadMongo
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedToken
from src.service import base_conhecimento_service
from src.util import upload_util
from src.util.pdf_extrator_pagina.prompts.prompts_templates_extracao import (
    PROMPT_AGENTE_AGP_EXTRACAO_IMAGEM,
)
from src.util.upload_util import (
    calcula_hash,
    create_spooled_temporary_file,
    extrair_nome_limpo,
    fetch_evidence_file,
    get_mime_type_by_extension,
    getTextFromPages,
    parse_item,
)

configs = get_configs()
logger = logging.getLogger(__name__)

# @TODO mover para env ajustando de acordo com o ambiente
# URL_GABI = "http://chat-tcu-gabi.producao.rancher.tcu.gov.br"
# URL_GABI = "http://chat-tcu-gabi.desenvol.desenvol.rancher.tcu.gov.br"
# URL_GABI = "http://chattcu-gabi-desenvol.desenvol.rancher.tcu.gov.br"
# URL_GABI = "http://localhost:3031"

EXTENSOES_SUPORTADAS_TRANSCRICAO = {"mp3", "mp4", "webm"}
MSG_USUARIO_NAO_IDENTIFICADO = "Usuário não identificado"


async def processa_com_gabi(
    token: DecodedToken,
    mongo_registry: ItemSistema,
    language: str = "pt",
    tipo_conteudo: Literal["geral", "reuniao"] = "geral",
    link: Optional[str] = None,
) -> GabiResponse:
    logger.info("Invocando o GABI para o processamento do arquivo...")

    headers = {"Authorization": f"Bearer {token.raw_token}"}
    body = {
        "item_id": mongo_registry.id,
        "tipo_conteudo": tipo_conteudo,
        "language": language,
    }

    if link:
        body["link"] = link

    logger.info(f"Corpo da requisição: {body}")

    # sem timeout
    timeout = aiohttp.ClientTimeout(total=None)
    async with aiohttp.ClientSession(raise_for_status=True) as session:
        async with session.post(
            f"{configs.GABI_URL}/api",
            headers=headers,
            timeout=timeout,
            json=body,
        ) as response:
            Bcolors.print_bold_red(await response.text())

            response.raise_for_status()

            return GabiResponse.model_validate(await response.json())


def get_link_info(link: str):
    ydl_opts = {
        "skip_download": True,
        "format": "(bestvideo[height<=1080]+bestaudio)/best[height<=1080]",
        "quiet": False,
        "socket_timeout": 30,
        "retries": 3,
        "fragment_retries": 3,
        "skip_unavailable_fragments": True,
        "merge_output_format": "mp4",
        "allow_unplayable_formats": True,
        "compat_opts": {"no_youtube_unavailable_videos"},
        "extractor_args": {
            "youtube": {
                "player_client": ["android_embedded"],
                "player_skip": ["webp"],
                "skip": ["configs", "hls"],
            }
        },
    }
    tamanho = 0
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(link, download=False)
            formato_baixado = (
                info.get("requested_formats", [info])
                if "requested_formats" in info
                else [info]
            )
            for formato in formato_baixado:
                tamanho_ = formato.get("filesize") or formato.get("filesize_approx")
                if tamanho_:
                    tamanho += tamanho_
    except Exception as e:
        if "Requested format is not available".lower() in str(e).lower():
            raise ServiceException("Vídeo sem formato disponivel para download")
        else:
            raise ServiceException("Erro ao recuperar as informações do video")

    print(json.dumps(info, indent=4))

    titulo_video = info.get("title", None)
    id_video = info.get("id", None)

    is_live = info.get("is_live", False)
    live_status = info.get("was_live", True)
    if is_live and not live_status:
        raise ServiceException("Vídeos ao vivo do YouTube não podem ser transcritos.")

    return titulo_video, tamanho, id_video


async def processa_link(
    id_pasta_pai: str, link: str, token: DecodedToken
) -> GabiResponse | ItemSistema:
    youtube_regex = re.compile(r"^(https?://)?(www\.youtube\.com|youtu\.?be)/.+$")
    if youtube_regex.match(link):
        return await processa_link_yt(id_pasta_pai, link, token)
    try:
        buffer, tipo = await run_in_threadpool(fetch_evidence_file, link)
    except Exception as e:
        logger.warning(f"Erro ao tentar baixar arquivo direto: {e}")
        buffer, tipo = None, None
    if buffer and tipo:
        filename = extrair_nome_limpo(link)
        if not filename.lower().endswith(f".{tipo}"):
            filename = f"{filename}.{tipo}"

        return await processa_upload_url(id_pasta_pai, buffer, filename, token)
    return await processa_link_comum(id_pasta_pai, link, token)


async def processa_link_comum(
    id_pasta_pai: str, link: str, token: DecodedToken
) -> ItemSistema:
    if not token.login:
        raise ServiceException(MSG_USUARIO_NAO_IDENTIFICADO)
    payload = await upload_util.ler_html(link)
    buffer, nome_arquivo = upload_util.converter_list_text_para_docx(link, payload)
    pasta = await processa_upload_url(id_pasta_pai, buffer, nome_arquivo, token)
    return pasta


async def processa_link_yt(
    id_pasta_pai: str | None, link: str, token: DecodedToken
) -> GabiResponse:
    def __sanitize_filename(title):
        # Substitui caracteres especiais por um sublinhado
        sanitized_title = re.sub(r"[^\w\s-]", "", title)
        # Substitui espaços e hífens por um sublinhado
        # sanitized_title = re.sub(r"[\s-]+", "_", sanitized_title)
        # Converte para minúsculas
        # sanitized_title = sanitized_title.lower()

        return sanitized_title

    if not token.login:
        raise ServiceException(MSG_USUARIO_NAO_IDENTIFICADO)

    if not id_pasta_pai:
        id_pasta_pai = -1

    cogs = DocumentoCS(
        INDEX_NAME_DOCUMENTOS,
        CHUNK_SIZE,
        azure_search_key=configs.AZURE_SEARCH_DOCS_KEY.get_secret_value(),
        azure_search_url=configs.AZURE_SEARCH_DOCS_URL,
        chunk_overlap=CHUNK_OVERLAP,
        usr_roles=token.siga_roles,
        login=token.login,
    )

    loop = asyncio.get_event_loop()

    titulo, tamanho, video_id = await loop.run_in_executor(None, get_link_info, link)

    nome_blob = f"yt-{video_id}-{tamanho}.mp4"

    item = await UploadMongo.inserir_arquivo(
        ItemSistema(
            nome=f"{__sanitize_filename(titulo)}.mp4",
            id_pasta_pai=id_pasta_pai,
            tipo_midia="video/mp4",
            tamanho=str(tamanho),
            usuario=token.login.lower(),
            yt_link=link,
            nome_blob=nome_blob,
            status=StatusArquivoEnum.ARMAZENADO.value,
            st_arquivo=True,
            st_removido=False,
            data_criacao=(datetime.now()).strftime(env.FORMATO_DATA_HORA),
        ),
        client_app_header="chat-tcu-playground",
    )

    try:
        logger.info("Invocando o GABI para o processamento do link...")

        content = await processa_com_gabi(
            mongo_registry=item,
            token=token,
            language="pt",
            tipo_conteudo="geral",
            link=link,
        )

        logger.info(content)

        # extrai a extensão do arquivo armazenado durante o processamento
        extensao = item.nome_blob.split(".")[-1]

        # TODO AVALIAR COMO 2 PARTE DA REFATORACAO ABAIXO
        # 1. Extração via LocalFileProcessor
        pages, resumo = await LocalFileProcessor.process(
            content_bytes=content,
            extensao=extensao.lower(),
            real_filename=item.nome_blob,
            user_filename=item.nome,
            token=token,
            prompt=None,
        )

        await cogs.persiste_documentos(
            user_filename=item.nome,
            real_filename=item.nome_blob,
            pages=pages,
            resumo=resumo,
        )

        item = await UploadMongo.alterar_status(
            usr=token.login.lower(),
            arquivo=item,
            status=StatusArquivoEnum.PRONTO,
        )

        return item
    except Exception as error:
        if item and item.id:
            await UploadMongo.remover(object_id=item.id, usr=token.login.lower())

        raise error


async def processa_upload_url(
    id_pasta_pai: str, file: BinaryIO, filename: str, token: DecodedToken
) -> ItemSistema:
    extensao = filename.split(".")[-1]
    size = file.seek(0, os.SEEK_END)
    file.seek(0)
    azb = AzureBlob()

    cogs = DocumentoCS(
        INDEX_NAME_DOCUMENTOS,
        CHUNK_SIZE,
        azure_search_key=configs.AZURE_SEARCH_DOCS_KEY.get_secret_value(),
        azure_search_url=configs.AZURE_SEARCH_DOCS_URL,
        chunk_overlap=CHUNK_OVERLAP,
        usr_roles=token.siga_roles,
        login=token.login,
    )

    hash_arquivo = f"{await calcula_hash(file)}-{size}"
    nome_blob = f"{hash_arquivo}.{extensao}"
    await azb.upload_blob(CONTAINER_NAME, data=file, filename=nome_blob)
    tipo_calculado = get_mime_type_by_extension(filename)
    arquivo_mongo = await UploadMongo.inserir_arquivo(
        ItemSistema(
            nome=filename,
            id_pasta_pai=id_pasta_pai,
            tipo_midia=tipo_calculado,
            tamanho=str(size),
            usuario=token.login.lower(),
            nome_blob=nome_blob,
            status=StatusArquivoEnum.ARMAZENADO.value,
            st_arquivo=True,
            st_removido=False,
            data_criacao=(datetime.now()).strftime(env.FORMATO_DATA_HORA),
        ),
        client_app_header="chat-tcu-playground",
    )

    try:
        if not await cogs.verifica_existencia_documento(nome_blob):
            content = await create_spooled_temporary_file(file)
            # 1. Extração via LocalFileProcessor
            pages, resumo = await LocalFileProcessor.process(
                content_bytes=content,
                extensao=extensao.lower(),
                real_filename=nome_blob,
                user_filename=filename,
                token=token,
                prompt=None,
            )

            total_tokens_doc = sum(
                page.metadata.get("page_tokens", 0) for page in pages
            )
            arquivo_mongo.total_tokens = total_tokens_doc

            nome_blob_conteudo_extraido = f"{hash_arquivo}-conteudoextraido.txt"
            full_content = await getTextFromPages(pages)
            data_buffer = io.BytesIO(full_content.encode("utf-8"))
            logger.info(
                f"Persistindo conteúdo extraido: {len(full_content)} caracteres"
            )

            await azb.upload_blob(
                container_name=CONTAINER_NAME,
                filename=nome_blob_conteudo_extraido,
                data=data_buffer,
            )
            await cogs.persiste_documentos(
                user_filename=filename,
                real_filename=nome_blob,
                pages=pages,
                resumo=resumo,
            )
        else:
            logger.info(
                f"O documento {nome_blob} já está indexado. Pulando processamento."
            )

        pasta: ItemSistema = await UploadMongo.alterar_status(
            usr=token.login.lower(),
            arquivo=arquivo_mongo,
            status=StatusArquivoEnum.PRONTO,
        )
        return pasta
    except Exception as error:
        if arquivo_mongo and arquivo_mongo.id:
            await UploadMongo.remover(
                object_id=arquivo_mongo.id, usr=token.login.lower()
            )
        raise error


async def processa_upload(
    id_pasta_pai: str, arquivo: UploadFile, token: DecodedToken, client_app_header: str
):
    extensao = _verifica_extensao_arquivo(arquivo)
    _verifica_permissoes_arquivo(arquivo, extensao)
    _verifica_login_usuario(token)

    if not id_pasta_pai:
        id_pasta_pai = -1

    logger.info(f"Processando arquivo {arquivo.filename}")
    logger.info(
        f"O arquivo foi armazenado {'na memória' if arquivo._in_memory else 'no disco'}"
    )

    azb = AzureBlob()

    cogs = DocumentoCS(
        INDEX_NAME_DOCUMENTOS,
        CHUNK_SIZE,
        azure_search_key=configs.AZURE_SEARCH_DOCS_KEY.get_secret_value(),
        azure_search_url=configs.AZURE_SEARCH_DOCS_URL,
        chunk_overlap=CHUNK_OVERLAP,
        usr_roles=token.siga_roles,
        login=token.login,
    )

    # # content = await arquivo.read()
    # Usa o gerenciador de contexto para garantir que o arquivo seja fechado
    with arquivo.file as file:
        hash_arquivo = await calcula_hash(file)
        file.seek(0)
        hash_arquivo = f"{hash_arquivo}-{arquivo.size}"
        nome_blob = f"{hash_arquivo}.{extensao}"

        logger.info(f"Arquivo: {arquivo.filename}")
        logger.info(f"Extensão: {extensao}")
        logger.info(f"Hash: {hash_arquivo}")
        logger.info(f"Size: {arquivo.size}")
        # logger.info(f"Tamanho Content: {tamanho}")
        logger.info(f"Nome do Blob: {nome_blob}")
        logger.info(f"Id pasta pai: {id_pasta_pai}")

        await azb.upload_blob(CONTAINER_NAME, data=file, filename=nome_blob)

        pasta = await UploadMongo.inserir_arquivo(
            ItemSistema(
                nome=arquivo.filename,
                id_pasta_pai=id_pasta_pai,
                tipo_midia=arquivo.content_type,
                tamanho=str(arquivo.size),
                usuario=token.login.lower(),
                nome_blob=nome_blob,
                status=StatusArquivoEnum.ARMAZENADO.value,
                st_arquivo=True,
                st_removido=False,
                data_criacao=(datetime.now()).strftime(env.FORMATO_DATA_HORA),
            ),
            client_app_header=client_app_header,
        )

        try:
            content = file

            # passar o arquivo pelos métodos do gabi se estes forem dos tipos alvos
            if extensao.lower() in EXT_ALVOS_GABI:
                # verifica se a midia já foi indexada, alguma vez, por qualquer usr
                existe = await cogs.verifica_existencia_documento(nome_blob)

                if not existe:
                    logger.info("Processa o arquivo com o GABI")

                    gabi = await processa_com_gabi(
                        mongo_registry=pasta,
                        token=token,
                        language="pt",
                        tipo_conteudo="geral",
                    )

                    logger.info(gabi)

                    content = gabi
            if not await cogs.verifica_existencia_documento(nome_blob):
                pages, resumo = await LocalFileProcessor.process(
                    content_bytes=content,
                    extensao=extensao,
                    real_filename=nome_blob,
                    user_filename=arquivo.filename,
                    token=token,
                    prompt=None,
                )

                total_tokens_doc = sum(
                    page.metadata.get("page_tokens", 0) for page in pages
                )
                pasta.total_tokens = total_tokens_doc

                nome_blob_conteudo_extraido = f"{hash_arquivo}-conteudoextraido.txt"
                full_content = await getTextFromPages(pages)
                data_buffer = io.BytesIO(full_content.encode("utf-8"))
                logger.info(
                    f"Persistindo conteúdo extraido: {len(full_content)} caracteres"
                )

                await azb.upload_blob(
                    container_name=CONTAINER_NAME,
                    filename=nome_blob_conteudo_extraido,
                    data=data_buffer,
                )

                await cogs.persiste_documentos(
                    user_filename=arquivo.filename,
                    real_filename=nome_blob,
                    pages=pages,
                    resumo=resumo,
                )

            pasta = await UploadMongo.alterar_status(
                usr=token.login.lower(),
                arquivo=pasta,
                status=StatusArquivoEnum.PRONTO,
            )

            return pasta
        except Exception as error:
            if pasta and pasta.id:
                await UploadMongo.remover(object_id=pasta.id, usr=token.login.lower())

            raise error


async def upload_arquivo_agente_agp(
    agente_id: AgpRudiEnum,
    arquivo: UploadFile,
    token: DecodedToken,
    client_app_header: str,
    sobrepor_indice: bool = False,
) -> None:
    _verifica_login_usuario(token)

    extensao = _verifica_extensao_arquivo(arquivo)
    _verifica_permissoes_arquivo(arquivo, extensao)

    # # TODO:
    # # TESTE PARA EXTRAÇÃO DE PÁGINA ESPECÍFICA DO PDF
    # # MOVER PARA UM POSSÍVEL FUTURO TESTE DE INTEGRAÇÃO
    # if extensao.lower() == "pdf":
    #     content = await arquivo.read()
    #     pdf_document = fitz.open(stream=content, filetype="pdf")

    #     new_pdf = fitz.open()
    #     indice_pagina = 8
    #     new_pdf.insert_pdf(pdf_document, from_page=indice_pagina, to_page=indice_pagina)
    #     pagina_alvo_pdf_bytes = new_pdf.tobytes()

    #     # usa cliente Gemini da Google, para manter compatibilidad com o extrador pdf_processing_async
    #     # llm = genai.Client(
    #     #     vertexai=True,
    #     #     project="gcp-tcu-chattcu-sandbox",
    #     #     location="us-central1",
    #     # )

    #     # padrão GEMINI 2.5 FLASH da fábrica 08/01/2025
    #     llm = ModelFactory.get_model(
    #         token=token,
    #         model=MODELOS[MODELO_EXTRATOR_DOCUMENTOS],
    #         stream=False,
    #         max_tokens_out=2048,
    #         max_reasoning_tokens=0,
    #         temperatura=0,
    #         top_p=0.95,
    #     )

    #     prompt = PROMPT_AGENTE_AGP_EXTRACAO_IMAGEM
    #     extrator = ExtratorConteudoPaginaPDF(llm, new_pdf.metadata, prompt)
    #     resultado = await extrator.extrair_conteudo_estruturado(
    #         pagina_alvo_pdf_bytes
    #     )

    #     Bcolors.print_bold_blue(resultado)

    #     new_pdf.close()
    #     pdf_document.close()
    #     arquivo.file.seek(0)
    #     raise NotImplementedError(
    #         "PARA O TESTE!"
    #     )

    # ##### FIM TESTE

    azb = AzureBlob()
    cogs: AssistenteGestaoProcessosCS
    if agente_id == AgpRudiEnum.AGP_RUDI:
        cogs = _get_aisearch_cliente_agp(
            token, INDEX_NAME_AGENTE_AGP_RUDI, CHUNK_SIZE, CHUNK_OVERLAP
        )
        arquivo.filename = f"AGP-RUDI.{extensao}"
    elif agente_id == AgpRudiEnum.AGP_CONECTA:
        # testar outras configurações de chunk_size e chunk_overlap para o AGP Conecta
        cogs = _get_aisearch_cliente_agp(
            token, INDEX_NAME_AGENTE_AGP_CONECTA, CHUNK_SIZE, CHUNK_OVERLAP
        )
        arquivo.filename = f"AGP-CONECTA.{extensao}"
    else:
        agentes_permitidos = ", ".join([agente.name for agente in AgpRudiEnum])
        raise BusinessException(
            f"Agente AGP inválido: {agente_id}, Somente: {agentes_permitidos} são permitidos."
        )

    with arquivo.file as file:
        hash_arquivo = await calcula_hash(file)
        file.seek(0)
        hash_arquivo = f"{hash_arquivo}-{arquivo.size}"
        nome_blob = f"{hash_arquivo}.{extensao}"
        await azb.upload_blob(CONTAINER_NAME, data=file, filename=nome_blob)
        file.seek(0)

        item = ItemSistema(
            nome=arquivo.filename,
            id_pasta_pai=-1,
            tipo_midia=arquivo.content_type,
            tamanho=str(arquivo.size),
            usuario=token.login.lower(),
            nome_blob=nome_blob,
            status=StatusArquivoEnum.ARMAZENADO.value,
            st_arquivo=True,
            st_removido=False,
            data_criacao=(datetime.now()).strftime(env.FORMATO_DATA_HORA),
        )

        item_sistema = None
        if await UploadMongo.verifica_existencia_by_hash(item):
            item_sistema = await UploadMongo.buscar_arquivo_by_hash(nome_blob)
            if not sobrepor_indice:
                logger.info(
                    f"\n\n\nO arquivo do agente 'AGP' consta no blob Nome do blob: {nome_blob}\n\n\n"
                )
                raise BusinessException(
                    """O arquivo já foi processado anteriormente, ou consta na base! Ainda assim deseja processá-lo, utilize \
                    a opção de sobrepor_indice : 'true' no Form da requisição application/x-www-form-urlencoded.""",
                    code=status.HTTP_403_FORBIDDEN,
                )

        if not item_sistema:
            item_sistema = await UploadMongo.inserir_arquivo(
                item, client_app_header=client_app_header
            )

        if not item_sistema:
            raise ServiceException(
                "Não foi possível registrar o arquivo do agente 'AGP'."
            )

        try:
            await cogs.limpar_todo_indice()
            prompt = PROMPT_AGENTE_AGP_EXTRACAO_IMAGEM
            await cogs.persiste_documentos_agente_agp(
                user_filename=arquivo.filename,
                real_filename=nome_blob,
                content_bytes=file,
                extensao=extensao.lower(),
                token=token,
                prompt=prompt,
            )
            await base_conhecimento_service.atualizar_data_atualizacao(
                str(agente_id.value)
            )
            await UploadMongo.alterar_status(
                usr=token.login.lower(),
                arquivo=item_sistema,
                status=StatusArquivoEnum.PRONTO,
            )

            await UploadMongo.remover(
                object_id=item_sistema.id, usr=token.login.lower()
            )
        except Exception as error:
            if getattr(item_sistema, "id", None):
                await UploadMongo.remover(
                    object_id=item_sistema.id, usr=token.login.lower()
                )
            raise error


def _get_aisearch_cliente_agp(
    token,
    index_name: str,
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP,
) -> AssistenteGestaoProcessosCS:
    cogs = AssistenteGestaoProcessosCS(
        index_name,
        chunk_size,
        azure_search_key=configs.AZURE_SEARCH_SISTEMAS_KEY.get_secret_value(),
        azure_search_url=configs.AZURE_SEARCH_SISTEMAS_URL,
        chunk_overlap=chunk_overlap,
        usr_roles=token.siga_roles,
        login=token.login,
    )

    return cogs


def _verifica_extensao_arquivo(arquivo: UploadFile) -> str:
    if not arquivo.filename:
        raise ServiceException("Tipo de arquivo não permitido!")

    extensao = arquivo.filename.split(".")[-1].lower()
    if extensao not in PERMITIDOS:
        raise ServiceException("Tipo de arquivo não permitido!")
    return extensao


def _verifica_permissoes_arquivo(arquivo: UploadFile, extensao: str):
    if arquivo.content_type and arquivo.content_type not in MIME_TYPES_PERMITIDOS:
        raise ServiceException("Tipo de arquivo não permitido!")


def _verifica_login_usuario(token: DecodedToken):
    if not token.login:
        raise ServiceException(MSG_USUARIO_NAO_IDENTIFICADO)


# @TODO mover para upload_util
async def atribuir_arquivos_a_pastas(
    pastas: List[ItemSistema], arquivos: List[ItemSistema]
):
    for pasta in pastas:
        pasta.arquivos = []

        for arquivo in arquivos:
            if str(pasta.id) == str(arquivo.id_pasta_pai):
                pasta.arquivos.append(arquivo)


async def lista_pastas_com_arquivos(login: str):
    raiz = ItemSistema(id=-1, nome=NOME_PASTA_PADRAO, usuario=login.lower())

    pastas: List[ItemSistema] = await lista_itens(login, arquivos=False)
    pastas.insert(0, raiz)

    arquivos = await lista_itens(login, arquivos=True)

    await atribuir_arquivos_a_pastas(pastas, arquivos)

    return pastas


async def lista_itens(login: str, arquivos: bool | None = None):
    logger.info(f"Carrega a lista de arquivos do usuário: {login}")

    lista = []

    if not login:
        raise ServiceException(MSG_USUARIO_NAO_IDENTIFICADO)

    itens = await UploadMongo.listar_tudo(login.lower(), arquivos)

    for item in itens:
        lista.append(
            ItemSistema(
                id=str(item["_id"]),
                nome=item["nome"],
                usuario=item["usuario"],
                st_removido=item["st_removido"],
                id_pasta_pai=(
                    str(item["id_pasta_pai"])
                    if item["id_pasta_pai"] != -1
                    else item["id_pasta_pai"]
                ),
                data_criacao=item["data_criacao"],
                st_arquivo=item["st_arquivo"],
                tamanho=item["tamanho"] if "tamanho" in item else None,
                tipo_midia=item["tipo_midia"] if "tipo_midia" in item else None,
                nome_blob=item["nome_blob"] if "nome_blob" in item else None,
                status=item["status"] if "status" in item else None,
            )
        )

    return lista


async def busca_itens_por_ids(ids: List[str], login: str) -> List[ItemSistema]:
    logger.info(
        "Carrega a lista de arquivos do usuário "
        + "através dos ids informados: {login}-{','.join(ids)}"
    )

    lista = []

    if not login:
        raise ServiceException(MSG_USUARIO_NAO_IDENTIFICADO)

    if ids:
        itens = await UploadMongo.busca_por_varios_ids(
            ids=ids, usr=login.lower(), removido=None
        )

        if itens:
            for item in itens:
                lista.append(parse_item(item))

    return lista


async def adiciona_pasta(login: str, nome_pasta: str):
    if not login:
        raise ServiceException(MSG_USUARIO_NAO_IDENTIFICADO)

    if not nome_pasta:
        raise ServiceException("Nome da pasta não identificado")

    pasta = ItemSistema(nome=nome_pasta, usuario=login.lower())

    pasta = await UploadMongo.inserir_pasta(pasta)

    return pasta


async def exclui_item(item: str, login: str):
    if not item:
        raise ServiceException("Nome do item não identificado")

    if not login:
        raise ServiceException(MSG_USUARIO_NAO_IDENTIFICADO)

    logger.info(f"Excluir o item ({item})")

    item_db = await UploadMongo.busca_por_id(item, login.lower())

    if item_db and item_db.st_arquivo is not True:
        await UploadMongo.remover_filhos(item, login.lower())

    await UploadMongo.remover(item, login.lower())


async def exclui_varios_itens(itens: List[str], login: str):
    if not itens:
        raise ServiceException("Não foi localizado itens para excluir")

    if not login:
        raise ServiceException(MSG_USUARIO_NAO_IDENTIFICADO)

    logger.info(f"Excluir os itens ({','.join(str(id) for id in itens)})")

    # if login.lower() == "x96235071191":
    #     cogs = DocumentoCS(
    #         INDEX_NAME_DOCUMENTOS,
    #         CHUNK_SIZE,
    #         azure_search_key=configs.AZURE_SEARCH_DOCS_KEY.get_secret_value(),
    #         azure_search_url=configs.AZURE_SEARCH_DOCS_URL,
    #         chunk_overlap=CHUNK_OVERLAP,
    #         login=login,
    #     )

    #     for item in itens:
    #         item_db = await UploadMongo.busca_por_id(item, login.lower())
    #         if item_db and item_db.nome_blob and len(item_db.nome_blob) > 0:
    #             await cogs.delete_document(item_db.nome_blob, login.lower())

    await UploadMongo.remover_varios(itens, login.lower())


async def renomear_item(item_id: str, novo_nome: str, login: str):
    if not item_id:
        raise ServiceException("Id do item não identificado")

    if not novo_nome:
        raise ServiceException("Novo nome para o item não identificado")

    if not login:
        raise ServiceException(MSG_USUARIO_NAO_IDENTIFICADO)

    logger.info(f"Renomear o item ({item_id})")

    await UploadMongo.renomear_item(login.lower(), item_id, novo_nome)


async def download_item(
    item_id: str, login: str, transcricao: bool, ata: bool, chatid: Optional[str] = None
):
    # colocado a verificação com o null pois o frontend está
    # enviando null no lugar do id e ao receber está recebendo como string
    if not item_id or item_id == "null":
        raise ServiceException("Id do item não identificado")

    if item_id != "-1" and (
        len(item_id) != 24 or not all(c in "0123456789abcdef" for c in item_id.lower())
    ):
        raise ServiceException(
            "ID do item inválido. O ID deve ter 24 caracteres hexadecimais."
        )

    if not login:
        raise ServiceException(MSG_USUARIO_NAO_IDENTIFICADO)

    logger.info(f"Download do item ({item_id}) por {login}")

    item = None

    if item_id == "-1":
        logger.info("Download da pasta raiz")

        item = ItemSistema(id=-1, nome=NOME_PASTA_PADRAO, usuario=login.lower())

        item.arquivos = await UploadMongo.listar_filhos(item.id, login.lower(), True)

        logger.info(f"{len(item.arquivos)} serão zipados")
    else:
        try:
            item = await UploadMongo.busca_por_id(item_id, login.lower())

            if not item:
                raise ServiceException(f"Item com ID {item_id} não encontrado")

            item.arquivos = await UploadMongo.listar_filhos(
                item.id, login.lower(), True
            )

        except Exception as e:
            logger.error(f"Erro ao buscar item ou listar arquivos: {str(e)}")
            raise ServiceException(
                "Erro ao buscar item para download. Tente novamente mais tarde."
            ) from e

    if item:
        if item.st_arquivo:
            return await download_arquivo(item, transcricao, ata, chatid)

        return await download_pasta_zipada(item)

    raise ServiceException("Item para download não localizado")


def suporta_transcricao(extensao: str) -> bool:
    return extensao in EXTENSOES_SUPORTADAS_TRANSCRICAO


async def download_arquivo(
    arquivo: ItemSistema,
    transcricao: bool = False,
    ata: bool = False,
    chatid: Optional[str] = None,
):
    try:
        azb = AzureBlob()
        nome_arquivo = arquivo.nome_blob
        extensao = nome_arquivo.split(".")[-1].lower()

        # Validações preliminares
        validar_extensao_suportada(transcricao, ata, extensao)
        if ata or transcricao:
            nome_arquivo, tipo_midia = processar_transcricao_ou_ata(
                nome_arquivo, transcricao, ata, chatid
            )
        else:
            tipo_midia = arquivo.tipo_midia

        # Baixar arquivo ou criar streaming
        if transcricao:
            Bcolors.print_bold_blue(
                f"Baixando transcrição para o arquivo: {nome_arquivo}"
            )
            zip_stream = await gerar_zip_transcricao(nome_arquivo, azb)
            return criar_resposta_stream(
                zip_stream, tipo_midia, f"{nome_arquivo}-transcricao.zip"
            )

        # Download direto do arquivo no Azure Blob
        data = await baixar_arquivo_blob(azb, nome_arquivo)
        return criar_resposta_stream(data, tipo_midia, nome_arquivo)

    except HTTPException as e:
        # Exceções já tratadas, apenas lançar novamente.
        raise e
    except FileNotFoundError as e:
        logger.error(f"Arquivo não encontrado: {arquivo.nome_blob}")
        raise HTTPException(status_code=404, detail="Arquivo não encontrado.") from e
    except ConnectionError as e:
        logger.error("Falha na conexão com o Azure Blob Storage.")
        raise HTTPException(
            status_code=503,
            detail="Serviço de armazenamento temporariamente indisponível.",
        ) from e
    except Exception as error:
        logger.error(f"Erro inesperado ao processar o download: {str(error)}")
        raise HTTPException(
            status_code=500,
            detail="Ocorreu um erro inesperado ao processar o download. Tente novamente mais tarde.",
        ) from error


def validar_extensao_suportada(transcricao: bool, ata: bool, extensao: str) -> None:
    if (transcricao or ata) and not suporta_transcricao(extensao):
        raise HTTPException(
            status_code=400,
            detail=f"Arquivo com extensão '{extensao}' não suporta transcrição ou ata!",
        )


def processar_transcricao_ou_ata(
    nome_arquivo: str, transcricao: bool, ata: bool, chatid: Optional[str]
):
    tipo_midia = "text/plain"
    arquivos_transcricao = []

    if not chatid and ata:
        raise HTTPException(
            status_code=400,
            detail="Chat ID não informado para download de ata.",
        )

    if transcricao:
        arquivos_transcricao.extend(
            [
                f"{os.path.splitext(nome_arquivo)[0]}-total_transcript.txt",
                f"{os.path.splitext(nome_arquivo)[0]}-total_transcript_with_time_stamps.txt",
            ]
        )

        if ata:
            arquivos_transcricao.append(
                f"{os.path.splitext(nome_arquivo)[0]}-ata-reuniao-chat-{chatid}.docx"
            )
        nome_arquivo = arquivos_transcricao
    elif ata:
        nome_arquivo = (
            f"{os.path.splitext(nome_arquivo)[0]}-ata-reuniao-chat-{chatid}.docx"
        )
        tipo_midia = (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )

    return nome_arquivo, tipo_midia


async def gerar_zip_transcricao(arquivos: List[str], azb: AzureBlob):
    logger.info(f"Baixando transcrição: {arquivos}")
    return await generate_zip_transcricao(arquivos, azb)


async def baixar_arquivo_blob(azb: AzureBlob, nome_arquivo: str) -> bytes:
    data = await azb.download_blob(container_name=CONTAINER_NAME, filename=nome_arquivo)
    if not data:
        raise HTTPException(
            status_code=404, detail="Arquivo não encontrado no servidor."
        )
    logger.info(f"Download concluído: {nome_arquivo}")
    return data


def criar_resposta_stream(data, tipo_midia, nome_arquivo: str) -> StreamingResponse:
    return StreamingResponse(
        iter([data]) if isinstance(data, bytes) else data,
        media_type=tipo_midia,
        headers={
            "Content-Disposition": f'attachment; filename="{re.sub("[^0-9a-zA-Z._-]", "_", nome_arquivo)}"'
        },
    )


async def generate_zip_transcricao(arquivos_transcricao: List[str], azb: AzureBlob):
    zip_stream = io.BytesIO()

    with zipfile.ZipFile(zip_stream, mode="w") as zip_file:
        for arquivo in arquivos_transcricao:
            Bcolors.print_bold_blue(f"Adicionando arquivo {arquivo} ao zip")

            data = await azb.download_blob(
                container_name=CONTAINER_NAME, filename=arquivo
            )

            if not data:
                raise HTTPException(
                    status_code=404,
                    detail=f"Arquivo {arquivo} não encontrado no servidor.",
                )

            zip_file.writestr(arquivo, data)

            Bcolors.print_bold_green(f"Arquivo {arquivo} adicionado ao zip com sucesso")

    zip_stream.seek(0)

    return zip_stream


async def download_pasta_zipada(pasta: ItemSistema):
    logger.info("Tentando download de pasta zipada")

    try:
        azb = AzureBlob()

        logger.info(
            "Baixar os arquivos do Azure Blob Storage de uma pasta como arquivo zip"
        )

        if pasta.arquivos:
            erros = []
            zip_stream = await generate_zip_stream(pasta.arquivos, azb, erros)

            if erros:
                with zipfile.ZipFile(zip_stream, mode="a") as zip_file:
                    zip_file.writestr("erros.txt", "\n".join(erros))

                zip_stream.seek(0)

            if erros:
                logger.error(
                    f"Erros ocorreram ao baixar os arquivos para zip: \n{',\n '.join(erros)}"
                )

            # verifica se zip_stream foi gerado com sucesso
            if not zip_stream or zip_stream.getbuffer().nbytes == 0:
                raise ServiceException(
                    "Falha ao gerar o arquivo zip para download da pasta"
                )

            return StreamingResponse(
                zip_stream,
                media_type="application/zip",
                headers={
                    "Content-Disposition": f"attachment;filename={re.sub('[^0-9a-zA-Z_-]', '_', pasta.nome)}.zip"
                },
            )

        raise ServiceException("Falha ao selecionar os arquivos da pasta para download")
    except Exception as error:
        raise error


async def generate_zip_stream(files: List[ItemSistema], azb: AzureBlob, erros: list):
    zip_stream = io.BytesIO()

    with zipfile.ZipFile(zip_stream, mode="w") as zip_file:
        for file in files:
            data = None

            try:
                data = await azb.download_blob(
                    container_name=CONTAINER_NAME, filename=file.nome_blob
                )
            except FileNotFoundError:
                erros.append(f"Arquivo {file.nome} não encontrado no repositório.")
            except Exception as e:
                erros.append(f"Erro ao baixar arquivo {file.nome}: {str(e)}")

            if data:
                zip_file.writestr(file.nome, data)

    zip_stream.seek(0)

    return zip_stream


async def copiar_itens(
    id_pasta_destino: str, ids_itens: List[str], login: str
) -> List[ItemSistema]:
    if not id_pasta_destino:
        raise ServiceException("Pasta de destino não identificada")

    if not ids_itens:
        raise ServiceException("Itens não identificados para movimentação")

    if not login:
        raise ServiceException(MSG_USUARIO_NAO_IDENTIFICADO)

    itens_copiados: List[ItemSistema] = []
    itens_com_erros: List[ItemSistemaComErro] = []

    for id_item in ids_itens:
        try:
            item = await UploadMongo.copiar_item(
                id_item, id_pasta_destino, login.lower()
            )

            itens_copiados.append(item)
        except Exception as e:
            file = await UploadMongo.busca_por_id(id_item, login.lower())

            item_com_erro = ItemSistemaComErro(item=file, erro=str(e))

            itens_com_erros.append(item_com_erro)

    st = 0
    msg = ""

    if itens_copiados and not itens_com_erros:
        st = 1
        msg = "Itens copiados com sucesso!"
    elif itens_copiados and itens_com_erros:
        st = 1
        msg = (
            f"Alguns itens copiados com sucesso, todavia os arquivos "
            f"'{', '.join([item.item.nome for item in itens_com_erros])}' já constam no destino"
        )
    else:
        st = 0
        msg = f"Erro ao copiar os arquivos '{', '.join([item.item.nome for item in itens_com_erros])}!"

    return JSONResponse(
        content={
            "status": st,
            "mensagem": msg,
            "itens": [item.model_dump() for item in itens_copiados],
            "itens_com_erros": [item.model_dump() for item in itens_com_erros],
        },
        status_code=status.HTTP_201_CREATED,
    )


async def mover_itens(
    id_pasta_destino: str, ids_itens: List[str], login: str
) -> List[ItemSistema]:
    if not id_pasta_destino:
        raise ServiceException("Pasta de destino não identificada")

    if not ids_itens:
        raise ServiceException("Itens não identificados para movimentação")

    if not login:
        raise ServiceException(MSG_USUARIO_NAO_IDENTIFICADO)

    itens_movidos: List[ItemSistema] = []
    itens_com_erros: List[ItemSistemaComErro] = []

    for id_item in ids_itens:
        try:
            item = await UploadMongo.mover_item(
                id_item, id_pasta_destino, login.lower()
            )

            itens_movidos.append(item)
        except Exception as e:
            file = await UploadMongo.busca_por_id(id_item, login.lower())

            item_com_erro = ItemSistemaComErro(item=file, erro=str(e))

            itens_com_erros.append(item_com_erro)

    st = 0
    msg = ""

    if itens_movidos and not itens_com_erros:
        st = 1
        msg = "Itens movidos com sucesso!"
    elif itens_movidos and itens_com_erros:
        st = 1
        msg = (
            f"Alguns itens movidos com sucesso, todavia os arquivos "
            f"'{', '.join([item.item.nome for item in itens_com_erros])}' já constam no destino"
        )
    else:
        st = 0
        msg = f"Erro ao mover os arquivos '{', '.join([item.item.nome for item in itens_com_erros])}!"

    return JSONResponse(
        content={
            "status": st,
            "mensagem": msg,
            "itens": [item.model_dump() for item in itens_movidos],
            "itens_com_erros": [item.model_dump() for item in itens_com_erros],
        },
        status_code=status.HTTP_200_OK,
    )


async def baixar_arquivo_agente(item_id: str, login: str) -> StreamingResponse:
    if not item_id or item_id == "null":
        raise ServiceException("Id do item não identificado")

    if item_id != "-1" and (
        len(item_id) != 24 or not all(c in "0123456789abcdef" for c in item_id.lower())
    ):
        raise ServiceException(
            "ID do item inválido. O ID deve ter 24 caracteres hexadecimais."
        )

    if not login:
        raise ServiceException(MSG_USUARIO_NAO_IDENTIFICADO)

    item = await UploadMongo.busca_por_id_todos(item_id)
    arquivo = await download_arquivo(item, False, False, None)

    return arquivo
