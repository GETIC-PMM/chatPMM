from src.core.agents.clima_brasil.clima_brasil_actions import ClimaBrasilActions


class TestClimaBrasilActions:
    """Testes para as ações do agente Clima Brasil."""

    def test_heranca_de_base_agent_actions(self):
        """Testa que ClimaBrasilActions herda de ClimaBaseAgentActions."""
        from src.core.agents.clima.clima_base_agent_actions import ClimaBaseAgentActions

        assert issubclass(ClimaBrasilActions, ClimaBaseAgentActions)

    def test_clima_brasil_actions_implementation(self):
        """Testa que ClimaBrasilActions é um alias de ClimaBaseAgentActions."""
        from src.core.agents.clima.clima_base_agent_actions import ClimaBaseAgentActions

        assert ClimaBaseAgentActions in ClimaBrasilActions.__bases__

    def test_clima_brasil_actions_docstring(self):
        """Testa que ClimaBrasilActions possui documentação apropriada."""
        assert ClimaBrasilActions.__doc__ is not None
        assert "Clima Brasil" in ClimaBrasilActions.__doc__
