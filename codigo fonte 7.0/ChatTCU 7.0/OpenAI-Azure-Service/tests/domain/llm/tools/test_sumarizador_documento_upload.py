"""
Testes para o módulo SumarizadorDocumentoUpload.

Este módulo contém testes abrangentes para a classe SumarizadorDocumentoUpload,
cobrindo inicialização, sumarização de arquivos e páginas.
"""

from io import BytesIO
from unittest.mock import AsyncMock, Mock, patch

import pytest
from langchain_core.documents import Document

from src.domain.llm.tools.sumarizador_documento_upload import (
    SumarizadorDocumentoUpload,
)
from src.domain.mensagem import Mensagem
from src.domain.trecho import Trecho
from src.exceptions import ServiceException
from src.infrastructure.roles import DESENVOLVEDOR, PREVIEW
from src.infrastructure.security_tokens import DecodedToken


@pytest.fixture
def mock_decoded_token():
    """Cria um token decodificado mockado para testes."""
    token = Mock(spec=DecodedToken)
    token.login = "x12345678901"
    token.siga_roles = []
    return token


@pytest.fixture
def mock_decoded_token_desenvolvedor():
    """Cria um token decodificado com role DESENVOLVEDOR para testes."""
    token = Mock(spec=DecodedToken)
    token.login = "x12345678901"
    token.siga_roles = [DESENVOLVEDOR]
    return token


@pytest.fixture
def mock_decoded_token_preview():
    """Cria um token decodificado com role PREVIEW para testes."""
    token = Mock(spec=DecodedToken)
    token.login = "x12345678901"
    token.siga_roles = [PREVIEW]
    return token


@pytest.fixture
def mock_mensagem():
    """Cria uma mensagem mockada para testes."""
    msg = Mock(spec=Mensagem)
    msg.arquivos_busca = None
    msg.parametro_tipo_busca = None
    msg.parametro_nome_indice_busca = None
    msg.parametro_quantidade_trechos_relevantes_busca = None
    msg.trechos = []
    return msg


@pytest.fixture
def mock_llm():
    """Cria um LLM mockado para testes."""
    llm = AsyncMock()
    return llm


@pytest.fixture
def mock_stream_byteio():
    """Cria um BytesIO mockado para testes."""
    stream = BytesIO(b"PDF content")
    stream.name = "test.pdf"
    return stream


class TestSumarizadorDocumentoUploadInit:
    """Testa a inicialização da classe SumarizadorDocumentoUpload."""

    def test_init_com_prompt(self, mock_mensagem, mock_llm, mock_decoded_token):
        """Testa inicialização com prompt fornecido."""
        prompt = "Resuma o documento"
        sumarizador = SumarizadorDocumentoUpload(
            stream=True,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token,
            prompt=prompt,
        )

        assert sumarizador.prompt == prompt
        assert sumarizador.stream is True
        assert sumarizador.msg == mock_mensagem
        assert sumarizador.llm == mock_llm
        assert sumarizador.token == mock_decoded_token

    def test_init_sem_prompt(self, mock_mensagem, mock_llm, mock_decoded_token):
        """Testa inicialização sem prompt (None ou vazio)."""
        sumarizador = SumarizadorDocumentoUpload(
            stream=False,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token,
            prompt=None,
        )

        assert sumarizador.prompt is None

    def test_init_com_prompt_vazio(self, mock_mensagem, mock_llm, mock_decoded_token):
        """Testa inicialização com prompt vazio (string vazia ou só espaços)."""
        sumarizador = SumarizadorDocumentoUpload(
            stream=False,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token,
            prompt="   ",
        )

        assert sumarizador.prompt is None

    def test_init_heranca_sumarizacao_peca_processo(
        self, mock_mensagem, mock_llm, mock_decoded_token
    ):
        """Testa se SumarizadorDocumentoUpload herda corretamente de SumarizacaoPecaProcesso."""
        from src.domain.llm.tools.sumarizacao_peca_processo import (
            SumarizacaoPecaProcesso,
        )

        sumarizador = SumarizadorDocumentoUpload(
            stream=True,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token,
        )

        assert isinstance(sumarizador, SumarizacaoPecaProcesso)


class TestSumarizarArquivo:
    """Testa o método _sumarizar_arquivo."""

    @pytest.mark.asyncio
    async def test_sumarizar_arquivo_usuario_normal(
        self, mock_mensagem, mock_llm, mock_decoded_token, mock_stream_byteio
    ):
        """Testa sumarização de arquivo com usuário sem roles especiais."""
        sumarizador = SumarizadorDocumentoUpload(
            stream=True,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token,
        )

        # Mock do loader
        mock_docs = [
            Document(page_content="Conteúdo página 1"),
            Document(page_content="Conteúdo página 2"),
        ]

        with patch(
            "src.domain.llm.tools.sumarizador_documento_upload.documento_service.StreamPyMUPDFLoader"
        ) as mock_loader_class:
            mock_loader = Mock()
            mock_loader.load.return_value = mock_docs
            mock_loader_class.return_value = mock_loader

            # Mock do _sumarizar_paginas
            with patch.object(
                sumarizador, "_sumarizar_paginas", new_callable=AsyncMock
            ) as mock_sumarizar_paginas:
                mock_sumarizar_paginas.return_value = "Resumo do documento"

                resultado = await sumarizador._sumarizar_arquivo(mock_stream_byteio)

                assert resultado == "Resumo do documento"
                mock_loader.load.assert_called_once()
                mock_sumarizar_paginas.assert_called_once_with(mock_docs)

                # Verifica se msg foi atualizado
                assert mock_mensagem.arquivos_busca == "Arquivos"
                assert mock_mensagem.parametro_tipo_busca is None
                assert mock_mensagem.parametro_nome_indice_busca is None
                assert mock_mensagem.parametro_quantidade_trechos_relevantes_busca == 1
                assert len(mock_mensagem.trechos) == 1
                assert isinstance(mock_mensagem.trechos[0], Trecho)

    @pytest.mark.asyncio
    async def test_sumarizar_arquivo_desenvolvedor(
        self,
        mock_mensagem,
        mock_llm,
        mock_decoded_token_desenvolvedor,
        mock_stream_byteio,
    ):
        """Testa sumarização de arquivo com usuário DESENVOLVEDOR (processamento paralelo)."""
        sumarizador = SumarizadorDocumentoUpload(
            stream=True,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token_desenvolvedor,
        )

        mock_docs = [
            Document(page_content="Conteúdo página 1"),
            Document(page_content="Conteúdo página 2"),
        ]

        with patch("src.domain.llm.tools.sumarizador_documento_upload.genai.Client"):
            with patch(
                "src.domain.llm.tools.sumarizador_documento_upload.process_all_pages_parallel_async",
                new_callable=AsyncMock,
            ) as mock_parallel_process:
                mock_parallel_process.return_value = mock_docs

                with patch.object(
                    sumarizador, "_sumarizar_paginas", new_callable=AsyncMock
                ) as mock_sumarizar_paginas:
                    mock_sumarizar_paginas.return_value = "Resumo do documento"

                    resultado = await sumarizador._sumarizar_arquivo(mock_stream_byteio)

                    assert resultado == "Resumo do documento"
                    mock_parallel_process.assert_called_once()
                    mock_sumarizar_paginas.assert_called_once_with(mock_docs)

    @pytest.mark.asyncio
    async def test_sumarizar_arquivo_preview(
        self, mock_mensagem, mock_llm, mock_decoded_token_preview, mock_stream_byteio
    ):
        """Testa sumarização de arquivo com usuário PREVIEW (processamento paralelo)."""
        sumarizador = SumarizadorDocumentoUpload(
            stream=True,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token_preview,
        )

        mock_docs = [
            Document(page_content="Conteúdo página 1"),
            Document(page_content="Conteúdo página 2"),
        ]

        with patch("src.domain.llm.tools.sumarizador_documento_upload.genai.Client"):
            with patch(
                "src.domain.llm.tools.sumarizador_documento_upload.process_all_pages_parallel_async",
                new_callable=AsyncMock,
            ) as mock_parallel_process:
                mock_parallel_process.return_value = mock_docs

                with patch.object(
                    sumarizador, "_sumarizar_paginas", new_callable=AsyncMock
                ) as mock_sumarizar_paginas:
                    mock_sumarizar_paginas.return_value = "Resumo do documento"

                    resultado = await sumarizador._sumarizar_arquivo(mock_stream_byteio)

                    assert resultado == "Resumo do documento"
                    mock_parallel_process.assert_called_once()

    @pytest.mark.asyncio
    async def test_sumarizar_arquivo_usuario_excluido(
        self,
        mock_mensagem,
        mock_llm,
        mock_decoded_token_desenvolvedor,
        mock_stream_byteio,
    ):
        """Testa sumarização de arquivo com usuário na lista de exclusão."""
        # Altera o login para um usuário na lista de exclusão
        mock_decoded_token_desenvolvedor.login = "x10744756740"

        sumarizador = SumarizadorDocumentoUpload(
            stream=True,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token_desenvolvedor,
        )

        mock_docs = [
            Document(page_content="Conteúdo página 1"),
            Document(page_content="Conteúdo página 2"),
        ]

        with patch(
            "src.domain.llm.tools.sumarizador_documento_upload.documento_service.StreamPyMUPDFLoader"
        ) as mock_loader_class:
            mock_loader = Mock()
            mock_loader.load.return_value = mock_docs
            mock_loader_class.return_value = mock_loader

            with patch.object(
                sumarizador, "_sumarizar_paginas", new_callable=AsyncMock
            ) as mock_sumarizar_paginas:
                mock_sumarizar_paginas.return_value = "Resumo do documento"

                resultado = await sumarizador._sumarizar_arquivo(mock_stream_byteio)

                # Deve usar o loader normal, não o paralelo
                assert resultado == "Resumo do documento"
                mock_loader.load.assert_called_once()

    @pytest.mark.asyncio
    async def test_sumarizar_arquivo_sem_mensagem(
        self, mock_llm, mock_decoded_token, mock_stream_byteio
    ):
        """Testa sumarização de arquivo quando msg é None."""
        sumarizador = SumarizadorDocumentoUpload(
            stream=True, msg=None, llm=mock_llm, token=mock_decoded_token
        )

        mock_docs = [
            Document(page_content="Conteúdo página 1"),
            Document(page_content="Conteúdo página 2"),
        ]

        with patch(
            "src.domain.llm.tools.sumarizador_documento_upload.documento_service.StreamPyMUPDFLoader"
        ) as mock_loader_class:
            mock_loader = Mock()
            mock_loader.load.return_value = mock_docs
            mock_loader_class.return_value = mock_loader

            with patch.object(
                sumarizador, "_sumarizar_paginas", new_callable=AsyncMock
            ) as mock_sumarizar_paginas:
                mock_sumarizar_paginas.return_value = "Resumo do documento"

                resultado = await sumarizador._sumarizar_arquivo(mock_stream_byteio)

                # Não deve dar erro, apenas não atualiza msg
                assert resultado == "Resumo do documento"


class TestSumarizarPaginas:
    """Testa o método _sumarizar_paginas."""

    @pytest.mark.asyncio
    async def test_sumarizar_paginas_com_sucesso(
        self, mock_mensagem, mock_llm, mock_decoded_token
    ):
        """Testa sumarização de páginas sem prompt (usa preffix=None)."""
        sumarizador = SumarizadorDocumentoUpload(
            stream=True,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token,
        )

        mock_pages = [
            Document(page_content="Conteúdo página 1"),
            Document(page_content="Conteúdo página 2"),
        ]

        with patch.object(
            sumarizador, "_gerar_resumo_final_focado", new_callable=AsyncMock
        ) as mock_gerar_resumo:
            mock_gerar_resumo.return_value = {"output_text": "Resumo final"}

            resultado = await sumarizador._sumarizar_paginas(mock_pages)

            assert resultado == "Resumo final"
            mock_gerar_resumo.assert_called_once_with(
                mock_pages, preffix=None, input_prompt=None
            )

    @pytest.mark.asyncio
    async def test_sumarizar_paginas_com_prompt(
        self, mock_mensagem, mock_llm, mock_decoded_token
    ):
        """Testa sumarização de páginas com prompt fornecido."""
        sumarizador = SumarizadorDocumentoUpload(
            stream=True,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token,
            prompt="Extraia os principais pontos",
        )

        mock_pages = [
            Document(page_content="Conteúdo página 1"),
            Document(page_content="Conteúdo página 2"),
        ]

        with patch.object(
            sumarizador, "_gerar_resumo_final_focado", new_callable=AsyncMock
        ) as mock_gerar_resumo:
            mock_gerar_resumo.return_value = {"output_text": "Principais pontos"}

            resultado = await sumarizador._sumarizar_paginas(mock_pages)

            assert resultado == "Principais pontos"
            mock_gerar_resumo.assert_called_once_with(
                mock_pages,
                preffix="Conteúdo do documento",
                input_prompt="Extraia os principais pontos",
            )

    @pytest.mark.asyncio
    async def test_sumarizar_paginas_lista_vazia(
        self, mock_mensagem, mock_llm, mock_decoded_token
    ):
        """Testa sumarização de páginas com lista vazia (deve lançar exceção)."""
        sumarizador = SumarizadorDocumentoUpload(
            stream=True,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token,
        )

        with pytest.raises(ServiceException) as exc_info:
            await sumarizador._sumarizar_paginas([])

        assert "Nenhum texto foi encontrado no documento" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_sumarizar_paginas_none(
        self, mock_mensagem, mock_llm, mock_decoded_token
    ):
        """Testa sumarização de páginas com None (deve lançar exceção)."""
        sumarizador = SumarizadorDocumentoUpload(
            stream=True,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token,
        )

        with pytest.raises(ServiceException) as exc_info:
            await sumarizador._sumarizar_paginas(None)

        assert "Nenhum texto foi encontrado no documento" in str(exc_info.value)


class TestSumarizar:
    """Testa o método principal sumarizar."""

    @pytest.mark.asyncio
    async def test_sumarizar_com_byteio(
        self, mock_mensagem, mock_llm, mock_decoded_token, mock_stream_byteio
    ):
        """Testa sumarização com BytesIO (arquivo)."""
        sumarizador = SumarizadorDocumentoUpload(
            stream=True,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token,
        )

        with patch.object(
            sumarizador, "_sumarizar_arquivo", new_callable=AsyncMock
        ) as mock_sumarizar_arquivo:
            mock_sumarizar_arquivo.return_value = "Resumo do arquivo"

            resultado = await sumarizador.sumarizar(mock_stream_byteio)

            assert resultado == "Resumo do arquivo"
            mock_sumarizar_arquivo.assert_called_once_with(mock_stream_byteio)

    @pytest.mark.asyncio
    async def test_sumarizar_com_lista_documentos(
        self, mock_mensagem, mock_llm, mock_decoded_token
    ):
        """Testa sumarização com lista de Documents."""
        sumarizador = SumarizadorDocumentoUpload(
            stream=True,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token,
        )

        mock_docs = [
            Document(page_content="Conteúdo página 1"),
            Document(page_content="Conteúdo página 2"),
        ]

        with patch.object(
            sumarizador, "_sumarizar_paginas", new_callable=AsyncMock
        ) as mock_sumarizar_paginas:
            mock_sumarizar_paginas.return_value = "Resumo das páginas"

            resultado = await sumarizador.sumarizar(mock_docs)

            assert resultado == "Resumo das páginas"
            mock_sumarizar_paginas.assert_called_once_with(mock_docs)

    @pytest.mark.asyncio
    async def test_sumarizar_com_lista_vazia(
        self, mock_mensagem, mock_llm, mock_decoded_token
    ):
        """Testa sumarização com lista vazia (passa pela verificação isinstance, mas falha em _sumarizar_paginas)."""
        sumarizador = SumarizadorDocumentoUpload(
            stream=True,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token,
        )

        # Lista vazia passa pela verificação isinstance porque all([]) == True
        # Mas falha em _sumarizar_paginas que levanta ServiceException
        with pytest.raises(ServiceException) as exc_info:
            await sumarizador.sumarizar([])

        assert "Erro ao sumarizar o documento" in str(exc_info.value)
        assert "Nenhum texto foi encontrado no documento" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_sumarizar_com_lista_mista(
        self, mock_mensagem, mock_llm, mock_decoded_token
    ):
        """Testa sumarização com lista contendo não-Documents."""
        sumarizador = SumarizadorDocumentoUpload(
            stream=True,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token,
        )

        # Lista mista não passa pela verificação isinstance
        mock_lista = [Document(page_content="teste"), "string", 123]

        with patch.object(
            sumarizador, "_sumarizar_arquivo", new_callable=AsyncMock
        ) as mock_sumarizar_arquivo:
            mock_sumarizar_arquivo.return_value = "Resultado"

            resultado = await sumarizador.sumarizar(mock_lista)

            mock_sumarizar_arquivo.assert_called_once_with(mock_lista)

    @pytest.mark.asyncio
    async def test_sumarizar_com_excecao(
        self, mock_mensagem, mock_llm, mock_decoded_token, mock_stream_byteio
    ):
        """Testa sumarização quando ocorre exceção."""
        sumarizador = SumarizadorDocumentoUpload(
            stream=True,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token,
        )

        with patch.object(
            sumarizador, "_sumarizar_arquivo", new_callable=AsyncMock
        ) as mock_sumarizar_arquivo:
            mock_sumarizar_arquivo.side_effect = ValueError("Erro de teste")

            with pytest.raises(ServiceException) as exc_info:
                await sumarizador.sumarizar(mock_stream_byteio)

            assert "Erro ao sumarizar o documento" in str(exc_info.value)
            assert "Erro de teste" in str(exc_info.value)


class TestGetTool:
    """Testa o método get_tool."""

    def test_get_tool_retorna_none(self, mock_mensagem, mock_llm, mock_decoded_token):
        """Testa que get_tool retorna None (método não implementado)."""
        sumarizador = SumarizadorDocumentoUpload(
            stream=True,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token,
        )

        result = sumarizador.get_tool()

        assert result is None


class TestIntegracaoCompleta:
    """Testa integração completa do fluxo de sumarização."""

    @pytest.mark.asyncio
    async def test_fluxo_completo_arquivo_simples(
        self, mock_mensagem, mock_llm, mock_decoded_token, mock_stream_byteio
    ):
        """Testa fluxo completo de sumarização de arquivo simples."""
        sumarizador = SumarizadorDocumentoUpload(
            stream=True,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token,
            prompt="Resuma o documento",
        )

        mock_docs = [Document(page_content="Conteúdo do documento")]

        with patch(
            "src.domain.llm.tools.sumarizador_documento_upload.documento_service.StreamPyMUPDFLoader"
        ) as mock_loader_class:
            mock_loader = Mock()
            mock_loader.load.return_value = mock_docs
            mock_loader_class.return_value = mock_loader

            with patch.object(
                sumarizador, "_gerar_resumo_final_focado", new_callable=AsyncMock
            ) as mock_gerar_resumo:
                mock_gerar_resumo.return_value = {"output_text": "Resumo gerado"}

                resultado = await sumarizador.sumarizar(mock_stream_byteio)

                assert resultado == "Resumo gerado"
                assert mock_mensagem.arquivos_busca == "Arquivos"
                assert len(mock_mensagem.trechos) == 1
                assert mock_mensagem.trechos[0].conteudo == "Resumo gerado"

    @pytest.mark.asyncio
    async def test_fluxo_completo_lista_documentos(
        self, mock_mensagem, mock_llm, mock_decoded_token
    ):
        """Testa fluxo completo com lista de documentos pré-carregados."""
        sumarizador = SumarizadorDocumentoUpload(
            stream=True,
            msg=mock_mensagem,
            llm=mock_llm,
            token=mock_decoded_token,
        )

        mock_docs = [
            Document(page_content="Página 1"),
            Document(page_content="Página 2"),
        ]

        with patch.object(
            sumarizador, "_gerar_resumo_final_focado", new_callable=AsyncMock
        ) as mock_gerar_resumo:
            mock_gerar_resumo.return_value = {"output_text": "Resumo completo"}

            resultado = await sumarizador.sumarizar(mock_docs)

            assert resultado == "Resumo completo"
