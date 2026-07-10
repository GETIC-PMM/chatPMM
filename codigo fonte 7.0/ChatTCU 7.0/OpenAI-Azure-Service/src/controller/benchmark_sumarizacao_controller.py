import io
import time
from tempfile import NamedTemporaryFile

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile, status
from fastapi.responses import JSONResponse
from langchain.schema import HumanMessage, SystemMessage

from src.domain.llm.util.util import num_tokens_from_string
from src.domain.schemas import ResponseException, ResponsePadrao
from src.infrastructure.benchmark.sumarizacao_etcu.sumarizacao_etcu_bench import (
    SumarizacaoEtcuBench,
)
from src.infrastructure.env import PERCENTUAL_JANELA_DINAMICA
from src.infrastructure.lang_graph.utils.llm_streams_utils import LLMHandler
from src.infrastructure.role_checker import RoleChecker
from src.infrastructure.roles import DESENVOLVEDOR
from src.util.extrator_pdf_local_poppler import ExtratorPdfLocalPoppler

router = APIRouter()


@router.get(
    "/teste-bench-sumarizacao-pecas",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR]))],
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponsePadrao},
        status.HTTP_401_UNAUTHORIZED: {
            "model": ResponseException,
            "description": "Usuário não autenticado",
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ResponseException,
            "description": "Usuário sem permissão para realizar operação",
        },
        status.HTTP_200_OK: {"success": True},
    },
    name="Benchmark sumarização de peça de processo (Refine)",
    description="""Executa o benchmark de sumarização da peça N do processo XYZ usando a
    técnica de refine, avaliando a qualidade do resumo gerado em função da janela de contexto
    configurada. O resultado é um relatório markdown com pontuações de dois juízes LLM
    (Opus e Gemini Pro) em fidelidade, relevância e concatenação.

    Parâmetros:
    - **modelo**: identificador do modelo a ser testado (ex: `GPT-4.1`)

    Exemplo de uso:
    - mude a constante da PERCENTUAL_JANELA_DINAMICA em env_utils.py no get_janela_dinamica_contexto

    https://github.com/orgs/TCU-TI/projects/45/views/21?pane=issue&itemId=169506341&issue=TCU-TI%7COpenAI-Azure-Service%7C556
    """,
    include_in_schema=True,
)
async def iniciar_benchmark_sumarizacao(request: Request, modelo: str = "GPT-4.1"):
    bench = SumarizacaoEtcuBench(
        request=request,
        modelo=modelo,
        janela_tokens=0,
        percentual_janela=PERCENTUAL_JANELA_DINAMICA,
        # SOMENTE PARA SAIR NO RELATÓRIO, MUDANÇA MANUAL, POIS DEVE SE MUDAR EM:
        # envy_utils.py no get_janela_dinamica_contexto
        # janela_tokens=100_000,
        # percentual_janela=None,
    )
    return await bench.iniciar_teste()


@router.post(
    "/teste-resumir-pdf",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR]))],
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponsePadrao},
        status.HTTP_401_UNAUTHORIZED: {
            "model": ResponseException,
            "description": "Usuário não autenticado",
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ResponseException,
            "description": "Usuário sem permissão para realizar operação",
        },
        status.HTTP_200_OK: {"description": "Resumo gerado com sucesso"},
    },
    name="SOMENTE TESTE: Resumir PDF com prompt diretamente sem passar pelos prompts do fluxo normal do /CHATS",
    description="""Recebe um arquivo PDF e um prompt de texto e retorna o resumo gerado pelo LLM.""",
    include_in_schema=False,
)
async def resumir_pdf(
    request: Request,
    arquivo: UploadFile = File(..., description="Arquivo PDF a ser resumido"),
    prompt: str = Form(..., description="Texto do prompt para instruir o resumo"),
    modelo: str = Form(
        default="gemini-3-Pro", description="Modelo LLM a ser utilizado"
    ),
):
    if not prompt or prompt.strip() == "":
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": "O prompt não pode ser vazio."},
        )

    if not arquivo or arquivo.content_type != "application/pdf":
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": "Arquivo inválido. Por favor, envie um arquivo PDF."},
        )

    try:
        tempo_inicial = time.time()
        token = request.state.decoded_token
        pdf_bytes = await arquivo.read()

        llm_handler = LLMHandler(
            entraid_token=token,
            model_name=modelo,
            stream=False,
        )

        messages = [
            SystemMessage(content=prompt),
        ]

        # extraiondo somente o texto para enviar para o LLM
        extrator = ExtratorPdfLocalPoppler()
        with NamedTemporaryFile(suffix=".pdf", delete=True) as temp_file:
            await extrator.write_data_in_temporary_file(
                io.BytesIO(pdf_bytes), temp_file.name
            )
            todo_conteudo_texto = extrator.extrair_com_pdftotext_leitura_bufferizada(
                temp_file.name
            )

            qtd_tokens_entrada = num_tokens_from_string(todo_conteudo_texto)
            print(
                f"Quantidade de tokens no texto extraído do PDF: {qtd_tokens_entrada}"
            )

            messages.append(HumanMessage(content=todo_conteudo_texto))

            resp = await llm_handler.call_llm_structured_without_event(
                messages=messages
            )

        # passando o arquivo pdf diretamente para o LLM
        # porém modelos como o opus tem limite de páginas 100 sendo assim nao é muito interessante...
        # resp = await llm_handler.call_llm_structured_with_pdffile_without_event(
        #     messages=messages,
        #     pdf_bytes=pdf_bytes,
        # )

        tempo_final = time.time()
        tempo_decorrido = round(tempo_final - tempo_inicial, 2)
        print(f"Tempo decorrido para resumir o PDF: {tempo_decorrido} segundos")
        return JSONResponse(
            content={
                "modelo": modelo,
                "resumo": resp.content,
                "quantidade_tokens_entrada": qtd_tokens_entrada,
                "tempo_decorrido": tempo_decorrido,
            }
        )
    except Exception as e:
        raise e
    finally:
        if not arquivo.file.closed:
            await arquivo.close()
