import calendar
import json
import logging
from typing import Any, Dict, List, Optional

from src.domain.reacao_enum import DESCRICOES_MOTIVOS
from src.exceptions import ElasticException
from src.infrastructure.elasticsearch.elasticsearch import ElasticSearch

logger = logging.getLogger(__name__)


# Registros antigos têm data apenas em mensagens.data_envio.
# Registros novos têm em ambos: mensagens.data_envio e mensagens.feedback.data_envio.
# O sort duplo em buscar_todos_feedbacks cobre os dois casos.
CAMPO_DATA = "mensagens.data_envio"


def _filtros_exclusao_resolvidos(ids_resolvidos: List[dict]) -> list:
    """
    Monta lista de filtros must_not para excluir itens resolvidos no MongoDB.
    Usado em nao_analisado e em_analise, onde o ES não conhece o campo resolvido.
    """
    return [
        {
            "bool": {
                "must": [
                    {"term": {"_id": item["chat_id"]}},
                    {"term": {"mensagens.codigo": item["mensagem_id"]}},
                ]
            }
        }
        for item in ids_resolvidos
    ]


class FeedbackElasticSearch(ElasticSearch):
    """
    Classe para queries de feedback no Elasticsearch.
    Herda de ElasticSearch para ter acesso aos métodos concretos.
    """

    async def buscar_estatisticas_feedback(self, ano: Optional[int] = None):
        try:
            query = {
                "size": 0,
                "query": {
                    "nested": {
                        "path": "mensagens",
                        "query": {
                            "bool": {
                                "must": [{"term": {"mensagens.papel": "ASSISTANT"}}],
                                "must_not": [
                                    {"term": {"mensagens.feedback.reacao": ""}}
                                ],
                            }
                        },
                    }
                },
                "aggs": {
                    "feedbacks": {
                        "nested": {"path": "mensagens"},
                        "aggs": {
                            "com_reacao": {
                                "filter": {
                                    "bool": {
                                        "must": [
                                            {"term": {"mensagens.papel": "ASSISTANT"}}
                                        ],
                                        "must_not": [
                                            {"term": {"mensagens.feedback.reacao": ""}}
                                        ],
                                    }
                                },
                                "aggs": {
                                    "gostei": {
                                        "filter": {
                                            "term": {
                                                "mensagens.feedback.reacao": "LIKED"
                                            }
                                        }
                                    },
                                    "nao_gostei": {
                                        "filter": {
                                            "term": {
                                                "mensagens.feedback.reacao": "DISLIKED"
                                            }
                                        }
                                    },
                                    "ofensivos": {
                                        "filter": {
                                            "term": {
                                                "mensagens.feedback.ofensivo": True
                                            }
                                        }
                                    },
                                    "inveridicos": {
                                        "filter": {
                                            "term": {
                                                "mensagens.feedback.inveridico": True
                                            }
                                        }
                                    },
                                    "nao_ajudou": {
                                        "filter": {
                                            "term": {
                                                "mensagens.feedback.nao_ajudou": True
                                            }
                                        }
                                    },
                                    "desatualizado": {
                                        "filter": {
                                            "term": {
                                                "mensagens.feedback.desatualizado": True
                                            }
                                        }
                                    },
                                    "ajudou": {
                                        "filter": {
                                            "term": {"mensagens.feedback.ajudou": True}
                                        }
                                    },
                                    "clara": {
                                        "filter": {
                                            "term": {"mensagens.feedback.clara": True}
                                        }
                                    },
                                    "exata": {
                                        "filter": {
                                            "term": {"mensagens.feedback.exata": True}
                                        }
                                    },
                                    "atualizada": {
                                        "filter": {
                                            "term": {
                                                "mensagens.feedback.atualizada": True
                                            }
                                        }
                                    },
                                    "outra": {
                                        "filter": {
                                            "term": {"mensagens.feedback.outra": True}
                                        }
                                    },
                                    "ponto_critico": {
                                        "filter": {
                                            "term": {
                                                "mensagens.feedback.ponto_critico": True
                                            }
                                        }
                                    },
                                },
                            }
                        },
                    }
                },
            }

            if ano:
                query["query"]["nested"]["query"]["bool"]["must"].append(
                    {
                        "range": {
                            CAMPO_DATA: {"gte": f"{ano}-01-01", "lte": f"{ano}-12-31"}
                        }
                    }
                )

            return await self.elasticsearch_query("_search", json.dumps(query))

        except Exception as e:
            logger.error(f"Erro ao buscar estatísticas de feedback: {e}")
            raise ElasticException("Erro ao buscar estatísticas de feedback") from e

    async def buscar_grafico_mensal_feedback(self, ano: int):
        try:
            query = {
                "size": 0,
                "aggs": {
                    "por_mes": {
                        "nested": {"path": "mensagens"},
                        "aggs": {
                            "meses": {
                                "filter": {
                                    "bool": {
                                        "must": [
                                            {"term": {"mensagens.papel": "ASSISTANT"}},
                                            {
                                                "exists": {
                                                    "field": "mensagens.feedback.reacao"
                                                }
                                            },
                                            {
                                                "range": {
                                                    CAMPO_DATA: {
                                                        "gte": f"{ano}-01-01 00:00:00",
                                                        "lte": f"{ano}-12-31 23:59:59",
                                                        "format": "yyyy-MM-dd HH:mm:ss",
                                                    }
                                                }
                                            },
                                        ],
                                        "must_not": [
                                            {"term": {"mensagens.feedback.reacao": ""}}
                                        ],
                                    }
                                },
                                "aggs": {
                                    "por_mes": {
                                        "date_histogram": {
                                            "field": CAMPO_DATA,
                                            "calendar_interval": "month",
                                            "format": "M",
                                            "min_doc_count": 0,
                                        },
                                        "aggs": {
                                            "gostei": {
                                                "filter": {
                                                    "term": {
                                                        "mensagens.feedback.reacao": "LIKED"
                                                    }
                                                }
                                            },
                                            "nao_gostei": {
                                                "filter": {
                                                    "term": {
                                                        "mensagens.feedback.reacao": "DISLIKED"
                                                    }
                                                }
                                            },
                                        },
                                    }
                                },
                            }
                        },
                    }
                },
            }

            return await self.elasticsearch_query("_search", json.dumps(query))

        except Exception as e:
            logger.error(f"Erro ao buscar gráfico mensal de feedback: {e}")
            raise ElasticException("Erro ao buscar gráfico mensal de feedback") from e

    async def buscar_todos_feedbacks(
        self,
        reacao: Optional[str] = None,
        motivo: Optional[str] = None,
        texto_pesquisa: Optional[str] = None,
        situacao: Optional[str] = None,
        ids_resolvidos: Optional[List[dict]] = None,
        ids_melhoria: Optional[List[dict]] = None,
        ids_autorizacao: Optional[List[dict]] = None,
        data_inicio: Optional[str] = None,
        data_fim: Optional[str] = None,
        pagina: int = 1,
        por_pagina: int = 20,
        ordenar_por: str = "data_envio",
        ordem: str = "desc",
    ):
        try:
            must_filters = [
                {"term": {"mensagens.papel": "ASSISTANT"}},
            ]

            must_not_filters = [{"term": {"mensagens.feedback.reacao": ""}}]

            if situacao is None and ids_resolvidos:
                must_not_filters.extend(_filtros_exclusao_resolvidos(ids_resolvidos))

            if situacao == "critico":
                must_filters.append(
                    {"term": {"mensagens.feedback.ponto_critico": True}}
                )

            elif situacao == "em_analise":
                must_filters.append(
                    {"term": {"mensagens.feedback.ponto_critico": False}}
                )
                must_filters.append(
                    {
                        "exists": {
                            "field": "mensagens.feedback.observacoes_ponto_critico"
                        }
                    }
                )
                if ids_resolvidos:
                    must_not_filters.extend(
                        _filtros_exclusao_resolvidos(ids_resolvidos)
                    )

            elif situacao == "nao_analisado":
                must_filters.append(
                    {"term": {"mensagens.feedback.ponto_critico": False}}
                )
                must_not_filters.append(
                    {
                        "bool": {
                            "must": [
                                {
                                    "exists": {
                                        "field": "mensagens.feedback.observacoes_ponto_critico"
                                    }
                                }
                            ],
                            "must_not": [
                                {
                                    "term": {
                                        "mensagens.feedback.observacoes_ponto_critico": ""
                                    }
                                }
                            ],
                        }
                    }
                )
                # Exclui itens resolvidos no Mongo (ES não conhece esse campo)
                if ids_resolvidos:
                    must_not_filters.extend(
                        _filtros_exclusao_resolvidos(ids_resolvidos)
                    )

            elif situacao == "resolvido":
                # resolvido vive no MongoDB — filtramos pelos IDs trazidos pelo service
                if ids_resolvidos:
                    should_ids = [
                        {
                            "bool": {
                                "must": [
                                    {"term": {"_id": item["chat_id"]}},
                                    {"term": {"mensagens.codigo": item["mensagem_id"]}},
                                ]
                            }
                        }
                        for item in ids_resolvidos
                    ]
                    must_filters.append(
                        {"bool": {"should": should_ids, "minimum_should_match": 1}}
                    )
                else:
                    must_filters.append({"term": {"_id": "__nenhum__"}})

            # melhoria vive no MongoDB — filtramos pelos IDs trazidos pelo service
            elif situacao == "melhoria":
                if ids_melhoria:
                    should_ids = [
                        {
                            "bool": {
                                "must": [
                                    {"term": {"_id": item["chat_id"]}},
                                    {"term": {"mensagens.codigo": item["mensagem_id"]}},
                                ]
                            }
                        }
                        for item in ids_melhoria
                    ]
                    must_filters.append(
                        {"bool": {"should": should_ids, "minimum_should_match": 1}}
                    )
                else:
                    must_filters.append({"term": {"_id": "__nenhum__"}})

            # Filtro por autorização de acesso à interação (via IDs do Mongo)
            if ids_autorizacao is not None:
                if ids_autorizacao:
                    should_ids = [
                        {
                            "bool": {
                                "must": [
                                    {"term": {"_id": item["chat_id"]}},
                                    {"term": {"mensagens.codigo": item["mensagem_id"]}},
                                ]
                            }
                        }
                        for item in ids_autorizacao
                    ]
                    must_filters.append(
                        {"bool": {"should": should_ids, "minimum_should_match": 1}}
                    )
                else:
                    must_filters.append({"term": {"_id": "__nenhum__"}})

            if reacao:
                must_filters.append({"term": {"mensagens.feedback.reacao": reacao}})

            if motivo:
                must_filters.append({"term": {f"mensagens.feedback.{motivo}": True}})

            if texto_pesquisa:
                must_filters.append(
                    {"match": {"mensagens.feedback.conteudo": texto_pesquisa}}
                )

            if data_inicio or data_fim:
                range_filter: dict = {"range": {"mensagens.feedback.data_envio": {}}}

                if data_inicio:
                    range_filter["range"]["mensagens.feedback.data_envio"]["gte"] = (
                        f"{data_inicio} 00:00:00"
                    )

                if data_fim:
                    range_filter["range"]["mensagens.feedback.data_envio"]["lte"] = (
                        f"{data_fim} 23:59:59"
                    )

                range_filter["range"]["mensagens.feedback.data_envio"]["format"] = (
                    "yyyy-MM-dd HH:mm:ss"
                )
                range_filter["range"]["mensagens.feedback.data_envio"]["time_zone"] = (
                    "-03:00"
                )

                must_filters.append(range_filter)

            # "id" e "data_envio" ordenam por data (o ID sequencial do front é
            # derivado da posição cronológica). "reacao" ordena pelo campo keyword.
            ordenando_por_data = ordenar_por in ("data_envio", "data", "id", "")

            if ordenando_por_data:
                # Sort duplo: registros novos têm mensagens.feedback.data_envio,
                # registros antigos só têm mensagens.data_envio.
                # missing="_last" garante que quem não tem o campo não quebra o sort.
                sort_externo = [
                    {
                        "mensagens.feedback.data_envio": {
                            "order": ordem,
                            "nested": {"path": "mensagens"},
                            "missing": "_last",
                        }
                    },
                    {
                        CAMPO_DATA: {
                            "order": ordem,
                            "nested": {"path": "mensagens"},
                            "missing": "_last",
                        }
                    },
                ]
                inner_hits_sort = [
                    {
                        "mensagens.feedback.data_envio": {
                            "order": ordem,
                            "missing": "_last",
                        }
                    },
                    {CAMPO_DATA: {"order": ordem, "missing": "_last"}},
                ]
            else:
                # Ordenação por reação ou outro campo — sort simples
                campo_ordenacao = "mensagens.feedback.reacao"
                sort_externo = [
                    {
                        campo_ordenacao: {
                            "order": ordem,
                            "nested": {"path": "mensagens"},
                            "missing": "_last",
                        }
                    }
                ]
                inner_hits_sort = [
                    {campo_ordenacao: {"order": ordem, "missing": "_last"}}
                ]

            query = {
                "size": por_pagina,
                "from": (pagina - 1) * por_pagina,
                "query": {
                    "nested": {
                        "path": "mensagens",
                        "query": {
                            "bool": {
                                "must": must_filters,
                                "must_not": must_not_filters,
                            }
                        },
                        "inner_hits": {
                            "size": 100,
                            "sort": inner_hits_sort,
                            "_source": [
                                "mensagens.codigo",
                                "mensagens.conteudo",
                                "mensagens.feedback",
                                "mensagens.data_envio",
                                "mensagens.parametro_modelo_llm",
                            ],
                        },
                    }
                },
                "sort": sort_externo,
                "_source": ["chat.usuario", "chat.titulo"],
            }

            return await self.elasticsearch_query("_search", json.dumps(query))

        except Exception as e:
            logger.error(f"Erro ao buscar todos os feedbacks: {e}")
            raise ElasticException("Erro ao buscar feedbacks no Elasticsearch") from e

    async def buscar_grafico_barra_feedback(
        self, ano: int, mes: int, reacao: Optional[str] = None
    ):
        try:
            primeiro_dia = f"{ano}-{mes:02d}-01 00:00:00"
            ultimo_dia_num = calendar.monthrange(ano, mes)[1]
            ultimo_dia = f"{ano}-{mes:02d}-{ultimo_dia_num} 23:59:59"

            must_filters = [
                {"term": {"mensagens.papel": "ASSISTANT"}},
                {
                    "range": {
                        CAMPO_DATA: {
                            "gte": primeiro_dia,
                            "lte": ultimo_dia,
                            "format": "yyyy-MM-dd HH:mm:ss",
                        }
                    }
                },
            ]

            if reacao:
                must_filters.append({"term": {"mensagens.feedback.reacao": reacao}})

            query = {
                "size": 0,
                "query": {
                    "nested": {
                        "path": "mensagens",
                        "query": {
                            "bool": {
                                "must": must_filters,
                                "must_not": [
                                    {"term": {"mensagens.feedback.reacao": ""}}
                                ],
                            }
                        },
                    }
                },
                "aggs": {
                    "feedbacks": {
                        "nested": {"path": "mensagens"},
                        "aggs": {
                            "por_reacao": {
                                "filter": {
                                    "bool": {
                                        "must": must_filters,
                                        "must_not": [
                                            {"term": {"mensagens.feedback.reacao": ""}}
                                        ],
                                    }
                                },
                                "aggs": {
                                    "tipo_reacao": {
                                        "terms": {
                                            "field": "mensagens.feedback.reacao",
                                            "size": 10,
                                        },
                                        "aggs": {
                                            "ajudou": {
                                                "filter": {
                                                    "term": {
                                                        "mensagens.feedback.ajudou": True
                                                    }
                                                }
                                            },
                                            "clara": {
                                                "filter": {
                                                    "term": {
                                                        "mensagens.feedback.clara": True
                                                    }
                                                }
                                            },
                                            "exata": {
                                                "filter": {
                                                    "term": {
                                                        "mensagens.feedback.exata": True
                                                    }
                                                }
                                            },
                                            "atualizada": {
                                                "filter": {
                                                    "term": {
                                                        "mensagens.feedback.atualizada": True
                                                    }
                                                }
                                            },
                                            "ofensivo": {
                                                "filter": {
                                                    "term": {
                                                        "mensagens.feedback.ofensivo": True
                                                    }
                                                }
                                            },
                                            "inveridico": {
                                                "filter": {
                                                    "term": {
                                                        "mensagens.feedback.inveridico": True
                                                    }
                                                }
                                            },
                                            "nao_ajudou": {
                                                "filter": {
                                                    "term": {
                                                        "mensagens.feedback.nao_ajudou": True
                                                    }
                                                }
                                            },
                                            "desatualizado": {
                                                "filter": {
                                                    "term": {
                                                        "mensagens.feedback.desatualizado": True
                                                    }
                                                }
                                            },
                                            "outra": {
                                                "filter": {
                                                    "term": {
                                                        "mensagens.feedback.outra": True
                                                    }
                                                }
                                            },
                                        },
                                    }
                                },
                            }
                        },
                    }
                },
            }

            resultado = await self.elasticsearch_query("_search", json.dumps(query))

            def criar_motivo(chave: str, count: int) -> dict:
                return {
                    "count": count,
                    "descricao": DESCRICOES_MOTIVOS.get(chave, "Motivo desconhecido"),
                }

            buckets = resultado["aggregations"]["feedbacks"]["por_reacao"][
                "tipo_reacao"
            ]["buckets"]

            motivos_liked = {}
            motivos_disliked = {}

            for bucket in buckets:
                reacao_tipo = bucket["key"]

                if reacao_tipo == "LIKED":
                    motivos_liked = {
                        "ajudou": criar_motivo("ajudou", bucket["ajudou"]["doc_count"]),
                        "clara": criar_motivo("clara", bucket["clara"]["doc_count"]),
                        "exata": criar_motivo("exata", bucket["exata"]["doc_count"]),
                        "atualizada": criar_motivo(
                            "atualizada", bucket["atualizada"]["doc_count"]
                        ),
                        "outra": criar_motivo("outra", bucket["outra"]["doc_count"]),
                    }
                elif reacao_tipo == "DISLIKED":
                    motivos_disliked = {
                        "ofensivo": criar_motivo(
                            "ofensivo", bucket["ofensivo"]["doc_count"]
                        ),
                        "inveridico": criar_motivo(
                            "inveridico", bucket["inveridico"]["doc_count"]
                        ),
                        "nao_ajudou": criar_motivo(
                            "nao_ajudou", bucket["nao_ajudou"]["doc_count"]
                        ),
                        "desatualizado": criar_motivo(
                            "desatualizado", bucket["desatualizado"]["doc_count"]
                        ),
                        "outra": criar_motivo("outra", bucket["outra"]["doc_count"]),
                    }

            return {
                "ano": ano,
                "mes": mes,
                "reacao_filtro": reacao,
                "motivos_liked": motivos_liked,
                "motivos_disliked": motivos_disliked,
            }

        except Exception as e:
            logger.error(f"Erro ao buscar gráfico de barras de feedback: {e}")
            raise ElasticException(
                "Erro ao buscar gráfico de barras de feedback no Elasticsearch"
            ) from e

    async def atualizar_feedback(
        self, chat_id: str, cod_mensagem: str, atualizacoes: Dict[str, Any]
    ) -> bool:
        """
        Atualiza campos de um feedback específico no Elasticsearch.

        Args:
            chat_id: ID do chat
            cod_mensagem: Código da mensagem
            atualizacoes: Dicionário com campos a atualizar

        Returns:
            bool: True se atualizou com sucesso
        """
        try:
            params = {"cod_mensagem": cod_mensagem}
            script_lines = []

            for campo, valor in atualizacoes.items():
                param_name = f"param_{campo}"
                params[param_name] = valor
                script_lines.append(f"msg.feedback.{campo} = params.{param_name};")

            script_source = (
                """
            for (msg in ctx._source.mensagens) {
                if (msg.codigo == params.cod_mensagem) {
                    """
                + " ".join(script_lines)
                + """
                    break;
                }
            }
            """
            )

            query = json.dumps(
                {
                    "script": {
                        "source": script_source,
                        "params": params,
                        "lang": "painless",
                    }
                }
            )

            tipo_query = f"_update/{chat_id}?refresh=wait_for"
            resultado = await self.elasticsearch_query(
                tipo_query, query, req_tipo="post"
            )

            result_value = resultado.get("result")

            if result_value in ["updated", "noop"]:
                return True
            elif result_value == "not_found":
                logger.error(f"Documento não encontrado: chat_id={chat_id}")
                return False
            else:
                logger.warning(f"Resultado inesperado do ES: {result_value}")
                return False

        except Exception as e:
            logger.error(f"Erro ao atualizar feedback: {e}")
            raise ElasticException(
                f"Erro ao atualizar feedback no Elasticsearch: {e}"
            ) from e
