import base64
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest

from src.infrastructure.env import CONTAINER_NAME
from src.service.image_service import (
    binario_to_base64,
    buscar_imagem,
    buscar_imagem_login,
    get_imagem_do_blob,
    image_to_base64,
    merge_pdf_pages_to_single_image,
    salva_imagem_no_blob,
)


@pytest.mark.asyncio
async def test_salva_imagem_no_blob():
    imagens = [base64.b64encode(b"test_image_data_1").decode("utf-8")]

    with (
        patch("src.service.image_service.AzureBlob", autospec=True) as MockAzureBlob,
        patch(
            "src.service.image_service.calcula_hash", new_callable=AsyncMock
        ) as mock_calcula_hash,
        patch("src.service.image_service.CONTAINER_NAME", "container_name"),
    ):
        mock_calcula_hash.return_value = "mocked_hash"
        mock_blob_instance = MockAzureBlob.return_value
        mock_blob_instance.upload_blob = AsyncMock()

        await salva_imagem_no_blob(imagens, container_name=CONTAINER_NAME)

        # Assert upload_blob was called with correct arguments
        mock_blob_instance.upload_blob.assert_called_once_with(
            CONTAINER_NAME,
            data=base64.b64decode(imagens[0]),
            filename="mocked_hash-17.jpg",
        )


@pytest.mark.asyncio
async def test_get_imagem_do_blob():
    id_imagem = "mock_image_id"

    with (
        patch("src.service.image_service.AzureBlob", autospec=True) as MockAzureBlob,
        patch("src.service.image_service.CONTAINER_NAME", "container_name"),
    ):  # Patch here
        mock_blob_instance = MockAzureBlob.return_value
        mock_blob_instance.download_blob = AsyncMock(return_value=b"binary_image_data")

        result = await get_imagem_do_blob(id_imagem, container_name="container_name")

        assert result == b"binary_image_data"
        mock_blob_instance.download_blob.assert_called_once_with(
            "container_name", id_imagem
        )


@pytest.mark.asyncio
async def test_buscar_imagem():
    chat_id = "chat123"
    msg_id = "msg456"
    id_imagem = "img789"
    login = "user_test"
    mensagens_mock = [{"id_imagem": "mocked_image_id"}]

    with (
        patch("src.service.image_service.__create_elastic_search") as mock_create_es,
        patch(
            "src.service.image_service.get_imagem_do_blob", new_callable=AsyncMock
        ) as mock_get_imagem,
    ):
        mock_es_instance = mock_create_es.return_value
        mock_es_instance.buscar_imagem = AsyncMock(return_value=mensagens_mock)
        mock_get_imagem.return_value = b"image_binary_data"

        result = await buscar_imagem(chat_id, msg_id, id_imagem)

        assert result == b"image_binary_data"
        mock_create_es.assert_called_once()
        mock_es_instance.buscar_imagem.assert_called_once_with(
            chat_id=chat_id, msg_id=msg_id, id_imagem=id_imagem
        )
        mock_get_imagem.assert_called_once_with("mocked_image_id")


def test_binario_to_base64():
    binary_data = b"test_binary_data"
    expected_base64 = base64.b64encode(binary_data).decode("utf-8")
    result = binario_to_base64(binary_data)
    assert result == expected_base64


@patch("src.service.image_service.fitz.open")
@patch("src.service.image_service.Image.open")
@patch("src.service.image_service.Image.new")
def test_merge_pdf_pages_to_single_image(
    mock_image_new, mock_image_open, mock_fitz_open
):
    pdf_binary = b"test_pdf_data"
    dpi = 150
    zoom = dpi / 72

    mock_page1 = Mock()
    mock_page2 = Mock()

    mock_pixmap1 = Mock()
    mock_pixmap2 = Mock()

    mock_doc = MagicMock()
    mock_doc.__iter__.return_value = [mock_page1, mock_page2]
    mock_fitz_open.return_value = mock_doc

    mock_page1.get_pixmap.return_value = mock_pixmap1
    mock_page2.get_pixmap.return_value = mock_pixmap2
    mock_pixmap1.tobytes.return_value = b"page1_png_data"
    mock_pixmap2.tobytes.return_value = b"page2_png_data"

    mock_img1 = Mock()
    mock_img2 = Mock()
    mock_img1.size = (100, 150)
    mock_img2.size = (120, 180)
    mock_img1.height = 150
    mock_img2.height = 180
    mock_image_open.side_effect = [mock_img1, mock_img2]

    mock_merged_img = Mock()
    mock_image_new.return_value = mock_merged_img

    result = merge_pdf_pages_to_single_image(pdf_binary, dpi)

    mock_fitz_open.assert_called_once_with(stream=pdf_binary, filetype="pdf")

    mock_page1.get_pixmap.assert_called_once()
    mock_page2.get_pixmap.assert_called_once()

    assert mock_page1.get_pixmap.call_args[1]["matrix"].a == zoom
    assert mock_page1.get_pixmap.call_args[1]["matrix"].d == zoom

    mock_pixmap1.tobytes.assert_called_once_with("png")
    mock_pixmap2.tobytes.assert_called_once_with("png")

    mock_image_new.assert_called_once_with("RGB", (120, 330), color=(255, 255, 255))

    assert mock_merged_img.paste.call_count == 2
    mock_merged_img.paste.assert_any_call(mock_img1, (0, 0))
    mock_merged_img.paste.assert_any_call(mock_img2, (0, 150))

    assert result == mock_merged_img


def test_image_to_base64():
    with patch("src.service.image_service.Image.Image", autospec=True) as MockImage:
        mock_img = MockImage.return_value

        def mock_save(buffer, format):
            buffer.write(b"test_image_data")

        mock_img.save.side_effect = mock_save

        result = image_to_base64(mock_img)

        expected = base64.b64encode(b"test_image_data").decode("utf-8")

        assert result == expected

        mock_img.save.assert_called_once()
        args, kwargs = mock_img.save.call_args
        assert kwargs["format"] == "JPEG"


@pytest.mark.asyncio
async def test_buscar_imagem_login_sucesso_json():
    user_token = "mock_user_token"
    user_name = "usuario_json_test"
    content_type = "application/json"

    # Limpar cache para evitar cache hit
    from src.service.image_service import CACHE_IMAGEM_LOGIN

    CACHE_IMAGEM_LOGIN.clear()

    with (
        patch(
            "src.service.image_service.auth_service.obter_obo_token",
            new_callable=AsyncMock,
        ) as mock_obter_token,
        patch("src.service.image_service.requests.get") as mock_requests_get,
        patch(
            "src.service.image_service.RespostaImagem.preparar_resposta"
        ) as mock_preparar_resposta,
    ):
        mock_obter_token.return_value = "mock_graph_token"

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.content = b"fake_image_bytes"
        mock_requests_get.return_value = mock_response

        mock_preparar_resposta.return_value = {"imagem_base64": "fake_base64"}

        result = await buscar_imagem_login(user_token, user_name, content_type)

        mock_obter_token.assert_called_once_with(
            user_token, scopes=["https://graph.microsoft.com/User.Read"]
        )
        mock_requests_get.assert_called_once_with(
            "https://graph.microsoft.com/v1.0/me/photo/$value",
            headers={"Authorization": "Bearer mock_graph_token"},
            timeout=10,
        )
        mock_preparar_resposta.assert_called_once_with(
            imagem_bytes=b"fake_image_bytes",
            tipo_conteudo=content_type,
            nome_arquivo="avatar",
        )
        assert result == {"imagem_base64": "fake_base64"}


@pytest.mark.asyncio
async def test_buscar_imagem_login_sucesso_image_jpeg():
    user_token = "mock_user_token"
    user_name = "usuario_jpeg_test"
    content_type = "image/jpeg"

    # Limpar cache para evitar cache hit
    from src.service.image_service import CACHE_IMAGEM_LOGIN

    CACHE_IMAGEM_LOGIN.clear()

    with (
        patch(
            "src.service.image_service.auth_service.obter_obo_token",
            new_callable=AsyncMock,
        ) as mock_obter_token,
        patch("src.service.image_service.requests.get") as mock_requests_get,
        patch(
            "src.service.image_service.RespostaImagem.preparar_resposta"
        ) as mock_preparar_resposta,
    ):
        mock_obter_token.return_value = "mock_graph_token"

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.content = b"fake_image_bytes"
        mock_requests_get.return_value = mock_response

        from starlette.responses import StreamingResponse

        mock_streaming = Mock(spec=StreamingResponse)
        mock_preparar_resposta.return_value = mock_streaming

        result = await buscar_imagem_login(user_token, user_name, content_type)

        mock_preparar_resposta.assert_called_once_with(
            imagem_bytes=b"fake_image_bytes",
            tipo_conteudo=content_type,
            nome_arquivo="avatar",
        )
        assert result == mock_streaming


@pytest.mark.asyncio
async def test_buscar_imagem_login_imagem_nao_encontrada():
    user_token = "mock_user_token"
    user_name = "usuario_404_test"

    # Limpar cache para evitar cache hit
    from src.service.image_service import CACHE_IMAGEM_LOGIN

    CACHE_IMAGEM_LOGIN.clear()

    with (
        patch(
            "src.service.image_service.auth_service.obter_obo_token",
            new_callable=AsyncMock,
        ) as mock_obter_token,
        patch("src.service.image_service.requests.get") as mock_requests_get,
    ):
        mock_obter_token.return_value = "mock_graph_token"

        mock_response = Mock()
        mock_response.status_code = 404
        mock_requests_get.return_value = mock_response

        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc_info:
            await buscar_imagem_login(user_token, user_name)

        assert exc_info.value.status_code == 404
        assert exc_info.value.detail == "Nenhuma imagem de avatar encontrada."


@pytest.mark.asyncio
async def test_buscar_imagem_login_erro_graph():
    user_token = "mock_user_token"
    user_name = "usuario_erro_500_test"

    # Limpar cache para evitar cache hit
    from src.service.image_service import CACHE_IMAGEM_LOGIN

    CACHE_IMAGEM_LOGIN.clear()

    with (
        patch(
            "src.service.image_service.auth_service.obter_obo_token",
            new_callable=AsyncMock,
        ) as mock_obter_token,
        patch("src.service.image_service.requests.get") as mock_requests_get,
    ):
        mock_obter_token.return_value = "mock_graph_token"

        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_requests_get.return_value = mock_response

        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc_info:
            await buscar_imagem_login(user_token, user_name)

        assert exc_info.value.status_code == 500
        assert "Erro Graph: Internal Server Error" in exc_info.value.detail
