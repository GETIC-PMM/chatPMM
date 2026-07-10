"""Testes para enumeração TipoMigracao"""

import pytest

from src.migracoes.tipo_migracao import TipoMigracao


class TestTipoMigracao:
    """Testa enumeração de tipos de migrações suportadas"""

    def test_tipo_indices_tem_valor_correto(self):
        """Verifica se INDICES tem valor 'indices'"""
        assert TipoMigracao.CRIAR_INDICES.value == "CRIAR_INDICES"

    def test_tipo_dados_tem_valor_correto(self):
        """Verifica se DADOS tem valor 'dados'"""
        assert TipoMigracao.ADICIONAR_DADOS.value == "ADICIONAR_DADOS"

    def test_str_retorna_valor_indices(self):
        """Testa se __str__() de INDICES retorna 'indices'"""
        assert str(TipoMigracao.CRIAR_INDICES) == "CRIAR_INDICES"

    def test_str_retorna_valor_dados(self):
        """Testa se __str__() de DADOS retorna 'dados'"""
        assert str(TipoMigracao.ADICIONAR_DADOS) == "ADICIONAR_DADOS"

    def test_pode_criar_enum_a_partir_de_string(self):
        """Testa se pode criar enum a partir de string (ex: TipoMigracao('indices'))"""
        tipo = TipoMigracao("CRIAR_INDICES")
        assert tipo == TipoMigracao.CRIAR_INDICES

        tipo = TipoMigracao("ADICIONAR_DADOS")
        assert tipo == TipoMigracao.ADICIONAR_DADOS

    def test_valor_invalido_lanca_exception(self):
        """Testa se valor inválido lança ValueError"""
        with pytest.raises(ValueError):
            TipoMigracao("tipo_invalido")

    def test_comparacao_com_outro_enum(self):
        """Testa comparação entre enums"""
        assert TipoMigracao.CRIAR_INDICES != TipoMigracao.ADICIONAR_DADOS

    def test_todos_tipos_estao_presentes(self):
        """Verifica se todos os tipos de migração estão presentes"""
        tipos = [e.value for e in TipoMigracao]
        assert "CRIAR_INDICES" in tipos
        assert "ADICIONAR_DADOS" in tipos
        assert "ATUALIZAR_DADOS" in tipos
        assert len(tipos) == 3

    def test_tipo_atualizar_dados_tem_valor_correto(self):
        """Verifica se ATUALIZAR_DADOS tem valor correto"""
        assert TipoMigracao.ATUALIZAR_DADOS.value == "ATUALIZAR_DADOS"

    def test_str_retorna_valor_atualizar_dados(self):
        """Testa se __str__() de ATUALIZAR_DADOS retorna valor correto"""
        assert str(TipoMigracao.ATUALIZAR_DADOS) == "ATUALIZAR_DADOS"
