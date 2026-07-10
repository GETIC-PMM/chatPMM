import logging
import time
import traceback
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Request, UploadFile, status
from fastapi.responses import JSONResponse

from src.decorator.langfuse_tracing import langfuse
from src.domain.schemas import (
    AcaoItemFolderEnum,
    GabiResponse,
    GabiResponseV2,
    ItemFolderIn,
    ItemFolderInForCopy,
    ItemSistemaV2,
    ListaIdsIn,
    ResponseException,
    ResponsePadrao,
    UploadLinkIn,
)
from src.exceptions import MongoException
from src.infrastructure.role_checker import RoleChecker
from src.infrastructure.roles import COMUM, DESENVOLVEDOR, PREVIEW
from src.service.upload_service import (
    adiciona_pasta,
    busca_itens_por_ids,
    copiar_itens,
    download_item,
    exclui_item,
    exclui_varios_itens,
    lista_pastas_com_arquivos,
    mover_itens,
    processa_link,
    processa_upload,
    renomear_item,
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    response_model=ResponsePadrao,
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponsePadrao},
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
    name="Realiza registro de uma pasta para o usuário",
    description="""Realiza registro de uma pasta para o usuário""",
)
@langfuse()
async def cria_pasta(request: Request, pasta: ItemFolderIn):
    try:
        inicio = time.time()

        usuario = request.state.decoded_token.login

        pasta: ItemSistemaV2 = ItemSistemaV2.from_item_sistema(
            await adiciona_pasta(usuario, pasta.nome)
        )

        fim = time.time()

        logger.info(f"tempo total para criar uma pasta: {(fim - inicio)}")

        return JSONResponse(
            content={
                "status": 1,
                "mensagem": f"Pasta '{pasta.nome}' criada com sucesso!",
                "pasta": pasta.model_dump(),
            },
            status_code=status.HTTP_201_CREATED,
        )
    except Exception as erro:
        logger.error(f"Erro ao criar pasta: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro ao criar pasta: {erro}"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@router.delete(
    "/{id_pasta}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    response_model=ResponsePadrao,
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponsePadrao},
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
    name="Excluir uma pasta",
    description="""Exclui uma pasta que era destinada
                a armazenar arquivos do usuário""",
)
@langfuse()
async def exclui_pasta(id_pasta: str, request: Request) -> ResponsePadrao:
    try:
        login = request.state.decoded_token.login

        await exclui_item(id_pasta, login)

        return JSONResponse(
            content={"status": 1, "mensagem": "Item excluído com sucesso!"},
            status_code=status.HTTP_200_OK,
        )
    except Exception as erro:
        logger.error(f"Erro ao excluir item: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro ao excluir item: {erro}"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@router.put(
    "/{id_pasta}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    response_model=ResponsePadrao,
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponsePadrao},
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
    name="Renomear pasta",
    description="""Renomeia uma determinada pasta com o novo nome informado""",
)
@langfuse()
async def atualiza_nome_pasta(id_pasta: str, payload: ItemFolderIn, request: Request):
    try:
        login = request.state.decoded_token.login

        await renomear_item(id_pasta, payload.nome, login)

        return JSONResponse(
            content={"status": 1, "mensagem": "Item renomeado com sucesso!"},
            status_code=status.HTTP_200_OK,
        )
    except MongoException as me:
        logger.error(f"Erro de Mongo ao renomear item: {me}")
        traceback.print_exc()

        return JSONResponse(
            content={
                "status": 0,
                "mensagem": f"{me}",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except Exception as erro:
        logger.error(f"Erro ao renomear item: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro ao renomear item: {erro}"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@router.get(
    "/",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    response_model=List[ItemSistemaV2],
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponsePadrao},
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
    name="Retorna a lista de pasta do usuário com seus respectivos arquivos",
    description="""Retorna a lista de pasta do usuário com seus
                respectivos arquivos para contextualização do LLM""",
)
@langfuse()
async def resgata_lista_pastas(request: Request):
    try:
        inicio = time.time()

        login = request.state.decoded_token.login

        lista = await lista_pastas_com_arquivos(login)

        # converte a saida para o novo modelo ItemSistemaV2
        lista = [ItemSistemaV2.from_item_sistema(item) for item in lista]

        fim = time.time()
        logger.info(
            f"Tempo total gasto para retornar a lista de pastas com seus arquivos: {(fim - inicio)}"
        )

        return lista
    except Exception as erro:
        logger.error(f"Erro ao listar pastas: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro ao listar pastas: {erro}"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@router.post(
    "/{id_pasta_destino}/arquivo",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponsePadrao},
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
    name="Realiza o upload de um arquivo",
    description="""Realiza o upload de um arquivo,
                seu armazenamento e indexação para contextualização do LLM""",
)
@langfuse()
async def upload_arquivo(
    request: Request, id_pasta_destino: str, arquivo: UploadFile = File(...)
):
    logger.info(
        f"Recebi o arquivo {arquivo.filename} com tamanho de {arquivo.size} bytes."
    )

    app_origem = request.state.decoded_token.azp

    try:
        inicio = time.time()

        file: ItemSistemaV2 = ItemSistemaV2.from_item_sistema(
            await processa_upload(
                id_pasta_destino,
                arquivo,
                token=request.state.decoded_token,
                client_app_header=app_origem,
            )
        )

        fim = time.time()

        logger.info(f"Tempo total de processamento: {(fim - inicio)}")

        return JSONResponse(
            content={
                "status": 1,
                "mensagem": "Arquivo recebido e indexado com sucesso!",
                "arquivo": file.model_dump(),
            },
            status_code=status.HTTP_201_CREATED,
        )
    except Exception as erro:
        logger.error(f"Erro ao realizar upload de arquivo: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={
                "status": 0,
                "mensagem": f"Erro ao realizar upload de arquivo: {erro}",
            },
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@router.post(
    "/{id_pasta_destino}/links",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    # response_model=ResponsePadrao,
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponsePadrao},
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
    name="Realiza o upload de um video do YouTube através de seu link",
    description="""Realiza o upload de um vídeo do YouTube através de seu link,
                seu armazenamento e indexação para contextualização do LLM""",
)
@langfuse()
async def upload_link(request: Request, id_pasta_destino: str, body: UploadLinkIn):
    try:
        inicio = time.time()

        item = await processa_link(
            id_pasta_pai=id_pasta_destino,
            link=body.link,
            token=request.state.decoded_token,
        )

        # converte a saida para o novo modelo ItemSistemaV2
        if isinstance(item, ItemSistemaV2):
            item = ItemSistemaV2.from_item_sistema(item)
        # converte a saida para o novo modelo GabiResponseV2
        elif isinstance(item, GabiResponse):
            item = GabiResponseV2.from_gabi_response(item)

        fim = time.time()

        logger.info(f"Tempo total de processamento: {(fim - inicio)}")

        return JSONResponse(
            content={
                "status": 1,
                "mensagem": "Link URL indexado com sucesso!",
                "arquivo": item.model_dump(),
            },
            status_code=status.HTTP_201_CREATED,
        )
    except Exception as erro:
        logger.error(f"Erro ao realizar upload da URL: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={
                "status": 0,
                "mensagem": f"Erro ao realizar o processamento da URL: {erro}",
            },
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@router.delete(
    "/arquivos/apagar-varios",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    response_model=ResponsePadrao,
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponsePadrao},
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
    name="Excluir os arquivos informados",
    description="""Exclui os arquivos informados do indice,
                não sendo mais possível utilizá-lo para
                contextualizar o LLM""",
)
@langfuse()
async def exclui_varios_arquivos(
    ids_arquivos: ListaIdsIn, request: Request
) -> ResponsePadrao:
    try:
        login = request.state.decoded_token.login

        await exclui_varios_itens(ids_arquivos.ids, login)

        return JSONResponse(
            content={"status": 1, "mensagem": "Itens excluídos com sucesso!"},
            status_code=status.HTTP_200_OK,
        )
    except Exception as erro:
        logger.error(f"Erro ao excluir item: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro ao excluir item: {erro}"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@router.put(
    "/arquivo/{id_arquivo}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    response_model=ResponsePadrao,
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponsePadrao},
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
    name="Renomear arquivo",
    description="""Renomeia um determinado arquivo com o novo nome informado""",
)
@langfuse()
async def atualiza_nome_arquivo(
    id_arquivo: str, payload: ItemFolderIn, request: Request
):
    try:
        login = request.state.decoded_token.login

        await renomear_item(id_arquivo, payload.nome, login)

        return JSONResponse(
            content={"status": 1, "mensagem": "Item renomeado com sucesso!"},
            status_code=status.HTTP_200_OK,
        )
    except MongoException as me:
        logger.error(f"Erro de Mongo ao renomear item: {me}")
        traceback.print_exc()

        return JSONResponse(
            content={
                "status": 0,
                "mensagem": f"{me}",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except Exception as erro:
        logger.error(f"Erro ao renomear item: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro ao renomear item: {erro}"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@router.post(
    "/arquivos",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    response_model=List[ItemSistemaV2],
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponsePadrao},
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
    name="Retorna os dados dos arquivos através dos ids informados",
    description="""Retorna os dados dos arquivos através dos ids informados""",
)
@langfuse()
async def retorna_arquivos_pelos_ids(payload: ListaIdsIn, request: Request):
    try:
        login = request.state.decoded_token.login

        dados = await busca_itens_por_ids(payload.ids, login)

        # converte a saida para o novo modelo ItemSistemaV2
        dados = [ItemSistemaV2.from_item_sistema(item) for item in dados]

        return dados
    except Exception as erro:
        logger.error(f"Erro ao retornar dados dos arquivos: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={
                "status": 0,
                "mensagem": f"Erro ao retornar dados dos arquivos: {erro}",
            },
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@router.get(
    "/baixar/{id_arquivo}",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, COMUM, PREVIEW]))],
    # response_model=List[ItemSistemaV2],
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponsePadrao},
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
    name="Realiza o download de uma pasta ou arquivo",
    description="""Realiza o download de uma pasta ou arquivo""",
)
@langfuse()
async def download_itens(
    id_arquivo: str,
    request: Request,
    transcricao: Optional[bool] = False,
    ata: Optional[bool] = False,
    chat: Optional[str] = None,
):
    try:
        login = request.state.decoded_token.login

        return await download_item(id_arquivo, login, transcricao, ata, chat)
    except Exception as erro:
        logger.error(f"Erro ao realizar download do item: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={
                "status": 0,
                "mensagem": f"Erro ao realizar download do item: {erro}",
            },
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@router.put(
    "/{id_pasta_destino}/arquivos",
    dependencies=[Depends(RoleChecker([DESENVOLVEDOR, PREVIEW, COMUM]))],
    response_model=ResponsePadrao | List[ItemSistemaV2],
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ResponsePadrao},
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
    name="Copiar (COPY) ou Mover (MOVE) os arquivos com os ids informados para outro diretório",
    description="""Copiar ou Mover os arquivos com os ids informados para outro diretório do usuário""",
)
@langfuse()
async def copiar_mover(
    body: ItemFolderInForCopy, id_pasta_destino: str, request: Request
):
    try:
        inicio = time.time()

        login = request.state.decoded_token.login
        resposta = None

        if body.acao == AcaoItemFolderEnum.COPIAR:
            resposta = await copiar_itens(
                id_pasta_destino=id_pasta_destino,
                ids_itens=body.ids_itens,
                login=login,
            )

            resposta = [ItemSistemaV2.from_item_sistema(item) for item in resposta]

            fim = time.time()
            logger.info(
                f"Tempo total gasto para copiar arquivos para outra pasta: {(fim - inicio)}"
            )

        if body.acao == AcaoItemFolderEnum.MOVER:
            resposta = await mover_itens(
                id_pasta_destino=id_pasta_destino,
                ids_itens=body.ids_itens,
                login=login,
            )

            resposta = [ItemSistemaV2.from_item_sistema(item) for item in resposta]

            fim = time.time()
            logger.info(
                f"Tempo total gasto para mover arquivos para outra pasta: {(fim - inicio)}"
            )
        if resposta is not None:
            return resposta

        return JSONResponse(
            content={
                "status": 0,
                "mensagem": "Erro ao identificar ação desejada!",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except Exception as erro:
        logger.error(f"Erro ao copiar itens: {erro}")
        traceback.print_exc()

        return JSONResponse(
            content={"status": 0, "mensagem": f"Erro ao copiar itens: {erro}"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
