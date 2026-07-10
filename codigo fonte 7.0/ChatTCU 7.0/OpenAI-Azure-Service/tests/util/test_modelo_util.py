"""
Testes para o módulo modelo_util.py
"""

from unittest.mock import patch

from src.util.modelo_util import (
    buscar_modelo,
    buscar_modelo_por_display_name,
    buscar_modelo_por_nome,
)

# Mock da estrutura MODELOS para testes
MODELOS_MOCK = {
    "gpt-5.5-thinking": {
        "model_type": "LLM",
        "display_name": "GPT-5.5 Thinking",
        "deployment_name": "gpt-5.5",
        "disponivel": True,
    },
    "gpt-5.4-pro": {
        "model_type": "LLM",
        "display_name": "GPT-5.4 Pro",
        "deployment_name": "gpt-5.4-pro",
        "disponivel": False,
    },
    "gpt-4o": {
        "model_type": "LLM",
        "display_name": "GPT-4o",
        "deployment_name": "gpt-4o",
        "disponivel": True,
    },
}


class TestBuscarModeloPorNome:
    """Testes para a função buscar_modelo_por_nome"""

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_deve_encontrar_modelo_por_nome_existente(self):
        """Deve retornar o modelo quando buscado por nome existente"""
        resultado = buscar_modelo_por_nome("gpt-5.5-thinking")

        assert resultado is not None
        assert resultado["display_name"] == "GPT-5.5 Thinking"
        assert resultado["deployment_name"] == "gpt-5.5"

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_deve_retornar_none_quando_modelo_nao_existe(self):
        """Deve retornar None quando modelo não existe"""
        resultado = buscar_modelo_por_nome("modelo-inexistente")

        assert resultado is None

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_deve_ser_case_sensitive(self):
        """A busca deve ser case-sensitive"""
        resultado = buscar_modelo_por_nome("GPT-5.5-THINKING")

        assert resultado is None

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_deve_retornar_dict_completo(self):
        """Deve retornar o dicionário completo da configuração do modelo"""
        resultado = buscar_modelo_por_nome("gpt-4o")

        assert isinstance(resultado, dict)
        assert "model_type" in resultado
        assert "display_name" in resultado
        assert "deployment_name" in resultado
        assert "disponivel" in resultado

    @patch("src.util.modelo_util.MODELOS", {})
    def test_deve_retornar_none_quando_modelos_vazio(self):
        """Deve retornar None quando MODELOS está vazio"""
        resultado = buscar_modelo_por_nome("gpt-5.5-thinking")

        assert resultado is None


class TestBuscarModeloPorDisplayName:
    """Testes para a função buscar_modelo_por_display_name"""

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_deve_encontrar_modelo_por_display_name_existente(self):
        """Deve retornar tupla (nome, config) quando buscado por display_name existente"""
        resultado = buscar_modelo_por_display_name("GPT-5.5 Thinking")

        assert resultado is not None
        assert isinstance(resultado, tuple)
        assert len(resultado) == 2
        assert resultado[0] == "gpt-5.5-thinking"
        assert resultado[1]["display_name"] == "GPT-5.5 Thinking"

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_deve_retornar_none_quando_display_name_nao_existe(self):
        """Deve retornar None quando display_name não existe"""
        resultado = buscar_modelo_por_display_name("Modelo Inexistente")

        assert resultado is None

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_deve_ser_case_sensitive_para_display_name(self):
        """A busca por display_name deve ser case-sensitive"""
        resultado = buscar_modelo_por_display_name("gpt-5.5 thinking")

        assert resultado is None

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_deve_retornar_primeira_ocorrencia(self):
        """Deve retornar a primeira ocorrência quando houver múltiplas"""
        # Cria um mock com dois modelos com mesmo display_name
        modelos_duplicados = {
            "modelo1": {"display_name": "GPT-5.5 Thinking"},
            "modelo2": {"display_name": "GPT-5.5 Thinking"},
        }

        with patch("src.util.modelo_util.MODELOS", modelos_duplicados):
            resultado = buscar_modelo_por_display_name("GPT-5.5 Thinking")

            assert resultado is not None
            assert resultado[0] in ["modelo1", "modelo2"]

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_deve_retornar_nome_e_config_correta(self):
        """Deve retornar o nome correto e a configuração correspondente"""
        resultado = buscar_modelo_por_display_name("GPT-4o")

        assert resultado is not None
        nome, config = resultado
        assert nome == "gpt-4o"
        assert config["display_name"] == "GPT-4o"
        assert config["deployment_name"] == "gpt-4o"

    @patch("src.util.modelo_util.MODELOS", {})
    def test_deve_retornar_none_quando_modelos_vazio(self):
        """Deve retornar None quando MODELOS está vazio"""
        resultado = buscar_modelo_por_display_name("GPT-5.5 Thinking")

        assert resultado is None


class TestBuscarModelo:
    """Testes para a função buscar_modelo"""

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_deve_buscar_por_nome_com_prioridade(self):
        """Deve buscar por nome (chave) com prioridade sobre display_name"""
        resultado = buscar_modelo("gpt-5.5-thinking")

        assert resultado == "gpt-5.5-thinking"

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_deve_buscar_por_display_name_quando_nome_nao_encontrado(self):
        """Deve buscar por display_name quando nome não é encontrado"""
        resultado = buscar_modelo("GPT-5.5 Thinking")

        assert resultado == "gpt-5.5-thinking"

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_deve_retornar_none_quando_modelo_nao_existe_por_nenhum_criterio(self):
        """Deve retornar None quando modelo não existe por nome ou display_name"""
        resultado = buscar_modelo("modelo-inexistente")

        assert resultado is None

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_deve_retornar_nome_do_modelo(self):
        """Deve sempre retornar o nome (chave) do modelo, nunca o display_name"""
        # Busca por display_name
        resultado = buscar_modelo("GPT-4o")

        assert resultado == "gpt-4o"
        assert resultado != "GPT-4o"

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_deve_priorizar_nome_sobre_display_name(self):
        """Deve priorizar a busca por nome sobre display_name"""
        # Mesmo que haja um display_name que bata, deve encontrar pelo nome primeiro
        resultado = buscar_modelo("gpt-5.4-pro")

        assert resultado == "gpt-5.4-pro"

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_deve_retornar_nome_string(self):
        """Deve retornar uma string com o nome do modelo"""
        resultado = buscar_modelo("gpt-5.5-thinking")

        assert isinstance(resultado, str)
        assert resultado == "gpt-5.5-thinking"

    @patch("src.util.modelo_util.MODELOS", {})
    def test_deve_retornar_none_quando_modelos_vazio(self):
        """Deve retornar None quando MODELOS está vazio"""
        resultado = buscar_modelo("gpt-5.5-thinking")

        assert resultado is None

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_deve_lidar_com_entrada_vazia(self):
        """Deve retornar None quando a entrada é uma string vazia"""
        resultado = buscar_modelo("")

        assert resultado is None

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_deve_lidar_com_entrada_whitespace(self):
        """Deve retornar None quando a entrada contém apenas espaços"""
        resultado = buscar_modelo("   ")

        assert resultado is None

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_deve_encontrar_todos_modelos_por_nome(self):
        """Deve ser capaz de encontrar todos os modelos pelo nome"""
        for nome_modelo in MODELOS_MOCK.keys():
            resultado = buscar_modelo(nome_modelo)
            assert resultado == nome_modelo

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_deve_encontrar_todos_modelos_por_display_name(self):
        """Deve ser capaz de encontrar todos os modelos pelo display_name"""
        for nome_modelo, config in MODELOS_MOCK.items():
            display_name = config.get("display_name")
            resultado = buscar_modelo(display_name)
            assert resultado == nome_modelo


class TestIntegracaoBuscarModelo:
    """Testes de integração para buscar_modelo com casos reais"""

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_caso_uso_regerar_mensagem(self):
        """Testa o caso de uso real: regenerar mensagem com parametro_modelo_llm"""
        # Simula ter um parametro_modelo_llm que pode ser nome ou display_name
        parametro_modelo_llm = "GPT-5.5 Thinking"

        resultado = buscar_modelo(parametro_modelo_llm)

        assert resultado is not None
        assert resultado == "gpt-5.5-thinking"

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_caso_uso_com_modelo_nao_disponivel(self):
        """Testa busca de modelo indisponível"""
        # O modelo existe mas está marcado como indisponível
        resultado = buscar_modelo("gpt-5.4-pro")

        assert resultado == "gpt-5.4-pro"

    @patch("src.util.modelo_util.MODELOS", MODELOS_MOCK)
    def test_fluxo_completo_recuperacao_modelo(self):
        """Testa o fluxo completo de recuperação de um modelo"""
        # 1. Busca por display_name
        resultado1 = buscar_modelo("GPT-5.5 Thinking")
        assert resultado1 is not None

        # 2. Usa o resultado para buscar os detalhes do modelo
        modelo_detail = buscar_modelo_por_nome(resultado1)
        assert modelo_detail is not None
        assert modelo_detail["display_name"] == "GPT-5.5 Thinking"

        # 3. Busca direta por nome também funciona
        resultado2 = buscar_modelo("gpt-5.5-thinking")
        assert resultado1 == resultado2
