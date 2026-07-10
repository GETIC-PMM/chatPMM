"""Testes para enumeração TipoOperacao"""

import pytest

from src.migracoes.tipo_operacao import TipoOperacao


class TestTipoOperacao:
    """Testa enumeração de tipos de operações de migração"""

    def test_tipo_atualizar_muitos_tem_valor_correto(self):
        """Verifica se ATUALIZAR_MUITOS tem valor correto"""
        assert TipoOperacao.ATUALIZAR_MUITOS.value == "ATUALIZAR_MUITOS"

    def test_tipo_atualizar_um_tem_valor_correto(self):
        """Verifica se ATUALIZAR_UM tem valor correto"""
        assert TipoOperacao.ATUALIZAR_UM.value == "ATUALIZAR_UM"

    def test_tipo_substituir_um_tem_valor_correto(self):
        """Verifica se SUBISTITUIR_UM tem valor correto"""
        assert TipoOperacao.SUBISTITUIR_UM.value == "SUBISTITUIR_UM"

    def test_str_retorna_valor_atualizar_muitos(self):
        """Testa se __str__() de ATUALIZAR_MUITOS retorna valor correto"""
        assert str(TipoOperacao.ATUALIZAR_MUITOS) == "ATUALIZAR_MUITOS"

    def test_str_retorna_valor_atualizar_um(self):
        """Testa se __str__() de ATUALIZAR_UM retorna valor correto"""
        assert str(TipoOperacao.ATUALIZAR_UM) == "ATUALIZAR_UM"

    def test_str_retorna_valor_substituir_um(self):
        """Testa se __str__() de SUBISTITUIR_UM retorna valor correto"""
        assert str(TipoOperacao.SUBISTITUIR_UM) == "SUBISTITUIR_UM"

    def test_pode_criar_enum_a_partir_de_string(self):
        """Testa se pode criar enum a partir de string"""
        tipo = TipoOperacao("ATUALIZAR_MUITOS")
        assert tipo == TipoOperacao.ATUALIZAR_MUITOS

        tipo = TipoOperacao("ATUALIZAR_UM")
        assert tipo == TipoOperacao.ATUALIZAR_UM

        tipo = TipoOperacao("SUBISTITUIR_UM")
        assert tipo == TipoOperacao.SUBISTITUIR_UM

    def test_valor_invalido_lanca_exception(self):
        """Testa se valor inválido lança ValueError"""
        with pytest.raises(ValueError):
            TipoOperacao("tipo_invalido")

    def test_comparacao_com_outro_enum(self):
        """Testa comparação entre enums"""
        assert TipoOperacao.ATUALIZAR_MUITOS != TipoOperacao.ATUALIZAR_UM
        assert TipoOperacao.ATUALIZAR_UM != TipoOperacao.SUBISTITUIR_UM

    def test_todos_tipos_estao_presentes(self):
        """Verifica se todos os tipos de operação estão presentes"""
        tipos = [e.value for e in TipoOperacao]
        assert "ATUALIZAR_MUITOS" in tipos
        assert "ATUALIZAR_UM" in tipos
        assert "SUBISTITUIR_UM" in tipos
        assert len(tipos) == 3
