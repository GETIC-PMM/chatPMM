import logging
from datetime import datetime
from typing import Optional
from uuid import uuid4

from fastapi import HTTPException

from src.conf.env import get_configs
from src.domain.reacao_enum import (
    ReacaoEnum,
    obter_descricao_motivo,
)
from src.domain.schemas import (
    DadosGraficoMensalFeedback,
    EstatisticasFeedback,
    FeedbackOut,
    HistoricoAcaoOut,
    HistoricoOut,
    ItemGraficoMensalFeedback,
    ItemListagemFeedback,
    ListagemFeedback,
    ReagirInput,
)
from src.infrastructure.env import INDICE_ELASTIC, MODELOS
from src.infrastructure.feedback_elasticsearch import FeedbackElasticSearch
from src.infrastructure.mongo.feedback_metadata_mongo import FeedbackMetadataMongo

configs = get_configs()
logger = logging.getLogger(__name__)

ANO_MINIMO = 2020
MESES_NOMES = [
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

MAPA_DESCRICAO_SITUACAO = {
    "pendente": "Pendente",
    "verificado": "Verificado",
    "bug": "Bug",
    "melhoria": "Melhoria",
    "arquivado": "Arquivado",
    # Legado — usado apenas para exibir histórico de registros antigos
    "nao_analisado": "Pendente",
    "em_analise": "Verificado",
    "critico": "Bug",
    "resolvido": "Arquivado",
}

# Traduz valores novos do front para os valores internos do backend
_MAPA_SITUACAO_FRONT_PARA_INTERNO = {
    "pendente": "nao_analisado",
    "verificado": "em_analise",
    "bug": "critico",
    "arquivado": "resolvido",
    "melhoria": "melhoria",
}


def __create_elastic_search():
    """Cria instância do FeedbackElasticSearch"""
    return FeedbackElasticSearch(
        configs.ELASTIC_LOGIN.get_secret_value(),
        configs.ELASTIC_PASSWORD.get_secret_value(),
        configs.ELASTIC_URL,
        INDICE_ELASTIC,
    )


def _identificar_motivo_selecionado(entrada: ReagirInput) -> Optional[str]:
    """Identifica o motivo selecionado pelo usuário no ReagirInput"""
    motivos = [
        "ajudou",
        "clara",
        "atualizada",
        "exata",
        "ofensivo",
        "inveridico",
        "nao_ajudou",
        "desatualizado",
        "outra",
    ]
    for motivo in motivos:
        if getattr(entrada, motivo, False):
            return motivo
    return None


def _identificar_motivo_feedback(feedback: dict) -> str:
    """Identifica o motivo do feedback baseado nos campos booleanos"""
    if feedback.get("ofensivo"):
        return "ofensivo"
    if feedback.get("inveridico"):
        return "inveridico"
    if feedback.get("desatualizado"):
        return "desatualizado"
    if feedback.get("nao_ajudou"):
        return "nao_ajudou"
    if feedback.get("ajudou"):
        return "ajudou"
    if feedback.get("clara"):
        return "clara"
    if feedback.get("exata"):
        return "exata"
    if feedback.get("atualizada"):
        return "atualizada"
    if feedback.get("outra"):
        return "outra"
    if feedback.get("ponto_critico"):
        return "ponto_critico"
    return "sem_motivo"


def _mapear_situacao(
    ponto_critico: bool,
    observacoes: Optional[str],
    resolvido: bool,
    melhoria: bool = False,
) -> str:
    """
    Infere situação atual a partir dos campos armazenados.

    None  → nao_analisado (nunca foi tocado)
    ""    → em_analise sem nota (lido sem texto)
    "txt" → em_analise com nota
    """
    if resolvido:
        return "resolvido"
    if ponto_critico:
        return "critico"
    if melhoria:
        return "melhoria"
    if observacoes is not None:
        return "em_analise"
    return "nao_analisado"


def _resolver_display_name_modelo(parametro_modelo_llm: str) -> str:
    """Converte deployment_name ou chave do modelo para display_name."""
    if not parametro_modelo_llm:
        return parametro_modelo_llm
    # direto pela chave
    if parametro_modelo_llm in MODELOS:
        return MODELOS[parametro_modelo_llm].get("display_name", parametro_modelo_llm)
    # direto pelo deployment_name
    for modelo in MODELOS.values():
        if modelo.get("deployment_name") == parametro_modelo_llm:
            return modelo.get("display_name", parametro_modelo_llm)
    return parametro_modelo_llm


async def adicionar_feedback(
    entrada: ReagirInput,
    chat_id: str,
    cod_mensagem: str,
    usuario: str,
    app_origem: str,
) -> None:
    if not chat_id or not cod_mensagem:
        raise ValueError("Identificador da mensagem ou feedback inválido!")

    if entrada.reacao not in [ReacaoEnum.LIKED.value, ReacaoEnum.DISLIKED.value]:
        raise ValueError("Reação inválida. Use LIKED ou DISLIKED.")

    if entrada.outra and (not entrada.conteudo or not entrada.conteudo.strip()):
        raise ValueError("Comentário obrigatório quando 'outra' é selecionado.")

    es = __create_elastic_search()
    await es.adicionar_feedback(
        entrada=entrada, chat_id=chat_id, cod_mensagem=cod_mensagem
    )

    # salva autoriza_acesso_interacao no Mongo
    if entrada.autoriza_acesso_interacao is not None:
        await FeedbackMetadataMongo.criar_ou_atualizar(
            chat_id=chat_id,
            mensagem_id=cod_mensagem,
            autoriza_acesso_interacao=entrada.autoriza_acesso_interacao,
        )


async def obter_estatisticas_feedback(
    ano: Optional[int] = None,
) -> EstatisticasFeedback:
    if ano and ano < ANO_MINIMO:
        raise ValueError("Ano inválido. Não há dados de feedback anteriores a 2020.")

    es = __create_elastic_search()
    resultado = await es.buscar_estatisticas_feedback(ano)
    aggs = resultado["aggregations"]["feedbacks"]["com_reacao"]

    return EstatisticasFeedback(
        **{
            "total_gostei": aggs["gostei"]["doc_count"],
            "total_nao_gostei": aggs["nao_gostei"]["doc_count"],
            "motivos_nao_gostei": {
                "ofensivos": aggs["ofensivos"]["doc_count"],
                "inveridicos": aggs["inveridicos"]["doc_count"],
                "nao_ajudou": aggs["nao_ajudou"]["doc_count"],
                "desatualizado": aggs["desatualizado"]["doc_count"],
            },
            "motivos_gostei": {
                "ajudou": aggs["ajudou"]["doc_count"],
                "clara": aggs["clara"]["doc_count"],
                "exata": aggs["exata"]["doc_count"],
                "atualizada": aggs["atualizada"]["doc_count"],
            },
            "outras": aggs["outra"]["doc_count"],
            "pontos_criticos": aggs["ponto_critico"]["doc_count"],
        }
    )


async def obter_grafico_mensal_feedback(ano: int) -> DadosGraficoMensalFeedback:
    ano_atual = datetime.now().year

    if ano < ANO_MINIMO:
        raise ValueError(
            f"Ano deve ser maior ou igual a {ANO_MINIMO}. "
            f"Não há dados de feedback anteriores a este período."
        )
    if ano > ano_atual:
        raise ValueError(f"Ano não pode ser maior que o ano atual ({ano_atual}).")

    es = __create_elastic_search()
    resultado = await es.buscar_grafico_mensal_feedback(ano)

    if "aggregations" not in resultado:
        return DadosGraficoMensalFeedback(
            **{
                "ano": ano,
                "meses": [
                    ItemGraficoMensalFeedback(mes=mes, gostei=0, nao_gostei=0)
                    for mes in MESES_NOMES
                ],
                "total_gostei": 0,
                "total_nao_gostei": 0,
            }
        )

    cont_gostei = 0
    cont_nao_gostei = 0
    dados_mensais = []
    buckets = resultado["aggregations"]["por_mes"]["meses"]["por_mes"]["buckets"]

    for bucket in buckets:
        mes_numero = int(bucket["key_as_string"])
        indice = mes_numero - 1
        if 0 <= indice < 12:
            qtd_gostei = bucket.get("gostei", {}).get("doc_count", 0)
            qtd_n_gostei = bucket.get("nao_gostei", {}).get("doc_count", 0)
            dados_mensais.append(
                ItemGraficoMensalFeedback(
                    mes=MESES_NOMES[indice], gostei=qtd_gostei, nao_gostei=qtd_n_gostei
                )
            )
            cont_gostei += qtd_gostei
            cont_nao_gostei += qtd_n_gostei

    return DadosGraficoMensalFeedback(
        **{
            "ano": ano,
            "meses": dados_mensais,
            "total_gostei": cont_gostei,
            "total_nao_gostei": cont_nao_gostei,
        }
    )


def _montar_lista_feedbacks(hits: list, metadados_map: dict) -> list:
    """Helper para montar lista de ItemListagemFeedback a partir de hits do ES."""
    feedbacks = []
    for hit in hits:
        chat_id = hit["_id"]
        chat_data = hit["_source"].get("chat", {})
        usuario = chat_data.get("usuario", "")
        inner_hits = (
            hit.get("inner_hits", {})
            .get("mensagens", {})
            .get("hits", {})
            .get("hits", [])
        )
        if not inner_hits:
            continue

        for inner_hit in inner_hits:
            mensagem = inner_hit["_source"]
            mensagem_id = mensagem.get("codigo")
            feedback_data = mensagem.get("feedback", {})
            doc_id = f"{chat_id}_{mensagem_id}"
            metadata = metadados_map.get(doc_id)

            feedbacks.append(
                ItemListagemFeedback(
                    **{
                        "chat_id": chat_id,
                        "usuario": usuario,
                        "mensagem_id": mensagem_id,
                        "data_envio": mensagem.get("data_envio"),
                        "modelo": _resolver_display_name_modelo(
                            mensagem.get("parametro_modelo_llm", "")
                        ),
                        "feedback": FeedbackOut(
                            **{
                                "reacao": feedback_data.get("reacao", ""),
                                "data_envio": feedback_data.get("data_envio")
                                or mensagem.get("data_envio"),
                                "conteudo": feedback_data.get("conteudo", ""),
                                "ofensivo": feedback_data.get("ofensivo", False),
                                "inveridico": feedback_data.get("inveridico", False),
                                "nao_ajudou": feedback_data.get("nao_ajudou", False),
                                "desatualizado": feedback_data.get(
                                    "desatualizado", False
                                ),
                                "ajudou": feedback_data.get("ajudou", False),
                                "clara": feedback_data.get("clara", False),
                                "exata": feedback_data.get("exata", False),
                                "atualizada": feedback_data.get("atualizada", False),
                                "outra": feedback_data.get("outra", False),
                                "ponto_critico": feedback_data.get(
                                    "ponto_critico", False
                                ),
                                "observacoes_ponto_critico": feedback_data.get(
                                    "observacoes_ponto_critico"
                                ),
                                "motivo_avaliacao": obter_descricao_motivo(
                                    _identificar_motivo_feedback(feedback_data)
                                ),
                                "resolvido": metadata.get("resolvido", False)
                                if metadata
                                else False,
                                "motivo_resolucao": metadata.get("motivo_resolucao")
                                if metadata
                                else None,
                                "data_resolucao": metadata.get("data_resolucao")
                                if metadata
                                else None,
                                "melhoria": metadata.get("melhoria", False)
                                if metadata
                                else False,
                                "autoriza_acesso_interacao": metadata.get(
                                    "autoriza_acesso_interacao"
                                )
                                if metadata
                                else None,
                            },
                        ),
                    }
                )
            )
    return feedbacks


def _extrair_ids_inner_hits(hits: list) -> list:
    """Extrai todos os (chat_id, mensagem_id) de todos os inner_hits."""
    ids = []
    for hit in hits:
        chat_id = hit["_id"]
        inner_hits = (
            hit.get("inner_hits", {})
            .get("mensagens", {})
            .get("hits", {})
            .get("hits", [])
        )
        for inner_hit in inner_hits:
            mensagem_id = inner_hit["_source"].get("codigo")
            if mensagem_id:
                ids.append((chat_id, mensagem_id))
    return ids


async def listar_todos_feedbacks(
    reacao: Optional[str] = None,
    motivo: Optional[str] = None,
    texto_pesquisa: Optional[str] = None,
    situacao: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
    autoriza_acesso_interacao: Optional[bool] = None,
    pagina: int = 1,
    por_pagina: int = 20,
    ordenar_por: str = "data_envio",
    ordem: str = "desc",
) -> ListagemFeedback:
    # traduz valor do front para valor interno antes de qualquer lógica
    situacao_es = (
        _MAPA_SITUACAO_FRONT_PARA_INTERNO.get(situacao, situacao)
        if situacao
        else situacao
    )

    ids_resolvidos = None
    if situacao_es in (None, "resolvido", "nao_analisado", "em_analise"):
        ids_resolvidos = await FeedbackMetadataMongo.listar_ids_resolvidos()

    # para pendente/verificado também exclui os de melhoria
    if situacao_es in ("nao_analisado", "em_analise"):
        ids_melhoria_excluir = await FeedbackMetadataMongo.listar_ids_melhoria()
        ids_resolvidos = (ids_resolvidos or []) + ids_melhoria_excluir

    # busca IDs de melhoria para filtrar quando situacao == melhoria
    ids_melhoria = None
    if situacao_es == "melhoria":
        ids_melhoria = await FeedbackMetadataMongo.listar_ids_melhoria()

    ids_autorizacao = None
    if autoriza_acesso_interacao is not None:
        ids_autorizacao = await FeedbackMetadataMongo.listar_ids_por_autorizacao(
            autoriza_acesso_interacao
        )

    if pagina < 1:
        raise ValueError("Página deve ser maior que 0")
    if por_pagina < 1 or por_pagina > 100:
        raise ValueError("Por página deve estar entre 1 e 100")
    if reacao and reacao not in [ReacaoEnum.LIKED.value, ReacaoEnum.DISLIKED.value]:
        raise ValueError("Reação inválida. Use LIKED ou DISLIKED.")
    if ordem not in ["asc", "desc"]:
        raise ValueError("Ordem deve ser 'asc' ou 'desc'.")

    es = __create_elastic_search()
    resultado = await es.buscar_todos_feedbacks(
        reacao=reacao,
        motivo=motivo,
        texto_pesquisa=texto_pesquisa,
        situacao=situacao_es,
        ids_resolvidos=ids_resolvidos,
        ids_melhoria=ids_melhoria,
        ids_autorizacao=ids_autorizacao,
        data_inicio=data_inicio,
        data_fim=data_fim,
        pagina=pagina,
        por_pagina=por_pagina,
        ordenar_por=ordenar_por,
        ordem=ordem,
    )

    hits = resultado["hits"]["hits"]

    ids_para_buscar = _extrair_ids_inner_hits(hits)

    metadados_map = await FeedbackMetadataMongo.buscar_em_lote(ids_para_buscar)
    feedbacks = _montar_lista_feedbacks(hits, metadados_map)

    total = resultado["hits"]["total"]["value"]
    total_paginas = (total + por_pagina - 1) // por_pagina

    return ListagemFeedback(
        **{
            "feedbacks": feedbacks,
            "total": total,
            "pagina": pagina,
            "por_pagina": por_pagina,
            "total_paginas": total_paginas,
        }
    )


async def exportar_todos_feedbacks(
    reacao: Optional[str] = None,
    motivo: Optional[str] = None,
    texto_pesquisa: Optional[str] = None,
    situacao: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
    autoriza_acesso_interacao: Optional[bool] = None,
    ordenar_por: str = "data_envio",
    ordem: str = "desc",
) -> ListagemFeedback:
    """Exporta todos os feedbacks sem limite de paginação."""
    if reacao and reacao not in [ReacaoEnum.LIKED.value, ReacaoEnum.DISLIKED.value]:
        raise ValueError("Reação inválida. Use LIKED ou DISLIKED.")
    if ordem not in ["asc", "desc"]:
        raise ValueError("Ordem deve ser 'asc' ou 'desc'.")

    # traduz valor do front para valor interno antes de qualquer lógica
    situacao_es = (
        _MAPA_SITUACAO_FRONT_PARA_INTERNO.get(situacao, situacao)
        if situacao
        else situacao
    )

    ids_resolvidos = None
    if situacao_es in (None, "resolvido", "nao_analisado", "em_analise"):
        ids_resolvidos = await FeedbackMetadataMongo.listar_ids_resolvidos()

    if situacao_es in ("nao_analisado", "em_analise"):
        ids_melhoria_excluir = await FeedbackMetadataMongo.listar_ids_melhoria()
        ids_resolvidos = (ids_resolvidos or []) + ids_melhoria_excluir

    ids_melhoria = None
    if situacao_es == "melhoria":
        ids_melhoria = await FeedbackMetadataMongo.listar_ids_melhoria()

    ids_autorizacao = None
    if autoriza_acesso_interacao is not None:
        ids_autorizacao = await FeedbackMetadataMongo.listar_ids_por_autorizacao(
            autoriza_acesso_interacao
        )

    es = __create_elastic_search()

    resultado_total = await es.buscar_todos_feedbacks(
        reacao=reacao,
        motivo=motivo,
        texto_pesquisa=texto_pesquisa,
        situacao=situacao_es,
        ids_resolvidos=ids_resolvidos,
        ids_melhoria=ids_melhoria,
        ids_autorizacao=ids_autorizacao,
        data_inicio=data_inicio,
        data_fim=data_fim,
        pagina=1,
        por_pagina=1,
        ordenar_por=ordenar_por,
        ordem=ordem,
    )

    total = resultado_total["hits"]["total"]["value"]

    if total == 0:
        return ListagemFeedback(
            feedbacks=[],
            total=0,
            pagina=1,
            por_pagina=0,
            total_paginas=0,
        )

    resultado = await es.buscar_todos_feedbacks(
        reacao=reacao,
        motivo=motivo,
        texto_pesquisa=texto_pesquisa,
        situacao=situacao_es,
        ids_resolvidos=ids_resolvidos,
        ids_melhoria=ids_melhoria,
        ids_autorizacao=ids_autorizacao,
        data_inicio=data_inicio,
        data_fim=data_fim,
        pagina=1,
        por_pagina=total,
        ordenar_por=ordenar_por,
        ordem=ordem,
    )

    hits = resultado["hits"]["hits"]

    ids_para_buscar = _extrair_ids_inner_hits(hits)

    metadados_map = await FeedbackMetadataMongo.buscar_em_lote(ids_para_buscar)
    feedbacks = _montar_lista_feedbacks(hits, metadados_map)

    return ListagemFeedback(
        feedbacks=feedbacks,
        total=total,
        pagina=1,
        por_pagina=total,
        total_paginas=1,
    )


async def obter_grafico_barra_feedback(
    ano: int, mes: int, reacao: Optional[str] = None
):
    """Obtém dados para gráfico de barras agrupados por motivo."""
    ano_atual = datetime.now().year
    if ano < ANO_MINIMO:
        raise ValueError(f"Ano deve ser maior ou igual a {ANO_MINIMO}.")
    if ano > ano_atual:
        raise ValueError(f"Ano não pode ser maior que o ano atual ({ano_atual}).")
    try:
        es = __create_elastic_search()
        resultado = await es.buscar_grafico_barra_feedback(ano, mes, reacao)
        return resultado
    except Exception as e:
        logger.error(f"Erro ao obter gráfico de barras: {e}")
        raise HTTPException(
            status_code=500, detail="Erro ao obter gráfico de barras."
        ) from e


async def atualizar_feedback(
    chat_id: str,
    cod_mensagem: str,
    ponto_critico: Optional[bool] = None,
    observacoes_ponto_critico: Optional[str] = None,
    resolvido: Optional[bool] = None,
    motivo_resolucao: Optional[str] = None,
    situacao: Optional[str] = None,
    usuario: Optional[str] = None,
) -> None:
    """
    Atualiza situação de um feedback e registra no histórico.

    Aceita `situacao` explícita (preferencial) ou inferência pelos campos individuais.
    """
    if not chat_id or not cod_mensagem:
        raise ValueError("Chat ID e código da mensagem são obrigatórios")

    usuario = usuario or "Sistema"
    es = __create_elastic_search()

    ponto_critico_anterior = False
    observacoes_anterior = None
    resolvido_anterior = False
    melhoria_anterior = False
    situacao_anterior = "nao_analisado"

    try:
        resultado = await es.elasticsearch_query(f"_doc/{chat_id}", "")
        if resultado.get("found"):
            source = resultado.get("_source", {})
            mensagens = source.get("mensagens", [])
            mensagem = next(
                (m for m in mensagens if m.get("codigo") == cod_mensagem), None
            )
            if mensagem:
                feedback_atual = mensagem.get("feedback", {})
                ponto_critico_anterior = feedback_atual.get("ponto_critico", False)
                observacoes_anterior = feedback_atual.get("observacoes_ponto_critico")

                metadata_atual = await FeedbackMetadataMongo.buscar(
                    chat_id, cod_mensagem
                )
                resolvido_anterior = (
                    metadata_atual.get("resolvido", False) if metadata_atual else False
                )
                melhoria_anterior = (
                    metadata_atual.get("melhoria", False) if metadata_atual else False
                )

                situacao_anterior = _mapear_situacao(
                    ponto_critico_anterior,
                    observacoes_anterior,
                    resolvido_anterior,
                    melhoria_anterior,
                )
    except Exception as e:
        logger.warning(f"Não conseguiu buscar estado anterior: {e}")

    melhoria_flag: Optional[bool] = None

    if situacao is not None:
        situacao_interna = _MAPA_SITUACAO_FRONT_PARA_INTERNO.get(situacao, situacao)
        situacao_nova = situacao_interna

        if situacao_interna == "nao_analisado":
            ponto_critico = False
            observacoes_ponto_critico = None
            resolvido = False
            motivo_resolucao = None
            melhoria_flag = False
        elif situacao_interna == "em_analise":
            ponto_critico = False
            resolvido = False
            motivo_resolucao = None
            melhoria_flag = False
            if observacoes_ponto_critico is None:
                observacoes_ponto_critico = ""
        elif situacao_interna == "critico":
            ponto_critico = True
            resolvido = False
            motivo_resolucao = None
            melhoria_flag = False
        elif situacao_interna == "resolvido":
            resolvido = True
            ponto_critico = False
        elif situacao_interna == "melhoria":
            ponto_critico = False
            resolvido = False
            motivo_resolucao = None
            melhoria_flag = True
        else:
            raise ValueError(
                f"Situação inválida: {situacao}. "
                "Use: pendente, verificado, bug, melhoria, arquivado"
            )
    else:
        novo_ponto_critico = (
            ponto_critico if ponto_critico is not None else ponto_critico_anterior
        )
        novo_resolvido = resolvido if resolvido is not None else resolvido_anterior
        nova_obs = (
            observacoes_ponto_critico
            if observacoes_ponto_critico is not None
            else observacoes_anterior
        )
        situacao_nova = _mapear_situacao(
            novo_ponto_critico,
            nova_obs,
            novo_resolvido,
            melhoria_anterior,
        )

    atualizacoes_es = {}

    if ponto_critico is not None:
        atualizacoes_es["ponto_critico"] = ponto_critico

    if observacoes_ponto_critico is not None:
        atualizacoes_es["observacoes_ponto_critico"] = observacoes_ponto_critico

    tem_atualizacao_mongo = (
        resolvido is not None
        or motivo_resolucao is not None
        or melhoria_flag is not None
    )

    if not atualizacoes_es and not tem_atualizacao_mongo:
        raise ValueError("Nenhum campo para atualizar")

    if atualizacoes_es:
        sucesso = await es.atualizar_feedback(chat_id, cod_mensagem, atualizacoes_es)
        if not sucesso:
            raise HTTPException(
                status_code=404,
                detail="Feedback não encontrado ou não foi possível atualizar no Elasticsearch",
            )

    if tem_atualizacao_mongo:
        sucesso_mongo = await FeedbackMetadataMongo.criar_ou_atualizar(
            chat_id=chat_id,
            mensagem_id=cod_mensagem,
            resolvido=resolvido,
            motivo_resolucao=motivo_resolucao,
            usuario=usuario,
            melhoria=melhoria_flag,
        )
        if not sucesso_mongo:
            logger.error(
                f"Falha ao atualizar MongoDB: chat={chat_id}, msg={cod_mensagem}"
            )

    await _registrar_historico_feedback(
        chat_id=chat_id,
        cod_mensagem=cod_mensagem,
        situacao_anterior=situacao_anterior,
        situacao_nova=situacao_nova,
        observacoes=observacoes_ponto_critico,
        motivo_resolucao=motivo_resolucao,
        usuario=usuario,
    )


async def _registrar_historico_feedback(
    chat_id: str,
    cod_mensagem: str,
    situacao_anterior: str,
    situacao_nova: str,
    observacoes: Optional[str],
    motivo_resolucao: Optional[str],
    usuario: str,
) -> None:
    """Registra UMA entrada no histórico por mudança de situação."""
    try:
        if situacao_anterior == situacao_nova:
            return

        await FeedbackMetadataMongo.registrar_mudanca_historico(
            chat_id=chat_id,
            mensagem_id=cod_mensagem,
            situacao_anterior=situacao_anterior,
            situacao_nova=situacao_nova,
            usuario=usuario,
            observacoes=observacoes
            if situacao_nova in ("em_analise", "critico")
            else None,
            motivo_resolucao=motivo_resolucao if situacao_nova == "resolvido" else None,
        )

    except Exception as e:
        logger.error(f"Erro ao registrar histórico: {e}")


async def obter_historico_feedback(chat_id: str, cod_mensagem: str) -> HistoricoOut:
    """Busca histórico do feedback no MongoDB."""
    try:
        registros = await FeedbackMetadataMongo.buscar_historico(chat_id, cod_mensagem)

        historico_formatado = []

        for registro in registros:
            anterior = MAPA_DESCRICAO_SITUACAO.get(
                registro.get("situacao_anterior"), ""
            )
            nova = MAPA_DESCRICAO_SITUACAO.get(
                registro.get("situacao_nova"), "Nova situação"
            )

            if registro.get("situacao_anterior"):
                descricao = f"Mudou de '{anterior}' para '{nova}'"
            else:
                descricao = f"Marcou como '{nova}'"

            historico_formatado.append(
                {
                    "id": str(registro.get("_id", uuid4())),
                    "entidade_tipo": "feedback",
                    "entidade_id": f"{chat_id}_{cod_mensagem}",
                    "acao": "mudanca_situacao",
                    "descricao": descricao,
                    "usuario_nome": registro.get("usuario", "Sistema"),
                    "data_acao": registro.get("data_acao", ""),
                    "observacoes_equipe": registro.get("observacoes"),
                    "motivo_resolucao": registro.get("motivo_resolucao"),
                }
            )

        return HistoricoOut(
            entidade_tipo="feedback",
            entidade_id=f"{chat_id}_{cod_mensagem}",
            historico=[HistoricoAcaoOut(**h) for h in historico_formatado],
        )

    except Exception as e:
        logger.error(f"Erro ao buscar histórico: {e}")
        import traceback

        traceback.print_exc()
        raise HTTPException(500, detail=f"Erro interno: {str(e)}")


async def buscar_mensagens_chat(chat_id: str) -> list:
    """Busca mensagens de um chat para análise de feedback (sem filtro de usuário)."""
    try:
        es = __create_elastic_search()
        resultado = await es.elasticsearch_query(f"_doc/{chat_id}", "")
        if not resultado.get("found"):
            return []
        return resultado.get("_source", {}).get("mensagens", [])
    except Exception as e:
        logger.error(f"Erro ao buscar mensagens do chat {chat_id}: {e}")
        return []
