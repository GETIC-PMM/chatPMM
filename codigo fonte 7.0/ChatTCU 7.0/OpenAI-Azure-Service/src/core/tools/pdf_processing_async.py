import asyncio
import gc
import logging
import os
import re
from typing import List, Tuple

import fitz  # PyMuPDF
import psutil
from google.genai import types
from langchain_core.documents import Document
from openai import max_retries
from tqdm import tqdm

from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.util import env_utils, template_prompts

logger = logging.getLogger(__name__)


def extract_text_from_response(response_dict):
    candidates = response_dict.get("candidates")
    if not candidates or len(candidates) == 0:
        return None

    content = candidates[0].get("content")
    if not content:
        return None

    parts = content.get("parts")
    if not parts or not isinstance(parts, list) or len(parts) == 0:
        return None

    first_part = parts[0]
    if not isinstance(first_part, dict):
        return None

    text = first_part.get("text")
    if not isinstance(text, str):
        return None

    return text


async def _generate_async(client, b64Page: bytes, metadata: dict) -> Document:
    """
    Gera o conteúdo em texto a partir do PDF em base64 usando o modelo Gemini da Google.
    """

    def blocking_generate():
        document1_1 = types.Part.from_bytes(
            data=b64Page,
            mime_type="application/pdf",
        )
        textsi_1 = """Você foi encarregado de converter um documento PDF para texto em formato Markdown. Seu objetivo é representar com precisão o conteúdo, a estrutura e o layout do PDF original utilizando a sintaxe Markdown. Siga estas instruções cuidadosamente:

        Para converter o conteúdo deste PDF para o formato Markdown, siga estas etapas:

        1. Estrutura do Documento:
        - Preserve a estrutura geral do documento.
        - Use a sintaxe adequada do Markdown para títulos, subtítulos e seções.
        - Mantenha a hierarquia original do documento.

        2. Formatação de Texto:
        - Converta o texto básico para texto simples em Markdown.
        - Use a sintaxe Markdown para negrito (**texto**), itálico (*texto*) e tachado (~~texto~~), quando aplicável.
        - Preserve quaisquer caracteres ou símbolos especiais conforme aparecem no documento original.

        3. Cabeçalhos:
        - Use o número apropriado de símbolos de cerquilha (#) para representar diferentes níveis de cabeçalho.
        - Exemplo: # para H1, ## para H2, ### para H3 e assim por diante.

        4. Parágrafos:
        - Separe os parágrafos com uma linha em branco.
        - Preserve qualquer indentação ou formatação especial dentro dos parágrafos.

        5. Listas:
        - Use - para listas não ordenadas e 1. 2. 3. para listas ordenadas.
        - Mantenha a indentação original para listas aninhadas.

        6. Tabelas:
        - Converta as tabelas para o formato de tabela Markdown.
        - Use | para separar colunas e - para criar a linha de cabeçalho.
        - Alinhe colunas usando : na linha de cabeçalho (exemplo: |:---:| para alinhamento centralizado).

        7. Links:
        - Converta os hiperlinks para o formato Markdown: [texto do link](URL)

        8. Imagens:
        - Para cada imagem ou gráfico presente no documento, insira um marcador no formato:
          [Descrição da Imagem]
        - Substitua "Descrição da Imagem" por uma descrição completa e detalhada da imagem.
        - A descrição deve ser feita como se estivesse explicando a imagem para uma pessoa cega, destacando:
          - Elementos visuais relevantes (cores, formas, disposição, contexto).
          - Relação da imagem com o conteúdo textual ao redor (se houver).
        - Se a imagem contiver texto (ex: frases, trechos de documentos, placas, gráficos com rótulos, quadros com texto), transcreva esse texto integralmente na descrição.
          - Certifique-se de não omitir nenhuma palavra ou trecho.
          - Inclua a transcrição como parte da descrição, indicando claramente que o texto foi extraído da imagem.
        - Exemplo de descrição esperada:
          [Imagem de um cartaz com fundo azul. Ao centro, em letras brancas, lê-se: "Atenção: Entrada proibida sem autorização". Há um ícone de alerta amarelo no canto superior esquerdo.]

        9. Notas de Rodapé:
        - Use a sintaxe de nota de rodapé do Markdown: [^1] para a referência e [^1]: Texto da nota para o conteúdo da nota.
        - Coloque todas as notas de rodapé no final do documento.

        10. Blocos de Código:
        - Use três crases (```) para delimitar blocos de código.
        - Especifique a linguagem após as crases de abertura, se aplicável.

        11. Citações (Blockquotes):
        - Use > para indicar citações.
        - Para citações aninhadas, use múltiplos símbolos >.

        12. Regras Horizontais:
        - Use três ou mais hífens (---) em uma linha sozinha para criar uma regra horizontal.

        13. Elementos Especiais:
        - Se houver quaisquer elementos especiais no PDF (ex.: equações matemáticas, diagramas), descreva-os em texto simples dentro de colchetes.

        14. Preservar Layout:
        - Mantenha o layout original tanto quanto possível, incluindo quebras de linha e espaçamento.
        - Use linhas em branco e a sintaxe adequada do Markdown para recriar a estrutura visual do documento.

        Depois de converter todo o conteúdo do PDF para o formato Markdown, certifique-se de que todos os elementos do documento original estejam representados com precisão na versão Markdown."""

        model = env_utils.retornar_modelo_padrao(
            env_utils.ETipoModelo.EXTRATOR_DOCUMENTOS
        )
        contents = [
            types.Content(
                role="user",
                parts=[document1_1, types.Part.from_text(text="convert this file")],
            ),
        ]
        generate_content_config = types.GenerateContentConfig(
            temperature=0,
            top_p=0.95,
            max_output_tokens=8192,
            system_instruction=[types.Part.from_text(text=textsi_1)],
        )

        attempt = 0
        while attempt < max_retries:
            attempt += 1
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=contents,
                    config=generate_content_config,
                )
                Bcolors.print_bold_red("RESPONSE RECEIVED!!-->>>>>>>>:\n")
                response_dict = response.model_dump()

                text_json_str = extract_text_from_response(response_dict)

                if not isinstance(text_json_str, str):
                    print(f"Campo 'text' inválido ou None: {text_json_str}")
                    if attempt < max_retries:
                        print(f"Tentando novamente: tentativa {attempt + 1}")
                        continue
                    else:
                        return Document(page_content="", metadata=metadata)

                return Document(page_content=text_json_str, metadata=metadata)
            except Exception as e:
                print(f"Erro na tentativa {attempt} de _generate: {e}")
                import traceback

                traceback.print_exc()
                if attempt >= max_retries:
                    return Document(page_content="", metadata=metadata)
                else:
                    print(f"Tentando novamente: tentativa {attempt + 1}")

        # Se esgotar tentativas, retorna vazio
        return Document(page_content="", metadata=metadata)

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, blocking_generate)


async def _generate_async_text_from_pdf_image_context(
    client, b64_page: bytes, metadata: dict, prompt: str = None
) -> Document:
    """
    Gera o conteúdo em texto a partir do PDF em base64 usando o modelo Gemini da Google.
    """

    def blocking_generate(novo_prompt=prompt):
        document1_1 = types.Part.from_bytes(
            data=b64_page,
            mime_type="application/pdf",
        )

        image_prompt_analysis = template_prompts.PROMPT_ANALISE_PDF

        if novo_prompt is not None:
            image_prompt_analysis = novo_prompt
            Bcolors.print_bold_green(
                "Usando novo prompt personalizado para análise de imagens"
            )

        model = env_utils.retornar_modelo_padrao(
            env_utils.ETipoModelo.EXTRATOR_DOCUMENTOS
        )
        contents = [
            types.Content(
                role="user",
                parts=[document1_1, types.Part.from_text(text="convert this file")],
            ),
        ]
        generate_content_config = types.GenerateContentConfig(
            temperature=0,
            top_p=0.95,
            max_output_tokens=8192,
            system_instruction=[types.Part.from_text(text=image_prompt_analysis)],
        )

        attempt = 0
        while attempt < max_retries:
            attempt += 1
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=contents,
                    config=generate_content_config,
                )
                Bcolors.print_bold_red("RESPONSE RECEIVED!!-->>>>>>>>:\n")
                response_dict = response.model_dump()

                text_json_str = extract_text_from_response(response_dict)

                if not isinstance(text_json_str, str):
                    print(f"Campo 'text' inválido ou None: {text_json_str}")
                    if attempt < max_retries:
                        print(f"Tentando novamente: tentativa {attempt + 1}")
                        continue
                    else:
                        return Document(page_content="", metadata=metadata)

                return Document(page_content=text_json_str, metadata=metadata)
            except Exception as e:
                print(f"Erro na tentativa {attempt} de _generate: {e}")
                import traceback

                traceback.print_exc()
                if attempt >= max_retries:
                    return Document(page_content="", metadata=metadata)
                else:
                    print(f"Tentando novamente: tentativa {attempt + 1}")

        # Se esgotar tentativas, retorna vazio
        return Document(page_content="", metadata=metadata)

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, blocking_generate)


def log_memory_usage(tag=""):
    process = psutil.Process(os.getpid())
    mem_info = process.memory_info()
    logger.info(f"[MEMORY] {tag} Uso de memória RSS: {mem_info.rss / (1024**2):.2f} MB")


# LIMPEZA MEMORIA
def extract_page_pymupdf(pdf_path: str, page_number: int) -> bytes:
    doc = None
    new_doc = None
    try:
        doc = fitz.open(pdf_path)
        if page_number < 0 or page_number >= doc.page_count:
            print(
                f"Page {page_number} is out of range. This PDF has {doc.page_count} pages."
            )
            return None

        new_doc = fitz.open()
        new_doc.insert_pdf(doc, from_page=page_number, to_page=page_number)
        pdf_bytes = new_doc.tobytes()
        # copia para liberar referência ao documento
        pdf_bytes = bytes(pdf_bytes)
        return pdf_bytes
    except Exception as e:
        logging.error(f"Erro ao extrair página {page_number} do PDF {pdf_path}: {e}")
        return None
    finally:
        if new_doc:
            new_doc.close()
        if doc:
            doc.close()
        gc.collect()


async def extract_page_pymupdf_async(pdf_path: str, page_number: int) -> bytes:
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, extract_page_pymupdf, pdf_path, page_number)


async def process_page_async(
    args: Tuple[int, str, dict], client
) -> Tuple[int, Document]:
    page_number, pdf_path, metadata = args
    page_metadata = metadata.copy()
    page_metadata["page"] = page_number + 1

    b64_page = await extract_page_pymupdf_async(pdf_path, page_number)
    if b64_page is not None:
        print(f"[LOG] Tamanho da página {page_number}: {len(b64_page)} bytes")
    else:
        print(f"[LOG] Página {page_number} inválida ou vazia")

    document_page = await _generate_async(client, b64_page, page_metadata)

    # LIMPEZA MEMORIA
    del b64_page
    gc.collect()

    log_memory_usage(f"Após processar página {page_number}")

    return page_number, document_page


# LIMPEZA MEMORIA
async def process_all_pages_parallel_async(
    client, pdf_path: str, batch_size: int = 3
) -> List[Document]:
    doc = fitz.open(pdf_path)
    total_pages = doc.page_count
    metadata = {
        "total_pages": total_pages,
        "title": doc.metadata.get("title", ""),
        "author": doc.metadata.get("author", ""),
        "creation_date": doc.metadata.get("creationDate", ""),
    }
    doc.close()

    documents = [None] * total_pages
    semaphore = asyncio.Semaphore(batch_size)

    async def sem_task(args):
        async with semaphore:
            return await process_page_async(args, client)

    documents_results = []
    with tqdm(total=total_pages, desc="Processing pages") as pbar:
        # Processa páginas em lotes sequenciais para liberar memória
        for start in range(0, total_pages, batch_size):
            batch_tasks = [
                sem_task((i, pdf_path, metadata))
                for i in range(start, min(start + batch_size, total_pages))
            ]
            batch_results = await asyncio.gather(*batch_tasks)
            for result in batch_results:
                documents_results.append(result)
                pbar.update(1)

            # Força liberar referências do batch anterior
            gc.collect()

    documents_results.sort(key=lambda x: x[0])
    for page_number, document in documents_results:
        documents[page_number] = document

    return documents


def documents_to_text(documents: List[Document]) -> str:
    texts = []
    for doc in documents:
        if hasattr(doc, "page_content"):
            texts.append(doc.page_content)
        else:
            texts.append(str(doc))
    documents = None
    gc.collect()
    return "\n\n".join(texts)


def clean_text(text: bytes | str) -> str:
    """
    Limpa e normaliza o texto fornecido, removendo padrões indesejados e ajustando o formato.

    Args:
        text (bytes | str): O texto a ser limpo. Pode ser uma ‘string’ ou bytes.

    Returns:
        str: O texto limpo e normalizado.

    Etapas de limpeza:
    - Decodifica o texto se for do tipo bytes.
    - Remove espaços excessivos (4 ou mais consecutivos).
    - Substitui padrões repetitivos de caracteres como -, _, ., *, etc., por um único espaço.
    - Remove quebras de linha excessivas (2 ou mais consecutivas).
    - Remove espaços extras no início e fim de cada linha.
    - Substitui múltiplos espaços consecutivos por um único espaço.
    """
    if isinstance(text, bytes):
        # Decodifica bytes para ‘string’ usando UTF-8, ignorando erros de decodificação.
        text = text.decode("utf-8", errors="ignore")

    # Remove espaços consecutivos de 4 ou mais.
    text = re.sub(r"\s{4,}", " ", text)
    # Substitui padrões repetitivos de caracteres (-, _, ., *) por um espaço.
    text = re.sub(r"([-_=.\*]{4,})", " ", text)
    text = re.sub(r"\.{4,}", " ", text)
    text = re.sub(r"_{4,}", " ", text)
    text = re.sub(r"-{4,}", " ", text)
    # Remove quebras de linha consecutivas (2 ou mais).
    text = re.sub(r"\n{2,}", "\n", text)
    # Remove espaços extras no início e fim de cada linha.
    text = "\n".join(line.strip() for line in text.splitlines())
    # Substitui múltiplos espaços consecutivos por um único espaço.
    text = re.sub(r" {2,}", " ", text)
    return text


def clean_text2(text):
    """
    Limpa e normaliza o texto, preservando a estrutura essencial do Markdown.
    """
    if isinstance(text, bytes):
        text = text.decode("utf-8", errors="replace")

    text = re.sub(r"\n{3,}", "\n\n", text)

    text = "\n".join(line.rstrip() for line in text.splitlines())

    text = re.sub(r"(?<!^)[ ]{2,}", " ", text, flags=re.MULTILINE)

    text = re.sub(r"(.)\1{10,}", r"\1", text)

    return text.strip()
