import asyncio
import logging
import re
from datetime import datetime

from fastapi import status

from src.conf.env import get_configs
from src.domain.chat import Chat, Credencial
from src.domain.mensagem import Mensagem
from src.domain.papel_enum import PapelEnum
from src.domain.schemas import CompartilhamentoIn, CompartilhamentoOut
from src.domain.status_arquivo_enum import StatusArquivoEnum
from src.exceptions import BusinessException, MongoException
from src.infrastructure.elasticsearch.elasticsearch import ElasticSearch
from src.infrastructure.env import INDICE_ELASTIC
from src.infrastructure.lang_graph.dto.vote_request import TipoGeracaoEnum

# from src.infrastructure.mongo.compatilhamento_mongo import CompartilhamentoMongo
from src.infrastructure.mongo.compatilhamento_mongo_v2 import CompartilhamentoMongo
from src.infrastructure.mongo.upload_mongo import UploadMongo
from src.service.chatgpt_service import buscar_chat

configs = get_configs()
logger = logging.getLogger(__name__)


def valida_chat_eh_compartilhavel(chat: Chat):
    if not chat or not chat.mensagens or len(chat.mensagens) == 0:
        raise BusinessException(
            "O chat não pode ser compartilhado, pois não possui mensagens.",
            code=status.HTTP_400_BAD_REQUEST,
        )
    ultima_mensagem = chat.mensagens[-1]
    if chat.id_agente and chat.id_agente.upper() in ["TCE", "AC", "CC"]:
        if ultima_mensagem.papel.upper() != PapelEnum.ASSISTANT.value.upper():
            raise BusinessException(
                "Para o agente TCE, o chat só pode ser compartilhado se a última mensagem for do assistente.",
                code=status.HTTP_400_BAD_REQUEST,
            )

        conteudo_esperado = (
            "✅ A solicitação de Voto (incluindo todas as revisões) foi **APROVADA E FINALIZADA**.\n\n"
            "O assistente jurídico encerrou a interação e a minuta final está disponível no histórico do chat."
        )

        if conteudo_esperado not in ultima_mensagem.conteudo:
            raise BusinessException(
                "O chat do agente TCE só pode ser compartilhado se a solicitação estiver APROVADA E FINALIZADA.",
                code=status.HTTP_400_BAD_REQUEST,
            )
    # validação de persistencia de compartilhamento para chat de Agente de minuta.
    # 1 - o chat deve ter um id_agente
    # 2 - o id_agente deve ser um dos tipos que geram minuta (VOTO, ACORDAO, EMBARGO_DECLARACAO)
    # 3 - a ultima mensagem do chat deve ser do papel ASSISTANT (que foi tida na implementação como a mensagem que gera a minuta)
    if chat.id_agente and (
        chat.id_agente.upper() == TipoGeracaoEnum.VOTO.value
        or chat.id_agente.upper() == TipoGeracaoEnum.ACORDAO.value
        or chat.id_agente.upper() == TipoGeracaoEnum.EMBARGO_DECLARACAO.value
    ):
        if (ultima_mensagem.papel).lower() != PapelEnum.ASSISTANT.value.lower():
            raise BusinessException(
                "Somente chats com a minuta gerada em totalidade podem ser compartilhados.",
                code=status.HTTP_400_BAD_REQUEST,
            )


async def compartilha_chat(
    compartilhamento: CompartilhamentoIn, login: str, app_origem
):
    # 1 - resgata o chat desejado para criar o snapshot e salvá-lo na base
    chat = await buscar_chat(compartilhamento.id_chat, login.lower(), app_origem)

    valida_chat_eh_compartilhavel(chat)

    arquivos = set()
    for msg in chat.mensagens:
        if msg.papel == PapelEnum.ASSISTANT.value:
            for trecho in msg.trechos:
                if trecho.id_arquivo_mongo:
                    arquivos.add(trecho.id_arquivo_mongo)

            # no caso do GABI o arquivo da mensagem ASSISTANT e não possui trecho, não estava compartilhando "os arquivos"
            # verificar quando é GABI e pegar o arquivo da mensagem ignorando os trechos e pegando do arquivos_selecionados

            if (
                msg.arquivos_selecionados
                and len(msg.arquivos_selecionados) > 0
                and msg.especialista_utilizado
                and msg.especialista_utilizado.lower() == "gabi"
            ):
                arquivos.update(msg.arquivos_selecionados)

    if len(arquivos) == 0:
        arquivos = None
    else:
        arquivos = list(arquivos)

    logger.info(f"Arquivos Compartilhados com Chat: {arquivos}")

    # 3 - monta o objeto de compartilhamento
    compartilhamento_out = CompartilhamentoOut(
        id="",
        chat=chat,
        usuario=login.lower(),
        st_removido=False,
        data_compartilhamento=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        arquivos=arquivos,
    )

    # 4 - registrar um determinado compartilhamento do usuario
    compartilhamento_out = await CompartilhamentoMongo.inserir_compartilhamento(
        compartilhamento_out
    )

    return compartilhamento_out


async def retorna_compartilhamento(id_compartilhamento: str, login: str):
    compartilhamento = await CompartilhamentoMongo.busca_por_id(
        id_compartilhamento, login.lower()
    )

    return compartilhamento


async def retorna_compartilhamento_by_chatid(id_chat: str, login: str):
    if not id_chat or id_chat.strip() == "" or len(id_chat) > 60:
        raise BusinessException(
            "Parâmetro id_chat não pode ser nulo ou maior do que 60",
            code=status.HTTP_400_BAD_REQUEST,
        )

    try:
        compartilhamento = await CompartilhamentoMongo.busca_por_chat_id(
            id_chat, login.lower()
        )
        if not compartilhamento:
            raise BusinessException(
                f"Não foi encontrado um compartilhamento para o chat: {id_chat}",
                code=status.HTTP_404_NOT_FOUND,
            )

        return compartilhamento
    except BusinessException as be:
        logger.warning(f"Não foi encontrado um compartilhamento para o chat: {id_chat}")
        raise be
    except Exception as e:
        logger.error(
            f"Erro ao resgatar o compartilhamento pelo chat de id: {id_chat}, erro: {e}"
        )
        raise BusinessException(
            f"Erro ao resgatar o compartilhamento pelo chat de id: {id_chat}",
            code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        ) from e


async def atualiza_chat_compartilhamento(
    id_compartilhamento: str, usuario: str, app_origem: str
) -> bool:
    """
    Atualiza o conteúdo do chat pelo id_compartilhamento passado,
    mantendo assim o mesmo link.

    Args:
        id_compartilhamento (str): Id do compartilhamento que se deseja atualizar.
        usuario (str): Usuário dono do compartilhamento.
        app_origem (str): Aplicação de origem da requisição.
    Returns:
        bool: True se o chat foi atualizado com sucesso, False caso contrário.
    """

    if (
        not id_compartilhamento
        or id_compartilhamento.strip() == ""
        or len(id_compartilhamento) > 60
    ):
        raise BusinessException(
            "O id de compartilhamento deve ter entre 1 e 60 caracteres.",
            code=status.HTTP_400_BAD_REQUEST,
        )

    try:
        compartilhamento: CompartilhamentoOut = await retorna_compartilhamento(
            id_compartilhamento, usuario
        )
        chat = await buscar_chat(compartilhamento.chat.id, usuario, app_origem)

        return await CompartilhamentoMongo.atualizar_compartilhamento(
            compartilhamento.id, chat
        )
    except Exception as e:
        logger.error(
            f"Não foi possível atualizar o chat com id de compartilhamento: {id_compartilhamento}, erro: {e}"
        )
        raise BusinessException(
            f"Não foi possível atualizar o chat com id de compartilhamento: {id_compartilhamento}",
            code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        ) from e


async def lista_compartilhados_pelo_usuario(login: str):
    compartilhamentos = await CompartilhamentoMongo.listar_compartilhados_por_usuario(
        login.lower()
    )

    return compartilhamentos


async def exclui_compartilhamento(id_compartilhamento: str, login: str):
    await CompartilhamentoMongo.remover(id_compartilhamento, login.lower())


# async def exclui_compartilhamento_por_chat_id(chat_id: str, login: str):
#     await CompartilhamentoMongo.remover_por_chat_id(chat_id, login.lower())


async def exclui_todos_compartilhamentos_enviados(login: str):
    await CompartilhamentoMongo.remover_todos_enviados(login.lower())


async def assumir_chat(id_compartilhamento: str, login: str, app_origem):
    compartilhamento = await CompartilhamentoMongo.busca_por_id(
        id_compartilhamento, None
    )

    db_elastic = ElasticSearch(
        configs.ELASTIC_LOGIN.get_secret_value(),
        configs.ELASTIC_PASSWORD.get_secret_value(),
        configs.ELASTIC_URL,
        INDICE_ELASTIC,
    )
    data_atual = datetime.now()

    chat = Chat(
        apagado=False,
        data_criacao=data_atual,
        data_ultima_iteracao=data_atual,
        fixado=compartilhamento.chat.fixado,
        usuario=login,
        titulo=compartilhamento.chat.titulo,
        mensagens=[],
        credencial=Credencial(aplicacao_origem="CHATTCU", usuario=login.lower()),
        id_agente=compartilhamento.chat.id_agente,
    )

    chat = await db_elastic.criar_novo_chat(chat)
    logger.info(f"Chat importado: {chat.id}")

    if compartilhamento.arquivos:
        await _process_files(compartilhamento, login)

    logger.info(f"Importanto {len(compartilhamento.chat.mensagens)} mensagens")
    await _process_messages(compartilhamento, chat, db_elastic, data_atual)

    await asyncio.sleep(1)
    return await db_elastic.buscar_chat(
        chat_id=chat.id, login=chat.usuario, app_origem=app_origem
    )


async def _process_files(compartilhamento, login):
    logger.info(f"Importando {len(compartilhamento.arquivos)} arquivos")

    for id_arquivo in compartilhamento.arquivos:
        logger.info(f"id_arquivo => {id_arquivo}")

        if id_arquivo:
            arquivo = await _buscar_e_inserir_arquivo(
                id_arquivo, compartilhamento, login
            )

            await _corrigir_referencias_arquivo(
                compartilhamento, id_arquivo, arquivo.id
            )


async def _buscar_e_inserir_arquivo(id_arquivo, compartilhamento, login):
    arquivo = await UploadMongo.busca_por_id(
        id_arquivo, compartilhamento.chat.usuario.lower(), None
    )

    arquivo.id_pasta_pai = -1
    arquivo.usuario = login.lower()

    try:
        arquivo = await UploadMongo.inserir_arquivo(arquivo, "chat-tcu-playground")
        arquivo = await UploadMongo.alterar_status(
            arquivo=arquivo, status=StatusArquivoEnum.PRONTO, usr=login.lower()
        )
    except MongoException as warn:
        logger.warning(f"Ao importar arquivo compartilhado: {warn}")

        arquivo = await UploadMongo.buscar_arquivo_by_hash(
            nome_blob=arquivo.nome_blob, user=login.lower()
        )

        logger.info(f"Arquivo retornado com o id {arquivo.id}")
    return arquivo


async def _corrigir_referencias_arquivo(compartilhamento, id_arquivo, novo_id_arquivo):
    logger.info("Corrigindo referencia do arquivo nos trechos das mensagens")

    for msg in compartilhamento.chat.mensagens:
        _corrigir_referencias_em_mensagem(msg, id_arquivo, novo_id_arquivo)


def _corrigir_referencias_em_mensagem(msg, id_arquivo, novo_id_arquivo):
    for i, valor in enumerate(msg.arquivos_selecionados):
        if valor == id_arquivo:
            msg.arquivos_selecionados[i] = novo_id_arquivo

    for i, valor in enumerate(msg.arquivos_selecionados_prontos):
        if valor == id_arquivo:
            msg.arquivos_selecionados_prontos[i] = novo_id_arquivo

    for trecho in msg.trechos:
        if trecho.id_arquivo_mongo == id_arquivo:
            logger.info(
                f"Correção da referencia ao arquivo {novo_id_arquivo} no trecho realizada"
            )

            trecho.id_arquivo_mongo = novo_id_arquivo


async def _process_messages(compartilhamento, chat, db_elastic, data_atual):
    regex = r"_(\d+)$"

    for i, msg in enumerate(compartilhamento.chat.mensagens, start=1):
        match = re.search(regex, msg.codigo)
        mensagem = Mensagem(
            chat_id=chat.id,
            arquivos_busca=msg.arquivos_busca,
            arquivos_selecionados=msg.arquivos_selecionados,
            arquivos_selecionados_prontos=msg.arquivos_selecionados_prontos,
            conteudo=msg.conteudo,
            data_envio=data_atual,
            favoritado=msg.favoritado,
            parametro_modelo_llm=msg.parametro_modelo_llm,
            parametro_nome_indice_busca=None,
            parametro_quantidade_trechos_relevantes_busca=None,
            parametro_tipo_busca=None,
            parametro_versao_modelo_llm=None,
            papel=PapelEnum[msg.papel],
            trechos=msg.trechos,
            codigo=(
                f"c_{chat.id}_"
                + f"{data_atual.strftime('%Y%m%d%H%M')}_"
                + f"{match.group(1) if match else i}"
            ),
            especialista_utilizado=msg.especialista_utilizado,
        )
        mensagem = await db_elastic.adicionar_mensagem(chat.id, mensagem)
