from datetime import datetime as real_datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.tools.conhecimento_geral_tool import ConhecimentoGeralTool
from src.domain.schemas import ChatGptInput
from tests.util.mock_objects import MockObjects

MOCK_PREFIXO = (
    "Você é uma inteligência artificial generativa, um assitente chamado ChatTCU.\n"
    + "O dia de hoje é 11.03.2026 10:00.\n"
)


@pytest.fixture
def mock_instance():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="Quem foi Santos Dumont?",
        top_documentos=5,
    )
    instance.token = MockObjects.mock_token
    instance.llm = MagicMock()
    instance.llm.callbacks = []
    instance.historico = []
    instance.mensagem_sistema = MagicMock()
    instance.mensagem_sistema.conteudo = ""
    instance.mensagem_sistema.arquivos_busca = ""
    instance.call_model = AsyncMock(
        return_value=("Resposta teste", "Raciocinio teste", [], None)
    )
    instance.define_tool_or_answer = AsyncMock()
    instance.sse_handler = AsyncMock()
    return instance


@pytest.mark.asyncio
async def test_get_tool_returns_valid_tool(mock_instance):
    tool = ConhecimentoGeralTool.get_tool(mock_instance)

    assert tool is not None
    assert callable(tool)
    assert hasattr(tool, "name")
    assert tool.name == "conhecimento_geral"


@pytest.mark.asyncio
async def test_conhecimento_geral_sets_tool_selecionada(mock_instance):
    original_tool = mock_instance.chatinput.tool_selecionada

    with patch(
        "src.core.tools.conhecimento_geral_tool.verifica_prompt_customizado"
    ) as mock_verifica:
        mock_verifica.return_value = "Prompt do sistema teste"

        tool = ConhecimentoGeralTool.get_tool(mock_instance)
        await tool.ainvoke({})

        mock_verifica.assert_called_once()
        assert mock_instance.chatinput.tool_selecionada == original_tool


@pytest.mark.asyncio
async def test_conhecimento_geral_resets_tool_selecionada(mock_instance):
    with patch(
        "src.core.tools.conhecimento_geral_tool.verifica_prompt_customizado"
    ) as mock_verifica:
        mock_verifica.return_value = "Prompt do sistema teste"

        mock_instance.chatinput.tool_selecionada = None

        tool = ConhecimentoGeralTool.get_tool(mock_instance)
        await tool.ainvoke({})

        assert mock_instance.chatinput.tool_selecionada is None


@pytest.mark.asyncio
async def test_conhecimento_geral_with_custom_prompt(mock_instance):
    custom_prompt = "Este é um prompt customizado para conhecimento geral"
    mock_dt = MagicMock(wraps=real_datetime)
    mock_now = MagicMock()
    mock_now.strftime.return_value = "11.03.2026 10:00"
    mock_dt.now.return_value = mock_now

    with (
        patch("src.domain.llm.util.util.datetime", mock_dt),
        patch(
            "src.core.tools.conhecimento_geral_tool.verifica_prompt_customizado"
        ) as mock_verifica,
    ):
        mock_verifica.return_value = custom_prompt

        tool = ConhecimentoGeralTool.get_tool(mock_instance)
        await tool.ainvoke({})

        assert (
            mock_instance.mensagem_sistema.conteudo == f"{MOCK_PREFIXO}{custom_prompt}"
        )
        assert mock_instance.mensagem_sistema.arquivos_busca == "Conhecimento Geral"


@pytest.mark.asyncio
async def test_conhecimento_geral_without_images(mock_instance):
    mock_instance.chatinput.imagens = None

    with (
        patch(
            "src.core.tools.conhecimento_geral_tool.verifica_prompt_customizado"
        ) as mock_verifica,
        patch("src.core.tools.conhecimento_geral_tool.HumanMessage") as mock_human_msg,
        patch(
            "src.core.tools.conhecimento_geral_tool.SystemMessage"
        ) as mock_system_msg,
    ):
        mock_verifica.return_value = "Prompt do sistema"

        tool = ConhecimentoGeralTool.get_tool(mock_instance)
        await tool.ainvoke({})

        mock_human_msg.assert_called_once()
        call_args = mock_human_msg.call_args[1]["content"]

        assert len(call_args) == 1
        assert call_args[0]["type"] == "text"
        assert call_args[0]["text"] == "Quem foi Santos Dumont?"


@pytest.mark.asyncio
async def test_conhecimento_geral_with_images(mock_instance):
    mock_instance.chatinput.imagens = ["base64_image_1", "base64_image_2"]

    with (
        patch(
            "src.core.tools.conhecimento_geral_tool.verifica_prompt_customizado"
        ) as mock_verifica,
        patch("src.core.tools.conhecimento_geral_tool.HumanMessage") as mock_human_msg,
    ):
        mock_verifica.return_value = "Prompt do sistema"

        tool = ConhecimentoGeralTool.get_tool(mock_instance)
        await tool.ainvoke({})

        mock_human_msg.assert_called_once()
        call_args = mock_human_msg.call_args[1]["content"]

        assert len(call_args) == 3
        assert call_args[0]["type"] == "text"
        assert call_args[0]["text"] == "Quem foi Santos Dumont?"

        assert call_args[1]["type"] == "image"
        assert call_args[1]["source_type"] == "base64"
        assert call_args[1]["data"] == "base64_image_1"
        assert call_args[1]["mime_type"] == "image/jpeg"

        assert call_args[2]["type"] == "image"
        assert call_args[2]["source_type"] == "base64"
        assert call_args[2]["data"] == "base64_image_2"
        assert call_args[2]["mime_type"] == "image/jpeg"


@pytest.mark.asyncio
async def test_conhecimento_geral_with_empty_images_list(mock_instance):
    mock_instance.chatinput.imagens = []

    with (
        patch(
            "src.core.tools.conhecimento_geral_tool.verifica_prompt_customizado"
        ) as mock_verifica,
        patch("src.core.tools.conhecimento_geral_tool.HumanMessage") as mock_human_msg,
    ):
        mock_verifica.return_value = "Prompt do sistema"

        tool = ConhecimentoGeralTool.get_tool(mock_instance)
        await tool.ainvoke({})

        mock_human_msg.assert_called_once()
        call_args = mock_human_msg.call_args[1]["content"]

        assert len(call_args) == 1
        assert call_args[0]["type"] == "text"


@pytest.mark.asyncio
async def test_conhecimento_geral_with_historico(mock_instance):
    from langchain_core.messages import HumanMessage as LCHumanMessage

    mock_instance.historico = [
        LCHumanMessage(content="Pergunta anterior"),
    ]

    with patch(
        "src.core.tools.conhecimento_geral_tool.verifica_prompt_customizado"
    ) as mock_verifica:
        mock_verifica.return_value = "Prompt do sistema"

        tool = ConhecimentoGeralTool.get_tool(mock_instance)
        await tool.ainvoke({})

        mock_instance.call_model.assert_called_once()
        call_args = mock_instance.call_model.call_args[1]["messages"]

        assert len(call_args) == 3
        assert call_args[0].content == "Pergunta anterior"


@pytest.mark.asyncio
async def test_conhecimento_geral_calls_model_correctly(mock_instance):
    expected_response = "Santos Dumont foi um aviador brasileiro"
    expected_reasoning = "Consultei conhecimento sobre aviação"

    mock_instance.call_model = AsyncMock(
        return_value=(expected_response, expected_reasoning, [], None)
    )

    with patch(
        "src.core.tools.conhecimento_geral_tool.verifica_prompt_customizado"
    ) as mock_verifica:
        mock_verifica.return_value = "Prompt do sistema"

        tool = ConhecimentoGeralTool.get_tool(mock_instance)
        result = await tool.ainvoke({})

        assert result == expected_response
        mock_instance.call_model.assert_called_once()

        call_args = mock_instance.call_model.call_args[1]
        assert "messages" in call_args
        assert "llm" in call_args
        assert call_args["llm"] == mock_instance.llm


@pytest.mark.asyncio
async def test_conhecimento_geral_calls_define_tool_or_answer(mock_instance):
    expected_response = "Resposta teste"
    expected_reasoning = "Raciocinio teste"
    expected_trechos = []

    mock_instance.call_model = AsyncMock(
        return_value=(expected_response, expected_reasoning, expected_trechos, None)
    )

    with patch(
        "src.core.tools.conhecimento_geral_tool.verifica_prompt_customizado"
    ) as mock_verifica:
        mock_verifica.return_value = "Prompt do sistema"

        tool = ConhecimentoGeralTool.get_tool(mock_instance)
        await tool.ainvoke({})

        mock_instance.define_tool_or_answer.assert_called_once_with(
            expected_response, expected_trechos, expected_reasoning
        )


@pytest.mark.asyncio
async def test_conhecimento_geral_creates_system_message(mock_instance):
    mock_dt = MagicMock(wraps=real_datetime)
    mock_now = MagicMock()
    mock_now.strftime.return_value = "11.03.2026 10:00"
    mock_dt.now.return_value = mock_now

    with (
        patch("src.domain.llm.util.util.datetime", mock_dt),
        patch(
            "src.core.tools.conhecimento_geral_tool.verifica_prompt_customizado"
        ) as mock_verifica,
        patch(
            "src.core.tools.conhecimento_geral_tool.SystemMessage"
        ) as mock_system_msg,
    ):
        expected_prompt = "Prompt do sistema customizado"
        mock_verifica.return_value = expected_prompt

        tool = ConhecimentoGeralTool.get_tool(mock_instance)
        await tool.ainvoke({})

        mock_system_msg.assert_called_once_with(
            content=f"{MOCK_PREFIXO}{expected_prompt}"
        )


@pytest.mark.asyncio
async def test_conhecimento_geral_message_structure(mock_instance):
    mock_instance.chatinput.imagens = None
    prompt_text = "Qual é a capital do Brasil?"
    mock_instance.chatinput.prompt_usuario = prompt_text

    with (
        patch(
            "src.core.tools.conhecimento_geral_tool.verifica_prompt_customizado"
        ) as mock_verifica,
        patch("src.core.tools.conhecimento_geral_tool.HumanMessage") as mock_human_msg,
    ):
        mock_verifica.return_value = "Prompt do sistema"

        tool = ConhecimentoGeralTool.get_tool(mock_instance)
        await tool.ainvoke({})

        call_args = mock_human_msg.call_args[1]["content"]
        assert call_args[0]["text"] == prompt_text


@pytest.mark.asyncio
async def test_conhecimento_geral_returns_full_response(mock_instance):
    expected_response = "Esta é a resposta completa da IA"

    mock_instance.call_model = AsyncMock(
        return_value=(expected_response, "Raciocinio", [], None)
    )

    with patch(
        "src.core.tools.conhecimento_geral_tool.verifica_prompt_customizado"
    ) as mock_verifica:
        mock_verifica.return_value = "Prompt do sistema"

        tool = ConhecimentoGeralTool.get_tool(mock_instance)
        result = await tool.ainvoke({})

        assert result == expected_response


@pytest.mark.asyncio
async def test_conhecimento_geral_with_multiple_images(mock_instance):
    images = [f"base64_image_{i}" for i in range(5)]
    mock_instance.chatinput.imagens = images

    with (
        patch(
            "src.core.tools.conhecimento_geral_tool.verifica_prompt_customizado"
        ) as mock_verifica,
        patch("src.core.tools.conhecimento_geral_tool.HumanMessage") as mock_human_msg,
    ):
        mock_verifica.return_value = "Prompt do sistema"

        tool = ConhecimentoGeralTool.get_tool(mock_instance)
        await tool.ainvoke({})

        call_args = mock_human_msg.call_args[1]["content"]

        assert len(call_args) == 6

        for i in range(5):
            assert call_args[i + 1]["type"] == "image"
            assert call_args[i + 1]["data"] == f"base64_image_{i}"


@pytest.mark.asyncio
async def test_conhecimento_geral_updates_mensagem_sistema(mock_instance):
    expected_prompt = "Prompt customizado teste"

    mock_dt = MagicMock(wraps=real_datetime)
    mock_now = MagicMock()
    mock_now.strftime.return_value = "11.03.2026 10:00"
    mock_dt.now.return_value = mock_now

    with (
        patch("src.domain.llm.util.util.datetime", mock_dt),
        patch(
            "src.core.tools.conhecimento_geral_tool.verifica_prompt_customizado"
        ) as mock_verifica,
    ):
        mock_verifica.return_value = expected_prompt

        tool = ConhecimentoGeralTool.get_tool(mock_instance)
        await tool.ainvoke({})

        assert (
            mock_instance.mensagem_sistema.conteudo
            == f"{MOCK_PREFIXO}{expected_prompt}"
        )
        assert mock_instance.mensagem_sistema.arquivos_busca == "Conhecimento Geral"


@pytest.mark.asyncio
async def test_conhecimento_geral_handles_none_reasoning(mock_instance):
    mock_instance.call_model = AsyncMock(return_value=("Resposta", None, [], None))

    with patch(
        "src.core.tools.conhecimento_geral_tool.verifica_prompt_customizado"
    ) as mock_verifica:
        mock_verifica.return_value = "Prompt do sistema"

        tool = ConhecimentoGeralTool.get_tool(mock_instance)
        await tool.ainvoke({})

        mock_instance.define_tool_or_answer.assert_called_once_with(
            "Resposta", [], None
        )


@pytest.mark.asyncio
async def test_conhecimento_geral_handles_empty_historico(mock_instance):
    mock_instance.historico = []

    with patch(
        "src.core.tools.conhecimento_geral_tool.verifica_prompt_customizado"
    ) as mock_verifica:
        mock_verifica.return_value = "Prompt do sistema"

        tool = ConhecimentoGeralTool.get_tool(mock_instance)
        await tool.ainvoke({})

        mock_instance.call_model.assert_called_once()
        call_args = mock_instance.call_model.call_args[1]["messages"]

        assert len(call_args) == 2


@pytest.mark.asyncio
async def test_conhecimento_geral_with_trechos_utilizados(mock_instance):
    expected_trechos = [
        {"id": "1", "conteudo": "Trecho 1"},
        {"id": "2", "conteudo": "Trecho 2"},
    ]

    mock_instance.call_model = AsyncMock(
        return_value=("Resposta", "Raciocinio", expected_trechos, None)
    )

    with patch(
        "src.core.tools.conhecimento_geral_tool.verifica_prompt_customizado"
    ) as mock_verifica:
        mock_verifica.return_value = "Prompt do sistema"

        tool = ConhecimentoGeralTool.get_tool(mock_instance)
        await tool.ainvoke({})

        mock_instance.define_tool_or_answer.assert_called_once_with(
            "Resposta", expected_trechos, "Raciocinio"
        )


@pytest.mark.asyncio
async def test_conhecimento_geral_resets_tool_selecionada_after_execution(
    mock_instance,
):
    mock_instance.chatinput.tool_selecionada = "OUTRA_TOOL"

    with patch(
        "src.core.tools.conhecimento_geral_tool.verifica_prompt_customizado"
    ) as mock_verifica:
        mock_verifica.return_value = "Prompt do sistema"

        tool = ConhecimentoGeralTool.get_tool(mock_instance)
        await tool.ainvoke({})

        assert mock_instance.chatinput.tool_selecionada is None


@pytest.mark.asyncio
async def test_conhecimento_geral_image_mime_type(mock_instance):
    mock_instance.chatinput.imagens = ["image_data"]

    with (
        patch(
            "src.core.tools.conhecimento_geral_tool.verifica_prompt_customizado"
        ) as mock_verifica,
        patch("src.core.tools.conhecimento_geral_tool.HumanMessage") as mock_human_msg,
    ):
        mock_verifica.return_value = "Prompt do sistema"

        tool = ConhecimentoGeralTool.get_tool(mock_instance)
        await tool.ainvoke({})

        call_args = mock_human_msg.call_args[1]["content"]
        image_content = call_args[1]

        assert image_content["mime_type"] == "image/jpeg"
        assert image_content["source_type"] == "base64"


@pytest.mark.asyncio
async def test_conhecimento_geral_tool_description():
    instance = MagicMock()
    tool = ConhecimentoGeralTool.get_tool(instance)

    assert tool.description is not None
    assert "conhecimento geral" in tool.description.lower()
    assert "ferramenta" in tool.description.lower()
