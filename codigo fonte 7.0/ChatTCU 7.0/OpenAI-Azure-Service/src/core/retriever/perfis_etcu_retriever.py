import json
import logging
import os
import re
import time
from inspect import isawaitable
from typing import Any, List, Optional, Tuple

from azure.core.exceptions import HttpResponseError
from langchain import schema
from langchain.callbacks.manager import (
    AsyncCallbackManagerForRetrieverRun,
    CallbackManagerForRetrieverRun,
)
from langchain.docstore.document import Document
from langchain.schema.retriever import BaseRetriever
from langchain_core.messages.base import BaseMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from src.core.retriever.base_chattcu_retriever import BaseChatTCURetriever
from src.domain.mensagem import Mensagem
from src.domain.nome_indice_enum import NomeIndiceEnum
from src.domain.tipo_busca_enum import TipoBuscaEnum
from src.domain.trecho import Trecho
from src.infrastructure.cognitive_search.cognitive_search import CognitiveSearch
from src.infrastructure.env import INDEX_NAME_PERFIS_ETCU
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedEntraIDToken

logger = logging.getLogger(__name__)


class PerfisETCURetriever(BaseRetriever, BaseChatTCURetriever):
    """Retriever para Perfis do Siga (e-TCU)."""

    system_message: Mensagem
    usr_roles: Any
    login: str
    llm: Any
    prompt_usuario: str
    top_k: Optional[int] = None
    token: DecodedEntraIDToken
    historico: Optional[List[BaseMessage]] = None

    class Config:
        arbitrary_types_allowed = True

    def _get_relevant_documents(
        self, query: str, *, run_manager: CallbackManagerForRetrieverRun
    ) -> List[Document]:
        raise NotImplementedError("Use _aget_relevant_documents ou execute()")

    async def _aget_relevant_documents(
        self, query: str, *, run_manager: AsyncCallbackManagerForRetrieverRun
    ) -> List[schema.Document]:
        self.prompt_usuario = query
        return await self.get_trechos_relevantes(query)

    def get_perfil_tcu(self, token) -> str:
        if not token:
            return "{}"
        perfil = {}
        try:
            if isinstance(token, DecodedEntraIDToken):
                perfil = {
                    "codigo_usuario": getattr(token, "codigo_usuario", None),
                    "nome": getattr(token, "nome", None),
                    "codigo_lotacao": getattr(token, "codigo_lotacao", None),
                    "lotacao": getattr(token, "lotacao", None),
                    "nome_lotacao_completo": getattr(
                        token, "nome_lotacao_completo", None
                    ),
                    "login": getattr(token, "login", None),
                    "roles": getattr(token, "siga_roles", None)
                    or getattr(token, "entraid_roles", None),
                }
            return json.dumps(perfil, ensure_ascii=False)
        except Exception:
            return str(perfil)

    async def _get_pergunta_parafraseada(self, query: str) -> str:
        """Gera consulta textual curta sem perder entidades-chave (perfil/operação/código)."""
        prompt = """
    Extraia termos de busca para recuperação de perfis SIGA/e-TCU.

    Regras obrigatórias:
    - Preserve nomes de perfil/operação exatamente como aparecem (ex.: "Gabinete de Ministro", "Editar dados do documento").
    - Preserve códigos no padrão R999S999 quando existirem.
    - Não remova termos essenciais de domínio como e-TCU, E-DOC, SIGA.
    - Não inclua explicações.
    - Saída: 1 única linha com termos separados por espaço.
    - Máximo: 18 termos.

    Texto: {query}
    """
        chain = ChatPromptTemplate.from_template(prompt) | self.llm | StrOutputParser()

        try:
            resp = await chain.ainvoke({"query": query})
            search_terms = " ".join((resp or "").strip().split())

            # fallback de segurança: se vier vazio, usa query original limpa
            if not search_terms:
                search_terms = " ".join(query.strip().split())

            # preserva códigos eventualmente perdidos
            codigos = re.findall(r"\bR\d{3}S\d{3}\b", query, flags=re.IGNORECASE)
            for c in codigos:
                if c not in search_terms:
                    search_terms = f"{search_terms} {c}".strip()

            logger.info(">>> Termos de busca extraídos: %s", search_terms)
            return search_terms

        except Exception as e:
            logger.debug("Falha ao extrair termos de busca: %s", e)
            return " ".join(query.strip().split())

    def _resolve_strategy_and_threshold(
        self,
        search_strategy: Optional[str],
        confidence_threshold: Optional[float],
    ) -> Tuple[str, float]:
        # Defaults documentados no código:
        # SEARCH_STRATEGY_PERFIS_ETCU: auto|vector|hybrid (default: auto)
        # SEARCH_CONFIDENCE_THRESHOLD: float (default: 0.78)
        strategy = (
            (
                search_strategy
                or os.getenv("SEARCH_STRATEGY_PERFIS_ETCU", "vector")
                or "auto"
            )
            .strip()
            .lower()
        )
        if strategy not in {"auto", "vector", "hybrid"}:
            logger.warning(
                "SEARCH_STRATEGY_PERFIS_ETCU inválido (%s). Usando 'auto'.", strategy
            )
            strategy = "auto"

        if confidence_threshold is not None:
            threshold = confidence_threshold
        else:
            raw = os.getenv("SEARCH_CONFIDENCE_THRESHOLD", "0.78")
            try:
                threshold = float(raw)
            except Exception:
                logger.warning(
                    "SEARCH_CONFIDENCE_THRESHOLD inválido (%s). Usando 0.78.", raw
                )
                threshold = 0.78

        # clamp defensivo
        threshold = max(0.0, min(1.0, threshold))
        return strategy, threshold

    @staticmethod
    def _safe_float(value: Any) -> Optional[float]:
        try:
            if value is None:
                return None
            return float(value)
        except Exception:
            return None

    def _extract_raw_score(self, doc: dict, strategy: str) -> Optional[float]:
        score = self._safe_float(doc.get("@search.score"))
        if score is not None:
            return score

        # fallback para reranker apenas em contexto semantic/hybrid
        if strategy in {"hybrid", "hybrid_semantic", "semantic"}:
            return self._safe_float(doc.get("@search.reranker_score"))
        return None

    def _normalize_confidence(
        self, raw_top1: Optional[float], results: List[dict], strategy: str
    ) -> Optional[float]:
        if raw_top1 is None:
            return None

        # Escala conhecida [0,1]
        if 0.0 <= raw_top1 <= 1.0:
            return raw_top1

        # Heurística comum para reranker semantic/hybrid (0..4)
        if (
            strategy in {"hybrid", "hybrid_semantic", "semantic"}
            and 0.0 <= raw_top1 <= 4.0
        ):
            return raw_top1 / 4.0

        # Escala desconhecida -> min-max local (defensivo)
        vals = [self._extract_raw_score(d, strategy) for d in results]
        vals = [v for v in vals if v is not None]
        if not vals:
            return None

        v_min, v_max = min(vals), max(vals)
        if abs(v_max - v_min) < 1e-12:
            logger.warning(
                "Normalização min-max local sem variação de score; confiança=0.5 aplicada."
            )
            return 0.5

        logger.warning(
            "Escala de score desconhecida para '%s'; aplicando normalização min-max local.",
            strategy,
        )
        conf = (raw_top1 - v_min) / (v_max - v_min)
        return max(0.0, min(1.0, conf))

    async def _run_strategy_search(
        self,
        cogs: CognitiveSearch,
        strategy: str,
        pergunta_parafraseada: str,
        pergunta_original: Optional[str] = None,
    ) -> Tuple[List[dict], int]:
        t0 = time.time()

        emb_fn = getattr(cogs, "gerar_embedding", None)
        if callable(emb_fn):
            try:
                emb_res = emb_fn(pergunta_parafraseada)
                if isawaitable(emb_res):
                    await emb_res
            except Exception as e:
                logger.debug("Falha ao gerar embedding explicitamente: %s", e)

        fetch_top = max((self.top_k or 10) * 5, 50)

        common_kwargs = dict(
            filtro="funcao_computacional_situacao eq 'Habilitado' and perfil_situacao eq 'Habilitado'",
            selecao=[
                "perfilRecursoId",
                "recurso_seq_cod",
                "funcao_computacional_cod",
                "perfil_nome",
                "perfil_descricao",
                "funcao_computacional_descricao",
                "funcao_computacional_apelido",
                "funcao_computacional_texto_url",
                "recurso_computacional_sigla",
                "recurso_computacional_nome",
                "perfil_url_link_concessao",
                "perfil_tipo_usuario",
            ],
            search_fields=[
                "funcao_computacional_descricao",
                "funcao_computacional_apelido",
                "perfil_nome",
                "perfil_descricao",
                "recurso_computacional_sigla",
                "recurso_computacional_nome",
            ],
            top=fetch_top,
            semantic_configuration_name="perfil_semantic",
        )

        async def _exec_vector(
            search_text: str,
            filtro_override: Optional[str] = None,
            top_override: Optional[int] = None,
        ):
            kwargs = dict(common_kwargs)
            if filtro_override is not None:
                kwargs["filtro"] = filtro_override
            if top_override is not None:
                kwargs["top"] = top_override

            if strategy == "vector":
                return await self._buscar_trechos_compat(
                    cogs,
                    search_text=search_text,
                    using_vectors=True,
                    query_type=None,
                    query_language=None,
                    query_caption=None,
                    fields="perfilVector",
                    **kwargs,
                )
            if strategy == "hybrid":
                return await self._buscar_trechos_compat(
                    cogs,
                    search_text=search_text,
                    using_vectors=True,
                    query_type="semantic",
                    query_language="pt-br",
                    query_caption="extractive",
                    fields="perfilVector",
                    **kwargs,
                )
            raise ValueError(f"Estratégia inválida: {strategy}")

        def _norm(s: Any) -> str:
            return re.sub(
                r"\s+", " ", str(s or "").lower().replace("-", " ").replace("_", " ")
            ).strip()

        # 1) busca vetorial principal
        it1 = await _exec_vector(pergunta_parafraseada)
        res1: List[dict] = [d async for d in it1]

        # 2) reforço com texto original
        res2: List[dict] = []
        if pergunta_original and pergunta_original.strip():
            it2 = await _exec_vector(pergunta_original.strip())
            res2 = [d async for d in it2]

        merged_seed = res1 + res2

        # 3) escolhe funcao_cod alvo e expande por filtro exato dessa função
        funcao_cod_alvo = None
        qn = _norm(pergunta_original or pergunta_parafraseada)
        for d in merged_seed:
            fd = _norm(d.get("funcao_computacional_descricao"))
            fa = _norm(d.get("funcao_computacional_apelido"))
            if qn and (qn in fd or qn in fa or fd in qn):
                funcao_cod_alvo = d.get("funcao_computacional_cod")
                break
        if funcao_cod_alvo is None and merged_seed:
            funcao_cod_alvo = merged_seed[0].get("funcao_computacional_cod")

        res3: List[dict] = []
        if funcao_cod_alvo is not None:
            filtro_funcao = (
                "funcao_computacional_situacao eq 'Habilitado' and "
                "perfil_situacao eq 'Habilitado' and "
                f"funcao_computacional_cod eq {int(funcao_cod_alvo)}"
            )
            it3 = await _exec_vector(
                pergunta_original or pergunta_parafraseada,
                filtro_override=filtro_funcao,
                top_override=max(fetch_top, 200),
            )
            res3 = [d async for d in it3]

        # merge final (prioriza expansão por função)
        merged = res3 + merged_seed

        # dedup por perfil (não por perfil+função), para listar perfis únicos
        seen = set()
        dedup: List[dict] = []
        for d in merged:
            k = d.get("recurso_seq_cod") or d.get("perfilRecursoId")
            if not k or k in seen:
                continue
            seen.add(k)
            dedup.append(d)

        dedup.sort(key=lambda x: float(x.get("@search.score") or 0.0), reverse=True)

        logger.info(
            "perfis_search_debug strategy=%s top_k=%s fetch_top=%s seed=%d expanded=%d final=%d funcao_cod_alvo=%s",
            strategy,
            self.top_k,
            fetch_top,
            len(merged_seed),
            len(res3),
            len(dedup),
            funcao_cod_alvo,
        )

        latency_ms = int((time.time() - t0) * 1000)
        return dedup, latency_ms

    async def get_trechos_relevantes(
        self,
        query: Optional[str] = None,
        historico: Optional[List[BaseMessage]] = None,
        # "vector" | "hybrid" | "auto"
        search_strategy: Optional[str] = None,
        confidence_threshold: Optional[float] = None,
    ) -> List[Document]:
        inicio = time.time()
        self.historico = historico

        if query:
            self.prompt_usuario = query
        elif not getattr(self, "prompt_usuario", None):
            raise ValueError("Nenhuma query fornecida para o retriever de perfis ETCU")

        strategy_requested, threshold = self._resolve_strategy_and_threshold(
            search_strategy=search_strategy,
            confidence_threshold=confidence_threshold,
        )

        self.system_message.arquivos_busca = "Perfis do Siga (e-TCU)"

        index = INDEX_NAME_PERFIS_ETCU
        cogs = CognitiveSearch(
            index_name=index,
            chunk_size=1,
            usr_roles=self.usr_roles,
            login=self.login,
        )

        pergunta_parafraseada = await self._get_pergunta_parafraseada(
            self.prompt_usuario
        )

        perfil_tcu = self.get_perfil_tcu(self.token)
        logger.info("Perfil TCU obtido: %s", perfil_tcu)

        fallback_triggered = False
        top1_confidence = None
        latency_ms_vector = None
        latency_ms_hybrid = None
        strategy_executed = strategy_requested
        results: List[dict] = []

        logger.info(
            "perfis_etcu_retrieval_start=%s",
            json.dumps(
                {
                    "strategy_requested": strategy_requested,
                    "confidence_threshold": threshold,
                },
                ensure_ascii=False,
            ),
        )

        if strategy_requested == "hybrid":
            results, latency_ms_hybrid = await self._run_strategy_search(
                cogs,
                "hybrid",
                pergunta_parafraseada,
                pergunta_original=self.prompt_usuario,
            )
            strategy_executed = "hybrid"

        elif strategy_requested == "vector":
            try:
                results, latency_ms_vector = await self._run_strategy_search(
                    cogs,
                    "vector",
                    pergunta_parafraseada,
                    pergunta_original=self.prompt_usuario,
                )
                strategy_executed = "vector"
            except Exception as e:
                logger.warning(
                    "Falha em busca vector; acionando contingência hybrid. erro=%s", e
                )
                fallback_triggered = True
                results, latency_ms_hybrid = await self._run_strategy_search(
                    cogs, "hybrid", pergunta_parafraseada
                )
                strategy_executed = "hybrid"

        else:  # auto
            try:
                vector_results, latency_ms_vector = await self._run_strategy_search(
                    cogs, "vector", pergunta_parafraseada
                )
                raw_top1 = (
                    self._extract_raw_score(vector_results[0], "vector")
                    if vector_results
                    else None
                )
                top1_confidence = self._normalize_confidence(
                    raw_top1, vector_results, "vector"
                )

                if (top1_confidence is None) or (top1_confidence < threshold):
                    fallback_triggered = True
                    results, latency_ms_hybrid = await self._run_strategy_search(
                        cogs, "hybrid", pergunta_parafraseada
                    )
                    strategy_executed = "hybrid"
                else:
                    results = vector_results
                    strategy_executed = "vector"

            except Exception as e:
                logger.warning(
                    "Erro transitório na estratégia vector (auto); fallback para hybrid. erro=%s",
                    e,
                )
                fallback_triggered = True
                results, latency_ms_hybrid = await self._run_strategy_search(
                    cogs, "hybrid", pergunta_parafraseada
                )
                strategy_executed = "hybrid"

        # Ordenação defensiva por score desc
        try:
            results.sort(
                key=lambda d: self._extract_raw_score(d, strategy_executed) or 0.0,
                reverse=True,
            )
        except Exception:
            logger.debug(
                "Não foi possível ordenar os resultados por score; mantendo ordem original"
            )

        # ---- ajuste: priorizar perfil informado na pergunta (tipo B) ----
        def _norm(v: Any) -> str:
            txt = str(v or "").lower().strip()
            txt = re.sub(r"\s+", " ", txt)
            return txt

        def _extrair_perfil_informado(pergunta: str) -> Optional[str]:
            if not pergunta:
                return None
            m = re.search(
                r"\bperfil\s+(.+?)(?:\s+deveria|\s+pode|\s+consegue|\?|$)",
                pergunta,
                flags=re.IGNORECASE,
            )
            if not m:
                return None
            nome = " ".join(m.group(1).split()).strip()
            return nome if len(nome) >= 3 else None

        perfil_informado = _extrair_perfil_informado(self.prompt_usuario or "")
        if perfil_informado:
            alvo = _norm(perfil_informado)

            def _is_match(doc: dict) -> bool:
                nome = _norm(doc.get("perfil_nome"))
                return alvo in nome or nome in alvo

            matches = [d for d in results if _is_match(d)]

            # fallback: busca vetorial específica do perfil informado
            if not matches:
                try:
                    extra_iter = await self._buscar_trechos_compat(
                        cogs,
                        search_text=perfil_informado,
                        using_vectors=True,
                        query_type=None,
                        query_language=None,
                        query_caption=None,
                        fields="perfilVector",
                        filtro="funcao_computacional_situacao eq 'Habilitado' and perfil_situacao eq 'Habilitado'",
                        selecao=[
                            "perfilRecursoId",
                            "recurso_seq_cod",
                            "funcao_computacional_cod",
                            "perfil_nome",
                            "perfil_descricao",
                            "funcao_computacional_descricao",
                            "funcao_computacional_apelido",
                            "funcao_computacional_texto_url",
                            "recurso_computacional_sigla",
                            "recurso_computacional_nome",
                            "perfil_url_link_concessao",
                            "perfil_tipo_usuario",
                        ],
                        search_fields=["perfil_nome", "perfil_descricao"],
                        top=max(self.top_k or 15, 20),
                        semantic_configuration_name="perfil_semantic",
                    )
                    extra = [d async for d in extra_iter]
                    if extra:
                        merged = results + extra
                        seen = set()
                        dedup = []
                        for d in merged:
                            k = d.get("perfilRecursoId") or d.get("recurso_seq_cod")
                            if not k or k in seen:
                                continue
                            seen.add(k)
                            dedup.append(d)
                        results = dedup
                        matches = [d for d in results if _is_match(d)]
                except Exception as e:
                    logger.debug("Falha na busca específica do perfil informado: %s", e)

            if matches:
                non_matches = [d for d in results if d not in matches]
                results = matches + non_matches

            logger.info(
                "perfil_informado='%s' matches=%d total=%d",
                perfil_informado,
                len(matches),
                len(results),
            )
        # ---- fim do ajuste ----

        docs = []
        trechos = []
        i = 1

        def _safe_text(v: Any) -> str:
            return str(v or "").replace("\n", " ").replace("\r", " ").strip()

        for doc in results:
            nome = _safe_text(doc.get("perfil_nome"))
            cod = _safe_text(doc.get("recurso_seq_cod"))
            descricao = _safe_text(doc.get("perfil_descricao"))
            url = (
                _safe_text(doc.get("perfil_url_link_concessao"))
                .replace("\r", "")
                .strip()
            )
            tipos = _safe_text(doc.get("perfil_tipo_usuario")).replace(" | ", ", ")
            funcao_comp = _safe_text(doc.get("funcao_computacional_descricao"))

            conteudo = (
                f"{i}. {nome} ({cod}): \n"
                f"   - Descrição: {descricao}\n"
                f"   - Função computacional associada: {funcao_comp}\n"
                f"   - Link para solicitar o serviço: {url} \n"
                f"   - Tipos de usuários com acesso: {tipos} \n\n"
                f"   - Scores: {doc.get('@search.score')} \n"
            )
            i += 1

            docs.append(
                Document(
                    page_content=conteudo,
                    metadata={"source": doc.get("perfil_nome")},
                )
            )

            trechos.append(
                Trecho(
                    pagina_arquivo=None,
                    conteudo=conteudo,
                    parametro_tamanho_trecho=None,
                    search_score=doc.get("@search.score"),
                    id_registro=doc.get("perfil_nome"),
                    link_sistema=doc.get("perfil_url_link_concessao"),
                )
            )

        self.system_message.trechos = trechos
        self.system_message.parametro_tipo_busca = TipoBuscaEnum.SEMANTIC
        self.system_message.parametro_nome_indice_busca = NomeIndiceEnum.PERFISETCU
        self.system_message.parametro_quantidade_trechos_relevantes_busca = self.top_k

        await self.set_data_atualizacao_base_conhecimento(
            "PERFISETCU", self.system_message
        )
        Bcolors.print_bold_blue(
            f"Perfis ETCU data: {self.system_message.data_atualizacao_base_conhecimento}, base\
                                {self.system_message.arquivos_busca} "
        )

        latency_ms_total = int((time.time() - inicio) * 1000)
        logger.info(
            "perfis_etcu_retrieval_end=%s",
            json.dumps(
                {
                    "strategy_requested": strategy_requested,
                    "strategy_executed": strategy_executed,
                    "fallback_triggered": fallback_triggered,
                    "top1_confidence": top1_confidence,
                    "confidence_threshold": threshold,
                    "latency_ms_vector": latency_ms_vector,
                    "latency_ms_hybrid": latency_ms_hybrid,
                    "latency_ms_total": latency_ms_total,
                    "results_count": len(results),
                },
                ensure_ascii=False,
            ),
        )

        logger.info("## Tempo total do Retriever: %.2fs", (time.time() - inicio))
        return docs

    def _patch_perfis_vector_field(self, cogs: CognitiveSearch) -> None:
        """
        Força o uso de perfilVector mesmo em versões antigas de CognitiveSearch
        que chamam _get_vetores(search_text, top) sem 'fields'.
        """
        if getattr(cogs, "_perfis_vector_patched", False):
            return

        # bound method
        original_get_vetores = cogs._get_vetores

        async def _wrapped_get_vetores(
            _self, question, top, fields: str = "perfilVector"
        ):
            try:
                # versão nova/antiga que aceita fields
                return await original_get_vetores(question, top, fields)
            except TypeError:
                # versão que só aceita (question, top)
                return await original_get_vetores(question, top)

        cogs._get_vetores = _wrapped_get_vetores.__get__(cogs, cogs.__class__)
        cogs._perfis_vector_patched = True

    async def _buscar_trechos_compat(self, cogs: CognitiveSearch, **kwargs):
        self._patch_perfis_vector_field(cogs)

        try:
            return await cogs.buscar_trechos_relevantes(**kwargs)
        except TypeError as e:
            msg = str(e)
            if (
                "unexpected keyword argument" in msg
                or "_get_vetores" in msg
                or "were given" in msg
            ):
                k2 = dict(kwargs)
                k2.pop("fields", None)
                k2.pop("query_answer", None)
                k2.pop("query_answer_count", None)
                k2.pop("query_answer_threshold", None)
                return await cogs.buscar_trechos_relevantes(**k2)
            raise
        except HttpResponseError as e:
            msg = str(e)
            if "Unknown field 'conteudoVector'" in msg:
                # retry após patch (garantia)
                self._patch_perfis_vector_field(cogs)
                k2 = dict(kwargs)
                k2["fields"] = "perfilVector"
                return await cogs.buscar_trechos_relevantes(**k2)
            raise

    # alias para evitar quebra se algum ponto usar nome antigo
    async def _buscar_trechos_cs_compat(self, cogs: CognitiveSearch, **kwargs):
        return await self._buscar_trechos_compat(cogs, **kwargs)

    async def execute(self, historico: Optional[List[BaseMessage]] = None):
        # logger.info("execute() recebeu histórico: %s entrada(s)", len(historico) if historico else 0)
        return await self.get_trechos_relevantes(historico=historico)
