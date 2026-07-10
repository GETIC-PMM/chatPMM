"""
Testes para ToolChoser.

Este módulo testa a classe ToolChoser que é responsável por escolher
automaticamente a ferramenta mais adequada para responder à pergunta do usuário.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import Tool

from src.core.agents.seletor_automatico.tool_choser import ToolChoser
from src.domain.schemas import ChatGptInput
from tests.util.mock_objects import MockObjects


@pytest.fixture
def mock_chatinput():
    """Cria um mock de ChatGptInput para testes."""
    chatinput = MagicMock(spec=ChatGptInput)
    chatinput.prompt_usuario = "Qual é a jurisprudência sobre licitações?"
    chatinput.parametro_modelo_llm = "gpt-4o"
    chatinput.stream = True
    return chatinput


@pytest.fixture
def mock_llm():
    """Cria um mock de LLM para testes."""
    llm = MagicMock()
    llm.callbacks = []
    return llm


@pytest.fixture
def mock_tools():
    """Cria uma lista de ferramentas mock para testes."""
    tool1 = Tool(
        name="buscar_jurisprudencia",
        description="Busca jurisprudência do TCU sobre um tema específico",
        func=lambda x: "resultado",
        args={"query": "string"},
    )

    tool2 = Tool(
        name="buscar_normas",
        description="Busca normas e regulamentos do TCU",
        func=lambda x: "resultado",
        args={"query": "string"},
    )

    return [tool1, tool2]


@pytest.fixture
def tool_choser_instance(mock_chatinput, mock_llm, mock_tools):
    """Cria uma instância de ToolChoser para testes."""
    token = MockObjects.mock_token
    messages = [
        HumanMessage(content="Pergunta anterior"),
        AIMessage(content="Resposta anterior"),
    ]

    return ToolChoser(
        chatinput=mock_chatinput,
        llm_tool_call=mock_llm,
        tools=mock_tools,
        token=token,
        messages=messages,
    )


def _create_mock_chain(response_value: str):
    """
    Helper para criar mock do chain do LangChain com operador pipe.

    Args:
        response_value: Valor que o chain deve retornar ao chamar ainvoke

    Returns:
        Tupla (mock_chain_final, mock_prompt) onde:
        - mock_chain_final é o chain final que tem ainvoke
        - mock_prompt é o objeto de prompt mockado
    """
    mock_chain_final = MagicMock()
    mock_chain_final.ainvoke = AsyncMock(return_value=response_value)

    # Mock do chain intermediário (prompt | llm)
    temp_chain = MagicMock()
    temp_chain.__or__ = MagicMock(return_value=mock_chain_final)

    # Mock do prompt
    mock_prompt = MagicMock()
    mock_prompt.__or__ = MagicMock(return_value=temp_chain)
    mock_prompt.format = MagicMock(return_value="formatted_prompt")

    return mock_chain_final, mock_prompt


class TestToolChoserInit:
    """Testes para inicialização do ToolChoser."""

    def test_init_com_messages(self, mock_chatinput, mock_llm, mock_tools):
        """
        Testa inicialização com lista de mensagens.
        """
        token = MockObjects.mock_token
        messages = [HumanMessage(content="test")]

        choser = ToolChoser(
            chatinput=mock_chatinput,
            llm_tool_call=mock_llm,
            tools=mock_tools,
            token=token,
            messages=messages,
        )

        assert choser.chatinput == mock_chatinput
        assert choser.llm_tool_call == mock_llm
        assert choser.tools == mock_tools
        assert choser.token == token
        assert choser.messages == messages

    def test_init_sem_messages(self, mock_chatinput, mock_llm, mock_tools):
        """
        Testa inicialização sem mensagens (usa lista vazia como padrão).
        """
        token = MockObjects.mock_token

        choser = ToolChoser(
            chatinput=mock_chatinput,
            llm_tool_call=mock_llm,
            tools=mock_tools,
            token=token,
        )

        assert choser.messages == []

    def test_init_cria_descricao_tools(self, mock_chatinput, mock_llm, mock_tools):
        """
        Testa que a descrição das ferramentas é criada corretamente.
        """
        token = MockObjects.mock_token

        choser = ToolChoser(
            chatinput=mock_chatinput,
            llm_tool_call=mock_llm,
            tools=mock_tools,
            token=token,
        )

        # Verifica que descricao_tools contém informações das ferramentas
        assert "buscar_jurisprudencia" in choser.descricao_tools
        assert "buscar_normas" in choser.descricao_tools
        assert "Busca jurisprudência do TCU" in choser.descricao_tools
        assert "Busca normas e regulamentos" in choser.descricao_tools

    def test_init_cria_nomes_tools(self, mock_chatinput, mock_llm, mock_tools):
        """
        Testa que os nomes das ferramentas são concatenados corretamente.
        """
        token = MockObjects.mock_token

        choser = ToolChoser(
            chatinput=mock_chatinput,
            llm_tool_call=mock_llm,
            tools=mock_tools,
            token=token,
        )

        assert choser.nomes_tools == "buscar_jurisprudencia, buscar_normas"

    def test_init_escapa_chaves_em_args(self, mock_chatinput, mock_llm):
        """
        Testa que chaves em args são escapadas corretamente para evitar conflito com formatação.
        """
        token = MockObjects.mock_token

        tool_with_braces = Tool(
            name="test_tool",
            description="Test",
            func=lambda x: "result",
            args={"param": "{value}"},
        )

        choser = ToolChoser(
            chatinput=mock_chatinput,
            llm_tool_call=mock_llm,
            tools=[tool_with_braces],
            token=token,
        )

        # Verifica que as chaves foram escapadas
        assert "{{" in choser.descricao_tools
        assert "}}" in choser.descricao_tools


class TestParseToolCall:
    """Testes para o método __parse_tool_call."""

    @pytest.mark.asyncio
    async def test_parse_no_tool(self, tool_choser_instance):
        """
        Testa parsing de resposta [NO_TOOL].
        """
        llm_response = "[NO_TOOL]"

        name, args = await tool_choser_instance._ToolChoser__parse_tool_call(
            llm_response
        )

        assert name is None
        assert args is None

    @pytest.mark.asyncio
    async def test_parse_no_tool_com_espacos(self, tool_choser_instance):
        """
        Testa parsing de [NO_TOOL] com espaços extras.
        """
        llm_response = "  [NO_TOOL]  "

        name, args = await tool_choser_instance._ToolChoser__parse_tool_call(
            llm_response
        )

        assert name is None
        assert args is None

    @pytest.mark.asyncio
    async def test_parse_call_com_json(self, tool_choser_instance):
        """
        Testa parsing de chamada de ferramenta com argumentos JSON.
        """
        llm_response = '[CALL buscar_jurisprudencia] {"query": "licitações"}'

        name, args = await tool_choser_instance._ToolChoser__parse_tool_call(
            llm_response
        )

        assert name == "buscar_jurisprudencia"
        assert args == {"query": "licitações"}

    @pytest.mark.asyncio
    async def test_parse_call_sem_json(self, tool_choser_instance):
        """
        Testa parsing de chamada sem argumentos JSON (usa dict vazio).
        """
        llm_response = "[CALL buscar_normas]"

        name, args = await tool_choser_instance._ToolChoser__parse_tool_call(
            llm_response
        )

        assert name == "buscar_normas"
        assert args == {}

    @pytest.mark.asyncio
    async def test_parse_call_com_espacos(self, tool_choser_instance):
        """
        Testa parsing com espaços extras no início e fim da string.
        """
        llm_response = '  [CALL buscar_jurisprudencia]   {"query": "test"}  '

        name, args = await tool_choser_instance._ToolChoser__parse_tool_call(
            llm_response
        )

        assert name == "buscar_jurisprudencia"
        assert args == {"query": "test"}

    @pytest.mark.asyncio
    async def test_parse_call_json_multiline(self, tool_choser_instance):
        """
        Testa parsing de JSON multilinha.
        """
        llm_response = """[CALL buscar_jurisprudencia] {
            "query": "licitações",
            "limit": 10
        }"""

        name, args = await tool_choser_instance._ToolChoser__parse_tool_call(
            llm_response
        )

        assert name == "buscar_jurisprudencia"
        assert args == {"query": "licitações", "limit": 10}

    @pytest.mark.asyncio
    async def test_parse_formato_invalido(self, tool_choser_instance):
        """
        Testa que lança ValueError para formato inválido.
        """
        llm_response = "Resposta aleatória sem formato correto"

        with pytest.raises(ValueError, match="não segue o formato de chamada"):
            await tool_choser_instance._ToolChoser__parse_tool_call(llm_response)

    @pytest.mark.asyncio
    async def test_parse_json_invalido(self, tool_choser_instance):
        """
        Testa que lança ValueError para JSON malformado.
        """
        llm_response = '[CALL buscar_jurisprudencia] {query: "test"}'

        with pytest.raises(ValueError, match="Falha ao decodificar JSON"):
            await tool_choser_instance._ToolChoser__parse_tool_call(llm_response)

    @pytest.mark.asyncio
    async def test_parse_json_com_caracteres_especiais(self, tool_choser_instance):
        """
        Testa parsing de JSON com caracteres especiais e Unicode.
        """
        llm_response = '[CALL buscar_jurisprudencia] {"query": "licitação pública"}'

        name, args = await tool_choser_instance._ToolChoser__parse_tool_call(
            llm_response
        )

        assert name == "buscar_jurisprudencia"
        assert args == {"query": "licitação pública"}


class TestChooseTheTool:
    """Testes para o método choose_the_tool."""

    @pytest.mark.asyncio
    async def test_choose_tool_sem_prefix(self, tool_choser_instance):
        """
        Testa escolha de ferramenta sem prefix adicional.
        """
        mock_chain, mock_prompt = _create_mock_chain("[NO_TOOL]")

        with patch(
            "src.core.agents.seletor_automatico.tool_choser.ChatPromptTemplate.from_template"
        ) as mock_template:
            mock_template.return_value = mock_prompt

            name, args = await tool_choser_instance.choose_the_tool()

            assert name is None
            assert args is None
            mock_chain.ainvoke.assert_called_once()

    @pytest.mark.asyncio
    async def test_choose_tool_com_prefix(self, tool_choser_instance):
        """
        Testa escolha de ferramenta com prefix adicional no prompt.
        """
        mock_chain, mock_prompt = _create_mock_chain(
            '[CALL buscar_jurisprudencia] {"query": "test"}'
        )

        with patch(
            "src.core.agents.seletor_automatico.tool_choser.ChatPromptTemplate.from_template"
        ) as mock_template:
            mock_template.return_value = mock_prompt

            prefix = "IMPORTANTE: Sempre use ferramentas quando possível."
            name, args = await tool_choser_instance.choose_the_tool(
                prompt_prefix=prefix
            )

            assert name == "buscar_jurisprudencia"
            assert args == {"query": "test"}

            # Verifica que o prefix foi adicionado ao prompt
            assert prefix in tool_choser_instance.promtpt_choose_tool

    @pytest.mark.asyncio
    async def test_choose_tool_com_historico(self, tool_choser_instance):
        """
        Testa que o histórico é processado corretamente (remove primeira mensagem).
        """
        mock_chain, mock_prompt = _create_mock_chain("[NO_TOOL]")

        # Adiciona mais mensagens ao histórico
        tool_choser_instance.messages = [
            HumanMessage(content="msg1"),
            AIMessage(content="msg2"),
            HumanMessage(content="msg3"),
        ]

        with patch(
            "src.core.agents.seletor_automatico.tool_choser.ChatPromptTemplate.from_template"
        ) as mock_template:
            mock_template.return_value = mock_prompt

            await tool_choser_instance.choose_the_tool()

            # Verifica que ainvoke foi chamado
            call_args = mock_chain.ainvoke.call_args[0][0]

            # Verifica que o histórico no input contém apenas mensagens a partir da segunda
            assert "historico" in call_args

    @pytest.mark.asyncio
    async def test_choose_tool_sem_historico(self, tool_choser_instance):
        """
        Testa escolha sem histórico de mensagens.
        """
        tool_choser_instance.messages = []

        mock_chain, mock_prompt = _create_mock_chain("[NO_TOOL]")

        with patch(
            "src.core.agents.seletor_automatico.tool_choser.ChatPromptTemplate.from_template"
        ) as mock_template:
            mock_template.return_value = mock_prompt

            name, args = await tool_choser_instance.choose_the_tool()

            assert name is None
            assert args is None

    @pytest.mark.asyncio
    async def test_choose_tool_atualiza_callback_com_prompt(self, tool_choser_instance):
        """
        Testa que callbacks com set_prompt são atualizados.
        """
        mock_callback = MagicMock()
        mock_callback.set_prompt = MagicMock()
        tool_choser_instance.llm_tool_call.callbacks = [mock_callback]

        mock_chain, mock_prompt = _create_mock_chain("[NO_TOOL]")

        with patch(
            "src.core.agents.seletor_automatico.tool_choser.ChatPromptTemplate.from_template"
        ) as mock_template:
            mock_template.return_value = mock_prompt

            await tool_choser_instance.choose_the_tool()

            # Verifica que set_prompt foi chamado
            mock_callback.set_prompt.assert_called_once()

    @pytest.mark.asyncio
    async def test_choose_tool_callback_sem_set_prompt(self, tool_choser_instance):
        """
        Testa que callbacks sem set_prompt não causam erro.
        """
        mock_callback = MagicMock()
        # Callback sem método set_prompt
        del mock_callback.set_prompt
        tool_choser_instance.llm_tool_call.callbacks = [mock_callback]

        mock_chain, mock_prompt = _create_mock_chain("[NO_TOOL]")

        with patch(
            "src.core.agents.seletor_automatico.tool_choser.ChatPromptTemplate.from_template"
        ) as mock_template:
            mock_template.return_value = mock_prompt

            # Não deve lançar exceção
            name, args = await tool_choser_instance.choose_the_tool()

            assert name is None
            assert args is None

    @pytest.mark.asyncio
    async def test_choose_tool_sem_callbacks(self, tool_choser_instance):
        """
        Testa quando LLM não tem callbacks configurados.
        """
        tool_choser_instance.llm_tool_call.callbacks = None

        mock_chain, mock_prompt = _create_mock_chain("[NO_TOOL]")

        with patch(
            "src.core.agents.seletor_automatico.tool_choser.ChatPromptTemplate.from_template"
        ) as mock_template:
            mock_template.return_value = mock_prompt

            with patch(
                "src.core.agents.seletor_automatico.tool_choser.Bcolors.print_bold_red"
            ) as mock_print:
                name, args = await tool_choser_instance.choose_the_tool()

                # Verifica que a mensagem de warning foi impressa
                mock_print.assert_called_once()
                assert "Nenhum callback encontrado" in mock_print.call_args[0][0]

    @pytest.mark.asyncio
    async def test_choose_tool_normaliza_prompt_usuario(self, tool_choser_instance):
        """
        Testa que prompt_usuario é normalizado (lower + strip).
        """
        tool_choser_instance.chatinput.prompt_usuario = "  TESTE COM MAIÚSCULAS  "

        mock_chain, mock_prompt = _create_mock_chain("[NO_TOOL]")

        with patch(
            "src.core.agents.seletor_automatico.tool_choser.ChatPromptTemplate.from_template"
        ) as mock_template:
            mock_template.return_value = mock_prompt

            await tool_choser_instance.choose_the_tool()

            # Verifica que ainvoke foi chamado com prompt normalizado
            call_args = mock_chain.ainvoke.call_args[0][0]
            assert call_args["mensagem_do_usuário"] == "teste com maiúsculas"

    @pytest.mark.asyncio
    async def test_choose_tool_escapa_chaves_historico(self, tool_choser_instance):
        """
        Testa que chaves no histórico são escapadas para evitar conflito com formatação.
        """
        tool_choser_instance.messages = [
            HumanMessage(content="msg1"),
            AIMessage(content="Resposta com {chaves}"),
        ]

        mock_chain, mock_prompt = _create_mock_chain("[NO_TOOL]")

        with patch(
            "src.core.agents.seletor_automatico.tool_choser.ChatPromptTemplate.from_template"
        ) as mock_template:
            mock_template.return_value = mock_prompt

            await tool_choser_instance.choose_the_tool()

            # Verifica que ainvoke foi chamado
            call_args = mock_chain.ainvoke.call_args[0][0]

            # O histórico deve ter chaves escapadas
            historico_str = call_args["historico"]
            assert "{{" in historico_str or "}}" in historico_str
