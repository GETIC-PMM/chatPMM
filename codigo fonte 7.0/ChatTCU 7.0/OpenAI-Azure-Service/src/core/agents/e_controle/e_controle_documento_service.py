import logging
import re
from typing import Any, List, Optional

from src.core.agents.e_controle.tipo_documento_input import TipoDocumentoEControle
from src.infrastructure.cognitive_search.econtrole_cs import EControleCS
from src.infrastructure.env import INDEX_NAME_E_CONTROLE

logger = logging.getLogger(__name__)


class EControleDocumentoService:
    def __init__(
        self,
        index_name: str = INDEX_NAME_E_CONTROLE,
        usr_roles: Optional[Any] = None,
        login: Optional[str] = None,
    ):
        self.index_name = index_name
        self.usr_roles = usr_roles
        self.login = login

    async def ensure_search_index(self):
        cs = EControleCS(
            index_name=self.index_name,
            chunk_size=1,
            usr_roles=self.usr_roles,
            login=self.login,
        )

        existe = await cs.verifica_existencia_indice()
        if not existe:
            logger.info(f"Índice '{self.index_name}' não existe. Criando...")
            await cs.cria_indice()
            logger.info(f"Índice '{self.index_name}' criado com sucesso!")
        else:
            logger.debug(f"Índice '{self.index_name}' já existe.")

    @staticmethod
    def _extrair_id_base(doc_id: str) -> tuple:
        if not doc_id:
            return doc_id, None

        doc_id = doc_id.strip()

        # Padrão: alguma_coisa-[4 ou mais dígitos]
        match = re.match(r"^(.+?)-(\d{4,})$", doc_id)
        if match:
            id_base = match.group(1)
            numero_trecho = match.group(2)
            logger.debug(
                f"ID com sufixo de trecho detectado: {doc_id} "
                f"base: {id_base}, trecho: {numero_trecho}"
            )
            return id_base, numero_trecho

        logger.debug(f"ID sem sufixo de trecho: {doc_id}")
        return doc_id, None

    async def buscar_por_id(self, doc_id: str) -> Optional[TipoDocumentoEControle]:
        id_base, numero_trecho = self._extrair_id_base(doc_id)

        logger.info(
            f"Buscando documento - fornecido: {doc_id}, "
            f"base: {id_base}, trecho: {numero_trecho}"
        )

        cs = EControleCS(
            index_name=self.index_name,
            chunk_size=1,
            usr_roles=self.usr_roles,
            login=self.login,
        )

        # Tenta busca 1: ID exato (se houver sufixo, busca o ID completo)
        if numero_trecho:
            try:
                logger.debug(f"Tentativa 1: Buscando por ID exato: {doc_id}")
                resultado = await cs.buscar_por_id(doc_id)
                if resultado:
                    logger.info(f"Documento encontrado por ID exato: {doc_id}")
                    documento = TipoDocumentoEControle.from_search_result(resultado)
                    return documento
            except (ValueError, KeyError):
                logger.debug(
                    f"ID exato não encontrado ({doc_id}), tentando por ID base"
                )

        # Tenta busca 2: ID base (usa busca por similaridade textual)
        try:
            logger.debug(f"Tentativa 2: Buscando por ID base: {id_base}")
            resultado = await cs.buscar_por_id_base(id_base)
            if resultado:
                logger.info(f"Documento encontrado por ID base: {id_base}")
                documento = TipoDocumentoEControle.from_search_result(resultado)
                return documento
        except (ValueError, KeyError) as e:
            logger.debug(f"Erro ao buscar por ID base: {e}")

        # Se chegou aqui, documento não foi encontrado
        logger.warning(
            f"Documento não encontrado no índice {self.index_name} "
            f"(fornecido: {doc_id}, base: {id_base})"
        )
        return None

    async def buscar_por_acao_controle(
        self, acao_controle: str, top: int = 100
    ) -> List[TipoDocumentoEControle]:
        cs = EControleCS(
            index_name=self.index_name,
            chunk_size=1,
            usr_roles=self.usr_roles,
            login=self.login,
        )

        try:
            resultados = await cs.buscar_por_acao_controle(acao_controle)
        except Exception:
            logger.exception(
                f"Erro ao buscar documentos da ação de controle {acao_controle}"
            )
            raise

        # Deduplica por ID base (já que pode ter múltiplos trechos do mesmo documento)
        documentos_dict = {}
        for resultado in resultados:
            documento = TipoDocumentoEControle.from_search_result(resultado)
            id_base, _ = self._extrair_id_base(documento.id)

            # Mantém apenas o primeiro trecho de cada documento
            if id_base not in documentos_dict:
                documentos_dict[id_base] = documento
                logger.debug(f"Adicionado documento: {id_base}")

        documentos = list(documentos_dict.values())
        logger.info(
            f"Encontrados {len(documentos)} documentos únicos "
            f"(de {len(resultados)} trechos) para ação {acao_controle}"
        )
        return documentos

    async def reindexar_documento_por_acao_e_ged(
        self,
        acao_controle: str,
        codigo_ged: int,
        carregar_documentos_fn,
        # mantido para compatibilidade, mas ignorado se existirem docs
        numero_versao: int | None = None,
    ) -> dict:
        if not acao_controle or not codigo_ged:
            raise ValueError("acao_controle e codigo_ged são obrigatórios.")

        cs = EControleCS(
            index_name=self.index_name,
            chunk_size=1,
            usr_roles=self.usr_roles,
            login=self.login,
        )

        existentes = await cs.buscar_por_acao_e_codigo_ged(
            acao_controle=acao_controle,
            codigo_ged=codigo_ged,
        )

        # Determina próxima versão: max existente + 1, ou numero_versao passado se não houver docs
        versoes_existentes = [
            doc.get("numero_versao")
            for doc in existentes
            if doc.get("numero_versao") is not None
        ]
        if versoes_existentes:
            nova_versao = max(versoes_existentes) + 1
        else:
            nova_versao = numero_versao if numero_versao is not None else 1

        logger.info(
            "[E-Controle] GED=%s acao=%s | versões encontradas=%s | nova versão=%s",
            codigo_ged,
            acao_controle,
            versoes_existentes,
            nova_versao,
        )

        removidos = await cs.excluir_documentos_por_acao_e_codigo_ged(
            acao_controle=acao_controle,
            codigo_ged=codigo_ged,
            # remove todas as versões anteriores
            manter_versao=None,
        )

        documentos = await carregar_documentos_fn(
            acao_controle=acao_controle,
            codigo_ged=codigo_ged,
            numero_versao=nova_versao,
        )

        if not documentos:
            logger.warning(
                "[E-Controle] Nenhum documento retornado pelo loader. GED=%s",
                codigo_ged,
            )
            return {
                "nova_versao": nova_versao,
                "total_existentes_antes": len(existentes),
                "total_removidos": removidos,
                "total_reindexados": 0,
            }

        sections = cs.create_sections_econtrole(documentos)
        await cs.popular_indice(sections)

        return {
            "nova_versao": nova_versao,
            "total_existentes_antes": len(existentes),
            "total_removidos": removidos,
            "total_reindexados": len(documentos),
        }
