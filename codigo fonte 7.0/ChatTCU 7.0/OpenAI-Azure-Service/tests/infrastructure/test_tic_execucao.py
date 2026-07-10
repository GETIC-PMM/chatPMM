from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.agents.tic.tic_execucao import Tic, acionar_agente_tic
from src.core.agents.tic.tic_state import TicState
from src.domain.schemas import ChatGptInput
from src.exceptions.tic_exception import TicException
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.roles import DESENVOLVEDOR
from src.infrastructure.security_tokens import DecodedToken


@pytest.fixture
def mock_chat_input():
    return ChatGptInput(
        parametro_modelo_llm="GPT-4o",
        prompt_usuario="prompt teste",
    )


@pytest.fixture
def mock_token():
    mock = MagicMock(spec=DecodedToken)
    mock.login = "usuario_teste"
    mock.nome = "Usuário Teste"
    mock.email = "usuario@teste.com"
    mock.papel = "USUARIO"
    mock.exp = 1714499700
    mock.siga_roles = ([DESENVOLVEDOR],)
    mock.siga_culs = ("value1",)
    mock.siga_nuls = ("value2",)
    mock.siga_clot = ("value3",)
    mock.siga_slot = ("value4",)
    mock.siga_lot = ("value5",)
    mock.siga_luls = ("value6",)
    return mock


@pytest.fixture
def mock_sse_handler():
    return AsyncMock(spec=EventSseStreamHandler)


@pytest.fixture
@patch("src.core.llm.model_factory.get_bearer_token_provider")
@patch("src.core.llm.model_factory.DefaultAzureCredential", autospec=True)
def mock_tic_instance(
    _, mock_token_provider, mock_chat_input, mock_token, mock_sse_handler
):
    mock_token_provider.return_value = lambda: "fake-token"
    return Tic(
        chat_input=mock_chat_input,
        token=mock_token,
        app_origem="app_origem_teste",
        client_app_header="client_app_teste",
        sse_handler=mock_sse_handler,
        files=None,
        max_concurrent_pecas=2,
        max_concurrent_pdfs=2,
    )


@pytest.fixture
def mock_llm_handler_tic():
    return MagicMock()


@pytest.fixture
def mock_analise():
    analise = MagicMock()
    analise.num_processo = "12345"
    analise.modelo = "GPT-4o"
    return analise


@pytest.mark.asyncio
@patch("src.core.agents.tic.tic_execucao.acionar_agente_tic")
@patch("src.core.llm.model_factory.get_bearer_token_provider")
@patch("src.core.llm.model_factory.DefaultAzureCredential", autospec=True)
async def test_realizar_analise_success(
    _, mock_token_provider, mock_acionar_agente_tic, mock_tic_instance
):
    mock_token_provider.return_value = lambda: "fake-token"

    mock_acionar_agente_tic.return_value = None

    await mock_tic_instance.executar_prompt()

    mock_acionar_agente_tic.assert_called_once()
    args, kwargs = mock_acionar_agente_tic.call_args

    assert args[0] == mock_tic_instance.token
    assert args[1] == mock_tic_instance.app_origem
    assert args[2] == mock_tic_instance.client_app_header

    assert args[3] == mock_tic_instance.llm_handler_tic
    assert args[4] == mock_tic_instance.sse_handler
    assert args[5].num_processo == mock_tic_instance.chat_input.prompt_usuario
    assert args[5].modelo == mock_tic_instance.chat_input.parametro_modelo_llm


@pytest.mark.asyncio
@patch(
    "src.core.agents.tic.tic_execucao.acionar_agente_tic",
    side_effect=Exception("Erro ao executar análise"),
)
@patch("src.core.llm.model_factory.get_bearer_token_provider")
@patch("src.core.llm.model_factory.DefaultAzureCredential", autospec=True)
async def test_realizar_analise_exception(
    _, mock_token_provider, mock_acionar_agente_tic, mock_tic_instance
):
    mock_token_provider.return_value = lambda: "fake-token"

    with pytest.raises(Exception, match="Erro ao executar análise"):
        await mock_tic_instance.executar_prompt()

    mock_acionar_agente_tic.assert_called_once()


@pytest.mark.asyncio
@patch("src.core.agents.tic.tic_execucao.StaticVoteNodes")
@patch("src.core.agents.tic.tic_execucao.BuscarPecasProcesso")
@patch("src.core.agents.tic.tic_execucao.ChecagemDocumentosFiscais")
@patch("src.core.agents.tic.tic_execucao.VerificacaoPreenchimentoPlanilhaCustos")
@patch("src.core.agents.tic.tic_execucao.AnalisePrestacaoContasTIC")
@patch("src.core.agents.tic.tic_execucao.workflows.build_workflow_tic")
async def test_acionar_agente_tic_success(
    mock_build_workflow,
    mock_analise_tic,
    mock_verificacao_planilha,
    mock_checagem_doc,
    mock_buscar_pecas,
    mock_nodes,
    mock_token,
    mock_sse_handler,
    mock_llm_handler_tic,
    mock_analise,
):
    mock_app = AsyncMock()
    mock_build_workflow.return_value.compile.return_value = mock_app
    mock_initial_state = TicState.create_initial_state_tic(
        mock_token, "app_teste", "header_teste"
    )
    mock_initial_state["num_processo"] = mock_analise.num_processo
    mock_initial_state["analise"] = mock_analise

    await acionar_agente_tic(
        mock_token,
        "app_teste",
        "header_teste",
        mock_llm_handler_tic,
        mock_sse_handler,
        mock_analise,
        2,
        2,
    )

    mock_nodes.assert_called_once()
    # Verificar que BuscarPecasProcesso foi chamado com pecas_processadas (qualquer lista)
    assert mock_buscar_pecas.call_args[0][0] == mock_sse_handler
    assert mock_buscar_pecas.call_args[0][1] == mock_llm_handler_tic
    assert mock_buscar_pecas.call_args[0][2] == mock_analise.num_processo
    assert isinstance(mock_buscar_pecas.call_args[0][3], list)  # pecas_processadas
    assert mock_buscar_pecas.call_args[0][4] == 2  # max_concurrent_pecas
    assert mock_buscar_pecas.call_args[0][5] == 2  # max_concurrent_pdfs

    # Verificar que ChecagemDocumentosFiscais foi chamado com sse_handler e pecas_processadas
    assert mock_checagem_doc.call_args[0][0] == mock_sse_handler
    assert isinstance(mock_checagem_doc.call_args[0][1], list)  # pecas_processadas

    # Verificar que VerificacaoPreenchimentoPlanilhaCustos foi chamado com sse_handler e pecas_processadas
    assert mock_verificacao_planilha.call_args[0][0] == mock_sse_handler
    assert isinstance(
        mock_verificacao_planilha.call_args[0][1], list
    )  # pecas_processadas

    mock_analise_tic.assert_called_once_with(
        mock_sse_handler, mock_llm_handler_tic, mock_analise
    )
    mock_build_workflow.assert_called_once()
    mock_app.ainvoke.assert_awaited_once_with(mock_initial_state)


@pytest.mark.asyncio
@patch("src.core.agents.tic.tic_execucao.StaticVoteNodes")
@patch("src.core.agents.tic.tic_execucao.BuscarPecasProcesso")
@patch("src.core.agents.tic.tic_execucao.ChecagemDocumentosFiscais")
@patch("src.core.agents.tic.tic_execucao.VerificacaoPreenchimentoPlanilhaCustos")
@patch("src.core.agents.tic.tic_execucao.AnalisePrestacaoContasTIC")
@patch("src.core.agents.tic.tic_execucao.workflows.build_workflow_tic")
async def test_acionar_agente_tic_exception(
    mock_build_workflow,
    mock_analise_tic,
    mock_verificacao_planilha,
    mock_checagem_doc,
    mock_buscar_pecas,
    mock_nodes,
    mock_token,
    mock_sse_handler,
    mock_llm_handler_tic,
    mock_analise,
):
    mock_app = AsyncMock()
    mock_build_workflow.return_value.compile.return_value = mock_app
    mock_app.ainvoke.side_effect = TicException("Erro simulado")

    with pytest.raises(TicException, match="Erro simulado"):
        await acionar_agente_tic(
            mock_token,
            "app_teste",
            "header_teste",
            mock_llm_handler_tic,
            mock_sse_handler,
            mock_analise,
            2,
            2,
        )

    mock_nodes.assert_called_once()
    # Verificar que BuscarPecasProcesso foi chamado com pecas_processadas (qualquer lista)
    assert mock_buscar_pecas.call_args[0][0] == mock_sse_handler
    assert mock_buscar_pecas.call_args[0][1] == mock_llm_handler_tic
    assert mock_buscar_pecas.call_args[0][2] == mock_analise.num_processo
    assert isinstance(mock_buscar_pecas.call_args[0][3], list)  # pecas_processadas
    assert mock_buscar_pecas.call_args[0][4] == 2  # max_concurrent_pecas
    assert mock_buscar_pecas.call_args[0][5] == 2  # max_concurrent_pdfs

    # Verificar que ChecagemDocumentosFiscais foi chamado com sse_handler e pecas_processadas
    assert mock_checagem_doc.call_args[0][0] == mock_sse_handler
    assert isinstance(mock_checagem_doc.call_args[0][1], list)  # pecas_processadas

    # Verificar que VerificacaoPreenchimentoPlanilhaCustos foi chamado com sse_handler e pecas_processadas
    assert mock_verificacao_planilha.call_args[0][0] == mock_sse_handler
    assert isinstance(
        mock_verificacao_planilha.call_args[0][1], list
    )  # pecas_processadas

    mock_analise_tic.assert_called_once_with(
        mock_sse_handler, mock_llm_handler_tic, mock_analise
    )
    mock_build_workflow.assert_called_once()
    mock_app.ainvoke.assert_awaited_once()
