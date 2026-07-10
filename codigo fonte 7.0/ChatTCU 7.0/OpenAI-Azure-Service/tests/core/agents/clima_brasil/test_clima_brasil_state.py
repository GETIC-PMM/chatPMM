from src.core.agents.clima_brasil.clima_brasil_state import ClimaBrasilState


class TestClimaBrasilState:
    """Testes para o estado específico do agente Clima Brasil."""

    def test_heranca_de_clima_state(self):
        """Testa que ClimaBrasilState herda de ClimaState."""
        from src.core.agents.clima.clima_state import ClimaState

        estado = ClimaBrasilState()

        assert isinstance(estado, ClimaState)

    def test_criacao_estado_brasil_vazio(self):
        """Testa criação de um ClimaBrasilState vazio."""
        estado = ClimaBrasilState()

        assert estado.id_agente is None
        assert estado.usuario is None
        assert estado.chat_id is None
        assert estado.messages == []

    def test_criacao_estado_brasil_com_dados(self):
        """Testa criação de ClimaBrasilState com dados iniciais."""
        estado = ClimaBrasilState(
            id_agente="CLIMA_BRASIL_001",
            usuario="usuario_brasil",
            chat_id="chat_brasil_123",
            base_prompt="Analisar risco climático brasileiro",
        )

        assert estado.id_agente == "CLIMA_BRASIL_001"
        assert estado.usuario == "usuario_brasil"
        assert estado.chat_id == "chat_brasil_123"
        assert estado.base_prompt == "Analisar risco climático brasileiro"

    def test_compatibilidade_retroativa(self):
        """Testa compatibilidade retroativa com código que importa ClimaBrasilState."""
        # ClimaBrasilState deve funcionar como antes
        estado = ClimaBrasilState(
            type_content="documento_brasil",
            axis_to_process=["eixo_1", "eixo_2", "eixo_3"],
            current_region="sul",
        )

        assert estado.type_content == "documento_brasil"
        assert len(estado.axis_to_process) == 3
        assert estado.current_region == "sul"

    def test_mutacao_estado_brasil(self):
        """Testa mutação de estado específico do Brasil."""
        estado = ClimaBrasilState()

        estado.usuario = "novo_usuario"
        estado.id_agente = "CLIMA_BRASIL_002"
        estado.current_region = "sudeste"

        assert estado.usuario == "novo_usuario"
        assert estado.id_agente == "CLIMA_BRASIL_002"
        assert estado.current_region == "sudeste"

    def test_dados_risco_especificos_brasil(self):
        """Testa armazenamento de dados de risco específicos do Brasil."""
        estado = ClimaBrasilState(
            risk_assessment_data={
                "norte": {"risco_alto": 15, "risco_medio": 20},
                "nordeste": {"risco_alto": 10, "risco_medio": 18},
                "centro_oeste": {"risco_alto": 8, "risco_medio": 12},
                "sudeste": {"risco_alto": 5, "risco_medio": 10},
                "sul": {"risco_alto": 3, "risco_medio": 8},
            }
        )

        assert len(estado.risk_assessment_data) == 5
        assert estado.risk_assessment_data["norte"]["risco_alto"] == 15
        assert estado.risk_assessment_data["sul"]["risco_medio"] == 8
