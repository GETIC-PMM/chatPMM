import base64
import io
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from PIL import Image

from src.domain.llm.util.util import (
    criar_thumbnail_imagem_em_base64,
    filtrar_imagens_hash_desduplicadas,
    preenche_imagens_b64_trecho_em_lote,
    preenche_imagens_b64_trecho_selecionado,
)
from src.domain.schemas import BlobDownloadEstruturado
from src.domain.trecho import Trecho


class TestCriarThumbnailImagemEmBase64:
    def test_deve_criar_thumbnail_com_sucesso(self):
        imagem_teste = Image.new("RGB", (256, 256), color="red")
        buffer_imagem = io.BytesIO()
        imagem_teste.save(buffer_imagem, format="JPEG")
        bytes_imagem = buffer_imagem.getvalue()

        resultado = criar_thumbnail_imagem_em_base64(bytes_imagem, tamanho=(128, 128))

        assert resultado is not None
        assert isinstance(resultado, str)
        assert len(resultado) > 0

        try:
            base64.b64decode(resultado)
            base64_valido = True
        except Exception:
            base64_valido = False
        assert base64_valido is True

    def test_deve_criar_thumbnail_com_tamanho_customizado(self):
        imagem_teste = Image.new("RGB", (512, 512), color="blue")
        buffer_imagem = io.BytesIO()
        imagem_teste.save(buffer_imagem, format="JPEG")
        bytes_imagem = buffer_imagem.getvalue()

        resultado = criar_thumbnail_imagem_em_base64(bytes_imagem, tamanho=(64, 64))

        assert resultado is not None
        assert isinstance(resultado, str)

        imagem_decodificada = Image.open(
            io.BytesIO(base64.b64decode(resultado.encode("utf-8")))
        )
        assert imagem_decodificada.size[0] <= 64
        assert imagem_decodificada.size[1] <= 64

    def test_deve_retornar_none_quando_imagem_invalida(self):
        bytes_invalidos = b"dados_invalidos_nao_sao_imagem"

        resultado = criar_thumbnail_imagem_em_base64(bytes_invalidos)

        assert resultado is None

    def test_deve_retornar_none_quando_bytes_vazios(self):
        bytes_vazios = b""

        resultado = criar_thumbnail_imagem_em_base64(bytes_vazios)

        assert resultado is None


class TestFiltrarImagensHashDesduplicadas:
    def test_deve_retornar_lista_vazia_quando_nenhum_trecho_tem_imagens(self):
        trechos = [
            Trecho(conteudo="Conteúdo 1"),
            Trecho(conteudo="Conteúdo 2"),
        ]

        resultado = filtrar_imagens_hash_desduplicadas(trechos)

        assert resultado == []

    def test_deve_retornar_hashes_unicos(self):
        trechos = [
            Trecho(conteudo="Conteúdo 1", imagens_hash=["hash1", "hash2"]),
            Trecho(conteudo="Conteúdo 2", imagens_hash=["hash2", "hash3"]),
            Trecho(conteudo="Conteúdo 3", imagens_hash=["hash1", "hash4"]),
        ]

        resultado = filtrar_imagens_hash_desduplicadas(trechos)

        assert len(resultado) == 4
        assert set(resultado) == {"hash1", "hash2", "hash3", "hash4"}

    def test_deve_inicializar_lista_imagens_b64_nos_trechos(self):
        trechos = [
            Trecho(conteudo="Conteúdo 1", imagens_hash=["hash1"]),
            Trecho(conteudo="Conteúdo 2", imagens_hash=["hash2"]),
        ]

        resultado = filtrar_imagens_hash_desduplicadas(trechos)

        assert trechos[0].imagens_b64 == []
        assert trechos[1].imagens_b64 == []
        assert len(resultado) == 2

    def test_deve_lidar_com_lista_vazia_de_trechos(self):
        trechos = []

        resultado = filtrar_imagens_hash_desduplicadas(trechos)

        assert resultado == []


class TestPreencheImagensB64TrechoSelecionado:
    @pytest.mark.asyncio
    async def test_deve_preencher_imagens_b64_com_sucesso(self):
        imagem_teste = Image.new("RGB", (100, 100), color="green")
        buffer_imagem = io.BytesIO()
        imagem_teste.save(buffer_imagem, format="JPEG")
        bytes_imagem = buffer_imagem.getvalue()

        trecho = Trecho(
            conteudo="Conteúdo teste", imagens_hash=["hash1", "hash2"], imagens_b64=[]
        )

        mock_azure_blob = MagicMock()
        mock_azure_blob.download_blob = AsyncMock(return_value=bytes_imagem)

        with patch("src.domain.llm.util.util.AzureBlob", return_value=mock_azure_blob):
            await preenche_imagens_b64_trecho_selecionado(trecho)

        assert len(trecho.imagens_b64) == 2
        assert all(isinstance(img, str) for img in trecho.imagens_b64)
        mock_azure_blob.download_blob.assert_called()

    @pytest.mark.asyncio
    async def test_nao_deve_fazer_nada_quando_nao_ha_imagens_hash(self):
        trecho = Trecho(conteudo="Conteúdo teste", imagens_hash=None)

        mock_azure_blob = MagicMock()
        mock_azure_blob.download_blob = AsyncMock()

        with patch("src.domain.llm.util.util.AzureBlob", return_value=mock_azure_blob):
            await preenche_imagens_b64_trecho_selecionado(trecho)

        mock_azure_blob.download_blob.assert_not_called()

    @pytest.mark.asyncio
    async def test_deve_continuar_quando_erro_ao_buscar_imagem(self):
        trecho = Trecho(
            conteudo="Conteúdo teste", imagens_hash=["hash1", "hash2"], imagens_b64=[]
        )

        mock_azure_blob = MagicMock()
        mock_azure_blob.download_blob = AsyncMock(
            side_effect=Exception("Erro ao buscar blob")
        )

        with patch("src.domain.llm.util.util.AzureBlob", return_value=mock_azure_blob):
            await preenche_imagens_b64_trecho_selecionado(trecho)

        assert mock_azure_blob.download_blob.call_count == 2


class TestPreencheImagensB64TrechoEmLote:
    @pytest.mark.asyncio
    async def test_deve_preencher_imagens_em_lote_com_sucesso(self):
        imagem_teste = Image.new("RGB", (100, 100), color="yellow")
        buffer_imagem = io.BytesIO()
        imagem_teste.save(buffer_imagem, format="JPEG")
        bytes_imagem = buffer_imagem.getvalue()

        trechos = [
            Trecho(conteudo="Conteúdo 1", imagens_hash=["hash1"], imagens_b64=[]),
            Trecho(
                conteudo="Conteúdo 2", imagens_hash=["hash2", "hash3"], imagens_b64=[]
            ),
            Trecho(conteudo="Conteúdo 3", imagens_hash=["hash1"], imagens_b64=[]),
        ]

        blobs_mockados = [
            BlobDownloadEstruturado(nome_arquivo="hash1", data=bytes_imagem),
            BlobDownloadEstruturado(nome_arquivo="hash2", data=bytes_imagem),
            BlobDownloadEstruturado(nome_arquivo="hash3", data=bytes_imagem),
        ]

        mock_azure_blob = MagicMock()
        mock_azure_blob.download_varios_arquivos_blob = AsyncMock(
            return_value=blobs_mockados
        )

        with patch("src.domain.llm.util.util.AzureBlob", return_value=mock_azure_blob):
            await preenche_imagens_b64_trecho_em_lote(trechos)

        assert len(trechos[0].imagens_b64) == 1
        assert len(trechos[1].imagens_b64) == 2
        assert len(trechos[2].imagens_b64) == 1
        assert all(isinstance(img, str) for img in trechos[0].imagens_b64)
        mock_azure_blob.download_varios_arquivos_blob.assert_called_once()

    @pytest.mark.asyncio
    async def test_deve_manter_ordem_das_imagens_nos_trechos(self):
        imagem_teste = Image.new("RGB", (100, 100), color="purple")
        buffer_imagem = io.BytesIO()
        imagem_teste.save(buffer_imagem, format="JPEG")
        bytes_imagem = buffer_imagem.getvalue()

        trechos = [
            Trecho(
                conteudo="Conteúdo 1",
                imagens_hash=["hash1", "hash2", "hash3"],
                imagens_b64=[],
            ),
        ]

        blobs_mockados = [
            BlobDownloadEstruturado(nome_arquivo="hash2", data=bytes_imagem),
            BlobDownloadEstruturado(nome_arquivo="hash1", data=bytes_imagem),
            BlobDownloadEstruturado(nome_arquivo="hash3", data=bytes_imagem),
        ]

        mock_azure_blob = MagicMock()
        mock_azure_blob.download_varios_arquivos_blob = AsyncMock(
            return_value=blobs_mockados
        )

        with patch("src.domain.llm.util.util.AzureBlob", return_value=mock_azure_blob):
            await preenche_imagens_b64_trecho_em_lote(trechos)

        assert len(trechos[0].imagens_b64) == 3
        assert all(img is not None for img in trechos[0].imagens_b64)

    @pytest.mark.asyncio
    async def test_deve_dedupilicar_hashes_antes_de_baixar(self):
        imagem_teste = Image.new("RGB", (100, 100), color="orange")
        buffer_imagem = io.BytesIO()
        imagem_teste.save(buffer_imagem, format="JPEG")
        bytes_imagem = buffer_imagem.getvalue()

        trechos = [
            Trecho(
                conteudo="Conteúdo 1", imagens_hash=["hash1", "hash2"], imagens_b64=[]
            ),
            Trecho(
                conteudo="Conteúdo 2", imagens_hash=["hash1", "hash3"], imagens_b64=[]
            ),
            Trecho(conteudo="Conteúdo 3", imagens_hash=["hash2"], imagens_b64=[]),
        ]

        blobs_mockados = [
            BlobDownloadEstruturado(nome_arquivo="hash1", data=bytes_imagem),
            BlobDownloadEstruturado(nome_arquivo="hash2", data=bytes_imagem),
            BlobDownloadEstruturado(nome_arquivo="hash3", data=bytes_imagem),
        ]

        mock_azure_blob = MagicMock()
        mock_azure_blob.download_varios_arquivos_blob = AsyncMock(
            return_value=blobs_mockados
        )

        with patch("src.domain.llm.util.util.AzureBlob", return_value=mock_azure_blob):
            await preenche_imagens_b64_trecho_em_lote(trechos)

        chamada_args = mock_azure_blob.download_varios_arquivos_blob.call_args
        hashes_solicitados = chamada_args[0][1]
        assert len(set(hashes_solicitados)) == 3
        assert set(hashes_solicitados) == {"hash1", "hash2", "hash3"}
