"""
Testes para GerenciadorCachePecas.

Este módulo testa a classe GerenciadorCachePecas que é responsável por
gerenciar o cache de peças de processos TIC em arquivos JSON.
"""

import json
import logging
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.core.agents.tic.tic_cache import GerenciadorCachePecas


@pytest.fixture
def temp_cache_dir(tmp_path):
    """Cria um diretório temporário para cache de testes."""
    cache_dir = tmp_path / "cache_pecas_test"
    return str(cache_dir)


@pytest.fixture
def gerenciador_cache(temp_cache_dir):
    """Cria uma instância de GerenciadorCachePecas para testes."""
    return GerenciadorCachePecas(diretorio_cache=temp_cache_dir)


@pytest.fixture
def mock_peca():
    """Cria um mock de peça com model_dump para testes."""
    peca = MagicMock()
    peca.model_dump = MagicMock(return_value={"id": "123", "nome": "Peça Teste"})
    return peca


@pytest.fixture
def mock_peca_dict():
    """Cria um mock de peça como dicionário para testes."""
    return {"id": "456", "nome": "Peça Dict"}


class TestGerenciadorCachePecasInit:
    """Testes para inicialização do GerenciadorCachePecas."""

    def test_init_cria_diretorio(self, temp_cache_dir):
        """
        Testa que o diretório de cache é criado na inicialização.
        """
        gerenciador = GerenciadorCachePecas(diretorio_cache=temp_cache_dir)

        assert gerenciador.diretorio == Path(temp_cache_dir)
        assert gerenciador.diretorio.exists()
        assert gerenciador.diretorio.is_dir()

    def test_init_com_diretorio_existente(self, temp_cache_dir):
        """
        Testa inicialização quando o diretório já existe.
        """
        # Cria o diretório manualmente
        Path(temp_cache_dir).mkdir(exist_ok=True)

        # Não deve lançar exceção
        gerenciador = GerenciadorCachePecas(diretorio_cache=temp_cache_dir)

        assert gerenciador.diretorio.exists()

    def test_init_diretorio_padrao(self):
        """
        Testa que o diretório padrão 'cache_pecas' é usado quando não especificado.
        """
        gerenciador = GerenciadorCachePecas()

        assert gerenciador.diretorio == Path("cache_pecas")
        # Limpar o diretório criado
        if gerenciador.diretorio.exists():
            for arquivo in gerenciador.diretorio.glob("*.json"):
                arquivo.unlink()
            gerenciador.diretorio.rmdir()


class TestObterCaminhoArquivo:
    """Testes para o método _obter_caminho_arquivo."""

    def test_obter_caminho_remove_nao_numericos(self, gerenciador_cache):
        """
        Testa que caracteres não numéricos são removidos do número do processo.
        """
        num_processo = "123.456.789-0"
        modelo = "gpt-4o"

        caminho = gerenciador_cache._obter_caminho_arquivo(num_processo, modelo)

        assert caminho.name == "1234567890-gpt-4o.json"
        assert caminho.parent == gerenciador_cache.diretorio

    def test_obter_caminho_com_apenas_numeros(self, gerenciador_cache):
        """
        Testa caminho quando número do processo tem apenas números.
        """
        num_processo = "1234567890"
        modelo = "gpt-4"

        caminho = gerenciador_cache._obter_caminho_arquivo(num_processo, modelo)

        assert caminho.name == "1234567890-gpt-4.json"

    def test_obter_caminho_com_modelo_diferente(self, gerenciador_cache):
        """
        Testa que modelos diferentes geram nomes de arquivo diferentes.
        """
        num_processo = "123456"
        modelo1 = "gpt-4o"
        modelo2 = "gpt-4-turbo"

        caminho1 = gerenciador_cache._obter_caminho_arquivo(num_processo, modelo1)
        caminho2 = gerenciador_cache._obter_caminho_arquivo(num_processo, modelo2)

        assert caminho1.name == "123456-gpt-4o.json"
        assert caminho2.name == "123456-gpt-4-turbo.json"
        assert caminho1 != caminho2


class TestExiste:
    """Testes para o método existe."""

    def test_existe_retorna_false_quando_nao_existe(self, gerenciador_cache):
        """
        Testa que retorna False quando o cache não existe.
        """
        num_processo = "123456789"
        modelo = "gpt-4o"

        resultado = gerenciador_cache.existe(num_processo, modelo)

        assert resultado is False

    def test_existe_retorna_true_quando_existe(self, gerenciador_cache):
        """
        Testa que retorna True quando o cache existe.
        """
        num_processo = "123456789"
        modelo = "gpt-4o"

        # Cria o arquivo de cache
        caminho = gerenciador_cache._obter_caminho_arquivo(num_processo, modelo)
        caminho.write_text("{}")

        resultado = gerenciador_cache.existe(num_processo, modelo)

        assert resultado is True

        # Limpar
        caminho.unlink()


class TestCarregar:
    """Testes para o método carregar."""

    def test_carregar_cache_existente(self, gerenciador_cache):
        """
        Testa carregamento de cache existente.
        """
        num_processo = "123456789"
        modelo = "gpt-4o"
        dados_esperados = [{"id": "1", "nome": "Peça 1"}, {"id": "2", "nome": "Peça 2"}]

        # Cria arquivo de cache
        caminho = gerenciador_cache._obter_caminho_arquivo(num_processo, modelo)
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(dados_esperados, f)

        resultado = gerenciador_cache.carregar(num_processo, modelo)

        assert resultado == tuple(dados_esperados)
        assert isinstance(resultado, tuple)

        # Limpar
        caminho.unlink()

    def test_carregar_retorna_none_quando_nao_existe(self, gerenciador_cache):
        """
        Testa que retorna None quando o cache não existe.
        """
        num_processo = "999999999"
        modelo = "gpt-4o"

        resultado = gerenciador_cache.carregar(num_processo, modelo)

        assert resultado is None

    def test_carregar_cache_vazio_retorna_tupla_vazia(self, gerenciador_cache):
        """
        Testa que retorna tupla vazia quando o cache está vazio.
        """
        num_processo = "123456789"
        modelo = "gpt-4o"

        # Cria arquivo com lista vazia
        caminho = gerenciador_cache._obter_caminho_arquivo(num_processo, modelo)
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump([], f)

        resultado = gerenciador_cache.carregar(num_processo, modelo)

        assert resultado == ()
        assert isinstance(resultado, tuple)

        # Limpar
        caminho.unlink()

    def test_carregar_com_json_invalido_retorna_none(self, gerenciador_cache, caplog):
        """
        Testa que retorna None e loga warning quando JSON é inválido.
        """
        num_processo = "123456789"
        modelo = "gpt-4o"

        # Cria arquivo com JSON inválido
        caminho = gerenciador_cache._obter_caminho_arquivo(num_processo, modelo)
        caminho.write_text("{invalid json}")

        with caplog.at_level(logging.WARNING):
            resultado = gerenciador_cache.carregar(num_processo, modelo)

        assert resultado is None
        assert "Erro ao carregar cache de peças" in caplog.text

        # Limpar
        caminho.unlink()

    def test_carregar_com_erro_de_permissao_retorna_none(
        self, gerenciador_cache, caplog
    ):
        """
        Testa que retorna None quando há erro de permissão ao ler o arquivo.
        """
        num_processo = "123456789"
        modelo = "gpt-4o"

        # Cria o arquivo primeiro para que exists() retorne True
        caminho = gerenciador_cache._obter_caminho_arquivo(num_processo, modelo)
        caminho.write_text("{}")

        # Agora mocka o open para simular erro de permissão
        with patch("builtins.open", side_effect=PermissionError("Sem permissão")):
            with caplog.at_level(logging.WARNING):
                resultado = gerenciador_cache.carregar(num_processo, modelo)

            assert resultado is None
            assert "Erro ao carregar cache de peças" in caplog.text

        # Limpar
        if caminho.exists():
            caminho.unlink()


class TestSalvar:
    """Testes para o método salvar."""

    def test_salvar_tupla_de_pecas(self, gerenciador_cache, mock_peca):
        """
        Testa salvamento de tupla de peças.
        """
        num_processo = "123456789"
        modelo = "gpt-4o"
        pecas = (mock_peca,)

        resultado = gerenciador_cache.salvar(num_processo, modelo, pecas)

        assert resultado is True

        # Verifica que o arquivo foi criado
        caminho = gerenciador_cache._obter_caminho_arquivo(num_processo, modelo)
        assert caminho.exists()

        # Verifica conteúdo
        with open(caminho, "r", encoding="utf-8") as f:
            dados = json.load(f)
        assert dados == [{"id": "123", "nome": "Peça Teste"}]

        # Limpar
        caminho.unlink()

    def test_salvar_lista_de_pecas(self, gerenciador_cache, mock_peca):
        """
        Testa salvamento de lista de peças.
        """
        num_processo = "123456789"
        modelo = "gpt-4o"
        pecas = [mock_peca]

        resultado = gerenciador_cache.salvar(num_processo, modelo, pecas)

        assert resultado is True

        # Verifica que o arquivo foi criado
        caminho = gerenciador_cache._obter_caminho_arquivo(num_processo, modelo)
        assert caminho.exists()

        # Limpar
        caminho.unlink()

    def test_salvar_pecas_como_dicionarios(self, gerenciador_cache, mock_peca_dict):
        """
        Testa salvamento de peças que já são dicionários.
        """
        num_processo = "123456789"
        modelo = "gpt-4o"
        pecas = [mock_peca_dict]

        resultado = gerenciador_cache.salvar(num_processo, modelo, pecas)

        assert resultado is True

        # Verifica conteúdo
        caminho = gerenciador_cache._obter_caminho_arquivo(num_processo, modelo)
        with open(caminho, "r", encoding="utf-8") as f:
            dados = json.load(f)
        assert dados == [mock_peca_dict]

        # Limpar
        caminho.unlink()

    def test_salvar_com_caracteres_unicode(self, gerenciador_cache):
        """
        Testa salvamento com caracteres Unicode (ensure_ascii=False).
        """
        num_processo = "123456789"
        modelo = "gpt-4o"
        pecas = [{"nome": "Peça com acentuação", "descrição": "Tèst é ü"}]

        resultado = gerenciador_cache.salvar(num_processo, modelo, pecas)

        assert resultado is True

        # Verifica que foi salvo corretamente
        caminho = gerenciador_cache._obter_caminho_arquivo(num_processo, modelo)
        with open(caminho, "r", encoding="utf-8") as f:
            conteudo = f.read()
        assert "Peça com acentuação" in conteudo
        assert "Tèst é ü" in conteudo

        # Limpar
        caminho.unlink()

    def test_salvar_com_indent_formatado(self, gerenciador_cache):
        """
        Testa que o JSON é salvo com indentação (indent=2).
        """
        num_processo = "123456789"
        modelo = "gpt-4o"
        pecas = [{"id": "1", "nome": "Teste"}]

        gerenciador_cache.salvar(num_processo, modelo, pecas)

        # Verifica formatação
        caminho = gerenciador_cache._obter_caminho_arquivo(num_processo, modelo)
        conteudo = caminho.read_text()
        # JSON indentado deve ter quebras de linha
        assert "\n" in conteudo
        assert "  " in conteudo  # Indentação de 2 espaços

        # Limpar
        caminho.unlink()

    def test_salvar_com_erro_retorna_false(self, gerenciador_cache, caplog):
        """
        Testa que retorna False e loga warning quando há erro ao salvar.
        """
        num_processo = "123456789"
        modelo = "gpt-4o"
        pecas = [{"nome": "Teste"}]

        with patch("builtins.open", side_effect=PermissionError("Sem permissão")):
            with caplog.at_level(logging.WARNING):
                resultado = gerenciador_cache.salvar(num_processo, modelo, pecas)

            assert resultado is False
            assert "Erro ao salvar cache" in caplog.text

    def test_salvar_com_objeto_nao_serializavel_usa_default_str(
        self, gerenciador_cache
    ):
        """
        Testa que usa default=str para objetos não serializáveis (como datetime).
        """
        from datetime import datetime

        num_processo = "123456789"
        modelo = "gpt-4o"
        pecas = [{"data": datetime(2024, 1, 1, 12, 0, 0)}]

        resultado = gerenciador_cache.salvar(num_processo, modelo, pecas)

        assert resultado is True

        # Verifica que foi convertido para string
        caminho = gerenciador_cache._obter_caminho_arquivo(num_processo, modelo)
        with open(caminho, "r", encoding="utf-8") as f:
            dados = json.load(f)
        assert isinstance(dados[0]["data"], str)
        assert "2024-01-01" in dados[0]["data"]

        # Limpar
        caminho.unlink()


class TestLimpar:
    """Testes para o método limpar."""

    def test_limpar_cache_especifico(self, gerenciador_cache):
        """
        Testa remoção de cache específico de um processo.
        """
        num_processo = "123456789"
        modelo = "gpt-4o"

        # Cria arquivo de cache
        caminho = gerenciador_cache._obter_caminho_arquivo(num_processo, modelo)
        caminho.write_text("{}")

        assert caminho.exists()

        resultado = gerenciador_cache.limpar(num_processo, modelo)

        assert resultado is True
        assert not caminho.exists()

    def test_limpar_cache_que_nao_existe(self, gerenciador_cache):
        """
        Testa que não lança erro ao tentar limpar cache que não existe.
        """
        num_processo = "999999999"
        modelo = "gpt-4o"

        resultado = gerenciador_cache.limpar(num_processo, modelo)

        assert resultado is True

    def test_limpar_todos_os_caches(self, gerenciador_cache):
        """
        Testa limpeza de todos os caches quando num_processo é vazio.
        """
        # Cria múltiplos arquivos de cache
        for i in range(3):
            caminho = gerenciador_cache.diretorio / f"cache_{i}.json"
            caminho.write_text("{}")

        # Verifica que foram criados
        arquivos = list(gerenciador_cache.diretorio.glob("*.json"))
        assert len(arquivos) == 3

        resultado = gerenciador_cache.limpar("", "")

        assert resultado is True
        # Verifica que todos foram removidos
        arquivos = list(gerenciador_cache.diretorio.glob("*.json"))
        assert len(arquivos) == 0

    def test_limpar_com_num_processo_none(self, gerenciador_cache):
        """
        Testa limpeza de todos os caches quando num_processo é None.
        """
        # Cria arquivo de cache
        caminho = gerenciador_cache.diretorio / "cache_test.json"
        caminho.write_text("{}")

        resultado = gerenciador_cache.limpar(None, "")

        assert resultado is True
        # Verifica que foi removido
        arquivos = list(gerenciador_cache.diretorio.glob("*.json"))
        assert len(arquivos) == 0

    def test_limpar_com_erro_retorna_false(self, gerenciador_cache, caplog):
        """
        Testa que retorna False e loga warning quando há erro ao limpar.
        """
        num_processo = "123456789"
        modelo = "gpt-4o"

        # Cria o arquivo
        caminho = gerenciador_cache._obter_caminho_arquivo(num_processo, modelo)
        caminho.write_text("{}")

        # Mock apenas do método unlink do objeto Path específico
        original_unlink = caminho.unlink
        with patch.object(
            type(caminho), "unlink", side_effect=PermissionError("Sem permissão")
        ):
            with caplog.at_level(logging.WARNING):
                resultado = gerenciador_cache.limpar(num_processo, modelo)

            assert resultado is False
            assert "Erro ao limpar cache" in caplog.text

        # Limpar manualmente usando o método original
        if caminho.exists():
            original_unlink()

    def test_limpar_loga_informacao_sucesso(self, gerenciador_cache, caplog):
        """
        Testa que loga informação de sucesso ao limpar cache.
        """
        num_processo = "123456789"
        modelo = "gpt-4o"

        # Cria arquivo de cache
        caminho = gerenciador_cache._obter_caminho_arquivo(num_processo, modelo)
        caminho.write_text("{}")

        with caplog.at_level(logging.INFO):
            gerenciador_cache.limpar(num_processo, modelo)

        assert "Cache removido" in caplog.text
        assert str(caminho) in caplog.text

    def test_limpar_todos_loga_informacao_sucesso(self, gerenciador_cache, caplog):
        """
        Testa que loga informação ao limpar todos os caches.
        """
        # Cria arquivo de cache
        caminho = gerenciador_cache.diretorio / "test.json"
        caminho.write_text("{}")

        with caplog.at_level(logging.INFO):
            gerenciador_cache.limpar("", "")

        assert "Todos os caches removidos" in caplog.text
        assert str(gerenciador_cache.diretorio) in caplog.text


class TestIntegracaoCompleta:
    """Testes de integração completa do fluxo de cache."""

    def test_fluxo_completo_salvar_carregar_limpar(self, gerenciador_cache, mock_peca):
        """
        Testa fluxo completo: salvar, verificar existência, carregar e limpar.
        """
        num_processo = "123.456.789-0"
        modelo = "gpt-4o"
        pecas = (mock_peca,)

        # 1. Verifica que não existe
        assert not gerenciador_cache.existe(num_processo, modelo)

        # 2. Salva
        resultado = gerenciador_cache.salvar(num_processo, modelo, pecas)
        assert resultado is True

        # 3. Verifica que existe
        assert gerenciador_cache.existe(num_processo, modelo)

        # 4. Carrega
        pecas_carregadas = gerenciador_cache.carregar(num_processo, modelo)
        assert pecas_carregadas is not None
        assert len(pecas_carregadas) == 1
        assert pecas_carregadas[0] == {"id": "123", "nome": "Peça Teste"}

        # 5. Limpa
        resultado = gerenciador_cache.limpar(num_processo, modelo)
        assert resultado is True

        # 6. Verifica que não existe mais
        assert not gerenciador_cache.existe(num_processo, modelo)

    def test_multiplos_processos_modelos_diferentes(
        self, gerenciador_cache, mock_peca, mock_peca_dict
    ):
        """
        Testa gerenciamento de múltiplos processos e modelos simultaneamente.
        """
        processo1 = "111111111"
        processo2 = "222222222"
        modelo1 = "gpt-4o"
        modelo2 = "gpt-4-turbo"

        # Salva diferentes combinações
        gerenciador_cache.salvar(processo1, modelo1, [mock_peca])
        gerenciador_cache.salvar(processo1, modelo2, [mock_peca_dict])
        gerenciador_cache.salvar(processo2, modelo1, [mock_peca])

        # Verifica que todos existem
        assert gerenciador_cache.existe(processo1, modelo1)
        assert gerenciador_cache.existe(processo1, modelo2)
        assert gerenciador_cache.existe(processo2, modelo1)

        # Carrega e verifica conteúdos diferentes
        pecas_p1_m1 = gerenciador_cache.carregar(processo1, modelo1)
        pecas_p1_m2 = gerenciador_cache.carregar(processo1, modelo2)

        assert pecas_p1_m1 != pecas_p1_m2

        # Limpa apenas um
        gerenciador_cache.limpar(processo1, modelo1)

        # Verifica estado
        assert not gerenciador_cache.existe(processo1, modelo1)
        assert gerenciador_cache.existe(processo1, modelo2)
        assert gerenciador_cache.existe(processo2, modelo1)

        # Limpa todos
        gerenciador_cache.limpar("", "")
        assert not gerenciador_cache.existe(processo1, modelo2)
        assert not gerenciador_cache.existe(processo2, modelo1)
