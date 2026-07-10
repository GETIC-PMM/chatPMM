import hashlib
import tempfile
from unittest.mock import MagicMock

import pytest

from src.util.upload_util import (
    calcula_hash,
    create_spooled_temporary_file,
    parse_item,
    write_data_in_temporary_file,
)


class TestUploadUtil:
    @pytest.mark.asyncio
    async def test_write_data_in_temporary_file_writes_all_data_to_temp_file(self):
        data = MagicMock()
        data.read.side_effect = [b"chunk1", b"chunk2", b""]
        temp_file = MagicMock()

        await write_data_in_temporary_file(data, temp_file)

        data.seek.assert_called_with(0)
        temp_file.write.assert_any_call(b"chunk1")
        temp_file.write.assert_any_call(b"chunk2")
        temp_file.seek.assert_called_with(0)

    @pytest.mark.asyncio
    async def test_create_spooled_temporary_file_creates_and_returns_temp_file(self):
        data = MagicMock()
        data.read.side_effect = [b"chunk1", b"chunk2", b""]

        temp_file = await create_spooled_temporary_file(data)

        assert isinstance(temp_file, tempfile.SpooledTemporaryFile)
        temp_file.seek(0)
        assert temp_file.read() == b"chunk1chunk2"

    @pytest.mark.asyncio
    async def test_calcula_hash_returns_correct_sha256_hash(self):
        data = MagicMock()
        data.read.side_effect = [b"chunk1", b"chunk2", b""]
        data.seek = MagicMock()

        # Define the expected hash
        expected_hash = hashlib.sha256(b"chunk1chunk2").hexdigest()

        result = await calcula_hash(data)

        assert result == expected_hash

    def test_parse_item_parses_item_correctly(self):
        item = {
            "_id": 123,
            "nome": "example",
            "usuario": "user1",
            "st_removido": False,
            "id_pasta_pai": -1,
            "data_criacao": "2023-01-01",
            "st_arquivo": True,
            "tamanho": "1024",
            "tipo_midia": "image",
            "nome_blob": "blob_name",
            "status": "active",
        }

        result = parse_item(item)

        assert result.id == "123"
        assert result.nome == "example"
        assert result.usuario == "user1"
        assert result.st_removido is False
        assert result.id_pasta_pai == -1
        assert result.data_criacao == "2023-01-01"
        assert result.st_arquivo is True
        assert result.tamanho == "1024"
        assert result.tipo_midia == "image"
        assert result.nome_blob == "blob_name"
        assert result.status == "active"
