import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain.schema import Document
from langchain_core.messages import AIMessage, SystemMessage, ToolMessage
from langgraph.graph import END

from src.core.agents.seletor_automatico.tool_manager_agent import (
    AgentState,
    ToolManagerAgent,
)
from src.domain.mensagem import Mensagem
from src.domain.nome_indice_enum import NomeIndiceEnum
from src.domain.schemas import ChatGptInput
from src.domain.tipo_busca_enum import TipoBuscaEnum
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from tests.util.mock_objects import MockObjects


@pytest.fixture
def mock_chatinput():
    chatinput = MagicMock(spec=ChatGptInput)
    chatinput.prompt_usuario = "teste pergunta"
    chatinput.parametro_modelo_llm = "gpt-4"
    chatinput.stream = True
    chatinput.top_documentos = 5
    chatinput.raciocinio = False
    chatinput.busca_web = True
    return chatinput


@pytest.fixture
def mock_sse_handler():
    handler = MagicMock(spec=EventSseStreamHandler)
    handler.send_start_step = AsyncMock()
    handler.send_event = AsyncMock()
    handler.send_stop_stream = AsyncMock()
    return handler


@pytest.fixture
def mock_llm():
    llm = MagicMock()
    llm.bind_tools = MagicMock(return_value=llm)
    return llm


@pytest.fixture
def mock_mensagem():
    mensagem = MagicMock(spec=Mensagem)
    mensagem.arquivos_busca = None
    mensagem.trechos = []
    mensagem.parametro_quantidade_trechos_relevantes_busca = None
    mensagem.parametro_tipo_busca = None
    mensagem.parametro_nome_indice_busca = None
    mensagem.data_atualizacao_base_conhecimento = None
    return mensagem


@pytest.fixture
def tool_manager_instance(mock_llm, mock_chatinput, mock_sse_handler, mock_mensagem):
    token = MockObjects.mock_token
    prompt = "test prompt"
    historico = []

    agent = ToolManagerAgent(
        llm_builder=MagicMock(return_value=mock_llm),
        chatinput=mock_chatinput,
        sse_handler=mock_sse_handler,
        mensagem_sistema=mock_mensagem,
        mensagem_ia=mock_mensagem,
        prompt=prompt,
        token=token,
        historico=historico,
    )
    return agent


@pytest.mark.asyncio
async def test_tool_manager_initialization(
    mock_llm, mock_chatinput, mock_sse_handler, mock_mensagem
):
    """Testa se o gerenciador de ferramentas é inicializado corretamente."""
    token = MockObjects.mock_token
    prompt = "test prompt"
    historico = []

    agent = ToolManagerAgent(
        llm_builder=MagicMock(return_value=mock_llm),
        chatinput=mock_chatinput,
        sse_handler=mock_sse_handler,
        mensagem_sistema=mock_mensagem,
        mensagem_ia=mock_mensagem,
        prompt=prompt,
        token=token,
        historico=historico,
    )

    assert agent.llm == None
    assert agent.llm_tool_call == None
    assert agent.prompt == prompt
    assert agent.chatinput == mock_chatinput
    assert agent.token == token
    assert agent.historico == []


@pytest.mark.asyncio
async def test_carrega_ferramentas_locais(tool_manager_instance):
    """Testa se as ferramentas locais são carregadas corretamente."""
    tools = await tool_manager_instance._carrega_ferramentas_locais()

    assert len(tools) == 2
    assert tools[0].name == "sumarizacao"
    assert tools[1].name == "conhecimento_geral"


@pytest.mark.asyncio
async def test_invoca_modelo_primeira_chamada(tool_manager_instance):
    """Testa invocação do modelo na primeira chamada do agente."""
    estado = AgentState(
        messages=[SystemMessage(content="system"), AIMessage(content="user msg")],
        sources=None,
        tool_called=False,
        tool_called_name=None,
        reasoning_for_tool=None,
    )

    mock_response = AIMessage(content="resposta")

    with patch.object(
        tool_manager_instance,
        "call_model",
        new=AsyncMock(
            return_value=(
                "full response",
                "reasoning content",
                [],
                mock_response,
            )
        ),
    ):
        result = await tool_manager_instance._invoca_modelo(estado)

        assert "reasoning_for_tool" in result
        assert result["reasoning_for_tool"] == "reasoning content"
        assert len(result["messages"]) == len(estado["messages"]) + 1


@pytest.mark.asyncio
async def test_invoca_modelo_apos_tool_call(tool_manager_instance):
    """Testa invocação do modelo após execução de uma ferramenta."""
    estado = AgentState(
        messages=[
            SystemMessage(content="system"),
            AIMessage(content="user msg"),
            ToolMessage(content='{"structuredContent": []}', tool_call_id="123"),
        ],
        sources=None,
        tool_called=True,
        tool_called_name="test_tool",
        reasoning_for_tool=None,
    )

    mock_full_response = "resposta final"

    with (
        patch.object(
            tool_manager_instance,
            "call_model",
            new=AsyncMock(
                return_value=(
                    mock_full_response,
                    "reasoning",
                    [],
                    None,
                )
            ),
        ),
        patch.object(tool_manager_instance, "define_tool_or_answer", new=AsyncMock()),
    ):
        result = await tool_manager_instance._invoca_modelo(estado)

        assert len(result["messages"]) == len(estado["messages"]) + 1
        assert isinstance(result["messages"][-1], AIMessage)


@pytest.mark.asyncio
async def test_should_continue_sem_mensagens(tool_manager_instance):
    """Testa se o fluxo finaliza quando não há mensagens no estado."""
    estado = AgentState(
        messages=[],
        sources=None,
        tool_called=False,
        tool_called_name=None,
        reasoning_for_tool=None,
    )

    result = await tool_manager_instance._ToolManagerAgent__should_continue(estado)

    assert result == END


@pytest.mark.asyncio
async def test_should_continue_com_tool_calls(tool_manager_instance):
    """Testa se o agente continua para o nó 'tools' quando há chamadas de ferramenta."""
    mock_message = AIMessage(content="test")
    mock_message.tool_calls = [{"name": "test_tool"}]

    estado = AgentState(
        messages=[mock_message],
        sources=None,
        tool_called=False,
        tool_called_name=None,
        reasoning_for_tool=None,
    )

    with patch.object(
        tool_manager_instance,
        "_ToolManagerAgent__instancia_modelos",
        new=AsyncMock(),
    ):
        result = await tool_manager_instance._ToolManagerAgent__should_continue(estado)

    assert result == "tools"


@pytest.mark.asyncio
async def test_should_continue_com_structured_content(tool_manager_instance):
    """Testa se o fluxo continua para formatação de fontes com conteúdo estruturado."""
    content_dict = {
        "structuredContent": [{"page_content": "test content", "metadata": {}}]
    }
    tool_message = ToolMessage(content=json.dumps(content_dict), tool_call_id="123")

    estado = AgentState(
        messages=[tool_message],
        sources=None,
        tool_called=False,
        tool_called_name=None,
        reasoning_for_tool=None,
    )

    result = await tool_manager_instance._ToolManagerAgent__should_continue(estado)

    assert result == "format_sources"


@pytest.mark.asyncio
async def test_should_continue_com_content_string(tool_manager_instance):
    """Testa se o fluxo finaliza com conteúdo de string simples."""
    tool_message = ToolMessage(content="simple string content", tool_call_id="123")

    estado = AgentState(
        messages=[tool_message],
        sources=None,
        tool_called=False,
        tool_called_name=None,
        reasoning_for_tool=None,
    )

    result = await tool_manager_instance._ToolManagerAgent__should_continue(estado)

    assert result == END
    assert tool_manager_instance.mensagem_ia.arquivos_busca == "Conhecimento Geral"


@pytest.mark.asyncio
async def test_transform_sources_in_trechos(tool_manager_instance):
    """Testa transformação de documentos em trechos estruturados."""
    sources = [
        Document(
            page_content="conteudo 1",
            metadata={
                "tamanho_trecho": 100,
                "search_score": 0.95,
                "source": "doc1",
                "link_sistema": "http://link1",
                "arquivo_busca": "arquivo_teste.pdf",
                "tipo_busca": TipoBuscaEnum.SEMANTIC.value,
                "nome_indice": NomeIndiceEnum.NORMATIVOS.value,
                "top_k": 5,
                "data_atualizacao": "2024-01-01",
            },
        ),
        Document(
            page_content="conteudo 2",
            metadata={
                "tamanho_trecho": 150,
                "search_score": 0.90,
                "source": "doc2",
                "link_sistema": "http://link2",
                "arquivo_busca": "arquivo_teste.pdf",
                "tipo_busca": TipoBuscaEnum.SEMANTIC.value,
                "nome_indice": NomeIndiceEnum.NORMATIVOS.value,
                "top_k": 5,
                "data_atualizacao": "2024-01-01",
            },
        ),
    ]

    trechos = tool_manager_instance._ToolManagerAgent__transform_sources_in_trechos(
        sources
    )

    assert len(trechos) == 2
    assert trechos[0].conteudo == "conteudo 1"
    assert trechos[0].parametro_tamanho_trecho == 100
    assert trechos[0].search_score == 0.95
    assert trechos[1].conteudo == "conteudo 2"
    assert tool_manager_instance.mensagem_sistema.arquivos_busca == "arquivo_teste.pdf"
    assert (
        tool_manager_instance.mensagem_sistema.parametro_tipo_busca
        == TipoBuscaEnum.SEMANTIC
    )
    assert (
        tool_manager_instance.mensagem_sistema.parametro_nome_indice_busca
        == NomeIndiceEnum.NORMATIVOS
    )
    assert (
        tool_manager_instance.mensagem_sistema.parametro_quantidade_trechos_relevantes_busca
        == 5
    )


@pytest.mark.asyncio
async def test_extract_sources_sem_sources(tool_manager_instance):
    """Testa extração de fontes quando não existem fontes no conteúdo."""
    content_dict = {"other_field": "value"}

    tool_message = ToolMessage(
        content=json.dumps(content_dict), tool_call_id="123", name="test_tool"
    )

    content, sources, tool_name = (
        tool_manager_instance._ToolManagerAgent__extract_sources(tool_message)
    )

    assert tool_name == "test_tool"
    assert sources is None


@pytest.mark.asyncio
async def test_format_sources_revela_bug_codigo_original(tool_manager_instance):
    """Testa que formação de fontes identifica erro de variável não vinculada no código original."""
    sys_msg = SystemMessage(content="Contexto Responda APENAS com os fatos extra")
    ai_msg = AIMessage(content="resposta")

    estado = AgentState(
        messages=[sys_msg, ai_msg],
        sources=None,
        tool_called=False,
        tool_called_name=None,
        reasoning_for_tool=None,
    )

    with pytest.raises(UnboundLocalError):
        await tool_manager_instance._ToolManagerAgent__format_sources(estado)


@pytest.mark.asyncio
async def test_remove_last_two_messages_com_tool_message(tool_manager_instance):
    """Testa remoção das duas últimas mensagens quando há mensagem de ferramenta."""
    messages = [
        SystemMessage(content="system"),
        AIMessage(content="pergunta"),
        AIMessage(content="call tool"),
        ToolMessage(content="tool response", tool_call_id="123"),
    ]

    result = await tool_manager_instance._ToolManagerAgent__remove_last_two_messages(
        messages
    )

    assert len(result) == 2
    assert result[-1].content == "pergunta"


@pytest.mark.asyncio
async def test_remove_last_two_messages_sem_tool_message(tool_manager_instance):
    """Testa remoção das duas últimas mensagens quando não há mensagem de ferramenta."""
    messages = [SystemMessage(content="system"), AIMessage(content="pergunta")]

    result = await tool_manager_instance._ToolManagerAgent__remove_last_two_messages(
        messages
    )

    assert len(result) == 2
    assert result == messages


@pytest.mark.asyncio
async def test_monta_agente(tool_manager_instance):
    """Testa montagem completa do agente com ferramentas."""
    from langchain_core.tools import tool

    @tool
    def mock_tool_1():
        """Mock tool 1"""
        return "result1"

    @tool
    def mock_tool_2():
        """Mock tool 2"""
        return "result2"

    mock_tools = [mock_tool_1, mock_tool_2]

    with patch.object(
        tool_manager_instance,
        "_carrega_ferramentas",
        new=AsyncMock(return_value=mock_tools),
    ):
        app = await tool_manager_instance.monta_agente()

        assert app is not None
        tool_manager_instance.llm_tool_call.bind_tools.assert_called_once_with(
            mock_tools
        )


@pytest.mark.asyncio
async def test_agent_state_defaults():
    """Testa se o estado do agente é inicializado com valores padrão corretos."""
    state = AgentState(
        messages=[],
        sources=None,
        tool_called=False,
        tool_called_name=None,
        reasoning_for_tool=None,
    )

    assert state["tool_called"] is False
    assert state["tool_called_name"] is None
    assert state["reasoning_for_tool"] is None


@pytest.mark.asyncio
async def test_transform_sources_with_none_metadata(tool_manager_instance):
    """Testa transformação de fontes quando metadados estão vazios."""
    sources = [Document(page_content="conteudo", metadata={})]

    trechos = tool_manager_instance._ToolManagerAgent__transform_sources_in_trechos(
        sources
    )

    assert len(trechos) == 1
    assert trechos[0].conteudo == "conteudo"
    assert trechos[0].parametro_tamanho_trecho is None
    assert trechos[0].search_score is None


@pytest.mark.asyncio
async def test_invoca_modelo_envia_start_step(tool_manager_instance):
    """Testa se invocação do modelo envia sinalizador de início de etapa."""
    estado = AgentState(
        messages=[AIMessage(content="test")],
        sources=None,
        tool_called=False,
        tool_called_name=None,
        reasoning_for_tool=None,
    )

    mock_response = AIMessage(content="resposta")

    with patch.object(
        tool_manager_instance,
        "call_model",
        new=AsyncMock(
            return_value=(
                "full response",
                "reasoning",
                [],
                mock_response,
            )
        ),
    ):
        await tool_manager_instance._invoca_modelo(estado)

        tool_manager_instance.sse_handler.send_start_step.assert_called_once()


@pytest.mark.asyncio
async def test_should_continue_com_tool_message_invalid_json(tool_manager_instance):
    """Testa se fluxo finaliza quando a mensagem de ferramenta contém JSON inválido."""
    tool_message = ToolMessage(content="invalid json content {{{", tool_call_id="123")

    estado = AgentState(
        messages=[tool_message],
        sources=None,
        tool_called=False,
        tool_called_name=None,
        reasoning_for_tool=None,
    )

    result = await tool_manager_instance._ToolManagerAgent__should_continue(estado)

    assert result == END


@pytest.mark.asyncio
async def test_extract_sources_com_content_vazio(tool_manager_instance):
    """Testa extração de fontes quando conteúdo estruturado está vazio."""
    content_dict = {"structuredContent": []}

    tool_message = ToolMessage(
        content=json.dumps(content_dict), tool_call_id="123", name="test_tool"
    )

    content, sources, tool_name = (
        tool_manager_instance._ToolManagerAgent__extract_sources(tool_message)
    )

    assert tool_name == "test_tool"
    assert sources is None


@pytest.mark.asyncio
async def test_format_sources_retorna_estado_inalterado(tool_manager_instance):
    """Testa se formatação de fontes retorna estado inalterado quando apropriado."""
    sys_msg = SystemMessage(content="Contexto")
    ai_msg = AIMessage(content="resposta")

    tool_manager_instance.mensagem_sistema.arquivos_busca = "arquivo_existente.pdf"

    estado = AgentState(
        messages=[sys_msg, ai_msg],
        sources=None,
        tool_called=False,
        tool_called_name=None,
        reasoning_for_tool=None,
    )

    result = await tool_manager_instance._ToolManagerAgent__format_sources(estado)

    assert result == estado


@pytest.mark.asyncio
async def test_invoca_modelo_com_system_message_e_human_message(tool_manager_instance):
    """Testa invocação do modelo com mensagens de sistema e humano."""
    from langchain_core.messages import HumanMessage

    estado = AgentState(
        messages=[SystemMessage(content="system"), HumanMessage(content="user")],
        sources=None,
        tool_called=False,
        tool_called_name=None,
        reasoning_for_tool=None,
    )

    mock_response = AIMessage(content="resposta")

    with patch.object(
        tool_manager_instance,
        "call_model",
        new=AsyncMock(
            return_value=(
                "full response",
                "reasoning",
                [],
                mock_response,
            )
        ),
    ):
        result = await tool_manager_instance._invoca_modelo(estado)

        assert len(result["messages"]) == 3
        assert result["reasoning_for_tool"] == "reasoning"


@pytest.mark.asyncio
async def test_remove_last_two_messages_lista_pequena(tool_manager_instance):
    """Testa remoção das duas últimas mensagens com lista pequena de mensagens."""
    messages = [SystemMessage(content="only one")]

    result = await tool_manager_instance._ToolManagerAgent__remove_last_two_messages(
        messages
    )

    assert result == messages
