from langchain_core.messages import AIMessage, HumanMessage

from src.core.agents.clima.clima_state import ClimaState
from src.domain.schemas import ChatTokenResponse


class TestClimaState:
    """Testes para o modelo de estado consolidado ClimaState."""

    def test_criacao_estado_vazio(self):
        """Testa a criação de um estado ClimaState vazio."""
        estado = ClimaState()

        assert estado.type_content is None
        assert estado.main_csv_file is None
        assert estado.messages == []
        assert estado.base_prompt is None
        assert estado.current_item is None
        assert estado.current_prompt is None
        assert estado.documents_markdown == []
        assert estado.error is None
        assert estado.error_details is None
        assert estado.chat_id is None
        assert estado.axis_to_process is None
        assert estado.axis_processed is None
        assert estado.componente_to_process is None
        assert estado.component_processed is None
        assert estado.item_to_process is None
        assert estado.item_processed is None
        assert estado.current_region is None
        assert estado.risk_assessment_data == {}
        assert estado.components_data is None
        assert estado.id_agente is None
        assert estado.usuario is None
        assert isinstance(estado.contador_tokens, ChatTokenResponse)
        assert estado.unprocessed_evidences_by_code == []
        assert estado.unprocessed_evidences_by_link == []

    def test_criacao_estado_com_parametros(self):
        """Testa a criação de um estado com parâmetros iniciais."""
        mensagens = [
            HumanMessage(content="mensagem do usuário"),
            AIMessage(content="resposta da IA"),
        ]
        dados_csv = [{"chave": "valor1"}, {"chave": "valor2"}]

        estado = ClimaState(
            type_content="documento",
            main_csv_file=dados_csv,
            messages=mensagens,
            base_prompt="prompt base do agente",
            current_item="item_atual",
            chat_id="chat_123",
            usuario="usuario_teste",
            id_agente="CLIMA_BRASIL",
        )

        assert estado.type_content == "documento"
        assert estado.main_csv_file == dados_csv
        assert estado.messages == mensagens
        assert estado.base_prompt == "prompt base do agente"
        assert estado.current_item == "item_atual"
        assert estado.chat_id == "chat_123"
        assert estado.usuario == "usuario_teste"
        assert estado.id_agente == "CLIMA_BRASIL"

    def test_mutacao_estado_mensagens(self):
        """Testa a mutação do estado adicionando mensagens."""
        estado = ClimaState()

        mensagem_usuario = HumanMessage(content="nova mensagem")
        estado.messages.append(mensagem_usuario)

        assert len(estado.messages) == 1
        assert estado.messages[0].content == "nova mensagem"

    def test_mutacao_estado_riscos(self):
        """Testa a mutação dos dados de avaliação de risco."""
        estado = ClimaState()

        dados_risco = {
            "eixo_1": {"risco_alto": 5, "risco_medio": 10},
            "eixo_2": {"risco_alto": 3, "risco_medio": 7},
        }
        estado.risk_assessment_data = dados_risco

        assert estado.risk_assessment_data["eixo_1"]["risco_alto"] == 5
        assert estado.risk_assessment_data["eixo_2"]["risco_medio"] == 7

    def test_validacao_listas_processamento(self):
        """Testa validação de listas de processamento."""
        estado = ClimaState(
            axis_to_process=["eixo_1", "eixo_2"],
            axis_processed=["eixo_1"],
            componente_to_process=["comp_a", "comp_b"],
            component_processed=["comp_a"],
        )

        assert len(estado.axis_to_process) == 2
        assert len(estado.axis_processed) == 1
        assert len(estado.componente_to_process) == 2
        assert len(estado.component_processed) == 1

    def test_tratamento_de_erro(self):
        """Testa armazenamento de informações de erro no estado."""
        estado = ClimaState()

        estado.error = "Erro ao processar documento"
        estado.error_details = {
            "tipo": "ProcessamentoException",
            "mensagem": "Falha ao extrair dados",
            "codigo": "ERR_001",
        }

        assert estado.error == "Erro ao processar documento"
        assert estado.error_details["tipo"] == "ProcessamentoException"
        assert estado.error_details["codigo"] == "ERR_001"

    def test_documento_markdown(self):
        """Testa armazenamento de documentos em formato markdown."""
        estado = ClimaState()

        doc_markdown = [
            "# Documento 1\nConteúdo do documento 1",
            "# Documento 2\nConteúdo do documento 2",
        ]
        estado.documents_markdown = doc_markdown

        assert len(estado.documents_markdown) == 2
        assert "Documento 1" in estado.documents_markdown[0]
        assert "Documento 2" in estado.documents_markdown[1]

    def test_token_counter(self):
        """Testa o contador de tokens padrão."""
        estado = ClimaState()

        assert isinstance(estado.contador_tokens, ChatTokenResponse)
        assert estado.contador_tokens.total_tokens == 0

    def test_evidencias_nao_processadas(self):
        """Testa rastreamento de evidências não processadas."""
        estado = ClimaState(
            unprocessed_evidences_by_code=["EV001", "EV002"],
            unprocessed_evidences_by_link=["link1", "link2"],
        )

        assert len(estado.unprocessed_evidences_by_code) == 2
        assert len(estado.unprocessed_evidences_by_link) == 2
        assert "EV001" in estado.unprocessed_evidences_by_code
        assert "link1" in estado.unprocessed_evidences_by_link

    def test_regiao_atual(self):
        """Testa armazenamento da região atual processada."""
        estado = ClimaState(current_region="nordeste")

        assert estado.current_region == "nordeste"

    def test_dados_componentes(self):
        """Testa armazenamento de dados de componentes."""
        estado = ClimaState(
            components_data={
                "componentes": {
                    "A1": {"nome": "Componente A1", "status": "processado"},
                    "B2": {"nome": "Componente B2", "status": "pendente"},
                }
            }
        )

        assert "componentes" in estado.components_data
        assert "A1" in estado.components_data["componentes"]
        assert estado.components_data["componentes"]["B2"]["status"] == "pendente"
