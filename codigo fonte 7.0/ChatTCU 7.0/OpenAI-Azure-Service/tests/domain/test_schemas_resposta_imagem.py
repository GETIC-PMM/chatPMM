import base64

from starlette.responses import StreamingResponse

from src.domain.schemas import ImageBase64Out, RespostaImagem


class TestRespostaImagem:
    def test_resposta_imagem_criacao(self):
        imagem_base64 = "dGVzdF9pbWFnZV9kYXRh"
        resposta = RespostaImagem(imagem_base64=imagem_base64)

        assert resposta.imagem_base64 == imagem_base64

    def test_preparar_resposta_image_jpeg(self):
        imagem_bytes = b"fake_image_data"
        tipo_conteudo = "image/jpeg"
        nome_arquivo = "avatar"

        resultado = RespostaImagem.preparar_resposta(
            imagem_bytes=imagem_bytes,
            tipo_conteudo=tipo_conteudo,
            nome_arquivo=nome_arquivo,
        )

        assert isinstance(resultado, StreamingResponse)
        assert resultado.media_type == "image/jpeg"
        assert "Content-Disposition" in resultado.headers
        assert resultado.headers["Content-Disposition"] == "inline; filename=avatar.jpg"

    def test_preparar_resposta_image_png(self):
        imagem_bytes = b"fake_png_data"
        tipo_conteudo = "image/png"
        nome_arquivo = "teste"

        resultado = RespostaImagem.preparar_resposta(
            imagem_bytes=imagem_bytes,
            tipo_conteudo=tipo_conteudo,
            nome_arquivo=nome_arquivo,
        )

        assert isinstance(resultado, StreamingResponse)
        assert resultado.media_type == "image/png"
        assert resultado.headers["Content-Disposition"] == "inline; filename=teste.png"

    def test_preparar_resposta_image_gif(self):
        imagem_bytes = b"fake_gif_data"
        tipo_conteudo = "image/gif"

        resultado = RespostaImagem.preparar_resposta(
            imagem_bytes=imagem_bytes, tipo_conteudo=tipo_conteudo
        )

        assert isinstance(resultado, StreamingResponse)
        assert resultado.media_type == "image/gif"
        assert resultado.headers["Content-Disposition"] == "inline; filename=imagem.gif"

    def test_preparar_resposta_image_webp(self):
        imagem_bytes = b"fake_webp_data"
        tipo_conteudo = "image/webp"

        resultado = RespostaImagem.preparar_resposta(
            imagem_bytes=imagem_bytes, tipo_conteudo=tipo_conteudo
        )

        assert isinstance(resultado, StreamingResponse)
        assert resultado.media_type == "image/webp"
        assert (
            resultado.headers["Content-Disposition"] == "inline; filename=imagem.webp"
        )

    def test_preparar_resposta_image_svg(self):
        imagem_bytes = b"<svg>fake_svg_data</svg>"
        tipo_conteudo = "image/svg+xml"

        resultado = RespostaImagem.preparar_resposta(
            imagem_bytes=imagem_bytes, tipo_conteudo=tipo_conteudo
        )

        assert isinstance(resultado, StreamingResponse)
        assert resultado.media_type == "image/svg+xml"
        assert resultado.headers["Content-Disposition"] == "inline; filename=imagem.svg"

    def test_preparar_resposta_image_bmp(self):
        imagem_bytes = b"fake_bmp_data"
        tipo_conteudo = "image/bmp"

        resultado = RespostaImagem.preparar_resposta(
            imagem_bytes=imagem_bytes, tipo_conteudo=tipo_conteudo
        )

        assert isinstance(resultado, StreamingResponse)
        assert resultado.media_type == "image/bmp"
        assert resultado.headers["Content-Disposition"] == "inline; filename=imagem.bmp"

    def test_preparar_resposta_image_tiff(self):
        imagem_bytes = b"fake_tiff_data"
        tipo_conteudo = "image/tiff"

        resultado = RespostaImagem.preparar_resposta(
            imagem_bytes=imagem_bytes, tipo_conteudo=tipo_conteudo
        )

        assert isinstance(resultado, StreamingResponse)
        assert resultado.media_type == "image/tiff"
        assert (
            resultado.headers["Content-Disposition"] == "inline; filename=imagem.tiff"
        )

    def test_preparar_resposta_octet_stream(self):
        imagem_bytes = b"fake_binary_data"
        tipo_conteudo = "application/octet-stream"
        nome_arquivo = "download"

        resultado = RespostaImagem.preparar_resposta(
            imagem_bytes=imagem_bytes,
            tipo_conteudo=tipo_conteudo,
            nome_arquivo=nome_arquivo,
        )

        assert isinstance(resultado, StreamingResponse)
        assert resultado.media_type == "application/octet-stream"
        assert (
            resultado.headers["Content-Disposition"] == "inline; filename=download.bin"
        )

    def test_preparar_resposta_application_json(self):
        imagem_bytes = b"fake_image_data"
        tipo_conteudo = "application/json"

        resultado = RespostaImagem.preparar_resposta(
            imagem_bytes=imagem_bytes, tipo_conteudo=tipo_conteudo
        )

        assert isinstance(resultado, ImageBase64Out)
        expected_base64 = base64.b64encode(imagem_bytes).decode("utf-8")
        assert resultado.imagem_base64 == expected_base64

    def test_preparar_resposta_tipo_desconhecido(self):
        imagem_bytes = b"fake_data"
        tipo_conteudo = "application/xml"

        resultado = RespostaImagem.preparar_resposta(
            imagem_bytes=imagem_bytes, tipo_conteudo=tipo_conteudo
        )

        assert isinstance(resultado, ImageBase64Out)
        expected_base64 = base64.b64encode(imagem_bytes).decode("utf-8")
        assert resultado.imagem_base64 == expected_base64

    def test_preparar_resposta_nome_arquivo_padrao(self):
        imagem_bytes = b"fake_data"
        tipo_conteudo = "image/jpeg"

        resultado = RespostaImagem.preparar_resposta(
            imagem_bytes=imagem_bytes, tipo_conteudo=tipo_conteudo
        )

        assert isinstance(resultado, StreamingResponse)
        assert resultado.headers["Content-Disposition"] == "inline; filename=imagem.jpg"

    def test_base64_para_bytes_sem_prefixo(self):
        imagem_bytes_original = b"test_image_data"
        imagem_base64 = base64.b64encode(imagem_bytes_original).decode("utf-8")

        resultado = RespostaImagem.base64_para_bytes(imagem_base64)

        assert resultado == imagem_bytes_original

    def test_base64_para_bytes_com_prefixo_data_uri(self):
        imagem_bytes_original = b"test_image_data"
        imagem_base64 = base64.b64encode(imagem_bytes_original).decode("utf-8")
        imagem_com_prefixo = f"data:image/jpeg;base64,{imagem_base64}"

        resultado = RespostaImagem.base64_para_bytes(imagem_com_prefixo)

        assert resultado == imagem_bytes_original

    def test_base64_para_bytes_com_prefixo_data_uri_png(self):
        imagem_bytes_original = b"test_png_data"
        imagem_base64 = base64.b64encode(imagem_bytes_original).decode("utf-8")
        imagem_com_prefixo = f"data:image/png;base64,{imagem_base64}"

        resultado = RespostaImagem.base64_para_bytes(imagem_com_prefixo)

        assert resultado == imagem_bytes_original

    def test_obter_extensao_por_mime_type_jpeg(self):
        assert RespostaImagem.obter_extensao_por_mime_type("image/jpeg") == ".jpg"

    def test_obter_extensao_por_mime_type_jpg(self):
        assert RespostaImagem.obter_extensao_por_mime_type("image/jpg") == ".jpg"

    def test_obter_extensao_por_mime_type_png(self):
        assert RespostaImagem.obter_extensao_por_mime_type("image/png") == ".png"

    def test_obter_extensao_por_mime_type_gif(self):
        assert RespostaImagem.obter_extensao_por_mime_type("image/gif") == ".gif"

    def test_obter_extensao_por_mime_type_webp(self):
        assert RespostaImagem.obter_extensao_por_mime_type("image/webp") == ".webp"

    def test_obter_extensao_por_mime_type_svg(self):
        assert RespostaImagem.obter_extensao_por_mime_type("image/svg+xml") == ".svg"

    def test_obter_extensao_por_mime_type_bmp(self):
        assert RespostaImagem.obter_extensao_por_mime_type("image/bmp") == ".bmp"

    def test_obter_extensao_por_mime_type_tiff(self):
        assert RespostaImagem.obter_extensao_por_mime_type("image/tiff") == ".tiff"

    def test_obter_extensao_por_mime_type_octet_stream(self):
        assert (
            RespostaImagem.obter_extensao_por_mime_type("application/octet-stream")
            == ".bin"
        )

    def test_obter_extensao_por_mime_type_desconhecido(self):
        assert (
            RespostaImagem.obter_extensao_por_mime_type("application/unknown") == ".bin"
        )

    def test_obter_extensao_por_mime_type_case_insensitive(self):
        assert RespostaImagem.obter_extensao_por_mime_type("IMAGE/JPEG") == ".jpg"
        assert RespostaImagem.obter_extensao_por_mime_type("Image/Png") == ".png"

    def test_preparar_resposta_streaming_response_conteudo(self):
        imagem_bytes = b"test_streaming_data"
        tipo_conteudo = "image/jpeg"

        resultado = RespostaImagem.preparar_resposta(
            imagem_bytes=imagem_bytes, tipo_conteudo=tipo_conteudo
        )

        assert isinstance(resultado, StreamingResponse)
        assert resultado.media_type == "image/jpeg"
        assert "Content-Disposition" in resultado.headers
