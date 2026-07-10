import logging
import sys
import traceback
from typing import List

from bson import ObjectId

from src.decorator.retry import retry
from src.domain.schemas import ChatOut, CompartilhamentoOut, MessageOut
from src.domain.trecho import Trecho, elastic_para_trecho, trecho_para_dict
from src.exceptions import MongoException
from src.infrastructure.env import (
    COLLECTION_NAME_COMPARTILHAMENTOS,
    DB_NAME_COMPARTILHAMENTO,
)
from src.infrastructure.mongo import mongo
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)

COMPARTILHAMENTOS_CHAT = f"{COLLECTION_NAME_COMPARTILHAMENTOS}-chat"
COMPARTILHAMENTOS_MSGS = f"{COLLECTION_NAME_COMPARTILHAMENTOS}-msgs"
COMPARTILHAMENTOS_TRECHOS = f"{COLLECTION_NAME_COMPARTILHAMENTOS}-trechos"

COMPRESS = True


class CompartilhamentoMongo(mongo.Mongo):
    @classmethod
    async def _criar_indice_colecao(cls):
        if cls.db is not None:
            collection = cls.db[cls.collection_name]
            indexes = [
                {"key": {"_id": 1}, "name": "_id_1"},
            ]

            if cls.collection_name == COMPARTILHAMENTOS_CHAT:
                indexes.extend(
                    [
                        {"key": {"usuario": 1}, "name": "idx_usuario"},
                        {"key": {"chat.id_chat": 1}, "name": "idx_chat_id"},
                        # Índice composto para queries de usuário + chat
                        {
                            "key": {"usuario": 1, "chat.id_chat": 1, "st_removido": 1},
                            "name": "idx_usuario_chat_removido",
                        },
                    ]
                )
            elif cls.collection_name == COMPARTILHAMENTOS_MSGS:
                indexes.extend(
                    [
                        {
                            "key": {"_id_chat_compartilhamento": 1},
                            "name": "idx_chat_compartilhamento",
                        },
                        {"key": {"_id_chat": 1}, "name": "idx_chat"},
                        {"key": {"codigo": 1}, "name": "idx_codigo"},
                        {"key": {"_id_mensagem_raiz": 1}, "name": "idx_mensagem_raiz"},
                        # Índice composto para garantir unicidade e performance
                        {
                            "key": {"_id_chat_compartilhamento": 1, "codigo": 1},
                            "name": "idx_chat_comp_codigo",
                        },
                    ]
                )
            elif cls.collection_name == COMPARTILHAMENTOS_TRECHOS:
                indexes.extend(
                    [
                        {
                            "key": {"_id_chat_compartilhamento": 1},
                            "name": "idx_chat_compartilhamento",
                        },
                        {"key": {"_id_chat": 1}, "name": "idx_chat"},
                        {"key": {"codigo_mensagem": 1}, "name": "idx_codigo_mensagem"},
                        # Índice composto para relacionamento
                        {
                            "key": {
                                "_id_chat_compartilhamento": 1,
                                "codigo_mensagem": 1,
                            },
                            "name": "idx_chat_comp_msg",
                        },
                    ]
                )

            await cls.db.command(
                {
                    "customAction": "UpdateCollection",
                    "collection": cls.collection_name,
                    "indexes": indexes,
                }
            )

            logger.info(
                f"Indexes are: {sorted(await collection.index_information())}\n"
            )
        else:
            raise MongoException(
                f"Falha ao criar indice da collection {cls.collection_name}!"
            )

    @classmethod
    @retry()
    async def __parse_result_to_mensagem(cls, result):
        trechos = await cls.buscar_trechos_por_codigo_mensagem(result["codigo"])

        conteudo = str(result["conteudo"]).strip()

        if result.get("st_dividido", False) and result.get("trecho", -1) == 0:
            chunks = cls._listar(
                {"_id_mensagem_raiz": result["_id"]},
                DB_NAME_COMPARTILHAMENTO,
                COMPARTILHAMENTOS_MSGS,
            )

            conteudo += " ".join(
                [str(chunk["conteudo"]).strip() for chunk in await chunks]
            )

        mensagem = MessageOut(
            codigo=result["codigo"],
            papel=result["papel"],
            conteudo=conteudo,
            arquivos_busca=str(result["arquivos_busca"])
            if result.get("arquivos_busca")
            else "",
            arquivos_selecionados=result["arquivos_selecionados"],
            arquivos_selecionados_prontos=result["arquivos_selecionados_prontos"],
            trechos=trechos,
            especialista_utilizado=(
                result["especialista_utilizado"]
                if "especialista_utilizado" in result
                else None
            ),
            parametro_modelo_llm=(
                str(result["parametro_modelo_llm"])
                if result.get("parametro_modelo_llm")
                else None
            ),
            imagens=(result["imagens"]) if "imagens" in result else [],
            pecas_processo=(
                [
                    {
                        "codigo": peca["codigo"],
                        "numero_ordem_peca": peca["numero_ordem_peca"],
                        "tipo_documento": peca["tipo_documento"],
                        "tipo_documento_equivalente": peca[
                            "tipo_documento_equivalente"
                        ],
                        "assunto": peca["assunto"],
                        "data_hora_juntada": peca["data_hora_juntada"],
                        "selecionado": peca["selecionado"],
                    }
                    for peca in result["pecas_processo"]
                ]
                if "pecas_processo" in result and result["pecas_processo"]
                else []
            ),
            feedback="",
            favoritado=False,
        )

        return mensagem

    @classmethod
    async def __parse_result_to_compartilhamento(
        cls, result, incluir_mensagens: bool = True
    ):
        mensagens = []

        if incluir_mensagens:
            mensagens = await cls.buscar_mensagens_por_compatilhamento_id(
                str(result["_id"])
            )

        compartilhamento = CompartilhamentoOut(
            id=str(result["_id"]),
            arquivos=result["arquivos"],
            data_compartilhamento=(
                result["data_compartilhamento"].isoformat()
                if "data_compartilhamento" in result
                and result["data_compartilhamento"]
                and hasattr(result["data_compartilhamento"], "isoformat")
                else str(result["data_compartilhamento"])
                if "data_compartilhamento" in result and result["data_compartilhamento"]
                else None
            ),
            st_removido=result["st_removido"],
            usuario=result["usuario"],
            chat=ChatOut(
                id=result["chat"]["id_chat"],
                titulo=result["chat"]["titulo"],
                usuario=result["chat"]["usuario"],
                fixado=False,
                arquivado=False,
                mensagens=mensagens,
                id_agente=(
                    result["chat"]["id_agente"]
                    if "id_agente" in result["chat"]
                    else None
                ),
            ),
        )
        return compartilhamento

    @classmethod
    async def __quebrar_em_trechos(
        cls, conteudo: str, tamanho_max_mb: float
    ) -> List[str]:
        palavras = conteudo.split()
        trechos = []
        trecho_atual = ""
        tamanho_max_bytes = tamanho_max_mb * 1024 * 1024

        for palavra in palavras:
            if sys.getsizeof(trecho_atual + " " + palavra) <= tamanho_max_bytes:
                trecho_atual += (" " if trecho_atual else "") + palavra
            else:
                if trecho_atual:
                    trechos.append(trecho_atual)
                trecho_atual = palavra

        if trecho_atual:
            trechos.append(trecho_atual)

        return trechos

    @classmethod
    async def __inserir_trechos_mensagens(
        cls, trechos: list, mensagem_raiz: dict, inserted_ids: list
    ):
        logger.info(
            Bcolors.string_bold_pink(
                f"Inserindo {len(trechos) - 1} trechos da mensagem dividida..."
            )
        )

        for idx, trecho in enumerate(trechos[1:], start=2):
            nova_msg = mensagem_raiz.copy()

            try:
                del nova_msg["_id"]
            except KeyError:
                pass

            nova_msg["codigo"] = f"{mensagem_raiz['codigo']}_part{idx}"
            nova_msg["conteudo"] = trecho
            nova_msg["trecho"] = idx
            nova_msg["_id_mensagem_raiz"] = mensagem_raiz["_id"]

            result = await cls.inserir_um(
                nova_msg, DB_NAME_COMPARTILHAMENTO, COMPARTILHAMENTOS_MSGS
            )
            id_nova_msg = str(result.inserted_id)

            logger.info(
                Bcolors.string_bold_green(
                    f"Mensagem dividida inserida no Mongo com _id {id_nova_msg}!"
                )
            )

            inserted_ids.append(id_nova_msg)

    @classmethod
    async def __inserir_mensagens(cls, mensagens: list, inserted_ids: list):
        logger.info(
            Bcolors.string_bold_pink(
                f"Inserindo {len(mensagens)} mensagens do compartilhamento..."
            )
        )

        for msg in mensagens:
            tamanho_msg_mb = sys.getsizeof(msg["conteudo"]) / (1024 * 1024)

            trechos = []
            if tamanho_msg_mb > 1.5:
                trechos = await cls.__quebrar_em_trechos(msg["conteudo"], 1.5)

                msg["conteudo"] = trechos[0]
                msg["st_dividido"] = True
                msg["total_trechos"] = len(trechos)
                msg["trecho"] = 1
            else:
                msg["st_dividido"] = False
                msg["total_trechos"] = 1
                msg["trecho"] = 1

            result = await cls.inserir_um(
                msg, DB_NAME_COMPARTILHAMENTO, COMPARTILHAMENTOS_MSGS
            )
            id_msg = str(result.inserted_id)

            if trechos:
                logger.info(
                    Bcolors.string_bold_blue(
                        f"Mensagem grande dividida em {len(trechos)} trechos."
                    )
                )
                await cls.__inserir_trechos_mensagens(trechos, msg, inserted_ids)

            inserted_ids.append(id_msg)

        logger.info(
            Bcolors.string_bold_green(
                f"Mensagens do compartilhamento inseridas no Mongo com _ids {', '.join(inserted_ids)}!"
            )
        )

    @classmethod
    async def __inserir_trechos(cls, trechos: list, inserted_ids: list):
        for trecho in trechos:
            result = await cls.inserir_um(
                trecho, DB_NAME_COMPARTILHAMENTO, COMPARTILHAMENTOS_TRECHOS
            )

            inserted_ids.append(str(result.inserted_id))

        logger.info(
            Bcolors.string_bold_green(
                f"Trechos da mensagem inseridos no Mongo com _ids {', '.join(inserted_ids)}!"
            )
        )

    # @classmethod
    # async def __rolback_manual_insercao(
    #     cls, ids_mensagens: list, ids_trechos: list, id_chat_compartilhamento: ObjectId
    # ):
    #     try:
    #         if ids_trechos:
    #             collection_trechos_compartilhados = await cls.get_collection(
    #                 DB_NAME_COMPARTILHAMENTO, COMPARTILHAMENTOS_TRECHOS
    #             )
    #             await collection_trechos_compartilhados.delete_many(
    #                 {"_id_chat_compartilhamento": id_chat_compartilhamento}
    #             )
    #             logger.info(
    #                 f"Rollback: Trechos do compartilhamento removidos: {ids_trechos}"
    #             )

    #         if ids_mensagens:
    #             collection_msgs_compartilhados = await cls.get_collection(
    #                 DB_NAME_COMPARTILHAMENTO, COMPARTILHAMENTOS_MSGS
    #             )
    #             await collection_msgs_compartilhados.delete_many(
    #                 {"_id_chat_compartilhamento": id_chat_compartilhamento}
    #             )
    #             logger.info(
    #                 f"Rollback: Mensagens do compartilhamento removidas: {ids_mensagens}"
    #             )

    #         if id_chat_compartilhamento:
    #             collection_chat_compartilhados = await cls.get_collection(
    #                 DB_NAME_COMPARTILHAMENTO, COMPARTILHAMENTOS_CHAT
    #             )
    #             await collection_chat_compartilhados.delete_one(
    #                 {"_id": id_chat_compartilhamento}
    #             )
    #             logger.info(
    #                 f"Rollback: Compartilhamento com _id {id_chat_compartilhamento} removido."
    #             )
    #     except Exception as exp:
    #         logger.error(f"Erro durante o rollback manual: {exp}")

    @classmethod
    async def inserir_compartilhamento(
        cls, compartilhamento: CompartilhamentoOut
    ) -> CompartilhamentoOut:
        result_chat = None

        ids_mensagens = []
        ids_trechos = []

        try:
            chat = {
                "usuario": compartilhamento.usuario.lower(),
                "st_removido": compartilhamento.st_removido,
                "data_compartilhamento": compartilhamento.data_compartilhamento,
                "arquivos": compartilhamento.arquivos,
                "chat": {
                    "id_chat": compartilhamento.chat.id,
                    "titulo": compartilhamento.chat.titulo,
                    "usuario": compartilhamento.chat.usuario,
                    "apagado": False,
                    "fixado": False,
                    "id_agente": compartilhamento.chat.id_agente,
                },
            }

            result_chat = await cls.inserir_um(
                chat, DB_NAME_COMPARTILHAMENTO, COMPARTILHAMENTOS_CHAT
            )

            logger.info(
                Bcolors.string_bold_green(
                    f"Compartilhamento inserido no Mongo com _id {result_chat.inserted_id}!"
                )
            )

            compartilhamento.id = str(result_chat.inserted_id)
            compartilhamento.data_compartilhamento = None

            mensagens = []
            trechos = []

            for msg in compartilhamento.chat.mensagens:
                mensagens.append(
                    {
                        "_id_chat_compartilhamento": result_chat.inserted_id,
                        "_id_chat": compartilhamento.chat.id,
                        "codigo": msg.codigo,
                        "papel": msg.papel,
                        "conteudo": msg.conteudo,
                        "arquivos_busca": msg.arquivos_busca,
                        "arquivos_selecionados": msg.arquivos_selecionados,
                        "arquivos_selecionados_prontos": msg.arquivos_selecionados_prontos,
                        "especialista_utilizado": msg.especialista_utilizado,
                        "parametro_modelo_llm": msg.parametro_modelo_llm,
                        "imagens": msg.imagens,
                        "pecas_processo": (
                            [
                                {
                                    "codigo": peca.codigo,
                                    "numero_ordem_peca": peca.numero_ordem_peca,
                                    "tipo_documento": peca.tipo_documento,
                                    "tipo_documento_equivalente": peca.tipo_documento_equivalente,
                                    "assunto": peca.assunto,
                                    "data_hora_juntada": peca.data_hora_juntada,
                                    "selecionado": peca.selecionado,
                                }
                                for peca in msg.pecas_processo
                            ]
                            if hasattr(msg, "pecas_processo") and msg.pecas_processo
                            else []
                        ),
                    }
                )

                if msg.trechos:
                    for trecho in msg.trechos:
                        trecho_dict = trecho_para_dict(trecho)

                        trecho_dict["_id_chat_compartilhamento"] = (
                            result_chat.inserted_id
                        )
                        trecho_dict["_id_chat"] = compartilhamento.chat.id
                        trecho_dict["codigo_mensagem"] = msg.codigo

                        trechos.append(trecho_dict)

            if mensagens:
                await cls.__inserir_mensagens(mensagens, ids_mensagens)

            if trechos:
                await cls.__inserir_trechos(trechos, ids_trechos)

            # Commit implícito ao sair do bloco
            logger.info(
                Bcolors.string_bold_green(
                    f"Transação concluída com sucesso para compartilhamento {compartilhamento.id}"
                )
            )

            return compartilhamento

        except Exception as exp:
            logger.error(
                Bcolors.string_bold_red(f"Erro na transação de inserção: {exp}")
            )
            traceback.print_exc()

            # Rollback manual
            # Bcolors.print_bold_red("Iniciando rollback manual...")

            # if ids_mensagens and result_chat:
            #     print(f"ids_mensagens: {ids_mensagens}")
            #     print(f"result_chat: {result_chat.inserted_id}")

            #     await cls.__rolback_manual_insercao(
            #         ids_mensagens, ids_trechos, result_chat.inserted_id
            #     )

            raise exp

    @classmethod
    async def atualizar_compartilhamento(
        cls, compartilhamento_id: str, novo_chat: ChatOut
    ) -> bool:
        """
        Atualiza o conteúdo do chat pelo id_compartilhamento passado,
        mantendo assim o mesmo link.

        :param compartilhamento_id: ID do compartilhamento a ser atualizado.
        :param novo_chat: Novo objeto ChatOut com os dados atualizados.
        :return: True se a atualização foi bem-sucedida, False caso contrário.
        """

        ids_mensagens = []
        ids_trechos = []

        # @TODO: atualizar a data de compartilhamento?

        try:
            query = {"_id": ObjectId(compartilhamento_id)}

            update_chat = {
                "$set": {
                    "chat": {
                        "id_chat": novo_chat.id,
                        "titulo": novo_chat.titulo,
                        "usuario": novo_chat.usuario,
                        "fixado": novo_chat.fixado,
                        "id_agente": novo_chat.id_agente,
                    }
                }
            }

            # Atualizar o documento principal
            result = await cls.atualizar_um(
                query,
                update_chat,
                DB_NAME_COMPARTILHAMENTO,
                COMPARTILHAMENTOS_CHAT,
            )

            if result.matched_count == 0:
                raise MongoException(
                    f"Compartilhamento não encontrado: {compartilhamento_id}"
                )

            # Remover mensagens e trechos antigos
            mensagens = await cls._listar(
                {"_id_chat_compartilhamento": ObjectId(compartilhamento_id)},
                DB_NAME_COMPARTILHAMENTO,
                COMPARTILHAMENTOS_MSGS,
            )

            qtd_msg_sucessos = 0
            qtd_trecho_sucessos = 0
            for msg in mensagens:
                resultado = await cls.deletar_um(
                    {"_id": msg["_id"]},
                    DB_NAME_COMPARTILHAMENTO,
                    COMPARTILHAMENTOS_MSGS,
                )

                if resultado.deleted_count > 0:
                    logger.info(f"Mensagem com _id {msg['_id']} apagada com sucesso!")
                    qtd_msg_sucessos += 1
                else:
                    logger.error(
                        Bcolors.string_bold_red(
                            f"Falha ao apagar a mensagem com _id {msg['_id']}!"
                        )
                    )

                trechos = await cls._listar(
                    {"codigo_mensagem": msg["codigo"]},
                    DB_NAME_COMPARTILHAMENTO,
                    COMPARTILHAMENTOS_TRECHOS,
                )

                for trecho in trechos:
                    resultado_trecho = await cls.deletar_um(
                        {"_id": trecho["_id"]},
                        DB_NAME_COMPARTILHAMENTO,
                        COMPARTILHAMENTOS_TRECHOS,
                    )

                    if resultado_trecho.deleted_count > 0:
                        logger.info(
                            f"Trecho com _id {trecho['_id']} apagado com sucesso!"
                        )
                        qtd_trecho_sucessos += 1
                    else:
                        logger.error(
                            Bcolors.string_bold_red(
                                f"Falha ao apagar o trecho com _id {trecho['_id']}!"
                            )
                        )

                if qtd_trecho_sucessos < len(trechos):
                    logger.warning(
                        Bcolors.string_with_color(
                            Bcolors.WARNING,
                            f"Nem todos os trechos ({qtd_trecho_sucessos}/{len(trechos)}) foram apagados para a mensagem com _id {msg['_id']}",
                        )
                    )

            if qtd_msg_sucessos < len(mensagens):
                logger.warning(
                    Bcolors.string_with_color(
                        Bcolors.WARNING,
                        f"Nem todas as mensagens ({qtd_msg_sucessos}/{len(mensagens)}) foram apagadas para o compartilhamento com _id {compartilhamento_id}",
                    )
                )

                raise MongoException(
                    f"Nem todas as mensagens ({qtd_msg_sucessos}/{len(mensagens)}) foram apagadas para o compartilhamento com _id {compartilhamento_id}"
                )

            mensagens = []
            trechos = []

            for msg in novo_chat.mensagens:
                mensagens.append(
                    {
                        "_id_chat_compartilhamento": ObjectId(compartilhamento_id),
                        "_id_chat": novo_chat.id,
                        "codigo": msg.codigo,
                        "papel": msg.papel,
                        "conteudo": msg.conteudo,
                        "arquivos_busca": msg.arquivos_busca,
                        "arquivos_selecionados": msg.arquivos_selecionados,
                        "arquivos_selecionados_prontos": msg.arquivos_selecionados_prontos,
                        "especialista_utilizado": msg.especialista_utilizado,
                        "parametro_modelo_llm": msg.parametro_modelo_llm,
                        "imagens": msg.imagens,
                        "pecas_processo": (
                            [
                                {
                                    "codigo": peca.codigo,
                                    "numero_ordem_peca": peca.numero_ordem_peca,
                                    "tipo_documento": peca.tipo_documento,
                                    "tipo_documento_equivalente": peca.tipo_documento_equivalente,
                                    "assunto": peca.assunto,
                                    "data_hora_juntada": peca.data_hora_juntada,
                                    "selecionado": peca.selecionado,
                                }
                                for peca in msg.pecas_processo
                            ]
                            if hasattr(msg, "pecas_processo") and msg.pecas_processo
                            else []
                        ),
                    }
                )

                if msg.trechos:
                    for trecho in msg.trechos:
                        trecho_dict = trecho_para_dict(trecho)
                        trecho_dict["_id_chat_compartilhamento"] = ObjectId(
                            compartilhamento_id
                        )
                        trecho_dict["_id_chat"] = novo_chat.id
                        trecho_dict["codigo_mensagem"] = msg.codigo

                        trechos.append(trecho_dict)

            if mensagens:
                await cls.__inserir_mensagens(mensagens, ids_mensagens)

            if trechos:
                await cls.__inserir_trechos(trechos, ids_trechos)

            if result.modified_count > 0:
                logger.info(
                    Bcolors.string_bold_green(
                        f"Compartilhamento com _id {compartilhamento_id} atualizado com sucesso!"
                    )
                )
            else:
                logger.warning(
                    Bcolors.string_with_bold_color(
                        Bcolors.WARNING,
                        f"Recurso já está atualizado para _id {compartilhamento_id}",
                    )
                )

            return True
        except MongoException as mongo_exp:
            raise mongo_exp
        except Exception as exp:
            raise exp

    @classmethod
    # @retry()
    async def busca_por_id(cls, object_id: str, usr: str) -> CompartilhamentoOut | None:
        query = {"_id": ObjectId(object_id), "st_removido": False}

        result = await cls._busca_um(
            query, DB_NAME_COMPARTILHAMENTO, COMPARTILHAMENTOS_CHAT
        )

        compartilhamento = await cls.__parse_result_to_compartilhamento(result)

        return compartilhamento

    @classmethod
    async def busca_por_chat_id(
        cls, chat_id: str, usr: str
    ) -> CompartilhamentoOut | None:
        compartilhamento = None

        try:
            query = {"chat.id_chat": chat_id, "usuario": usr, "st_removido": False}

            result = await cls._busca_um(
                query, DB_NAME_COMPARTILHAMENTO, COMPARTILHAMENTOS_CHAT
            )

            if result:
                compartilhamento = await cls.__parse_result_to_compartilhamento(result)
        except Exception as exp:
            logger.error(exp)
            traceback.print_exc()

        return compartilhamento

    @classmethod
    @retry()
    async def buscar_mensagens_por_compatilhamento_id(
        cls, compartilhamento_id: str
    ) -> List[MessageOut] | None:
        query = {"_id_chat_compartilhamento": ObjectId(compartilhamento_id)}

        resultados = await cls._listar(
            query, DB_NAME_COMPARTILHAMENTO, COMPARTILHAMENTOS_MSGS
        )

        retorno = [
            await cls.__parse_result_to_mensagem(result)
            for result in resultados
            if result.get("trecho", 0) == 1
        ]

        return retorno

    @classmethod
    @retry()
    async def buscar_trechos_por_codigo_mensagem(
        cls, codigo_mensagem: str
    ) -> List[Trecho] | None:
        query = {"codigo_mensagem": codigo_mensagem}

        resultados = await cls._listar(
            query, DB_NAME_COMPARTILHAMENTO, COMPARTILHAMENTOS_TRECHOS
        )

        retorno = [elastic_para_trecho(dado) for dado in resultados]

        return retorno

    @classmethod
    @retry()
    async def listar_compartilhados_por_usuario(
        cls, usr: str
    ) -> List[CompartilhamentoOut] | None:
        query = {"usuario": usr.lower(), "st_removido": False}

        resultados = await cls._listar(
            query, DB_NAME_COMPARTILHAMENTO, COMPARTILHAMENTOS_CHAT
        )

        retorno = [
            await cls.__parse_result_to_compartilhamento(
                result, incluir_mensagens=False
            )
            for result in resultados
        ]

        logger.info(
            Bcolors.string_bold_green(
                f"{len(retorno)} compartilhamentos encontrados para o usuário {usr}.\n"
            )
        )

        return retorno

    @classmethod
    @retry()
    async def listar_tudo(
        cls,
    ) -> List[CompartilhamentoOut] | None:
        query = {"st_removido": False}

        resultados = await cls._listar(
            query, DB_NAME_COMPARTILHAMENTO, COMPARTILHAMENTOS_CHAT
        )

        retorno = [
            await cls.__parse_result_to_compartilhamento(result)
            for result in resultados
        ]

        return retorno

    @classmethod
    @retry()
    async def remover(cls, object_id: str, usr: str):
        try:
            logger.info(f"Definindo compartilhamento ({object_id}) como removido")

            collection = await cls.get_collection(
                DB_NAME_COMPARTILHAMENTO, COMPARTILHAMENTOS_CHAT
            )

            result = await collection.update_one(
                {"_id": ObjectId(object_id), "usuario": usr.lower()},
                {"$set": {"st_removido": True}},
            )

            logger.info(result)
        except Exception as exp:
            logger.error(exp)
            traceback.print_exc()

    @classmethod
    @retry()
    async def remover_por_chat_id(cls, chat_id: str, usr: str):
        try:
            logger.info(f"Definindo compartilhamento ({chat_id}) como removido")

            collection = await cls.get_collection(
                DB_NAME_COMPARTILHAMENTO, COMPARTILHAMENTOS_CHAT
            )

            result = await collection.update_many(
                {"chat.id_chat": chat_id, "usuario": usr.lower()},
                {"$set": {"st_removido": True}},
            )

            logger.info(result)
        except Exception as exp:
            logger.error(exp)
            traceback.print_exc()

    @classmethod
    @retry()
    async def remover_todos_enviados(cls, usr: str):
        try:
            logger.info("Definindo compartilhamentos enviados como removido")

            collection = await cls.get_collection(
                DB_NAME_COMPARTILHAMENTO, COMPARTILHAMENTOS_CHAT
            )

            result = await collection.update_many(
                {"usuario": usr.lower(), "st_removido": False},
                {"$set": {"st_removido": True}},
            )

            logger.info(result)
        except Exception as exp:
            logger.error(exp)
            traceback.print_exc()

    @classmethod
    @retry()
    async def remover_todos_enviados_por_chats_ids(cls, usr: str, ids_chats: List[str]):
        try:
            logger.info("Definindo compartilhamentos enviados como removido")

            collection = await cls.get_collection(
                DB_NAME_COMPARTILHAMENTO, COMPARTILHAMENTOS_CHAT
            )

            filtro = {
                "usuario": usr.lower(),
                "st_removido": False,
                "chat.id_chat": {"$in": ids_chats},
            }

            logger.info(filtro)

            result = await collection.update_many(
                filtro,
                {"$set": {"st_removido": True}},
            )

            logger.info(result)
        except Exception as exp:
            logger.error(exp)
            traceback.print_exc()
