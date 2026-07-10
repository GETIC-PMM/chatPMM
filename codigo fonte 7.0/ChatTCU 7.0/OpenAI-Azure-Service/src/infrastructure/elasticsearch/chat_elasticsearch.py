import json
import logging
import traceback
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List

from fastapi import HTTPException

from src.domain.chat import Chat, elastic_para_chat_dict
from src.domain.schemas import FiltrosChat, PaginatedChatsResponse
from src.exceptions import ElasticException

logger = logging.getLogger(__name__)


class ChatElasticSearch(ABC):
    @abstractmethod
    async def elasticsearch_query(
        self, tipo_query, query, req_tipo="get", query_string=None
    ):
        pass

    @abstractmethod
    async def insert_ou_update_campo(self, id, objeto_dict):
        pass

    async def criar_novo_chat(self, chat: Chat):
        novo_chat = {
            "chat": {
                "usuario": chat.usuario.upper(),
                "titulo": chat.titulo,
                "data_criacao": chat.data_criacao.strftime("%Y-%m-%d %H:%M:%S"),
                "data_ultima_iteracao": chat.data_ultima_iteracao.strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "data_atualizacao_conteudo": chat.data_criacao.strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "id_agente": chat.id_agente,
                "fixado": False,
                "apagado": False,
                "arquivado": False,
                "credencial": {
                    "aplicacao_origem": chat.credencial.aplicacao_origem.upper(),
                    "usuario": chat.credencial.usuario.upper(),
                },
                "thread_id_checkpoint": chat.thread_id_checkpoint
                if chat.thread_id_checkpoint
                else None,
            },
            "mensagens": [],
        }

        resultado = await self.elasticsearch_query(
            "_doc", json.dumps(novo_chat), "post"
        )

        novo_chat_id = resultado["_id"]

        logger.info(f"Novo chat inserido com sucesso! ID: {novo_chat_id}")

        chat.id = novo_chat_id

        return chat

    async def buscar_chat(self, chat_id: str, login: str, app_origem: List[str]):
        """Busca um chat no Elasticsearch e verifica se o usuário tem acesso."""
        try:
            filtros_origem = self.criar_filtros_origem(app_origem)
            query = {
                "query": {
                    "bool": {
                        "must": [
                            {"match": {"_id": chat_id}},
                            {"match": {"chat.usuario": login.upper()}},
                        ],
                        "filter": [{"bool": {"should": filtros_origem}}],
                    }
                }
            }

            logger.info(f"Buscando chat {chat_id} para usuário {login}")

            resultado = await self.elasticsearch_query("_search", json.dumps(query))

            if not resultado or not resultado.get("hits", {}).get("hits", []):
                logger.warning(
                    f"Usuário {login} não tem permissão de acesso ao chat {chat_id} ou chat não existe."
                )
                raise HTTPException(
                    status_code=400,
                    detail="Usuário não tem permissão de acesso ao chat ou chat não existe.",
                )

            chat_data = resultado["hits"]["hits"][0].get("_source", {})
            raciocinio = chat_data.get("raciocinio", None)

            if raciocinio is not None:
                logger.info(f"Raciocínio encontrado: {raciocinio}")
            else:
                logger.warning(f"Raciocínio não encontrado para o chat {chat_id}")

            if chat_data.get("chat", {}).get("apagado", False):
                logger.warning(f"Chat {chat_id} foi apagado.")
                raise HTTPException(status_code=400, detail="Esse chat foi apagado!")

            chat = await elastic_para_chat_dict(
                resultado["hits"]["hits"][0], com_mensagem=True
            )

            return chat

        except HTTPException as e:
            raise e

        except Exception as e:
            logger.error(f"Erro ao buscar chat {chat_id} para usuário {login}: {e}")
            raise HTTPException(status_code=500, detail="Erro ao buscar chat.") from e

    async def renomear(
        self,
        chat_id: str,
        novo_titulo: str,
        usuario: str,
        app_origem: List[str],
        query_string: str = None,
    ):
        filtros_origem = self.criar_filtros_origem(app_origem)
        query = {
            "script": {
                "source": "ctx._source.chat.titulo = params.titulo",
                "lang": "painless",
                "params": {
                    "titulo": novo_titulo,
                },
            },
            "query": {
                "bool": {
                    "must": [
                        {"match": {"chat.usuario": usuario.upper()}},
                        {"match": {"chat.apagado": False}},
                        {"match": {"_id": chat_id}},
                    ],
                    "filter": [{"bool": {"should": filtros_origem}}],
                }
            },
        }

        resultado = await self.elasticsearch_query(
            "_doc/_update_by_query",
            json.dumps(query),
            req_tipo="post",
            query_string=query_string,
        )

        # Verificar resultado e tratar a resposta conforme necessário
        if "updated" in resultado:
            # total_atualizacoes = resultado["updated"]

            logger.info(
                f"""O chat {chat_id} do {usuario}, foi renomeado com sucesso."""
            )
        else:
            logger.error(
                f"""A atualização do campo 'titulo'
                para o chat {chat_id} do usuário {usuario} falhou."""
            )

            print(resultado)

            raise ElasticException("Erro ao renomear Chat.")
        return resultado

    async def apagar_todos(
        self, usuario: str, app_origem: List[str], chatids: List[str]
    ):
        filtros_origem = self.criar_filtros_origem(app_origem)
        query = {
            "script": {
                "source": (
                    "ctx._source.chat.apagado = params.apagado; "
                    + "ctx._source.chat.data_ultima_iteracao = params.data_ultima_iteracao"
                ),
                "lang": "painless",
                "params": {
                    "apagado": True,
                    "data_ultima_iteracao": (datetime.now()).strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                },
            },
            "query": {
                "bool": {
                    "must": [
                        {"match": {"chat.usuario": usuario.upper()}},
                        {"term": {"chat.apagado": False}},
                        {"terms": {"_id": chatids}},
                    ],
                    "filter": [{"bool": {"should": filtros_origem}}],
                }
            },
        }

        resultado = await self.elasticsearch_query(
            "_doc/_update_by_query", json.dumps(query), req_tipo="post"
        )

        # Verificar resultado e tratar a resposta conforme necessário
        if "updated" in resultado:
            total_atualizacoes = resultado["updated"]

            logger.info(
                f"""{total_atualizacoes} chats do {usuario},
                foram atualizados como apagados com sucesso."""
            )
        else:
            logger.error(
                f"""A atualização do campo 'apagado'
                para todos os chats do usuário {usuario} falhou."""
            )

            raise ElasticException("Erro ao apagar histórico.")

        return resultado

    async def alterna_fixar_chats_por_ids(
        self,
        usuario: str,
        app_origem: List[str],
        fixar: bool,
        chatids: List[str],
        query_string: str = None,
    ):
        filtros_origem = self.criar_filtros_origem(app_origem)

        query = {
            "script": {
                "source": (
                    "ctx._source.chat.fixado = params.fixado; "
                    + "ctx._source.chat.data_ultima_iteracao = params.data_ultima_iteracao"
                ),
                "lang": "painless",
                "params": {
                    "data_ultima_iteracao": (datetime.now()).strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                    "fixado": fixar,
                },
            },
            "query": {
                "bool": {
                    "must": [
                        {"match": {"chat.usuario": usuario.upper()}},
                        {"term": {"chat.fixado": (not fixar)}},
                        {"term": {"chat.arquivado": False}},
                        {"terms": {"_id": chatids}},
                    ],
                    "filter": [{"bool": {"should": filtros_origem}}],
                }
            },
        }
        try:
            resultado = await self.elasticsearch_query(
                "_doc/_update_by_query",
                json.dumps(query),
                req_tipo="post",
                query_string=query_string,
            )
        except Exception as e:
            logger.error(
                f"Erro ao atualizar fixação dos chats: {e}",
                exc_info=True,
            )
            traceback.print_exc()
            raise ElasticException("Erro ao atualizar fixação dos chats.")

        # Verificar resultado e tratar a resposta conforme necessário
        if "updated" in resultado:
            total_atualizacoes = resultado["updated"]

            logger.info(
                f"""{total_atualizacoes} chats do {usuario},
                foram atualizados como desafixados com sucesso."""
            )
        else:
            logger.error(
                f"""A atualização do campo 'fixado'
                para todos os chats do usuário {usuario} falhou."""
            )

            raise ElasticException("Erro ao desafixar chats.")

        return resultado

    async def alterna_arquivar_chats_por_ids(
        self, usuario: str, app_origem: List[str], arquivar: bool, chatids: List[str]
    ):
        filtros_origem = self.criar_filtros_origem(app_origem)

        query = {
            "script": {
                "source": (
                    "ctx._source.chat.arquivado = params.arquivado; "
                    + "ctx._source.chat.data_ultima_iteracao = params.data_ultima_iteracao"
                ),
                "lang": "painless",
                "params": {
                    "data_ultima_iteracao": (datetime.now()).strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                    "arquivado": arquivar,
                },
            },
            "query": {
                "bool": {
                    "must": [
                        {"match": {"chat.usuario": usuario.upper()}},
                        {"term": {"chat.arquivado": (not arquivar)}},
                        {"terms": {"_id": chatids}},
                    ],
                    "filter": [{"bool": {"should": filtros_origem}}],
                }
            },
        }

        resultado = await self.elasticsearch_query(
            "_doc/_update_by_query", json.dumps(query), req_tipo="post"
        )

        # Verificar resultado e tratar a resposta conforme necessário
        if "updated" in resultado:
            total_atualizacoes = resultado["updated"]

            logger.info(
                f"""{total_atualizacoes} chats do {usuario},
                foram atualizados como desarquivado com sucesso."""
            )
        else:
            logger.error(
                f"""A atualização do campo 'arquivado'
                para todos os chats do usuário {usuario} falhou."""
            )

            raise ElasticException("Erro ao desarquivar chats.")

        return resultado

    def criar_filtros_origem(self, app_origem):
        filtros = [
            {"match": {"chat.credencial.aplicacao_origem": app.upper()}}
            for app in app_origem
        ]

        filtros.append({"match": {"chat.credencial.aplicacao_origem": "CHATTCU"}})
        return filtros

    async def listar_chats_paginado(
        self,
        login: str,
        app_origem: List[str],
        com_msgs: bool,
        filtros: FiltrosChat,
    ) -> PaginatedChatsResponse:
        filtros_origem = self.criar_filtros_origem(app_origem)

        sort_query = (
            [{"chat.data_atualizacao_conteudo": {"order": "desc"}}]
            if filtros.fixados is False
            and (filtros.arquivados is False or filtros.arquivados is None)
            else [{"chat.data_ultima_iteracao": {"order": "desc"}}]
        )

        query = {
            "query": {
                "bool": {
                    "must": [
                        {"match": {"chat.usuario": login.upper()}},
                        {"term": {"chat.apagado": False}},
                    ],
                    "filter": [{"bool": {"should": filtros_origem}}],
                }
            },
            "sort": sort_query,
        }

        if filtros.page and filtros.per_page:
            start = (filtros.page - 1) * filtros.per_page
            query["from"] = start
            query["size"] = filtros.per_page
        else:
            query["size"] = 10000

        if filtros.fixados is not None:
            query["query"]["bool"]["must"].append(
                {"term": {"chat.fixado": filtros.fixados}}
            )

        if filtros.arquivados is not None:
            query["query"]["bool"]["must"].append(
                {"term": {"chat.arquivado": filtros.arquivados}}
            )

        if filtros.searchText:
            query["query"]["bool"]["must"].append(
                {"match_phrase_prefix": {"chat.titulo": filtros.searchText}}
            )
        chats = []

        resultado = await self.elasticsearch_query("_search", json.dumps(query))

        chats = [
            await elastic_para_chat_dict(chat, com_mensagem=com_msgs)
            for chat in resultado["hits"]["hits"]
        ]
        total_hits = resultado["hits"]["total"]["value"]

        return PaginatedChatsResponse(chats=chats, total=total_hits)

    async def buscar_imagem(self, chat_id: str, msg_id: str, id_imagem: str):
        query = self._build_buscar_imagem_query(chat_id, msg_id, id_imagem)
        resultado = await self.elasticsearch_query("_search", json.dumps(query))
        return self._processar_resultado_imagem(resultado, msg_id, id_imagem)

    def _build_buscar_imagem_query(self, chat_id, msg_id, id_imagem):
        return {
            "_source": ["mensagens.codigo", "mensagens.imagens.id_imagem"],
            "query": {
                "bool": {
                    "must": [
                        {"ids": {"values": [chat_id]}},
                        {
                            "nested": {
                                "path": "mensagens",
                                "query": {
                                    "bool": {
                                        "must": [
                                            {"term": {"mensagens.codigo": msg_id}},
                                            {
                                                "nested": {
                                                    "path": "mensagens.imagens",
                                                    "query": {
                                                        "bool": {
                                                            "must": [
                                                                {
                                                                    "term": {
                                                                        "mensagens.imagens.id_imagem": id_imagem
                                                                    }
                                                                }
                                                            ]
                                                        }
                                                    },
                                                }
                                            },
                                        ]
                                    },
                                },
                            }
                        },
                    ]
                }
            },
        }

    def _processar_resultado_imagem(self, resultado, msg_id, id_imagem):
        try:
            if not resultado.get("hits", {}).get("hits"):
                logger.warning(
                    f"Nenhuma imagem encontrada para o id_imagem: {id_imagem}"
                )
                return None

            imagens_encontradas = self._extrair_imagens(resultado, msg_id, id_imagem)
            logger.info(f"Imagens encontradas: {imagens_encontradas}")
            return imagens_encontradas if imagens_encontradas else None

        except Exception as e:
            logger.error(f"Erro ao processar a resposta do Elasticsearch: {e}")
            return None

    def _extrair_imagens(self, resultado, msg_id, id_imagem):
        imagens_encontradas = []
        for hit in resultado["hits"]["hits"]:
            imagens_encontradas.extend(
                self._extrair_imagens_de_mensagem(hit, msg_id, id_imagem)
            )
        return imagens_encontradas

    def _extrair_imagens_de_mensagem(self, hit, msg_id, id_imagem):
        imagens = []
        for mensagem in hit.get("_source", {}).get("mensagens", []):
            if mensagem.get("codigo") == msg_id:
                for imagem in mensagem.get("imagens", []):
                    logger.info(
                        f"Checking imagem: {imagem.get('id_imagem')} against {id_imagem}"
                    )
                    if imagem.get("id_imagem") == id_imagem:
                        imagens.append(
                            {
                                "chat_id": hit.get("_id"),
                                "mensagem_id": mensagem.get("codigo"),
                                "id_imagem": imagem.get("id_imagem"),
                            }
                        )
        return imagens
