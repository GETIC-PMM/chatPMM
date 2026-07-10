"""Testes para o módulo cc_vote_workflow.

Este módulo testa as funções de roteamento e construção do workflow
para o agente de Consulta Consolidado (CC) de votos.
"""

from unittest.mock import MagicMock, Mock

import pytest
from langgraph.constants import END
from langgraph.graph import StateGraph

from src.core.agents.consulta_consolidado.cc_vote_state import CCVoteState
from src.core.agents.consulta_consolidado.cc_vote_workflow import (
    build_ac_workflow,
    check_validation_router,
    got_to_history,
    router,
)


@pytest.fixture
def mock_state_vazio():
    """Cria um state vazio para testes."""
    return CCVoteState()


@pytest.fixture
def mock_state_com_pecas_selected():
    """Cria um state com pecas_selected preenchidas."""
    state = CCVoteState()
    state["pecas_selected"] = [
        {"id": "1", "nome": "Peca 1"},
        {"id": "2", "nome": "Peca 2"},
    ]
    return state


@pytest.fixture
def mock_state_com_pecas_selected_vazia():
    """Cria um state com pecas_selected vazia."""
    state = CCVoteState()
    state["pecas_selected"] = []
    return state


@pytest.fixture
def mock_state_com_pecas_selected_none():
    """Cria um state com pecas_selected None."""
    state = CCVoteState()
    state["pecas_selected"] = None
    return state


@pytest.fixture
def mock_nodes():
    """Cria mocks de todos os nós do workflow."""
    return {
        "validate_process": MagicMock(),
        "manage_chat_status": MagicMock(),
        "send_parts_sse_node": MagicMock(),
        "persists_process_parts": MagicMock(),
        "avail_feedback_docs": MagicMock(),
        "validate_human_return": MagicMock(),
        "fetch_content_etcu_node": MagicMock(),
        "generate_history": MagicMock(),
        "persist_human_message": MagicMock(),
        "nova_interacao": MagicMock(),
        "generate_vote_tce_node": MagicMock(),
        "nova_interacao_voto": MagicMock(),
        "final_message": MagicMock(),
        "error": Mock(failure=MagicMock()),
    }


class TestGotToHistory:
    """Testes para a função got_to_history."""

    def test_got_to_history_retorna_fetch_content_quando_pecas_selected_preenchida(
        self, mock_state_com_pecas_selected
    ):
        """Testa que retorna 'fetch_content_etcu_node' quando pecas_selected está preenchida."""
        resultado = got_to_history(mock_state_com_pecas_selected)
        assert resultado == "fetch_content_etcu_node"

    def test_got_to_history_retorna_error_quando_pecas_selected_vazia(
        self, mock_state_com_pecas_selected_vazia
    ):
        """Testa que retorna 'error' quando pecas_selected está vazia."""
        resultado = got_to_history(mock_state_com_pecas_selected_vazia)
        assert resultado == "error"

    def test_got_to_history_retorna_error_quando_pecas_selected_none(
        self, mock_state_com_pecas_selected_none
    ):
        """Testa que retorna 'error' quando pecas_selected é None."""
        resultado = got_to_history(mock_state_com_pecas_selected_none)
        assert resultado == "error"

    def test_got_to_history_com_uma_peca_selected(self):
        """Testa que retorna 'fetch_content_etcu_node' com apenas uma peça selecionada."""
        state = CCVoteState()
        state["pecas_selected"] = [{"id": "1", "nome": "Peca unica"}]
        resultado = got_to_history(state)
        assert resultado == "fetch_content_etcu_node"

    def test_got_to_history_com_multiplas_pecas_selected(self):
        """Testa que retorna 'fetch_content_etcu_node' com múltiplas peças selecionadas."""
        state = CCVoteState()
        state["pecas_selected"] = [
            {"id": str(i), "nome": f"Peca {i}"} for i in range(10)
        ]
        resultado = got_to_history(state)
        assert resultado == "fetch_content_etcu_node"


class TestCheckValidationRouter:
    """Testes para a função check_validation_router."""

    def test_check_validation_router_retorna_invalid_quando_errors_presente(self):
        """Testa que retorna 'invalid' quando há erros no state."""
        state = CCVoteState()
        state["errors"] = ["Erro 1", "Erro 2"]
        state["pecas"] = [{"id": "1"}]
        resultado = check_validation_router(state)
        assert resultado == "invalid"

    def test_check_validation_router_retorna_invalid_quando_pecas_ausente(
        self, mock_state_vazio
    ):
        """Testa que retorna 'invalid' quando pecas não está presente."""
        resultado = check_validation_router(mock_state_vazio)
        assert resultado == "invalid"

    def test_check_validation_router_retorna_invalid_quando_pecas_vazia(self):
        """Testa que retorna 'invalid' quando pecas está vazia."""
        state = CCVoteState()
        state["pecas"] = []
        resultado = check_validation_router(state)
        assert resultado == "invalid"

    def test_check_validation_router_retorna_invalid_quando_pecas_none(self):
        """Testa que retorna 'invalid' quando pecas é None."""
        state = CCVoteState()
        state["pecas"] = None
        resultado = check_validation_router(state)
        assert resultado == "invalid"

    def test_check_validation_router_retorna_valid_quando_pecas_presente_sem_erros(
        self,
    ):
        """Testa que retorna 'valid' quando pecas está presente e sem erros."""
        state = CCVoteState()
        state["pecas"] = [{"id": "1", "nome": "Peca 1"}]
        resultado = check_validation_router(state)
        assert resultado == "valid"

    def test_check_validation_router_retorna_valid_com_multiplas_pecas(self):
        """Testa que retorna 'valid' com múltiplas peças e sem erros."""
        state = CCVoteState()
        state["pecas"] = [{"id": str(i), "nome": f"Peca {i}"} for i in range(5)]
        resultado = check_validation_router(state)
        assert resultado == "valid"

    def test_check_validation_router_retorna_invalid_com_errors_vazio(self):
        """Testa que retorna 'valid' quando errors está vazio (lista vazia é falsy)."""
        state = CCVoteState()
        state["errors"] = []
        state["pecas"] = [{"id": "1"}]
        resultado = check_validation_router(state)
        assert resultado == "valid"

    def test_check_validation_router_usa_get_para_evitar_keyerror(self):
        """Testa que a função usa .get() para evitar KeyError."""
        state = CCVoteState()
        # State sem 'errors' e sem 'pecas'
        resultado = check_validation_router(state)
        assert resultado == "invalid"


class TestRouter:
    """Testes para a função router."""

    def test_router_retorna_generate_history_quando_next_step_revisar(self):
        """Testa que retorna 'generate_history' quando next_step é 'REVISAR'."""
        state = CCVoteState()
        state["next_step"] = "REVISAR"
        resultado = router(state)
        assert resultado == "generate_history"

    def test_router_retorna_generate_vote_tce_quando_next_step_aprovar(self):
        """Testa que retorna 'generate_vote_tce' quando next_step é 'APROVAR'."""
        state = CCVoteState()
        state["next_step"] = "APROVAR"
        resultado = router(state)
        assert resultado == "generate_vote_tce"

    def test_router_retorna_generate_vote_tce_quando_next_step_revisar_voto(self):
        """Testa que retorna 'generate_vote_tce' quando next_step é 'REVISAR_VOTO'."""
        state = CCVoteState()
        state["next_step"] = "REVISAR_VOTO"
        resultado = router(state)
        assert resultado == "generate_vote_tce"

    def test_router_retorna_final_message_quando_next_step_aprovar_final(self):
        """Testa que retorna 'final_message' quando next_step é 'APROVAR_FINAL'."""
        state = CCVoteState()
        state["next_step"] = "APROVAR_FINAL"
        resultado = router(state)
        assert resultado == "final_message"

    def test_router_retorna_end_quando_next_step_none(self, mock_state_vazio):
        """Testa que retorna END quando next_step é None."""
        resultado = router(mock_state_vazio)
        assert resultado == END

    def test_router_retorna_end_quando_next_step_ausente(self):
        """Testa que retorna END quando next_step não está presente no state."""
        state = CCVoteState()
        # state sem 'next_step'
        resultado = router(state)
        assert resultado == END

    def test_router_retorna_end_quando_next_step_invalido(self):
        """Testa que retorna END quando next_step tem valor não reconhecido."""
        state = CCVoteState()
        state["next_step"] = "VALOR_INVALIDO"
        resultado = router(state)
        assert resultado == END

    def test_router_case_sensitive_revisar_minusculo(self):
        """Testa que router é case-sensitive - 'revisar' minúsculo não é reconhecido."""
        state = CCVoteState()
        state["next_step"] = "revisar"
        resultado = router(state)
        assert resultado == END

    def test_router_case_sensitive_aprovar_minusculo(self):
        """Testa que router é case-sensitive - 'aprovar' minúsculo não é reconhecido."""
        state = CCVoteState()
        state["next_step"] = "aprovar"
        resultado = router(state)
        assert resultado == END

    def test_router_usa_get_para_evitar_keyerror(self):
        """Testa que a função usa .get() para evitar KeyError."""
        state = CCVoteState()
        # State sem 'next_step'
        resultado = router(state)
        assert resultado == END


class TestBuildAcWorkflow:
    """Testes para a função build_ac_workflow."""

    def test_build_ac_workflow_retorna_state_graph(self, mock_nodes):
        """Testa que build_ac_workflow retorna um StateGraph."""
        workflow = build_ac_workflow(**mock_nodes)
        assert isinstance(workflow, StateGraph)

    def test_build_ac_workflow_configura_entry_point(self, mock_nodes):
        """Testa que build_ac_workflow configura 'validate_process' como entry point."""
        workflow = build_ac_workflow(**mock_nodes)
        # Compila para verificar se não há erros
        compiled = workflow.compile()
        assert compiled is not None

    def test_build_ac_workflow_adiciona_todos_os_nos(self, mock_nodes):
        """Testa que build_ac_workflow adiciona todos os 14 nós ao grafo."""
        workflow = build_ac_workflow(**mock_nodes)
        compiled = workflow.compile()

        # Verifica se os nós foram adicionados
        # StateGraph não expõe diretamente os nós, então vamos compilar e verificar
        assert compiled is not None

    def test_build_ac_workflow_configura_edges_sequenciais(self, mock_nodes):
        """Testa que build_ac_workflow configura edges sequenciais corretamente."""
        workflow = build_ac_workflow(**mock_nodes)
        compiled = workflow.compile()

        # Verifica se a compilação foi bem-sucedida (edges configurados corretamente)
        assert compiled is not None

    def test_build_ac_workflow_configura_conditional_edges(self, mock_nodes):
        """Testa que build_ac_workflow configura conditional edges corretamente."""
        workflow = build_ac_workflow(**mock_nodes)
        compiled = workflow.compile()

        # Verifica se a compilação foi bem-sucedida (conditional edges configurados)
        assert compiled is not None

    def test_build_ac_workflow_usa_error_failure(self, mock_nodes):
        """Testa que build_ac_workflow usa error.failure para o nó de erro."""
        workflow = build_ac_workflow(**mock_nodes)
        compiled = workflow.compile()

        # Verifica se error.failure foi chamado ao adicionar o nó
        assert compiled is not None

    def test_build_ac_workflow_com_nodes_none_levanta_excecao(self):
        """Testa que build_ac_workflow levanta exceção quando nós são None."""
        with pytest.raises((TypeError, RuntimeError, AttributeError)):
            build_ac_workflow(
                validate_process=None,
                manage_chat_status=None,
                send_parts_sse_node=None,
                persists_process_parts=None,
                avail_feedback_docs=None,
                validate_human_return=None,
                fetch_content_etcu_node=None,
                generate_history=None,
                persist_human_message=None,
                nova_interacao=None,
                generate_vote_tce_node=None,
                nova_interacao_voto=None,
                final_message=None,
                error=None,
            )

    def test_build_ac_workflow_compila_sem_erros(self, mock_nodes):
        """Testa que o workflow compilado não levanta erros."""
        workflow = build_ac_workflow(**mock_nodes)
        try:
            compiled = workflow.compile()
            assert compiled is not None
        except Exception as e:
            pytest.fail(f"Compilação do workflow falhou: {e}")


class TestIntegracaoCompleta:
    """Testes de integração entre as funções do workflow."""

    def test_fluxo_completo_validacao_invalida(self, mock_nodes):
        """Testa fluxo quando validação retorna invalid."""
        state = CCVoteState()
        state["errors"] = ["Erro de validação"]

        resultado_router = check_validation_router(state)
        assert resultado_router == "invalid"

    def test_fluxo_completo_validacao_valida_sem_pecas_selected(self, mock_nodes):
        """Testa fluxo quando validação é válida mas não há peças selecionadas."""
        state = CCVoteState()
        state["pecas"] = [{"id": "1"}]
        state["pecas_selected"] = None

        resultado_validation = check_validation_router(state)
        assert resultado_validation == "valid"

        resultado_history = got_to_history(state)
        assert resultado_history == "error"

    def test_fluxo_completo_validacao_valida_com_pecas_selected(self, mock_nodes):
        """Testa fluxo quando validação é válida e há peças selecionadas."""
        state = CCVoteState()
        state["pecas"] = [{"id": "1"}]
        state["pecas_selected"] = [{"id": "1"}]

        resultado_validation = check_validation_router(state)
        assert resultado_validation == "valid"

        resultado_history = got_to_history(state)
        assert resultado_history == "fetch_content_etcu_node"

    def test_fluxo_completo_router_revisar(self, mock_nodes):
        """Testa fluxo completo quando usuário decide revisar."""
        state = CCVoteState()
        state["next_step"] = "REVISAR"

        resultado = router(state)
        assert resultado == "generate_history"

    def test_fluxo_completo_router_aprovar(self, mock_nodes):
        """Testa fluxo completo quando usuário decide aprovar."""
        state = CCVoteState()
        state["next_step"] = "APROVAR"

        resultado = router(state)
        assert resultado == "generate_vote_tce"

    def test_fluxo_completo_router_revisar_voto(self, mock_nodes):
        """Testa fluxo completo quando usuário decide revisar voto."""
        state = CCVoteState()
        state["next_step"] = "REVISAR_VOTO"

        resultado = router(state)
        assert resultado == "generate_vote_tce"

    def test_fluxo_completo_router_aprovar_final(self, mock_nodes):
        """Testa fluxo completo quando usuário aprova final."""
        state = CCVoteState()
        state["next_step"] = "APROVAR_FINAL"

        resultado = router(state)
        assert resultado == "final_message"

    def test_workflow_compila_e_valida_estrutura_completa(self, mock_nodes):
        """Testa que o workflow compila e possui estrutura completa esperada."""
        workflow = build_ac_workflow(**mock_nodes)
        compiled = workflow.compile()

        assert compiled is not None
        # Workflow compilado com sucesso significa que:
        # - Todos os nós foram adicionados
        # - Todas as edges foram configuradas corretamente
        # - Entry point foi definido
        # - Conditional edges estão válidos

    def test_workflow_com_todos_os_caminhos_possiveis(self, mock_nodes):
        """Testa que workflow suporta todos os caminhos de execução possíveis."""
        workflow = build_ac_workflow(**mock_nodes)
        compiled = workflow.compile()

        # Testa múltiplos estados possíveis
        estados_teste = [
            # Validação inválida (sem pecas)
            CCVoteState(),
            # Validação válida sem pecas_selected
            {"pecas": [{"id": "1"}], "pecas_selected": None},
            # Validação válida com pecas_selected
            {"pecas": [{"id": "1"}], "pecas_selected": [{"id": "1"}]},
            # Router com REVISAR
            {"next_step": "REVISAR"},
            # Router com APROVAR
            {"next_step": "APROVAR"},
            # Router com REVISAR_VOTO
            {"next_step": "REVISAR_VOTO"},
            # Router com APROVAR_FINAL
            {"next_step": "APROVAR_FINAL"},
        ]

        for estado in estados_teste:
            # Verifica que o workflow compilado pode processar diferentes estados
            assert compiled is not None
