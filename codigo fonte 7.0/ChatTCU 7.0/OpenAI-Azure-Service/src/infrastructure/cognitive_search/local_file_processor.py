import asyncio
import io
import logging
import os
import time
from abc import ABC

# from datetime import datetime
from tempfile import NamedTemporaryFile, _TemporaryFileWrapper
from typing import List, Literal

import fitz  # PyMuPDF
import pandas as pd
from google import genai
from langchain.docstore.document import Document
from langchain_community.document_loaders import CSVLoader
from PIL import Image

from src.conf.env import get_configs
from src.core.llm.model_factory import ModelFactory
from src.core.tools.pdf_processing_async import (
    _generate_async_text_from_pdf_image_context,
    clean_text2,
)
from src.domain.llm.tools.sumarizador_documento_upload import SumarizadorDocumentoUpload

# from src.domain.mensagem import Mensagem
# from src.domain.papel_enum import PapelEnum
from src.domain.schemas import GabiResponse  # ChatGptInput,
from src.infrastructure.env import (
    CONTAINER_NAME_IMG_PDF_PROCESSADOS,
    MODELO_PADRAO,
    MODELOS,
    VERBOSE,
    get_modelo_padrao,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.util.async_retry_utils import asyncio_com_retry
from src.util.decorators_utils import monitorar_tempo_e_memoria
from src.util.docx_to_pdf_converter import DocxToPdfConverter
from src.util.pdf_extrator_pagina.extrator_bloco_imagem import ExtratorBlocoImagem
from src.util.pdf_extrator_pagina.extrator_conteudo_pagina_pdf import (
    ExtratorConteudoPaginaPDF,
)
from src.util.pdf_extrator_pagina.store_cached_imagem import StoreCachedImagem
from src.util.upload_util import estimar_tokens, write_data_in_temporary_file

configs = get_configs()
logger = logging.getLogger(__name__)


class LocalFileProcessor(ABC):
    @staticmethod
    async def __load_document_from_pdf_bytes(
        temp_file: _TemporaryFileWrapper, filename: str
    ):
        inicio = time.time()
        logger.info("Realiza o load do arquivo PDF através dos bytes")

        temp_file.seek(0)

        pages = []
        with fitz.open(filename=temp_file.name, filetype="pdf") as pdf:
            for i in range(len(pdf)):
                page = pdf.load_page(i)
                text = page.get_text()

                if text.strip():
                    Bcolors.print_bold_pink("Texto encontrado!")
                else:
                    Bcolors.print_bold_red("Nenhum texto encontrado nesta página!")

                # image_list = page.get_images(full=True)
                image_list = ExtratorBlocoImagem.extrair_imagens_da_pagina(
                    pdf=pdf, pagina=page
                )

                if image_list:
                    Bcolors.print_bold_pink(
                        f"Imagens encontradas nesta página: {len(image_list)}"
                    )
                else:
                    Bcolors.print_bold_red("Nenhuma imagem encontrada nesta página!")

                pages.append(
                    Document(
                        page_content=text,
                        metadata={"source": filename, "page": i + 1},
                    )
                )

        fim = time.time()

        logger.info(
            f"Tempo total gasto carregando as páginas do documento para indexação: {(fim - inicio)}"
        )
        logger.info(f"{len(pages)} páginas")

        return pages

    @staticmethod
    @monitorar_tempo_e_memoria
    async def __load_document_from_pdf_bytes_v2(
        temp_file: _TemporaryFileWrapper,
        filename: str,
        max_concurrent_requests: int = 3,
        prompt: str = None,
    ):
        inicio = time.time()
        logger.info(
            "PDF processor v2 - Realiza o load do arquivo PDF através dos bytes"
        )
        logger.info(
            "PDF processor v2 - Processamento concorrente com inferência de imagens via análise)"
        )
        logger.info(
            "PDF processor v2 - Processando arquivo: "
            + filename
            + " com "
            + str(max_concurrent_requests)
            + " concorrentes"
        )

        temp_file.seek(0)

        semaphore = asyncio.Semaphore(max_concurrent_requests)
        pdf_lock = asyncio.Lock()

        client = genai.Client(
            vertexai=True,
            project="gcp-tcu-chattcu-sandbox",
            location="us-central1",
        )

        async def process_page(i, pdf):
            async with semaphore:
                # TODO (refatorar no futuro) ver outras soluções para concorrência
                # serializa o acesso ao pdf (load_page(i))
                # https://neopythonic.blogspot.com/2022/10/reasoning-about-asynciosemaphore.html
                # https://share.google/aimode/TTSTpXgisua6D3h4V
                async with pdf_lock:
                    page = pdf.load_page(i)
                    text = page.get_text()
                    # image_list = page.get_images(full=True)
                    image_list = ExtratorBlocoImagem.extrair_imagens_da_pagina(
                        pdf=pdf, pagina=page
                    )
                    tem_imagens = bool(image_list)
                    num_imagens = len(image_list) if tem_imagens else 0
                    del image_list
                    if tem_imagens:
                        with fitz.open() as doc_temp:
                            doc_temp.insert_pdf(pdf, from_page=i, to_page=i)
                            pdf_bytes = doc_temp.write()

                if text.strip():
                    Bcolors.print_bold_pink("Texto encontrado!")
                else:
                    Bcolors.print_bold_red("Nenhum texto encontrado nesta página!")

                if tem_imagens:
                    Bcolors.print_bold_pink(
                        f"Imagens encontradas {num_imagens} nesta página: {i + 1}"
                    )

                    metadata = {
                        "source": filename,
                        "page": i + 1,
                        "num_images": num_imagens,
                    }

                    document_from_pdf_page = (
                        await _generate_async_text_from_pdf_image_context(
                            client, pdf_bytes, metadata, prompt
                        )
                    )
                    del pdf_bytes
                    cleaned_text = clean_text2(document_from_pdf_page.page_content)
                    text += (
                        f"\n\n[Texto extraído da página {i + 1} via análise visual]:\n"
                    )
                    text += cleaned_text
                else:
                    Bcolors.print_bold_red("Nenhuma imagem encontrada nesta página!")
                    text = text
                page_tokens = estimar_tokens(text)
                Bcolors.print_bold_green(f"Página {page.number}, tokens {page_tokens}")
                return Document(
                    page_content=text,
                    metadata={
                        "source": filename,
                        "page": i + 1,
                        "page_tokens": page_tokens,
                    },
                )

        try:
            with fitz.open(filename=temp_file.name, filetype="pdf") as pdf_file:
                tasks = [process_page(i, pdf_file) for i in range(len(pdf_file))]
                results = await asyncio_com_retry(
                    tasks,
                    max_tentativas=3,
                    delay_inicial=2,
                    delay_exponencial=True,
                    retornar_excecoes=True,
                )
        finally:
            client.close()

        pages = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Erro ao processar página {i + 1}: {result}")
            else:
                pages.append(result)

        get_total_tokens_doc = sum(doc.metadata.get("page_tokens", 0) for doc in pages)
        fim = time.time()

        logger.info(
            f"Tempo total gasto carregando as páginas do documento para indexação: {(fim - inicio):.2f}s"
        )
        Bcolors.print_bold_green(
            f"{len(pages)} páginas processadas. Total de tokens do documento: {get_total_tokens_doc}"
        )
        return pages

    @staticmethod
    async def __load_document_from_csv(
        temp_file: _TemporaryFileWrapper, filename: str, page_number: int = 1
    ):
        inicio = time.time()
        logger.info(
            f"Realiza o load do arquivo CSV ({temp_file.name}) através dos bytes"
        )
        temp_file.seek(0)

        loader = CSVLoader(temp_file.name, encoding="utf-8")

        data = loader.load()

        page = Document(
            page_content=" ".join([doc.page_content for doc in data]),
            metadata={"page": page_number, "source": filename},
        )

        fim = time.time()
        logger.info(
            f"Tempo total gasto carregando documento para indexação: {(fim - inicio)}"
        )

        return [page]

    @staticmethod
    async def __load_document_from_xlsx_as_csv(
        temp_file: _TemporaryFileWrapper, filename: str
    ):
        temp_file.seek(0)
        xls = pd.ExcelFile(temp_file.name, engine="openpyxl")

        pages = []

        for i, plan_name in enumerate(xls.sheet_names):
            logger.info(f"Processando planilha {i + 1}:{plan_name}")

            df = pd.read_excel(xls, sheet_name=i)
            df.fillna("", inplace=False)

            content_html = df.to_html()
            page_tokens = estimar_tokens(content_html)
            plan_doc = Document(
                page_content=df.to_html(),
                metadata={
                    "page": i + 1,
                    "source": filename,
                    "page_tokens": page_tokens,
                },
            )

            pages.append(plan_doc)

        xls.close()

        return pages

    @staticmethod
    async def __load_document(
        temp_file: _TemporaryFileWrapper,
        filename: str,
        extensao: str,
        token=None,
        prompt: str = None,
        versao: Literal["v1", "v2"] = "v2",
        max_concurrent_requests=3,
    ):
        if extensao == "pdf" and versao == "v1":
            return await LocalFileProcessor.__load_document_from_pdf_bytes(
                temp_file, filename
            )

        if extensao == "pdf":
            return await LocalFileProcessor.__load_document_from_pdf_bytes_v2(
                temp_file,
                filename,
                prompt=prompt,
                max_concurrent_requests=max_concurrent_requests,
            )

        if extensao == "xlsx":
            return await LocalFileProcessor.__load_document_from_xlsx_as_csv(
                temp_file, filename
            )

        if extensao == "csv":
            return await LocalFileProcessor.__load_document_from_csv(
                temp_file, filename
            )
        if extensao == "txt":
            return await LocalFileProcessor.__load_document_from_txt(
                temp_file, filename
            )
        return None

    @staticmethod
    async def __processar_pdf(
        temp_file: _TemporaryFileWrapper,
        real_filename: str,
        sumarizador: SumarizadorDocumentoUpload,
        token,
        prompt: str = None,
    ):
        """
        Processa arquivo PDF e retorna páginas e resumo.

        Argumentos:
            temp_file: Arquivo temporário PDF
            real_filename: Nome real do arquivo
            sumarizador: Serviço de sumarização
            token: Token de autenticação
            prompt: Prompt customizado (opcional)

        Retorna:
            Tupla (pages, resumo)
        """
        resumo = None
        pages = []

        pages = await LocalFileProcessor.__load_document(
            filename=real_filename,
            temp_file=temp_file,
            extensao="pdf",
            token=token,
            prompt=prompt,
        )

        docs_agrupados = (
            LocalFileProcessor.reagrupar_documentos_por_quantidade_de_tokens(
                pages, 100_000
            )
        )

        resumo = await sumarizador.sumarizar(docs_agrupados)

        return pages, resumo

    @staticmethod
    async def __process_docx(
        temp_file: _TemporaryFileWrapper,
        real_filename: str,
        sumarizador: SumarizadorDocumentoUpload,
        token,
        prompt: str = None,
    ):
        conversor = DocxToPdfConverter()

        loop = asyncio.get_event_loop()
        path_file_converted = await loop.run_in_executor(
            None, conversor.converter, temp_file
        )

        resumo = None
        pages = []

        with open(path_file_converted, "rb") as f:
            with NamedTemporaryFile(delete=False, suffix=".pdf") as temp_pdf:
                await write_data_in_temporary_file(f, temp_pdf)
                pages = await LocalFileProcessor.__load_document(
                    filename=real_filename,
                    temp_file=temp_pdf,
                    extensao="pdf",
                    token=token,
                    prompt=prompt,
                )

                docs_agrupados = (
                    LocalFileProcessor.reagrupar_documentos_por_quantidade_de_tokens(
                        pages, 100_000
                    )
                )

                resumo = await sumarizador.sumarizar(docs_agrupados)

        os.unlink(path_file_converted)

        return pages, resumo

    @staticmethod
    async def __process_file(
        token, real_filename, extensao, content_bytes, prompt: str = None
    ):
        sumarizador = SumarizadorDocumentoUpload(
            stream=True,
            msg=None,
            llm=ModelFactory.get_model(
                token=token,
                api_base=configs.APIM_OPENAI_API_BASE,
                api_key=configs.APIM_OPENAI_API_KEY.get_secret_value(),
                api_type=configs.OPENAI_API_TYPE,
                model=MODELOS[get_modelo_padrao(token)],
                stream=False,
                temperature=0,
                verbose=VERBOSE,
                callbacks=[],
                websearch=False,
                raciocinio=False,
            ),
            token=token,
            prompt=prompt,
        )
        resumo = None

        pages = []
        with NamedTemporaryFile(
            suffix=f".{extensao.lower()}", delete=False
        ) as temp_file:
            loop = asyncio.get_event_loop()

            # joga para executar em um executor e fica esperando a execução terminar
            # await loop.run_in_executor(
            #     None, write_data_in_temporary_file, content_bytes, temp_file
            # )
            await write_data_in_temporary_file(content_bytes, temp_file)

            if "docx" == extensao.lower():
                logger.info(f"Processando arquivo DOCX {temp_file.name}")
                pages, resumo = await LocalFileProcessor.__process_docx(
                    temp_file, real_filename, sumarizador, token, prompt=prompt
                )
            elif "pdf" == extensao.lower():
                logger.info(f"Processando arquivo PDF {temp_file.name}")
                pages, resumo = await LocalFileProcessor.__processar_pdf(
                    temp_file, real_filename, sumarizador, token, prompt=prompt
                )
                return pages, resumo
            elif "txt" == extensao.lower():
                pages, resumo = await LocalFileProcessor.__process_txt(
                    temp_file, real_filename, sumarizador, token, prompt=prompt
                )
                return pages, resumo
            else:
                pages = await LocalFileProcessor.__load_document(
                    filename=real_filename,
                    temp_file=temp_file,
                    extensao=extensao,
                    token=token,
                    prompt=prompt,
                )

            if resumo:
                logger.info("Resumo do arquivo gerado com sucesso!")

        if temp_file:
            os.unlink(temp_file.name)

        return pages, resumo

    @staticmethod
    async def process(**kwargs):
        content_bytes = kwargs.get("content_bytes")
        token = kwargs.get("token")
        real_filename = kwargs.get("real_filename")
        user_filename = kwargs.get("user_filename")
        extensao = kwargs.get("extensao")
        prompt = kwargs.get("prompt") if kwargs.get("prompt") is not None else None

        if not isinstance(content_bytes, GabiResponse):
            pages, resumo = await LocalFileProcessor.__process_file(
                token=token,
                real_filename=real_filename,
                extensao=extensao,
                content_bytes=content_bytes,
                prompt=prompt,
            )
            return pages, resumo
        else:
            resumo = content_bytes.summary
            pages = [
                Document(
                    page_content=content_bytes.transcript,
                    metadata={"source": real_filename, "page": 1},
                )
            ]
            return pages, resumo
        # TODO o trecho abaixo sairia e seria utilizado fora desse método

    @staticmethod
    async def load_document(
        temp_file: _TemporaryFileWrapper,
        filename: str,
        extensao: str,
        token=None,
        prompt: str = None,
        versao: Literal["v1", "v2"] = "v2",
        max_concurrent_requests=3,
    ):
        return await LocalFileProcessor.__load_document(
            temp_file=temp_file,
            filename=filename,
            extensao=extensao,
            token=token,
            prompt=prompt,
            versao=versao,
            max_concurrent_requests=max_concurrent_requests,
        )

    @staticmethod
    def reagrupar_documentos_por_quantidade_de_tokens(
        paginas: List[Document], max_tokens_por_grupo: int = 100000
    ) -> List[Document]:
        """
        Agrupa páginas por quantidade de ‘tokens’, criando objetos Document
        que contêm o conteúdo concatenado de várias páginas originais.

        Mantém os metadados originais da primeira página de cada grupo,
        mas atualiza o campo page_tokens para refletir o total de ‘tokens’ do grupo.

        Parâmetros:
            paginas: Lista de objetos Document com metadado ‘page_tokens’
            max_tokens_por_grupo: Máximo de ‘tokens’ por grupo de documentos (padrão: 100000)

        Retorno:
            Lista de objetos Document com conteúdo concatenado.
            Metadados: herdados da primeira página, exceto page_tokens = soma dos ‘tokens’ do grupo

        Exemplo:
            Entrada: 20 páginas, 250k ‘tokens’ no total
                     Páginas 1-8: 12.5k cada = 100k
                     Páginas 9-16: 12.5k cada = 100k
                     Páginas 17-20: 12.5k cada = 50k

            Saída: 3 grupos (chunks)
                    Grupo 1: metadados da página 1 + page_tokens=100000
                    Grupo 2: metadados da página 9 + page_tokens=100000
                    Grupo 3: metadados da página 17 + page_tokens=50000
        """

        def criar_documento_chunk(
            conteudo_chunk: List[str],
            tokens_chunk: int,
            primeira_pagina: Document,
        ) -> Document:
            """Cria Document a partir de conteúdo e metadados de chunk."""
            conteudo_combinado = "\n".join(conteudo_chunk)
            metadados = primeira_pagina.metadata.copy()
            metadados["page_tokens"] = tokens_chunk
            return Document(page_content=conteudo_combinado, metadata=metadados)

        if max_tokens_por_grupo < 0:
            max_tokens_por_grupo = 100_000

        if not paginas:
            logger.warning("Nenhuma página fornecida para reagrupamento por tokens")
            return []

        paginas_reagrupadas = []
        conteudo_chunk_atual = []
        tokens_chunk_atual = 0
        primeira_pagina_chunk_atual = None

        for indice_pagina, pagina in enumerate(paginas):
            tokens_pagina = pagina.metadata.get("page_tokens", 0)
            conteudo_pagina = pagina.page_content or ""

            # Verifica se adicionar esta página excederia o limite
            if (
                tokens_chunk_atual + tokens_pagina > max_tokens_por_grupo
                and conteudo_chunk_atual
            ):
                novo_documento = criar_documento_chunk(
                    conteudo_chunk_atual,
                    tokens_chunk_atual,
                    primeira_pagina_chunk_atual,
                )
                paginas_reagrupadas.append(novo_documento)

                # Reseta chunk
                conteudo_chunk_atual = []
                tokens_chunk_atual = 0
                primeira_pagina_chunk_atual = None

            # Adiciona página ao chunk atual
            conteudo_chunk_atual.append(conteudo_pagina)
            tokens_chunk_atual += tokens_pagina

            # Armazena primeira página deste chunk (para metadados)
            if primeira_pagina_chunk_atual is None:
                primeira_pagina_chunk_atual = pagina

        # Adiciona chunk final
        if conteudo_chunk_atual:
            novo_documento = criar_documento_chunk(
                conteudo_chunk_atual,
                tokens_chunk_atual,
                primeira_pagina_chunk_atual,
            )
            paginas_reagrupadas.append(novo_documento)

        # Logging resumido
        total_tokens_entrada = sum(p.metadata.get("page_tokens", 0) for p in paginas)

        logger.info(
            f"Reagrupadas {len(paginas)} páginas ({total_tokens_entrada} tokens) "
            f"em {len(paginas_reagrupadas)} grupo(s)"
        )

        return paginas_reagrupadas

    @staticmethod
    def _dividir_texto_por_palavras_com_tokens(
        conteudo: str,
        max_tokens_por_grupo: int = 100_000,
        modelo: str = None,
    ) -> List[Document]:
        """
        Divide um texto em múltiplos Documents respeitando limite de tokens.
        Returns:
            List[Document]: Lista de Documents com ≤ max_tokens_por_grupo tokens cada
        """

        if not conteudo or not conteudo.strip():
            logger.warning("Conteúdo vazio fornecido para divisão")
            return []

        total_tokens = estimar_tokens(conteudo, modelo)
        logger.info(
            f"🔄 Dividindo texto com {total_tokens:,} tokens em grupos de ~{max_tokens_por_grupo:,}"
        )

        palavras = conteudo.split()

        if not palavras:
            logger.warning("Nenhuma palavra extraída do conteúdo")
            return []

        documentos = []
        documento_atual = ""
        tokens_atual = 0
        numero_documento = 1

        for idx_palavra, palavra in enumerate(palavras):
            if not palavra.strip():
                continue

            prefixo = " " if documento_atual else ""
            tokens_palavra = estimar_tokens(palavra, modelo)

            if tokens_atual + tokens_palavra <= max_tokens_por_grupo:
                documento_atual += prefixo + palavra
                tokens_atual += tokens_palavra

            else:
                if documento_atual.strip():
                    documentos.append(
                        Document(
                            page_content=documento_atual,
                            metadata={
                                "page": numero_documento,
                                "page_tokens": tokens_atual,
                            },
                        )
                    )
                    logger.info(
                        f"Documento {numero_documento} salvo com {tokens_atual:,} tokens"
                    )
                    numero_documento += 1

                documento_atual = palavra
                tokens_atual = tokens_palavra

        if documento_atual.strip():
            documentos.append(
                Document(
                    page_content=documento_atual,
                    metadata={
                        "page": numero_documento,
                        "page_tokens": tokens_atual,
                    },
                )
            )
            logger.info(
                f"Documento final {numero_documento} salvo com {tokens_atual:,} tokens"
            )

        logger.info(
            f"Texto dividido em {len(documentos)} documents. "
            f"Total de tokens originais: {total_tokens:,}"
        )

        return documentos if documentos else []

    @staticmethod
    async def __process_txt(
        temp_file: _TemporaryFileWrapper,
        real_filename: str,
        sumarizador: SumarizadorDocumentoUpload,
        token,
        prompt: str = None,
    ):
        """
        Processa arquivo TXT com divisão por palavras.
        """
        resumo = None

        pages = await LocalFileProcessor.__load_document(
            filename=real_filename,
            temp_file=temp_file,
            extensao="txt",
            token=token,
            prompt=prompt,
        )
        logger.info(
            f"TXT processado em {len(pages)} documents (divisão por palavras inteiras)"
        )

        if len(pages) > 1:
            resumo = await sumarizador.sumarizar(pages)
            logger.info(f"TXT sumarizado ({len(pages)} partes resumidas)")
        else:
            logger.info("TXT pequeno, sem necessidade de sumarização")

        return pages, resumo

    @staticmethod
    async def __load_document_from_txt(
        temp_file: _TemporaryFileWrapper, filename: str
    ) -> List[Document]:
        """
        Carrega arquivo TXT e divide por palavras inteiras respeitando tokens.
        Returns:
            List[Document]: Lista de Documents sem quebra de palavras
        """
        temp_file.seek(0)

        try:
            conteudo = temp_file.read().decode("utf-8")
        except UnicodeDecodeError:
            temp_file.seek(0)
            conteudo = temp_file.read().decode("latin-1", errors="replace")

        logger.info(f"TXT carregado: {filename}")
        logger.info(f"Tamanho em caracteres: {len(conteudo):,}")

        pages = LocalFileProcessor._dividir_texto_por_palavras_com_tokens(
            conteudo,
            max_tokens_por_grupo=100_000,
            modelo=None,
        )

        for page in pages:
            page.metadata["source"] = filename

        logger.info(f"TXT dividido em {len(pages)} documents")
        return pages


class LocalFileProcessorAgenteAGP:
    @staticmethod
    async def process(**kwargs):
        content_bytes = kwargs.get("content_bytes")
        token = kwargs.get("token")
        real_filename = kwargs.get("real_filename")
        user_filename = kwargs.get("user_filename")
        extensao = kwargs.get("extensao")
        fn_text_spliter = kwargs.get("fn_text_spliter")
        fn_create_section = kwargs.get("fn_create_section")
        fn_populate_index = kwargs.get("fn_populate_index")
        prompt = kwargs.get("prompt") if kwargs.get("prompt") is not None else None

        if not isinstance(content_bytes, GabiResponse):
            pages, resumo = await LocalFileProcessorAgenteAGP.__process_file(
                token=token,
                real_filename=real_filename,
                extensao=extensao,
                content_bytes=content_bytes,
                prompt=prompt,
            )

        trechos = await fn_text_spliter(pages, token=token)

        if resumo:
            logger.info("Adicionando resumo as pages do documento!")
            trechos.append(
                Document(
                    page_content=f"RESUMO RESUMO RESUMO {resumo}",
                    metadata={"source": real_filename, "page": "RESUMO"},
                )
            )

        logger.info(f"Persiste no CognitiveSearch o arquivo ({real_filename})")

        secoes = await fn_create_section(
            user_filename=user_filename,
            real_filename=real_filename,
            trechos=trechos,
        )

        logger.info(f"Quantidade de seçoes: {len(secoes)}")

        await fn_populate_index(sections=secoes)

    @staticmethod
    async def __process_file(
        token, real_filename, extensao, content_bytes, prompt: str = None
    ):
        """
        Processa arquivo e retorna páginas e resumo.

        Argumentos:
            token: Token de autenticação
            real_filename: Nome real do arquivo
            extensao: Extensão do arquivo
            content_bytes: Bytes do arquivo
            prompt: Prompt customizado (opcional)

        Retorna:
            Tupla (pages, resumo)
        """
        pages = []
        resumo = None  # Inicializa resumo para evitar UnboundLocalError

        with NamedTemporaryFile(
            suffix=f".{extensao.lower()}", delete=False
        ) as temp_file:
            loop = asyncio.get_event_loop()

            await write_data_in_temporary_file(content_bytes, temp_file)

            if "docx" == extensao.lower():
                pages, resumo = await LocalFileProcessorAgenteAGP.__process_docx(
                    temp_file, real_filename, token, prompt=prompt
                )
            elif "pdf" == extensao.lower():
                logger.info(f"Processando arquivo PDF {temp_file.name}")

                pages = await LocalFileProcessorAgenteAGP.__load_document(
                    filename=real_filename,
                    temp_file=temp_file,
                    extensao=extensao,
                    token=token,
                    prompt=prompt,
                )

                resumo = "Sem uso para AGP."

                return pages, resumo
            else:
                pages = await LocalFileProcessorAgenteAGP.__load_document(
                    filename=real_filename,
                    temp_file=temp_file,
                    extensao=extensao,
                    token=token,
                    prompt=prompt,
                )

        if temp_file:
            os.unlink(temp_file.name)

        return pages, resumo

    @staticmethod
    async def __load_document_from_csv(
        temp_file: _TemporaryFileWrapper, filename: str, page_number: int = 1
    ):
        inicio = time.time()
        logger.info(
            f"Realiza o load do arquivo CSV ({temp_file.name}) através dos bytes"
        )
        temp_file.seek(0)

        loader = CSVLoader(temp_file.name, encoding="utf-8")

        data = loader.load()

        page = Document(
            page_content=" ".join([doc.page_content for doc in data]),
            metadata={"page": page_number, "source": filename},
        )

        fim = time.time()
        logger.info(
            f"Tempo total gasto carregando documento para indexação: {(fim - inicio)}"
        )

        return [page]

    @staticmethod
    async def __load_document_from_xlsx_as_csv(
        temp_file: _TemporaryFileWrapper, filename: str
    ):
        temp_file.seek(0)
        xls = pd.ExcelFile(temp_file.name, engine="openpyxl")

        pages = []

        for i, plan_name in enumerate(xls.sheet_names):
            logger.info(f"Processando planilha {i + 1}:{plan_name}")

            df = pd.read_excel(xls, sheet_name=i)
            df.fillna("", inplace=False)

            plan_doc = Document(
                page_content=df.to_html(),
                metadata={"page": i + 1, "source": filename},
            )

            pages.append(plan_doc)

        xls.close()

        return pages

    @staticmethod
    async def __load_document(
        temp_file: _TemporaryFileWrapper,
        filename: str,
        extensao: str,
        token=None,
        prompt: str = None,
    ):
        if extensao == "pdf":
            return await LocalFileProcessorAgenteAGP.__load_document_from_pdf_bytes_v3(
                temp_file, filename, prompt=prompt, token=token
            )

        if extensao == "xlsx":
            return await LocalFileProcessorAgenteAGP.__load_document_from_xlsx_as_csv(
                temp_file, filename
            )

        if extensao == "csv":
            return await LocalFileProcessorAgenteAGP.__load_document_from_csv(
                temp_file, filename
            )
        return None

    @staticmethod
    async def __process_docx(
        temp_file: _TemporaryFileWrapper,
        real_filename: str,
        token,
        prompt: str = None,
    ):
        conversor = DocxToPdfConverter()

        loop = asyncio.get_event_loop()
        path_file_converted = await loop.run_in_executor(
            None, conversor.converter, temp_file
        )

        resumo = None
        pages = []

        with open(path_file_converted, "rb") as f:
            with NamedTemporaryFile(delete=False, suffix=".pdf") as temp_pdf:
                await write_data_in_temporary_file(f, temp_pdf)
                pages = await LocalFileProcessorAgenteAGP.__load_document(
                    filename=real_filename,
                    temp_file=temp_pdf,
                    extensao="pdf",
                    token=token,
                    prompt=prompt,
                )

                resumo = "Sem uso para AGP."

        os.unlink(path_file_converted)

        return pages, resumo

    @staticmethod
    async def __load_document_from_pdf_bytes_v3(
        temp_file: _TemporaryFileWrapper,
        filename: str,
        max_concurrent_requests: int = 5,
        prompt: str = None,
        token=None,
    ):
        inicio = time.time()
        logger.info("Realiza o load do arquivo PDF através dos bytes")

        temp_file.seek(0)

        semaphore = asyncio.Semaphore(max_concurrent_requests)
        pdf_lock = asyncio.Lock()

        # classs quem armazena chave valor das imagens trabalhadas, previne reinferencia e reupload.
        store_imagems: StoreCachedImagem = StoreCachedImagem()

        # padrão GEMINI 2.5 FLASH da fábrica 08/01/2025 (Modificado até resolver 429)
        client = ModelFactory.get_model(
            token=token,
            # model=MODELOS[MODELO_EXTRATOR_DOCUMENTOS],
            model=MODELOS[MODELO_PADRAO],
            stream=False,
            max_tokens_out=1024,
            max_reasoning_tokens=0,
            websearch=False,
            raciocinio=False,
            temperatura=0,
            top_p=0.95,
        )

        async def process_page(i, pdf):
            async with semaphore:
                # TODO (refatorar no futuro) ver outras soluções para concorrência
                # serializa o acesso ao pdf (load_page(i))
                # https://neopythonic.blogspot.com/2022/10/reasoning-about-asynciosemaphore.html
                # https://share.google/aimode/TTSTpXgisua6D3h4V
                async with pdf_lock:
                    with fitz.open() as doc_temp:
                        doc_temp.insert_pdf(pdf, from_page=i, to_page=i)
                        pagina_alvo_pdf_bytes = doc_temp.write()

                metadata = {
                    "source": filename,
                    "page": i + 1,
                    "num_images": 0,
                    "images_hash": [],
                }

                extrator = ExtratorConteudoPaginaPDF(
                    client,
                    metadata,
                    prompt,
                    extrair_somente_hashid=False,
                    store_imagens_inferidas=store_imagems,
                    container_para_upload=CONTAINER_NAME_IMG_PDF_PROCESSADOS,
                )

                (
                    texto_inferido_pagina,
                    hashids_imagens,
                ) = await extrator.extrair_conteudo_estruturado(pagina_alvo_pdf_bytes)
                return Document(
                    page_content=texto_inferido_pagina,
                    metadata={
                        "source": filename,
                        "page": i + 1,
                        "images_hash": hashids_imagens,
                    },
                )

        with fitz.open(filename=temp_file.name, filetype="pdf") as pdf_file:
            tasks = [process_page(i, pdf_file) for i in range(len(pdf_file))]
            results = await asyncio_com_retry(
                tasks,
                max_tentativas=3,
                delay_inicial=2,
                delay_exponencial=True,
                retornar_excecoes=True,
            )

        pages = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Erro ao processar página {i + 1}: {result}")
            else:
                pages.append(result)

        fim = time.time()
        logger.info(f"Tempo: carregando páginas (indexação): {(fim - inicio):.2f}s")

        return pages

    @staticmethod
    def imagem_possui_tamanho_aceitavel(
        bytes_imagem: bytes, min_area: int = 1400, hashid="Não fornecido"
    ) -> bool:
        """
        Calcula a área da imagem e retorna False se for menor que min_area.

        Args:
            bytes_imagem: Bytes da imagem
            min_area: Área mínima aceitável (padrão: 1400)

        Returns:
            False se a área for menor que min_area, True caso contrário
        """
        try:
            image = Image.open(io.BytesIO(bytes_imagem))
            width, height = image.size
            area = width * height
            if area < min_area:
                logger.warning(
                    Bcolors.string_bold_red(
                        f"Imagem descartada: área {area} menor que mínimo {min_area}, hash_id: {hashid}"
                    )
                )
                return False

            return True
        except Exception as e:
            logger.error(f"Erro ao verificar área da imagem: {e}")
            return True
