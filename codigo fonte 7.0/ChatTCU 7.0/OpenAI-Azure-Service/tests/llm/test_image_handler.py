import base64
from unittest.mock import AsyncMock, patch

import pytest

from src.domain.llm.tools.image_handler import (
    base64_to_blob_name,
    verifica_mensagem_com_imagem,
    verificar_modelo_com_imagem,
)


@pytest.mark.asyncio
async def test_base64_to_blob_name():
    img_base64 = base64.b64encode(b"test_image_data").decode("utf-8")

    with patch(
        "src.domain.llm.tools.image_handler.calcula_hash", new_callable=AsyncMock
    ) as mock_calcula_hash:
        mock_calcula_hash.return_value = "mocked_hash"

        result = await base64_to_blob_name(img_base64)
        assert result == "mocked_hash-15.jpg"  # Espera o valor mockad


@pytest.mark.asyncio
async def test_verificar_modelo_com_imagem():
    modelo_nome = "test_model"
    with patch(
        "src.domain.llm.tools.image_handler.MODELOS",
        {"test_model": {"inputs": {"image": True}}},
    ):
        result = await verificar_modelo_com_imagem(modelo_nome)
        assert result is not None
        assert result["inputs"]["image"] is True

    with patch("src.domain.llm.tools.image_handler.MODELOS", {}):
        result = await verificar_modelo_com_imagem("non_existent_model")
        assert result is None


@pytest.mark.asyncio
async def test_verifica_mensagem_com_imagem():
    historico = [
        {"content": [{"type": "text", "value": "Hello"}]},
        {"content": [{"type": "image_url", "value": "http://example.com/image.jpg"}]},
    ]
    modelo_nome = "test_model"
    with patch(
        "src.domain.llm.tools.image_handler.MODELOS",
        {"test_model": {"inputs": {"image": True}}},
    ):
        result = await verifica_mensagem_com_imagem(historico, modelo_nome)
        assert result is True

    with patch(
        "src.domain.llm.tools.image_handler.MODELOS",
        {"test_model": {"inputs": {"image": False}}},
    ):
        result = await verifica_mensagem_com_imagem(historico, modelo_nome)
        assert result is False
    historico_no_images = [
        {"content": [{"type": "text", "value": "Hello"}]},
        {"content": [{"type": "text", "value": "World"}]},
    ]
    result = await verifica_mensagem_com_imagem(historico_no_images, modelo_nome)
    assert result is True
