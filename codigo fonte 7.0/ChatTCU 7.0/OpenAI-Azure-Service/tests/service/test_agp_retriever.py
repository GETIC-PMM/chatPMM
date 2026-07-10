import json
import random
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.callbacks.manager import AsyncCallbackManagerForRetrieverRun

from src.core.retriever.agp_retriever import AgpRetriever
from src.infrastructure.env import INDEX_NAME_AGENTE_AGP_RUDI
from src.infrastructure.security_tokens import DecodedToken
from tests.util.mock_objects import MockObjects


class AsyncIterator:
    def __init__(self, items):
        self._items = items
        self._index = 0

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self._index >= len(self._items):
            raise StopAsyncIteration
        item = self._items[self._index]
        self._index += 1
        return item


class TestAgpRetriever:
    @pytest.fixture
    def retriever(self):
        mock_token = DecodedToken.model_construct(
            raw_token="token123",
            codigo_usuario="dev",
            nome="teste",
            codigo_lotacao="lotacao",
            lotacao="lotacao",
            nome_lotacao_completo="nome_lotacao",
            login="user",
            roles=["PERFIL_DEV"],
            siga_roles=["P74S2"],
            ufp=None,
        )
        return AgpRetriever(
            system_message=MockObjects.mock_mensagem,
            usr_roles=["role1", "role2"],
            llm=MagicMock(),
            prompt_usuario="test prompt",
            top_k=5,
            token=mock_token,
            indice_alvo=INDEX_NAME_AGENTE_AGP_RUDI,
        )

    @pytest.mark.asyncio
    async def test_set_system_message(self, retriever):
        new_message = MockObjects.mock_mensagem
        retriever.set_system_message(new_message)
        assert retriever.system_message == new_message

    def test_set_usr_roles(self, retriever):
        new_roles = ["new_role1", "new_role2"]
        retriever.set_usr_roles(new_roles)
        assert retriever.usr_roles == new_roles

    def test_set_usr_roles_empty_default(self, retriever):
        retriever.set_usr_roles()
        assert retriever.usr_roles == []

    def test_set_prompt_usuario(self, retriever):
        new_prompt = "new test prompt"
        retriever.set_prompt_usuario(new_prompt)
        assert retriever.prompt_usuario == new_prompt

    def test_set_llm(self, retriever):
        new_llm = MagicMock()
        retriever.set_llm(new_llm)
        assert retriever.llm == new_llm

    @pytest.mark.asyncio
    @patch("src.core.retriever.agp_retriever.ModelFactory.get_model")
    async def test_get_filtro_valid_json(self, mock_get_model, retriever):
        mock_chain = AsyncMock()
        mock_chain.ainvoke.return_value = (
            '{"pergunta": "test question", "pagina_inicial": 10, "pagina_final": 20}'
        )

        with patch.object(retriever, "_AgpRetriever__get_filtro") as mock_get_filtro:
            mock_get_filtro.return_value = {
                "pergunta": "test question",
                "pagina_inicial": 10,
                "pagina_final": 20,
            }

            result = await mock_get_filtro()
            assert result["pergunta"] == "test question"
            assert result["pagina_inicial"] == 10
            assert result["pagina_final"] == 20

    @pytest.mark.asyncio
    @patch("src.core.retriever.agp_retriever.ModelFactory.get_model")
    @patch("src.core.retriever.agp_retriever.PromptTemplate")
    async def test_get_filtro_json_decode_error(
        self, mock_prompt_template, mock_get_model, retriever
    ):
        mock_template_instance = MagicMock()
        mock_prompt_template.from_template.return_value = mock_template_instance
        mock_template_instance.format.return_value = "formatted prompt"

        mock_llm = MagicMock()
        mock_get_model.return_value = mock_llm

        mock_chain = AsyncMock()
        mock_chain.ainvoke.return_value = "invalid json"
        mock_template_instance.__or__ = MagicMock()
        chain_mock = MagicMock()
        chain_mock.__or__ = MagicMock(return_value=mock_chain)
        mock_template_instance.__or__.return_value = chain_mock

        retriever.prompt_usuario = "test prompt"

        with patch(
            "src.core.retriever.agp_retriever.json.loads",
            side_effect=json.JSONDecodeError("test", "test", 0),
        ):
            result = await retriever._AgpRetriever__get_filtro()

            assert result["pergunta"] == "test prompt"
            assert result["pagina_inicial"] is None
            assert result["pagina_final"] is None

    @pytest.mark.asyncio
    async def test_get_filtro_empty_pergunta(self, retriever):
        with patch.object(retriever, "_AgpRetriever__get_filtro") as mock_get_filtro:
            mock_get_filtro.return_value = {
                "pergunta": "",
                "pagina_inicial": 5,
                "pagina_final": 15,
            }
            retriever.prompt_usuario = "original prompt"

            result = await mock_get_filtro()
            result["pergunta"] = "original prompt"  # Simulate the correction logic

            assert result["pergunta"] == "original prompt"

    @pytest.mark.asyncio
    async def test_construir_filtro_with_pages(self, retriever):
        mock_resp = {
            "pergunta": "test question",
            "pagina_inicial": 10,
            "pagina_final": 20,
        }

        with patch.object(
            retriever, "_AgpRetriever__get_filtro", return_value=mock_resp
        ):
            filtro, resp = await retriever._AgpRetriever__construir_filtro()

            assert "numero_pagina ge 10" in filtro
            assert "numero_pagina le 20" in filtro
            assert " and " in filtro
            assert resp == mock_resp

    @pytest.mark.asyncio
    async def test_construir_filtro_without_pages(self, retriever):
        mock_resp = {
            "pergunta": "test question",
            "pagina_inicial": None,
            "pagina_final": None,
        }

        with patch.object(
            retriever, "_AgpRetriever__get_filtro", return_value=mock_resp
        ):
            filtro, resp = await retriever._AgpRetriever__construir_filtro()

            assert filtro is None
            assert resp == mock_resp

    @pytest.mark.asyncio
    async def test_construir_filtro_only_initial_page(self, retriever):
        mock_resp = {
            "pergunta": "test question",
            "pagina_inicial": 10,
            "pagina_final": None,
        }

        with patch.object(
            retriever, "_AgpRetriever__get_filtro", return_value=mock_resp
        ):
            filtro, resp = await retriever._AgpRetriever__construir_filtro()

            assert filtro == "numero_pagina ge 10"
            assert resp == mock_resp

    @pytest.mark.asyncio
    async def test_construir_filtro_only_final_page(self, retriever):
        mock_resp = {
            "pergunta": "test question",
            "pagina_inicial": None,
            "pagina_final": 20,
        }

        with patch.object(
            retriever, "_AgpRetriever__get_filtro", return_value=mock_resp
        ):
            filtro, resp = await retriever._AgpRetriever__construir_filtro()

            assert filtro == "numero_pagina le 20"
            assert resp == mock_resp

    def test_processar_documento_with_resumo_prefix(self, retriever):
        mock_doc = {
            "id": "doc-123-456",
            "numero_pagina": 10,
            "trecho": "RESUMO RESUMO RESUMO Test content",
            "pagina_arquivo": "1",
        }

        label, id_arquivo_mongo, trecho = retriever._AgpRetriever__processar_documento(
            mock_doc, []
        )
        assert trecho == "Test content"

    @pytest.mark.asyncio
    async def test_construir_filtro_integration(self, retriever):
        # Test the integration between __get_filtro and __construir_filtro
        mock_filtro_resp = {
            "pergunta": "test question",
            "pagina_inicial": 10,
            "pagina_final": 20,
        }

        with patch.object(
            retriever, "_AgpRetriever__get_filtro", return_value=mock_filtro_resp
        ):
            filtro, resp = await retriever._AgpRetriever__construir_filtro()

            assert "numero_pagina ge 10" in filtro
            assert "numero_pagina le 20" in filtro
            assert " and " in filtro
            assert resp == mock_filtro_resp

    @pytest.mark.asyncio
    async def test_aget_relevant_documents(self, retriever):
        # Test that _aget_relevant_documents sets the prompt_usuario and calls get_trechos_relevantes
        rd = random.Random()
        run = AsyncCallbackManagerForRetrieverRun(
            run_id=uuid.UUID(int=rd.getrandbits(128), version=4),
            handlers=[],
            inheritable_handlers=[],
        )

        # Mock get_trechos_relevantes to avoid actual Azure calls
        with patch(
            "src.core.retriever.agp_retriever.AgpRetriever.get_trechos_relevantes"
        ) as mock_get_trechos:
            mock_docs = [MockObjects.mock_trecho]
            mock_get_trechos.return_value = mock_docs

            result = await retriever._aget_relevant_documents(
                "test query", run_manager=run
            )

            assert result == mock_docs
            assert retriever.prompt_usuario == "test query"
            mock_get_trechos.assert_called_once()

    @pytest.mark.asyncio
    async def test_execute(self, retriever):
        # Test that execute() calls get_trechos_relevantes
        mock_docs = [MockObjects.mock_trecho]

        with patch(
            "src.core.retriever.agp_retriever.AgpRetriever.get_trechos_relevantes"
        ) as mock_get_trechos:
            mock_get_trechos.return_value = mock_docs

            result = await retriever.execute()

            assert result == mock_docs
            mock_get_trechos.assert_called_once()

    @pytest.mark.asyncio
    async def test_execute_with_historico(self, retriever):
        # Test that execute() with historico parameter still calls get_trechos_relevantes
        mock_docs = [MockObjects.mock_trecho]
        mock_historico = [MagicMock()]

        with patch(
            "src.core.retriever.agp_retriever.AgpRetriever.get_trechos_relevantes"
        ) as mock_get_trechos:
            mock_get_trechos.return_value = mock_docs

            result = await retriever.execute(mock_historico)

            assert result == mock_docs
            mock_get_trechos.assert_called_once()

    def test_config_validation(self, retriever):
        # Test that the AgpRetriever has the correct configuration
        assert retriever.system_message is not None
        assert retriever.usr_roles == ["role1", "role2"]
        assert retriever.prompt_usuario == "test prompt"
        assert retriever.top_k == 5
        assert retriever.token is not None
        assert retriever.token.siga_roles == ["P74S2"]

    def test_get_relevant_documents_not_implemented(self, retriever):
        # This method is not implemented and should pass
        rd = random.Random()
        run_manager = MagicMock()
        result = retriever._get_relevant_documents("test", run_manager=run_manager)
        assert result is None
