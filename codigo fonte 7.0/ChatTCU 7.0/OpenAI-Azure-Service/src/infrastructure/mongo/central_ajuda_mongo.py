import logging
import math
import traceback
from abc import ABC
from datetime import datetime
from typing import Any, Dict, List, Optional

from src.domain.enum.situacao_enums import SituacaoEnum
from src.exceptions import MongoException
from src.infrastructure.env import (
    COLLECTION_NAME_CENTRAL_AJUDA_SOLICITACOES,
    DB_NAME_USER,
)
from src.infrastructure.mongo import mongo

logger = logging.getLogger(__name__)


class CentralAjudaMongo(mongo.Mongo, ABC):
    @classmethod
    async def _criar_indice_colecao(cls):
        if cls.db is not None:
            collection = cls.db[cls.collection_name]
            try:
                indexes = [
                    {"key": {"_id": 1}, "name": "_id_1"},
                    {"key": {"id": 1}, "name": "id_1"},
                    {"key": {"usuario_id": 1}, "name": "usuario_id_1"},
                    {"key": {"tipo": 1}, "name": "tipo_1"},
                    {"key": {"data_criacao": 1}, "name": "data_criacao_1"},
                ]

                await cls.db.command(
                    {
                        "customAction": "UpdateCollection",
                        "collection": cls.collection_name,
                        "indexes": indexes,
                    }
                )

                index_info = await collection.index_information()

            except Exception as e:
                logger.error(f"Erro ao criar índices: {e}")
                raise MongoException(
                    f"Falha ao criar índices da coleção {cls.collection_name}: {e}"
                )
        else:
            raise MongoException(
                f"Falha ao criar indice da collection {cls.collection_name}!"
            )

    @classmethod
    def _aplicar_filtro_situacao(cls, query: Dict, situacao: SituacaoEnum) -> Dict:
        """
        Traduz o valor de situação para condições MongoDB.
        Espelha a lógica do getSituacaoFromItem no frontend:
          arquivado  → resolvido=True (prioridade máxima)
          bug        → is_critical=True e não resolvido
          melhoria   → melhoria=True e não resolvido e não crítico
          verificado → tem observacoes_equipe e não é crítico, melhoria nem resolvido
          pendente   → sem observacoes, não crítico, não melhoria, não resolvido
        """
        condicoes: List[Dict] = []

        if situacao == SituacaoEnum.ARQUIVADO:
            condicoes = [{"resolvido": True}]

        elif situacao == SituacaoEnum.BUG:
            condicoes = [
                {"is_critical": True},
                {"resolvido": {"$ne": True}},
            ]

        elif situacao == SituacaoEnum.MELHORIA:
            condicoes = [
                {"melhoria": True},
                {"is_critical": {"$ne": True}},
                {"resolvido": {"$ne": True}},
            ]

        elif situacao == SituacaoEnum.VERIFICADO:
            condicoes = [
                {"observacoes_equipe": {"$ne": None}},
                {"is_critical": {"$ne": True}},
                {"melhoria": {"$ne": True}},
                {"resolvido": {"$ne": True}},
            ]

        elif situacao == SituacaoEnum.PENDENTE:
            condicoes = [
                {"is_critical": {"$ne": True}},
                {"melhoria": {"$ne": True}},
                {"resolvido": {"$ne": True}},
                {
                    "$or": [
                        {"observacoes_equipe": {"$in": [None, ""]}},
                        {"observacoes_equipe": {"$exists": False}},
                    ]
                },
            ]

        if condicoes:
            query["$and"] = query.get("$and", []) + condicoes

        return query

    @classmethod
    async def inserir_solicitacao(cls, documento_solicitacao: Dict[str, Any]) -> bool:
        """Insere uma nova solicitação no banco de dados"""
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_CENTRAL_AJUDA_SOLICITACOES
            )
            resultado = await collection.insert_one(documento_solicitacao)

            return True
        except Exception as exp:
            logger.error(f"Erro ao inserir solicitação: {exp}")
            traceback.print_exc()
            return False

    @classmethod
    async def buscar_solicitacao_por_id(
        cls, solicitacao_id: str
    ) -> Optional[Dict[str, Any]]:
        """Busca uma solicitação por ID"""
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_CENTRAL_AJUDA_SOLICITACOES
            )
            documento = await collection.find_one({"id": solicitacao_id})
            if documento:
                documento.pop("_id", None)
                return documento
            return None
        except Exception as exp:
            logger.error(f"Erro ao buscar solicitação por ID: {exp}")
            traceback.print_exc()
            return None

    @classmethod
    async def buscar_solicitacoes_por_usuario(
        cls, usuario_id: str, pagina: int = 1, por_pagina: int = 20
    ) -> Dict[str, Any]:
        """Busca solicitações de um usuário com paginação"""
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_CENTRAL_AJUDA_SOLICITACOES
            )

            filtro = {"usuario_id": usuario_id}
            total = await collection.count_documents(filtro)
            total_paginas = math.ceil(total / por_pagina) if total > 0 else 0
            skip = (pagina - 1) * por_pagina

            cursor = collection.find(filtro).skip(skip).limit(por_pagina)
            solicitacoes = await cursor.to_list(length=None)

            for solicitacao in solicitacoes:
                solicitacao.pop("_id", None)

            return {
                "solicitacoes": solicitacoes,
                "total": total,
                "pagina": pagina,
                "por_pagina": por_pagina,
                "total_paginas": total_paginas,
            }
        except Exception as exp:
            logger.error(f"Erro ao buscar solicitações por usuário: {exp}")
            traceback.print_exc()
            return {
                "solicitacoes": [],
                "total": 0,
                "pagina": pagina,
                "por_pagina": por_pagina,
                "total_paginas": 0,
            }

    @classmethod
    async def listar_solicitacoes(cls, filtros: Any) -> Dict[str, Any]:
        """Lista solicitações com filtros e paginação"""
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_CENTRAL_AJUDA_SOLICITACOES
            )

            query: Dict[str, Any] = {}

            if filtros.tipo:
                query["tipo"] = filtros.tipo

            if filtros.situacao:
                query = cls._aplicar_filtro_situacao(query, filtros.situacao)
            else:
                # Sem filtro de situação: exclui arquivados da listagem principal
                query["$and"] = query.get("$and", []) + [{"resolvido": {"$ne": True}}]

            if filtros.texto_pesquisa:
                query["$or"] = [
                    {"descricao": {"$regex": filtros.texto_pesquisa, "$options": "i"}},
                    {
                        "usuario_nome": {
                            "$regex": filtros.texto_pesquisa,
                            "$options": "i",
                        }
                    },
                ]

            if filtros.data_inicio or filtros.data_fim:
                query["data_criacao"] = {}
                if filtros.data_inicio:
                    query["data_criacao"]["$gte"] = (
                        f"{filtros.data_inicio}T00:00:00.000Z"
                    )
                if filtros.data_fim:
                    query["data_criacao"]["$lte"] = f"{filtros.data_fim}T23:59:59.999Z"

            total = await collection.count_documents(query)
            total_paginas = math.ceil(total / filtros.por_pagina) if total > 0 else 0
            skip = (filtros.pagina - 1) * filtros.por_pagina

            campo_ordenacao = filtros.ordenar_por or "data_criacao"
            direcao_ordenacao = -1 if filtros.ordem == "desc" else 1

            campos_validos = ["id", "tipo", "usuario_nome", "data_criacao"]
            if campo_ordenacao not in campos_validos:
                logger.warning(
                    f"Campo de ordenação inválido: {campo_ordenacao}. Usando 'data_criacao'"
                )
                campo_ordenacao = "data_criacao"

            if campo_ordenacao == "data_criacao":
                pipeline = [
                    {"$match": query},
                    {
                        "$addFields": {
                            "data_criacao_ordenacao": {
                                "$dateFromString": {"dateString": "$data_criacao"}
                            }
                        }
                    },
                    {"$sort": {"data_criacao_ordenacao": direcao_ordenacao}},
                    {"$skip": skip},
                    {"$limit": filtros.por_pagina},
                    {"$project": {"data_criacao_ordenacao": 0}},
                ]

                cursor = collection.aggregate(pipeline)
                solicitacoes = await cursor.to_list(length=None)
            else:
                cursor = (
                    collection.find(query)
                    .sort(campo_ordenacao, direcao_ordenacao)
                    .skip(skip)
                    .limit(filtros.por_pagina)
                )
                solicitacoes = await cursor.to_list(length=None)

            for solicitacao in solicitacoes:
                solicitacao.pop("_id", None)

            return {
                "solicitacoes": solicitacoes,
                "total": total,
                "pagina": filtros.pagina,
                "por_pagina": filtros.por_pagina,
                "total_paginas": total_paginas,
            }
        except Exception as exp:
            logger.error(f"Erro ao listar solicitações: {exp}")
            traceback.print_exc()
            return {
                "solicitacoes": [],
                "total": 0,
                "pagina": filtros.pagina,
                "por_pagina": filtros.por_pagina,
                "total_paginas": 0,
            }

    @classmethod
    async def atualizar_solicitacao(
        cls,
        solicitacao_id: str,
        atualizacoes: Dict[str, Any],
    ) -> bool:
        """Atualiza uma solicitação"""
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_CENTRAL_AJUDA_SOLICITACOES
            )

            resultado = await collection.update_one(
                {"id": solicitacao_id}, {"$set": atualizacoes}
            )

            return resultado.modified_count > 0 or resultado.matched_count > 0
        except Exception as exp:
            logger.error(f"Erro ao atualizar solicitação: {exp}")
            traceback.print_exc()
            return False

    @classmethod
    async def excluir_solicitacao(cls, solicitacao_id: str) -> bool:
        """Exclui uma solicitação"""
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_CENTRAL_AJUDA_SOLICITACOES
            )
            resultado = await collection.delete_one({"id": solicitacao_id})

            return resultado.deleted_count > 0
        except Exception as exp:
            logger.error(f"Erro ao remover solicitação: {exp}")
            traceback.print_exc()
            return False

    @classmethod
    async def obter_estatisticas(cls, ano: Optional[int] = None) -> Dict[str, Any]:
        """Obtém estatísticas das solicitações"""
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_CENTRAL_AJUDA_SOLICITACOES
            )

            filtro_ano = {}
            if ano:
                filtro_ano = {
                    "data_criacao": {
                        "$gte": f"{ano}-01-01T00:00:00.000Z",
                        "$lte": f"{ano}-12-31T23:59:59.999Z",
                    }
                }

            total_solicitacoes = await collection.count_documents(filtro_ano)

            pipeline_tipo = [
                {"$match": filtro_ano} if filtro_ano else {"$match": {}},
                {"$group": {"_id": "$tipo", "count": {"$sum": 1}}},
            ]
            cursor_tipo = collection.aggregate(pipeline_tipo)
            tipos = await cursor_tipo.to_list(length=None)
            por_tipo = {item["_id"]: item["count"] for item in tipos}

            return {
                "total_solicitacoes": total_solicitacoes,
                "por_tipo": por_tipo,
            }
        except Exception as exp:
            logger.error(f"Erro ao obter estatísticas: {exp}")
            traceback.print_exc()
            return {
                "total_solicitacoes": 0,
                "por_tipo": {},
            }

    @classmethod
    async def obter_dados_grafico_mensal(
        cls, ano: Optional[int] = None
    ) -> Dict[str, Any]:
        """Retorna dados para o gráfico de volume mensal por tipo."""
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_CENTRAL_AJUDA_SOLICITACOES
            )

            ano_atual = ano or datetime.now().year

            pipeline = [
                {
                    "$project": {
                        "ano": {
                            "$year": {
                                "$dateFromString": {"dateString": "$data_criacao"}
                            }
                        },
                        "mes": {
                            "$month": {
                                "$dateFromString": {"dateString": "$data_criacao"}
                            }
                        },
                        "tipo": "$tipo",
                    }
                },
                {"$match": {"ano": ano_atual}},
                {
                    "$group": {
                        "_id": {"mes": "$mes", "tipo": "$tipo"},
                        "total": {"$sum": 1},
                    }
                },
                {"$sort": {"_id.mes": 1}},
            ]

            cursor = collection.aggregate(pipeline)
            resultados = await cursor.to_list(length=None)

            meses_nome = [
                "Jan",
                "Fev",
                "Mar",
                "Abr",
                "Mai",
                "Jun",
                "Jul",
                "Ago",
                "Set",
                "Out",
                "Nov",
                "Dez",
            ]

            dados_por_tipo = {
                "problema": [0] * 12,
                "recurso": [0] * 12,
                "elogio": [0] * 12,
            }

            for item in resultados:
                mes_idx = item["_id"]["mes"] - 1
                tipo = item["_id"]["tipo"]
                total = item["total"]

                if tipo in dados_por_tipo:
                    dados_por_tipo[tipo][mes_idx] = total

            return {
                "ano": ano_atual,
                "meses": meses_nome,
                "dados_por_tipo": dados_por_tipo,
            }

        except Exception as exp:
            logger.error(f"Erro ao obter dados de gráfico mensal: {exp}")
            traceback.print_exc()
            return {
                "ano": datetime.now().year,
                "meses": [
                    "Jan",
                    "Fev",
                    "Mar",
                    "Abr",
                    "Mai",
                    "Jun",
                    "Jul",
                    "Ago",
                    "Set",
                    "Out",
                    "Nov",
                    "Dez",
                ],
                "dados_por_tipo": {
                    "problema": [0] * 12,
                    "recurso": [0] * 12,
                    "elogio": [0] * 12,
                },
            }

    @classmethod
    async def buscar_solicitacoes_recentes(
        cls, limite: int = 5
    ) -> List[Dict[str, Any]]:
        """Retorna as solicitações mais recentes ordenadas por data de criação."""
        try:
            collection = await cls.get_collection(
                DB_NAME_USER, COLLECTION_NAME_CENTRAL_AJUDA_SOLICITACOES
            )

            pipeline = [
                {"$match": {"resolvido": {"$ne": True}}},
                {
                    "$addFields": {
                        "data_criacao_ordenacao": {
                            "$dateFromString": {"dateString": "$data_criacao"}
                        }
                    }
                },
                {"$sort": {"data_criacao_ordenacao": -1}},
                {"$limit": limite},
                {"$project": {"data_criacao_ordenacao": 0}},
            ]

            cursor = collection.aggregate(pipeline)
            solicitacoes = await cursor.to_list(length=None)

            for solicitacao in solicitacoes:
                solicitacao.pop("_id", None)

            return solicitacoes

        except Exception as exp:
            logger.error(f"Erro ao buscar solicitações recentes: {exp}")
            traceback.print_exc()
            return []
