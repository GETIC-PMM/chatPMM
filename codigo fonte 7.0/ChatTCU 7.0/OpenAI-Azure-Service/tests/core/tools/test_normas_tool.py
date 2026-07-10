import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.tools.normas_tool import NormasTool
from src.domain.nome_indice_enum import NomeIndiceEnum
from src.domain.schemas import ChatGptInput
from src.domain.tipo_busca_enum import TipoBuscaEnum
from tests.util.mock_objects import AsyncIterator, MockObjects


def create_mock_chain(return_value):
    mock_chain = MagicMock()
    mock_chain.ainvoke = AsyncMock(return_value=return_value)
    return mock_chain


def setup_chain_mocks(instance, response_json):
    mock_chain = create_mock_chain(response_json)

    mock_template = MagicMock()
    mock_template.format = MagicMock(return_value="formatted prompt")

    mock_llm_chain = MagicMock()
    mock_llm_chain.__or__ = MagicMock(return_value=mock_chain)
    mock_template.__or__ = MagicMock(return_value=mock_llm_chain)
    instance.llm.__ror__ = MagicMock(return_value=mock_llm_chain)

    return mock_template, mock_chain


@pytest.fixture
def mock_instance():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="teste de pesquisa",
        top_documentos=15,
    )
    instance.token = MockObjects.mock_token
    instance.llm = MagicMock()
    instance.llm.callbacks = []
    return instance


@pytest.fixture
def mock_instance_with_callback():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="teste de pesquisa",
        top_documentos=15,
    )
    instance.token = MockObjects.mock_token
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]
    return instance


@pytest.mark.asyncio
async def test_get_filtro_with_year_range():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="normas de 2020 a 2023",
        top_documentos=15,
    )

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm = MagicMock()
    instance.llm.callbacks = [mock_callback]

    response_json = json.dumps(
        {"pergunta": "normas", "ano_inicial": 2020, "ano_final": 2023}
    )

    with (
        patch("src.core.tools.normas_tool.ChatPromptTemplate") as mock_prompt_template,
        patch("src.core.tools.normas_tool.StrOutputParser") as mock_parser,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        filtro, resp = await NormasTool.get_filtro(instance)

    assert filtro == "ano_norma ge '2020' and ano_norma le '2023'"
    assert resp["pergunta"] == "normas"
    assert resp["ano_inicial"] == 2020
    assert resp["ano_final"] == 2023


@pytest.mark.asyncio
async def test_get_filtro_with_only_initial_year():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="normas a partir de 2020",
        top_documentos=15,
    )
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    response_json = json.dumps(
        {"pergunta": "normas", "ano_inicial": 2020, "ano_final": None}
    )

    with (
        patch("src.core.tools.normas_tool.ChatPromptTemplate") as mock_prompt_template,
        patch("src.core.tools.normas_tool.StrOutputParser") as mock_parser,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        filtro, resp = await NormasTool.get_filtro(instance)

        assert filtro == "ano_norma ge '2020'"
        assert resp["pergunta"] == "normas"
        assert resp["ano_inicial"] == 2020
        assert resp["ano_final"] is None


@pytest.mark.asyncio
async def test_get_filtro_with_only_final_year():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="normas até 2023",
        top_documentos=15,
    )
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    response_json = json.dumps(
        {"pergunta": "normas", "ano_inicial": None, "ano_final": 2023}
    )

    with (
        patch("src.core.tools.normas_tool.ChatPromptTemplate") as mock_prompt_template,
        patch("src.core.tools.normas_tool.StrOutputParser") as mock_parser,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        filtro, resp = await NormasTool.get_filtro(instance)

        assert filtro == "ano_norma le '2023'"
        assert resp["pergunta"] == "normas"
        assert resp["ano_inicial"] is None
        assert resp["ano_final"] == 2023


@pytest.mark.asyncio
async def test_get_filtro_without_year():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="normas de gestão fiscal",
        top_documentos=15,
    )
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    response_json = json.dumps(
        {"pergunta": "gestão fiscal", "ano_inicial": None, "ano_final": None}
    )

    with (
        patch("src.core.tools.normas_tool.ChatPromptTemplate") as mock_prompt_template,
        patch("src.core.tools.normas_tool.StrOutputParser") as mock_parser,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        filtro, resp = await NormasTool.get_filtro(instance)

        assert filtro == ""
        assert resp["pergunta"] == "gestão fiscal"
        assert resp["ano_inicial"] is None
        assert resp["ano_final"] is None


@pytest.mark.asyncio
async def test_get_filtro_with_json_decode_error():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="teste com erro",
        top_documentos=15,
    )
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    with (
        patch("src.core.tools.normas_tool.ChatPromptTemplate") as mock_prompt_template,
        patch("src.core.tools.normas_tool.StrOutputParser") as mock_parser,
    ):
        mock_template, mock_chain = setup_chain_mocks(
            instance, "resposta inválida não json"
        )
        mock_prompt_template.from_template.return_value = mock_template

        filtro, resp = await NormasTool.get_filtro(instance)

        assert filtro == ""
        assert resp["pergunta"] == "teste com erro"
        assert resp["ano_inicial"] is None
        assert resp["ano_final"] is None


@pytest.mark.asyncio
async def test_get_filtro_with_empty_question():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="pergunta original",
        top_documentos=15,
    )
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    response_json = json.dumps({"pergunta": "", "ano_inicial": None, "ano_final": None})

    with (
        patch("src.core.tools.normas_tool.ChatPromptTemplate") as mock_prompt_template,
        patch("src.core.tools.normas_tool.StrOutputParser") as mock_parser,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        filtro, resp = await NormasTool.get_filtro(instance)

        assert resp["pergunta"] == "pergunta original"


@pytest.mark.asyncio
async def test_get_filtro_with_null_question():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="pergunta original",
        top_documentos=15,
    )
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    response_json = json.dumps(
        {"pergunta": None, "ano_inicial": None, "ano_final": None}
    )

    with (
        patch("src.core.tools.normas_tool.ChatPromptTemplate") as mock_prompt_template,
        patch("src.core.tools.normas_tool.StrOutputParser") as mock_parser,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        filtro, resp = await NormasTool.get_filtro(instance)

        assert resp["pergunta"] == "pergunta original"


@pytest.mark.asyncio
async def test_get_filtro_without_callbacks():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="teste sem callback",
        top_documentos=15,
    )
    instance.llm = MagicMock()
    instance.llm.callbacks = None

    response_json = json.dumps(
        {"pergunta": "teste", "ano_inicial": None, "ano_final": None}
    )

    with (
        patch("src.core.tools.normas_tool.ChatPromptTemplate") as mock_prompt_template,
        patch("src.core.tools.normas_tool.StrOutputParser") as mock_parser,
        patch("src.core.tools.normas_tool.Bcolors.print_bold_red") as mock_print,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        filtro, resp = await NormasTool.get_filtro(instance)

        mock_print.assert_called_once()


@pytest.mark.asyncio
async def test_get_tool_returns_documents():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="buscar normas",
        top_documentos=15,
    )
    instance.token = MockObjects.mock_token
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    mock_docs = [
        {
            "id": "1",
            "titulo": "Portaria TCU nº 123",
            "trecho": "Conteúdo do trecho da portaria",
            "linkPesquisaIntegrada": "http://link.com/1",
            "@search.score": 0.95,
        },
        {
            "id": "2",
            "titulo": "Resolução TCU nº 456",
            "trecho": "Conteúdo do trecho da resolução",
            "linkPesquisaIntegrada": "http://link.com/2",
            "@search.score": 0.90,
        },
    ]

    response_json = json.dumps(
        {"pergunta": "normas", "ano_inicial": None, "ano_final": None}
    )

    with (
        patch("src.core.tools.normas_tool.ChatPromptTemplate") as mock_prompt_template,
        patch("src.core.tools.normas_tool.StrOutputParser") as mock_parser,
        patch("src.core.tools.normas_tool.CognitiveSearch") as mock_cogs,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=AsyncIterator(mock_docs)
        )
        mock_cogs.return_value = mock_cogs_instance

        normas_tool = NormasTool.get_tool(instance)
        result = await normas_tool.ainvoke({})

        assert result["isError"] is False
        assert len(result["content"]) == 1
        assert "Encontrados 2 documentos" in result["content"][0]["text"]
        assert len(result["structuredContent"]) == 2

        doc1 = result["structuredContent"][0]
        assert "Portaria TCU nº 123_1" in doc1["page_content"]
        assert doc1["metadata"]["source"] == "Portaria TCU nº 123_1"
        assert doc1["metadata"]["link"] == "http://link.com/1"
        assert doc1["metadata"]["search_score"] == 0.95
        assert doc1["metadata"]["tipo_busca"] == TipoBuscaEnum.BM25.value
        assert doc1["metadata"]["nome_indice"] == NomeIndiceEnum.NORMATIVOS.value


@pytest.mark.asyncio
async def test_get_tool_with_filter():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="normas de 2020",
        top_documentos=15,
    )
    instance.token = MockObjects.mock_token
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    mock_docs = []

    response_json = json.dumps(
        {"pergunta": "normas", "ano_inicial": 2020, "ano_final": 2020}
    )

    with (
        patch("src.core.tools.normas_tool.ChatPromptTemplate") as mock_prompt_template,
        patch("src.core.tools.normas_tool.StrOutputParser") as mock_parser,
        patch("src.core.tools.normas_tool.CognitiveSearch") as mock_cogs,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=AsyncIterator(mock_docs)
        )
        mock_cogs.return_value = mock_cogs_instance

        normas_tool = NormasTool.get_tool(instance)
        result = await normas_tool.ainvoke({})

        mock_cogs_instance.buscar_trechos_relevantes.assert_called_once()
        call_args = mock_cogs_instance.buscar_trechos_relevantes.call_args[1]
        assert call_args["filtro"] == "ano_norma ge '2020' and ano_norma le '2020'"
        assert call_args["search_text"] == "normas"
        assert call_args["top"] == 15


@pytest.mark.asyncio
async def test_get_tool_with_empty_results():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="buscar algo inexistente",
        top_documentos=15,
    )
    instance.token = MockObjects.mock_token
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    mock_docs = []

    response_json = json.dumps(
        {"pergunta": "algo inexistente", "ano_inicial": None, "ano_final": None}
    )

    with (
        patch("src.core.tools.normas_tool.ChatPromptTemplate") as mock_prompt_template,
        patch("src.core.tools.normas_tool.StrOutputParser") as mock_parser,
        patch("src.core.tools.normas_tool.CognitiveSearch") as mock_cogs,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=AsyncIterator(mock_docs)
        )
        mock_cogs.return_value = mock_cogs_instance

        normas_tool = NormasTool.get_tool(instance)
        result = await normas_tool.ainvoke({})

        assert result["isError"] is False
        assert "Encontrados 0 documentos" in result["content"][0]["text"]
        assert len(result["structuredContent"]) == 0


@pytest.mark.asyncio
async def test_get_tool_cognitive_search_parameters():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="teste de parâmetros",
        top_documentos=15,
    )
    instance.token = MockObjects.mock_token
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    mock_docs = []

    response_json = json.dumps(
        {"pergunta": "teste", "ano_inicial": None, "ano_final": None}
    )

    with (
        patch("src.core.tools.normas_tool.ChatPromptTemplate") as mock_prompt_template,
        patch("src.core.tools.normas_tool.StrOutputParser") as mock_parser,
        patch("src.core.tools.normas_tool.CognitiveSearch") as mock_cogs,
        patch("src.core.tools.normas_tool.INDEX_NAME_NORMAS", "test-index"),
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=AsyncIterator(mock_docs)
        )
        mock_cogs.return_value = mock_cogs_instance

        normas_tool = NormasTool.get_tool(instance)
        await normas_tool.ainvoke({})

        mock_cogs.assert_called_once_with(
            index_name="test-index",
            chunk_size=1,
            usr_roles=instance.token.siga_roles,
        )

        call_args = mock_cogs_instance.buscar_trechos_relevantes.call_args[1]
        assert call_args["query_type"] == "semantic"
        assert call_args["query_language"] == "pt-br"
        assert call_args["semantic_configuration_name"] == "normas-semantic-config"
        assert call_args["query_caption"] == "extractive"
        assert call_args["selecao"] == [
            "id",
            "titulo",
            "trecho",
            "linkPesquisaIntegrada",
        ]
        assert call_args["search_fields"] == ["titulo", "trecho"]
        assert call_args["using_vectors"] is False


@pytest.mark.asyncio
async def test_get_tool_document_content_format():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="teste formato",
        top_documentos=15,
    )
    instance.token = MockObjects.mock_token
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    mock_docs = [
        {
            "id": "1",
            "titulo": "Portaria com\nQuebra de linha",
            "trecho": "Trecho com\r\nQuebras\nde linha",
            "linkPesquisaIntegrada": "http://link.com/1",
            "@search.score": 0.85,
        }
    ]

    response_json = json.dumps(
        {"pergunta": "teste", "ano_inicial": None, "ano_final": None}
    )

    with (
        patch("src.core.tools.normas_tool.ChatPromptTemplate") as mock_prompt_template,
        patch("src.core.tools.normas_tool.StrOutputParser") as mock_parser,
        patch("src.core.tools.normas_tool.CognitiveSearch") as mock_cogs,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=AsyncIterator(mock_docs)
        )
        mock_cogs.return_value = mock_cogs_instance

        normas_tool = NormasTool.get_tool(instance)
        result = await normas_tool.ainvoke({})

        doc = result["structuredContent"][0]

        assert "\n" not in doc["page_content"]
        assert "\r" not in doc["page_content"]
        assert "Portaria comQuebra de linha_1" in doc["page_content"]
        assert "Trecho comQuebrasde linha" in doc["page_content"]


@pytest.mark.asyncio
async def test_get_tool_metadata_completeness():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="teste metadados",
        top_documentos=15,
    )
    instance.token = MockObjects.mock_token
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    mock_docs = [
        {
            "id": "1",
            "titulo": "Teste",
            "trecho": "Conteúdo de teste muito longo para verificar o tamanho",
            "linkPesquisaIntegrada": "http://example.com",
            "@search.score": 0.99,
        }
    ]

    response_json = json.dumps(
        {"pergunta": "teste", "ano_inicial": None, "ano_final": None}
    )

    with (
        patch("src.core.tools.normas_tool.ChatPromptTemplate") as mock_prompt_template,
        patch("src.core.tools.normas_tool.StrOutputParser") as mock_parser,
        patch("src.core.tools.normas_tool.CognitiveSearch") as mock_cogs,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=AsyncIterator(mock_docs)
        )
        mock_cogs.return_value = mock_cogs_instance

        normas_tool = NormasTool.get_tool(instance)
        result = await normas_tool.ainvoke({})

        doc = result["structuredContent"][0]
        metadata = doc["metadata"]

        assert metadata["source"] == "Teste_1"
        assert metadata["link_sistema"] == "http://example.com"
        assert metadata["link"] == "http://example.com"
        assert metadata["search_score"] == 0.99
        assert metadata["tamanho_trecho"] == len(
            "Conteúdo de teste muito longo para verificar o tamanho"
        )
        assert metadata["arquivo_busca"] == "Normativos do TCU"
        assert metadata["tipo_busca"] == TipoBuscaEnum.BM25.value
        assert metadata["nome_indice"] == NomeIndiceEnum.NORMATIVOS.value
        assert metadata["top_k"] == 15


@pytest.mark.asyncio
async def test_get_filtro_uses_current_datetime():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="teste data",
        top_documentos=15,
    )
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    response_json = json.dumps(
        {"pergunta": "teste", "ano_inicial": None, "ano_final": None}
    )

    with (
        patch("src.core.tools.normas_tool.ChatPromptTemplate") as mock_prompt_template,
        patch("src.core.tools.normas_tool.StrOutputParser") as mock_parser,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        await NormasTool.get_filtro(instance)

        call_args = mock_chain.ainvoke.call_args[0][0]
        assert "data_atual" in call_args
        assert "prompt" in call_args
        assert call_args["prompt"] == "teste data"


@pytest.mark.asyncio
async def test_get_tool_multiple_documents_indexing():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="teste múltiplos",
        top_documentos=15,
    )
    instance.token = MockObjects.mock_token
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    mock_docs = [
        {
            "id": f"{i}",
            "titulo": "Mesmo Título",
            "trecho": f"Trecho {i}",
            "linkPesquisaIntegrada": f"http://link.com/{i}",
            "@search.score": 0.95 - (i * 0.01),
        }
        for i in range(5)
    ]

    response_json = json.dumps(
        {"pergunta": "teste", "ano_inicial": None, "ano_final": None}
    )

    with (
        patch("src.core.tools.normas_tool.ChatPromptTemplate") as mock_prompt_template,
        patch("src.core.tools.normas_tool.StrOutputParser") as mock_parser,
        patch("src.core.tools.normas_tool.CognitiveSearch") as mock_cogs,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=AsyncIterator(mock_docs)
        )
        mock_cogs.return_value = mock_cogs_instance

        normas_tool = NormasTool.get_tool(instance)
        result = await normas_tool.ainvoke({})

        for doc in result["structuredContent"]:
            assert doc["metadata"]["source"] == "Mesmo Título_1"
            assert "Mesmo Título_1" in doc["page_content"]
