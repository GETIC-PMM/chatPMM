"""
Testes para src/util/tools_util.py
"""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.util.tools_util import TOOLS, search_normas


class TestSearchNormas:
    """Testes para a ferramenta search_normas"""

    @pytest.mark.asyncio
    async def test_search_normas_retorna_json_string(self):
        """Testa se search_normas retorna uma string JSON"""
        with patch("src.util.tools_util.CognitiveSearch") as MockCognitiveSearch:
            # Mock do CognitiveSearch
            mock_cogs_instance = MagicMock()
            MockCognitiveSearch.return_value = mock_cogs_instance

            # Mock do método buscar_trechos_relevantes como async generator
            async def mock_async_generator():
                yield {"trecho": "Trecho 1 da norma"}
                yield {"trecho": "Trecho 2 da norma"}

            mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
                return_value=mock_async_generator()
            )

            # Executa a função usando ainvoke
            resultado = await search_normas.ainvoke(
                {"question": "Qual a norma sobre processos?"}
            )

            # Verifica que o resultado é uma string JSON
            assert isinstance(resultado, str)

            # Verifica que pode fazer parse do JSON
            conteudo = json.loads(resultado)
            assert isinstance(conteudo, str)

            # Verifica que contém os trechos
            assert "Trecho 1 da norma" in conteudo
            assert "Trecho 2 da norma" in conteudo

    @pytest.mark.asyncio
    async def test_search_normas_chama_cognitive_search_com_parametros_corretos(self):
        """Testa se search_normas chama CognitiveSearch com os parâmetros corretos"""
        with patch("src.util.tools_util.CognitiveSearch") as MockCognitiveSearch:
            mock_cogs_instance = MagicMock()
            MockCognitiveSearch.return_value = mock_cogs_instance

            # Mock do async generator vazio
            async def mock_async_generator():
                if False:
                    yield

            mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
                return_value=mock_async_generator()
            )

            question = "Como funciona o processo de licitação?"
            await search_normas.ainvoke({"question": question})

            # Verifica que CognitiveSearch foi instanciado com os parâmetros corretos
            MockCognitiveSearch.assert_called_once()
            call_kwargs = MockCognitiveSearch.call_args.kwargs
            assert call_kwargs["index_name"] == "normas"
            assert call_kwargs["chunk_size"] == 1
            assert call_kwargs["usr_roles"] == []

            # Verifica que buscar_trechos_relevantes foi chamado
            mock_cogs_instance.buscar_trechos_relevantes.assert_called_once()
            call_kwargs = mock_cogs_instance.buscar_trechos_relevantes.call_args.kwargs
            assert call_kwargs["search_text"] == question
            assert call_kwargs["query_type"] == "semantic"
            assert call_kwargs["query_language"] == "pt-br"
            assert call_kwargs["semantic_configuration_name"] == "semantic-normas"
            assert call_kwargs["query_caption"] == "extractive"
            assert call_kwargs["filtro"] is None
            assert call_kwargs["selecao"] == ["trecho"]
            assert call_kwargs["search_fields"] == ["titulo", "trecho"]
            assert call_kwargs["top"] == 3

    @pytest.mark.asyncio
    async def test_search_normas_retorna_vazio_quando_nao_ha_documentos(self):
        """Testa se search_normas retorna JSON vazio quando não há documentos"""
        with patch("src.util.tools_util.CognitiveSearch") as MockCognitiveSearch:
            mock_cogs_instance = MagicMock()
            MockCognitiveSearch.return_value = mock_cogs_instance

            # Mock do async generator vazio
            async def mock_async_generator():
                if False:
                    yield

            mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
                return_value=mock_async_generator()
            )

            resultado = await search_normas.ainvoke({"question": "Norma inexistente"})

            # Verifica que retorna uma string JSON válida
            assert isinstance(resultado, str)
            conteudo = json.loads(resultado)
            assert conteudo == ""

    @pytest.mark.asyncio
    async def test_search_normas_concatena_multiplos_trechos(self):
        """Testa se search_normas concatena múltiplos trechos corretamente"""
        with patch("src.util.tools_util.CognitiveSearch") as MockCognitiveSearch:
            mock_cogs_instance = MagicMock()
            MockCognitiveSearch.return_value = mock_cogs_instance

            # Mock com múltiplos documentos
            async def mock_async_generator():
                yield {"trecho": "Primeiro trecho"}
                yield {"trecho": "Segundo trecho"}
                yield {"trecho": "Terceiro trecho"}

            mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
                return_value=mock_async_generator()
            )

            resultado = await search_normas.ainvoke({"question": "teste"})
            conteudo = json.loads(resultado)

            # Verifica que todos os trechos estão presentes e separados por \n
            assert "Primeiro trecho\n" in conteudo
            assert "Segundo trecho\n" in conteudo
            assert "Terceiro trecho\n" in conteudo

    @pytest.mark.asyncio
    async def test_search_normas_metadata_da_tool(self):
        """Testa se a tool tem os metadados corretos"""
        assert search_normas.name == "search_normas"
        assert "norma" in search_normas.description.lower()
        assert "tcu" in search_normas.description.lower()


class TestToolsModule:
    """Testes para o módulo tools_util"""

    def test_tools_lista_contem_search_normas(self):
        """Testa se TOOLS contém search_normas"""
        assert search_normas in TOOLS

    def test_tools_lista_tem_tamanho_esperado(self):
        """Testa se TOOLS tem o tamanho esperado"""
        assert len(TOOLS) == 1
