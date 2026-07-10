import pytest
from azure.search.documents.aio import SearchClient
from langchain_openai.embeddings.azure import AzureOpenAIEmbeddings

from src.domain.llm.base.llm_base import LLMBase
from src.infrastructure.mongo.upload_mongo import UploadMongo


class TestRagDocumentos:
    @pytest.fixture
    def _busca_por_id(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(UploadMongo, "busca_por_id", mock)

        yield mock
        mocker.stopall()

    @pytest.fixture
    def _search(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(SearchClient, "search", mock)

        yield mock
        mocker.stopall()

    @pytest.fixture
    def _aembed_query(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(AzureOpenAIEmbeddings, "aembed_query", mock)

        yield mock
        mocker.stopall()

    @pytest.fixture
    def _get_response(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(LLMBase, "_get_response", mock)

        yield mock
        mocker.stopall()

    def test_placeholder(self):
        """Placeholder test - remove after adding real tests."""
        pass
