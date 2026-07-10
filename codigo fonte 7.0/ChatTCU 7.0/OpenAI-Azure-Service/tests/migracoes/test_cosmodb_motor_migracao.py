# pylint: disable=duplicate-code
"""Testes para motor de migrações CosmosDB estilo Flyway"""

import json
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.migracoes.cosmodb_motor_migracao import (
    CosmoDBMotorMigracoes,
)


@pytest.fixture
def motor_migracao():
    """Fixture para instância do motor de migrações"""
    return CosmoDBMotorMigracoes()


@pytest.fixture
def mock_mongo_client():
    """Fixture para mock do cliente MongoDB"""
    mock_client = MagicMock()
    mock_db = MagicMock()
    mock_client.client = {"migration_db": mock_db}
    return mock_client


class TestInicializacao:
    """Testa inicialização do motor de migrações"""

    @pytest.mark.asyncio
    async def test_inicializar_motor(self):
        """Testa inicialização básica do motor"""
        motor = CosmoDBMotorMigracoes()
        assert motor.db_connection is None
        assert motor.migration_logs_collection is None
        assert motor.locks_collection is None


class TestDescobertaMigracoes:
    """Testa descoberta de arquivos de migração"""

    def test_descobre_migrations_em_ordem(self):
        """Testa se descobre migracoes em ordem alfabética"""
        motor = CosmoDBMotorMigracoes()

        with tempfile.TemporaryDirectory() as tmpdir:
            # Criar arquivos de migração
            Path(tmpdir, "v1__create_indices.json").touch()
            Path(tmpdir, "v2__seed_data.json").touch()
            Path(tmpdir, "v3__add_columns.json").touch()

            with patch(
                "src.migracoes.cosmodb_motor_migracao.MIGRATIONS_DIR",
                Path(tmpdir),
            ):
                resultado = motor._descobrir_migrations()

                assert len(resultado) == 3
                assert resultado[0]["script_index"] == "v1"
                assert resultado[1]["script_index"] == "v2"
                assert resultado[2]["script_index"] == "v3"

    def test_ignora_arquivo_modelos_do_env(self):
        """Testa se ignora arquivo modelos_do_env.json"""
        motor = CosmoDBMotorMigracoes()

        with tempfile.TemporaryDirectory() as tmpdir:
            Path(tmpdir, "v1__create_indices.json").touch()
            Path(tmpdir, "modelos_do_env.json").touch()

            with patch(
                "src.migracoes.cosmodb_motor_migracao.MIGRATIONS_DIR",
                Path(tmpdir),
            ):
                resultado = motor._descobrir_migrations()

                assert len(resultado) == 1
                assert resultado[0]["script_index"] == "v1"

    def test_retorna_lista_vazia_se_diretorio_nao_existe(self):
        """Testa se retorna lista vazia se diretório não existe"""
        motor = CosmoDBMotorMigracoes()

        with patch(
            "src.migracoes.cosmodb_motor_migracao.MIGRATIONS_DIR",
            Path("/caminho/inexistente"),
        ):
            resultado = motor._descobrir_migrations()

            assert resultado == []

    def test_extrai_numero_versao_corretamente(self):
        """Testa se extrai número da versão corretamente"""
        motor = CosmoDBMotorMigracoes()

        with tempfile.TemporaryDirectory() as tmpdir:
            Path(tmpdir, "v42__descricao_longa.json").touch()

            with patch(
                "src.migracoes.cosmodb_motor_migracao.MIGRATIONS_DIR",
                Path(tmpdir),
            ):
                resultado = motor._descobrir_migrations()

                assert resultado[0]["script_index"] == "v42"


class TestVerificacaoMigracao:
    """Testa verificação se migração já foi executada"""

    @pytest.mark.asyncio
    async def test_verifica_migracao_executada(self):
        """Testa se verifica corretamente migração já executada"""
        motor = CosmoDBMotorMigracoes()
        mock_collection = AsyncMock()
        mock_collection.find_one = AsyncMock(
            return_value={"script_index": "v1", "sucesso": True}
        )
        motor.migration_logs_collection = mock_collection

        resultado = await motor._verificar_se_executada("v1")

        assert resultado is True
        mock_collection.find_one.assert_called_once_with({"script_index": "v1"})

    @pytest.mark.asyncio
    async def test_retorna_false_se_migracao_nao_executada(self):
        """Testa se retorna False para migração não executada"""
        motor = CosmoDBMotorMigracoes()
        mock_collection = AsyncMock()
        mock_collection.find_one = AsyncMock(return_value=None)
        motor.migration_logs_collection = mock_collection

        resultado = await motor._verificar_se_executada("v1")

        assert resultado is False

    @pytest.mark.asyncio
    async def test_retorna_false_em_caso_de_erro(self):
        """Testa se retorna False em caso de erro na query"""
        motor = CosmoDBMotorMigracoes()
        mock_collection = AsyncMock()
        mock_collection.find_one = AsyncMock(side_effect=Exception("Erro no banco"))
        motor.migration_logs_collection = mock_collection

        resultado = await motor._verificar_se_executada("v1")

        assert resultado is False


class TestExecutacaoMigracao:
    """Testa execução de migrações específicas"""

    @pytest.mark.asyncio
    async def test_executa_migracao_indices(self):
        """Testa execução de migração de índices"""
        motor = CosmoDBMotorMigracoes()

        config = {
            "tipo": "CRIAR_INDICES",
            "database": "test_db",
            "colecao": "test_col",
            "indices": [],
        }

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(config, f)
            f.flush()

            motor._executar_migracao_indices = AsyncMock(
                return_value={"mensagem": "0 índices criados"}
            )

            resultado = await motor._executar_migration(f.name, "v1")

            assert "mensagem" in resultado

    @pytest.mark.asyncio
    async def test_lanca_erro_para_tipo_desconhecido(self):
        """Testa se lança erro para tipo de migração desconhecido"""
        motor = CosmoDBMotorMigracoes()

        config = {
            "tipo": "tipo_invalido",
        }

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(config, f)
            f.flush()

            with pytest.raises(ValueError):
                await motor._executar_migration(f.name, "v1")

    @pytest.mark.asyncio
    async def test_executa_migracao_dados(self):
        """Testa execução de migração de dados"""
        motor = CosmoDBMotorMigracoes()

        config = {
            "tipo": "ADICIONAR_DADOS",
            "database": "test_db",
            "colecao": "test_col",
            "documentos": {"modelo1": {"nome": "Modelo 1"}},
        }

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(config, f)
            f.flush()

            motor._executar_migracao_dados = AsyncMock(
                return_value={"mensagem": "1 modelo inserido"}
            )

            resultado = await motor._executar_migration(f.name, "v1")

            assert "mensagem" in resultado


class TestRegistroLogMigracao:
    """Testa registro de logs de migração"""

    @pytest.mark.asyncio
    async def test_registra_sucesso_migracao(self):
        """Testa registro de sucesso em migração"""
        motor = CosmoDBMotorMigracoes()
        mock_collection = AsyncMock()
        motor.migration_logs_collection = mock_collection

        await motor._registrar_log_migracao(
            script_index="v1",
            nome_arquivo="v1__create_indices.json",
            sucesso=True,
            mensagem="Executada com sucesso",
            tempo_execucao_ms=150.0,
        )

        mock_collection.insert_one.assert_called_once()
        call_args = mock_collection.insert_one.call_args[0][0]

        assert call_args["script_index"] == "v1"
        assert call_args["sucesso"] is True
        assert call_args["tempo_execucao_ms"] == 150.0

    @pytest.mark.asyncio
    async def test_registra_falha_migracao(self):
        """Testa registro de falha em migração"""
        motor = CosmoDBMotorMigracoes()
        mock_collection = AsyncMock()
        motor.migration_logs_collection = mock_collection

        await motor._registrar_log_migracao(
            script_index="v2",
            nome_arquivo="v2__seed_data.json",
            sucesso=False,
            mensagem="Erro: dados inválidos",
            tempo_execucao_ms=None,
        )

        mock_collection.insert_one.assert_called_once()
        call_args = mock_collection.insert_one.call_args[0][0]

        assert call_args["sucesso"] is False
        assert call_args["tempo_execucao_ms"] is None

    @pytest.mark.asyncio
    async def test_ignora_erro_ao_registrar_log(self):
        """Testa se ignora erro ao registrar log"""
        motor = CosmoDBMotorMigracoes()
        mock_collection = AsyncMock()
        mock_collection.insert_one = AsyncMock(side_effect=Exception("Erro no banco"))
        motor.migration_logs_collection = mock_collection

        # Não deve lançar exceção
        await motor._registrar_log_migracao(
            script_index="v1",
            nome_arquivo="v1__create.json",
            sucesso=True,
            mensagem="OK",
        )


class TestLockDistribuido:
    """Testa mecanismo de lock distribuído"""

    @pytest.mark.asyncio
    async def test_libera_lock_com_sucesso(self):
        """Testa liberação de lock com sucesso"""
        motor = CosmoDBMotorMigracoes()
        mock_collection = AsyncMock()
        mock_collection.delete_one = AsyncMock(return_value=MagicMock(deleted_count=1))

        motor.locks_collection = mock_collection

        await motor._liberar_lock("uuid-123")

        mock_collection.delete_one.assert_called_once_with(
            {"_id": "migracoes", "lock_id": "uuid-123"}
        )

    @pytest.mark.asyncio
    async def test_ignora_erro_ao_liberar_lock(self):
        """Testa se ignora erro ao liberar lock"""
        motor = CosmoDBMotorMigracoes()
        mock_collection = AsyncMock()
        mock_collection.delete_one = AsyncMock(side_effect=Exception("Erro no banco"))

        motor.locks_collection = mock_collection

        # Não deve lançar exceção
        await motor._liberar_lock("uuid-123")


@pytest.mark.asyncio
class TestExecutacaoTodasMigracoes:
    """Testa execução de todas as migrações"""

    async def test_retorna_erro_se_nao_consegue_lock(self, motor_migracao):
        """Testa retorno com erro se não conseguir lock"""
        motor_migracao._adquirir_lock = AsyncMock(return_value=None)

        resultado = await motor_migracao.executar_todas_as_migrations()

        assert resultado["erro"] == "Não conseguiu adquirir lock de migracoes"
        assert resultado["executadas"] == []

    async def test_retorna_vazio_se_sem_migracoes(self, motor_migracao):
        """Testa retorno vazio quando sem migracoes"""
        motor_migracao._adquirir_lock = AsyncMock(return_value="lock-123")
        motor_migracao._descobrir_migrations = MagicMock(return_value=[])
        motor_migracao._liberar_lock = AsyncMock()

        resultado = await motor_migracao.executar_todas_as_migrations()

        assert resultado["executadas"] == []
        assert resultado["falhadas"] == []

    async def test_executa_multiplas_migracoes(self, motor_migracao):
        """Testa execução de múltiplas migrações"""
        motor_migracao._adquirir_lock = AsyncMock(return_value="lock-123")
        motor_migracao._liberar_lock = AsyncMock()

        migrations = [
            {"script_index": "v1", "nome_arquivo": "v1.json", "caminho": "/v1.json"},
            {"script_index": "v2", "nome_arquivo": "v2.json", "caminho": "/v2.json"},
        ]
        motor_migracao._descobrir_migrations = MagicMock(return_value=migrations)

        motor_migracao._verificar_se_executada = AsyncMock(return_value=False)
        motor_migracao._executar_migration = AsyncMock(return_value={"mensagem": "OK"})
        motor_migracao._registrar_log_migracao = AsyncMock()

        resultado = await motor_migracao.executar_todas_as_migrations()

        assert len(resultado["executadas"]) == 2
        assert resultado["falhadas"] == []
        motor_migracao._liberar_lock.assert_called_once()

    async def test_pula_migracoes_ja_executadas(self, motor_migracao):
        """Testa pulo de migrações já executadas"""
        motor_migracao._adquirir_lock = AsyncMock(return_value="lock-123")
        motor_migracao._liberar_lock = AsyncMock()

        migrations = [
            {"script_index": "v1", "nome_arquivo": "v1.json", "caminho": "/v1.json"},
        ]
        motor_migracao._descobrir_migrations = MagicMock(return_value=migrations)

        motor_migracao._verificar_se_executada = AsyncMock(return_value=True)
        motor_migracao._executar_migration = AsyncMock()

        resultado = await motor_migracao.executar_todas_as_migrations()

        assert resultado["executadas"] == []
        motor_migracao._executar_migration.assert_not_called()

    async def test_registra_falhas_e_continua(self, motor_migracao):
        """Testa registro de falhas e continuação"""
        motor_migracao._adquirir_lock = AsyncMock(return_value="lock-123")
        motor_migracao._liberar_lock = AsyncMock()

        migrations = [
            {"script_index": "v1", "nome_arquivo": "v1.json", "caminho": "/v1.json"},
            {"script_index": "v2", "nome_arquivo": "v2.json", "caminho": "/v2.json"},
        ]
        motor_migracao._descobrir_migrations = MagicMock(return_value=migrations)

        motor_migracao._verificar_se_executada = AsyncMock(return_value=False)
        motor_migracao._executar_migration = AsyncMock(
            side_effect=[Exception("Erro v1"), {"mensagem": "OK v2"}]
        )
        motor_migracao._registrar_log_migracao = AsyncMock()

        resultado = await motor_migracao.executar_todas_as_migrations()

        assert "v1" in resultado["falhadas"]
        assert "v2" in resultado["executadas"]


class TestExecutarMigracaoIndices:
    """Testa execução de migração de índices"""

    @pytest.mark.asyncio
    async def test_cria_indices_com_sucesso(self):
        """Testa criação bem-sucedida de índices"""
        motor = CosmoDBMotorMigracoes()

        mock_db = MagicMock()
        mock_colecao = AsyncMock()
        mock_colecao.create_index = AsyncMock()

        mock_db.__getitem__ = MagicMock(return_value=mock_colecao)
        mock_client = MagicMock()
        mock_client.client = {"test_db": mock_db}

        motor.db_connection = mock_client

        config = {
            "database": "test_db",
            "colecao": "test_col",
            "indices": [
                {
                    "nome": "idx_1",
                    "campos": [{"nome": "campo1", "ordem": 1}],
                    "opcoes": {},
                }
            ],
        }

        resultado = await motor._executar_migracao_indices(config)

        assert resultado["indices_criados"] == 1

    @pytest.mark.asyncio
    async def test_ignora_indice_ja_existe(self):
        """Testa se ignora erro de índice já existente"""
        motor = CosmoDBMotorMigracoes()

        mock_db = MagicMock()
        mock_colecao = AsyncMock()
        mock_colecao.create_index = AsyncMock(side_effect=Exception("already exists"))

        mock_db.__getitem__ = MagicMock(return_value=mock_colecao)
        mock_client = MagicMock()
        mock_client.client = {"test_db": mock_db}

        motor.db_connection = mock_client

        config = {
            "database": "test_db",
            "colecao": "test_col",
            "indices": [
                {
                    "nome": "idx_1",
                    "campos": [{"nome": "campo1", "ordem": 1}],
                    "opcoes": {},
                }
            ],
        }

        resultado = await motor._executar_migracao_indices(config)

        # Deve contar como sucesso (índice já existe)
        assert resultado["indices_criados"] == 1

    @pytest.mark.asyncio
    async def test_lanca_erro_sem_database(self):
        """Testa erro quando database não está em config"""
        motor = CosmoDBMotorMigracoes()

        config = {"colecao": "test_col", "indices": []}

        with pytest.raises(ValueError):
            await motor._executar_migracao_indices(config)

    @pytest.mark.asyncio
    async def test_lanca_erro_sem_colecao(self):
        """Testa erro quando colecao não está em config"""
        motor = CosmoDBMotorMigracoes()

        config = {"database": "test_db", "indices": []}

        with pytest.raises(ValueError):
            await motor._executar_migracao_indices(config)


class TestExecutarMigracaoDados:
    """Testa execução de migração de dados"""

    @pytest.mark.asyncio
    async def test_insere_dados_embutidos(self):
        """Testa inserção de dados embutidos em config"""
        motor = CosmoDBMotorMigracoes()

        mock_db = MagicMock()
        mock_colecao = AsyncMock()
        mock_colecao.insert_many = AsyncMock(
            return_value=MagicMock(inserted_ids=[1, 2])
        )

        mock_db.__getitem__ = MagicMock(return_value=mock_colecao)
        mock_client = MagicMock()
        mock_client.client = {"test_db": mock_db}

        motor.db_connection = mock_client

        config = {
            "database": "test_db",
            "colecao": "test_col",
            "documentos": [{"modelo_key": "gpt-4o", "nome": "GPT-4o"}],
        }

        resultado = await motor._executar_migracao_dados(config, "v1")

        assert resultado["documentos_inseridos"] == 2

    @pytest.mark.asyncio
    async def test_insere_dict_de_modelos(self):
        """Testa inserção de dict de modelos"""
        motor = CosmoDBMotorMigracoes()

        mock_db = MagicMock()
        mock_colecao = AsyncMock()
        mock_colecao.insert_many = AsyncMock(
            return_value=MagicMock(inserted_ids=[1, 2])
        )

        mock_db.__getitem__ = MagicMock(return_value=mock_colecao)
        mock_client = MagicMock()
        mock_client.client = {"test_db": mock_db}

        motor.db_connection = mock_client

        config = {
            "database": "test_db",
            "colecao": "test_col",
            "documentos": {
                "gpt-4o": {"nome": "GPT-4o"},
                "claude": {"nome": "Claude"},
            },
        }

        resultado = await motor._executar_migracao_dados(config, "v1")

        assert resultado["documentos_inseridos"] == 2

    @pytest.mark.asyncio
    async def test_carrega_dados_de_arquivo(self):
        """Testa carregamento de dados de arquivo externo"""
        motor = CosmoDBMotorMigracoes()

        mock_db = MagicMock()
        mock_colecao = AsyncMock()
        mock_colecao.insert_many = AsyncMock(return_value=MagicMock(inserted_ids=[1]))

        mock_db.__getitem__ = MagicMock(return_value=mock_colecao)
        mock_client = MagicMock()
        mock_client.client = {"test_db": mock_db}

        motor.db_connection = mock_client

        with tempfile.TemporaryDirectory() as tmpdir:
            # Criar arquivo de dados
            dados_file = Path(tmpdir) / "dados.json"
            with open(dados_file, "w") as f:
                json.dump([{"modelo_key": "gpt-4o"}], f)

            config = {
                "database": "test_db",
                "colecao": "test_col",
                "documentos": "dados.json",
            }

            with patch(
                "src.migracoes.cosmodb_motor_migracao.MIGRATIONS_DIR",
                Path(tmpdir),
            ):
                resultado = await motor._executar_migracao_dados(config, "v1")

                assert "documentos_inseridos" in resultado

    @pytest.mark.asyncio
    async def test_lanca_erro_sem_database(self):
        """Testa erro quando database não está em config"""
        motor = CosmoDBMotorMigracoes()

        config = {"colecao": "test_col", "documentos": []}

        with pytest.raises(ValueError):
            await motor._executar_migracao_dados(config, "v1")

    @pytest.mark.asyncio
    async def test_arquivo_dados_nao_encontrado(self):
        """Testa erro quando arquivo de dados não existe"""
        motor = CosmoDBMotorMigracoes()

        mock_db = MagicMock()
        mock_client = MagicMock()
        mock_client.client = {"test_db": mock_db}

        motor.db_connection = mock_client

        config = {
            "database": "test_db",
            "colecao": "test_col",
            "documentos": "arquivo_inexistente.json",
        }

        with patch(
            "src.migracoes.cosmodb_motor_migracao.MIGRATIONS_DIR",
            Path("/caminho/inexistente"),
        ):
            with pytest.raises(FileNotFoundError):
                await motor._executar_migracao_dados(config, "v1")
