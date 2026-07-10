import asyncio
import datetime
import gc
import io
import json
import logging
import re
import tempfile
from io import BytesIO
from typing import Any, Dict, List, Union

import aiohttp
import fitz
import requests
from langchain_community.document_loaders import WebBaseLoader
from langchain_core.messages.ai import AIMessage
from langchain_core.messages.human import HumanMessage

from src.core.tools.pdf_processing_async import log_memory_usage
from src.util.docx_to_pdf_converter import DocxToPdfConverter

logger = logging.getLogger(__name__)


def build_base_prompt_from_obj(
    base_prompt_raw: Union[Dict[str, Any], List[Any], str],
) -> str:
    prompt_lines: List[str] = []

    if isinstance(base_prompt_raw, str):
        return base_prompt_raw.strip()

    if isinstance(base_prompt_raw, list):
        for entry in base_prompt_raw:
            if isinstance(entry, dict):
                for section, texts in entry.items():
                    prompt_lines.append(f"{section}:")
                    if isinstance(texts, list):
                        raw_text = " ".join(
                            (
                                json.dumps(t, ensure_ascii=False)
                                if isinstance(t, dict)
                                else str(t)
                            )
                            for t in texts
                        )
                    else:
                        raw_text = (
                            json.dumps(texts, ensure_ascii=False)
                            if isinstance(texts, dict)
                            else str(texts)
                        )
                    clean_text_str = re.sub(r"\s+", " ", raw_text).strip()
                    prompt_lines.append(clean_text_str)
                    prompt_lines.append("")
            else:
                prompt_lines.append(str(entry).strip())
                prompt_lines.append("")
    elif isinstance(base_prompt_raw, dict):
        for section, texts in base_prompt_raw.items():
            prompt_lines.append(f"{section}:")
            if isinstance(texts, list):
                raw_text = " ".join(
                    json.dumps(t, ensure_ascii=False) if isinstance(t, dict) else str(t)
                    for t in texts
                )
            else:
                raw_text = (
                    json.dumps(texts, ensure_ascii=False)
                    if isinstance(texts, dict)
                    else str(texts)
                )
            clean_text_str = re.sub(r"\s+", " ", raw_text).strip()
            prompt_lines.append(clean_text_str)
            prompt_lines.append("")
    else:
        return str(base_prompt_raw).strip()

    return "\n".join(prompt_lines).strip()


def processar_compomentes_do_estado(
    axis_set,
    componente_filter,
    item_filter,
    state,
):
    componente_list: List[str] = []
    item_list: List[str] = []

    components_real = state.components_data.get("componentes", {})
    for componente, componente_dict in components_real.items():
        # Filtra componentes conforme filtro (se houver)
        componente_normalizado = componente.strip().upper()
        if componente_filter and componente_normalizado not in componente_filter:
            continue

        axis = componente_normalizado[0] if componente_normalizado else None
        if axis:
            axis_set.add(axis)

        componente_list.append(componente_normalizado)

        items = componente_dict.get("items", [])
        item_codes = [item.get("item_code") for item in items if "item_code" in item]

        if item_filter:
            item_codes = [code for code in item_codes if code.upper() in item_filter]

        item_list.extend(item_codes)

    return componente_list, item_list


def filtar_lista_pelo_eixo(state):
    """
    Filtra os componentes e itens de um estado com base nos dados do arquivo CSV principal.

    Args:
        state: Objeto que contém os dados do estado, incluindo o arquivo CSV principal
               (`state.main_csv_file`), que deve ser uma lista de dicionários.

    Returns:
        tuple: Uma tupla contendo:
            - componente_filter (set): Conjunto de componentes filtrados.
            - item_filter (set): Conjunto de códigos de itens filtrados.
    """
    # Conjunto para armazenar os componentes filtrados.
    componente_filter = set()
    # Conjunto para armazenar os códigos de itens filtrados.
    item_filter = set()
    # Conjunto para armazenar os eixos extraídos dos componentes.
    axis_filter = set()

    # Verifica se o arquivo CSV principal existe e é uma lista.
    if state.main_csv_file and isinstance(state.main_csv_file, list):
        for row in state.main_csv_file:
            # Obtém os valores de "componente" e "item" da linha atual.
            componente_val = row.get("componente")
            item_val = row.get("item")

            if componente_val:
                # Normaliza o valor do componente (maiúsculas e sem espaços extras).
                componente_val = str(componente_val).upper().strip()
                # Adiciona ao conjunto de componentes.
                componente_filter.add(componente_val)
                # Extrai o eixo do componente (primeira letra) e adiciona ao conjunto.
                axis_filter.add(componente_val[0])

            if componente_val and item_val:
                # Cria o código do item combinando o componente e o item normalizados.
                item_code = f"{componente_val}{str(item_val).upper().strip()}"
                # Adiciona ao conjunto de itens.
                item_filter.add(item_code)

    return componente_filter, item_filter


def print_token_usage(response):
    usage = getattr(response, "usage_metadata", None)
    if usage is None:
        logger.debug("Informações de uso de tokens não disponíveis no response.")
        return

    prompt_tokens = getattr(usage, "prompt_token_count", None)
    candidates_tokens = getattr(usage, "candidates_token_count", None)
    total_tokens = getattr(usage, "total_token_count", None)

    prompt_tokens_details = getattr(usage, "prompt_tokens_details", None)
    candidates_tokens_details = getattr(usage, "candidates_tokens_details", None)

    print("=== Informações de tokens ===")
    print(f"Tokens no prompt: {prompt_tokens}")
    print(f"Tokens na resposta (candidatos): {candidates_tokens}")
    print(f"Tokens totais usados: {total_tokens}")

    if prompt_tokens_details:
        print("Detalhes tokens no prompt por modalidade:")
        for detail in prompt_tokens_details:
            print(f" - {detail.modality.name}: {detail.token_count}")

    if candidates_tokens_details:
        print("Detalhes tokens na resposta por modalidade:")
        for detail in candidates_tokens_details:
            print(f" - {detail.modality.name}: {detail.token_count}")

    print("===========================\n")


async def fetch_docling(source: str) -> str:
    log_memory_usage("*************Fetch_Docling****************")

    def blocking_load_gen():
        try:
            loader = WebBaseLoader(web_path=source)
            docs = loader.load()
            for doc in docs:
                yield doc.page_content
        except Exception as e:
            logger.error(f"Erro carregando documento da URL {source}: {e}")
            yield ""

    loop = asyncio.get_running_loop()

    # Acumulando incrementalmente para evitar criar grandes listas na memória
    chunks = []
    for text_chunk in await loop.run_in_executor(
        None, lambda: list(blocking_load_gen())
    ):
        chunks.append(text_chunk)

    markdown_text = "\n\n".join(chunks)

    # Limpeza auxiliar
    del chunks
    gc.collect()

    return markdown_text


async def download_pdf_to_tempfile(url: str) -> str:
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            content_type = resp.headers.get("Content-Type", "").lower()
            if "application/pdf" not in content_type:
                raise ValueError(
                    f"URL não aponta para um PDF, content-type: {content_type}"
                )
            data = await resp.read()
            temp_pdf = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
            temp_pdf.write(data)
            temp_pdf.flush()
            temp_pdf.close()
            return temp_pdf.name


async def download_pdf_as_bytes(url: str) -> bytes:
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            content_type = resp.headers.get("Content-Type", "").lower()
            if "application/pdf" not in content_type:
                raise ValueError(
                    f"URL não aponta para um PDF, content-type: {content_type}"
                )
            return await resp.read()


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        texts = []
        for page in doc:
            texts.append(page.get_text("text"))
        return "\n".join(texts)
    finally:
        doc.close()


async def fetch_pymupdf(url: str) -> str:
    log_memory_usage("%%%%%%%%%%%FETCH PYMUPDF%%%%%%%%%%%%%%")

    if not url.lower().endswith(".pdf"):
        log_memory_usage("%%%%%%%%%%%FETCH HTML%%%%%%%%%%%%%%")
        return await fetch_docling(url)

    resposta = requests.get(url, stream=True)
    resposta.raise_for_status()

    # Em vez de carregar todo conteúdo no .content, vamos usar stream para ir lendo em blocos em memória menor
    pdf_bytes = bytearray()
    # 64 KB por bloco
    for chunk in resposta.iter_content(chunk_size=65536):
        if chunk:
            pdf_bytes.extend(chunk)
    # Converte para bytes imutáveis
    pdf_bytes = bytes(pdf_bytes)

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")

    try:
        texto_paginas = []
        for pagina in doc:
            texto_paginas.append(pagina.get_text())
        # concatena via join para string eficiente
        texto_completo = "".join(texto_paginas)
    finally:
        doc.close()
        del doc
        del pdf_bytes
        texto_paginas.clear()
        gc.collect()

    return texto_completo


def normalize_messages(messages: list) -> list:
    normalized = []
    for idx, msg in enumerate(messages):
        content = str(getattr(msg, "content", ""))
        if idx % 2 == 0:
            # Índices pares: mensagem do usuário
            normalized.append(HumanMessage(content=content))
        else:
            # Índices ímpares: mensagem da AI
            normalized.append(AIMessage(content=content))
    return normalized


async def update_consolidated_risk_assessment(state, risk_json_str):
    start_marker = "### RISK ASSESSMENT JSON START ###"
    end_marker = "### RISK ASSESSMENT JSON END ###"

    try:
        start_idx = risk_json_str.find(start_marker)
        end_idx = risk_json_str.find(end_marker)

        if start_idx == -1 or end_idx == -1 or end_idx <= start_idx:
            raise ValueError(
                "Marcadores do Risk assessment JSON não encontrados na resposta"
            )

        risk_json_text = risk_json_str[start_idx + len(start_marker) : end_idx].strip()

        clean_json_text = risk_json_text.strip()

        while clean_json_text.startswith("{{") and clean_json_text.endswith("}}"):
            clean_json_text = clean_json_text[1:-1].strip()
        if not (clean_json_text.startswith("{") and clean_json_text.endswith("}")):
            clean_json_text = "{" + clean_json_text + "}"
        risk_data = json.loads(clean_json_text)

        # Verifica se todos os campos obrigatórios estão presentes
        required_fields = [
            "item",
            "sector",
            "subsector",
            "risk_classification",
            "risk_rationale",
            "unprocessed_evidences_by_code",
        ]
        missing_fields = [f for f in required_fields if f not in risk_data]
        if missing_fields:
            raise ValueError(
                f"Campos obrigatórios faltando no JSON: {', '.join(missing_fields)}"
            )

        if state.current_item and len(state.current_item) >= 1:
            component = state.current_item[:-1]
            item = state.current_item[-1]
            component_key = (
                component
                if isinstance(component, str)
                else "".join(map(str, component))
            )
        else:
            component_key = state.current_item[:-1]
            item = state.current_item[-1] if state.current_item else ""

        country_key = getattr(state, "current_country", "")

        record = {
            "item": item or risk_data.get("item", ""),
            "sector": risk_data.get("sector", ""),
            "subsector": risk_data.get("subsector", ""),
            "analysis_timestamp": datetime.datetime.now(
                datetime.timezone.utc
            ).isoformat(),
            "processing_status": "Concluído",
            "risk_classification": risk_data.get("risk_classification", ""),
            "risk_rationale": risk_data.get("risk_rationale", ""),
            "unprocessed_evidences_by_code": risk_data.get(
                "unprocessed_evidences_by_code", ""
            ),
            "error_details": None,
        }

    except (ValueError, json.JSONDecodeError) as e:
        logger.error(f"Erro ao processar risk assessment JSON: {e}")

        if state.current_item and len(state.current_item) >= 1:
            component = state.current_item[:-1]
            item = state.current_item[-1]
            component_key = (
                component
                if isinstance(component, str)
                else "".join(map(str, component))
            )
        else:
            component_key = state.current_item[:-1]
            item = state.current_item[-1] if state.current_item else ""

        country_key = getattr(state, "current_country", "")

        record = {
            "item": item,
            "sector": "",
            "subsector": "",
            "analysis_timestamp": datetime.datetime.now(
                datetime.timezone.utc
            ).isoformat(),
            "processing_status": "Erro",
            "risk_classification": "",
            "risk_rationale": "",
            "unprocessed_evidences_by_code": [],
            "error_details": f"Erro no conteúdo do assessment: {str(e)}",
        }

    # Inicializa estrutura se necessário
    if not hasattr(state, "risk_assessment_data") or not isinstance(
        state.risk_assessment_data, dict
    ):
        state.risk_assessment_data = {}

    if country_key not in state.risk_assessment_data:
        state.risk_assessment_data[country_key] = {}

    if component_key not in state.risk_assessment_data[country_key]:
        state.risk_assessment_data[country_key][component_key] = []

    records_list = state.risk_assessment_data[country_key][component_key]

    replaced = False
    for idx, existing_record in enumerate(records_list):
        if (
            existing_record.get("item") == record.get("item")
            and existing_record.get("sector") == record.get("sector")
            and existing_record.get("subsector") == record.get("subsector")
        ):
            records_list[idx] = record
            replaced = True
            break

    if not replaced:
        records_list.append(record)

    return {
        **state.model_dump(),
        "risk_assessment_data": state.risk_assessment_data,
        "error": None,
    }


def serialize_msg(msg):
    if hasattr(msg, "model_dump"):
        dumped = msg.model_dump()
        if isinstance(dumped.get("field_que_espera_str"), list):
            dumped["field_que_espera_str"] = json.dumps(dumped["field_que_espera_str"])
        return dumped
    else:
        return msg


def extract_text_from_pdf_byte_io(pdf_bytesio: io.BytesIO) -> io.BytesIO:
    """
    Extrai o texto de um arquivo PDF e retorna o conteúdo como um fluxo de bytes.

    A função lê o conteúdo de um arquivo PDF fornecido como um fluxo de bytes,
    extrai o texto de cada página e escreve o texto extraído em um novo fluxo
    de bytes. Cada página é separada por um caractere de form feed (\f).

    Args:
        pdf_bytesio (io.BytesIO): O arquivo PDF de entrada em formato de fluxo de bytes.

    Returns:
        io.BytesIO: Um fluxo de bytes contendo o texto extraído do PDF.
    """
    pdf_bytesio.seek(0)
    doc = fitz.open(stream=pdf_bytesio.read(), filetype="pdf")
    text_output = io.BytesIO()
    for page in doc:
        text_output.write(page.get_text().encode("utf-8"))
        # form feed \f
        text_output.write(bytes((12,)))
    text_output.seek(0)
    return text_output


def extract_text_from_pdf_as_new_pdf(pdf_bytesio: io.BytesIO) -> io.BytesIO:
    """
    Extrai o texto de um arquivo PDF e cria um novo PDF com o texto extraído.

    A função lê o conteúdo de um arquivo PDF fornecido como um fluxo de bytes,
    extrai o texto de cada página e cria um novo PDF com o texto extraído. O texto
    é inserido linha por linha em cada página do novo PDF. Caso o texto ultrapasse
    o limite vertical da página, uma nova página é criada automaticamente.

    Args:
        pdf_bytesio (io.BytesIO): O arquivo PDF de entrada em formato de fluxo de bytes.

    Returns:
        io.BytesIO: O novo arquivo PDF gerado com o texto extraído, em formato de fluxo de bytes.
    """
    log_memory_usage("Convertendo DOCX ")
    pdf_bytesio.seek(0)
    output_bytes = io.BytesIO()
    original_doc = fitz.open(stream=pdf_bytesio.read(), filetype="pdf")
    novo_pdf = fitz.open()
    try:
        for page in original_doc:
            texto = page.get_text()
            nova_pagina = novo_pdf.new_page()
            # posição vertical inicial
            y = 72
            for linha in texto.splitlines():
                linha = linha.strip()
                if not linha:
                    continue
                nova_pagina.insert_text((72, y), linha, fontsize=8)
                y += 15
                if y > 800:
                    nova_pagina = novo_pdf.new_page()
                    y = 72

        novo_pdf.save(output_bytes)
    finally:
        novo_pdf.close()
        original_doc.close()
        gc.collect()
        log_memory_usage("Após converter DOCX para PDF")

    output_bytes.seek(0)
    del pdf_bytesio
    gc.collect()
    return output_bytes


def converter_txt_as_pdf(txt_bytesio: io.BytesIO) -> io.BytesIO:
    """
    Converte um arquivo de texto (TXT) em um arquivo PDF.

    A função lê o conteúdo de um arquivo TXT fornecido como um fluxo de bytes,
    cria um novo PDF e insere o texto linha por linha. Caso o texto ultrapasse
    o limite vertical da página, uma nova página é criada automaticamente.

    Args:
        txt_bytesio (io.BytesIO): O arquivo de texto de entrada em formato de fluxo de bytes.

    Returns:
        io.BytesIO: O arquivo PDF gerado em formato de fluxo de bytes.
    """
    log_memory_usage("Convertendo TXT em PDF")
    txt_bytesio.seek(0)
    texto = txt_bytesio.read().decode("utf-8")
    novo_pdf = fitz.open()

    try:
        pagina = novo_pdf.new_page()
        # posição vertical inicial
        y = 72
        for linha in texto.splitlines():
            linha = linha.strip()
            if not linha:
                continue
            pagina.insert_text((72, y), linha, fontsize=8)
            y += 15
            if y > 800:
                pagina = novo_pdf.new_page()
                y = 72

        output_bytes = io.BytesIO()
        novo_pdf.save(output_bytes)
        output_bytes.seek(0)
        return output_bytes
    finally:
        novo_pdf.close()
        gc.collect()
        log_memory_usage("Após converter TXT em PDF")


def converter_para_pdf(file: io.BytesIO, file_type: str) -> tuple[BytesIO, str]:
    """
    Converte um arquivo para o formato PDF com base no tipo de arquivo fornecido.

    A função suporta arquivos nos formatos PDF, DOCX e TXT. Caso o arquivo já esteja
    no formato PDF, ele é retornado sem alterações. Para arquivos DOCX e TXT, são
    realizadas conversões apropriadas para o formato PDF. Se o tipo de arquivo não
    for suportado, uma exceção é levantada.

    Args:
        file (io.BytesIO): O arquivo de entrada em formato de fluxo de bytes.
        file_type (str): O tipo do arquivo de entrada (ex.: "pdf", "docx", "txt").

    Returns:
        tuple[BytesIO, str]: Uma tupla contendo o arquivo convertido em formato PDF
        como fluxo de bytes e uma string indicando o tipo de arquivo ("pdf").

    Raises:
        ValueError: Se o tipo de arquivo fornecido não for suportado.
    """
    log_memory_usage("Convertendo arquivo para PDF")

    if file_type.lower() == "pdf":
        return file, "pdf"
    if file_type.lower() == "docx":
        return DocxToPdfConverter().converter_bytesio(file), "pdf"
    if file_type.lower() == "txt":
        return converter_txt_as_pdf(file), "pdf"

    raise ValueError(f"Tipo de arquivo não suportado: {file_type}")
