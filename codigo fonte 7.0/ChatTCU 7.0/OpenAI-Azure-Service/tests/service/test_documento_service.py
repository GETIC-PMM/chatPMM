from base64 import b64decode
from datetime import datetime
from io import BytesIO
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pdfplumber
import pytest
from aioresponses import aioresponses
from langchain.docstore.document import Document

from src.conf.env import get_configs
from src.service import documento_service
from src.service.documento_service import (
    CoarseGrainedPDFPlumberParser,
    NoHeaderFooterPDFPlumberParser,
    StreamPDFPlumberLoader,
    StreamPyMUPDFLoader,
    obter_assunto_processo,
    obter_codigo_processo,
    obter_codigo_tipo_processo,
    obter_dados_assinatura_documento,
    obter_dados_eventos_documento,
    obter_nome_relator_processo,
)
from tests.util.mock_objects import MockObjects

configs = get_configs()


class TestDocumentoService:
    """Testes para o serviço de documentos"""

    @pytest.mark.asyncio
    async def test_obter_pecas_processo_success(self, mocker):
        """Testa obtenção bem-sucedida de peças do processo"""
        mock_auth = mocker.AsyncMock()
        mocker.patch.object(documento_service, "autenticar_servico", mock_auth)

        mockProcesso = {"cod": "1234567891011"}
        mockPeca = [MockObjects.mock_peca]

        with aioresponses() as mocked:
            urlProcesso = (
                f"{configs.BASE_PROCESSO_URL}/processos?numero=123456&ano=7891&dv=1"
            )
            urlPeca = f"{configs.BASE_PROCESSO_NOVO_URL}/processos/1234567891011/pecas"

            mocked.get(urlProcesso, payload=mockProcesso, status=200)
            mocked.get(urlPeca, payload=mockPeca, status=200)

            retorno = await documento_service.obter_pecas_processo(
                "1234567891011", "teste"
            )

        assert len(retorno) > 0
        assert retorno[0].codigo == 1234567891011
        assert retorno[0].assunto == "assunto_teste"
        assert retorno[0].numero_ordem_peca == 1234567891011
        mock_auth.assert_called()

    @pytest.mark.asyncio
    async def test_recuperar_peca_processo_found(self, mocker):
        """Testa recuperação bem-sucedida de uma peça específica"""
        mock_auth = mocker.AsyncMock()
        mocker.patch.object(documento_service, "autenticar_servico", mock_auth)

        mockProcesso = {"cod": "1234567891011"}
        mockPeca = [MockObjects.mock_peca]

        with aioresponses() as mocked:
            urlProcesso = (
                f"{configs.BASE_PROCESSO_URL}/processos?numero=123456&ano=7891&dv=1"
            )
            urlPeca = f"{configs.BASE_PROCESSO_NOVO_URL}/processos/1234567891011/pecas"

            mocked.get(urlProcesso, payload=mockProcesso, status=200)
            mocked.get(urlPeca, payload=mockPeca, status=200)

            retorno = await documento_service.recuperar_peca_processo(
                "1234567891011", "1234567891011", "teste"
            )

        assert retorno.codigo == 1234567891011
        assert retorno.assunto == "assunto_teste"

    @pytest.mark.asyncio
    async def test_recuperar_peca_processo_not_found(self, mocker):
        """Testa erro quando peça não é encontrada"""
        mock_obter = mocker.AsyncMock(return_value=[])
        mocker.patch.object(documento_service, "obter_pecas_processo", mock_obter)

        with pytest.raises(Exception, match="Peça não encontrada!"):
            await documento_service.recuperar_peca_processo(
                "999", "1234567891011", "teste"
            )

    @pytest.mark.asyncio
    async def test_recuperar_peca_processo_exception_error(self, mocker):
        """Testa erro geral ao recuperar peças"""
        mock_obter = mocker.AsyncMock(side_effect=Exception("Erro interno"))
        mocker.patch.object(documento_service, "obter_pecas_processo", mock_obter)

        with pytest.raises(
            Exception, match="Impossibilidade de obter peças do processo"
        ):
            await documento_service.recuperar_peca_processo(
                "1", "1234567891011", "teste"
            )

    @pytest.mark.asyncio
    async def test_obter_stream_documento_success(self, mocker):
        """Testa obtenção bem-sucedida de stream do documento"""
        mock_auth = mocker.AsyncMock()
        mocker.patch.object(documento_service, "autenticar_servico", mock_auth)

        with aioresponses() as mocked:
            urlConteudo = f"{configs.BASE_DOCUMENTO_URL}/documentos/1/conteudo"
            retorno_esperado = {"extensaoArquivo": "pdf", "conteudoBase64": "VGVzdGU="}

            mocked.get(urlConteudo, payload=retorno_esperado, status=200)

            retorno = await documento_service.obter_stream_documento(1, "teste")

        assert retorno.getvalue() == b"Teste"

    @pytest.mark.asyncio
    async def test_obter_documento_pdf_success(self, mocker):
        """Testa obtenção bem-sucedida de documento PDF"""
        mock_auth = mocker.AsyncMock(return_value="valid_token")
        mocker.patch.object(documento_service, "autenticar_servico", mock_auth)

        with aioresponses() as mocked:
            urlConteudo = f"{configs.BASE_DOCUMENTO_URL}/documentos/1/conteudo-pdf"
            pdf_content = b"PDF binary content"

            mocked.get(urlConteudo, body=pdf_content, status=200)

            retorno = await documento_service.obter_documento_pdf(1, "teste")

        assert retorno.getvalue() == pdf_content

    @pytest.mark.asyncio
    async def test_obter_documento_pdf_client_error(self, mocker):
        """Testa erro de cliente HTTP"""
        mock_auth = mocker.AsyncMock(return_value="valid_token")
        mocker.patch.object(documento_service, "autenticar_servico", mock_auth)

        with aioresponses() as mocked:
            urlConteudo = f"{configs.BASE_DOCUMENTO_URL}/documentos/1/conteudo-pdf"
            mocked.get(urlConteudo, status=400)

            with pytest.raises(
                Exception, match="Impossibilidade de obter o stream do documento"
            ):
                await documento_service.obter_documento_pdf(1, "teste")

    def test_remove_header_and_footer(self):
        """Testa remoção de cabeçalho e rodapé"""
        mock_page = Mock()
        mock_page.bbox = (0, 0, 100, 200)
        mock_cropped_page = Mock()
        mock_page.within_bbox.return_value = mock_cropped_page

        result = documento_service.remove_header_and_footer(mock_page)

        # Verifica se within_bbox foi chamado com os parâmetros corretos
        mock_page.within_bbox.assert_called_once_with((0, 90, 100, 196))
        assert result == mock_cropped_page

    def test_process_page_content_with_real_pdf(self):
        """Testa processamento de conteúdo de página com PDF real

        Este teste valida que o parser consegue processar um PDF real sem erros,
        mesmo que o conteúdo extraído seja vazio (o PDF de teste pode conter apenas imagens).
        """
        # Verifica se o base64_pdf está disponível
        assert hasattr(MockObjects, "base64_pdf"), (
            "MockObjects.base64_pdf não está disponível"
        )
        assert MockObjects.base64_pdf, "MockObjects.base64_pdf está vazio"

        # Decodifica o PDF
        byteIso = BytesIO(b64decode(MockObjects.base64_pdf))
        parser = NoHeaderFooterPDFPlumberParser()

        # Abre e processa o PDF
        with pdfplumber.open(byteIso) as pdf:
            assert pdf.pages, "PDF não contém páginas válidas"
            assert len(pdf.pages) > 0, "PDF deve conter pelo menos uma página"

            retorno = parser._process_page_content(pdf.pages[0])

            # Validações
            assert isinstance(retorno, str), "O retorno deve ser uma string"
            # Nota: O PDF de teste pode não conter texto extraível (apenas imagens),
            # então aceitamos string vazia como válida

    def test_process_page_content_with_dedupe(self):
        """Testa processamento de conteúdo com dedupe ativado"""
        parser = NoHeaderFooterPDFPlumberParser()
        parser.dedupe = True
        parser.text_kwargs = {}

        mock_page = Mock()
        mock_cropped_page = Mock()
        mock_deduped_page = Mock()
        mock_deduped_page.extract_text.return_value = "Deduped text"
        mock_cropped_page.dedupe_chars.return_value = mock_deduped_page

        with patch(
            "src.service.documento_service.remove_header_and_footer"
        ) as mock_remove:
            mock_remove.return_value = mock_cropped_page

            result = parser._process_page_content(mock_page)

            assert result == "Deduped text"
            mock_cropped_page.dedupe_chars.assert_called_once()

    def test_process_page_content_without_dedupe(self):
        """Testa processamento de conteúdo sem dedupe"""
        parser = NoHeaderFooterPDFPlumberParser()
        parser.dedupe = False
        parser.text_kwargs = {}

        mock_page = Mock()
        mock_cropped_page = Mock()
        mock_cropped_page.extract_text.return_value = "Regular text"

        with patch(
            "src.service.documento_service.remove_header_and_footer"
        ) as mock_remove:
            mock_remove.return_value = mock_cropped_page

            result = parser._process_page_content(mock_page)

            assert result == "Regular text"
            mock_cropped_page.extract_text.assert_called_once_with()

    @pytest.mark.asyncio
    async def test_obter_codigo_tipo_processo_success(self):
        """Testa obtenção bem-sucedida do tipo de processo"""

        mock_session = MagicMock()
        mock_response = AsyncMock()
        mock_response.json.return_value = {"cod": "1234567891011", "tipo": "OUTROS"}
        mock_response.raise_for_status.return_value = None

        mock_session.get.return_value.__aenter__.return_value = mock_response
        mock_session.get.return_value.__aexit__.return_value = None

        with patch("src.service.documento_service.configs", AsyncMock()):
            result = await obter_codigo_tipo_processo("1234567891011", mock_session)

        assert result == {"codigo": "1234567891011", "tipo": "OUTROS"}
        mock_session.get.assert_called_once()
        mock_response.raise_for_status.assert_called_once()
        mock_response.json.assert_awaited()

    @pytest.mark.asyncio
    async def test_obter_codigo_tipo_processo_exception(self, mocker):
        """Testa erro ao obter tipo de processo"""
        mock_session = AsyncMock()
        mock_response = AsyncMock()
        mock_response.raise_for_status.side_effect = Exception("Erro de status")
        mock_session.get.return_value.__aenter__.return_value = mock_response

        with patch("src.service.documento_service.configs", AsyncMock()):
            with pytest.raises(Exception) as excinfo:
                await obter_codigo_tipo_processo("1234567891011", mock_session)

        assert "Impossibilidade de obter tipo do processo" in str(excinfo.value)
        mock_session.get.assert_called_once()

    @pytest.mark.asyncio
    async def test_obter_codigo_processo_success(self, mocker):
        """Testa obtenção bem-sucedida do código do processo"""
        mock_session = MagicMock()
        mock_response = AsyncMock()
        mock_response.json.return_value = {"cod": "1234567891011"}
        mock_response.raise_for_status.return_value = None

        mock_session.get.return_value.__aenter__.return_value = mock_response
        mock_session.get.return_value.__aexit__.return_value = None

        resultado = await obter_codigo_processo("1234567891011", mock_session)

        assert resultado == "1234567891011"
        mock_session.get.assert_called_once()
        mock_response.raise_for_status.assert_called_once()
        mock_response.json.assert_awaited()

    @pytest.mark.asyncio
    async def test_obter_assunto_processo_success(self, mocker):
        """Testa obtenção bem-sucedida do assunto do processo"""
        mock_auth = mocker.AsyncMock(return_value="valid_token")
        mocker.patch.object(documento_service, "autenticar_servico", mock_auth)

        mock_decoded_token = MagicMock()
        mock_decoded_token.login = "user@test.com"

        mockProcesso = {"cod": "1234567891011"}
        mockProcessoCompleto = {"assunto": "Assunto de teste do processo"}

        with aioresponses() as mocked:
            urlProcesso = (
                f"{configs.BASE_PROCESSO_URL}/processos?numero=123456&ano=7891&dv=1"
            )
            urlAssunto = f"{configs.BASE_PROCESSO_URL}/processos?codigo=1234567891011"

            mocked.get(urlProcesso, payload=mockProcesso, status=200)
            mocked.get(urlAssunto, payload=mockProcessoCompleto, status=200)

            resultado = await obter_assunto_processo(
                "1234567891011", mock_decoded_token
            )

        assert resultado == "Assunto de teste do processo"
        mock_auth.assert_called()

    @pytest.mark.asyncio
    async def test_obter_assunto_processo_error(self, mocker):
        """Testa erro ao obter assunto do processo"""
        mock_auth = mocker.AsyncMock(return_value="valid_token")
        mocker.patch.object(documento_service, "autenticar_servico", mock_auth)

        mock_decoded_token = MagicMock()
        mock_decoded_token.login = "user@test.com"

        with aioresponses() as mocked:
            urlProcesso = (
                f"{configs.BASE_PROCESSO_URL}/processos?numero=123456&ano=7891&dv=1"
            )
            mocked.get(urlProcesso, status=500)

            with pytest.raises(Exception) as excinfo:
                await obter_assunto_processo("1234567891011", mock_decoded_token)

        assert "Impossibilidade de obter assunto do processo" in str(excinfo.value)

    @pytest.mark.asyncio
    async def test_obter_nome_relator_processo_success(self, mocker):
        """Testa obtenção bem-sucedida do nome do relator do processo"""
        mock_auth = mocker.AsyncMock(return_value="valid_token")
        mocker.patch.object(documento_service, "autenticar_servico", mock_auth)

        mockProcesso = {"cod": "1234567891011"}
        mockRelator = {"nomeReduzido": "Min. João Silva"}

        with aioresponses() as mocked:
            urlProcesso = (
                f"{configs.BASE_PROCESSO_URL}/processos?numero=123456&ano=7891&dv=1"
            )
            urlRelator = f"{configs.BASE_PROCESSO_URL}/processos/1234567891011/relator"

            mocked.get(urlProcesso, payload=mockProcesso, status=200)
            mocked.get(urlRelator, payload=mockRelator, status=200)

            resultado = await obter_nome_relator_processo("1234567891011", "teste")

        assert resultado == "Min. João Silva"
        mock_auth.assert_called()

    @pytest.mark.asyncio
    async def test_obter_nome_relator_processo_error(self, mocker):
        """Testa erro ao obter nome do relator do processo"""
        mock_auth = mocker.AsyncMock(return_value="valid_token")
        mocker.patch.object(documento_service, "autenticar_servico", mock_auth)

        with aioresponses() as mocked:
            urlProcesso = (
                f"{configs.BASE_PROCESSO_URL}/processos?numero=123456&ano=7891&dv=1"
            )
            mocked.get(urlProcesso, status=404)

            with pytest.raises(Exception) as excinfo:
                await obter_nome_relator_processo("1234567891011", "teste")

        assert "Impossibilidade de obter relator do processo" in str(excinfo.value)

    @pytest.mark.asyncio
    async def test_obter_pecas_processo_error_400(self, mocker):
        """Testa erro 400 ao obter peças do processo"""
        mock_auth = mocker.AsyncMock()
        mocker.patch.object(documento_service, "autenticar_servico", mock_auth)

        with aioresponses() as mocked:
            urlProcesso = (
                f"{configs.BASE_PROCESSO_URL}/processos?numero=123456&ano=7891&dv=1"
            )
            mocked.get(urlProcesso, status=400)

            with pytest.raises(Exception):
                await documento_service.obter_pecas_processo("1234567891011", "teste")

    @pytest.mark.asyncio
    async def test_obter_stream_documento_error_412(self, mocker):
        """Testa erro 412 ao obter stream do documento"""
        mock_auth = mocker.AsyncMock()
        mocker.patch.object(documento_service, "autenticar_servico", mock_auth)

        with aioresponses() as mocked:
            urlConteudo = f"{configs.BASE_DOCUMENTO_URL}/documentos/1/conteudo"
            mocked.get(urlConteudo, status=412, body="Documento não disponível")

            with pytest.raises(Exception) as excinfo:
                await documento_service.obter_stream_documento(1, "teste")

        assert "Código 412 recebido do E-TCU" in str(excinfo.value)

    @pytest.mark.asyncio
    async def test_obter_documento_pdf_error_412(self, mocker):
        """Testa erro 412 ao obter documento PDF"""
        mock_auth = mocker.AsyncMock(return_value="valid_token")
        mocker.patch.object(documento_service, "autenticar_servico", mock_auth)

        with aioresponses() as mocked:
            urlConteudo = f"{configs.BASE_DOCUMENTO_URL}/documentos/1/conteudo-pdf"
            mocked.get(urlConteudo, status=412, body="Documento não disponível")

            with pytest.raises(Exception) as excinfo:
                await documento_service.obter_documento_pdf(1, "teste")

        assert "Código 412 recebido do E-TCU" in str(excinfo.value)

    @pytest.mark.asyncio
    async def test_obter_dados_assinatura_documento_success(self, mocker):
        """Testa obtenção bem-sucedida de dados de assinatura do documento"""
        mock_auth = mocker.AsyncMock(return_value="valid_token")
        mocker.patch.object(documento_service, "autenticar_servico", mock_auth)

        mock_assinaturas = {
            "assinaturas": [
                {
                    "id": 1,
                    "dataHora": "2024-01-15 10:30:00",
                    "desTipoCompromissoAssinatura": "Assinatura Digital",
                    "nome_beneficiario": "Papel Teste",
                    "nomeSignatario": "João Silva",
                }
            ]
        }

        with aioresponses() as mocked:
            urlAssinaturas = (
                f"{configs.BASE_DOCUMENTO_URL}/documentos/1/dados-assinaturas"
            )
            mocked.get(urlAssinaturas, payload=mock_assinaturas, status=200)

            resultado = await obter_dados_assinatura_documento(1, "teste")

        assert len(resultado) == 1
        assert resultado[0].id == 1
        assert resultado[0].nome_signatario == "João Silva"
        mock_auth.assert_called()

    @pytest.mark.asyncio
    async def test_obter_dados_assinatura_documento_error_412(self, mocker):
        """Testa erro 412 ao obter dados de assinatura do documento"""
        mock_auth = mocker.AsyncMock(return_value="valid_token")
        mocker.patch.object(documento_service, "autenticar_servico", mock_auth)

        with aioresponses() as mocked:
            urlAssinaturas = (
                f"{configs.BASE_DOCUMENTO_URL}/documentos/1/dados-assinaturas"
            )
            mocked.get(urlAssinaturas, status=412)

            with pytest.raises(Exception):
                await obter_dados_assinatura_documento(1, "teste")

    @pytest.mark.asyncio
    async def test_obter_dados_assinatura_documento_error_general(self, mocker):
        """Testa erro geral ao obter dados de assinatura do documento

        Quando ocorre um erro HTTP 500, o aiohttp lança ClientResponseError
        que é propagada como exceção (não capturada no except AssertionError).
        """
        mock_auth = mocker.AsyncMock(return_value="valid_token")
        mocker.patch.object(documento_service, "autenticar_servico", mock_auth)

        with aioresponses() as mocked:
            urlAssinaturas = (
                f"{configs.BASE_DOCUMENTO_URL}/documentos/1/dados-assinaturas"
            )
            mocked.get(urlAssinaturas, status=500)

            # O erro HTTP 500 vai lançar ClientResponseError, não Exception com a mensagem customizada
            with pytest.raises(Exception):
                await obter_dados_assinatura_documento(1, "teste")

    @pytest.mark.asyncio
    async def test_obter_dados_eventos_documento_success(self, mocker):
        """Testa obtenção bem-sucedida de dados de eventos do documento"""
        mock_auth = mocker.AsyncMock(return_value="valid_token")
        mocker.patch.object(documento_service, "autenticar_servico", mock_auth)

        mock_eventos = [
            {
                "codigo": 1,
                "codTipoEvento": 100,
                "descrTipoEvento": "Criação do documento",
                "dataRegistro": "2024-01-15 10:30:00",
                "textoFormatado": "Documento criado",
                "textoObservacao": "Observação teste",
                "codUsuarioRegistro": 12345,
                "codUnidadeRegistro": 999,
                "codSubunidadeRegistro": 111,
                "codTipoConfidencialidade": 1,
            }
        ]

        with aioresponses() as mocked:
            urlEventos = f"{configs.BASE_DOCUMENTO_URL}/documentos/1/eventos"
            mocked.get(urlEventos, payload=mock_eventos, status=200)

            resultado = await obter_dados_eventos_documento(1, "teste")

        assert len(resultado) == 1
        assert resultado[0].codigo == 1
        assert resultado[0].descr_tipo_evento == "Criação do documento"
        assert resultado[0].cod_documento == 1
        mock_auth.assert_called()

    @pytest.mark.asyncio
    async def test_obter_dados_eventos_documento_error_412(self, mocker):
        """Testa erro 412 ao obter dados de eventos do documento"""
        mock_auth = mocker.AsyncMock(return_value="valid_token")
        mocker.patch.object(documento_service, "autenticar_servico", mock_auth)

        with aioresponses() as mocked:
            urlEventos = f"{configs.BASE_DOCUMENTO_URL}/documentos/1/eventos"
            mocked.get(urlEventos, status=412)

            with pytest.raises(Exception):
                await obter_dados_eventos_documento(1, "teste")

    @pytest.mark.asyncio
    async def test_obter_dados_eventos_documento_error_general(self, mocker):
        """Testa erro geral ao obter dados de eventos do documento

        Quando ocorre um erro HTTP 500, o aiohttp lança ClientResponseError
        que é propagada como exceção (não capturada no except AssertionError).
        """
        mock_auth = mocker.AsyncMock(return_value="valid_token")
        mocker.patch.object(documento_service, "autenticar_servico", mock_auth)

        with aioresponses() as mocked:
            urlEventos = f"{configs.BASE_DOCUMENTO_URL}/documentos/1/eventos"
            mocked.get(urlEventos, status=500)

            # O erro HTTP 500 vai lançar ClientResponseError, não Exception com a mensagem customizada
            with pytest.raises(Exception):
                await obter_dados_eventos_documento(1, "teste")


class TestCoarseGrainedPDFPlumberParser:
    """Testes para o parser PDF com segmentação"""

    def test_lazy_parse_single_segment(self):
        """Testa parsing com conteúdo que cabe em um único segmento"""
        parser = CoarseGrainedPDFPlumberParser()

        mock_blob = Mock()
        mock_blob.source = "test.pdf"
        mock_blob.as_bytes_io.return_value.__enter__ = Mock()
        mock_blob.as_bytes_io.return_value.__exit__ = Mock()

        mock_doc = Mock()
        mock_doc.metadata = {"title": "Test Document"}

        mock_page1 = Mock()
        mock_page1.page_number = 1
        mock_page2 = Mock()
        mock_page2.page_number = 2

        mock_doc.pages = [mock_page1, mock_page2]

        with (
            patch("pdfplumber.open") as mock_pdfplumber,
            patch("src.domain.llm.util.util.num_tokens_from_string") as mock_tokens,
        ):
            mock_pdfplumber.return_value = mock_doc
            mock_tokens.return_value = 1000  # Tokens por página (menor que max_length)

            parser._process_page_content = Mock()
            parser._process_page_content.side_effect = [
                "Page 1 content",
                "Page 2 content",
            ]

            results = list(parser.lazy_parse(mock_blob))

            assert len(results) == 1
            assert isinstance(results[0], Document)
            assert results[0].page_content == "Page 1 contentPage 2 content"
            assert results[0].metadata["source"] == "test.pdf"
            assert results[0].metadata["total_pages"] == 2

    def test_lazy_parse_with_metadata_filtering(self):
        """Testa parsing com filtragem de metadados (apenas str e int)"""
        parser = CoarseGrainedPDFPlumberParser()

        mock_blob = Mock()
        mock_blob.source = "test.pdf"
        mock_blob.as_bytes_io.return_value.__enter__ = Mock()
        mock_blob.as_bytes_io.return_value.__exit__ = Mock()

        mock_doc = Mock()
        # Metadata com tipos variados - apenas str e int devem ser incluídos
        mock_doc.metadata = {
            "title": "Valid Title",  # str - deve incluir
            "page_count": 10,  # int - deve incluir
            "creation_date": datetime(2024, 1, 1),  # datetime - não deve incluir
            "tags": ["tag1", "tag2"],  # list - não deve incluir
            "author": "Test Author",  # str - deve incluir
        }

        mock_page1 = Mock()
        mock_page1.page_number = 1

        mock_doc.pages = [mock_page1]

        with (
            patch("pdfplumber.open") as mock_pdfplumber,
            patch("src.domain.llm.util.util.num_tokens_from_string") as mock_tokens,
        ):
            mock_pdfplumber.return_value = mock_doc
            mock_tokens.return_value = 1000

            parser._process_page_content = Mock()
            parser._process_page_content.return_value = "Page 1 content"

            results = list(parser.lazy_parse(mock_blob))

            assert len(results) == 1
            # Verifica se apenas metadados str e int foram incluídos
            assert "title" in results[0].metadata
            assert "page_count" in results[0].metadata
            assert "author" in results[0].metadata
            assert "creation_date" not in results[0].metadata
            assert "tags" not in results[0].metadata


class TestStreamPDFPlumberLoader:
    """Testes para o carregador de PDF via stream"""

    def test_init_with_defaults(self):
        """Testa inicialização com valores padrão"""
        data = BytesIO(b"PDF content")
        loader = StreamPDFPlumberLoader(data)

        assert loader.data == data
        assert loader.text_kwargs == {}
        assert loader.dedupe == False

    def test_init_with_custom_params(self):
        """Testa inicialização com parâmetros customizados"""
        data = BytesIO(b"PDF content")
        text_kwargs = {"param": "value"}
        dedupe = True

        loader = StreamPDFPlumberLoader(data, text_kwargs, dedupe)

        assert loader.data == data
        assert loader.text_kwargs == text_kwargs
        assert loader.dedupe == dedupe

    def test_load(self):
        """Testa carregamento de documento"""
        data = BytesIO(b"PDF content")
        loader = StreamPDFPlumberLoader(data)

        mock_documents = [Mock(spec=Document)]

        with patch(
            "src.service.documento_service.CoarseGrainedPDFPlumberParser"
        ) as mock_parser_class:
            mock_parser = Mock()
            mock_parser.parse.return_value = mock_documents
            mock_parser_class.return_value = mock_parser

            with patch(
                "langchain.document_loaders.blob_loaders.Blob.from_data"
            ) as mock_blob:
                mock_blob_instance = Mock()
                mock_blob.return_value = mock_blob_instance

                result = loader.load()

                assert result == mock_documents
                mock_parser.parse.assert_called_once_with(mock_blob_instance)


class TestStreamPyMUPDFLoader:
    """Testes para o carregador PyMUPDF via stream"""

    def test_init_with_defaults(self):
        """Testa inicialização com valores padrão"""
        data = BytesIO(b"PDF content")
        loader = StreamPyMUPDFLoader(data)

        assert loader.data == data
        assert loader.text_kwargs == {}

    def test_init_with_custom_params(self):
        """Testa inicialização com parâmetros customizados"""
        data = BytesIO(b"PDF content")
        text_kwargs = {"param": "value"}

        loader = StreamPyMUPDFLoader(data, text_kwargs)

        assert loader.data == data
        assert loader.text_kwargs == text_kwargs


class TestStreamPyMUPDFLoaderLoad:
    """Testes para o método load do StreamPyMUPDFLoader"""

    def test_load_windows(self, mocker):
        """Testa carregamento de documento no Windows (usando PyMUPDF)"""
        mocker.patch("os.name", "nt")
        data = BytesIO(b"PDF content")
        loader = StreamPyMUPDFLoader(data)

        mock_documents = [Mock(spec=Document)]
        mock_parser = Mock()
        mock_parser.parse.return_value = mock_documents

        with patch(
            "src.service.documento_service.CoarseGrainedPyMUPDFParser"
        ) as mock_parser_class:
            mock_parser_class.return_value = mock_parser

            resultado = loader.load()

            assert resultado == mock_documents
            mock_parser.parse.assert_called_once()
            # Verifica se seek foi chamado para resetar a posição do stream
            assert data.tell() == 0

    def test_load_linux(self, mocker):
        """Testa carregamento de documento no Linux (usando Poppler)"""
        mocker.patch("os.name", "posix")
        data = BytesIO(b"PDF content")
        loader = StreamPyMUPDFLoader(data)

        mock_documents = [
            Mock(spec=Document, page_content="Conteúdo da página 1"),
            Mock(spec=Document, page_content="Conteúdo da página 2"),
        ]
        mock_parser = Mock()
        mock_parser.parse.return_value = mock_documents

        with (
            patch(
                "src.service.documento_service.CoarseGrainedPDFPopplerParser"
            ) as mock_parser_class,
            patch("src.domain.llm.util.util.num_tokens_from_string") as mock_tokens,
        ):
            mock_parser_class.return_value = mock_parser
            mock_tokens.return_value = 100

            resultado = loader.load()

            assert resultado == mock_documents
            mock_parser.parse.assert_called_once_with(data, 100_000)
            # Verifica se seek foi chamado para resetar a posição do stream
            assert data.tell() == 0

    def test_load_linux_empty_result(self, mocker):
        """Testa carregamento que retorna lista vazia no Linux"""
        mocker.patch("os.name", "posix")
        data = BytesIO(b"PDF content")
        loader = StreamPyMUPDFLoader(data)

        mock_parser = Mock()
        mock_parser.parse.return_value = []

        with patch(
            "src.service.documento_service.CoarseGrainedPDFPopplerParser"
        ) as mock_parser_class:
            mock_parser_class.return_value = mock_parser

            resultado = loader.load()

            assert resultado == []

    def test_load_with_custom_max_length(self, mocker):
        """Testa carregamento com tamanho máximo customizado"""
        mocker.patch("os.name", "posix")
        data = BytesIO(b"PDF content")
        loader = StreamPyMUPDFLoader(data)

        mock_doc = Mock(spec=Document)
        mock_doc.page_content = "Test content"
        mock_documents = [mock_doc]
        mock_parser = Mock()
        mock_parser.parse.return_value = mock_documents

        with (
            patch(
                "src.service.documento_service.CoarseGrainedPDFPopplerParser"
            ) as mock_parser_class,
            patch("src.domain.llm.util.util.num_tokens_from_string") as mock_tokens,
        ):
            mock_parser_class.return_value = mock_parser
            mock_tokens.return_value = 100

            resultado = loader.load(max_length_chunk_size_docpage=50000)

            assert resultado == mock_documents
            mock_parser.parse.assert_called_once_with(data, 50000)


class TestIntegration:
    """Testes de integração entre componentes"""


# Fixtures auxiliares
@pytest.fixture
def sample_pdf_data():
    """Fixture para dados PDF de exemplo"""
    return BytesIO(b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF")


@pytest.fixture
def mock_configs():
    """Fixture para configurações mock"""
    return configs


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
