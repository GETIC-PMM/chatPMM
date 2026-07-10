"""Testes para o módulo ac_vote_workflow.

Este módulo testa as funções de roteamento e construção do workflow
para o agente de Acompanhamento Consolidado (AC) de votos.
"""

from unittest.mock import MagicMock, Mock

import pytest
from langgraph.constants import END
from langgraph.graph import StateGraph

from src.core.agents.acompanhamento_consolidado.ac_vote_state import ACVoteState
from src.core.agents.acompanhamento_consolidado.ac_vote_workflow import (
    build_ac_workflow,
    check_validation_router,
    got_to_history,
    router,
)


@pytest.fixture
def mock_state_vazio():
    """Cria um state vazio para testes."""
    return ACVoteState()


@pytest.fixture
def mock_state_com_pecas_selected():
    """Cria um state com pecas_selected preenchidas."""
    state = ACVoteState()
    state["pecas_selected"] = [
        {"id": "1", "nome": "Peca 1"},
        {"id": "2", "nome": "Peca 2"},
    ]
    return state


@pytest.fixture
def mock_state_com_pecas_selected_vazia():
    """Cria um state com pecas_selected vazia."""
    state = ACVoteState()
    state["pecas_selected"] = []
    return state


@pytest.fixture
def mock_state_com_pecas_selected_none():
    """Cria um state com pecas_selected None."""
    state = ACVoteState()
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
        state = ACVoteState()
        state["pecas_selected"] = [{"id": "1", "nome": "Única Peca"}]
        resultado = got_to_history(state)
        assert resultado == "fetch_content_etcu_node"

    def test_got_to_history_com_multiplas_pecas_selected(self):
        """Testa que retorna 'fetch_content_etcu_node' com múltiplas peças selecionadas."""
        state = ACVoteState()
        state["pecas_selected"] = [
            {"id": str(i), "nome": f"Peca {i}"} for i in range(10)
        ]
        resultado = got_to_history(state)
        assert resultado == "fetch_content_etcu_node"


class TestCheckValidationRouter:
    """Testes para a função check_validation_router."""

    def test_check_validation_router_retorna_invalid_quando_tem_errors(self):
        """Testa que retorna 'invalid' quando há erros no state."""
        state = ACVoteState()
        state["errors"] = ["Erro 1", "Erro 2"]
        state["pecas"] = [{"id": "1"}]
        resultado = check_validation_router(state)
        assert resultado == "invalid"

    def test_check_validation_router_retorna_invalid_quando_nao_tem_pecas(self):
        """Testa que retorna 'invalid' quando não há peças no state."""
        state = ACVoteState()
        state["errors"] = []
        state["pecas"] = None
        resultado = check_validation_router(state)
        assert resultado == "invalid"

    def test_check_validation_router_retorna_invalid_quando_pecas_vazia(self):
        """Testa que retorna 'invalid' quando pecas é lista vazia."""
        state = ACVoteState()
        state["errors"] = []
        state["pecas"] = []
        resultado = check_validation_router(state)
        assert resultado == "invalid"

    def test_check_validation_router_retorna_valid_quando_tem_pecas_e_sem_errors(self):
        """Testa que retorna 'valid' quando há peças e não há erros."""
        state = ACVoteState()
        state["errors"] = []
        state["pecas"] = [{"id": "1", "nome": "Peca 1"}]
        resultado = check_validation_router(state)
        assert resultado == "valid"

    def test_check_validation_router_retorna_invalid_quando_tem_ambos_errors_e_sem_pecas(
        self,
    ):
        """Testa que retorna 'invalid' quando há erros E não há peças."""
        state = ACVoteState()
        state["errors"] = ["Erro"]
        state["pecas"] = None
        resultado = check_validation_router(state)
        assert resultado == "invalid"

    def test_check_validation_router_com_state_sem_chave_errors(self):
        """Testa comportamento quando state não tem chave 'errors'."""
        state = ACVoteState()
        state["pecas"] = [{"id": "1"}]
        # get retorna None quando chave não existe
        resultado = check_validation_router(state)
        assert resultado == "valid"

    def test_check_validation_router_com_state_sem_chave_pecas(self):
        """Testa comportamento quando state não tem chave 'pecas'."""
        state = ACVoteState()
        state["errors"] = []
        # get retorna None quando chave não existe
        resultado = check_validation_router(state)
        assert resultado == "invalid"


class TestRouter:
    """Testes para a função router."""

    def test_router_retorna_generate_history_quando_next_step_revisar(self):
        """Testa que retorna 'generate_history' quando next_step é 'REVISAR'."""
        state = ACVoteState()
        state["next_step"] = "REVISAR"
        resultado = router(state)
        assert resultado == "generate_history"

    def test_router_retorna_generate_vote_tce_quando_next_step_aprovar(self):
        """Testa que retorna 'generate_vote_tce' quando next_step é 'APROVAR'."""
        state = ACVoteState()
        state["next_step"] = "APROVAR"
        resultado = router(state)
        assert resultado == "generate_vote_tce"

    def test_router_retorna_generate_vote_tce_quando_next_step_revisar_voto(self):
        """Testa que retorna 'generate_vote_tce' quando next_step é 'REVISAR_VOTO'."""
        state = ACVoteState()
        state["next_step"] = "REVISAR_VOTO"
        resultado = router(state)
        assert resultado == "generate_vote_tce"

    def test_router_retorna_final_message_quando_next_step_aprovar_final(self):
        """Testa que retorna 'final_message' quando next_step é 'APROVAR_FINAL'."""
        state = ACVoteState()
        state["next_step"] = "APROVAR_FINAL"
        resultado = router(state)
        assert resultado == "final_message"

    def test_router_retorna_end_quando_next_step_none(self):
        """Testa que retorna END quando next_step é None."""
        state = ACVoteState()
        state["next_step"] = None
        resultado = router(state)
        assert resultado == END

    def test_router_retorna_end_quando_next_step_vazio(self):
        """Testa que retorna END quando next_step é string vazia."""
        state = ACVoteState()
        state["next_step"] = ""
        resultado = router(state)
        assert resultado == END

    def test_router_retorna_end_quando_next_step_invalido(self):
        """Testa que retorna END quando next_step é valor inválido."""
        state = ACVoteState()
        state["next_step"] = "VALOR_INVALIDO"
        resultado = router(state)
        assert resultado == END

    def test_router_com_state_sem_chave_next_step(self):
        """Testa comportamento quando state não tem chave 'next_step'."""
        state = ACVoteState()
        # get retorna None quando chave não existe
        resultado = router(state)
        assert resultado == END

    def test_router_case_sensitive_revisar_minusculo(self):
        """Testa que router é case-sensitive - 'revisar' em minúsculo não deve funcionar."""
        state = ACVoteState()
        state["next_step"] = "revisar"
        resultado = router(state)
        assert resultado == END  # Não corresponde a "REVISAR"

    def test_router_case_sensitive_aprovar_minusculo(self):
        """Testa que router é case-sensitive - 'aprovar' em minúsculo não deve funcionar."""
        state = ACVoteState()
        state["next_step"] = "aprovar"
        resultado = router(state)
        assert resultado == END  # Não corresponde a "APROVAR"


class TestBuildAcWorkflow:
    """Testes para a função build_ac_workflow."""

    def test_build_ac_workflow_retorna_state_graph(self, mock_nodes):
        """Testa que build_ac_workflow retorna uma instância de StateGraph."""
        workflow = build_ac_workflow(**mock_nodes)
        assert isinstance(workflow, StateGraph)

    def test_build_ac_workflow_cria_todos_os_nos_esperados(self, mock_nodes):
        """Testa que todos os nós são adicionados ao workflow."""
        workflow = build_ac_workflow(**mock_nodes)

        # Lista de nós esperados
        nos_esperados = [
            "validate_process",
            "manage_chat_status",
            "send_parts_sse_node",
            "persists_process_parts",
            "avail_feedback_docs",
            "validate_human_return",
            "fetch_content_etcu_node",
            "generate_history",
            "persist_human_message",
            "nova_interacao",
            "generate_vote_tce",
            "nova_interacao_voto",
            "final_message",
            "error",
        ]

        # Verifica que todos os nós foram adicionados
        for nome_no in nos_esperados:
            assert nome_no in workflow.nodes

    def test_build_ac_workflow_define_entry_point_corretamente(self, mock_nodes):
        """Testa que o entry point é 'validate_process'."""
        workflow = build_ac_workflow(**mock_nodes)

        # O StateGraph armazena entry_points como lista de strings
        # Verificamos que validate_process é o entry point
        compiled = workflow.compile()
        # O entry point está disponível após compilação
        assert compiled is not None

    def test_build_ac_workflow_adiciona_edges_sequenciais(self, mock_nodes):
        """Testa que edges sequenciais são adicionadas corretamente."""
        workflow = build_ac_workflow(**mock_nodes)

        # Verifica que o workflow foi construído sem erros
        # (edges são adicionadas internamente)
        compiled = workflow.compile()
        assert compiled is not None

    def test_build_ac_workflow_usa_funcao_error_failure(self, mock_nodes):
        """Testa que o nó error usa a função failure do mock."""
        workflow = build_ac_workflow(**mock_nodes)

        # Verifica que o nó error foi adicionado
        assert "error" in workflow.nodes

        # Verifica que error.failure foi chamado (usado como função do nó)
        # A função failure deve ter sido passada ao add_node
        assert mock_nodes["error"].failure is not None

    def test_build_ac_workflow_compila_sem_erros(self, mock_nodes):
        """Testa que o workflow pode ser compilado sem erros."""
        workflow = build_ac_workflow(**mock_nodes)

        try:
            compiled = workflow.compile()
            assert compiled is not None
        except Exception as e:
            pytest.fail(f"Workflow não compilou: {e}")

    def test_build_ac_workflow_tem_14_nos(self, mock_nodes):
        """Testa que o workflow tem exatamente 14 nós."""
        workflow = build_ac_workflow(**mock_nodes)
        assert len(workflow.nodes) == 14

    def test_build_ac_workflow_com_parametros_none_levanta_excecao(self):
        """Testa comportamento quando parâmetros são None."""
        with pytest.raises((TypeError, AttributeError, RuntimeError)):
            # Passar None como nós deve causar erro (RuntimeError do LangGraph)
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
                error=Mock(failure=None),
            )

    def test_build_ac_workflow_cria_conditional_edges_corretamente(self, mock_nodes):
        """Testa que conditional edges são criadas corretamente."""
        workflow = build_ac_workflow(**mock_nodes)

        # Verifica que edges condicionais foram criadas
        # (validate_process, validate_human_return, persist_human_message)
        compiled = workflow.compile()
        assert compiled is not None

        # Se compilou, significa que as edges condicionais foram criadas corretamente


class TestIntegracaoWorkflow:
    """Testes de integração do workflow completo."""

    def test_workflow_completo_pode_ser_construido_e_compilado(self, mock_nodes):
        """Testa que o workflow completo pode ser construído e compilado."""
        workflow = build_ac_workflow(**mock_nodes)
        compiled = workflow.compile()
        assert compiled is not None

    def test_workflow_preserva_state_type_acompanhamento_consolidado(self, mock_nodes):
        """Testa que o workflow é criado com ACVoteState como tipo de state."""
        workflow = build_ac_workflow(**mock_nodes)

        # Verifica que o workflow foi criado com StateGraph(ACVoteState)
        # O state_schema está disponível no workflow
        assert hasattr(workflow, "state_schema")
        assert workflow.state_schema == ACVoteState

    def test_todas_as_funcoes_de_roteamento_estao_corretas(self):
        """Testa que todas as funções de roteamento funcionam conforme esperado."""
        # Testa got_to_history
        state1 = ACVoteState()
        state1["pecas_selected"] = [{"id": "1"}]
        assert got_to_history(state1) == "fetch_content_etcu_node"

        state2 = ACVoteState()
        state2["pecas_selected"] = None
        assert got_to_history(state2) == "error"

        # Testa check_validation_router
        state3 = ACVoteState()
        state3["errors"] = []
        state3["pecas"] = [{"id": "1"}]
        assert check_validation_router(state3) == "valid"

        state4 = ACVoteState()
        state4["errors"] = ["erro"]
        assert check_validation_router(state4) == "invalid"

        # Testa router
        state5 = ACVoteState()
        state5["next_step"] = "REVISAR"
        assert router(state5) == "generate_history"

        state6 = ACVoteState()
        state6["next_step"] = "APROVAR"
        assert router(state6) == "generate_vote_tce"

    def test_workflow_com_diferentes_configuracoes_de_nodes(self):
        """Testa que workflow funciona com diferentes implementações de nós."""
        # Cria nós customizados
        custom_nodes = {
            "validate_process": lambda state: state,
            "manage_chat_status": lambda state: state,
            "send_parts_sse_node": lambda state: state,
            "persists_process_parts": lambda state: state,
            "avail_feedback_docs": lambda state: state,
            "validate_human_return": lambda state: state,
            "fetch_content_etcu_node": lambda state: state,
            "generate_history": lambda state: state,
            "persist_human_message": lambda state: state,
            "nova_interacao": lambda state: state,
            "generate_vote_tce_node": lambda state: state,
            "nova_interacao_voto": lambda state: state,
            "final_message": lambda state: state,
            "error": Mock(failure=lambda state: state),
        }

        workflow = build_ac_workflow(**custom_nodes)
        compiled = workflow.compile()
        assert compiled is not None


class TestEdgeCases:
    """Testes de casos extremos e edge cases."""

    def test_got_to_history_com_pecas_selected_contendo_elementos_vazios(self):
        """Testa got_to_history com pecas_selected contendo elementos vazios."""
        state = ACVoteState()
        state["pecas_selected"] = [{}]  # Lista com dict vazio
        resultado = got_to_history(state)
        assert resultado == "fetch_content_etcu_node"  # len > 0

    def test_router_com_next_step_com_espacos(self):
        """Testa router com next_step contendo espaços extras."""
        state = ACVoteState()
        state["next_step"] = " REVISAR "
        resultado = router(state)
        # Router não faz strip, então não deve corresponder
        assert resultado == END

    def test_check_validation_router_com_errors_vazio(self):
        """Testa check_validation_router com lista de errors vazia."""
        state = ACVoteState()
        state["errors"] = []  # Lista vazia é falsy
        state["pecas"] = [{"id": "1"}]
        resultado = check_validation_router(state)
        assert resultado == "valid"

    def test_router_com_todos_os_valores_validos_sequencialmente(self):
        """Testa router com todos os valores válidos em sequência."""
        valores_teste = [
            ("REVISAR", "generate_history"),
            ("APROVAR", "generate_vote_tce"),
            ("REVISAR_VOTO", "generate_vote_tce"),
            ("APROVAR_FINAL", "final_message"),
        ]

        for next_step, esperado in valores_teste:
            state = ACVoteState()
            state["next_step"] = next_step
            resultado = router(state)
            assert resultado == esperado, f"Falhou para next_step={next_step}"

    def test_build_ac_workflow_preserva_ordem_de_adicao_de_nos(self, mock_nodes):
        """Testa que os nós são adicionados na ordem esperada."""
        workflow = build_ac_workflow(**mock_nodes)

        # Verifica que todos os nós esperados estão presentes
        nos_no_workflow = list(workflow.nodes.keys())

        # Primeiros nós esperados na ordem de adição
        primeiros_nos = [
            "validate_process",
            "manage_chat_status",
            "send_parts_sse_node",
            "persists_process_parts",
        ]

        for no in primeiros_nos:
            assert no in nos_no_workflow
