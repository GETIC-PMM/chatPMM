import io
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.agents.clima.clima_service import (
    baixa_blobs_zip_por_csv_id,
    normaliza_nome_pais,
)

# ============================================================================
# Testes de normaliza_nome_pais - Cobertura Básica
# ============================================================================


class TestClimaServiceCobertura:
    """Testes para clima_service focando em funções puras."""

    def test_normaliza_basico(self):
        """Testa normalização básica."""
        assert normaliza_nome_pais("Brasil") == "brasil"

    def test_normaliza_com_espacos(self):
        """Testa normalização com espaços."""
        assert normaliza_nome_pais("  Brasil  ") == "brasil"

    def test_normaliza_com_acentos(self):
        """Testa remoção de acentos."""
        resultado = normaliza_nome_pais("São Paulo")
        assert "ã" not in resultado

    def test_normaliza_multiplos_espacos(self):
        """Testa conversão de espaços em hífens."""
        resultado = normaliza_nome_pais("Nova Zelândia")
        assert " " not in resultado or "-" in resultado

    def test_normaliza_caracteres_especiais(self):
        """Testa remoção de caracteres especiais."""
        resultado = normaliza_nome_pais("Brasil@#$")
        assert "@" not in resultado

    def test_normaliza_vazio(self):
        """Testa string vazia."""
        assert normaliza_nome_pais("") == ""

    def test_normaliza_maiusculas(self):
        """Testa conversão para minúsculas."""
        assert normaliza_nome_pais("BRASIL").islower()

    def test_normaliza_numeros(self):
        """Testa que números são mantidos."""
        resultado = normaliza_nome_pais("País123")
        assert "123" in resultado


# ============================================================================
# Testes de normaliza_nome_pais - Cobertura Completa
# ============================================================================


class TestClimaServiceCoberturaCompleta:
    """Testes avançados para cobertura 100% de clima_service.py."""

    def test_normaliza_combo_acentos_maiusculas(self):
        """Testa normalização combinada."""
        resultado = normaliza_nome_pais("SÃO PAULO")
        assert resultado.islower()
        assert "ã" not in resultado

    def test_normaliza_hifens_multiplos(self):
        """Testa normalização de hífens múltiplos."""
        resultado = normaliza_nome_pais("Nova--Zelândia")
        assert "--" not in resultado

    def test_normaliza_apenas_acentos(self):
        """Testa remoção apenas de acentos."""
        resultado = normaliza_nome_pais("José")
        assert resultado == "jose"

    def test_normaliza_numeros_e_letras(self):
        """Testa manutenção de números."""
        resultado = normaliza_nome_pais("Zona2Paris")
        assert "2" in resultado
        assert "paris" in resultado

    def test_normaliza_pontuacao(self):
        """Testa remoção de pontuação."""
        resultado = normaliza_nome_pais("Brasil,Test.")
        assert "," not in resultado
        assert "." not in resultado

    def test_normaliza_tabs_newlines(self):
        """Testa com tabs e newlines."""
        resultado = normaliza_nome_pais("Brasil\t\nTest")
        assert "\t" not in resultado
        assert "\n" not in resultado

    def test_normaliza_sublinhado(self):
        """Testa manutenção ou remoção de sublinhado."""
        resultado = normaliza_nome_pais("Brasil_Test")
        # Sublinhado é mantido ou convertido para hífen
        assert "brasil" in resultado.lower()

    def test_normaliza_parenteses(self):
        """Testa remoção de parênteses."""
        resultado = normaliza_nome_pais("Brasil (Test)")
        assert "(" not in resultado
        assert ")" not in resultado

    def test_normaliza_colchetes(self):
        """Testa remoção de colchetes."""
        resultado = normaliza_nome_pais("Brasil [Test]")
        assert "[" not in resultado
        assert "]" not in resultado

    def test_normaliza_aspas(self):
        """Testa remoção de aspas."""
        resultado = normaliza_nome_pais('Brasil "Test"')
        assert '"' not in resultado

    def test_normaliza_apóstrofos(self):
        """Testa com apóstrofos."""
        resultado = normaliza_nome_pais("Brasil's")
        assert "brasil" in resultado.lower()

    def test_normaliza_ampersand(self):
        """Testa remoção de &."""
        resultado = normaliza_nome_pais("Brasil & Test")
        assert "&" not in resultado

    def test_normaliza_barra(self):
        """Testa remoção de barras."""
        resultado = normaliza_nome_pais("Brasil/Test")
        assert "/" not in resultado

    def test_normaliza_pipe(self):
        """Testa remoção de pipe."""
        resultado = normaliza_nome_pais("Brasil|Test")
        assert "|" not in resultado

    def test_normaliza_asterisco(self):
        """Testa remoção de asterisco."""
        resultado = normaliza_nome_pais("Brasil*Test")
        assert "*" not in resultado

    def test_normaliza_interrogacao(self):
        """Testa remoção de interrogação."""
        resultado = normaliza_nome_pais("Brasil?")
        assert "?" not in resultado

    def test_normaliza_exclamacao(self):
        """Testa remoção de exclamação."""
        resultado = normaliza_nome_pais("Brasil!")
        assert "!" not in resultado

    def test_normaliza_porcento(self):
        """Testa remoção de %."""
        resultado = normaliza_nome_pais("Brasil%")
        assert "%" not in resultado

    def test_normaliza_cifrao(self):
        """Testa remoção de $."""
        resultado = normaliza_nome_pais("Brasil$Test")
        assert "$" not in resultado

    def test_normaliza_resultado_consistente(self):
        """Testa que múltiplas chamadas retornam o mesmo."""
        entrada = "SÃO PAULO"
        resultado1 = normaliza_nome_pais(entrada)
        resultado2 = normaliza_nome_pais(entrada)

        assert resultado1 == resultado2

    def test_normaliza_resultado_idempotente(self):
        """Testa idempotência da normalização."""
        entrada = "sao-paulo"
        resultado1 = normaliza_nome_pais(entrada)
        resultado2 = normaliza_nome_pais(resultado1)

        assert resultado1 == resultado2


# ============================================================================
# Testes de baixa_blobs_zip_por_csv_id
# ============================================================================


class TestBaixaBlobsZipPorCsvId:
    """Testes para a função baixa_blobs_zip_por_csv_id."""

    @pytest.mark.asyncio
    async def test_baixa_blobs_zip_com_sucesso(self):
        """Testa download e zipagem de blobs com sucesso."""
        file_id = "test_csv_123.csv"
        container_name = "test-container"

        mock_blobs = [
            "test_csv_123-brasil-F1A-v01.txt",
            "test_csv_123-argentina-F2B-v01.txt",
        ]
        mock_conteudo_1 = b"Conteudo do arquivo 1"
        mock_conteudo_2 = b"Conteudo do arquivo 2"

        with (
            patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class,
        ):
            mock_blob_instance = MagicMock()
            mock_blob_instance.lista_blobs_com_prefixo = AsyncMock(
                return_value=mock_blobs
            )
            mock_blob_instance.download_blob = AsyncMock(
                side_effect=[mock_conteudo_1, mock_conteudo_2]
            )
            mock_blob_class.return_value = mock_blob_instance

            resultado = await baixa_blobs_zip_por_csv_id(file_id, container_name)

            assert resultado is not None
            assert isinstance(resultado, bytes)
            mock_blob_instance.lista_blobs_com_prefixo.assert_awaited_once_with(
                container_name, "test_csv_123-"
            )
            assert mock_blob_instance.download_blob.await_count == 2

    @pytest.mark.asyncio
    async def test_baixa_blobs_zip_nenhum_blob_encontrado(self):
        """Testa quando nenhum blob é encontrado."""
        file_id = "inexistente.csv"
        container_name = "test-container"

        with (
            patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class,
        ):
            mock_blob_instance = MagicMock()
            mock_blob_instance.lista_blobs_com_prefixo = AsyncMock(return_value=[])
            mock_blob_class.return_value = mock_blob_instance

            resultado = await baixa_blobs_zip_por_csv_id(file_id, container_name)

            assert resultado is None
            mock_blob_instance.lista_blobs_com_prefixo.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_baixa_blobs_zip_container_padrao(self):
        """Testa uso do container padrão climate-scanner."""
        file_id = "test.csv"

        mock_blobs = ["test-file1.txt"]
        mock_conteudo = b"test content"

        with (
            patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class,
        ):
            mock_blob_instance = MagicMock()
            mock_blob_instance.lista_blobs_com_prefixo = AsyncMock(
                return_value=mock_blobs
            )
            mock_blob_instance.download_blob = AsyncMock(return_value=mock_conteudo)
            mock_blob_class.return_value = mock_blob_instance

            resultado = await baixa_blobs_zip_por_csv_id(file_id)

            assert resultado is not None
            mock_blob_instance.lista_blobs_com_prefixo.assert_awaited_once_with(
                "climate-scanner", "test-"
            )

    @pytest.mark.asyncio
    async def test_baixa_blobs_zip_file_id_com_extensao(self):
        """Testa com file_id que já possui extensão .csv."""
        file_id = "dados_2024.csv"

        mock_blobs = ["dados_2024-brasil.txt"]
        mock_conteudo = b"dados"

        with (
            patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class,
        ):
            mock_blob_instance = MagicMock()
            mock_blob_instance.lista_blobs_com_prefixo = AsyncMock(
                return_value=mock_blobs
            )
            mock_blob_instance.download_blob = AsyncMock(return_value=mock_conteudo)
            mock_blob_class.return_value = mock_blob_instance

            resultado = await baixa_blobs_zip_por_csv_id(file_id)

            assert resultado is not None
            # Deve remover .csv e adicionar hífen
            mock_blob_instance.lista_blobs_com_prefixo.assert_awaited_once_with(
                "climate-scanner", "dados_2024-"
            )

    @pytest.mark.asyncio
    async def test_baixa_blobs_zip_file_id_sem_extensao(self):
        """Testa com file_id sem extensão."""
        file_id = "relatorio"

        mock_blobs = ["relatorio-file.txt"]
        mock_conteudo = b"relatorio content"

        with (
            patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class,
        ):
            mock_blob_instance = MagicMock()
            mock_blob_instance.lista_blobs_com_prefixo = AsyncMock(
                return_value=mock_blobs
            )
            mock_blob_instance.download_blob = AsyncMock(return_value=mock_conteudo)
            mock_blob_class.return_value = mock_blob_instance

            resultado = await baixa_blobs_zip_por_csv_id(file_id)

            assert resultado is not None
            mock_blob_instance.lista_blobs_com_prefixo.assert_awaited_once_with(
                "climate-scanner", "relatorio-"
            )

    @pytest.mark.asyncio
    async def test_baixa_blobs_zip_blob_com_3_partes(self):
        """Testa processamento de blob com nome em 3 partes (hash-regiao-arquivo)."""
        file_id = "test"
        mock_blobs = ["test-hash123-brasil-dados.txt"]
        mock_conteudo = b"dados"

        with (
            patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class,
        ):
            mock_blob_instance = MagicMock()
            mock_blob_instance.lista_blobs_com_prefixo = AsyncMock(
                return_value=mock_blobs
            )
            mock_blob_instance.download_blob = AsyncMock(return_value=mock_conteudo)
            mock_blob_class.return_value = mock_blob_instance

            resultado = await baixa_blobs_zip_por_csv_id(file_id)

            assert resultado is not None
            # ZIP deve conter arquivo com nome sem o prefixo hash
            zip_buffer = io.BytesIO(resultado)
            with __import__("zipfile").ZipFile(zip_buffer, "r") as zipf:
                nomes = zipf.namelist()
                assert len(nomes) == 1
                # Deve remover as 2 primeiras partes (test-hash123-)
                assert nomes[0] == "brasil-dados.txt"

    @pytest.mark.asyncio
    async def test_baixa_blobs_zip_blob_com_menos_de_3_partes(self):
        """Testa processamento de blob com nome em menos de 3 partes."""
        file_id = "test"
        mock_blobs = ["test-arquivo.txt"]
        mock_conteudo = b"conteudo"

        with (
            patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class,
        ):
            mock_blob_instance = MagicMock()
            mock_blob_instance.lista_blobs_com_prefixo = AsyncMock(
                return_value=mock_blobs
            )
            mock_blob_instance.download_blob = AsyncMock(return_value=mock_conteudo)
            mock_blob_class.return_value = mock_blob_instance

            resultado = await baixa_blobs_zip_por_csv_id(file_id)

            assert resultado is not None
            zip_buffer = io.BytesIO(resultado)
            with __import__("zipfile").ZipFile(zip_buffer, "r") as zipf:
                nomes = zipf.namelist()
                assert len(nomes) == 1
                # Deve manter o nome original quando não tem 3 partes
                assert nomes[0] == "test-arquivo.txt"

    @pytest.mark.asyncio
    async def test_baixa_blobs_zip_arquivo_sem_extensao(self):
        """Testa que arquivo sem extensão recebe .txt automaticamente."""
        file_id = "test"
        mock_blobs = ["test-arquivo-sem-ext"]
        mock_conteudo = b"conteudo"

        with (
            patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class,
        ):
            mock_blob_instance = MagicMock()
            mock_blob_instance.lista_blobs_com_prefixo = AsyncMock(
                return_value=mock_blobs
            )
            mock_blob_instance.download_blob = AsyncMock(return_value=mock_conteudo)
            mock_blob_class.return_value = mock_blob_instance

            resultado = await baixa_blobs_zip_por_csv_id(file_id)

            assert resultado is not None
            zip_buffer = io.BytesIO(resultado)
            with __import__("zipfile").ZipFile(zip_buffer, "r") as zipf:
                nomes = zipf.namelist()
                assert len(nomes) == 1
                # Deve adicionar .txt no final
                assert nomes[0].endswith(".txt")

    @pytest.mark.asyncio
    async def test_baixa_blobs_zip_multiplos_arquivos(self):
        """Testa zipagem de múltiplos arquivos."""
        file_id = "multi"
        mock_blobs = [
            "multi-arquivo1.txt",
            "multi-arquivo2.pdf",
            "multi-arquivo3.json",
        ]
        mock_conteudos = [b"conteudo1", b"conteudo2", b"conteudo3"]

        with (
            patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class,
        ):
            mock_blob_instance = MagicMock()
            mock_blob_instance.lista_blobs_com_prefixo = AsyncMock(
                return_value=mock_blobs
            )
            mock_blob_instance.download_blob = AsyncMock(side_effect=mock_conteudos)
            mock_blob_class.return_value = mock_blob_instance

            resultado = await baixa_blobs_zip_por_csv_id(file_id)

            assert resultado is not None
            zip_buffer = io.BytesIO(resultado)
            with __import__("zipfile").ZipFile(zip_buffer, "r") as zipf:
                nomes = zipf.namelist()
                assert len(nomes) == 3
                # Verifica que todos os arquivos estão no ZIP
                assert any("arquivo1" in n for n in nomes)
                assert any("arquivo2" in n for n in nomes)
                assert any("arquivo3" in n for n in nomes)

    @pytest.mark.asyncio
    async def test_baixa_blobs_zip_arquivo_com_extensao_preservada(self):
        """Testa que arquivos com extensão mantêm sua extensão."""
        file_id = "test"
        mock_blobs = ["test-relatorio.pdf"]
        mock_conteudo = b"pdf content"

        with (
            patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class,
        ):
            mock_blob_instance = MagicMock()
            mock_blob_instance.lista_blobs_com_prefixo = AsyncMock(
                return_value=mock_blobs
            )
            mock_blob_instance.download_blob = AsyncMock(return_value=mock_conteudo)
            mock_blob_class.return_value = mock_blob_instance

            resultado = await baixa_blobs_zip_por_csv_id(file_id)

            assert resultado is not None
            zip_buffer = io.BytesIO(resultado)
            with __import__("zipfile").ZipFile(zip_buffer, "r") as zipf:
                nomes = zipf.namelist()
                assert len(nomes) == 1
                # Deve manter extensão .pdf
                assert nomes[0].endswith(".pdf")
                assert not nomes[0].endswith(".txt")

    @pytest.mark.asyncio
    async def test_baixa_blobs_zip_conteudo_correto(self):
        """Testa que o conteúdo dos arquivos está correto no ZIP."""
        file_id = "content_test"
        mock_blobs = ["content_test-file1.txt"]
        conteudo_esperado = b"Este e o conteudo esperado do arquivo"

        with (
            patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class,
        ):
            mock_blob_instance = MagicMock()
            mock_blob_instance.lista_blobs_com_prefixo = AsyncMock(
                return_value=mock_blobs
            )
            mock_blob_instance.download_blob = AsyncMock(return_value=conteudo_esperado)
            mock_blob_class.return_value = mock_blob_instance

            resultado = await baixa_blobs_zip_por_csv_id(file_id)

            assert resultado is not None
            zip_buffer = io.BytesIO(resultado)
            with __import__("zipfile").ZipFile(zip_buffer, "r") as zipf:
                # Lê o conteúdo do primeiro arquivo no ZIP
                primeiro_arquivo = zipf.namelist()[0]
                conteudo_lido = zipf.read(primeiro_arquivo)
                assert conteudo_lido == conteudo_esperado


# ============================================================================
# Testes de salva_pdf_em_texto_no_blob
# ============================================================================


class TestSalvaPdfEmTextoNoBlob:
    """Testes para a função salva_pdf_em_texto_no_blob."""

    @pytest.mark.asyncio
    async def test_salva_pdf_em_texto_com_sucesso(self):
        """Testa salvamento de PDF em texto no blob com sucesso."""
        from src.core.agents.clima.clima_service import salva_pdf_em_texto_no_blob

        hash_arquivo = "abc123def456"
        pdf_in_text = "Conteudo do PDF extraido em texto."
        container_name = "TestContainer"

        with patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class:
            mock_blob_instance = MagicMock()
            mock_blob_instance.upload_blob = AsyncMock()
            mock_blob_class.return_value = mock_blob_instance

            await salva_pdf_em_texto_no_blob(hash_arquivo, pdf_in_text, container_name)

            mock_blob_instance.upload_blob.assert_awaited_once()
            args, kwargs = mock_blob_instance.upload_blob.call_args
            assert kwargs["filename"] == f"{hash_arquivo}.txt"
            assert kwargs["data"] == pdf_in_text.encode("utf-8")
            # Container deve ser convertido para lowercase
            assert args[0] == container_name.lower()

    @pytest.mark.asyncio
    async def test_salva_pdf_em_texto_container_uppercase(self):
        """Testa que container é convertido para lowercase."""
        from src.core.agents.clima.clima_service import salva_pdf_em_texto_no_blob

        hash_arquivo = "hash123"
        pdf_in_text = "Texto do PDF"
        container_name = "UPPERCASE_CONTAINER"

        with patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class:
            mock_blob_instance = MagicMock()
            mock_blob_instance.upload_blob = AsyncMock()
            mock_blob_class.return_value = mock_blob_instance

            await salva_pdf_em_texto_no_blob(hash_arquivo, pdf_in_text, container_name)

            args, kwargs = mock_blob_instance.upload_blob.call_args
            assert args[0] == "uppercase_container"

    @pytest.mark.asyncio
    async def test_salva_pdf_em_texto_caracteres_especiais(self):
        """Testa salvamento com caracteres especiais no texto."""
        from src.core.agents.clima.clima_service import salva_pdf_em_texto_no_blob

        hash_arquivo = "hash789"
        pdf_in_text = "Texto com acentuação: São Paulo, José, Ação"
        container_name = "test"

        with patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class:
            mock_blob_instance = MagicMock()
            mock_blob_instance.upload_blob = AsyncMock()
            mock_blob_class.return_value = mock_blob_instance

            await salva_pdf_em_texto_no_blob(hash_arquivo, pdf_in_text, container_name)

            args, kwargs = mock_blob_instance.upload_blob.call_args
            # Deve manter encoding UTF-8
            assert isinstance(kwargs["data"], bytes)
            assert "São Paulo".encode("utf-8") in kwargs["data"]


# ============================================================================
# Testes de get_pdf_do_blob
# ============================================================================


class TestGetPdfDoBlob:
    """Testes para a função get_pdf_do_blob."""

    @pytest.mark.asyncio
    async def test_get_pdf_do_blob_com_sucesso(self):
        """Testa recuperação de PDF do blob com sucesso."""
        from src.core.agents.clima.clima_service import get_pdf_do_blob

        hash_arquivo = "hash123.txt"
        container_name = "test-container"
        conteudo_esperado = b"Texto recuperado do blob"

        with patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class:
            mock_blob_instance = MagicMock()
            mock_blob_instance.download_blob = AsyncMock(return_value=conteudo_esperado)
            mock_blob_class.return_value = mock_blob_instance

            resultado = await get_pdf_do_blob(hash_arquivo, container_name)

            assert resultado == conteudo_esperado
            mock_blob_instance.download_blob.assert_awaited_once_with(
                container_name, hash_arquivo
            )

    @pytest.mark.asyncio
    async def test_get_pdf_do_blob_erro_download(self):
        """Testa tratamento de erro ao baixar blob."""
        from src.core.agents.clima.clima_service import get_pdf_do_blob

        hash_arquivo = "hash_inexistente.txt"
        container_name = "test-container"

        with patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class:
            mock_blob_instance = MagicMock()
            mock_blob_instance.download_blob = AsyncMock(
                side_effect=Exception("Blob não encontrado")
            )
            mock_blob_class.return_value = mock_blob_instance

            resultado = await get_pdf_do_blob(hash_arquivo, container_name)

            # Deve retornar None em caso de erro
            assert resultado is None

    @pytest.mark.asyncio
    async def test_get_pdf_do_blob_arquivo_vazio(self):
        """Testa recuperação de blob com conteúdo vazio."""
        from src.core.agents.clima.clima_service import get_pdf_do_blob

        hash_arquivo = "empty.txt"
        container_name = "test"

        with patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class:
            mock_blob_instance = MagicMock()
            mock_blob_instance.download_blob = AsyncMock(return_value=b"")
            mock_blob_class.return_value = mock_blob_instance

            resultado = await get_pdf_do_blob(hash_arquivo, container_name)

            assert resultado == b""


# ============================================================================
# Testes de salva_response_com_versao_azure_blob
# ============================================================================


class TestSalvaResponseComVersaoAzureBlob:
    """Testes para a função salva_response_com_versao_azure_blob."""

    @pytest.mark.asyncio
    async def test_salva_response_primeira_versao(self):
        """Testa salvamento da primeira versão (v01)."""
        from src.core.agents.clima.clima_service import (
            salva_response_com_versao_azure_blob,
        )

        regiao = "Brasil"
        itemcode = "F1A"
        response = "Resposta do assessment"
        csv_id = "dados_2024.csv"
        container_name = "climate-scanner"

        with patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class:
            mock_blob_instance = MagicMock()
            # Nenhum blob existente (primeira versão)
            mock_blob_instance.lista_blobs_com_prefixo = AsyncMock(return_value=[])
            mock_blob_instance.upload_blob = AsyncMock()
            mock_blob_class.return_value = mock_blob_instance

            nome_blob = await salva_response_com_versao_azure_blob(
                regiao, itemcode, response, csv_id, container_name
            )

            # Deve criar versão v01
            assert "v01" in nome_blob
            assert "brasil" in nome_blob  # região normalizada
            assert itemcode in nome_blob
            mock_blob_instance.upload_blob.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_salva_response_incrementa_versao(self):
        """Testa incremento de versão quando já existem blobs."""
        from src.core.agents.clima.clima_service import (
            salva_response_com_versao_azure_blob,
        )

        regiao = "Argentina"
        itemcode = "F2B"
        response = "Nova resposta"
        csv_id = "dados.csv"
        container_name = "test"

        blobs_existentes = [
            "dados-argentina-F2B-v01.txt",
            "dados-argentina-F2B-v02.txt",
        ]

        with patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class:
            mock_blob_instance = MagicMock()
            mock_blob_instance.lista_blobs_com_prefixo = AsyncMock(
                return_value=blobs_existentes
            )
            mock_blob_instance.upload_blob = AsyncMock()
            mock_blob_class.return_value = mock_blob_instance

            nome_blob = await salva_response_com_versao_azure_blob(
                regiao, itemcode, response, csv_id, container_name
            )

            # Deve criar versão v03
            assert "v03" in nome_blob

    @pytest.mark.asyncio
    async def test_salva_response_normaliza_regiao(self):
        """Testa normalização do nome da região."""
        from src.core.agents.clima.clima_service import (
            salva_response_com_versao_azure_blob,
        )

        regiao = "São Paulo"
        itemcode = "G1"
        response = "Resposta"
        csv_id = "test.csv"
        container_name = "test"

        with patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class:
            mock_blob_instance = MagicMock()
            mock_blob_instance.lista_blobs_com_prefixo = AsyncMock(return_value=[])
            mock_blob_instance.upload_blob = AsyncMock()
            mock_blob_class.return_value = mock_blob_instance

            nome_blob = await salva_response_com_versao_azure_blob(
                regiao, itemcode, response, csv_id, container_name
            )

            # Região deve ser normalizada (sem acentos, lowercase, hífens)
            assert "sao-paulo" in nome_blob

    @pytest.mark.asyncio
    async def test_salva_response_remove_extensao_csv_id(self):
        """Testa remoção da extensão .csv do csv_id."""
        from src.core.agents.clima.clima_service import (
            salva_response_com_versao_azure_blob,
        )

        regiao = "Chile"
        itemcode = "A1"
        response = "Resposta"
        csv_id = "relatorio_2024.csv"
        container_name = "test"

        with patch("src.core.agents.clima.clima_service.AzureBlob") as mock_blob_class:
            mock_blob_instance = MagicMock()
            mock_blob_instance.lista_blobs_com_prefixo = AsyncMock(return_value=[])
            mock_blob_instance.upload_blob = AsyncMock()
            mock_blob_class.return_value = mock_blob_instance

            nome_blob = await salva_response_com_versao_azure_blob(
                regiao, itemcode, response, csv_id, container_name
            )

            # Não deve conter .csv duas vezes
            assert nome_blob.count(".csv") == 0
            assert "relatorio_2024" in nome_blob


# ============================================================================
# Testes de extrai_componente_do_itemcode
# ============================================================================


class TestExtraiComponenteDoItemcode:
    """Testes para a função extrai_componente_do_itemcode."""

    def test_extrai_componente_item_code_padrao(self):
        """Testa extração de componente de item code padrão."""
        from src.core.agents.clima.clima_service import extrai_componente_do_itemcode

        assert extrai_componente_do_itemcode("F1A") == "F1"
        assert extrai_componente_do_itemcode("G2B") == "G2"
        assert extrai_componente_do_itemcode("H3C") == "H3"

    def test_extrai_componente_item_code_curto(self):
        """Testa extração quando item code tem menos de 2 caracteres."""
        from src.core.agents.clima.clima_service import extrai_componente_do_itemcode

        assert extrai_componente_do_itemcode("A") == "A"
        assert extrai_componente_do_itemcode("") == ""

    def test_extrai_componente_item_code_longo(self):
        """Testa extração com item code mais longo."""
        from src.core.agents.clima.clima_service import extrai_componente_do_itemcode

        assert extrai_componente_do_itemcode("F1ABCD") == "F1"


# ============================================================================
# Testes de salva_response_com_versao_local
# ============================================================================


class TestSalvaResponseComVersaoLocal:
    """Testes para a função salva_response_com_versao_local."""

    @pytest.mark.asyncio
    async def test_salva_response_local_primeira_versao(self, tmp_path):
        """Testa salvamento local da primeira versão."""
        from src.core.agents.clima.clima_service import salva_response_com_versao_local

        pais = "brasil"
        itemcode = "F1A"
        response = "Resposta do assessment"
        base_path = str(tmp_path)

        caminho = await salva_response_com_versao_local(
            pais, itemcode, response, base_path
        )

        assert caminho is not None
        assert "brasil" in caminho
        assert "F1" in caminho  # componente
        assert "F1A" in caminho  # itemcode
        assert "v01" in caminho

        # Verifica que o arquivo foi criado
        import os

        assert os.path.exists(caminho)

        # Verifica conteúdo
        import aiofiles

        async with aiofiles.open(caminho, "r", encoding="utf-8") as f:
            conteudo = await f.read()
            assert conteudo == response

    @pytest.mark.asyncio
    async def test_salva_response_local_incrementa_versao(self, tmp_path):
        """Testa incremento de versão em salvamento local."""
        from src.core.agents.clima.clima_service import salva_response_com_versao_local

        pais = "argentina"
        itemcode = "G2B"
        response1 = "Primeira resposta"
        response2 = "Segunda resposta"
        base_path = str(tmp_path)

        # Salva primeira versão
        caminho1 = await salva_response_com_versao_local(
            pais, itemcode, response1, base_path
        )
        assert "v01" in caminho1

        # Salva segunda versão
        caminho2 = await salva_response_com_versao_local(
            pais, itemcode, response2, base_path
        )
        assert "v02" in caminho2

        # Ambos os arquivos devem existir
        import os

        assert os.path.exists(caminho1)
        assert os.path.exists(caminho2)


# ============================================================================
# Testes de processar_link
# ============================================================================


class TestProcessarLink:
    """Testes para a função processar_link."""

    @pytest.mark.asyncio
    async def test_processar_link_youtube_com_sucesso(self, decoded_token):
        """Testa processamento de link do YouTube."""
        from src.core.agents.clima.clima_service import processar_link

        link = "https://www.youtube.com/watch?v=VIDEO_ID&feature=share"

        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json = AsyncMock(
            return_value={"transcricao": "Transcrição do vídeo"}
        )

        with patch(
            "src.core.agents.clima.clima_service.aiohttp.ClientSession"
        ) as mock_session_class:
            mock_session = MagicMock()
            mock_session.__aenter__ = AsyncMock(return_value=mock_session)
            mock_session.__aexit__ = AsyncMock()
            mock_session.post = MagicMock()
            mock_session.post.return_value.__aenter__ = AsyncMock(
                return_value=mock_response
            )
            mock_session.post.return_value.__aexit__ = AsyncMock()
            mock_session_class.return_value = mock_session

            resultado = await processar_link(link, decoded_token)

            assert resultado == "Transcrição do vídeo"

    @pytest.mark.asyncio
    async def test_processar_link_nao_youtube(self, decoded_token):
        """Testa processamento de link que não é YouTube."""
        from src.core.agents.clima.clima_service import processar_link

        link = "https://example.com/document.pdf"

        with patch("src.core.agents.clima.clima_service.fetch_pymupdf") as mock_fetch:
            mock_fetch.return_value = "Texto extraído do PDF"

            resultado = await processar_link(link, decoded_token)

            assert resultado == "Texto extraído do PDF"
            mock_fetch.assert_awaited_once_with(link)

    @pytest.mark.asyncio
    async def test_processar_link_youtube_limpa_parametros(self, decoded_token):
        """Testa que link do YouTube é limpo mantendo apenas parâmetro 'v'."""
        from src.core.agents.clima.clima_service import processar_link

        link = "https://www.youtube.com/watch?v=VIDEO_ID&feature=share&t=30s"

        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.json = AsyncMock(
            return_value={"transcricao": "Transcrição válida"}
        )

        with patch(
            "src.core.agents.clima.clima_service.aiohttp.ClientSession"
        ) as mock_session_class:
            mock_session = MagicMock()
            mock_session.__aenter__ = AsyncMock(return_value=mock_session)
            mock_session.__aexit__ = AsyncMock()

            mock_post = MagicMock()
            mock_post.__aenter__ = AsyncMock(return_value=mock_response)
            mock_post.__aexit__ = AsyncMock()
            mock_session.post = MagicMock(return_value=mock_post)
            mock_session_class.return_value = mock_session

            resultado = await processar_link(link, decoded_token)

            assert resultado == "Transcrição válida"
            # Verifica que o parâmetro 'youtube_link' foi passado limpo
            call_params = mock_session.post.call_args[1]["params"]
            assert "v=VIDEO_ID" in call_params["youtube_link"]
            assert "feature" not in call_params["youtube_link"]
            assert "t=" not in call_params["youtube_link"]

    @pytest.mark.asyncio
    async def test_processar_link_pdf_falha_extracao(self, decoded_token):
        """Testa erro quando extração de PDF falha."""
        from src.core.agents.clima.clima_service import processar_link

        link = "https://example.com/document.pdf"

        with patch("src.core.agents.clima.clima_service.fetch_pymupdf") as mock_fetch:
            mock_fetch.return_value = None

            with pytest.raises(ValueError, match="Falha ao extrair texto"):
                await processar_link(link, decoded_token)
