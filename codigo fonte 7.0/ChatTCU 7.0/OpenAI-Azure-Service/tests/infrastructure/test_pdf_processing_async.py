import asyncio
import logging
from unittest.mock import AsyncMock, MagicMock

import fitz
import pytest
from langchain_core.documents import Document

from src.core.tools.pdf_processing_async import (
    _generate_async,
    clean_text,
    documents_to_text,
    extract_page_pymupdf,
    extract_page_pymupdf_async,
    extract_text_from_response,
    log_memory_usage,
    process_all_pages_parallel_async,
    process_page_async,
)


def test_extract_text_from_response_none_cases():
    assert extract_text_from_response({}) is None
    assert extract_text_from_response({"candidates": []}) is None

    assert extract_text_from_response({"candidates": [{}]}) is None

    assert extract_text_from_response({"candidates": [{"content": {}}]}) is None
    assert (
        extract_text_from_response({"candidates": [{"content": {"parts": []}}]}) is None
    )

    assert (
        extract_text_from_response({"candidates": [{"content": {"parts": "notalist"}}]})
        is None
    )

    assert (
        extract_text_from_response({"candidates": [{"content": {"parts": [123]}}]})
        is None
    )

    assert (
        extract_text_from_response(
            {"candidates": [{"content": {"parts": [{"text": 123}]}}]}
        )
        is None
    )


def test_extract_text_from_response_valid():
    text = "some text"
    response = {"candidates": [{"content": {"parts": [{"text": text}]}}]}
    assert extract_text_from_response(response) == text


@pytest.mark.asyncio
async def test__generate_async_success(monkeypatch):
    client = MagicMock()

    response_mock = MagicMock()
    text_response = "result text"
    response_mock.model_dump.return_value = {
        "candidates": [{"content": {"parts": [{"text": text_response}]}}]
    }
    client.models.generate_content = MagicMock(return_value=response_mock)

    metadata = {"key": "value"}
    b64page = b"dummy pdf bytes"

    doc = await _generate_async(client, b64page, metadata)
    assert isinstance(doc, Document)
    assert doc.page_content == text_response
    assert doc.metadata == metadata


@pytest.mark.asyncio
async def test__generate_async_retry_and_fail(monkeypatch):
    client = MagicMock()

    def raise_exc(*args, **kwargs):
        raise RuntimeError("fail")

    client.models.generate_content = MagicMock(side_effect=raise_exc)

    metadata = {"key": "value"}
    b64page = b"dummy pdf bytes"

    doc = await _generate_async(client, b64page, metadata)
    assert isinstance(doc, Document)
    assert doc.page_content == ""
    assert doc.metadata == metadata


def test_clean_text_various_cases():
    raw = (
        "This    has    multiple   spaces\n"
        "----====****\n"
        "....\n"
        "____\n"
        "----\n"
        "\n\n\n"
        "  line with spaces  "
    )
    cleaned = clean_text(raw)
    assert "\n" in cleaned
    assert "    " not in cleaned
    assert "----" not in cleaned
    assert "____" not in cleaned
    assert "...." not in cleaned
    expected_lines = ["This has multiple spaces", "", "", "", "line with spaces"]
    assert cleaned.strip().split("\n") == expected_lines


def test_documents_to_text_and_gc(monkeypatch):
    doc1 = Document(page_content="text1")
    doc2 = Document(page_content="text2")
    result = documents_to_text([doc1, doc2])
    assert "text1" in result and "text2" in result
    result2 = documents_to_text([123])
    assert "123" in result2


def test_extract_page_pymupdf_invalid_page(tmp_path):
    pdf_path = tmp_path / "test.pdf"
    doc = fitz.open()
    doc.new_page()
    doc.save(str(pdf_path))
    doc.close()

    result = extract_page_pymupdf(str(pdf_path), -1)
    assert result is None

    result = extract_page_pymupdf(str(pdf_path), 2)
    assert result is None


def test_extract_page_pymupdf_valid_page(tmp_path):
    pdf_path = tmp_path / "test.pdf"
    doc = fitz.open()
    doc.new_page()
    doc.save(str(pdf_path))
    doc.close()

    result = extract_page_pymupdf(str(pdf_path), 0)
    assert isinstance(result, bytes)
    assert len(result) > 0


@pytest.mark.asyncio
async def test_extract_page_pymupdf_async(tmp_path):
    pdf_path = tmp_path / "test.pdf"
    doc = fitz.open()
    doc.new_page()
    doc.save(str(pdf_path))
    doc.close()

    result = await extract_page_pymupdf_async(str(pdf_path), 0)
    assert isinstance(result, bytes)
    assert len(result) > 0


@pytest.mark.asyncio
async def test_process_page_async(monkeypatch, tmp_path):
    pdf_path = tmp_path / "test.pdf"
    doc = fitz.open()
    doc.new_page()
    doc.save(str(pdf_path))
    doc.close()

    monkeypatch.setattr(
        "src.core.tools.pdf_processing_async._generate_async",
        AsyncMock(return_value=Document(page_content="content", metadata={})),
    )

    monkeypatch.setattr(
        "src.core.tools.pdf_processing_async.extract_page_pymupdf_async",
        AsyncMock(return_value=b"pdfbytes"),
    )

    client = MagicMock()

    page_number, document = await process_page_async((0, str(pdf_path), {}), client)
    assert page_number == 0
    assert isinstance(document, Document)
    assert document.page_content == "content"


@pytest.mark.asyncio
async def test_process_all_pages_parallel_async(monkeypatch, tmp_path):
    pdf_path = tmp_path / "test.pdf"
    doc = fitz.open()
    for _ in range(5):
        doc.new_page()
    doc.metadata["title"] = "title"
    doc.metadata["author"] = "author"
    doc.metadata["creationDate"] = "date"
    doc.save(str(pdf_path))
    doc.close()

    client = MagicMock()

    monkeypatch.setattr(
        "src.core.tools.pdf_processing_async.process_page_async",
        AsyncMock(side_effect=lambda args, client: asyncio.Future()),
    )

    async def dummy_process_page(args, client):
        return args[0], Document(page_content=f"content {args[0]}", metadata={})

    monkeypatch.setattr(
        "src.core.tools.pdf_processing_async.process_page_async",
        dummy_process_page,
    )

    documents = await process_all_pages_parallel_async(
        client, str(pdf_path), batch_size=2
    )
    assert len(documents) == 5
    for i, doc in enumerate(documents):
        assert isinstance(doc, Document)
        assert doc.page_content == f"content {i}"


def test_log_memory_usage(caplog):
    caplog.set_level(logging.INFO)
    log_memory_usage("testtag")
    assert any("Uso de memória" in rec.message for rec in caplog.records)
