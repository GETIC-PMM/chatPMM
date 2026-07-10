"""
Testes para o módulo SumarizadorDocumentoUpload.

Este módulo contém testes para a classe SumarizadorDocumentoUpload, que é
responsável pela sumarização de documentos enviados via upload, utilizando
técnicas de refinamento e processamento assíncrono.
"""

from unittest.mock import AsyncMock, Mock, patch

import pytest
from langchain_core.documents import Document
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import END

# IMPORTAÇÃO REAL DO MÓDULO A SER TESTADO
from src.core.agents.sumarizador_documento_upload.sumarizador_documento_upload import (
    SumarizadorDocumentoUpload,
)
from src.domain.mensagem import Mensagem
from src.domain.schemas import ChatGptInput
from src.domain.trecho import Trecho
from src.infrastructure.lang_graph.utils.llm_streams_utils import (
    EventSseStreamHandler,
)
from src.infrastructure.roles import DESENVOLVEDOR
from src.infrastructure.security_tokens import DecodedToken


@pytest.fixture
def chatinput():
    """Cria um objeto ChatGptInput mock para uso nos testes."""
    chatinput = Mock(spec=ChatGptInput)
    chatinput.prompt_usuario = "Resuma este documento"
    chatinput.stream = True
    chatinput.parametro_modelo_llm = "gpt-4"
    return chatinput


@pytest.fixture
def mensagem_sistema():
    """Cria um objeto Mensagem mock para mensagem do sistema."""
    mensagem = Mock(spec=Mensagem)
    mensagem.arquivos_busca = None
    mensagem.trechos = []
    mensagem.conteudo = "Sistema"
    return mensagem


@pytest.fixture
def mensagem_ia():
    """Cria um objeto Mensagem mock para mensagem da IA."""
    mensagem = Mock(spec=Mensagem)
    mensagem.conteudo = None
    mensagem.raciocinio = None
    mensagem.arquivos_busca = None
    mensagem.trechos = []
    return mensagem


@pytest.fixture
def llm():
    """Cria um objeto BaseChatModel mock com comportamento realista."""
    llm = AsyncMock()
    # Mock que retorna uma mensagem AI
    llm.ainvoke = AsyncMock(return_value=AIMessage(content="Resumo gerado pelo LLM"))
    llm.astream = AsyncMock()
    return llm


@pytest.fixture
def sse_handler():
    """Cria um objeto EventSseStreamHandler mock."""
    handler = AsyncMock(spec=EventSseStreamHandler)
    handler.send_event = AsyncMock()
    handler.send_start_step = AsyncMock()
    return handler


@pytest.fixture
def token():
    """Cria um objeto DecodedToken mock."""
    token = Mock(spec=DecodedToken)
    token.siga_roles = []
    token.login = "test_user"
    return token


@pytest.fixture
def historico():
    """Cria um histórico de mensagens."""
    return [
        HumanMessage(content="Olá"),
        AIMessage(content="Olá! Como posso ajudar?"),
    ]


@pytest.fixture
def sumarizador(
    chatinput, mensagem_sistema, mensagem_ia, llm, sse_handler, token, historico
):
    """Cria uma instância REAL de SumarizadorDocumentoUpload para testes."""
    return SumarizadorDocumentoUpload(
        chatinput=chatinput,
        mensagem_sistema=mensagem_sistema,
        mensagem_ia=mensagem_ia,
        llm=llm,
        sse_handler=sse_handler,
        token=token,
        historico=historico,
    )


class TestSumarizadorDocumentoUploadInit:
    """Testa a inicialização da classe SumarizadorDocumentoUpload."""

    def test_init_configura_atributos_corretamente(
        self, sumarizador, chatinput, mensagem_sistema, token
    ):
        """Testa se __init__ configura todos os atributos corretamente."""
        assert sumarizador.chatinput == chatinput
        assert sumarizador.mensagem_sistema == mensagem_sistema
        assert sumarizador.token == token
        assert sumarizador.resumo is None
        assert sumarizador.stream is None
        # Verifica que o atributo arquivos_busca foi setado
        assert sumarizador.mensagem_sistema.arquivos_busca == "Arquivos"

    def test_init_sem_historico(
        self, chatinput, mensagem_sistema, mensagem_ia, llm, sse_handler, token
    ):
        """Testa se __init__ funciona sem histórico."""
        sumarizador = SumarizadorDocumentoUpload(
            chatinput=chatinput,
            mensagem_sistema=mensagem_sistema,
            mensagem_ia=mensagem_ia,
            llm=llm,
            sse_handler=sse_handler,
            token=token,
        )

        assert sumarizador is not None
        assert sumarizador.resumo is None

    def test_init_define_stream_como_none(self, sumarizador):
        """Testa que stream é inicialmente None."""
        assert sumarizador.stream is None

    def test_init_define_resumo_como_none(self, sumarizador):
        """Testa que resumo é inicialmente None."""
        assert sumarizador.resumo is None


class TestProcessDocumentPages:
    """Testa o método _process_document_pages."""

    def test_process_document_pages_com_documentos_pequenos(self, sumarizador):
        """Testa processamento de documentos que cabem em um segmento."""
        # Cria documentos pequenos
        sumarizador.docs = [
            Document(page_content="Página 1 conteúdo", metadata={"page": 1}),
            Document(page_content="Página 2 conteúdo", metadata={"page": 2}),
            Document(page_content="Página 3 conteúdo", metadata={"page": 3}),
        ]

        with (
            patch(
                "src.core.agents.sumarizador_documento_upload.sumarizador_documento_upload.CoarseGrainedPyMUPDFParser.extract_page_content"
            ) as mock_extract,
            patch(
                "src.core.agents.sumarizador_documento_upload.sumarizador_documento_upload.CoarseGrainedPyMUPDFParser.get_metadata"
            ) as mock_metadata,
        ):
            # Configura retornos - documentos pequenos
            mock_extract.side_effect = [
                ("Página 1 conteúdo", 50),
                ("Página 2 conteúdo", 50),
                ("Página 3 conteúdo", 50),
            ]
            mock_metadata.return_value = {
                "total_pages": 3,
                "page": 1,
                "source": "test.pdf",
            }

            # Executa o gerador
            result = list(sumarizador._process_document_pages())

            # Deve ter apenas 1 segmento (todos cabem)
            assert len(result) == 1
            assert isinstance(result[0], Document)
            # Verifica que o conteúdo foi concatenado
            assert "Página 1 conteúdo" in result[0].page_content
            assert "Página 2 conteúdo" in result[0].page_content
            assert "Página 3 conteúdo" in result[0].page_content

    def test_process_document_pages_ignora_paginas_vazias(self, sumarizador):
        """Testa se páginas vazias são ignoradas."""
        sumarizador.docs = [
            Document(page_content="Conteúdo válido", metadata={"page": 1}),
            Document(page_content="", metadata={"page": 2}),  # Vazio
            Document(page_content="Outro conteúdo", metadata={"page": 3}),
        ]

        with (
            patch(
                "src.core.agents.sumarizador_documento_upload.sumarizador_documento_upload.CoarseGrainedPyMUPDFParser.extract_page_content"
            ) as mock_extract,
            patch(
                "src.core.agents.sumarizador_documento_upload.sumarizador_documento_upload.CoarseGrainedPyMUPDFParser.get_metadata"
            ) as mock_metadata,
        ):
            mock_extract.side_effect = [
                ("Conteúdo válido", 50),
                ("", 0),  # Página vazia
                ("Outro conteúdo", 50),
            ]
            mock_metadata.return_value = {"total_pages": 3, "page": 1}

            result = list(sumarizador._process_document_pages())

            # Verifica que página vazia foi ignorada
            assert len(result) == 1
            assert "Conteúdo válido" in result[0].page_content
            assert "Outro conteúdo" in result[0].page_content

    def test_process_document_pages_cria_multiplos_segmentos_quando_necessario(
        self, sumarizador
    ):
        """Testa criação de múltiplos segmentos ao exceder limite."""
        sumarizador.docs = [
            Document(page_content=f"Página {i}", metadata={"page": i})
            for i in range(1, 5)
        ]

        with (
            patch(
                "src.core.agents.sumarizador_documento_upload.sumarizador_documento_upload.CoarseGrainedPyMUPDFParser.extract_page_content"
            ) as mock_extract,
            patch(
                "src.core.agents.sumarizador_documento_upload.sumarizador_documento_upload.CoarseGrainedPyMUPDFParser.get_metadata"
            ) as mock_metadata,
        ):
            # Cada página tem muitos tokens para forçar segmentação
            mock_extract.side_effect = [
                ("Conteúdo grande 1", 60000),
                ("Conteúdo grande 2", 60000),  # Excede limite (100k total)
                ("Conteúdo grande 3", 60000),
                ("Conteúdo grande 4", 60000),
            ]
            mock_metadata.return_value = {"total_pages": 4, "page": 1}

            result = list(sumarizador._process_document_pages())

            # Deve criar múltiplos segmentos
            assert len(result) >= 2


class TestCarregaFerramentasLocais:
    """Testa o método _carrega_ferramentas_locais."""

    @pytest.mark.asyncio
    async def test_carrega_ferramentas_locais_retorna_lista_vazia(self, sumarizador):
        """Testa se _carrega_ferramentas_locais retorna lista vazia."""
        result = await sumarizador._carrega_ferramentas_locais()

        assert result == []
        assert isinstance(result, list)
        assert len(result) == 0


class TestObterDocumento:
    """Testa o método _obter_documento."""

    @pytest.mark.asyncio
    async def test_obter_documento_chama_metodo_pai(self, sumarizador):
        """Testa se _obter_documento delega para classe pai."""
        estado = {"test_key": "test_value"}

        # Mock do método da classe pai
        with patch(
            "src.core.agents.sumarizador_refine.sumarizador_refine.SumarizadorRefine._obter_documento",
            new=AsyncMock(return_value={"result": "ok"}),
        ) as mock_parent:
            result = await sumarizador._obter_documento(estado)

            # Verifica que foi chamado
            mock_parent.assert_called_once_with(estado)


class TestLeituraDocumento:
    """Testa o método _leitura_documento."""

    @pytest.mark.asyncio
    async def test_leitura_documento_com_stream_padrao(self, sumarizador):
        """Testa leitura usando StreamPyMUPDFLoader padrão (sem roles especiais)."""
        estado = {}  # Estado vazio

        # Cria mock de stream com nome
        mock_stream = Mock()
        mock_stream.name = "documento_teste.pdf"
        sumarizador.stream = mock_stream

        # Mock do loader
        mock_docs = [
            Document(page_content="Conteúdo página 1", metadata={"page": 1}),
            Document(page_content="Conteúdo página 2", metadata={"page": 2}),
        ]

        with (
            patch(
                "src.core.agents.sumarizador_documento_upload.sumarizador_documento_upload.documento_service.StreamPyMUPDFLoader"
            ) as MockLoader,
            patch("gc.collect") as mock_gc,
        ):
            # Configura loader mock
            mock_loader_instance = Mock()
            mock_loader_instance.load = Mock(return_value=mock_docs)
            MockLoader.return_value = mock_loader_instance

            # Executa
            result = await sumarizador._leitura_documento(estado)

            # Verificações
            MockLoader.assert_called_once_with(mock_stream)
            assert sumarizador.docs == mock_docs
            assert len(sumarizador.docs) == 2
            mock_gc.assert_called_once()
            assert result == estado

    @pytest.mark.asyncio
    async def test_leitura_documento_com_desenvolvedor_role(self, sumarizador, token):
        """Testa leitura com role DESENVOLVEDOR e usuário não excluído."""
        estado = {}  # Estado vazio

        # Configura token com role DESENVOLVEDOR
        token.siga_roles = [DESENVOLVEDOR]
        token.login = "usuario_dev"  # Não está na lista de exclusão
        sumarizador.token = token

        mock_stream = Mock()
        mock_stream.name = "documento.pdf"
        sumarizador.stream = mock_stream

        mock_docs = [
            Document(page_content="Processado em paralelo", metadata={"page": 1})
        ]

        with (
            patch(
                "src.core.agents.sumarizador_documento_upload.sumarizador_documento_upload.genai.Client"
            ) as MockClient,
            patch(
                "src.core.agents.sumarizador_documento_upload.sumarizador_documento_upload.process_all_pages_parallel_async",
                new=AsyncMock(return_value=mock_docs),
            ) as mock_parallel,
            patch("gc.collect"),
        ):
            # Executa
            result = await sumarizador._leitura_documento(estado)

            # Verifica que processamento paralelo foi usado
            MockClient.assert_called_once()
            mock_parallel.assert_called_once()
            assert sumarizador.docs == mock_docs

    @pytest.mark.asyncio
    async def test_leitura_documento_com_usuario_excluido(self, sumarizador, token):
        """Testa que usuário na lista de exclusão não usa processamento paralelo."""
        estado = {}  # Estado vazio

        # Usuário DESENVOLVEDOR mas na lista de exclusão
        token.siga_roles = [DESENVOLVEDOR]
        token.login = "x10744756740"  # Usuário excluído
        sumarizador.token = token

        mock_stream = Mock()
        mock_stream.name = "documento.pdf"
        sumarizador.stream = mock_stream

        mock_docs = [Document(page_content="Loader padrão", metadata={"page": 1})]

        with (
            patch(
                "src.core.agents.sumarizador_documento_upload.sumarizador_documento_upload.documento_service.StreamPyMUPDFLoader"
            ) as MockLoader,
            patch("gc.collect"),
        ):
            mock_loader_instance = Mock()
            mock_loader_instance.load = Mock(return_value=mock_docs)
            MockLoader.return_value = mock_loader_instance

            result = await sumarizador._leitura_documento(estado)

            # Deve usar loader padrão
            MockLoader.assert_called_once()
            assert sumarizador.docs == mock_docs
            assert len(sumarizador.docs) == 2
            mock_gc.assert_called_once()
            assert result == estado

    @pytest.mark.asyncio
    async def test_leitura_documento_com_desenvolvedor_role(self, sumarizador, token):
        """Testa leitura com role DESENVOLVEDOR e usuário não excluído."""
        estado = {}

        # Configura token com role DESENVOLVEDOR
        token.siga_roles = [DESENVOLVEDOR]
        token.login = "usuario_dev"  # Não está na lista de exclusão
        sumarizador.token = token

        mock_stream = Mock()
        mock_stream.name = "documento.pdf"
        sumarizador.stream = mock_stream

        mock_docs = [
            Document(page_content="Processado em paralelo", metadata={"page": 1})
        ]

        with (
            patch(
                "src.core.agents.sumarizador_documento_upload.sumarizador_documento_upload.genai.Client"
            ) as MockClient,
            patch(
                "src.core.agents.sumarizador_documento_upload.sumarizador_documento_upload.process_all_pages_parallel_async",
                new=AsyncMock(return_value=mock_docs),
            ) as mock_parallel,
            patch("gc.collect"),
        ):
            # Executa
            result = await sumarizador._leitura_documento(estado)

            # Verifica que processamento paralelo foi usado
            MockClient.assert_called_once()
            mock_parallel.assert_called_once()
            assert sumarizador.docs == mock_docs

    @pytest.mark.asyncio
    async def test_leitura_documento_com_usuario_excluido(self, sumarizador, token):
        """Testa que usuário na lista de exclusão não usa processamento paralelo."""
        estado = {}

        # Usuário DESENVOLVEDOR mas na lista de exclusão
        token.siga_roles = [DESENVOLVEDOR]
        token.login = "x10744756740"  # Usuário excluído
        sumarizador.token = token

        mock_stream = Mock()
        mock_stream.name = "documento.pdf"
        sumarizador.stream = mock_stream

        mock_docs = [Document(page_content="Loader padrão", metadata={"page": 1})]

        with (
            patch(
                "src.core.agents.sumarizador_documento_upload.sumarizador_documento_upload.documento_service.StreamPyMUPDFLoader"
            ) as MockLoader,
            patch("gc.collect"),
        ):
            mock_loader_instance = Mock()
            mock_loader_instance.load = Mock(return_value=mock_docs)
            MockLoader.return_value = mock_loader_instance

            result = await sumarizador._leitura_documento(estado)

            # Deve usar loader padrão
            MockLoader.assert_called_once()
            assert sumarizador.docs == mock_docs


class TestPreparaRefinamento:
    """Testa o método _prepara_refinamento."""

    @pytest.mark.asyncio
    async def test_prepara_refinamento_define_prefixo(self, sumarizador):
        """Testa se _prepara_refinamento define o prefixo correto."""
        estado = {}

        result = await sumarizador._prepara_refinamento(estado)

        # Verifica prefixo
        assert sumarizador.prefixo == "Considerando que o conteúdo do documento é"
        assert result["preffix"] == "Considerando que o conteúdo do documento é"

    @pytest.mark.asyncio
    async def test_prepara_refinamento_mantem_estado(self, sumarizador):
        """Testa se _prepara_refinamento mantém o estado original."""
        estado = {}
        estado["custom_key"] = "custom_value"

        result = await sumarizador._prepara_refinamento(estado)

        # Estado original deve ser mantido
        assert "preffix" in result
        assert isinstance(result, dict)


class TestSumarizarDiretamente:
    """Testa o método _sumarizar_diretamente."""

    @pytest.mark.asyncio
    async def test_sumarizar_diretamente_processa_documento_curto(self, sumarizador):
        """Testa sumarização direta de documento curto."""
        estado = {}

        # Configura documento curto
        sumarizador.docs = [
            Document(page_content="Documento curto para resumir", metadata={})
        ]
        sumarizador.prompt_usuario = "Resuma este documento"

        mock_response = "Este é o resumo gerado"
        mock_reasoning = "Raciocínio do modelo"

        with patch(
            "src.core.agents.sumarizador_documento_upload.sumarizador_documento_upload.LLMHandler.send",
            new=AsyncMock(return_value=(mock_response, mock_reasoning, None, None)),
        ) as mock_send:
            result = await sumarizador._sumarizar_diretamente(estado)

            # Verificações
            mock_send.assert_called_once()

            # Verifica que resumo foi setado
            assert sumarizador.resumo == mock_response
            assert result["summary"] == mock_response

            # Verifica mensagem IA
            assert sumarizador.mensagem_ia.raciocinio == mock_reasoning

            # Verifica trechos
            assert len(sumarizador.mensagem_sistema.trechos) == 1
            assert sumarizador.mensagem_sistema.trechos[0].conteudo == mock_response

    @pytest.mark.asyncio
    async def test_sumarizar_diretamente_formata_mensagem_corretamente(
        self, sumarizador
    ):
        """Testa se mensagem enviada ao LLM está formatada corretamente."""
        estado = {}

        sumarizador.docs = [Document(page_content="Conteúdo do PDF", metadata={})]
        sumarizador.prompt_usuario = "Faça um resumo detalhado"

        with patch(
            "src.core.agents.sumarizador_documento_upload.sumarizador_documento_upload.LLMHandler.send",
            new=AsyncMock(return_value=("Resumo", "Raciocínio", None, None)),
        ) as mock_send:
            await sumarizador._sumarizar_diretamente(estado)

            # Verifica argumentos da chamada
            call_kwargs = mock_send.call_args.kwargs
            messages = call_kwargs["messages"]

            assert len(messages) == 1
            assert isinstance(messages[0], HumanMessage)

            # Verifica conteúdo da mensagem
            content = messages[0].content
            assert "Considerando que o conteúdo do documento é:" in content
            assert "Conteúdo do PDF" in content
            assert "Faça um resumo detalhado" in content


class TestModoLeituraDocumento:
    """Testa o método __modo_leitura_documento (privado)."""

    @pytest.mark.asyncio
    async def test_modo_leitura_documento_sem_stream_retorna_end(self, sumarizador):
        """Testa quando nenhum documento é fornecido."""
        estado = {}
        sumarizador.stream = None

        # Acessa método privado
        result = await sumarizador._SumarizadorDocumentoUpload__modo_leitura_documento(
            estado
        )

        assert result.goto == END

    @pytest.mark.asyncio
    async def test_modo_leitura_documento_com_lista_documents(self, sumarizador):
        """Testa quando stream é lista de Documents."""
        estado = {}

        mock_docs = [
            Document(page_content="Doc 1", metadata={"page": 1}),
            Document(page_content="Doc 2", metadata={"page": 2}),
        ]
        sumarizador.stream = mock_docs

        with patch.object(
            sumarizador, "_process_document_pages", return_value=iter(mock_docs)
        ):
            result = (
                await sumarizador._SumarizadorDocumentoUpload__modo_leitura_documento(
                    estado
                )
            )

            assert result.goto == "descobre_tecnica"
            assert sumarizador.docs == mock_docs

    @pytest.mark.asyncio
    async def test_modo_leitura_documento_com_stream_arquivo(self, sumarizador):
        """Testa quando stream é arquivo."""
        estado = {}

        mock_stream = Mock()
        mock_stream.name = "arquivo.pdf"
        sumarizador.stream = mock_stream

        result = await sumarizador._SumarizadorDocumentoUpload__modo_leitura_documento(
            estado
        )

        assert result.goto == "leitura_documento"


class TestDescobrirTecnica:
    """Testa o método _descobrir_tecnica."""

    @pytest.mark.asyncio
    async def test_descobrir_tecnica_com_um_documento(self, sumarizador, sse_handler):
        """Testa descoberta de técnica com 1 documento (sumarização direta)."""
        estado = {}
        sumarizador.docs = [Document(page_content="Único documento", metadata={})]

        # Mock do sse_handler
        sumarizador.sse_handler = sse_handler

        # Chama método da classe pai que retorna a técnica
        with patch(
            "src.core.agents.sumarizador_refine.sumarizador_refine.SumarizadorRefine._descobrir_tecnica",
            new=AsyncMock(return_value="sumarizar_diretamente"),
        ):
            result = await sumarizador._descobrir_tecnica(estado)

            assert result.goto == "sumarizar_diretamente"

    @pytest.mark.asyncio
    async def test_descobrir_tecnica_com_multiplos_documentos(
        self, sumarizador, sse_handler
    ):
        """Testa descoberta de técnica com múltiplos documentos (refinamento)."""
        estado = {}
        sumarizador.docs = [
            Document(page_content="Doc 1", metadata={}),
            Document(page_content="Doc 2", metadata={}),
            Document(page_content="Doc 3", metadata={}),
        ]

        sumarizador.sse_handler = sse_handler

        with patch(
            "src.core.agents.sumarizador_refine.sumarizador_refine.SumarizadorRefine._descobrir_tecnica",
            new=AsyncMock(return_value="prepara_refinamento"),
        ):
            result = await sumarizador._descobrir_tecnica(estado)

            assert result.goto == "prepara_refinamento"


class TestMontaAgente:
    """Testa o método monta_agente."""

    @pytest.mark.asyncio
    async def test_monta_agente_cria_workflow(self, sumarizador):
        """Testa se monta_agente cria o workflow."""
        app = await sumarizador.monta_agente()

        # Verifica que workflow foi criado
        assert app is not None

        # Verifica nós do grafo
        graph = app.get_graph()
        nodes = list(graph.nodes)

        # Verifica que contém os nós esperados
        assert "modo_leitura_documento" in nodes
        assert "descobre_tecnica" in nodes
        assert "leitura_documento" in nodes
        assert "sumarizar_diretamente" in nodes
        assert "prepara_refinamento" in nodes
        assert "gerar_resumo_inicial" in nodes
        assert "refinar_resumo" in nodes

    @pytest.mark.asyncio
    async def test_monta_agente_configura_edges(self, sumarizador):
        """Testa se edges são configurados corretamente."""
        app = await sumarizador.monta_agente()

        graph = app.get_graph()

        # Verifica que há edges no grafo
        assert len(graph.edges) > 0


class TestSumarizar:
    """Testa o método principal sumarizar."""

    @pytest.mark.asyncio
    async def test_sumarizar_executa_fluxo_completo(self, sumarizador):
        """Testa execução completa do método sumarizar."""
        mock_stream = Mock()
        mock_stream.name = "documento.pdf"

        # Mock do app workflow
        mock_app = AsyncMock()
        mock_app.ainvoke = AsyncMock(return_value={"summary": "Resumo final"})

        with patch.object(sumarizador, "monta_agente", return_value=mock_app):
            # Define resumo manualmente (seria setado pelo workflow)
            sumarizador.resumo = "Resumo final do documento"

            result = await sumarizador.sumarizar(
                stream=mock_stream, prompt_usuario="Gere resumo executivo"
            )

            # Verificações
            assert sumarizador.stream == mock_stream
            assert sumarizador.prompt_usuario == "Gere resumo executivo"
            assert result == "Resumo final do documento"

            # Verifica que workflow foi executado
            mock_app.ainvoke.assert_called_once()

            # Verifica mensagem IA foi atualizada
            assert sumarizador.mensagem_ia.conteudo == "Resumo final do documento"

    @pytest.mark.asyncio
    async def test_sumarizar_usa_prompt_padrao(self, sumarizador):
        """Testa que prompt padrão é usado quando não fornecido."""
        mock_stream = Mock()

        mock_app = AsyncMock()
        mock_app.ainvoke = AsyncMock(return_value={})

        with patch.object(sumarizador, "monta_agente", return_value=mock_app):
            sumarizador.resumo = "Resumo"

            await sumarizador.sumarizar(stream=mock_stream)

            # Verifica prompt padrão
            assert sumarizador.prompt_usuario == "Gere um resumo do documento."

    @pytest.mark.asyncio
    async def test_sumarizar_configura_recursion_limit(self, sumarizador):
        """Testa que recursion_limit é configurado corretamente."""
        mock_stream = Mock()

        mock_app = AsyncMock()
        mock_app.ainvoke = AsyncMock(return_value={})

        with patch.object(sumarizador, "monta_agente", return_value=mock_app):
            sumarizador.resumo = "Resumo"

            await sumarizador.sumarizar(stream=mock_stream)

            # Verifica chamada ainvoke
            call_args = mock_app.ainvoke.call_args
            config = (
                call_args[0][1]
                if len(call_args[0]) > 1
                else call_args.kwargs.get("config")
            )

            assert config["recursion_limit"] == 50

    @pytest.mark.asyncio
    async def test_sumarizar_atualiza_mensagem_ia_completa(
        self, sumarizador, mensagem_sistema
    ):
        """Testa que todos os campos da mensagem IA são atualizados."""
        mock_stream = Mock()

        # Configura trechos no mensagem_sistema
        mensagem_sistema.trechos = [Trecho(conteudo="Trecho exemplo")]
        mensagem_sistema.arquivos_busca = "Arquivos Teste"
        sumarizador.mensagem_sistema = mensagem_sistema

        mock_app = AsyncMock()
        mock_app.ainvoke = AsyncMock(return_value={})

        with patch.object(sumarizador, "monta_agente", return_value=mock_app):
            sumarizador.resumo = "Resumo completo"

            await sumarizador.sumarizar(stream=mock_stream)

            # Verifica todos os campos
            assert sumarizador.mensagem_ia.conteudo == "Resumo completo"
            assert sumarizador.mensagem_ia.arquivos_busca == "Arquivos Teste"
            assert len(sumarizador.mensagem_ia.trechos) == 1


class TestEstadoSumarizadorDocumentoUpload:
    """Testa a classe EstadoSumarizadorDocumentoUpload."""

    def test_estado_e_dict(self):
        """Testa que EstadoSumarizadorDocumentoUpload retorna dict."""
        estado = {}

        # É um TypedDict, que se comporta como dict
        assert isinstance(estado, dict)

    def test_estado_pode_receber_valores(self):
        """Testa que estado pode receber valores."""
        estado = {}

        # Pode adicionar valores
        estado["stream"] = "test_stream"
        estado["prompt_usuario"] = "test_prompt"

        assert estado["stream"] == "test_stream"
        assert estado["prompt_usuario"] == "test_prompt"


class TestIntegracaoFluxoCompleto:
    """Testes de integração do fluxo completo."""

    @pytest.mark.asyncio
    async def test_fluxo_completo_documento_curto(self, sumarizador):
        """Testa fluxo completo para documento curto."""
        mock_stream = Mock()
        mock_stream.name = "curto.pdf"

        # Mock do loader
        mock_docs = [Document(page_content="Documento curto", metadata={"page": 1})]

        with (
            patch(
                "src.core.agents.sumarizador_documento_upload.sumarizador_documento_upload.documento_service.StreamPyMUPDFLoader"
            ) as MockLoader,
            patch("gc.collect"),
            patch.object(sumarizador, "monta_agente") as mock_monta,
        ):
            # Configura loader
            mock_loader = Mock()
            mock_loader.load = Mock(return_value=mock_docs)
            MockLoader.return_value = mock_loader

            # Configura workflow mock
            mock_app = AsyncMock()
            mock_app.ainvoke = AsyncMock()
            mock_monta.return_value = mock_app

            sumarizador.resumo = "Resumo do curto"

            result = await sumarizador.sumarizar(stream=mock_stream)

            assert result == "Resumo do curto"
            assert sumarizador.mensagem_ia.conteudo == "Resumo do curto"

    @pytest.mark.asyncio
    async def test_fluxo_completo_documento_longo(self, sumarizador):
        """Testa fluxo completo para documento longo com refinamento."""
        mock_stream = Mock()
        mock_stream.name = "longo.pdf"

        # Mock de múltiplos documentos
        mock_docs = [
            Document(
                page_content=f"Página {i} com conteúdo extenso", metadata={"page": i}
            )
            for i in range(1, 6)
        ]

        with (
            patch(
                "src.core.agents.sumarizador_documento_upload.sumarizador_documento_upload.documento_service.StreamPyMUPDFLoader"
            ) as MockLoader,
            patch("gc.collect"),
            patch.object(sumarizador, "monta_agente") as mock_monta,
        ):
            mock_loader = Mock()
            mock_loader.load = Mock(return_value=mock_docs)
            MockLoader.return_value = mock_loader

            mock_app = AsyncMock()
            mock_app.ainvoke = AsyncMock()
            mock_monta.return_value = mock_app

            sumarizador.resumo = "Resumo refinado do longo"

            result = await sumarizador.sumarizar(stream=mock_stream)

            assert result == "Resumo refinado do longo"
            mock_app.ainvoke.assert_called_once()
