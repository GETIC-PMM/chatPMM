import asyncio
import logging
import os
from datetime import datetime
from io import BytesIO
from tempfile import NamedTemporaryFile
from typing import Any, List, Optional

from fastapi import UploadFile, status
from langchain.docstore.document import Document as LCDocument
from pydantic import BaseModel, ValidationError

from src.conf.env import get_configs
from src.core.agents.e_controle.e_controle_documento_service import (
    EControleDocumentoService,
)
from src.core.agents.e_controle.e_controle_fila import (
    EControleFilaService,
    QueueTask,
    TaskStatus,
)
from src.domain.schemas import ItemSistema
from src.domain.status_arquivo_enum import StatusArquivoEnum
from src.exceptions import BusinessException, ServiceException
from src.infrastructure import env
from src.infrastructure.azure_blob.azure_blob import AzureBlob
from src.infrastructure.cognitive_search.econtrole_cs import EControleCS
from src.infrastructure.cognitive_search.local_file_processor import LocalFileProcessor
from src.infrastructure.env import (
    CHUNK_OVERLAP,
    INDEX_NAME_E_CONTROLE,
)
from src.infrastructure.mongo.upload_mongo import UploadMongo
from src.infrastructure.security_tokens import DecodedToken
from src.service.documento_ged_service import (
    _obter_content_type_por_extensao,
    _obter_extensao_real_ged,
    obter_documento_pdf_por_codigo_ged,
    obter_metadados_documento_por_codigo_ged,
    registrar_conclusao_indexacao_ged,
)
from src.service.upload_service import (
    _verifica_login_usuario as verifica_login_usuario,
)
from src.util.upload_util import calcula_hash, write_data_in_temporary_file

logger = logging.getLogger(__name__)
configs = get_configs()

E_CONTROLE_CONTAINER = os.environ.get("E_CONTROLE_CONTAINER", "e-controle")
CHUNK_SIZE_E_CONTROLE = 4000
MAX_LOCAL_FILE_PROCESS_RETRIES = 3
LOCAL_FILE_PROCESS_RETRY_BASE_SECONDS = 1.5
SUPPORTED_EXTENSIONS_FOR_INDEXING = {"pdf", "docx"}

# Azure OpenAI embedding tem limite de 10.485.760 caracteres por input
_MAX_CHARS_PER_CHUNK = 8_000_000


def _normalizar_token_payload(token_data: dict[str, Any]) -> dict[str, Any]:
    return {
        "raw_token": token_data.get("raw_token"),
        "siga_culs": token_data.get("siga_culs") or token_data.get("codigo_usuario"),
        "siga_nuls": token_data.get("siga_nuls") or token_data.get("nome"),
        "siga_clot": token_data.get("siga_clot") or token_data.get("codigo_lotacao"),
        "siga_slot": token_data.get("siga_slot") or token_data.get("lotacao"),
        "siga_lot": token_data.get("siga_lot")
        or token_data.get("nome_lotacao_completo"),
        "siga_luls": token_data.get("siga_luls") or token_data.get("login"),
        "azp": token_data.get("azp"),
        "azpacr": token_data.get("azpacr"),
        "roles": token_data.get("roles"),
    }


def _coerce_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "t", "sim", "s", "yes", "y"}
    return bool(value)


def _is_spreadsheet_extension(extensao: str) -> bool:
    return (extensao or "").lower().strip().lstrip(".") in {"xlsx", "xls"}


def _dividir_doc_xlsx_se_necessario(
    doc,
    arquivo_nome: str,
    chunk_index: int,
) -> list:
    """
    Divide Document de XLSX em sub-chunks se o conteúdo exceder o limite.
    Preserva metadados originais.
    """
    content = doc.page_content or ""
    char_count = len(content)

    if char_count <= _MAX_CHARS_PER_CHUNK:
        return [doc]

    logger.warning(
        "[E-Controle] Planilha chunk=%s do arquivo=%s tem %s chars (limite=%s). Dividindo.",
        chunk_index,
        arquivo_nome,
        char_count,
        _MAX_CHARS_PER_CHUNK,
    )

    sub_chunks = []
    i = 0
    sub_idx = 0
    while i < len(content):
        parte = content[i : i + _MAX_CHARS_PER_CHUNK]
        sub_chunks.append(
            LCDocument(
                page_content=parte,
                metadata={**(doc.metadata or {}), "sub_chunk": sub_idx},
            )
        )
        i += _MAX_CHARS_PER_CHUNK
        sub_idx += 1

    return sub_chunks


def _validate_extension_supported(extensao: str) -> None:
    """Valida se extensão é suportada para indexação no e-controle."""
    ext_lower = (extensao or "").lower().strip().lstrip(".")
    if not ext_lower:
        raise ServiceException("Extensão do arquivo não identificada.")

    if ext_lower not in SUPPORTED_EXTENSIONS_FOR_INDEXING:
        raise ServiceException(
            f"Tipo de arquivo não suportado para indexação no e-controle: .{ext_lower}. "
            f"Extensões suportadas: {', '.join(sorted(SUPPORTED_EXTENSIONS_FOR_INDEXING))}"
        )


def _is_rate_limit_or_token_error(error: Exception) -> bool:
    message = str(error or "").lower()
    return (
        "token limit will exceed" in message
        or "ratelimiterror" in message.lower()
        or "string_above_max_length" in message
        or "string too long" in message
        or "context_length_exceeded" in message
    )


def _is_retryable_local_file_process_error(error: Exception) -> bool:
    message = str(error or "")
    lowered = message.lower()

    if isinstance(error, FileNotFoundError):
        return "/tmp/" in message and message.endswith(".pdf'")

    return (
        "no such file or directory" in lowered
        and "/tmp/" in message
        and ".pdf" in lowered
    )


def _is_text_extraction_failed(error: Exception) -> bool:
    """Detecta falha de extração de texto (possível formato errado)."""
    message = str(error or "").lower()
    return "nenhum texto foi encontrado" in message


async def _processar_local_file_com_retry(
    *,
    file,
    nome_blob: str,
    arquivo_nome: str,
    extensao: str,
    token: DecodedToken,
    prompt_resumo: Optional[str] = None,
):
    payload = file.getvalue() if hasattr(file, "getvalue") else None
    last_error = None
    extensao_atual = extensao

    # Planilha: somente extração para indexação (sem resumo)
    if _is_spreadsheet_extension(extensao_atual):
        logger.info(
            "[E-Controle] Planilha detectada (%s). Sem sumarização, somente indexação.",
            extensao_atual,
        )
        current_file = BytesIO(payload) if payload is not None else file
        current_file.seek(0)

        with NamedTemporaryFile(
            suffix=f".{extensao_atual.lower()}", delete=False
        ) as temp_file:
            await write_data_in_temporary_file(current_file, temp_file)
            pages = await LocalFileProcessor.load_document(
                temp_file=temp_file,
                filename=nome_blob,
                extensao=extensao_atual.lower(),
                token=token,
            )

        try:
            os.unlink(temp_file.name)
        except Exception:
            pass

        return pages or [], None

    # fluxo atual para pdf/docx
    prompt_efetivo = prompt_resumo

    for attempt in range(1, MAX_LOCAL_FILE_PROCESS_RETRIES + 1):
        try:
            current_file = BytesIO(payload) if payload is not None else file
            current_file.seek(0)

            return await LocalFileProcessor.process(
                content_bytes=current_file,
                real_filename=nome_blob,
                user_filename=arquivo_nome,
                extensao=extensao_atual.lower(),
                token=token,
                prompt=prompt_efetivo,
            )
        except Exception as error:
            last_error = error

            if _is_rate_limit_or_token_error(error) and prompt_efetivo is not None:
                logger.warning(
                    "[E-Controle] Erro de rate limit/token na sumarização. "
                    "Retentando sem resumo. arquivo=%s extensao=%s erro=%s",
                    arquivo_nome,
                    extensao_atual,
                    str(error),
                )
                prompt_efetivo = None
                continue

            if _is_text_extraction_failed(error) and extensao_atual.lower() != "pdf":
                logger.warning(
                    "[E-Controle] Falha de extração com extensão=%s. "
                    "Retentando como PDF. arquivo=%s erro=%s",
                    extensao_atual,
                    arquivo_nome,
                    str(error),
                )
                extensao_atual = "pdf"
                prompt_efetivo = prompt_resumo
                continue

            if (
                _is_retryable_local_file_process_error(error)
                and attempt < MAX_LOCAL_FILE_PROCESS_RETRIES
            ):
                wait_seconds = LOCAL_FILE_PROCESS_RETRY_BASE_SECONDS * attempt
                logger.warning(
                    "[E-Controle] Falha temporária (%s/%s). aguardando %.1fs. "
                    "arquivo=%s extensao=%s erro=%s",
                    attempt,
                    MAX_LOCAL_FILE_PROCESS_RETRIES,
                    wait_seconds,
                    arquivo_nome,
                    extensao_atual,
                    str(error),
                )
                await asyncio.sleep(wait_seconds)
                continue

            raise

    raise last_error


def _montar_file_name_ai_search(
    metadados_ged: Optional[dict[str, Any]],
    fallback_nome_arquivo: str,
) -> str:
    if not isinstance(metadados_ged, dict):
        return fallback_nome_arquivo

    nome = (metadados_ged.get("nomeArquivo") or "").strip()
    extensao = (metadados_ged.get("extensao") or "").strip().lstrip(".")

    if not nome:
        return fallback_nome_arquivo

    if extensao and not nome.lower().endswith(f".{extensao.lower()}"):
        return f"{nome}.{extensao.lower()}"

    return nome


def _montar_resultado_api(
    *,
    status_resultado: str,
    mensagem: str,
    codigo_arquivo_eletronico_catalogado: Optional[int] = None,
    numero_versao: Optional[int] = None,
    versoes_indexadas: Optional[list[int]] = None,
    conclusao_indexacao_registrada: Optional[bool] = None,
) -> dict:
    """
    Monta resposta simplificada da indexação para consumo do controller.
    Usuário final precisa apenas de mensagem e status de indexação quando sucesso.
    """

    status_map = {
        "ja_indexado": "ja_indexado",
        "ja_indexado_blob_restaurado": "ja_indexado",
        "registro_mongo_e_blob_restaurados": "ja_indexado",
        "reindexado": "indexado",
        "reindexado_nova_versao": "indexado",
        "indexado_novo": "indexado",
    }
    status_indexacao = status_map.get(status_resultado, "indexado")

    return {
        "status": status_indexacao,
        "mensagem": mensagem,
        "detalhes": {
            "codigo_arquivo_eletronico_catalogado": codigo_arquivo_eletronico_catalogado,
            "numero_versao": numero_versao,
            "versoes_indexadas": versoes_indexadas,
            "conclusao_indexacao_registrada": conclusao_indexacao_registrada,
        },
    }


async def _consultar_estado_documento_ged(
    *,
    nome_blob: str,
    # item: ItemSistema,
    azb: AzureBlob,
    econtrole_cs: EControleCS,
    codigo_arquivo_eletronico_catalogado: int,
    numero_versao: Optional[int],
) -> dict:
    item_mongo = await UploadMongo.buscar_arquivo_by_hash(nome_blob)
    mongo_existe = item_mongo is not None

    blob_existe = await azb.verifica_existencia_arquivo_container(
        file_name=nome_blob,
        container_name=E_CONTROLE_CONTAINER,
    )

    search_existe = await econtrole_cs.verifica_existencia_por_codigo_e_versao(
        codigo_ged=codigo_arquivo_eletronico_catalogado,
        numero_versao=numero_versao,
    )

    docs_mesmo_codigo = await econtrole_cs.buscar_por_codigo_ged(
        codigo_ged=codigo_arquivo_eletronico_catalogado,
        top=300,
    )

    versoes_indexadas = sorted(
        {
            doc.get("numero_versao")
            for doc in docs_mesmo_codigo
            if doc.get("numero_versao") is not None
        }
    )

    versao_atual_indexada = False
    if numero_versao is not None:
        versao_atual_indexada = any(
            doc.get("numero_versao") == numero_versao for doc in docs_mesmo_codigo
        )
    else:
        versao_atual_indexada = search_existe

    versao_alterada_detectada = False
    if numero_versao is not None:
        versao_alterada_detectada = any(
            doc.get("numero_versao") is not None
            and doc.get("numero_versao") != numero_versao
            for doc in docs_mesmo_codigo
        )

    return {
        "item_mongo": item_mongo,
        "mongo_existe": mongo_existe,
        "blob_existe": blob_existe,
        "search_existe": search_existe,
        "docs_mesmo_codigo": docs_mesmo_codigo,
        "versoes_indexadas": versoes_indexadas,
        "versao_atual_indexada": versao_atual_indexada,
        "versao_alterada_detectada": versao_alterada_detectada,
    }


async def _garantir_registro_mongo(
    *,
    item: ItemSistema,
    item_mongo_existente: Optional[ItemSistema],
    token: DecodedToken,
    client_app_header: str,
    marcar_pronto: bool = False,
):
    if item_mongo_existente:
        if (
            marcar_pronto
            and item_mongo_existente.status != StatusArquivoEnum.PRONTO.value
        ):
            item_mongo_existente = await UploadMongo.alterar_status(
                usr=token.login.lower(),
                arquivo=item_mongo_existente,
                status=StatusArquivoEnum.PRONTO,
            )
        return item_mongo_existente

    novo_item = await UploadMongo.inserir_arquivo(
        item,
        client_app_header=client_app_header,
    )

    if marcar_pronto:
        novo_item = await UploadMongo.alterar_status(
            usr=token.login.lower(),
            arquivo=novo_item,
            status=StatusArquivoEnum.PRONTO,
        )

    return novo_item


async def processa_metadata_e_controle(
    metadados: dict,
    token: DecodedToken,
) -> dict:
    acao_controle = metadados.get("acao_controle") or metadados.get(
        "codigoAcaoControle"
    )
    if not acao_controle:
        raise ServiceException(
            "Ação de controle é obrigatória nos metadados para e-controle."
        )

    logger.info(f"[E-Controle] Metadados processados: ação_controle={acao_controle}")
    return {"acao_controle": acao_controle}


async def _verifica_e_prepara_blob(
    arquivo: UploadFile,
    acao_controle: Optional[str],
    extensao: str,
    file,
) -> tuple[str, str]:
    """Calcula hash e prepara nome do blob."""
    hash_arquivo = await calcula_hash(file)
    file.seek(0)
    hash_arquivo = f"{hash_arquivo}-{arquivo.size}"

    if acao_controle and acao_controle.strip():
        acao_prefix = acao_controle.strip().replace("/", "-")
        nome_blob = f"{acao_prefix}/{hash_arquivo}.{extensao}"
    else:
        nome_blob = f"{hash_arquivo}.{extensao}"

    logger.info(f"[E-Controle] Arquivo: {arquivo.filename}")
    logger.info(f"[E-Controle] Ação: {acao_controle}")
    logger.info(f"[E-Controle] Hash: {hash_arquivo}")
    logger.info(f"[E-Controle] Nome do Blob: {nome_blob}")

    return nome_blob, hash_arquivo


async def _montar_docs_para_reindexacao(
    *,
    arquivo,
    extensao: str,
    token: DecodedToken,
    nome_blob: str,
    acao_controle: Optional[str],
    file,
    codigo_arquivo_eletronico_catalogado: Optional[int] = None,
    numero_versao: Optional[int] = None,
    file_name_ai_search: Optional[str] = None,
    prompt_resumo: Optional[str] = None,
) -> tuple[List[dict], Optional[str]]:
    file.seek(0)

    logger.info(
        "[E-Controle] prompt_sistema enviado ao resumo? %s",
        bool(prompt_resumo),
    )

    resultado_processamento = await _processar_local_file_com_retry(
        file=file,
        nome_blob=nome_blob,
        arquivo_nome=arquivo.filename,
        extensao=extensao,
        token=token,
        prompt_resumo=prompt_resumo,
    )

    if isinstance(resultado_processamento, tuple):
        documents, resumo_documento = resultado_processamento
    else:
        documents = resultado_processamento
        resumo_documento = None

    # garante que planilha não tente criar resumo
    if _is_spreadsheet_extension(extensao):
        resumo_documento = None

    documents = documents or []
    if not documents:
        logger.warning(
            "[E-Controle] Nenhum conteúdo extraído do arquivo %s",
            arquivo.filename,
        )

    # Para XLSX: page_tokens não é calculado pelo LocalFileProcessor,
    # então divide manualmente por tamanho de caracteres antes de indexar
    if extensao.lower() == "xlsx":
        documents_expandidos = []
        for i, doc in enumerate(documents):
            documents_expandidos.extend(
                _dividir_doc_xlsx_se_necessario(doc, arquivo.filename, i)
            )
        logger.info(
            "[E-Controle] XLSX: %s abas -> %s chunks após divisão. arquivo=%s",
            len(documents),
            len(documents_expandidos),
            arquivo.filename,
        )
        documents = documents_expandidos

    docs_para_indexacao = []
    safe_blob_id = nome_blob.replace("/", "_").replace(".", "_")
    resumo_documento = (resumo_documento or "").strip()

    for i, doc in enumerate(documents):
        docs_para_indexacao.append(
            {
                "id": f"{safe_blob_id}-{i}",
                "acao_controle": str(acao_controle or ""),
                "file_name": file_name_ai_search or arquivo.filename,
                "codigo_arquivo_eletronico_catalogado": codigo_arquivo_eletronico_catalogado,
                "numero_versao": numero_versao,
                "page_content": doc.page_content,
                "conteudo": doc.page_content,
                "resumo": resumo_documento,
            }
        )

    if resumo_documento:
        docs_para_indexacao.append(
            {
                "id": f"{safe_blob_id}-RESUMO",
                "acao_controle": str(acao_controle or ""),
                "file_name": file_name_ai_search or arquivo.filename,
                "codigo_arquivo_eletronico_catalogado": codigo_arquivo_eletronico_catalogado,
                "numero_versao": numero_versao,
                "page_content": f"RESUMO RESUMO RESUMO {resumo_documento}",
                "conteudo": f"RESUMO RESUMO RESUMO {resumo_documento}",
                "resumo": resumo_documento,
            }
        )

    return docs_para_indexacao, resumo_documento


async def processa_upload_e_controle(
    token: DecodedToken,
    client_app_header: str,
    acao_controle: Optional[str] = None,
    codigo_arquivo_eletronico_catalogado: Optional[int] = None,
    codigo_doc_acervo: Optional[int] = None,
    numero_versao: Optional[int] = None,
    prompt_resumo: Optional[str] = None,
) -> dict:
    verifica_login_usuario(token)

    if not acao_controle:
        raise ServiceException("acao_controle é obrigatório para o fluxo e-controle.")

    if not codigo_arquivo_eletronico_catalogado:
        raise ServiceException(
            "codigo_arquivo_eletronico_catalogado é obrigatório para o fluxo GED do e-controle."
        )
    if not codigo_doc_acervo:
        raise ServiceException(
            "codigo_doc_acervo é obrigatório para o fluxo GED do e-controle."
        )

    logger.info(
        "[E-Controle] Processando GED %s para ação %s",
        codigo_arquivo_eletronico_catalogado,
        acao_controle,
    )
    metadados_ged: Optional[dict[str, Any]] = None
    resumo = None
    status_indexacao = 0
    msg_status_indexacao = "Erro desconhecido durante indexação."

    try:
        metadados_ged = await obter_metadados_documento_por_codigo_ged(
            codigo_arquivo_eletronico_catalogado=int(
                codigo_arquivo_eletronico_catalogado
            ),
            token=token,
        )

        try:
            stream_pdf = await obter_documento_pdf_por_codigo_ged(
                codigo_arquivo_eletronico_catalogado=codigo_arquivo_eletronico_catalogado,
                token=token,
                numero_versao=numero_versao,
            )
        except Exception as error:
            logger.exception(
                "[E-Controle] Erro ao obter documento GED %s",
                codigo_arquivo_eletronico_catalogado,
            )
            raise BusinessException(
                f"Falha ao obter o PDF no GED para o código "
                f"{codigo_arquivo_eletronico_catalogado}: {error}",
                code=status.HTTP_502_BAD_GATEWAY,
            ) from error

        extensao_real = _obter_extensao_real_ged(metadados_ged)

        ged_bytes = stream_pdf.getvalue()
        file_size_bytes = len(ged_bytes)
        file_size_mb = file_size_bytes / (1024 * 1024)

        logger.info(
            "[E-Controle] GED %s | extensao=%s | tamanho_bytes=%s | tamanho_mb=%.2f",
            codigo_arquivo_eletronico_catalogado,
            extensao_real,
            file_size_bytes,
            file_size_mb,
        )

        # Valida se extensão é suportada
        try:
            _validate_extension_supported(extensao_real)
        except ServiceException as ext_error:
            msg_status_indexacao = str(ext_error)
            logger.warning(
                "[E-Controle] Tipo de arquivo não suportado. GED %s extensão: %s",
                codigo_arquivo_eletronico_catalogado,
                extensao_real,
            )
            raise

        logger.info(
            "[E-Controle] Extensão real detectada para GED %s: %s",
            codigo_arquivo_eletronico_catalogado,
            extensao_real,
        )

        nome_base = f"ged_{codigo_arquivo_eletronico_catalogado}"
        if numero_versao is not None:
            nome_base += f"_v{numero_versao}"

        fake_filename = f"{nome_base}.{extensao_real}"

        class _GedUploadLike:
            def __init__(self, filename: str, data: bytes, content_type: str):
                self.filename = filename
                self.size = len(data)
                self.content_type = content_type

        ged_bytes = stream_pdf.getvalue()
        arquivo_ged = _GedUploadLike(
            fake_filename,
            ged_bytes,
            _obter_content_type_por_extensao(fake_filename),
        )

        file_name_ai_search = _montar_file_name_ai_search(
            metadados_ged=metadados_ged,
            fallback_nome_arquivo=arquivo_ged.filename,
        )

        azb = AzureBlob()
        econtrole_cs = EControleCS(
            INDEX_NAME_E_CONTROLE,
            CHUNK_SIZE_E_CONTROLE,
            azure_search_key=configs.AZURE_SEARCH_DOCS_KEY.get_secret_value(),
            azure_search_url=configs.AZURE_SEARCH_DOCS_URL,
            chunk_overlap=CHUNK_OVERLAP,
            usr_roles=token.siga_roles,
            login=token.login,
        )

        file = BytesIO(ged_bytes)

        nome_blob, _ = await _verifica_e_prepara_blob(
            arquivo_ged, acao_controle, extensao_real, file
        )

        item = ItemSistema(
            nome=nome_blob,
            id_pasta_pai=-1,
            tipo_midia=arquivo_ged.content_type,
            tamanho=str(arquivo_ged.size),
            usuario=token.login.lower(),
            nome_blob=nome_blob,
            status=StatusArquivoEnum.ARMAZENADO.value,
            st_arquivo=True,
            st_removido=False,
            data_criacao=(datetime.now()).strftime(env.FORMATO_DATA_HORA),
        )

        if not await econtrole_cs.verifica_existencia_indice():
            await econtrole_cs.cria_indice()

        estado = await _consultar_estado_documento_ged(
            nome_blob=nome_blob,
            azb=azb,
            econtrole_cs=econtrole_cs,
            codigo_arquivo_eletronico_catalogado=int(
                codigo_arquivo_eletronico_catalogado
            ),
            numero_versao=numero_versao,
        )

        mongo_existe = estado["mongo_existe"]
        blob_existe = estado["blob_existe"]
        item_mongo = estado["item_mongo"]

        if not blob_existe:
            file.seek(0)
            await azb.upload_blob(E_CONTROLE_CONTAINER, data=file, filename=nome_blob)
            blob_existe = True

        if not mongo_existe:
            item_mongo = await _garantir_registro_mongo(
                item=item,
                item_mongo_existente=None,
                token=token,
                client_app_header=client_app_header,
                marcar_pronto=False,
            )
            mongo_existe = True

        documento_service = EControleDocumentoService(
            index_name=INDEX_NAME_E_CONTROLE,
            usr_roles=token.siga_roles,
            login=token.login,
        )

        resumo_capturado: list[Optional[str]] = [None]

        async def _carregar_documentos_fn(
            acao_controle: str,
            codigo_ged: int,
            numero_versao: Optional[int],
        ) -> List[dict]:
            docs, resumo = await _montar_docs_para_reindexacao(
                arquivo=arquivo_ged,
                extensao=extensao_real,
                token=token,
                nome_blob=nome_blob,
                acao_controle=acao_controle,
                file=file,
                codigo_arquivo_eletronico_catalogado=codigo_ged,
                numero_versao=numero_versao,
                file_name_ai_search=file_name_ai_search,
                prompt_resumo=prompt_resumo,
            )
            resumo_capturado[0] = resumo
            return docs

        resultado_reindex = await documento_service.reindexar_documento_por_acao_e_ged(
            acao_controle=acao_controle,
            codigo_ged=int(codigo_arquivo_eletronico_catalogado),
            carregar_documentos_fn=_carregar_documentos_fn,
            numero_versao=numero_versao,
        )

        status_indexacao = 1
        msg_status_indexacao = (
            resultado_reindex.get("mensagem") or "Indexação concluída com sucesso."
        )
        resumo = resumo_capturado[0]

        item_mongo = await UploadMongo.alterar_status(
            usr=token.login.lower(),
            arquivo=item_mongo,
            status=StatusArquivoEnum.PRONTO,
        )

    except Exception as error:
        logger.exception(
            "[E-Controle] Erro durante processamento GED %s - %s",
            codigo_arquivo_eletronico_catalogado,
            str(error),
        )
        status_indexacao = 0
        # Se msg_status_indexacao já foi setada (ex: extensão não suportada), preserva
        if msg_status_indexacao == "Erro desconhecido durante indexação.":
            msg_status_indexacao = f"Erro durante indexação: {str(error)}"
        # resumo permanece None neste caso

    finally:
        # Sempre registra conclusão, independente de sucesso ou erro
        try:
            await registrar_conclusao_indexacao_ged(
                codigo_documento_acervo=int(codigo_doc_acervo),
                token=token,
                resumo=resumo or "",
                status_indexacao=status_indexacao,
                msg_status_indexacao=msg_status_indexacao,
            )
            logger.info(
                "[E-Controle] Conclusão registrada. GED: %s | Status: %s | Mensagem: %s",
                codigo_arquivo_eletronico_catalogado,
                status_indexacao,
                msg_status_indexacao,
            )
        except Exception as error:
            logger.exception(
                "[E-Controle] Erro ao registrar conclusão de indexação para GED %s",
                codigo_arquivo_eletronico_catalogado,
            )


def validar_metadados_upload_e_controle(metadados: Optional[dict] = None) -> dict:
    metadados = metadados or {}

    acao_controle_raw = metadados.get("codigoAcaoControle")
    codigo_ged_raw = metadados.get("codigoAEC")
    codigo_doc_acervo_raw = metadados.get("codigoDocumentoAcervo")
    numero_versao_raw = metadados.get("numero_versao")
    prompt_resumo_raw = metadados.get("promptResumo")

    if acao_controle_raw is None or str(acao_controle_raw).strip() == "":
        raise ServiceException(
            "Ação de controle é obrigatória para upload no e-controle."
        )

    if codigo_ged_raw is None or str(codigo_ged_raw).strip() == "":
        raise ServiceException("Código GED é obrigatório para upload no e-controle.")

    if codigo_doc_acervo_raw is None or str(codigo_doc_acervo_raw).strip() == "":
        raise ServiceException(
            "Código do documento acervo é obrigatório para upload no e-controle."
        )

    try:
        codigo_ged = int(codigo_ged_raw)
    except (TypeError, ValueError) as exc:
        raise ServiceException("Código GED inválido.") from exc

    try:
        codigo_doc_acervo = int(codigo_doc_acervo_raw)
    except (TypeError, ValueError) as exc:
        raise ServiceException("Código Documento Acervo inválido.") from exc

    numero_versao = None
    if numero_versao_raw is not None and str(numero_versao_raw).strip() != "":
        try:
            numero_versao = int(numero_versao_raw)
        except (TypeError, ValueError) as exc:
            raise ServiceException("Número de versão inválido.") from exc

    prompt_resumo = (prompt_resumo_raw or "").strip() or None

    return {
        "acao_controle": str(acao_controle_raw).strip(),
        "codigo_ged": codigo_ged,
        "codigo_doc_acervo": codigo_doc_acervo,
        "numero_versao": numero_versao,
        "prompt_resumo": prompt_resumo,
    }


class EControleQueueMessage(BaseModel):
    token: dict
    client_app_header: str
    acao_controle: str
    codigo_ged: int
    codigo_doc_acervo: int
    numero_versao: Optional[int] = None
    prompt_resumo: Optional[str] = None


async def _processar_task_e_controle_fila(task_data: dict) -> None:
    payload = EControleQueueMessage.model_validate(task_data.get("message", {}))
    token_raw = payload.token or {}
    try:
        token = DecodedToken.model_validate(_normalizar_token_payload(token_raw))
    except ValidationError:
        token = DecodedToken.model_construct(**token_raw)

    await processa_upload_e_controle(
        token=token,
        client_app_header=payload.client_app_header,
        acao_controle=payload.acao_controle,
        codigo_arquivo_eletronico_catalogado=payload.codigo_ged,
        codigo_doc_acervo=payload.codigo_doc_acervo,
        numero_versao=payload.numero_versao,
        prompt_resumo=payload.prompt_resumo,
    )


def _enfileirar_e_controle(
    *,
    token: DecodedToken,
    client_app_header: str,
    parsed: dict,
) -> str:
    fila = EControleFilaService()
    fila.register_handler(_processar_task_e_controle_fila)

    task = QueueTask[EControleQueueMessage](
        type="e_controle_indexacao",
        message=EControleQueueMessage(
            token=token.model_dump(),
            client_app_header=client_app_header or "",
            acao_controle=parsed["acao_controle"],
            codigo_ged=parsed["codigo_ged"],
            codigo_doc_acervo=parsed["codigo_doc_acervo"],
            numero_versao=parsed["numero_versao"],
            prompt_resumo=parsed["prompt_resumo"],
        ),
        status=TaskStatus.PENDING,
    )
    return fila.enqueue(task)


async def upload_files_e_controle(
    token: DecodedToken,
    client_app_header: str,
    metadados: Optional[dict] = None,
) -> Any:
    parsed = validar_metadados_upload_e_controle(metadados)

    if parsed["prompt_resumo"]:
        logger.info("[E-Controle] prompt_resumo recebido via metadata.")

    asyncio.create_task(
        processa_upload_e_controle(
            token=token,
            client_app_header=client_app_header,
            acao_controle=parsed["acao_controle"],
            codigo_arquivo_eletronico_catalogado=parsed["codigo_ged"],
            codigo_doc_acervo=parsed["codigo_doc_acervo"],
            numero_versao=parsed["numero_versao"],
            prompt_resumo=parsed["prompt_resumo"],
        )
    )

    return {
        "status": 1,
        "message": "Solicitação aceita para processamento.",
    }
