import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.tools.jurisprudencia_selecionada_tool import JurisprudenciaSelecionadaTool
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
        prompt_usuario="teste de pesquisa jurisprudência",
        top_documentos=10,
    )
    instance.token = MockObjects.mock_token
    instance.llm = MagicMock()
    instance.llm.callbacks = []
    return instance


@pytest.fixture
def mock_instance_with_callback():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="teste com callback",
        top_documentos=10,
    )
    instance.token = MockObjects.mock_token
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]
    return instance


@pytest.mark.asyncio
async def test_get_filtro_with_all_parameters():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="jurisprudência de 2020 a 2023 do ministro José Múcio Monteiro",
        top_documentos=10,
    )

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm = MagicMock()
    instance.llm.callbacks = [mock_callback]

    response_json = json.dumps(
        {
            "pergunta": "jurisprudência",
            "ano_inicial": 2020,
            "ano_final": 2023,
            "autor": "José Múcio Monteiro",
        }
    )

    with (
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.ChatPromptTemplate"
        ) as mock_prompt_template,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.StrOutputParser"
        ) as mock_parser,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        filtro, resp = await JurisprudenciaSelecionadaTool.get_filtro(instance)

    assert (
        filtro
        == "anoacordao ge '2020' and anoacordao le '2023' and autortese eq 'José Múcio Monteiro'"
    )
    assert resp["pergunta"] == "jurisprudência"
    assert resp["ano_inicial"] == 2020
    assert resp["ano_final"] == 2023
    assert resp["autor"] == "José Múcio Monteiro"


@pytest.mark.asyncio
async def test_get_filtro_with_only_initial_year():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="jurisprudência a partir de 2020",
        top_documentos=10,
    )
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    response_json = json.dumps(
        {
            "pergunta": "jurisprudência",
            "ano_inicial": 2020,
            "ano_final": None,
            "autor": None,
        }
    )

    with (
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.ChatPromptTemplate"
        ) as mock_prompt_template,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.StrOutputParser"
        ) as mock_parser,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        filtro, resp = await JurisprudenciaSelecionadaTool.get_filtro(instance)

    assert filtro == "anoacordao ge '2020'"
    assert resp["pergunta"] == "jurisprudência"
    assert resp["ano_inicial"] == 2020
    assert resp["ano_final"] is None
    assert resp["autor"] is None


@pytest.mark.asyncio
async def test_get_filtro_with_only_final_year():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="jurisprudência até 2023",
        top_documentos=10,
    )
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    response_json = json.dumps(
        {
            "pergunta": "jurisprudência",
            "ano_inicial": None,
            "ano_final": 2023,
            "autor": None,
        }
    )

    with (
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.ChatPromptTemplate"
        ) as mock_prompt_template,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.StrOutputParser"
        ) as mock_parser,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        filtro, resp = await JurisprudenciaSelecionadaTool.get_filtro(instance)

    assert filtro == "anoacordao le '2023'"
    assert resp["pergunta"] == "jurisprudência"
    assert resp["ano_inicial"] is None
    assert resp["ano_final"] == 2023
    assert resp["autor"] is None


@pytest.mark.asyncio
async def test_get_filtro_with_only_author():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="jurisprudência do ministro José Múcio Monteiro",
        top_documentos=10,
    )
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    response_json = json.dumps(
        {
            "pergunta": "jurisprudência",
            "ano_inicial": None,
            "ano_final": None,
            "autor": "José Múcio Monteiro",
        }
    )

    with (
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.ChatPromptTemplate"
        ) as mock_prompt_template,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.StrOutputParser"
        ) as mock_parser,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        filtro, resp = await JurisprudenciaSelecionadaTool.get_filtro(instance)

    assert filtro == "autortese eq 'José Múcio Monteiro'"
    assert resp["pergunta"] == "jurisprudência"
    assert resp["ano_inicial"] is None
    assert resp["ano_final"] is None
    assert resp["autor"] == "José Múcio Monteiro"


@pytest.mark.asyncio
async def test_get_filtro_without_filters():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="jurisprudência sobre licitação",
        top_documentos=10,
    )
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    response_json = json.dumps(
        {"pergunta": "licitação", "ano_inicial": None, "ano_final": None, "autor": None}
    )

    with (
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.ChatPromptTemplate"
        ) as mock_prompt_template,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.StrOutputParser"
        ) as mock_parser,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        filtro, resp = await JurisprudenciaSelecionadaTool.get_filtro(instance)

    assert filtro == ""
    assert resp["pergunta"] == "licitação"
    assert resp["ano_inicial"] is None
    assert resp["ano_final"] is None
    assert resp["autor"] is None


@pytest.mark.asyncio
async def test_get_filtro_without_callbacks():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="teste sem callback",
        top_documentos=10,
    )
    instance.llm = MagicMock()
    instance.llm.callbacks = None

    response_json = json.dumps(
        {"pergunta": "teste", "ano_inicial": None, "ano_final": None, "autor": None}
    )

    with (
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.ChatPromptTemplate"
        ) as mock_prompt_template,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.StrOutputParser"
        ) as mock_parser,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        filtro, resp = await JurisprudenciaSelecionadaTool.get_filtro(instance)

        assert filtro == ""
        assert resp["pergunta"] == "teste"


@pytest.mark.asyncio
async def test_get_filtro_year_and_author_combination():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="jurisprudência de 2021 do ministro Walton Alencar Rodrigues",
        top_documentos=10,
    )
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    response_json = json.dumps(
        {
            "pergunta": "jurisprudência",
            "ano_inicial": 2021,
            "ano_final": None,
            "autor": "Walton Alencar Rodrigues",
        }
    )

    with (
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.ChatPromptTemplate"
        ) as mock_prompt_template,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.StrOutputParser"
        ) as mock_parser,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        filtro, resp = await JurisprudenciaSelecionadaTool.get_filtro(instance)

    assert filtro == "anoacordao ge '2021' and autortese eq 'Walton Alencar Rodrigues'"


@pytest.mark.asyncio
async def test_get_tool_returns_documents():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="buscar jurisprudência",
        top_documentos=10,
    )
    instance.token = MockObjects.mock_token
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    mock_docs = [
        {
            "id": "1",
            "trecho": "Conteúdo do trecho do acórdão",
            "enunciado": "Enunciado teste",
            "id_jurisprudencia": "juris-123",
            "numacordao": "123",
            "anoacordao": "2024",
            "colegiado": "Plenário",
            "linkPesquisaIntegrada": "http://link.com/1",
            "funcaoautortese": "relator",
            "autortese": "José Múcio Monteiro",
            "@search.score": 0.95,
        },
        {
            "id": "2",
            "trecho": "Outro trecho de jurisprudência",
            "enunciado": "Enunciado teste 2",
            "id_jurisprudencia": "juris-456",
            "numacordao": "456",
            "anoacordao": "2023",
            "colegiado": "Primeira Câmara",
            "linkPesquisaIntegrada": "http://link.com/2",
            "funcaoautortese": "revisor",
            "autortese": "Walton Alencar Rodrigues",
            "@search.score": 0.90,
        },
    ]

    response_json = json.dumps(
        {
            "pergunta": "jurisprudência",
            "ano_inicial": None,
            "ano_final": None,
            "autor": None,
        }
    )

    with (
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.ChatPromptTemplate"
        ) as mock_prompt_template,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.StrOutputParser"
        ) as mock_parser,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.CognitiveSearch"
        ) as mock_cogs,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=AsyncIterator(mock_docs)
        )
        mock_cogs.return_value = mock_cogs_instance

        juris_tool = JurisprudenciaSelecionadaTool.get_tool(instance)
        result = await juris_tool.ainvoke({})

        assert result["isError"] is False
        assert len(result["content"]) == 1
        assert "Encontrados 2 documentos" in result["content"][0]["text"]
        assert len(result["structuredContent"]) == 2

        doc1 = result["structuredContent"][0]
        assert "Acórdão 123/2024-Plenário" in doc1["page_content"]
        assert "Relator(a) Ministro(a) José Múcio Monteiro_1" in doc1["page_content"]
        assert doc1["metadata"]["search_score"] == 0.95
        assert doc1["metadata"]["tipo_busca"] == TipoBuscaEnum.BM25.value
        assert doc1["metadata"]["nome_indice"] == NomeIndiceEnum.JURIS.value


@pytest.mark.asyncio
async def test_get_tool_with_filter():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="jurisprudência de 2020",
        top_documentos=10,
    )
    instance.token = MockObjects.mock_token
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    mock_docs = []

    response_json = json.dumps(
        {
            "pergunta": "jurisprudência",
            "ano_inicial": 2020,
            "ano_final": 2020,
            "autor": None,
        }
    )

    with (
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.ChatPromptTemplate"
        ) as mock_prompt_template,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.StrOutputParser"
        ) as mock_parser,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.CognitiveSearch"
        ) as mock_cogs,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=AsyncIterator(mock_docs)
        )
        mock_cogs.return_value = mock_cogs_instance

        juris_tool = JurisprudenciaSelecionadaTool.get_tool(instance)
        result = await juris_tool.ainvoke({})

        mock_cogs_instance.buscar_trechos_relevantes.assert_called_once()
        call_args = mock_cogs_instance.buscar_trechos_relevantes.call_args[1]
        assert call_args["filtro"] == "anoacordao ge '2020' and anoacordao le '2020'"
        assert call_args["search_text"] == "jurisprudência"
        assert call_args["top"] == 10


@pytest.mark.asyncio
async def test_get_tool_with_empty_results():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="buscar algo inexistente",
        top_documentos=10,
    )
    instance.token = MockObjects.mock_token
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    mock_docs = []

    response_json = json.dumps(
        {
            "pergunta": "algo inexistente",
            "ano_inicial": None,
            "ano_final": None,
            "autor": None,
        }
    )

    with (
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.ChatPromptTemplate"
        ) as mock_prompt_template,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.StrOutputParser"
        ) as mock_parser,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.CognitiveSearch"
        ) as mock_cogs,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=AsyncIterator(mock_docs)
        )
        mock_cogs.return_value = mock_cogs_instance

        juris_tool = JurisprudenciaSelecionadaTool.get_tool(instance)
        result = await juris_tool.ainvoke({})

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
        {"pergunta": "teste", "ano_inicial": None, "ano_final": None, "autor": None}
    )

    with (
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.ChatPromptTemplate"
        ) as mock_prompt_template,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.StrOutputParser"
        ) as mock_parser,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.CognitiveSearch"
        ) as mock_cogs,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.INDEX_NAME_JURISPRUDENCIA",
            "test-juris-index",
        ),
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=AsyncIterator(mock_docs)
        )
        mock_cogs.return_value = mock_cogs_instance

        juris_tool = JurisprudenciaSelecionadaTool.get_tool(instance)
        await juris_tool.ainvoke({})

        mock_cogs.assert_called_once_with(
            index_name="test-juris-index",
            chunk_size=1,
            usr_roles=instance.token.siga_roles,
        )

        call_args = mock_cogs_instance.buscar_trechos_relevantes.call_args[1]
        assert call_args["selecao"] == [
            "id",
            "trecho",
            "enunciado",
            "id_jurisprudencia",
            "numacordao",
            "anoacordao",
            "colegiado",
            "linkPesquisaIntegrada",
            "funcaoautortese",
            "autortese",
        ]
        assert call_args["search_fields"] == ["trecho"]
        assert call_args["using_vectors"] is False


@pytest.mark.asyncio
async def test_get_tool_document_content_format():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="teste formato",
        top_documentos=10,
    )
    instance.token = MockObjects.mock_token
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    mock_docs = [
        {
            "id": "1",
            "trecho": "Trecho com\r\nQuebras\nde linha",
            "enunciado": "Enunciado",
            "id_jurisprudencia": "juris-1",
            "numacordao": "100",
            "anoacordao": "2024",
            "colegiado": "Plenário",
            "linkPesquisaIntegrada": "http://link.com/1",
            "funcaoautortese": "relator",
            "autortese": "José Múcio Monteiro",
            "@search.score": 0.85,
        }
    ]

    response_json = json.dumps(
        {"pergunta": "teste", "ano_inicial": None, "ano_final": None, "autor": None}
    )

    with (
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.ChatPromptTemplate"
        ) as mock_prompt_template,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.StrOutputParser"
        ) as mock_parser,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.CognitiveSearch"
        ) as mock_cogs,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=AsyncIterator(mock_docs)
        )
        mock_cogs.return_value = mock_cogs_instance

        juris_tool = JurisprudenciaSelecionadaTool.get_tool(instance)
        result = await juris_tool.ainvoke({})

        doc = result["structuredContent"][0]

        assert "\n" not in doc["page_content"]
        assert "\r" not in doc["page_content"]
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
            "trecho": "Conteúdo de teste para verificar metadados",
            "enunciado": "Enunciado teste",
            "id_jurisprudencia": "juris-789",
            "numacordao": "789",
            "anoacordao": "2024",
            "colegiado": "Segunda Câmara",
            "linkPesquisaIntegrada": "http://example.com",
            "funcaoautortese": "relator",
            "autortese": "Benjamin Zymler",
            "@search.score": 0.99,
        }
    ]

    response_json = json.dumps(
        {"pergunta": "teste", "ano_inicial": None, "ano_final": None, "autor": None}
    )

    with (
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.ChatPromptTemplate"
        ) as mock_prompt_template,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.StrOutputParser"
        ) as mock_parser,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.CognitiveSearch"
        ) as mock_cogs,
        patch("src.core.tools.jurisprudencia_selecionada_tool.CHUNK_SIZE", 500),
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=AsyncIterator(mock_docs)
        )
        mock_cogs.return_value = mock_cogs_instance

        juris_tool = JurisprudenciaSelecionadaTool.get_tool(instance)
        result = await juris_tool.ainvoke({})

        doc = result["structuredContent"][0]
        metadata = doc["metadata"]

        assert "Acórdão 789/2024-Segunda Câmara" in metadata["source"]
        assert "Benjamin Zymler" in metadata["source"]
        assert metadata["link_sistema"] == ""
        assert metadata["link"] == ""
        assert metadata["search_score"] == 0.99
        assert metadata["tamanho_trecho"] == 500
        assert metadata["arquivo_busca"] == "Jurisprudência Selecionada"
        assert metadata["tipo_busca"] == TipoBuscaEnum.BM25.value
        assert metadata["nome_indice"] == NomeIndiceEnum.JURIS.value
        assert metadata["top_k"] == 15


@pytest.mark.asyncio
async def test_get_filtro_uses_current_datetime():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="teste data",
        top_documentos=10,
    )
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    response_json = json.dumps(
        {"pergunta": "teste", "ano_inicial": None, "ano_final": None, "autor": None}
    )

    with (
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.ChatPromptTemplate"
        ) as mock_prompt_template,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.StrOutputParser"
        ) as mock_parser,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        await JurisprudenciaSelecionadaTool.get_filtro(instance)

        call_args = mock_chain.ainvoke.call_args[0][0]
        assert "data_atual" in call_args
        assert "prompt" in call_args
        assert call_args["prompt"] == "teste data"


@pytest.mark.asyncio
async def test_get_tool_multiple_documents_indexing():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="teste múltiplos",
        top_documentos=10,
    )
    instance.token = MockObjects.mock_token
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    mock_docs = [
        {
            "id": f"{i}",
            "trecho": f"Trecho {i}",
            "enunciado": "Enunciado",
            "id_jurisprudencia": f"juris-{i}",
            "numacordao": "999",
            "anoacordao": "2024",
            "colegiado": "Plenário",
            "linkPesquisaIntegrada": f"http://link.com/{i}",
            "funcaoautortese": "relator",
            "autortese": "Augusto Sherman Cavalcanti",
            "@search.score": 0.95 - (i * 0.01),
        }
        for i in range(5)
    ]

    response_json = json.dumps(
        {"pergunta": "teste", "ano_inicial": None, "ano_final": None, "autor": None}
    )

    with (
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.ChatPromptTemplate"
        ) as mock_prompt_template,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.StrOutputParser"
        ) as mock_parser,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.CognitiveSearch"
        ) as mock_cogs,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=AsyncIterator(mock_docs)
        )
        mock_cogs.return_value = mock_cogs_instance

        juris_tool = JurisprudenciaSelecionadaTool.get_tool(instance)
        result = await juris_tool.ainvoke({})

        assert len(result["structuredContent"]) == 5

        for idx, doc in enumerate(result["structuredContent"]):
            assert "_1" in doc["metadata"]["source"]
            assert "_1" in doc["page_content"]
            assert f"Trecho {idx}" in doc["page_content"]


@pytest.mark.asyncio
async def test_get_tool_with_revisor_function():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="teste revisor",
        top_documentos=10,
    )
    instance.token = MockObjects.mock_token
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    mock_docs = [
        {
            "id": "1",
            "trecho": "Trecho teste",
            "enunciado": "Enunciado",
            "id_jurisprudencia": "juris-1",
            "numacordao": "555",
            "anoacordao": "2023",
            "colegiado": "Plenário",
            "linkPesquisaIntegrada": "http://link.com/1",
            "funcaoautortese": "revisor",
            "autortese": "Ana Arraes",
            "@search.score": 0.88,
        }
    ]

    response_json = json.dumps(
        {"pergunta": "teste", "ano_inicial": None, "ano_final": None, "autor": None}
    )

    with (
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.ChatPromptTemplate"
        ) as mock_prompt_template,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.StrOutputParser"
        ) as mock_parser,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.CognitiveSearch"
        ) as mock_cogs,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=AsyncIterator(mock_docs)
        )
        mock_cogs.return_value = mock_cogs_instance

        juris_tool = JurisprudenciaSelecionadaTool.get_tool(instance)
        result = await juris_tool.ainvoke({})

        doc = result["structuredContent"][0]
        assert "Revisor(a) Ministro(a) Ana Arraes" in doc["page_content"]


@pytest.mark.asyncio
async def test_get_filtro_with_callback_set_prompt():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="teste callback",
        top_documentos=10,
    )

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm = MagicMock()
    instance.llm.callbacks = [mock_callback]

    response_json = json.dumps(
        {"pergunta": "teste", "ano_inicial": None, "ano_final": None, "autor": None}
    )

    with (
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.ChatPromptTemplate"
        ) as mock_prompt_template,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.StrOutputParser"
        ) as mock_parser,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        await JurisprudenciaSelecionadaTool.get_filtro(instance)

        mock_callback.set_prompt.assert_called_once()


@pytest.mark.asyncio
async def test_get_tool_return_structure():
    instance = MagicMock()
    instance.chatinput = ChatGptInput(
        prompt_usuario="teste estrutura",
        top_documentos=10,
    )
    instance.token = MockObjects.mock_token
    instance.llm = MagicMock()

    mock_callback = MagicMock()
    mock_callback.set_prompt = MagicMock()
    instance.llm.callbacks = [mock_callback]

    mock_docs = []

    response_json = json.dumps(
        {"pergunta": "teste", "ano_inicial": None, "ano_final": None, "autor": None}
    )

    with (
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.ChatPromptTemplate"
        ) as mock_prompt_template,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.StrOutputParser"
        ) as mock_parser,
        patch(
            "src.core.tools.jurisprudencia_selecionada_tool.CognitiveSearch"
        ) as mock_cogs,
    ):
        mock_template, mock_chain = setup_chain_mocks(instance, response_json)
        mock_prompt_template.from_template.return_value = mock_template

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=AsyncIterator(mock_docs)
        )
        mock_cogs.return_value = mock_cogs_instance

        juris_tool = JurisprudenciaSelecionadaTool.get_tool(instance)
        result = await juris_tool.ainvoke({})

        assert "content" in result
        assert "structuredContent" in result
        assert "isError" in result
        assert isinstance(result["content"], list)
        assert isinstance(result["structuredContent"], list)
        assert isinstance(result["isError"], bool)
        assert result["content"][0]["type"] == "text"
        assert result["content"][0]["annotations"] is None
        assert result["content"][0]["_meta"] is None
