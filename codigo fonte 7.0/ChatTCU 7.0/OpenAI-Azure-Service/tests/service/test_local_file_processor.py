"""
Testes para a classe LocalFileProcessor.

Fornece cobertura 100% para processamento de arquivos PDF, DOCX, CSV e XLSX.
Testa estratégias de concorrência, reagrupamento de documentos e manipulação
de erros durante processamento de arquivos.
"""

import io
from tempfile import NamedTemporaryFile
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain.docstore.document import Document

from src.infrastructure.cognitive_search.local_file_processor import (
    LocalFileProcessor,
    LocalFileProcessorAgenteAGP,
)
from src.infrastructure.security_tokens import DecodedToken


class TestLocalFileProcessor:
    """Testes para LocalFileProcessor - processamento de documentos."""

    @pytest.fixture
    def token_teste(self):
        """Token decodificado para testes."""
        return DecodedToken(
            siga_luls="usuario_teste",
            siga_nuls="12345",
            siga_roles=["DESENVOLVEDOR"],
            siga_culs="test",
            siga_clot="test",
            siga_slot="test",
            siga_lot="test",
        )

    @pytest.mark.asyncio
    async def test_carregar_documento_csv(self, mocker):
        """
        Testa carregamento de arquivo CSV.

        Valida se o conteúdo é corretamente extraído e formatado
        como Document do LangChain.
        """
        carregador_mock = MagicMock()
        carregador_mock.load.return_value = [
            MagicMock(page_content="Linha 1"),
            MagicMock(page_content="Linha 2"),
        ]
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.CSVLoader",
            return_value=carregador_mock,
        )

        with NamedTemporaryFile(suffix=".csv") as arquivo_temp:
            arquivo_temp.write("col1,col2\nval1,val2\nval3,val4".encode("utf-8"))
            arquivo_temp.seek(0)
            paginas = (
                await LocalFileProcessor._LocalFileProcessor__load_document_from_csv(
                    arquivo_temp, "teste.csv"
                )
            )

        assert len(paginas) == 1
        assert "Linha 1" in paginas[0].page_content
        assert "Linha 2" in paginas[0].page_content
        assert paginas[0].metadata["source"] == "teste.csv"
        assert paginas[0].metadata["page"] == 1

    @pytest.mark.asyncio
    async def test_carregar_documento_xlsx(self, mocker):
        """
        Testa carregamento de arquivo XLSX (planilha Excel).

        Valida se múltiplas abas são processadas como documentos separados.
        """
        arquivo_excel_mock = MagicMock()
        arquivo_excel_mock.sheet_names = ["Aba1", "Aba2"]
        dataframe_mock = MagicMock()
        dataframe_mock.to_html.return_value = "<html>Dados</html>"

        mocker.patch("pandas.ExcelFile", return_value=arquivo_excel_mock)
        mocker.patch("pandas.read_excel", return_value=dataframe_mock)

        with NamedTemporaryFile(suffix=".xlsx") as arquivo_temp:
            arquivo_temp.write("Conteudo ficticio XLSX".encode("utf-8"))
            arquivo_temp.seek(0)
            paginas = await LocalFileProcessor._LocalFileProcessor__load_document_from_xlsx_as_csv(
                arquivo_temp, "teste.xlsx"
            )

        assert len(paginas) == 2
        assert paginas[0].page_content == "<html>Dados</html>"
        assert paginas[0].metadata["page"] == 1
        assert paginas[1].metadata["page"] == 2

    @pytest.mark.asyncio
    async def test_carregar_documento_pdf_versao_v2(self, mocker, token_teste):
        """
        Testa carregamento de PDF versão v2 com análise de imagens.

        Valida se a versão v2 é chamada por padrão para PDFs.
        """
        carregar_pdf_mock = AsyncMock(return_value=["Página 1", "Página 2"])
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__load_document_from_pdf_bytes_v2",
            carregar_pdf_mock,
        )

        with NamedTemporaryFile(suffix=".pdf") as arquivo_temp:
            arquivo_temp.write("conteudo PDF ficticio".encode("utf-8"))
            arquivo_temp.seek(0)
            paginas = await LocalFileProcessor._LocalFileProcessor__load_document(
                arquivo_temp, "teste.pdf", "pdf", token_teste, prompt="prompt teste"
            )

        assert paginas == ["Página 1", "Página 2"]
        carregar_pdf_mock.assert_called_once_with(
            arquivo_temp, "teste.pdf", prompt="prompt teste", max_concurrent_requests=3
        )

    @pytest.mark.asyncio
    async def test_carregar_documento_pdf_versao_v1(self, mocker, token_teste):
        """
        Testa carregamento de PDF versão v1 sem análise visual.

        Valida se a versão v1 é usada quando especificada.
        """
        carregar_pdf_mock = AsyncMock(return_value=["Página 1"])
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__load_document_from_pdf_bytes",
            carregar_pdf_mock,
        )

        with NamedTemporaryFile(suffix=".pdf") as arquivo_temp:
            arquivo_temp.write("conteudo PDF ficticio".encode("utf-8"))
            arquivo_temp.seek(0)
            paginas = await LocalFileProcessor._LocalFileProcessor__load_document(
                arquivo_temp, "teste.pdf", "pdf", token_teste, versao="v1"
            )

        assert paginas == ["Página 1"]
        carregar_pdf_mock.assert_called_once_with(arquivo_temp, "teste.pdf")

    @pytest.mark.asyncio
    async def test_carregar_documento_csv_rota(self, mocker):
        """
        Testa rota de carregamento CSV via __load_document.

        Valida se o método de roteamento funciona corretamente para CSV.
        """
        carregar_csv_mock = AsyncMock(return_value=["Página 1"])
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__load_document_from_csv",
            carregar_csv_mock,
        )

        with NamedTemporaryFile(suffix=".csv") as arquivo_temp:
            arquivo_temp.write(b"col1,col2\nval1,val2")
            arquivo_temp.seek(0)
            paginas = await LocalFileProcessor._LocalFileProcessor__load_document(
                arquivo_temp, "teste.csv", "csv"
            )

        assert paginas == ["Página 1"]
        carregar_csv_mock.assert_called_once_with(arquivo_temp, "teste.csv")

    @pytest.mark.asyncio
    async def test_carregar_documento_xlsx_rota(self, mocker):
        """
        Testa rota de carregamento XLSX via __load_document.

        Valida se o método de roteamento funciona corretamente para XLSX.
        """
        carregar_xlsx_mock = AsyncMock(return_value=["Página 1", "Página 2"])
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__load_document_from_xlsx_as_csv",
            carregar_xlsx_mock,
        )

        with NamedTemporaryFile(suffix=".xlsx") as arquivo_temp:
            arquivo_temp.write("conteudo XLSX ficticio".encode("utf-8"))
            arquivo_temp.seek(0)
            paginas = await LocalFileProcessor._LocalFileProcessor__load_document(
                arquivo_temp, "teste.xlsx", "xlsx"
            )

        assert paginas == ["Página 1", "Página 2"]
        carregar_xlsx_mock.assert_called_once_with(arquivo_temp, "teste.xlsx")

    @pytest.mark.asyncio
    async def test_carregar_documento_txt_rota(self, mocker):
        """
        Testa rota de carregamento TXT via __load_document.

        Valida se o método de roteamento funciona corretamente para TXT.
        """
        carregar_txt_mock = AsyncMock(
            return_value=[Document(page_content="Texto", metadata={"page": 1})]
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__load_document_from_txt",
            carregar_txt_mock,
        )

        with NamedTemporaryFile(suffix=".txt") as arquivo_temp:
            arquivo_temp.write(b"conteudo de texto")
            arquivo_temp.seek(0)
            resultado = await LocalFileProcessor._LocalFileProcessor__load_document(
                arquivo_temp, "teste.txt", "txt"
            )

        assert len(resultado) == 1
        carregar_txt_mock.assert_called_once_with(arquivo_temp, "teste.txt")

    @pytest.mark.asyncio
    async def test_carregar_documento_extensao_nao_suportada(self):
        """
        Testa comportamento com extensão de arquivo não suportada.

        Valida se retorna None para extensões desconhecidas após adicionar TXT.
        """
        with NamedTemporaryFile(suffix=".unknown") as arquivo_temp:
            arquivo_temp.write("conteudo desconhecido".encode("utf-8"))
            arquivo_temp.seek(0)
            resultado = await LocalFileProcessor._LocalFileProcessor__load_document(
                arquivo_temp, "teste.unknown", "unknown"
            )

        assert resultado is None

    def test_reagrupar_documentos_lista_vazia(self):
        """
        Testa reagrupamento com lista vazia.

        Valida se retorna lista vazia sem erros.
        """
        resultado = LocalFileProcessor.reagrupar_documentos_por_quantidade_de_tokens([])
        assert resultado == []

    def test_reagrupar_documentos_pagina_unica(self):
        """
        Testa reagrupamento com um único documento.

        Valida se preserva metadados e conteúdo de documentos isolados.
        """
        documentos = [
            Document(
                page_content="Conteúdo 1",
                metadata={"page": 1, "page_tokens": 50000, "source": "teste.pdf"},
            )
        ]

        resultado = LocalFileProcessor.reagrupar_documentos_por_quantidade_de_tokens(
            documentos, max_tokens_por_grupo=100000
        )

        assert len(resultado) == 1
        assert resultado[0].page_content == "Conteúdo 1"
        assert resultado[0].metadata["page"] == 1
        assert resultado[0].metadata["page_tokens"] == 50000
        assert resultado[0].metadata["source"] == "teste.pdf"

    def test_reagrupar_documentos_combinar_dentro_limite(self):
        """
        Testa reagrupamento combinando múltiplos documentos dentro do limite.

        Valida se combina corretamente documentos que não excedem o limite.
        """
        documentos = [
            Document(
                page_content="Conteúdo 1",
                metadata={"page": 1, "page_tokens": 40000, "source": "teste.pdf"},
            ),
            Document(
                page_content="Conteúdo 2",
                metadata={"page": 2, "page_tokens": 40000, "source": "teste.pdf"},
            ),
            Document(
                page_content="Conteúdo 3",
                metadata={"page": 3, "page_tokens": 20000, "source": "teste.pdf"},
            ),
        ]

        resultado = LocalFileProcessor.reagrupar_documentos_por_quantidade_de_tokens(
            documentos, max_tokens_por_grupo=100000
        )

        assert len(resultado) == 1
        assert "Conteúdo 1" in resultado[0].page_content
        assert "Conteúdo 2" in resultado[0].page_content
        assert "Conteúdo 3" in resultado[0].page_content
        assert resultado[0].metadata["page"] == 1
        assert resultado[0].metadata["page_tokens"] == 100000

    def test_reagrupar_documentos_multiplos_chunks(self):
        """
        Testa reagrupamento criando múltiplos chunks acima do limite.

        Valida se divide corretamente documentos que excedem o limite.
        """
        documentos = [
            Document(
                page_content=f"Conteúdo {i}",
                metadata={"page": i, "page_tokens": 12500, "source": "teste.pdf"},
            )
            for i in range(1, 21)
        ]

        resultado = LocalFileProcessor.reagrupar_documentos_por_quantidade_de_tokens(
            documentos, max_tokens_por_grupo=100000
        )

        # 20 páginas * 12.5k = 250k total
        # Máximo 100k por chunk -> 3 chunks (100k + 100k + 50k)
        assert len(resultado) == 3
        assert resultado[0].metadata["page"] == 1
        assert resultado[0].metadata["page_tokens"] == 100000
        assert resultado[1].metadata["page"] == 9
        assert resultado[1].metadata["page_tokens"] == 100000
        assert resultado[2].metadata["page"] == 17
        assert resultado[2].metadata["page_tokens"] == 50000

    def test_reagrupar_documentos_preservar_metadados(self):
        """
        Testa que metadados originais são preservados do primeiro documento.

        Valida se mantém metadados da primeira página de cada chunk.
        """
        documentos = [
            Document(
                page_content="Conteúdo 1",
                metadata={
                    "page": 1,
                    "page_tokens": 50000,
                    "source": "doc1.pdf",
                    "autor": "João Silva",
                    "criado": "2026-03-25",
                },
            ),
            Document(
                page_content="Conteúdo 2",
                metadata={
                    "page": 2,
                    "page_tokens": 40000,
                    "source": "doc2.pdf",
                    "autor": "Maria Santos",
                    "criado": "2026-03-26",
                },
            ),
        ]

        resultado = LocalFileProcessor.reagrupar_documentos_por_quantidade_de_tokens(
            documentos, max_tokens_por_grupo=100000
        )

        assert len(resultado) == 1
        # Deve ter metadados da primeira página
        assert resultado[0].metadata["page"] == 1
        assert resultado[0].metadata["source"] == "doc1.pdf"
        assert resultado[0].metadata["autor"] == "João Silva"
        assert resultado[0].metadata["criado"] == "2026-03-25"
        # Mas page_tokens deve ser a soma do chunk
        assert resultado[0].metadata["page_tokens"] == 90000

    def test_reagrupar_documentos_sem_page_tokens(self):
        """
        Testa reagrupamento quando documentos não possuem page_tokens.

        Valida se usa 0 como padrão quando page_tokens está ausente.
        """
        documentos = [
            Document(
                page_content="Conteúdo 1",
                metadata={"page": 1, "source": "teste.pdf"},
            ),
            Document(
                page_content="Conteúdo 2",
                metadata={"page": 2, "source": "teste.pdf"},
            ),
        ]

        resultado = LocalFileProcessor.reagrupar_documentos_por_quantidade_de_tokens(
            documentos, max_tokens_por_grupo=100000
        )

        # Deve combinar todos (cada um tem 0 tokens)
        assert len(resultado) == 1
        assert resultado[0].metadata["page_tokens"] == 0

    def test_reagrupar_documentos_separador_pagina(self):
        """
        Testa que conteúdo de páginas é concatenado com separador.

        Valida se usa newline como separador entre páginas.
        """
        documentos = [
            Document(
                page_content="Conteúdo página 1",
                metadata={"page": 1, "page_tokens": 50000, "source": "teste.pdf"},
            ),
            Document(
                page_content="Conteúdo página 2",
                metadata={"page": 2, "page_tokens": 40000, "source": "teste.pdf"},
            ),
        ]

        resultado = LocalFileProcessor.reagrupar_documentos_por_quantidade_de_tokens(
            documentos, max_tokens_por_grupo=100000
        )

        # Conteúdo deve ser concatenado com newline
        assert resultado[0].page_content == "Conteúdo página 1\nConteúdo página 2"

    def test_reagrupar_documentos_tokens_totais_preservados(self):
        """
        Testa que total de tokens é preservado durante reagrupamento.

        Valida se a soma de tokens entrada = suma de tokens saída.
        """
        documentos = [
            Document(
                page_content=f"Conteúdo {i}",
                metadata={
                    "page": i,
                    "page_tokens": 10000 + i * 100,
                    "source": "teste.pdf",
                },
            )
            for i in range(1, 11)
        ]

        tokens_original = sum(d.metadata["page_tokens"] for d in documentos)

        resultado = LocalFileProcessor.reagrupar_documentos_por_quantidade_de_tokens(
            documentos, max_tokens_por_grupo=50000
        )

        tokens_resultado = sum(r.metadata["page_tokens"] for r in resultado)

        assert tokens_original == tokens_resultado

    def test_reagrupar_documentos_max_tokens_negativo(self):
        """
        Testa que max_tokens negativo é corrigido para padrão.

        Valida se usa 100_000 quando max_tokens_por_grupo < 0.
        """
        documentos = [
            Document(
                page_content="Conteúdo 1",
                metadata={"page": 1, "page_tokens": 50000, "source": "teste.pdf"},
            ),
            Document(
                page_content="Conteúdo 2",
                metadata={"page": 2, "page_tokens": 40000, "source": "teste.pdf"},
            ),
        ]

        resultado = LocalFileProcessor.reagrupar_documentos_por_quantidade_de_tokens(
            documentos, max_tokens_por_grupo=-100
        )

        # Deve usar padrão de 100_000
        assert len(resultado) == 1

    def test_reagrupar_documentos_conteudo_vazio(self):
        """
        Testa reagrupamento com documentos que possuem conteúdo vazio.

        Valida se concatena corretamente mesmo com strings vazias.
        """
        documentos = [
            Document(
                page_content="",
                metadata={"page": 1, "page_tokens": 50000, "source": "teste.pdf"},
            ),
            Document(
                page_content="Conteúdo 2",
                metadata={"page": 2, "page_tokens": 40000, "source": "teste.pdf"},
            ),
        ]

        resultado = LocalFileProcessor.reagrupar_documentos_por_quantidade_de_tokens(
            documentos, max_tokens_por_grupo=100000
        )

        assert len(resultado) == 1
        assert "\nConteúdo 2" in resultado[0].page_content


class TestLocalFileProcessorLoadDocument:
    """Testes para método público load_document."""

    @pytest.mark.asyncio
    async def test_carregar_documento_publico(self, mocker):
        """
        Testa método público load_document.

        Valida se delegação ao método privado funciona corretamente.
        """
        metodo_privado_mock = AsyncMock(return_value=["Página"])
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__load_document",
            metodo_privado_mock,
        )

        with NamedTemporaryFile(suffix=".pdf") as arquivo_temp:
            resultado = await LocalFileProcessor.load_document(
                arquivo_temp, "teste.pdf", "pdf", versao="v1"
            )

        assert resultado == ["Página"]
        metodo_privado_mock.assert_called_once()


class TestLocalFileProcessorProcessarPDF:
    """Testes para processamento de arquivos PDF."""

    @pytest.fixture
    def sumarizador_mock(self):
        """Mock do serviço sumarizador."""
        mock = AsyncMock()
        mock.sumarizar = AsyncMock(return_value="Resumo PDF")
        return mock

    @pytest.mark.asyncio
    async def test_processar_pdf(self, mocker, sumarizador_mock):
        """
        Testa processamento de arquivo PDF.

        Valida se carrega páginas e gera resumo corretamente.
        """
        paginas_mock = [
            Document(
                page_content="Conteúdo 1",
                metadata={"page": 1, "page_tokens": 5000},
            )
        ]
        carregar_doc_mock = AsyncMock(return_value=paginas_mock)
        reagrupar_mock = MagicMock(
            return_value=[
                Document(
                    page_content="Conteúdo agrupado",
                    metadata={"page_tokens": 5000},
                )
            ]
        )

        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__load_document",
            carregar_doc_mock,
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor.reagrupar_documentos_por_quantidade_de_tokens",
            reagrupar_mock,
        )

        with NamedTemporaryFile(suffix=".pdf") as arquivo_temp:
            (
                paginas,
                resumo,
            ) = await LocalFileProcessor._LocalFileProcessor__processar_pdf(
                arquivo_temp, "teste.pdf", sumarizador_mock, None
            )

        assert len(paginas) == 1
        assert resumo == "Resumo PDF"
        sumarizador_mock.sumarizar.assert_called_once()


class TestLocalFileProcessorProcessDocx:
    """Testes para processamento de arquivos DOCX."""

    @pytest.fixture
    def sumarizador_mock(self):
        """Mock do serviço sumarizador."""
        mock = AsyncMock()
        mock.sumarizar = AsyncMock(return_value="Resumo DOCX")
        return mock

    @pytest.mark.asyncio
    async def test_processar_docx(self, mocker, sumarizador_mock):
        """
        Testa processamento de arquivo DOCX.

        Valida se converte para PDF e processa corretamente.
        """
        # Mocks necessários
        conversor_mock = MagicMock()
        conversor_mock.converter = MagicMock(return_value="/caminho/arquivo.pdf")

        paginas_mock = [
            Document(
                page_content="Conteúdo DOCX",
                metadata={"page": 1, "page_tokens": 5000},
            )
        ]

        carregar_doc_mock = AsyncMock(return_value=paginas_mock)
        escrever_arquivo_mock = AsyncMock()
        reagrupar_mock = MagicMock(return_value=paginas_mock)

        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.DocxToPdfConverter",
            return_value=conversor_mock,
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__load_document",
            carregar_doc_mock,
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.write_data_in_temporary_file",
            escrever_arquivo_mock,
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor.reagrupar_documentos_por_quantidade_de_tokens",
            reagrupar_mock,
        )
        mocker.patch("os.unlink")

        with NamedTemporaryFile(suffix=".docx") as arquivo_temp:
            with patch("builtins.open", create=True) as mock_open:
                mock_open.return_value.__enter__.return_value = io.BytesIO(b"PDF")
                (
                    paginas,
                    resumo,
                ) = await LocalFileProcessor._LocalFileProcessor__process_docx(
                    arquivo_temp, "teste.docx", sumarizador_mock, None
                )

        assert len(paginas) == 1
        assert resumo == "Resumo DOCX"


class TestLocalFileProcessorProcess:
    """Testes para método process."""

    @pytest.fixture
    def sumarizador_mock(self):
        """Mock do serviço sumarizador."""
        mock = AsyncMock()
        mock.sumarizar = AsyncMock(return_value="Resumo")
        return mock

    @pytest.mark.asyncio
    async def test_processar_arquivo_bytes_pdf(self, mocker, sumarizador_mock):
        """
        Testa processamento de arquivo PDF via bytes.

        Valida se processa corretamente quando conteudo_bytes não é GabiResponse.
        """
        paginas_mock = [
            Document(
                page_content="Conteúdo PDF",
                metadata={"page": 1, "page_tokens": 5000},
            )
        ]

        metodo_privado_mock = AsyncMock(return_value=(paginas_mock, "Resumo"))
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__process_file",
            metodo_privado_mock,
        )

        paginas, resumo = await LocalFileProcessor.process(
            content_bytes=b"conteudo pdf",
            token=None,
            real_filename="teste.pdf",
            user_filename="teste.pdf",
            extensao="pdf",
        )

        assert len(paginas) == 1
        assert resumo == "Resumo"
        metodo_privado_mock.assert_called_once()

    @pytest.mark.asyncio
    async def test_processar_arquivo_gabi_response(self, mocker):
        """
        Testa processamento quando conteúdo é GabiResponse.

        Valida se cria Document a partir de transcript e summary.
        """
        from src.domain.schemas import GabiResponse

        gabi_response = GabiResponse(
            transcript="Transcrição de áudio",
            summary="Resumo de áudio",
        )

        paginas, resumo = await LocalFileProcessor.process(
            content_bytes=gabi_response,
            token=None,
            real_filename="audio.wav",
            user_filename="audio.wav",
            extensao="wav",
        )

        assert len(paginas) == 1
        assert paginas[0].page_content == "Transcrição de áudio"
        assert resumo == "Resumo de áudio"
        assert paginas[0].metadata["page"] == 1


class TestLocalFileProcessorAgenteAGP:
    """Testes para LocalFileProcessorAgenteAGP."""

    def test_imagem_tamanho_aceitavel_valida(self):
        """
        Testa validação de tamanho de imagem - imagem válida.

        Valida se aceita imagens com área >= min_area.
        """
        from PIL import Image

        # Cria imagem fictícia com tamanho aceitável
        imagem = io.BytesIO()
        img = Image.new("RGB", (50, 50))  # Área = 2500
        img.save(imagem, format="PNG")
        imagem.seek(0)

        resultado = LocalFileProcessorAgenteAGP.imagem_possui_tamanho_aceitavel(
            imagem.getvalue(), min_area=1400
        )

        assert resultado is True

    def test_imagem_tamanho_aceitavel_invalida(self):
        """
        Testa validação de tamanho de imagem - imagem pequena.

        Valida se rejeita imagens com área < min_area.
        """
        from PIL import Image

        # Cria imagem fictícia com tamanho inaceitável
        imagem = io.BytesIO()
        img = Image.new("RGB", (20, 20))  # Área = 400
        img.save(imagem, format="PNG")
        imagem.seek(0)

        resultado = LocalFileProcessorAgenteAGP.imagem_possui_tamanho_aceitavel(
            imagem.getvalue(), min_area=1400
        )

        assert resultado is False

    def test_imagem_tamanho_erro_leitura(self, mocker):
        """
        Testa validação quando há erro ao ler imagem.

        Valida se retorna True (aceita) quando ocorre erro.
        """
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.Image.open",
            side_effect=Exception("Erro ao abrir imagem"),
        )

        resultado = LocalFileProcessorAgenteAGP.imagem_possui_tamanho_aceitavel(
            b"bytes_invalidos", min_area=1400
        )

        assert resultado is True

    def test_imagem_tamanho_aceitavel_custom_min_area(self):
        """
        Testa validação com min_area customizado.

        Valida se respei min_area passado como parâmetro.
        """
        from PIL import Image

        imagem = io.BytesIO()
        img = Image.new("RGB", (50, 50))  # Área = 2500
        img.save(imagem, format="PNG")
        imagem.seek(0)

        resultado = LocalFileProcessorAgenteAGP.imagem_possui_tamanho_aceitavel(
            imagem.getvalue(), min_area=3000
        )

        assert resultado is False


class TestAsyncioComRetryIntegration:
    """Testes para integração de asyncio_com_retry com LocalFileProcessor."""

    @pytest.mark.asyncio
    async def test_asyncio_com_retry_chamado_em_pdf_v2(self, mocker):
        """
        Testa se asyncio_com_retry é chamado ao processar PDF v2.

        Valida se o método __load_document_from_pdf_bytes_v2 invoca
        asyncio_com_retry com os parâmetros corretos.
        """
        asyncio_com_retry_mock = AsyncMock(
            return_value=[Document(page_content="Página 1", metadata={"page": 1})]
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.asyncio_com_retry",
            asyncio_com_retry_mock,
        )

        genai_client_mock = MagicMock()
        genai_client_mock.close = MagicMock()
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.genai.Client",
            return_value=genai_client_mock,
        )

        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.fitz.open"
        )

        with NamedTemporaryFile(suffix=".pdf") as arquivo_temp:
            arquivo_temp.write("conteudo pdf".encode("utf-8"))
            arquivo_temp.seek(0)

            await (
                LocalFileProcessor._LocalFileProcessor__load_document_from_pdf_bytes_v2(
                    arquivo_temp, "teste.pdf"
                )
            )

        asyncio_com_retry_mock.assert_called_once()
        call_args = asyncio_com_retry_mock.call_args
        assert call_args[1]["max_tentativas"] == 3
        assert call_args[1]["delay_inicial"] == 2
        assert call_args[1]["delay_exponencial"] is True
        assert call_args[1]["retornar_excecoes"] is True

    @pytest.mark.asyncio
    async def test_asyncio_com_retry_filtra_excecoes_em_pdf_v2(self, mocker):
        """
        Testa se excecões de asyncio_com_retry são filtradas corretamente.

        Valida se apenas documentos válidos são adicionados à lista
        de páginas quando algumas tarefas falham.
        """
        documentos_validos = [
            Document(
                page_content="Página 1",
                metadata={"page": 1, "page_tokens": 5000},
            ),
            Document(
                page_content="Página 2",
                metadata={"page": 2, "page_tokens": 5000},
            ),
        ]
        exceção = Exception("Erro ao processar página 3")

        asyncio_com_retry_mock = AsyncMock(
            return_value=[
                documentos_validos[0],
                documentos_validos[1],
                exceção,  # Uma tarefa falhou
            ]
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.asyncio_com_retry",
            asyncio_com_retry_mock,
        )

        genai_client_mock = MagicMock()
        genai_client_mock.close = MagicMock()
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.genai.Client",
            return_value=genai_client_mock,
        )

        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.fitz.open"
        )

        with NamedTemporaryFile(suffix=".pdf") as arquivo_temp:
            arquivo_temp.write("conteudo pdf".encode("utf-8"))
            arquivo_temp.seek(0)

            resultado = await LocalFileProcessor._LocalFileProcessor__load_document_from_pdf_bytes_v2(
                arquivo_temp, "teste.pdf"
            )

        # Apenas 2 documentos válidos, exceção descartada
        assert len(resultado) == 2
        assert all(isinstance(doc, Document) for doc in resultado)

    @pytest.mark.asyncio
    async def test_asyncio_com_retry_sucesso_todos_documentos(self, mocker):
        """
        Testa sucesso completo quando todas as tarefas retornam documentos.

        Valida se asyncio_com_retry retorna todos os documentos
        quando nenhuma tarefa falha.
        """
        documentos_esperados = [
            Document(
                page_content="Página 1",
                metadata={"page": 1, "page_tokens": 5000},
            ),
            Document(
                page_content="Página 2",
                metadata={"page": 2, "page_tokens": 5000},
            ),
            Document(
                page_content="Página 3",
                metadata={"page": 3, "page_tokens": 5000},
            ),
        ]

        asyncio_com_retry_mock = AsyncMock(return_value=documentos_esperados)
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.asyncio_com_retry",
            asyncio_com_retry_mock,
        )

        genai_client_mock = MagicMock()
        genai_client_mock.close = MagicMock()
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.genai.Client",
            return_value=genai_client_mock,
        )

        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.fitz.open"
        )

        with NamedTemporaryFile(suffix=".pdf") as arquivo_temp:
            arquivo_temp.write("conteudo pdf".encode("utf-8"))
            arquivo_temp.seek(0)

            resultado = await LocalFileProcessor._LocalFileProcessor__load_document_from_pdf_bytes_v2(
                arquivo_temp, "teste.pdf"
            )

        assert len(resultado) == 3
        assert resultado == documentos_esperados

    @pytest.mark.asyncio
    async def test_asyncio_com_retry_lista_vazia(self, mocker):
        """
        Testa comportamento quando asyncio_com_retry retorna lista vazia.

        Valida se resultado vazio é tratado corretamente.
        """
        asyncio_com_retry_mock = AsyncMock(return_value=[])
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.asyncio_com_retry",
            asyncio_com_retry_mock,
        )

        genai_client_mock = MagicMock()
        genai_client_mock.close = MagicMock()
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.genai.Client",
            return_value=genai_client_mock,
        )

        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.fitz.open"
        )

        with NamedTemporaryFile(suffix=".pdf") as arquivo_temp:
            arquivo_temp.write("conteudo pdf".encode("utf-8"))
            arquivo_temp.seek(0)

            resultado = await LocalFileProcessor._LocalFileProcessor__load_document_from_pdf_bytes_v2(
                arquivo_temp, "teste.pdf"
            )

        assert resultado == []

    @pytest.mark.asyncio
    async def test_asyncio_com_retry_apenas_excecoes(self, mocker):
        """
        Testa quando asyncio_com_retry retorna apenas exceções.

        Valida se todas as exceções são descartadas e resultado é vazio.
        """
        exceções = [
            Exception("Erro 1"),
            Exception("Erro 2"),
            Exception("Erro 3"),
        ]

        asyncio_com_retry_mock = AsyncMock(return_value=exceções)
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.asyncio_com_retry",
            asyncio_com_retry_mock,
        )

        genai_client_mock = MagicMock()
        genai_client_mock.close = MagicMock()
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.genai.Client",
            return_value=genai_client_mock,
        )

        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.fitz.open"
        )

        with NamedTemporaryFile(suffix=".pdf") as arquivo_temp:
            arquivo_temp.write("conteudo pdf".encode("utf-8"))
            arquivo_temp.seek(0)

            resultado = await LocalFileProcessor._LocalFileProcessor__load_document_from_pdf_bytes_v2(
                arquivo_temp, "teste.pdf"
            )

        # Todas exceções descartadas, resultado vazio
        assert resultado == []

    @pytest.mark.asyncio
    async def test_asyncio_com_retry_em_agp_v3(self, mocker):
        """
        Testa se asyncio_com_retry é chamado em __load_document_from_pdf_bytes_v3 (AGP).

        Valida se o método invoca asyncio_com_retry com parâmetros corretos.
        """
        asyncio_com_retry_mock = AsyncMock(
            return_value=[
                Document(
                    page_content="Página 1",
                    metadata={"page": 1, "images_hash": []},
                )
            ]
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.asyncio_com_retry",
            asyncio_com_retry_mock,
        )

        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.fitz.open"
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.ModelFactory.get_model"
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.StoreCachedImagem"
        )

        with NamedTemporaryFile(suffix=".pdf") as arquivo_temp:
            arquivo_temp.write("conteudo pdf".encode("utf-8"))
            arquivo_temp.seek(0)

            resultado = await LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__load_document_from_pdf_bytes_v3(
                arquivo_temp, "teste.pdf", token="token_test"
            )

        asyncio_com_retry_mock.assert_called_once()
        call_args = asyncio_com_retry_mock.call_args
        assert call_args[1]["max_tentativas"] == 3
        assert call_args[1]["delay_inicial"] == 2
        assert call_args[1]["delay_exponencial"] is True
        assert call_args[1]["retornar_excecoes"] is True

    @pytest.mark.asyncio
    async def test_asyncio_com_retry_parametros_consistentes(self, mocker):
        """
        Testa se asyncio_com_retry é chamado com parâmetros consistentes.

        Valida se ambos os métodos (v2 e v3) usam os mesmos parâmetros.
        """
        asyncio_com_retry_mock = AsyncMock(return_value=[])
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.asyncio_com_retry",
            asyncio_com_retry_mock,
        )

        genai_client_mock = MagicMock()
        genai_client_mock.close = MagicMock()
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.genai.Client",
            return_value=genai_client_mock,
        )

        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.fitz.open"
        )

        with NamedTemporaryFile(suffix=".pdf") as arquivo_temp:
            arquivo_temp.write("conteudo pdf".encode("utf-8"))
            arquivo_temp.seek(0)

            # Chama v2
            await (
                LocalFileProcessor._LocalFileProcessor__load_document_from_pdf_bytes_v2(
                    arquivo_temp, "teste.pdf"
                )
            )

            parametros_v2 = asyncio_com_retry_mock.call_args[1]

            asyncio_com_retry_mock.reset_mock()
            arquivo_temp.seek(0)

            # Chama v3
            mocker.patch(
                "src.infrastructure.cognitive_search.local_file_processor.ModelFactory.get_model"
            )
            mocker.patch(
                "src.infrastructure.cognitive_search.local_file_processor.StoreCachedImagem"
            )

            await LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__load_document_from_pdf_bytes_v3(
                arquivo_temp, "teste.pdf", token="token_test"
            )

            parametros_v3 = asyncio_com_retry_mock.call_args[1]

        # Ambos devem usar os mesmos parâmetros de retry
        assert parametros_v2["max_tentativas"] == parametros_v3["max_tentativas"]
        assert parametros_v2["delay_inicial"] == parametros_v3["delay_inicial"]
        assert parametros_v2["delay_exponencial"] == parametros_v3["delay_exponencial"]
        assert parametros_v2["retornar_excecoes"] == parametros_v3["retornar_excecoes"]


class TestLoadDocumentFromPdfBytesV1:
    """Testes para método __load_document_from_pdf_bytes (v1)."""

    @pytest.mark.asyncio
    async def test_load_pdf_v1_com_texto(self, mocker):
        """
        Testa carregamento PDF v1 com páginas contendo texto.

        Valida se extrai texto corretamente usando PyMuPDF.
        """
        # Mock do PyMuPDF
        page_mock = MagicMock()
        page_mock.get_text.return_value = "Conteúdo da página 1"

        pdf_mock = MagicMock()
        pdf_mock.__enter__.return_value = pdf_mock
        pdf_mock.__exit__.return_value = None
        pdf_mock.__len__.return_value = 1
        pdf_mock.load_page.return_value = page_mock

        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.ExtratorBlocoImagem.extrair_imagens_da_pagina",
            return_value=[],
        )
        mocker.patch("fitz.open", return_value=pdf_mock)

        with NamedTemporaryFile(suffix=".pdf") as arquivo_temp:
            arquivo_temp.write(b"PDF content")
            arquivo_temp.seek(0)

            resultado = await LocalFileProcessor._LocalFileProcessor__load_document_from_pdf_bytes(
                arquivo_temp, "teste.pdf"
            )

        assert len(resultado) == 1
        assert resultado[0].page_content == "Conteúdo da página 1"
        assert resultado[0].metadata["source"] == "teste.pdf"
        assert resultado[0].metadata["page"] == 1

    @pytest.mark.asyncio
    async def test_load_pdf_v1_multiplas_paginas(self, mocker):
        """
        Testa carregamento PDF v1 com múltiplas páginas.

        Valida se processa todas as páginas corretamente.
        """
        # Mock do PyMuPDF com 3 páginas
        pages_mock = [
            MagicMock(get_text=MagicMock(return_value=f"Página {i}"))
            for i in range(1, 4)
        ]

        pdf_mock = MagicMock()
        pdf_mock.__enter__.return_value = pdf_mock
        pdf_mock.__exit__.return_value = None
        pdf_mock.__len__.return_value = 3
        pdf_mock.load_page.side_effect = pages_mock

        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.ExtratorBlocoImagem.extrair_imagens_da_pagina",
            return_value=[],
        )
        mocker.patch("fitz.open", return_value=pdf_mock)

        with NamedTemporaryFile(suffix=".pdf") as arquivo_temp:
            arquivo_temp.write(b"PDF content")
            arquivo_temp.seek(0)

            resultado = await LocalFileProcessor._LocalFileProcessor__load_document_from_pdf_bytes(
                arquivo_temp, "teste.pdf"
            )

        assert len(resultado) == 3
        assert resultado[0].page_content == "Página 1"
        assert resultado[1].page_content == "Página 2"
        assert resultado[2].page_content == "Página 3"

    @pytest.mark.asyncio
    async def test_load_pdf_v1_com_imagens(self, mocker):
        """
        Testa carregamento PDF v1 com páginas contendo imagens.

        Valida se detecta imagens nas páginas.
        """
        page_mock = MagicMock()
        page_mock.get_text.return_value = "Texto com imagem"

        pdf_mock = MagicMock()
        pdf_mock.__enter__.return_value = pdf_mock
        pdf_mock.__exit__.return_value = None
        pdf_mock.__len__.return_value = 1
        pdf_mock.load_page.return_value = page_mock

        # Mock com imagens detectadas
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.ExtratorBlocoImagem.extrair_imagens_da_pagina",
            return_value=["img1", "img2"],
        )
        mocker.patch("fitz.open", return_value=pdf_mock)

        with NamedTemporaryFile(suffix=".pdf") as arquivo_temp:
            arquivo_temp.write(b"PDF content")
            arquivo_temp.seek(0)

            resultado = await LocalFileProcessor._LocalFileProcessor__load_document_from_pdf_bytes(
                arquivo_temp, "teste.pdf"
            )

        assert len(resultado) == 1
        assert resultado[0].page_content == "Texto com imagem"

    @pytest.mark.asyncio
    async def test_load_pdf_v1_pagina_vazia(self, mocker):
        """
        Testa carregamento PDF v1 com página sem texto.

        Valida se processa corretamente páginas vazias.
        """
        page_mock = MagicMock()
        page_mock.get_text.return_value = "   "  # Apenas espaços

        pdf_mock = MagicMock()
        pdf_mock.__enter__.return_value = pdf_mock
        pdf_mock.__exit__.return_value = None
        pdf_mock.__len__.return_value = 1
        pdf_mock.load_page.return_value = page_mock

        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.ExtratorBlocoImagem.extrair_imagens_da_pagina",
            return_value=[],
        )
        mocker.patch("fitz.open", return_value=pdf_mock)

        with NamedTemporaryFile(suffix=".pdf") as arquivo_temp:
            arquivo_temp.write(b"PDF content")
            arquivo_temp.seek(0)

            resultado = await LocalFileProcessor._LocalFileProcessor__load_document_from_pdf_bytes(
                arquivo_temp, "teste.pdf"
            )

        assert len(resultado) == 1
        assert resultado[0].page_content.strip() == ""


class TestProcessFileMethod:
    """Testes para método __process_file do LocalFileProcessor."""

    @pytest.mark.asyncio
    async def test_process_file_extensao_pdf(self, mocker):
        """
        Testa __process_file com arquivo PDF.

        Valida se chama __processar_pdf corretamente.
        """
        # Mock do token
        token_mock = MagicMock()
        token_mock.login = "teste_user"

        # Mock do ModelFactory e SumarizadorDocumentoUpload
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.ModelFactory.get_model",
            return_value=MagicMock(),
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.SumarizadorDocumentoUpload",
            return_value=MagicMock(),
        )

        processar_pdf_mock = AsyncMock(
            return_value=(
                [Document(page_content="Teste PDF", metadata={})],
                "Resumo PDF",
            )
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__processar_pdf",
            processar_pdf_mock,
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.write_data_in_temporary_file",
            AsyncMock(),
        )
        mocker.patch("os.unlink")

        pages, resumo = await LocalFileProcessor._LocalFileProcessor__process_file(
            token=token_mock,
            real_filename="teste.pdf",
            extensao="pdf",
            content_bytes=b"content",
            prompt=None,
        )

        assert len(pages) == 1
        assert resumo == "Resumo PDF"
        processar_pdf_mock.assert_called_once()


class TestLocalFileProcessorAgenteAGPProcess:
    """Testes para método process do LocalFileProcessorAgenteAGP."""

    @pytest.mark.asyncio
    async def test_agp_process_com_resumo(self, mocker):
        """
        Testa process do AGP quando há resumo.

        Valida se adiciona resumo aos trechos.
        """
        process_file_mock = AsyncMock(
            return_value=(
                [Document(page_content="Conteúdo", metadata={})],
                "Resumo do documento",
            )
        )
        text_spliter_mock = AsyncMock(
            return_value=[Document(page_content="Trecho 1", metadata={})]
        )
        create_section_mock = AsyncMock(return_value=[{"id": "1"}])
        populate_index_mock = AsyncMock()

        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__process_file",
            process_file_mock,
        )

        await LocalFileProcessorAgenteAGP.process(
            content_bytes=b"test",
            token="token",
            real_filename="test.pdf",
            user_filename="user.pdf",
            extensao="pdf",
            fn_text_spliter=text_spliter_mock,
            fn_create_section=create_section_mock,
            fn_populate_index=populate_index_mock,
        )

        # Verifica que resumo foi adicionado
        call_args = create_section_mock.call_args[1]
        trechos = call_args["trechos"]
        assert len(trechos) == 2  # 1 trecho + 1 resumo
        assert "RESUMO RESUMO RESUMO" in trechos[1].page_content
        populate_index_mock.assert_called_once()

    @pytest.mark.asyncio
    async def test_agp_process_sem_resumo(self, mocker):
        """
        Testa process do AGP quando não há resumo.

        Valida se não adiciona documento de resumo.
        """
        process_file_mock = AsyncMock(
            return_value=(
                [Document(page_content="Conteúdo", metadata={})],
                None,  # Sem resumo
            )
        )
        text_spliter_mock = AsyncMock(
            return_value=[Document(page_content="Trecho 1", metadata={})]
        )
        create_section_mock = AsyncMock(return_value=[{"id": "1"}])
        populate_index_mock = AsyncMock()

        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__process_file",
            process_file_mock,
        )

        await LocalFileProcessorAgenteAGP.process(
            content_bytes=b"test",
            token="token",
            real_filename="test.pdf",
            user_filename="user.pdf",
            extensao="pdf",
            fn_text_spliter=text_spliter_mock,
            fn_create_section=create_section_mock,
            fn_populate_index=populate_index_mock,
        )

        # Verifica que apenas 1 trecho foi passado (sem resumo)
        call_args = create_section_mock.call_args[1]
        trechos = call_args["trechos"]
        assert len(trechos) == 1


class TestAGPProcessFileMethod:
    """Testes para método __process_file do LocalFileProcessorAgenteAGP."""

    @pytest.mark.asyncio
    async def test_agp_process_file_pdf(self, mocker):
        """
        Testa __process_file AGP com PDF.

        Valida se processa PDF e retorna resumo padrão AGP.
        """
        load_document_mock = AsyncMock(
            return_value=[Document(page_content="Teste", metadata={})]
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__load_document",
            load_document_mock,
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.write_data_in_temporary_file",
            AsyncMock(),
        )
        mocker.patch("os.unlink")

        (
            pages,
            resumo,
        ) = await LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__process_file(
            token="token",
            real_filename="teste.pdf",
            extensao="pdf",
            content_bytes=b"content",
            prompt=None,
        )

        assert len(pages) == 1
        assert resumo == "Sem uso para AGP."


class TestProcessFileNonPDF:
    """Testes para __process_file com arquivos não-PDF."""

    @pytest.mark.asyncio
    async def test_process_file_extensao_docx(self, mocker):
        """
        Testa __process_file com arquivo DOCX.

        Valida se chama __process_docx corretamente.
        """
        # Mock do token
        token_mock = MagicMock()
        token_mock.login = "teste_user"

        # Mock do ModelFactory e SumarizadorDocumentoUpload
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.ModelFactory.get_model",
            return_value=MagicMock(),
        )

        sumarizador_mock = MagicMock()
        sumarizador_mock.sumarizar = AsyncMock(return_value="Resumo DOCX")
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.SumarizadorDocumentoUpload",
            return_value=sumarizador_mock,
        )

        process_docx_mock = AsyncMock(
            return_value=(
                [Document(page_content="Teste DOCX", metadata={})],
                "Resumo DOCX",
            )
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__process_docx",
            process_docx_mock,
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.write_data_in_temporary_file",
            AsyncMock(),
        )
        mocker.patch("os.unlink")

        pages, resumo = await LocalFileProcessor._LocalFileProcessor__process_file(
            token=token_mock,
            real_filename="teste.docx",
            extensao="docx",
            content_bytes=b"content",
            prompt=None,
        )

        assert len(pages) == 1
        assert resumo == "Resumo DOCX"
        process_docx_mock.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_file_outra_extensao(self, mocker):
        """
        Testa __process_file com outras extensões (CSV, XLSX, etc).

        Valida se chama __load_document. Para CSV/XLSX, resumo permanece None
        pois apenas DOCX e PDF geram resumo no código atual.
        """
        # Mock do token
        token_mock = MagicMock()
        token_mock.login = "teste_user"

        # Mock do ModelFactory e SumarizadorDocumentoUpload
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.ModelFactory.get_model",
            return_value=MagicMock(),
        )

        sumarizador_mock = MagicMock()
        sumarizador_mock.sumarizar = AsyncMock(return_value="Resumo CSV")
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.SumarizadorDocumentoUpload",
            return_value=sumarizador_mock,
        )

        load_document_mock = AsyncMock(
            return_value=[Document(page_content="Teste CSV", metadata={})]
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__load_document",
            load_document_mock,
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.write_data_in_temporary_file",
            AsyncMock(),
        )
        mocker.patch("os.unlink")

        pages, resumo = await LocalFileProcessor._LocalFileProcessor__process_file(
            token=token_mock,
            real_filename="teste.csv",
            extensao="csv",
            content_bytes=b"content",
            prompt=None,
        )

        assert len(pages) == 1
        # Para CSV/XLSX, resumo é None (apenas DOCX/PDF geram resumo)
        assert resumo is None
        load_document_mock.assert_called_once()
        # Sumarizador não é chamado para CSV/XLSX
        sumarizador_mock.sumarizar.assert_not_called()


class TestAGPLoadDocumentMethods:
    """Testes para métodos __load_document do AGP."""

    @pytest.mark.asyncio
    async def test_agp_load_document_from_csv(self, mocker):
        """
        Testa __load_document_from_csv do AGP.

        Valida se carrega CSV corretamente.
        """
        carregador_mock = MagicMock()
        carregador_mock.load.return_value = [
            MagicMock(page_content="Linha 1"),
            MagicMock(page_content="Linha 2"),
        ]
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.CSVLoader",
            return_value=carregador_mock,
        )

        with NamedTemporaryFile(suffix=".csv") as arquivo_temp:
            arquivo_temp.write("col1,col2\nval1,val2".encode("utf-8"))
            arquivo_temp.seek(0)
            paginas = await LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__load_document_from_csv(
                arquivo_temp, "teste.csv", page_number=1
            )

        assert len(paginas) == 1
        assert "Linha 1 Linha 2" in paginas[0].page_content
        assert paginas[0].metadata["page"] == 1

    @pytest.mark.asyncio
    async def test_agp_load_document_from_xlsx(self, mocker):
        """
        Testa __load_document_from_xlsx_as_csv do AGP.

        Valida se carrega XLSX com múltiplas planilhas.
        """
        df_mock = MagicMock()
        df_mock.to_html.return_value = "<table>Data</table>"
        df_mock.fillna = MagicMock()

        excel_file_mock = MagicMock()
        excel_file_mock.sheet_names = ["Sheet1", "Sheet2"]
        excel_file_mock.close = MagicMock()

        mocker.patch("pandas.ExcelFile", return_value=excel_file_mock)
        mocker.patch("pandas.read_excel", return_value=df_mock)

        with NamedTemporaryFile(suffix=".xlsx") as arquivo_temp:
            arquivo_temp.write(b"fake excel content")
            arquivo_temp.seek(0)
            paginas = await LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__load_document_from_xlsx_as_csv(
                arquivo_temp, "teste.xlsx"
            )

        assert len(paginas) == 2
        assert paginas[0].metadata["page"] == 1
        assert paginas[1].metadata["page"] == 2
        excel_file_mock.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_agp_load_document_pdf(self, mocker):
        """
        Testa __load_document do AGP para PDF.

        Valida roteamento correto para v3.
        """
        load_pdf_v3_mock = AsyncMock(
            return_value=[Document(page_content="PDF v3", metadata={})]
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__load_document_from_pdf_bytes_v3",
            load_pdf_v3_mock,
        )

        with NamedTemporaryFile(suffix=".pdf") as arquivo_temp:
            result = await LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__load_document(
                arquivo_temp, "teste.pdf", "pdf", token=None, prompt=None
            )

        assert len(result) == 1
        load_pdf_v3_mock.assert_called_once()

    @pytest.mark.asyncio
    async def test_agp_load_document_xlsx(self, mocker):
        """
        Testa __load_document do AGP para XLSX.

        Valida roteamento correto para XLSX.
        """
        load_xlsx_mock = AsyncMock(
            return_value=[Document(page_content="XLSX", metadata={})]
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__load_document_from_xlsx_as_csv",
            load_xlsx_mock,
        )

        with NamedTemporaryFile(suffix=".xlsx") as arquivo_temp:
            result = await LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__load_document(
                arquivo_temp, "teste.xlsx", "xlsx", token=None, prompt=None
            )

        assert len(result) == 1
        load_xlsx_mock.assert_called_once()

    @pytest.mark.asyncio
    async def test_agp_load_document_csv(self, mocker):
        """
        Testa __load_document do AGP para CSV.

        Valida roteamento correto para CSV.
        """
        load_csv_mock = AsyncMock(
            return_value=[Document(page_content="CSV", metadata={})]
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__load_document_from_csv",
            load_csv_mock,
        )

        with NamedTemporaryFile(suffix=".csv") as arquivo_temp:
            result = await LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__load_document(
                arquivo_temp, "teste.csv", "csv", token=None, prompt=None
            )

        assert len(result) == 1
        load_csv_mock.assert_called_once()

    @pytest.mark.asyncio
    async def test_agp_load_document_extensao_desconhecida(self):
        """
        Testa __load_document do AGP para extensão desconhecida.

        Valida que retorna None.
        """
        with NamedTemporaryFile(suffix=".txt") as arquivo_temp:
            result = await LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__load_document(
                arquivo_temp, "teste.txt", "txt", token=None, prompt=None
            )

        assert result is None


class TestAGPProcessDocx:
    """Testes para método __process_docx do AGP."""

    @pytest.mark.asyncio
    async def test_agp_process_docx(self, mocker):
        """
        Testa __process_docx do AGP.

        Valida conversão DOCX para PDF e processamento.
        """
        conversor_mock = MagicMock()
        conversor_mock.converter = MagicMock(return_value="/tmp/converted.pdf")
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.DocxToPdfConverter",
            return_value=conversor_mock,
        )

        load_document_mock = AsyncMock(
            return_value=[Document(page_content="Conteúdo PDF", metadata={})]
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__load_document",
            load_document_mock,
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.write_data_in_temporary_file",
            AsyncMock(),
        )

        # Mock file operations
        mock_open = mocker.patch("builtins.open", mocker.mock_open(read_data=b"pdf"))
        mocker.patch("os.unlink")

        with NamedTemporaryFile(suffix=".docx") as arquivo_temp:
            (
                pages,
                resumo,
            ) = await LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__process_docx(
                arquivo_temp, "teste.docx", token=None, prompt=None
            )

        assert len(pages) == 1
        assert resumo == "Sem uso para AGP."
        conversor_mock.converter.assert_called_once()
        load_document_mock.assert_called_once()


class TestProcessFileResumoHandling:
    """Testes para garantir cobertura de handling de resumo em __process_file."""

    @pytest.mark.asyncio
    async def test_process_file_docx_com_resumo(self, mocker):
        """
        Testa __process_file DOCX quando resumo é gerado.

        Valida logging de resumo gerado com sucesso.
        """
        token_mock = MagicMock()
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.ModelFactory.get_model",
            return_value=MagicMock(),
        )

        sumarizador_mock = MagicMock()
        sumarizador_mock.sumarizar = AsyncMock(return_value="Resumo gerado")
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.SumarizadorDocumentoUpload",
            return_value=sumarizador_mock,
        )

        process_docx_mock = AsyncMock(
            return_value=(
                [Document(page_content="Conteúdo", metadata={})],
                "Resumo gerado",
            )
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__process_docx",
            process_docx_mock,
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.write_data_in_temporary_file",
            AsyncMock(),
        )
        mocker.patch("os.unlink")

        # Mock do logger para verificar se mensagem foi logada
        logger_mock = mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.logger"
        )

        pages, resumo = await LocalFileProcessor._LocalFileProcessor__process_file(
            token=token_mock,
            real_filename="teste.docx",
            extensao="docx",
            content_bytes=b"content",
            prompt=None,
        )

        assert resumo == "Resumo gerado"
        # Verifica que logger.info foi chamado com a mensagem de resumo
        logger_mock.info.assert_any_call("Resumo do arquivo gerado com sucesso!")

    @pytest.mark.asyncio
    async def test_process_file_csv_sem_resumo(self, mocker):
        """
        Testa __process_file CSV quando não há resumo.

        Valida que resumo pode ser None sem erros.
        """
        token_mock = MagicMock()
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.ModelFactory.get_model",
            return_value=MagicMock(),
        )

        sumarizador_mock = MagicMock()
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.SumarizadorDocumentoUpload",
            return_value=sumarizador_mock,
        )

        load_document_mock = AsyncMock(
            return_value=[Document(page_content="CSV", metadata={})]
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__load_document",
            load_document_mock,
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.write_data_in_temporary_file",
            AsyncMock(),
        )
        mocker.patch("os.unlink")

        pages, resumo = await LocalFileProcessor._LocalFileProcessor__process_file(
            token=token_mock,
            real_filename="teste.csv",
            extensao="csv",
            content_bytes=b"content",
            prompt=None,
        )

        assert len(pages) == 1
        assert resumo is None


class TestDividirTextoPorPalavrasComTokens:
    """Testes para o método _dividir_texto_por_palavras_com_tokens."""

    def test_dividir_texto_simples(self, mocker):
        """
        Testa divisão de texto simples dentro do limite de tokens.

        Valida se texto pequeno gera um único documento.
        """
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.estimar_tokens",
            side_effect=lambda text, modelo=None: len(text.split()),
        )

        conteudo = "palavra1 palavra2 palavra3 palavra4 palavra5"
        resultado = LocalFileProcessor._dividir_texto_por_palavras_com_tokens(
            conteudo, max_tokens_por_grupo=100_000, modelo=None
        )

        assert len(resultado) == 1
        assert resultado[0].page_content == conteudo
        assert resultado[0].metadata["page"] == 1
        assert resultado[0].metadata["page_tokens"] == 5

    def test_dividir_texto_multiplos_documentos(self, mocker):
        """
        Testa divisão de texto que excede limite em múltiplos documentos.

        Valida se divide corretamente sem quebrar palavras.
        """
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.estimar_tokens",
            side_effect=lambda text, modelo=None: len(text.split()),
        )

        # 15 palavras, max 5 tokens = 3 documentos
        palavras = [f"palavra{i}" for i in range(1, 16)]
        conteudo = " ".join(palavras)

        resultado = LocalFileProcessor._dividir_texto_por_palavras_com_tokens(
            conteudo, max_tokens_por_grupo=5, modelo=None
        )

        assert len(resultado) == 3
        assert resultado[0].metadata["page"] == 1
        assert resultado[1].metadata["page"] == 2
        assert resultado[2].metadata["page"] == 3

    def test_dividir_texto_vazio(self):
        """
        Testa divisão de texto vazio.

        Valida se retorna lista vazia sem erros.
        """
        resultado = LocalFileProcessor._dividir_texto_por_palavras_com_tokens(
            "", max_tokens_por_grupo=100_000, modelo=None
        )

        assert resultado == []

    def test_dividir_texto_apenas_espacos(self):
        """
        Testa divisão de texto com apenas espaços.

        Valida se retorna lista vazia.
        """
        resultado = LocalFileProcessor._dividir_texto_por_palavras_com_tokens(
            "     ", max_tokens_por_grupo=100_000, modelo=None
        )

        assert resultado == []

    def test_dividir_texto_sem_palavras_validas(self, mocker):
        """
        Testa divisão quando não há palavras válidas (apenas espaços após split).

        Valida se retorna lista vazia.
        """
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.estimar_tokens",
            return_value=0,
        )

        resultado = LocalFileProcessor._dividir_texto_por_palavras_com_tokens(
            "   \n   \t   ", max_tokens_por_grupo=100_000, modelo=None
        )

        assert resultado == []

    def test_dividir_texto_palavras_com_espacos_intercalados(self, mocker):
        """
        Testa divisão com múltiplos espaços entre palavras.

        Valida se ignora palavras vazias após split.
        """
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.estimar_tokens",
            side_effect=lambda text, modelo=None: max(1, len(text.split())),
        )

        conteudo = "palavra1   palavra2     palavra3"
        resultado = LocalFileProcessor._dividir_texto_por_palavras_com_tokens(
            conteudo, max_tokens_por_grupo=100_000, modelo=None
        )

        assert len(resultado) == 1
        # Múltiplos espaços são reduzidos a um
        assert "palavra1 palavra2 palavra3" in resultado[0].page_content

    def test_dividir_texto_limite_exato(self, mocker):
        """
        Testa divisão quando texto atinge exatamente o limite.

        Valida comportamento no limite exato de tokens.
        """
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.estimar_tokens",
            side_effect=lambda text, modelo=None: len(text.split()),
        )

        # 10 palavras, limite exato 10 tokens
        palavras = [f"palavra{i}" for i in range(1, 11)]
        conteudo = " ".join(palavras)

        resultado = LocalFileProcessor._dividir_texto_por_palavras_com_tokens(
            conteudo, max_tokens_por_grupo=10, modelo=None
        )

        assert len(resultado) == 1
        assert resultado[0].metadata["page_tokens"] == 10

    def test_dividir_texto_uma_palavra_por_documento(self, mocker):
        """
        Testa divisão quando cada palavra gera um documento.

        Valida se cria documentos individuais quando limite é 1.
        """
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.estimar_tokens",
            side_effect=lambda text, modelo=None: max(1, len(text.split())),
        )

        conteudo = "palavra1 palavra2 palavra3"
        resultado = LocalFileProcessor._dividir_texto_por_palavras_com_tokens(
            conteudo, max_tokens_por_grupo=1, modelo=None
        )

        assert len(resultado) == 3
        assert resultado[0].page_content == "palavra1"
        assert resultado[1].page_content == "palavra2"
        assert resultado[2].page_content == "palavra3"

    def test_dividir_texto_com_modelo_customizado(self, mocker):
        """
        Testa divisão passando modelo customizado para estimar_tokens.

        Valida se modelo é passado corretamente.
        """
        estimar_tokens_mock = mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.estimar_tokens",
            return_value=50,
        )

        conteudo = "texto de teste"
        LocalFileProcessor._dividir_texto_por_palavras_com_tokens(
            conteudo, max_tokens_por_grupo=100_000, modelo="gpt-4"
        )

        # Verifica que modelo foi passado
        calls = estimar_tokens_mock.call_args_list
        for call in calls:
            assert call[0][1] == "gpt-4" or call[1].get("modelo") == "gpt-4"

    def test_dividir_texto_preserva_ordem_palavras(self, mocker):
        """
        Testa se divisão preserva ordem original das palavras.

        Valida se não há reordenação de palavras.
        """
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.estimar_tokens",
            side_effect=lambda text, modelo=None: len(text.split()),
        )

        conteudo = "primeira segunda terceira quarta quinta"
        resultado = LocalFileProcessor._dividir_texto_por_palavras_com_tokens(
            conteudo, max_tokens_por_grupo=3, modelo=None
        )

        # Deve criar 2 documentos: (primeira segunda terceira) e (quarta quinta)
        assert len(resultado) == 2
        assert "primeira segunda terceira" == resultado[0].page_content
        assert "quarta quinta" == resultado[1].page_content

    def test_dividir_texto_apenas_espacos_em_branco(self, mocker):
        """
        Testa divisão quando há palavras vazias após strip.

        Valida se ignora palavras que são apenas espaços.
        """
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.estimar_tokens",
            side_effect=lambda text, modelo=None: max(
                1, len([w for w in text.split() if w.strip()])
            ),
        )

        # Conteúdo com espaços que resultam em palavras vazias após strip
        conteudo = "palavra1    \t    \n    palavra2"
        resultado = LocalFileProcessor._dividir_texto_por_palavras_com_tokens(
            conteudo, max_tokens_por_grupo=100_000, modelo=None
        )

        assert len(resultado) == 1
        # Deve conter apenas palavras válidas
        assert "palavra1 palavra2" in resultado[0].page_content

    def test_dividir_texto_conteudo_none(self):
        """
        Testa divisão quando conteúdo é None.

        Valida se retorna lista vazia sem erro.
        """
        resultado = LocalFileProcessor._dividir_texto_por_palavras_com_tokens(
            None, max_tokens_por_grupo=100_000, modelo=None
        )

        assert resultado == []


class TestLoadDocumentFromTxt:
    """Testes para o método __load_document_from_txt."""

    @pytest.mark.asyncio
    async def test_carregar_txt_simples(self, mocker):
        """
        Testa carregamento de arquivo TXT simples.

        Valida se lê conteúdo e cria documento corretamente.
        """
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._dividir_texto_por_palavras_com_tokens",
            return_value=[
                Document(
                    page_content="Conteúdo do arquivo",
                    metadata={"page": 1, "page_tokens": 50},
                )
            ],
        )

        with NamedTemporaryFile(suffix=".txt", mode="w+b") as arquivo_temp:
            arquivo_temp.write("Conteúdo do arquivo".encode("utf-8"))
            arquivo_temp.seek(0)

            resultado = (
                await LocalFileProcessor._LocalFileProcessor__load_document_from_txt(
                    arquivo_temp, "teste.txt"
                )
            )

        assert len(resultado) == 1
        assert resultado[0].metadata["source"] == "teste.txt"

    @pytest.mark.asyncio
    async def test_carregar_txt_unicode_decode_error(self, mocker):
        """
        Testa carregamento de TXT com encoding diferente de UTF-8.

        Valida fallback para latin-1 quando UTF-8 falha.
        """
        dividir_mock = mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._dividir_texto_por_palavras_com_tokens",
            return_value=[
                Document(
                    page_content="Texto latin-1",
                    metadata={"page": 1, "page_tokens": 50},
                )
            ],
        )

        with NamedTemporaryFile(suffix=".txt", mode="w+b") as arquivo_temp:
            # Escreve bytes que não são válidos em UTF-8
            arquivo_temp.write(b"\xe9\xe7\xe0")
            arquivo_temp.seek(0)

            resultado = (
                await LocalFileProcessor._LocalFileProcessor__load_document_from_txt(
                    arquivo_temp, "teste.txt"
                )
            )

        assert len(resultado) == 1
        assert resultado[0].metadata["source"] == "teste.txt"
        # Verifica que _dividir foi chamado
        dividir_mock.assert_called_once()

    @pytest.mark.asyncio
    async def test_carregar_txt_multiplos_documentos(self, mocker):
        """
        Testa carregamento de TXT grande dividido em múltiplos documentos.

        Valida se divisão é aplicada corretamente.
        """
        documentos_mock = [
            Document(
                page_content="Parte 1",
                metadata={"page": 1, "page_tokens": 50000},
            ),
            Document(
                page_content="Parte 2",
                metadata={"page": 2, "page_tokens": 50000},
            ),
        ]

        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._dividir_texto_por_palavras_com_tokens",
            return_value=documentos_mock,
        )

        with NamedTemporaryFile(suffix=".txt", mode="w+b") as arquivo_temp:
            arquivo_temp.write("Texto grande...".encode("utf-8"))
            arquivo_temp.seek(0)

            resultado = (
                await LocalFileProcessor._LocalFileProcessor__load_document_from_txt(
                    arquivo_temp, "teste.txt"
                )
            )

        assert len(resultado) == 2
        assert resultado[0].metadata["source"] == "teste.txt"
        assert resultado[1].metadata["source"] == "teste.txt"

    @pytest.mark.asyncio
    async def test_carregar_txt_parametros_divisao(self, mocker):
        """
        Testa se parâmetros corretos são passados para divisão.

        Valida max_tokens_por_grupo e modelo.
        """
        dividir_mock = mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._dividir_texto_por_palavras_com_tokens",
            return_value=[
                Document(page_content="Texto", metadata={"page": 1, "page_tokens": 50})
            ],
        )

        with NamedTemporaryFile(suffix=".txt", mode="w+b") as arquivo_temp:
            arquivo_temp.write("Conteúdo".encode("utf-8"))
            arquivo_temp.seek(0)

            await LocalFileProcessor._LocalFileProcessor__load_document_from_txt(
                arquivo_temp, "teste.txt"
            )

        # Verifica parâmetros chamados
        dividir_mock.assert_called_once()
        call_args = dividir_mock.call_args
        assert call_args[1]["max_tokens_por_grupo"] == 100_000
        assert call_args[1]["modelo"] is None


class TestProcessTxt:
    """Testes para o método __process_txt."""

    @pytest.fixture
    def sumarizador_mock(self):
        """Mock do serviço sumarizador."""
        mock = AsyncMock()
        mock.sumarizar = AsyncMock(return_value="Resumo TXT")
        return mock

    @pytest.mark.asyncio
    async def test_processar_txt_pequeno_sem_sumarizacao(
        self, mocker, sumarizador_mock
    ):
        """
        Testa processamento de TXT pequeno (1 documento).

        Valida se não gera resumo para arquivo pequeno.
        """
        carregar_mock = AsyncMock(
            return_value=[
                Document(
                    page_content="Texto pequeno",
                    metadata={"page": 1, "page_tokens": 5000},
                )
            ]
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__load_document",
            carregar_mock,
        )

        with NamedTemporaryFile(suffix=".txt") as arquivo_temp:
            arquivo_temp.write("Texto pequeno".encode("utf-8"))
            arquivo_temp.seek(0)

            pages, resumo = await LocalFileProcessor._LocalFileProcessor__process_txt(
                arquivo_temp, "teste.txt", sumarizador_mock, None
            )

        assert len(pages) == 1
        assert resumo is None
        sumarizador_mock.sumarizar.assert_not_called()

    @pytest.mark.asyncio
    async def test_processar_txt_grande_com_sumarizacao(self, mocker, sumarizador_mock):
        """
        Testa processamento de TXT grande (múltiplos documentos).

        Valida se gera resumo quando arquivo é dividido.
        """
        documentos_mock = [
            Document(
                page_content="Parte 1",
                metadata={"page": 1, "page_tokens": 50000},
            ),
            Document(
                page_content="Parte 2",
                metadata={"page": 2, "page_tokens": 50000},
            ),
        ]

        carregar_mock = AsyncMock(return_value=documentos_mock)
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__load_document",
            carregar_mock,
        )

        with NamedTemporaryFile(suffix=".txt") as arquivo_temp:
            arquivo_temp.write("Texto grande...".encode("utf-8"))
            arquivo_temp.seek(0)

            pages, resumo = await LocalFileProcessor._LocalFileProcessor__process_txt(
                arquivo_temp, "teste.txt", sumarizador_mock, None
            )

        assert len(pages) == 2
        assert resumo == "Resumo TXT"
        sumarizador_mock.sumarizar.assert_called_once_with(documentos_mock)

    @pytest.mark.asyncio
    async def test_processar_txt_com_prompt(self, mocker, sumarizador_mock):
        """
        Testa processamento de TXT com prompt customizado.

        Valida se prompt é passado para __load_document.
        """
        carregar_mock = AsyncMock(
            return_value=[
                Document(page_content="Texto", metadata={"page": 1, "page_tokens": 50})
            ]
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__load_document",
            carregar_mock,
        )

        with NamedTemporaryFile(suffix=".txt") as arquivo_temp:
            arquivo_temp.write("Texto".encode("utf-8"))
            arquivo_temp.seek(0)

            await LocalFileProcessor._LocalFileProcessor__process_txt(
                arquivo_temp, "teste.txt", sumarizador_mock, "token", prompt="Custom"
            )

        call_kwargs = carregar_mock.call_args[1]
        assert call_kwargs["prompt"] == "Custom"


class TestProcessFileTxt:
    """Testes para processamento de arquivos TXT via __process_file."""

    @pytest.fixture
    def token_desenvolvedor(self):
        """Token com role DESENVOLVEDOR (P400S1) para testes TXT."""
        return DecodedToken(
            siga_luls="dev_usuario",
            siga_nuls="Desenvolvedor Teste",
            siga_roles=["P400S1"],  # DESENVOLVEDOR
            siga_culs="DEV001",
            siga_clot="LOT001",
            siga_slot="Lotacao Dev",
            siga_lot="Lotacao Desenvolvimento",
        )

    @pytest.fixture
    def token_sem_permissao(self):
        """Token sem role DESENVOLVEDOR para testes de permissão."""
        return DecodedToken(
            siga_luls="usuario_comum",
            siga_nuls="Usuario Comum",
            siga_roles=["P74S2"],  # COMUM
            siga_culs="USR001",
            siga_clot="LOT002",
            siga_slot="Lotacao Comum",
            siga_lot="Lotacao Usuario Comum",
        )

    @pytest.mark.asyncio
    async def test_process_file_txt(self, mocker, token_desenvolvedor):
        """
        Testa __process_file com arquivo TXT e token DESENVOLVEDOR.

        Valida se chama __process_txt corretamente quando usuário tem permissão.
        """

        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.ModelFactory.get_model",
            return_value=MagicMock(),
        )

        sumarizador_mock = MagicMock()
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.SumarizadorDocumentoUpload",
            return_value=sumarizador_mock,
        )

        process_txt_mock = AsyncMock(
            return_value=(
                [Document(page_content="Texto TXT", metadata={})],
                "Resumo TXT",
            )
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__process_txt",
            process_txt_mock,
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.write_data_in_temporary_file",
            AsyncMock(),
        )
        mocker.patch("os.unlink")

        pages, resumo = await LocalFileProcessor._LocalFileProcessor__process_file(
            token=token_desenvolvedor,
            real_filename="teste.txt",
            extensao="txt",
            content_bytes=b"content",
            prompt=None,
        )

        assert len(pages) == 1
        assert resumo == "Resumo TXT"
        process_txt_mock.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_file_txt_com_prompt(self, mocker, token_desenvolvedor):
        """
        Testa __process_file TXT com prompt customizado e token DESENVOLVEDOR.

        Valida se prompt é passado para __process_txt quando usuário tem permissão.
        """
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.ModelFactory.get_model",
            return_value=MagicMock(),
        )

        sumarizador_mock = MagicMock()
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.SumarizadorDocumentoUpload",
            return_value=sumarizador_mock,
        )

        process_txt_mock = AsyncMock(
            return_value=(
                [Document(page_content="Texto", metadata={})],
                None,
            )
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__process_txt",
            process_txt_mock,
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.write_data_in_temporary_file",
            AsyncMock(),
        )
        mocker.patch("os.unlink")

        await LocalFileProcessor._LocalFileProcessor__process_file(
            token=token_desenvolvedor,
            real_filename="teste.txt",
            extensao="txt",
            content_bytes=b"content",
            prompt="Prompt customizado",
        )

        call_kwargs = process_txt_mock.call_args[1]
        assert call_kwargs["prompt"] == "Prompt customizado"

    @pytest.mark.asyncio
    async def test_process_file_txt_sem_permissao(self, mocker, token_sem_permissao):
        """
        Testa __process_file TXT com token sem permissão DESENVOLVEDOR.

        Valida que arquivos TXT podem ser processados por qualquer usuário
        (a validação de role DESENVOLVEDOR foi removida).
        """
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.ModelFactory.get_model",
            return_value=MagicMock(),
        )

        sumarizador_mock = MagicMock()
        sumarizador_mock.resumir_documento = AsyncMock(return_value="Resumo gerado")
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.SumarizadorDocumentoUpload",
            return_value=sumarizador_mock,
        )

        mock_temp_file = MagicMock()
        mock_temp_file.name = "/tmp/test.txt"
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.write_data_in_temporary_file",
            AsyncMock(return_value=mock_temp_file),
        )
        mocker.patch("os.unlink")

        # Mock do __process_txt para retornar dados válidos
        mock_pages = [{"page": 1, "content": "Conteúdo do arquivo TXT"}]
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__process_txt",
            AsyncMock(return_value=(mock_pages, "Resumo gerado")),
        )

        # Deve processar com sucesso sem lançar PermissionError
        pages, resumo = await LocalFileProcessor._LocalFileProcessor__process_file(
            token=token_sem_permissao,
            real_filename="teste.txt",
            extensao="txt",
            content_bytes=b"content",
            prompt=None,
        )

        assert pages == mock_pages
        assert resumo == "Resumo gerado"


class TestProcessFileMaxConcurrentRequests:
    """Testes para verificar parâmetro max_concurrent_requests."""

    @pytest.mark.asyncio
    async def test_load_document_max_concurrent_custom(self, mocker):
        """
        Testa load_document com max_concurrent_requests customizado.

        Valida se parâmetro é passado corretamente.
        """
        load_document_mock = AsyncMock(return_value=["Página"])
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessor._LocalFileProcessor__load_document",
            load_document_mock,
        )

        with NamedTemporaryFile(suffix=".pdf") as arquivo_temp:
            await LocalFileProcessor.load_document(
                arquivo_temp,
                "teste.pdf",
                "pdf",
                versao="v2",
                max_concurrent_requests=10,
            )

        call_kwargs = load_document_mock.call_args[1]
        assert call_kwargs["max_concurrent_requests"] == 10


class TestReagruparDocumentosEdgeCases:
    """Testes para casos extremos de reagrupamento de documentos."""

    def test_reagrupar_documentos_pagina_content_vazio(self):
        """
        Testa reagrupamento quando page_content está vazio.

        Valida se concatena corretamente strings vazias com conteúdo válido.
        """
        documentos = [
            Document(
                page_content="",  # String vazia ao invés de None (Pydantic não aceita None)
                metadata={"page": 1, "page_tokens": 5000, "source": "teste.pdf"},
            ),
            Document(
                page_content="Conteúdo 2",
                metadata={"page": 2, "page_tokens": 5000, "source": "teste.pdf"},
            ),
        ]

        resultado = LocalFileProcessor.reagrupar_documentos_por_quantidade_de_tokens(
            documentos, max_tokens_por_grupo=100000
        )

        assert len(resultado) == 1
        # Conteúdo combinado deve ter string vazia + newline + "Conteúdo 2"
        assert "\nConteúdo 2" in resultado[0].page_content

    def test_reagrupar_documentos_primeiro_chunk_excede_limite(self):
        """
        Testa reagrupamento quando primeira página já excede limite.

        Valida se cria chunk mesmo excedendo limite.
        """
        documentos = [
            Document(
                page_content="Conteúdo muito grande",
                metadata={"page": 1, "page_tokens": 150000, "source": "teste.pdf"},
            ),
            Document(
                page_content="Conteúdo 2",
                metadata={"page": 2, "page_tokens": 50000, "source": "teste.pdf"},
            ),
        ]

        resultado = LocalFileProcessor.reagrupar_documentos_por_quantidade_de_tokens(
            documentos, max_tokens_por_grupo=100000
        )

        # Primeira página excede, mas deve criar chunk dela sozinha
        assert len(resultado) == 2
        assert resultado[0].metadata["page_tokens"] == 150000
        assert resultado[1].metadata["page_tokens"] == 50000


class TestAGPProcessFileDocx:
    """Testes adicionais para __process_file do AGP com DOCX."""

    @pytest.mark.asyncio
    async def test_agp_process_file_docx(self, mocker):
        """
        Testa __process_file AGP com DOCX.

        Valida se chama __process_docx corretamente.
        """
        process_docx_mock = AsyncMock(
            return_value=(
                [Document(page_content="DOCX", metadata={})],
                "Sem uso para AGP.",
            )
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__process_docx",
            process_docx_mock,
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.write_data_in_temporary_file",
            AsyncMock(),
        )
        mocker.patch("os.unlink")

        (
            pages,
            resumo,
        ) = await LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__process_file(
            token="token",
            real_filename="teste.docx",
            extensao="docx",
            content_bytes=b"content",
            prompt=None,
        )

        assert len(pages) == 1
        assert resumo == "Sem uso para AGP."
        process_docx_mock.assert_called_once()

    @pytest.mark.asyncio
    async def test_agp_process_file_csv(self, mocker):
        """
        Testa __process_file AGP com CSV.

        Valida se chama __load_document para outras extensões (CSV/XLSX)
        e retorna resumo None.
        """
        load_document_mock = AsyncMock(
            return_value=[Document(page_content="CSV", metadata={})]
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__load_document",
            load_document_mock,
        )
        mocker.patch(
            "src.infrastructure.cognitive_search.local_file_processor.write_data_in_temporary_file",
            AsyncMock(),
        )
        mocker.patch("os.unlink")

        (
            pages,
            resumo,
        ) = await LocalFileProcessorAgenteAGP._LocalFileProcessorAgenteAGP__process_file(
            token="token",
            real_filename="teste.csv",
            extensao="csv",
            content_bytes=b"content",
            prompt=None,
        )

        assert len(pages) == 1
        assert resumo is None  # CSV/XLSX retornam resumo None
        load_document_mock.assert_called_once()
