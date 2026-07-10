from fastapi import APIRouter, Depends, Request, status

from src.domain.schemas import (
    ResponseException,
    ResponsePadrao,
)
from src.infrastructure.benchmark.aisearch_index_benchmark.agp_benchmark import (
    AGPBenchmark,
)
from src.infrastructure.role_checker import RoleChecker
from src.infrastructure.roles import DESENVOLVEDOR, PREVIEW

router = APIRouter()


@router.get(
    "/iniciar-teste",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW]))],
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
        status.HTTP_200_OK: {"sucess": True},
    },
    name="Teste benchmark AGP [AGP_CONECTA, AGP_RUDI]",
    description="""Testa a acurácia do AGP utilizando um conjunto pré-definido de perguntas e respostas.
    Pode ser configura com os parâmetros 'tool' e 'modelo' para especificar a ferramenta e o modelo LLM a serem utilizados no teste.
    Exemplo de uso:
    /iniciar-teste?tool=AGP_CONECTA&modelo=GPT-4.1
    """,
    include_in_schema=True,
)
async def iniciar_teste_benchmark(request: Request, tool: str, modelo: str = "GPT-4.1"):
    if tool not in ["AGP_CONECTA", "AGP_RUDI"]:
        return ResponseException(
            success=False,
            message="Parâmetro 'tool' inválido. Utilize 'AGP_CONECTA' ou 'AGP_RUDI'.",
        )

    agp_conecta_benchmark = AGPBenchmark(request=request, tool=tool, modelo=modelo)
    return await agp_conecta_benchmark.iniciar_teste()
