"""
Motor de migracoes estilo Flyway para preparar o banco de dados
Executa migracoes em ordem e registra no migration_logs

NOTAS:
- Database e coleção são criados automaticamente pelo MongoDB/CosmosDB
  quando se acessa db[nome_database] e db[nome_database][nome_collection]
- Indices são criados na coleção existente ou vazia
- Inserção de documentos cria a coleção se não existir
- Compatível com CosmosDB (mesmo behavior do MongoDB)
"""

import json
import logging
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List

from src.infrastructure.env import DB_MIGRATIONS_ATIVO
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.migracoes.tipo_migracao import TipoMigracao
from src.migracoes.tipo_operacao import TipoOperacao

logger = logging.getLogger(__name__)

# Diretório de migracoes
MIGRATIONS_DIR = Path(__file__).parent / "scripts"

# Constantes de lock distribuído
LOCK_TIMEOUT_SECONDS = 300
LOCK_COLLECTION_NAME = "migration_locks"


class CosmoDBMotorMigracoes:
    """
    Motor que executa migracoes em ordem versão.
    Similar ao Flyway - verifica quais já foram executadas e pula as repetidas.

    Usa lock distribuído para sincronizar entre múltiplos pods.
    """

    def __init__(self):
        self.db_connection = None
        self.migration_logs_collection = None
        self.locks_collection = None

    async def inicializar(self, mongo_client):
        """
        Preparar o engine com acesso ao banco de dados
        """
        self.db_connection = mongo_client
        from src.infrastructure.env import (
            COLLECTION_NAME_MIGRATIONS_LOG,
            DB_NAME_MIGRATIONS,
        )

        db = mongo_client.client[DB_NAME_MIGRATIONS]
        self.migration_logs_collection = db[COLLECTION_NAME_MIGRATIONS_LOG]
        self.locks_collection = db[LOCK_COLLECTION_NAME]

        # Garantir índice em migration_logs (ignorar se falhar - CosmosDB não permite alguns tipos)
        try:
            await self.migration_logs_collection.create_index(
                "script_index", unique=False, background=True
            )
            logger.info("Coleção de migration_logs pronta")
        except Exception as e:
            logger.warning(
                f"Índice de migration_logs não criado (normal no CosmosDB): {e}"
            )
            logger.info("Coleção de migration_logs pronta (sem índice)")

        # Criar TTL index no locks para limpeza automática de locks expirados
        try:
            await self.locks_collection.create_index("expires_at", expireAfterSeconds=0)
            logger.info("Coleção de migration_locks pronta com TTL index")
        except Exception as e:
            logger.warning(f"TTL index em migration_locks não criado: {e}")

    async def executar_todas_as_migrations(self) -> Dict[str, Any]:
        """
        Descobrir e executar todas as migracoes pendentes

        Retorna um dicionário com:
        - executadas: lista de scripts executados
        - falhadas: lista de scripts que falharam
        - puladas: lista de scripts já executadas antes
        - tempo_total_ms: tempo total em ms
        """
        # Adquirir lock distribuído
        lock_id = None
        try:
            lock_id = await self._adquirir_lock()
            if not lock_id:
                logger.warning("Não conseguiu adquirir lock de migracoes. Abortando.")
                return {
                    "executadas": [],
                    "falhadas": [],
                    "tempo_total_ms": 0,
                    "erro": "Não conseguiu adquirir lock de migracoes",
                }

            logger.info(f"Lock de migracoes adquirido: {lock_id}")
            tempo_inicio = time.time()

            # Descobrir todos os arquivos de migration
            migration_files = self._descobrir_migrations()

            if not migration_files:
                logger.info("Nenhuma migration encontrada")
                return {
                    "executadas": [],
                    "falhadas": [],
                    "tempo_total_ms": 0,
                }

            logger.info(f"Encontradas {len(migration_files)} migracoes")

            executadas = []
            falhadas = []
            puladas = []

            for migration_file in migration_files:
                script_index = migration_file["script_index"]
                nome_arquivo = migration_file["nome_arquivo"]

                # Verificar se já foi executada
                ja_executada = await self._verificar_se_executada(script_index)

                if ja_executada:
                    logger.info(f"Pulando migration já executada: {script_index}")
                    puladas.append(script_index)
                    continue

                # Executar a migration
                try:
                    tempo_exec_inicio = time.time()

                    resultado = await self._executar_migration(
                        migration_file["caminho"], script_index
                    )

                    tempo_exec_ms = (time.time() - tempo_exec_inicio) * 1000

                    # Registrar sucesso
                    await self._registrar_log_migracao(
                        script_index=script_index,
                        nome_arquivo=nome_arquivo,
                        sucesso=True,
                        mensagem=resultado.get("mensagem", "Executada com sucesso"),
                        tempo_execucao_ms=tempo_exec_ms,
                    )

                    executadas.append(script_index)
                    logger.info(
                        f"Migration executada: {script_index} ({tempo_exec_ms:.0f}ms)"
                    )

                except Exception as e:
                    logger.error(f"Erro ao executar migration {script_index}: {e}")

                    # Registrar falha
                    await self._registrar_log_migracao(
                        script_index=script_index,
                        nome_arquivo=nome_arquivo,
                        sucesso=False,
                        mensagem=f"Erro: {str(e)}",
                        tempo_execucao_ms=None,
                    )

                    falhadas.append(script_index)

            tempo_total_ms = (time.time() - tempo_inicio) * 1000

            resultado_final = {
                "executadas": executadas,
                "falhadas": falhadas,
                "tempo_total_ms": tempo_total_ms,
                "total": len(migration_files),
            }

            logger.info(f"Migrations completadas: {resultado_final}")

            return resultado_final

        finally:
            # Liberar lock distribuído
            if lock_id:
                try:
                    await self._liberar_lock(lock_id)
                    logger.info("Lock de migracoes liberado")
                except Exception as e:
                    logger.error(f"Erro ao liberar lock: {e}")

    def _descobrir_migrations(self) -> List[Dict[str, str]]:
        """
        Descobrir todos os arquivos v*.json em ordem (padrão Flyway para JSON)
        Formato: v<numero>__<descricao>.json (ex: v1__create_indices.json)
        Retorna lista de dicts com: script_index, nome_arquivo, caminho
        """
        if not MIGRATIONS_DIR.exists():
            logger.warning(f"Diretório de migracoes não encontrado: {MIGRATIONS_DIR}")
            return []

        arquivos = []

        # Procurar arquivos v*.json (padrão Flyway: v1__desc.json, v2__desc.json, etc)
        for arquivo in sorted(MIGRATIONS_DIR.glob("v*.json")):
            if arquivo.name.startswith("modelos_do_env.json"):
                # Arquivo de dados, não é migration em si
                continue

            # Extrair script_index (ex: v1 de v1__create_indices.json)
            match = re.match(r"(v\d+)__", arquivo.name)
            if match:
                script_index = match.group(1)
                arquivos.append(
                    {
                        "script_index": script_index,
                        "nome_arquivo": arquivo.name,
                        "caminho": str(arquivo),
                    }
                )

        return arquivos

    async def _verificar_se_executada(self, script_index: str) -> bool:
        """
        Verificar se uma migration já foi executada
        """
        try:
            log = await self.migration_logs_collection.find_one(
                {"script_index": script_index}
            )
            return log is not None
        except Exception as e:
            logger.error(f"Erro ao verificar migration {script_index}: {e}")
            return False

    async def _executar_migration(
        self, caminho_arquivo: str, script_index: str
    ) -> Dict[str, Any]:
        """
        Executar uma migration específica
        """
        with open(caminho_arquivo, "r") as f:
            config = json.load(f)

        tipo_str = config.get("tipo")

        try:
            tipo_migracao = TipoMigracao(tipo_str)
        except ValueError:
            raise ValueError(f"Tipo de migration desconhecido: {tipo_str}")

        if tipo_migracao == TipoMigracao.CRIAR_INDICES:
            return await self._executar_migracao_indices(config)
        elif tipo_migracao == TipoMigracao.ADICIONAR_DADOS:
            return await self._executar_migracao_dados(config, script_index)
        elif tipo_migracao == TipoMigracao.ATUALIZAR_DADOS:
            return await self._executar_migracao_update(config)
        else:
            raise ValueError(f"Tipo de migration não suportado: {tipo_migracao}")

    async def _executar_migracao_indices(
        self, config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Executar migration de índices
        """
        database_nome = config.get("database")
        if not database_nome:
            raise ValueError("Campo 'database' não encontrado na migration de índices")

        colecao_nome = config.get("colecao")
        if not colecao_nome:
            raise ValueError("Campo 'colecao' não encontrado na migration de índices")

        # Criar database e coleção automaticamente se não existirem
        db = self.db_connection.client[database_nome]
        logger.info(f"Usando database: {database_nome}")

        # Motor cria coleção automaticamente ao inserir aqui apenas obtemos referência
        colecao = db[colecao_nome]
        logger.info(f"Usando coleção: {colecao_nome}")

        indices = config.get("indices", [])
        indices_criados = 0

        for indice in indices:
            try:
                campos = indice.get("campos", [])
                opcoes = indice.get("opcoes", {})

                # Converter para formato do PyMongo
                campos_spec = [(c["nome"], c.get("ordem", 1)) for c in campos]

                await colecao.create_index(campos_spec, **opcoes)
                indices_criados += 1
                logger.info(f"Índice criado: {indice.get('nome')}")

            except Exception as e:
                nome_indice = indice.get("nome")
                erro_str = str(e).lower()

                # CosmosDB: índice único não pode ser modificado (erro esperado)
                if "unique index cannot be modified" in erro_str:
                    logger.info(
                        f"Índice {nome_indice} já existe com restrição única (CosmosDB). Ignorando."
                    )
                    # Contar como sucesso (índice já existe)
                    indices_criados += 1

                # MongoDB/CosmosDB: índice já existe com mesmo nome
                elif "already exists" in erro_str or "index.*with name" in erro_str:
                    logger.info(f"Índice {nome_indice} já existe. Ignorando.")
                    # Contar como sucesso (índice já existe)
                    indices_criados += 1
                else:
                    # Erro inesperado - log e continua
                    logger.warning(f"Erro ao criar índice {nome_indice}: {e}")

        return {
            "mensagem": f"{indices_criados} índices criados",
            "indices_criados": indices_criados,
        }

    async def _executar_migracao_dados(
        self, config: Dict[str, Any], script_index: str
    ) -> Dict[str, Any]:
        """
        Executar migration de dados (insere documentos iniciais)

        Suporta duas modalidades via campo "documentos":
        - Lista/dict embutido diretamente: documentos = [...]
        - Nome de arquivo: documentos = "arquivo.json"

        Database e coleção são criados automaticamente se não existirem.
        """
        database_nome = config.get("database")
        if not database_nome:
            raise ValueError("Campo 'database' não encontrado na migration de dados")

        colecao_nome = config.get("colecao")
        if not colecao_nome:
            raise ValueError("Campo 'colecao' não encontrado na migration de dados")

        # Criar database e coleção automaticamente se não existirem
        db = self.db_connection.client[database_nome]
        logger.info(f"Usando database: {database_nome}")

        colecao = db[colecao_nome]
        logger.info(f"Usando coleção: {colecao_nome}")

        documentos_config = config.get("documentos")
        if not documentos_config:
            return {"mensagem": "Campo 'documentos' não encontrado na migration"}

        documentos = None

        # Opção 1: Verificar se é string (nome de arquivo)
        if isinstance(documentos_config, str):
            caminho_dados = MIGRATIONS_DIR / documentos_config

            if not caminho_dados.exists():
                raise FileNotFoundError(
                    f"Arquivo de dados não encontrado: {caminho_dados}"
                )

            with open(caminho_dados, "r", encoding="utf-8") as f:
                documentos = json.load(f)
            logger.info(f"Carregando dados do arquivo: {documentos_config}")

        # Opção 2: É dict ou lista (embutido)
        else:
            documentos = documentos_config
            logger.info("Carregando dados embutidos (lista/dict)")

        if not documentos:
            return {"mensagem": "Nenhum documento para inserir"}

        # Converter dict de modelos em lista de documentos
        if isinstance(documentos, dict):
            lista_documentos = []
            for model_key, modelo_data in documentos.items():
                doc = modelo_data.copy()
                doc["model_key"] = model_key
                lista_documentos.append(doc)
        else:
            lista_documentos = documentos

        # Obter opcoes de insert do campo "opcoes" da migration
        # Estas são opções passadas diretamente para insert_many()
        opcoes = config.get("opcoes", {})
        ordered = opcoes.get("ordered", False)

        # Inserir com opcoes especificadas
        try:
            # insert_many(documentos, ordered=True/False)
            # - ordered=True: insere sequencialmente, para na primeira falha
            # - ordered=False (padrão): insere independentemente, continua mesmo com falhas
            # Permite capturar sucesso parcial (ex: 32/33 documentos inseridos)
            resultado = await colecao.insert_many(lista_documentos, ordered=ordered)
            insertados = len(resultado.inserted_ids)
            logger.info(f"Inseridos {insertados} documentos")
            return {
                "mensagem": f"{insertados} modelos inseridos",
                "documentos_inseridos": insertados,
            }
        except Exception as e:
            # insertMany com ordered=False pode retornar erro mesmo com alguns documentos inseridos
            logger.warning(f"Erro ao inserir dados: {e}")

            # Contar quantos foram realmente inseridos
            total_documentos = await colecao.count_documents({})
            return {
                "mensagem": f"Inserção parcial - {total_documentos} documentos no total",
                "documentos_totais": total_documentos,
            }

    async def _registrar_log_migracao(
        self,
        script_index: str,
        nome_arquivo: str,
        sucesso: bool,
        mensagem: str,
        tempo_execucao_ms: float = None,
    ) -> None:
        """
        Registrar resultado da migração no migration_logs
        """
        try:
            log_doc = {
                "script_index": script_index,
                "nome_arquivo": nome_arquivo,
                "data_hora": datetime.now(timezone.utc),
                "sucesso": sucesso,
                "mensagem": mensagem,
                "tempo_execucao_ms": tempo_execucao_ms,
            }

            await self.migration_logs_collection.insert_one(log_doc)

        except Exception as e:
            logger.error(f"Erro ao registrar log de migração: {e}")

    async def _adquirir_lock(self) -> str | None:
        """
        Adquirir lock distribuído para sincronizar migracoes entre pods.

        Retorna um ID do lock se conseguir, None se falhar.
        """
        import uuid

        lock_id = str(uuid.uuid4())
        expires_at = datetime.now(timezone.utc) + timedelta(
            seconds=LOCK_TIMEOUT_SECONDS
        )

        try:
            resultado = await self.locks_collection.update_one(
                {"_id": "migracoes"},
                {
                    "$setOnInsert": {
                        "lock_id": lock_id,
                        "criado_em": datetime.now(timezone.utc),
                        "expires_at": expires_at,
                        "pod_id": logger.name,
                    }
                },
                upsert=True,
            )

            # Se conseguiu inserir (upserted) ou não modificou nada,
            # tenta verificar se conseguiu o lock
            lock_doc = await self.locks_collection.find_one({"_id": "migracoes"})

            if lock_doc and lock_doc.get("lock_id") == lock_id:
                logger.info(f"Lock adquirido: {lock_id}")
                return lock_id

            # Se o lock existe e não é nosso, tenta esperar
            if lock_doc and lock_doc.get("expires_at"):
                expira_em = (
                    lock_doc["expires_at"] - datetime.now(timezone.utc)
                ).total_seconds()
                if expira_em > 0:
                    logger.warning(
                        f"Lock de migracoes já está em uso. Expira em {expira_em:.0f}s"
                    )
                    return None

            # Lock expirado, tentar substituir
            resultado = await self.locks_collection.replace_one(
                {"_id": "migracoes", "expires_at": {"$lt": datetime.now(timezone.utc)}},
                {
                    "_id": "migracoes",
                    "lock_id": lock_id,
                    "criado_em": datetime.now(timezone.utc),
                    "expires_at": expires_at,
                    "pod_id": logger.name,
                },
            )

            if resultado.modified_count > 0:
                logger.info(f"Lock expirado substituído: {lock_id}")
                return lock_id

            return None

        except Exception as e:
            logger.error(f"Erro ao adquirir lock: {e}")
            return None

    async def _liberar_lock(self, lock_id: str):
        """
        Liberar lock distribuído após conclusão das migracoes.
        """
        try:
            resultado = await self.locks_collection.delete_one(
                {"_id": "migracoes", "lock_id": lock_id}
            )

            if resultado.deleted_count > 0:
                logger.info(f"Lock liberado: {lock_id}")
            else:
                logger.warning(f"Lock não encontrado para liberar: {lock_id}")

        except Exception as e:
            logger.error(f"Erro ao liberar lock: {e}")

    async def _executar_migracao_update(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Executar migration de atualização de documentos.
        Suporta operações bulk_write para atualizar múltiplos documentos.
        """
        database_nome = config.get("database")
        if not database_nome:
            raise ValueError("Campo 'database' não encontrado na migration de update")

        colecao_nome = config.get("colecao")
        if not colecao_nome:
            raise ValueError("Campo 'colecao' não encontrado na migration de update")

        db = self.db_connection.client[database_nome]
        logger.info(f"Usando database: {database_nome}")

        colecao = db[colecao_nome]
        logger.info(f"Usando coleção: {colecao_nome}")

        operacoes = config.get("operacoes", [])
        if not operacoes:
            return {"mensagem": "Nenhuma operação de update encontrada"}

        total_modificados = 0
        total_operacoes = len(operacoes)

        for idx, operacao in enumerate(operacoes):
            tipo_op = operacao.get("tipo", None)
            filtro = operacao.get("filtro", {})
            atualizacao = operacao.get("atualizacao", {})
            opcoes = operacao.get("opcoes", {})

            try:
                if tipo_op == TipoOperacao.ATUALIZAR_UM.value:
                    resultado = await colecao.update_one(filtro, atualizacao, **opcoes)
                    modificados = resultado.modified_count
                    logger.info(
                        f"Operação {idx + 1}/{total_operacoes}: "
                        f"{TipoOperacao.ATUALIZAR_UM.value} modificou {modificados} documento"
                    )

                elif tipo_op == TipoOperacao.ATUALIZAR_MUITOS.value:
                    resultado = await colecao.update_many(filtro, atualizacao, **opcoes)
                    modificados = resultado.modified_count
                    logger.info(
                        f"Operação {idx + 1}/{total_operacoes}: "
                        f"{TipoOperacao.ATUALIZAR_MUITOS.value} modificou {modificados} documentos"
                    )

                elif tipo_op == TipoOperacao.SUBISTITUIR_UM.value:
                    resultado = await colecao.replace_one(filtro, atualizacao, **opcoes)
                    modificados = resultado.modified_count
                    logger.info(
                        f"Operação {idx + 1}/{total_operacoes}: "
                        f"{TipoOperacao.SUBISTITUIR_UM.value}modificou {modificados} documento"
                    )

                else:
                    logger.warning(f"Tipo de operação desconhecido: {tipo_op}")
                    continue

                total_modificados += modificados

            except Exception as e:
                logger.error(
                    f"Erro ao executar operação {idx + 1}/{total_operacoes}: {e}"
                )
                raise

        return {
            "mensagem": f"{total_modificados} documentos atualizados em {total_operacoes} operações",
            "documentos_atualizados": total_modificados,
            "operacoes_executadas": total_operacoes,
        }


async def executar_migrations():
    """
    Função pública que executa todas as migracoes
    Chamada no startup da aplicação
    """
    if not DB_MIGRATIONS_ATIVO:
        logger.warning(
            Bcolors.WARNING + "Migracoes para CosmoDB desativado" + Bcolors.ENDC
        )
        return None

    try:
        from src.infrastructure.mongo.mongo import Mongo

        # Aguardar conexão ao MongoDB se não estiver conectada
        if Mongo.client is None:
            logger.info("Conectando ao MongoDB antes de executar migracoes...")
            await Mongo.conectar()

        engine = CosmoDBMotorMigracoes()
        await engine.inicializar(Mongo)

        resultado = await engine.executar_todas_as_migrations()

        logger.info("Migrations completadas com sucesso")
        return resultado

    except Exception as e:
        logger.error(f"Erro geral ao executar migracoes: {e}")
        import traceback

        traceback.print_exc()
        raise
