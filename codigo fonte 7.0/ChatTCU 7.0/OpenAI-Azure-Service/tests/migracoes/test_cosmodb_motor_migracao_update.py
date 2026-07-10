"""Testes para CosmoDBMotorMigracoes - funcionalidade de update"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from src.migracoes.cosmodb_motor_migracao import CosmoDBMotorMigracoes
from src.migracoes.tipo_operacao import TipoOperacao


@pytest.fixture
def motor_migracao_inicializado():
    """Cria instância inicializada do motor"""
    motor = CosmoDBMotorMigracoes()

    # Mock da coleção
    mock_collection = AsyncMock()

    # Mock do banco de dados
    mock_db = MagicMock()
    mock_db.__getitem__ = MagicMock(return_value=mock_collection)

    # Mock do cliente
    mock_client = MagicMock()
    mock_client.__getitem__ = MagicMock(return_value=mock_db)

    # Configurar connection
    motor.db_connection = MagicMock()
    motor.db_connection.client = mock_client

    return motor, mock_db, mock_collection


class TestCosmoDBMotorMigracoesUpdate:
    """Testa métodos de atualização do motor de migrações"""

    @pytest.mark.asyncio
    async def test_executar_migracao_update_atualizar_um(
        self, motor_migracao_inicializado
    ):
        """Testa execução de migração update com operação ATUALIZAR_UM"""
        motor, mock_db, mock_colecao = motor_migracao_inicializado

        # Mock da coleção
        mock_resultado = AsyncMock()
        mock_resultado.modified_count = 1
        mock_colecao.update_one = AsyncMock(return_value=mock_resultado)
        mock_db.__getitem__.return_value = mock_colecao

        # Preparar config
        config = {
            "database": "test_db",
            "colecao": "test_col",
            "operacoes": [
                {
                    "tipo": TipoOperacao.ATUALIZAR_UM.value,
                    "filtro": {"_id": "1"},
                    "atualizacao": {"$set": {"nome": "Novo"}},
                    "opcoes": {},
                }
            ],
        }

        resultado = await motor._executar_migracao_update(config)

        assert resultado["documentos_atualizados"] == 1
        assert resultado["operacoes_executadas"] == 1
        assert "atualizados" in resultado["mensagem"].lower()

    @pytest.mark.asyncio
    async def test_executar_migracao_update_atualizar_muitos(
        self, motor_migracao_inicializado
    ):
        """Testa execução de migração update com operação ATUALIZAR_MUITOS"""
        motor, mock_db, mock_colecao = motor_migracao_inicializado

        # Mock da coleção
        mock_resultado = AsyncMock()
        mock_resultado.modified_count = 5
        mock_colecao.update_many = AsyncMock(return_value=mock_resultado)
        mock_db.__getitem__.return_value = mock_colecao

        # Preparar config
        config = {
            "database": "test_db",
            "colecao": "test_col",
            "operacoes": [
                {
                    "tipo": TipoOperacao.ATUALIZAR_MUITOS.value,
                    "filtro": {"status": "pendente"},
                    "atualizacao": {"$set": {"status": "processado"}},
                    "opcoes": {},
                }
            ],
        }

        resultado = await motor._executar_migracao_update(config)

        assert resultado["documentos_atualizados"] == 5
        assert resultado["operacoes_executadas"] == 1

    @pytest.mark.asyncio
    async def test_executar_migracao_update_substituir_um(
        self, motor_migracao_inicializado
    ):
        """Testa execução de migração update com operação SUBISTITUIR_UM"""
        motor, mock_db, mock_colecao = motor_migracao_inicializado

        # Mock da coleção
        mock_resultado = AsyncMock()
        mock_resultado.modified_count = 1
        mock_colecao.replace_one = AsyncMock(return_value=mock_resultado)
        mock_db.__getitem__.return_value = mock_colecao

        # Preparar config
        config = {
            "database": "test_db",
            "colecao": "test_col",
            "operacoes": [
                {
                    "tipo": TipoOperacao.SUBISTITUIR_UM.value,
                    "filtro": {"_id": "1"},
                    "atualizacao": {"_id": "1", "campo": "novo_valor"},
                    "opcoes": {},
                }
            ],
        }

        resultado = await motor._executar_migracao_update(config)

        assert resultado["documentos_atualizados"] == 1
        assert resultado["operacoes_executadas"] == 1

    @pytest.mark.asyncio
    async def test_executar_migracao_update_multiplas_operacoes(
        self, motor_migracao_inicializado
    ):
        """Testa execução de migração update com múltiplas operações"""
        motor, mock_db, mock_colecao = motor_migracao_inicializado

        # Mock para update_one
        mock_resultado_um = AsyncMock()
        mock_resultado_um.modified_count = 1
        mock_colecao.update_one = AsyncMock(return_value=mock_resultado_um)

        # Mock para update_many
        mock_resultado_muitos = AsyncMock()
        mock_resultado_muitos.modified_count = 3
        mock_colecao.update_many = AsyncMock(return_value=mock_resultado_muitos)

        mock_db.__getitem__.return_value = mock_colecao

        # Preparar config com múltiplas operações
        config = {
            "database": "test_db",
            "colecao": "test_col",
            "operacoes": [
                {
                    "tipo": TipoOperacao.ATUALIZAR_UM.value,
                    "filtro": {"_id": "1"},
                    "atualizacao": {"$set": {"status": "ativo"}},
                    "opcoes": {},
                },
                {
                    "tipo": TipoOperacao.ATUALIZAR_MUITOS.value,
                    "filtro": {"tipo": "teste"},
                    "atualizacao": {"$set": {"revisado": True}},
                    "opcoes": {},
                },
            ],
        }

        resultado = await motor._executar_migracao_update(config)

        assert resultado["documentos_atualizados"] == 4  # 1 + 3
        assert resultado["operacoes_executadas"] == 2

    @pytest.mark.asyncio
    async def test_executar_migracao_update_sem_database(
        self, motor_migracao_inicializado
    ):
        """Testa erro quando database não está na config"""
        motor, _, _ = motor_migracao_inicializado

        config = {"colecao": "test_col", "operacoes": []}

        with pytest.raises(ValueError, match="database"):
            await motor._executar_migracao_update(config)

    @pytest.mark.asyncio
    async def test_executar_migracao_update_sem_colecao(
        self, motor_migracao_inicializado
    ):
        """Testa erro quando colecao não está na config"""
        motor, _, _ = motor_migracao_inicializado

        config = {"database": "test_db", "operacoes": []}

        with pytest.raises(ValueError, match="colecao"):
            await motor._executar_migracao_update(config)

    @pytest.mark.asyncio
    async def test_executar_migracao_update_sem_operacoes(
        self, motor_migracao_inicializado
    ):
        """Testa migração update sem operações retorna mensagem apropriada"""
        motor, mock_db, mock_colecao = motor_migracao_inicializado
        mock_db.__getitem__.return_value = mock_colecao

        config = {"database": "test_db", "colecao": "test_col", "operacoes": []}

        resultado = await motor._executar_migracao_update(config)

        assert resultado["mensagem"] == "Nenhuma operação de update encontrada"

    @pytest.mark.asyncio
    async def test_executar_migracao_update_tipo_operacao_desconhecido(
        self, motor_migracao_inicializado
    ):
        """Testa tratamento de tipo de operação desconhecido"""
        motor, mock_db, mock_colecao = motor_migracao_inicializado
        mock_db.__getitem__.return_value = mock_colecao

        config = {
            "database": "test_db",
            "colecao": "test_col",
            "operacoes": [
                {
                    "tipo": "TIPO_DESCONHECIDO",
                    "filtro": {"_id": "1"},
                    "atualizacao": {"$set": {"campo": "valor"}},
                    "opcoes": {},
                }
            ],
        }

        resultado = await motor._executar_migracao_update(config)

        assert resultado["documentos_atualizados"] == 0
        assert resultado["operacoes_executadas"] == 1

    @pytest.mark.asyncio
    async def test_executar_migracao_update_erro_execucao(
        self, motor_migracao_inicializado
    ):
        """Testa tratamento de erro durante execução de operação"""
        motor, mock_db, mock_colecao = motor_migracao_inicializado

        # Mock que lança exceção
        mock_colecao.update_one = AsyncMock(side_effect=Exception("Erro no BD"))
        mock_db.__getitem__.return_value = mock_colecao

        config = {
            "database": "test_db",
            "colecao": "test_col",
            "operacoes": [
                {
                    "tipo": TipoOperacao.ATUALIZAR_UM.value,
                    "filtro": {"_id": "1"},
                    "atualizacao": {"$set": {"campo": "valor"}},
                    "opcoes": {},
                }
            ],
        }

        with pytest.raises(Exception, match="Erro no BD"):
            await motor._executar_migracao_update(config)
