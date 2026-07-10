from src.core.agents.climate_scanner.climate_scanner_state import ClimateScannerState


class TestClimateScannerState:
    """Testes para o estado específico do agente Climate Scanner."""

    def test_heranca_de_clima_state(self):
        """Testa que ClimateScannerState herda de ClimaState."""
        from src.core.agents.clima.clima_state import ClimaState

        estado = ClimateScannerState()

        assert isinstance(estado, ClimaState)

    def test_criacao_estado_scanner_vazio(self):
        """Testa criação de um ClimateScannerState vazio."""
        estado = ClimateScannerState()

        assert estado.id_agente is None
        assert estado.usuario is None
        assert estado.chat_id is None
        assert estado.messages == []

    def test_criacao_estado_scanner_com_dados(self):
        """Testa criação de ClimateScannerState com dados iniciais."""
        estado = ClimateScannerState(
            id_agente="CLIMATE_SCANNER_001",
            usuario="usuario_scanner",
            chat_id="chat_scanner_123",
            base_prompt="Escanear mudanças climáticas",
        )

        assert estado.id_agente == "CLIMATE_SCANNER_001"
        assert estado.usuario == "usuario_scanner"
        assert estado.chat_id == "chat_scanner_123"
        assert estado.base_prompt == "Escanear mudanças climáticas"

    def test_compatibilidade_retroativa(self):
        """Testa compatibilidade retroativa com código que importa ClimateScannerState."""
        # ClimateScannerState deve funcionar como antes
        estado = ClimateScannerState(
            type_content="documento_scanner",
            axis_to_process=["eixo_a", "eixo_b"],
            current_region="global",
        )

        assert estado.type_content == "documento_scanner"
        assert len(estado.axis_to_process) == 2
        assert estado.current_region == "global"

    def test_mutacao_estado_scanner(self):
        """Testa mutação de estado específico do Scanner."""
        estado = ClimateScannerState()

        estado.usuario = "novo_usuario_scanner"
        estado.id_agente = "CLIMATE_SCANNER_002"
        estado.current_region = "antártica"

        assert estado.usuario == "novo_usuario_scanner"
        assert estado.id_agente == "CLIMATE_SCANNER_002"
        assert estado.current_region == "antártica"

    def test_dados_risco_scanner_global(self):
        """Testa armazenamento de dados de risco global do Scanner."""
        estado = ClimateScannerState(
            risk_assessment_data={
                "oceano_atlantico": {"risco_alto": 25, "risco_medio": 30},
                "oceano_pacifico": {"risco_alto": 20, "risco_medio": 28},
                "ambiente_terrestre": {"risco_alto": 15, "risco_medio": 22},
            }
        )

        assert len(estado.risk_assessment_data) == 3
        assert estado.risk_assessment_data["oceano_atlantico"]["risco_alto"] == 25
        assert estado.risk_assessment_data["oceano_pacifico"]["risco_medio"] == 28

    def test_componentes_scanner(self):
        """Testa armazenamento de componentes do scanner."""
        estado = ClimateScannerState(
            components_data={
                "componentes": {
                    "sensor_temperatura": {
                        "nome": "Sensor de Temperatura",
                        "status": "ativo",
                    },
                    "sensor_umidade": {"nome": "Sensor de Umidade", "status": "ativo"},
                }
            }
        )

        assert len(estado.components_data["componentes"]) == 2
        assert (
            estado.components_data["componentes"]["sensor_temperatura"]["status"]
            == "ativo"
        )
