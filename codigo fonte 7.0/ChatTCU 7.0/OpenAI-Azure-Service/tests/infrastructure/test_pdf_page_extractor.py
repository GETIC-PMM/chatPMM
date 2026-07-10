from unittest.mock import AsyncMock, MagicMock

import fitz
import pytest

from src.core.tools.page_pdf_extractor import (  # ajuste para o nome correto do módulo
    PdfPageExtractor,
)


@pytest.fixture
def extractor():
    return PdfPageExtractor()


def test_clean_json_from_response_removes_code_blocks_and_quotes(extractor):
    input_text = """
    ```json
    {
        "pages": [1, 2, 3],
        "open_intervals": []
    }
    ```
    """
    expected = '{\n        "pages": [1, 2, 3],\n        "open_intervals": []\n    }'
    result = extractor.clean_json_from_response(input_text)
    assert result == expected

    # Test remove generic ``` ... ```
    input_text2 = '```some code``` \'"{"pages": [4]}"\''
    result2 = extractor.clean_json_from_response(input_text2)
    assert result2 == '{"pages": [4]}'


@pytest.mark.asyncio
async def test_extract_page_numbers_from_comment_empty_or_none(extractor):
    client = MagicMock()
    result = await extractor.extract_page_numbers_from_comment(client, "")
    assert result is None

    result = await extractor.extract_page_numbers_from_comment(client, "   ")
    assert result is None


@pytest.mark.asyncio
async def test_extract_page_numbers_from_comment_no_candidates(extractor):
    # Mock client to return response with no candidates
    client = MagicMock()
    response_mock = MagicMock()
    response_mock.candidates = []
    client.models.generate_content = MagicMock(return_value=response_mock)

    result = await extractor.extract_page_numbers_from_comment(client, "some text")
    assert result is None


@pytest.mark.asyncio
async def test_extract_page_numbers_from_comment_valid_pages(extractor):
    client = MagicMock()

    # Simular resposta do LLM com JSON válido
    response_mock = MagicMock()
    candidate_mock = MagicMock()
    candidate_mock.text = """{
        "pages": [2, 4, 5],
        "open_intervals": []
    }"""
    response_mock.candidates = [candidate_mock]
    client.models.generate_content = MagicMock(return_value=response_mock)

    result = await extractor.extract_page_numbers_from_comment(client, "pages 2,4,5")
    assert result == [2, 4, 5]


@pytest.mark.asyncio
async def test_extract_page_numbers_from_comment_with_open_intervals_and_total_pages(
    extractor,
):
    client = MagicMock()

    # Resposta com open_intervals
    response_mock = MagicMock()
    candidate_mock = MagicMock()
    candidate_mock.text = """{
        "pages": [],
        "open_intervals": [3]
    }"""
    response_mock.candidates = [candidate_mock]
    client.models.generate_content = MagicMock(return_value=response_mock)

    # total_pages = 5, open interval from 3 to 5
    result = await extractor.extract_page_numbers_from_comment(
        client, "page 3 and following", total_pages=5
    )
    assert result == [3, 4, 5]


@pytest.mark.asyncio
async def test_extract_page_numbers_from_comment_with_open_intervals_without_total_pages(
    extractor,
):
    client = MagicMock()

    response_mock = MagicMock()
    candidate_mock = MagicMock()
    candidate_mock.text = """{
        "pages": [],
        "open_intervals": [7]
    }"""
    response_mock.candidates = [candidate_mock]
    client.models.generate_content = MagicMock(return_value=response_mock)

    # total_pages=None, should return just [7]
    result = await extractor.extract_page_numbers_from_comment(
        client, "page 7 and following"
    )
    assert result == [7]


@pytest.mark.asyncio
async def test_extract_page_numbers_from_comment_invalid_json_returns_none(extractor):
    client = MagicMock()

    response_mock = MagicMock()
    candidate_mock = MagicMock()
    candidate_mock.text = "not a json"
    response_mock.candidates = [candidate_mock]
    client.models.generate_content = MagicMock(return_value=response_mock)

    result = await extractor.extract_page_numbers_from_comment(client, "some text")
    assert result is None


@pytest.mark.asyncio
async def test_extract_pages_pdf_by_comment_returns_original_if_no_pages(extractor):
    client = MagicMock()
    # Mock extract_page_numbers_from_comment to return None
    extractor.extract_page_numbers_from_comment = AsyncMock(return_value=None)

    # Criar PDF simples em bytes com 2 páginas
    pdf = fitz.open()
    pdf.new_page()
    pdf.new_page()
    pdf_bytes = pdf.tobytes()
    pdf.close()

    result_bytes = await extractor.extract_pages_pdf_by_comment(
        client, pdf_bytes, "no pages"
    )
    assert result_bytes == pdf_bytes


@pytest.mark.asyncio
async def test_extract_pages_pdf_by_comment_returns_filtered_pdf(extractor):
    client = MagicMock()

    # Criar PDF simples com 3 páginas
    pdf = fitz.open()
    for _ in range(3):
        pdf.new_page()
    pdf_bytes = pdf.tobytes()
    pdf.close()

    # Mock para retornar páginas 2 e 3
    extractor.extract_page_numbers_from_comment = AsyncMock(return_value=[2, 3])

    filtered_bytes = await extractor.extract_pages_pdf_by_comment(
        client, pdf_bytes, "pages 2 and 3"
    )

    # Abrir o PDF filtrado e verificar número de páginas
    filtered_pdf = fitz.open(stream=filtered_bytes, filetype="pdf")
    assert filtered_pdf.page_count == 2
    filtered_pdf.close()


@pytest.mark.asyncio
async def test_extract_pages_pdf_by_comment_invalid_pages_ignored(extractor):
    client = MagicMock()

    # Criar PDF com 2 páginas
    pdf = fitz.open()
    for _ in range(2):
        pdf.new_page()
    pdf_bytes = pdf.tobytes()
    pdf.close()

    # Mock para retornar páginas inválidas e válidas
    extractor.extract_page_numbers_from_comment = AsyncMock(return_value=[0, 1, 3, 2])

    filtered_bytes = await extractor.extract_pages_pdf_by_comment(
        client, pdf_bytes, "pages 0,1,2,3"
    )

    filtered_pdf = fitz.open(stream=filtered_bytes, filetype="pdf")
    # Deve conter só páginas 1 e 2 (índices 0 e 1)
    assert filtered_pdf.page_count == 2
    filtered_pdf.close()
