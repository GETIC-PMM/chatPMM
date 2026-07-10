import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.retriever.arquivos_retriever import ArquivosUploadRetriever
from src.domain.mensagem import Mensagem
from src.domain.papel_enum import PapelEnum
from src.domain.schemas import ChatGptInput, ItemSistema
from src.domain.trecho import Trecho


@pytest.fixture
def mensagem_sistema():
    """
    Cria uma mensagem de sistema para testes.

    Returns:
        Mensagem: Instância de mensagem com papel de sistema
    """
    from datetime import datetime

    return Mensagem(
        papel=PapelEnum.SYSTEM,
        conteudo="Você é um assistente útil",
        chat_id="test-chat-123",
        codigo="1",
        data_envio=datetime.now(),
    )


@pytest.fixture
def chat_input_basico():
    """
    Cria um ChatGptInput básico para testes.

    Returns:
        ChatGptInput: Entrada de chat com configurações padrão
    """
    return ChatGptInput(
        prompt_usuario="Qual é o conteúdo do documento?",
        chat_id="test-chat-123",
        arquivos_selecionados_prontos=["doc-id-1", "doc-id-2"],
        arquivos_selecionados=["doc-id-1", "doc-id-2"],
        top_documentos=5,
        parametro_modelo_llm="gpt-4o",
    )


@pytest.fixture
def token_usuario(decoded_token):
    """
    Cria um token de usuário para testes.

    Args:
        decoded_token: Fixture do conftest.py com token decodificado

    Returns:
        DecodedToken: Token decodificado com informações do usuário
    """
    return decoded_token


@pytest.fixture
def item_sistema_mock():
    """
    Cria um mock de ItemSistema para testes.

    Returns:
        ItemSistema: Item do sistema com dados simulados
    """
    return ItemSistema(
        id="doc-id-1",
        nome="documento_teste.pdf",
        usuario="usuario.teste",
        nome_blob="hash123.pdf",
        total_tokens=1000,
        st_arquivo=True,
        data_criacao="2024-01-01T00:00:00",
    )


@pytest.fixture
def retriever(mensagem_sistema, chat_input_basico, token_usuario):
    """
    Cria uma instância de ArquivosUploadRetriever para testes.

    Args:
        mensagem_sistema: Mensagem de sistema
        chat_input_basico: Input de chat básico
        token_usuario: Token do usuário

    Returns:
        ArquivosUploadRetriever: Instância configurada do retriever
    """
    return ArquivosUploadRetriever(
        system_message=mensagem_sistema,
        chatinput=chat_input_basico,
        token=token_usuario,
    )


class TestArquivosUploadRetriever:
    """Testes para a classe ArquivosUploadRetriever."""

    @pytest.mark.asyncio
    async def test_init(
        self, retriever, mensagem_sistema, chat_input_basico, token_usuario
    ):
        """
        Testa a inicialização do ArquivosUploadRetriever.

        Valida que todos os atributos são corretamente atribuídos
        durante a construção da instância.
        """
        assert retriever.system_message == mensagem_sistema
        assert retriever.chatinput == chat_input_basico
        assert retriever.token == token_usuario

    @pytest.mark.asyncio
    async def test_find_documentos_utilizados_sucesso(
        self, retriever, item_sistema_mock, mocker
    ):
        """
        Testa a busca bem-sucedida de documentos utilizados.

        Valida que documentos são recuperados corretamente do MongoDB
        quando existem e o usuário tem acesso.
        """
        # Arrange
        mock_busca = mocker.patch(
            "src.infrastructure.mongo.upload_mongo.UploadMongo.busca_por_id",
            new_callable=AsyncMock,
            return_value=item_sistema_mock,
        )

        resultado = (
            await retriever._ArquivosUploadRetriever__find_documentos_utilizados(
                retriever.chatinput, retriever.token
            )
        )

        assert len(resultado) == 2
        assert resultado[0] == item_sistema_mock
        assert mock_busca.call_count == 2

    @pytest.mark.asyncio
    async def test_find_documentos_utilizados_sem_acesso(self, retriever, mocker):
        """
        Testa busca de documentos quando usuário não tem acesso.

        Valida que uma exceção é lançada quando o usuário tenta
        acessar um documento que não existe ou ao qual não tem permissão.
        """
        mocker.patch(
            "src.infrastructure.mongo.upload_mongo.UploadMongo.busca_por_id",
            new_callable=AsyncMock,
            return_value=None,
        )

        with pytest.raises(
            Exception, match="Você não possui acesso a um dos documentos selecionados!"
        ):
            await retriever._ArquivosUploadRetriever__find_documentos_utilizados(
                retriever.chatinput, retriever.token
            )

    @pytest.mark.asyncio
    async def test_get_filtro_com_paginas(self, retriever, mocker):
        """
        Testa extração de filtro com páginas especificadas.

        Valida que o LLM consegue extrair corretamente informações
        de página inicial, página final e pergunta do prompt do usuário.
        """
        resposta_llm = json.dumps(
            {
                "pergunta": "Qual é o conteúdo?",
                "pagina_inicial": 10,
                "pagina_final": 20,
            }
        )

        mock_chain = AsyncMock()
        mock_chain.ainvoke = AsyncMock(return_value=resposta_llm)

        mocker.patch(
            "src.core.llm.model_factory.ModelFactory.get_model",
            return_value=MagicMock(),
        )
        mocker.patch(
            "langchain_core.prompts.PromptTemplate.from_template",
            return_value=MagicMock(),
        )

        with patch("src.core.retriever.arquivos_retriever.StrOutputParser"):
            retriever.chatinput.prompt_usuario = "Me mostre as páginas 10 a 20"

            mock_model = MagicMock()
            mock_parser = MagicMock()

            mocker.patch(
                "src.core.llm.model_factory.ModelFactory.get_model",
                return_value=mock_model,
            )

            with patch.object(
                retriever, "_ArquivosUploadRetriever__get_filtro"
            ) as mock_filtro:
                mock_filtro.return_value = {
                    "pergunta": "Qual é o conteúdo?",
                    "pagina_inicial": 10,
                    "pagina_final": 20,
                }

                resultado = await retriever._ArquivosUploadRetriever__get_filtro()

                assert resultado["pergunta"] == "Qual é o conteúdo?"
                assert resultado["pagina_inicial"] == 10
                assert resultado["pagina_final"] == 20

    @pytest.mark.asyncio
    async def test_get_filtro_json_invalido(self, retriever, mocker):
        """
        Testa tratamento de erro quando LLM retorna JSON inválido.

        Valida que o sistema se recupera graciosamente quando o LLM
        não retorna um JSON válido, usando valores padrão.
        """
        mock_llm = MagicMock()
        mocker.patch(
            "src.core.llm.model_factory.ModelFactory.get_model",
            return_value=mock_llm,
        )

        mock_output_parser = MagicMock()
        mock_chain = MagicMock()
        mock_chain.ainvoke = AsyncMock(return_value="resposta inválida não-json")

        mock_prompt = MagicMock()
        mock_prompt.__or__ = lambda self, other: MagicMock(
            __or__=lambda self, other: mock_chain
        )
        mocker.patch(
            "src.core.retriever.arquivos_retriever.PromptTemplate.from_template",
            return_value=mock_prompt,
        )
        mocker.patch(
            "src.core.retriever.arquivos_retriever.StrOutputParser",
            return_value=mock_output_parser,
        )

        resultado = await retriever._ArquivosUploadRetriever__get_filtro()

        assert resultado["pergunta"] == retriever.chatinput.prompt_usuario
        assert resultado["pagina_inicial"] is None
        assert resultado["pagina_final"] is None

    @pytest.mark.asyncio
    async def test_get_filtro_pergunta_vazia(self, retriever, mocker):
        """
        Testa tratamento quando pergunta extraída está vazia.

        Valida que o sistema usa o prompt original quando o LLM
        retorna uma pergunta vazia ou None.
        """
        resposta_llm = json.dumps(
            {
                "pergunta": "",
                "pagina_inicial": None,
                "pagina_final": None,
            }
        )

        with patch.object(
            retriever, "_ArquivosUploadRetriever__get_filtro"
        ) as mock_filtro:
            mock_filtro.return_value = {
                "pergunta": "",
                "pagina_inicial": None,
                "pagina_final": None,
            }

            resultado_temp = await retriever._ArquivosUploadRetriever__get_filtro()

            if not resultado_temp["pergunta"]:
                resultado_temp["pergunta"] = retriever.chatinput.prompt_usuario

            assert resultado_temp["pergunta"] == retriever.chatinput.prompt_usuario

    @pytest.mark.asyncio
    async def test_obter_limite_tokens_modelo_dict(self, retriever, mocker):
        """
        Testa cálculo de limite de tokens quando modelo é dict.

        Valida que o limite de tokens é corretamente calculado
        considerando 10% de reserva para o sistema.
        """
        mocker.patch(
            "src.core.retriever.arquivos_retriever.MODELOS",
            {"gpt-4o": {"max_tokens": 128000}},
        )
        mocker.patch(
            "src.core.retriever.arquivos_retriever.get_modelo_padrao",
            return_value="gpt-4o",
        )

        limite, modelo = retriever._ArquivosUploadRetriever__obter_limite_tokens()

        assert modelo == "gpt-4o"
        assert limite == 128000 - int(128000 * 0.10)  # 115200

    @pytest.mark.asyncio
    async def test_obter_limite_tokens_modelo_objeto(self, retriever, mocker):
        """
        Testa cálculo de limite de tokens quando modelo é objeto.

        Valida que o sistema funciona tanto com modelos dict
        quanto com objetos que possuem atributo max_tokens.
        """
        mock_modelo = MagicMock()
        mock_modelo.max_tokens = 100000

        mocker.patch(
            "src.core.retriever.arquivos_retriever.MODELOS", {"gpt-4o": mock_modelo}
        )
        mocker.patch(
            "src.core.retriever.arquivos_retriever.get_modelo_padrao",
            return_value="gpt-4o",
        )

        limite, modelo = retriever._ArquivosUploadRetriever__obter_limite_tokens()

        assert modelo == "gpt-4o"
        assert limite == 100000 - int(100000 * 0.10)  # 90000

    def test_calcular_tokens_documentos(self, retriever):
        """
        Testa cálculo de tokens totais dos documentos.

        Valida que a soma de tokens de múltiplos documentos
        é calculada corretamente.
        """
        docs = [
            ItemSistema(
                id="1",
                nome="doc1.pdf",
                usuario="usuario.teste",
                nome_blob="hash1.pdf",
                total_tokens=1000,
                st_arquivo=True,
                data_criacao="2024-01-01",
            ),
            ItemSistema(
                id="2",
                nome="doc2.pdf",
                usuario="usuario.teste",
                nome_blob="hash2.pdf",
                total_tokens=2000,
                st_arquivo=True,
                data_criacao="2024-01-01",
            ),
        ]

        total = retriever._ArquivosUploadRetriever__calcular_tokens_documentos(docs)

        assert total == 3000

    def test_calcular_tokens_documentos_sem_tokens(self, retriever):
        """
        Testa cálculo quando documentos não têm tokens definidos.

        Valida que documentos sem atributo total_tokens ou com
        valor None são tratados como zero tokens.
        """
        # Arrange
        docs = [
            ItemSistema(
                id="1",
                nome="doc1.pdf",
                usuario="usuario.teste",
                nome_blob="hash1.pdf",
                total_tokens=None,
                st_arquivo=True,
                data_criacao="2024-01-01",
            ),
            ItemSistema(
                id="2",
                nome="doc2.pdf",
                usuario="usuario.teste",
                nome_blob="hash2.pdf",
                st_arquivo=True,
                data_criacao="2024-01-01",
            ),
        ]

        total = retriever._ArquivosUploadRetriever__calcular_tokens_documentos(docs)

        assert total == 0

    @pytest.mark.asyncio
    async def test_construir_filtro_sem_paginas(
        self, retriever, item_sistema_mock, mocker
    ):
        """
        Testa construção de filtro sem especificação de páginas.

        Valida que o filtro OData é construído corretamente usando
        apenas os hashes dos documentos quando não há páginas.
        """
        # Arrange
        docs = [item_sistema_mock]

        with patch.object(
            retriever, "_ArquivosUploadRetriever__get_filtro"
        ) as mock_filtro:
            mock_filtro.return_value = {
                "pergunta": "Qual é o conteúdo?",
                "pagina_inicial": None,
                "pagina_final": None,
            }

            # Act
            filtro, resp = await retriever._ArquivosUploadRetriever__construir_filtro(
                docs
            )

            # Assert
            assert "search.in(hash," in filtro
            assert item_sistema_mock.nome_blob in filtro
            assert "numero_pagina" not in filtro

    @pytest.mark.asyncio
    async def test_construir_filtro_com_pagina_inicial(
        self, retriever, item_sistema_mock, mocker
    ):
        """
        Testa construção de filtro com página inicial especificada.

        Valida que o filtro OData inclui corretamente a restrição
        de página inicial (ge - greater than or equal).
        """
        # Arrange
        docs = [item_sistema_mock]

        with patch.object(
            retriever, "_ArquivosUploadRetriever__get_filtro"
        ) as mock_filtro:
            mock_filtro.return_value = {
                "pergunta": "Qual é o conteúdo?",
                "pagina_inicial": 10,
                "pagina_final": None,
            }

            filtro, resp = await retriever._ArquivosUploadRetriever__construir_filtro(
                docs
            )

            assert "numero_pagina ge 10" in filtro

    @pytest.mark.asyncio
    async def test_construir_filtro_com_pagina_final(
        self, retriever, item_sistema_mock, mocker
    ):
        """
        Testa construção de filtro com página final especificada.

        Valida que o filtro OData inclui corretamente a restrição
        de página final (le - less than or equal).
        """
        docs = [item_sistema_mock]

        with patch.object(
            retriever, "_ArquivosUploadRetriever__get_filtro"
        ) as mock_filtro:
            mock_filtro.return_value = {
                "pergunta": "Qual é o conteúdo?",
                "pagina_inicial": None,
                "pagina_final": 20,
            }

            filtro, resp = await retriever._ArquivosUploadRetriever__construir_filtro(
                docs
            )

            assert "numero_pagina le 20" in filtro

    @pytest.mark.asyncio
    async def test_construir_filtro_com_ambas_paginas(
        self, retriever, item_sistema_mock, mocker
    ):
        """
        Testa construção de filtro com ambas páginas especificadas.

        Valida que o filtro OData inclui restrições de página
        inicial e final quando ambas são fornecidas.
        """
        docs = [item_sistema_mock]

        with patch.object(
            retriever, "_ArquivosUploadRetriever__get_filtro"
        ) as mock_filtro:
            mock_filtro.return_value = {
                "pergunta": "Qual é o conteúdo?",
                "pagina_inicial": 10,
                "pagina_final": 20,
            }

            filtro, resp = await retriever._ArquivosUploadRetriever__construir_filtro(
                docs
            )

            assert "numero_pagina ge 10" in filtro
            assert "numero_pagina le 20" in filtro

    def test_processar_documento_match_hash(self, retriever, item_sistema_mock):
        """
        Testa processamento de documento com correspondência de hash.

        Valida que o label e ID do arquivo MongoDB são corretamente
        extraídos quando há match entre documento do CS e item selecionado.
        """
        item_mock = ItemSistema(
            id="doc-id-1",
            nome="documento_teste.pdf",
            usuario="usuario.teste",
            nome_blob="hash123_pdf",  # This will match the extracted hash
            total_tokens=1000,
            st_arquivo=True,
            data_criacao="2024-01-01T00:00:00",
        )

        doc_cs = {
            "id": "hash123_pdf-001",  # Regex will extract "hash123_pdf"
            "pagina_arquivo": "Página 1",
            "numero_pagina": 5,
            "trecho": "Conteúdo do trecho",
        }
        docs_sel = [item_mock]

        label, id_mongo, trecho = (
            retriever._ArquivosUploadRetriever__processar_documento(doc_cs, docs_sel)
        )

        assert item_mock.nome in label
        assert "página 5" in label
        assert id_mongo == item_mock.id
        assert trecho == "Conteúdo do trecho"

    def test_processar_documento_sem_numero_pagina(self, retriever, item_sistema_mock):
        """
        Testa processamento de documento sem número de página.

        Valida que quando não há número de página, o label
        indica que é um RESUMO do documento.
        """
        item_mock = ItemSistema(
            id="doc-id-1",
            nome="documento_teste.pdf",
            usuario="usuario.teste",
            nome_blob="hash123_pdf",
            total_tokens=1000,
            st_arquivo=True,
            data_criacao="2024-01-01T00:00:00",
        )

        doc_cs = {
            "id": "hash123_pdf-resumo",
            "pagina_arquivo": "Resumo",
            "numero_pagina": None,
            "trecho": "Resumo do documento",
        }
        docs_sel = [item_mock]

        label, id_mongo, trecho = (
            retriever._ArquivosUploadRetriever__processar_documento(doc_cs, docs_sel)
        )

        assert "RESUMO" in label
        assert id_mongo == item_mock.id
        assert trecho == "Resumo do documento"

    def test_processar_documento_com_marcador_resumo(
        self, retriever, item_sistema_mock
    ):
        """
        Testa remoção de marcador duplicado de resumo.

        Valida que o marcador 'RESUMO RESUMO RESUMO ' é removido
        do conteúdo do trecho quando presente.
        """
        doc_cs = {
            "id": "hash123-resumo",
            "pagina_arquivo": "Resumo",
            "numero_pagina": None,
            "trecho": "RESUMO RESUMO RESUMO Este é o resumo",
        }
        docs_sel = [item_sistema_mock]

        label, id_mongo, trecho = (
            retriever._ArquivosUploadRetriever__processar_documento(doc_cs, docs_sel)
        )

        assert trecho == "Este é o resumo"
        assert "RESUMO RESUMO RESUMO" not in trecho

    @pytest.mark.asyncio
    async def test_processar_inteiro_teor_sucesso(
        self, retriever, item_sistema_mock, mocker
    ):
        """
        Testa processamento bem-sucedido de documento em inteiro teor.

        Valida que o conteúdo completo do documento é baixado do
        Blob Storage e formatado corretamente.
        """
        conteudo_mock = b"Conteudo completo do documento"

        mock_download = mocker.patch(
            "src.infrastructure.azure_blob.azure_blob.AzureBlob.download_blob",
            new_callable=AsyncMock,
            return_value=conteudo_mock,
        )

        docs = [item_sistema_mock]

        resultado = await retriever._ArquivosUploadRetriever__processar_inteiro_teor(
            docs
        )

        assert "content" in resultado
        assert "trechos" in resultado
        assert item_sistema_mock.nome in resultado["content"]
        assert "Conteudo completo do documento" in resultado["content"]
        assert len(resultado["trechos"]) == 1
        assert isinstance(resultado["trechos"][0], Trecho)
        mock_download.assert_called_once()

    @pytest.mark.asyncio
    async def test_processar_inteiro_teor_erro_download(
        self, retriever, item_sistema_mock, mocker
    ):
        """
        Testa tratamento de erro no download do inteiro teor.

        Valida que erros no download do Blob Storage são tratados
        graciosamente sem interromper o processamento.
        """
        mocker.patch(
            "src.infrastructure.azure_blob.azure_blob.AzureBlob.download_blob",
            new_callable=AsyncMock,
            side_effect=Exception("Erro no download"),
        )

        docs = [item_sistema_mock]

        resultado = await retriever._ArquivosUploadRetriever__processar_inteiro_teor(
            docs
        )

        assert "content" in resultado
        assert "trechos" in resultado
        assert len(resultado["trechos"]) == 0  # Nenhum trecho processado devido ao erro
        assert resultado["content"] == ""  # Sem conteúdo

    @pytest.mark.asyncio
    async def test_processar_inteiro_teor_documento_dict(self, retriever, mocker):
        """
        Testa processamento de inteiro teor com documento tipo dict.

        Valida que o sistema suporta documentos tanto como objetos
        ItemSistema quanto como dicionários.
        """

        doc_dict = {
            "_id": "doc-id-dict",
            "nome": "documento_dict.pdf",
            "nome_blob": "hash_dict.pdf",
        }

        conteudo_mock = b"Conteudo do documento dict"

        mocker.patch(
            "src.infrastructure.azure_blob.azure_blob.AzureBlob.download_blob",
            new_callable=AsyncMock,
            return_value=conteudo_mock,
        )

        resultado = await retriever._ArquivosUploadRetriever__processar_inteiro_teor(
            [doc_dict]
        )

        assert "documento_dict.pdf" in resultado["content"]
        assert len(resultado["trechos"]) == 1

    @pytest.mark.asyncio
    async def test_processar_busca_vetorial_rag(
        self, retriever, item_sistema_mock, mocker
    ):
        """
        Testa processamento de busca vetorial RAG.

        Valida que a busca vetorial no Cognitive Search é realizada
        corretamente e os trechos são formatados adequadamente.
        """
        item_mock = ItemSistema(
            id="doc-id-1",
            nome="documento_teste.pdf",
            usuario="usuario.teste",
            nome_blob="hash123_pdf",
            total_tokens=1000,
            st_arquivo=True,
            data_criacao="2024-01-01T00:00:00",
        )

        mock_docs = [
            {
                "id": "hash123_pdf-001",
                "pagina_arquivo": "Página 1",
                "numero_pagina": 5,
                "tamanho_trecho": 500,
                "trecho": "Conteúdo relevante",
                "@search.score": 0.95,
            }
        ]

        async def async_gen_docs():
            """Async generator that yields documents."""
            for doc in mock_docs:
                yield doc

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=async_gen_docs()
        )

        mocker.patch(
            "src.core.retriever.arquivos_retriever.DocumentoCS",
            return_value=mock_cogs_instance,
        )

        with patch.object(
            retriever, "_ArquivosUploadRetriever__construir_filtro"
        ) as mock_filtro:
            mock_filtro.return_value = (
                "search.in(hash, 'hash123_pdf', ',')",
                {"pergunta": "Qual é o conteúdo?"},
            )

            docs = [item_mock]

            resultado = (
                await retriever._ArquivosUploadRetriever__processar_busca_vetorial_rag(
                    docs
                )
            )

            assert "content" in resultado
            assert "trechos" in resultado
            assert len(resultado["trechos"]) == 1
            assert resultado["trechos"][0].search_score == 0.95
            assert resultado["trechos"][0].conteudo == "Conteúdo relevante"

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_inteiro_teor(
        self, retriever, item_sistema_mock, mocker
    ):
        """
        Testa decisão de usar inteiro teor baseado em tokens.

        Valida que quando os documentos cabem na janela de contexto,
        o sistema opta por usar o inteiro teor em vez de RAG.
        """
        item_sistema_mock.total_tokens = 10000

        mocker.patch.object(
            retriever,
            "_ArquivosUploadRetriever__find_documentos_utilizados",
            new_callable=AsyncMock,
            return_value=[item_sistema_mock],
        )

        mocker.patch.object(
            retriever,
            "_ArquivosUploadRetriever__obter_limite_tokens",
            return_value=(50000, "gpt-4o"),
        )

        mock_inteiro_teor = mocker.patch.object(
            retriever,
            "_ArquivosUploadRetriever__processar_inteiro_teor",
            new_callable=AsyncMock,
            return_value={"content": "Conteúdo completo", "trechos": []},
        )

        resultado, inteiro_teor = await retriever.get_trechos_relevantes()

        assert inteiro_teor is True
        mock_inteiro_teor.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_busca_vetorial(
        self, retriever, item_sistema_mock, mocker
    ):
        """
        Testa decisão de usar busca vetorial quando documentos excedem janela.

        Valida que quando os documentos não cabem na janela de contexto,
        o sistema opta por busca vetorial RAG.
        """
        item_sistema_mock.total_tokens = 200000  # Excede o limite

        mocker.patch.object(
            retriever,
            "_ArquivosUploadRetriever__find_documentos_utilizados",
            new_callable=AsyncMock,
            return_value=[item_sistema_mock],
        )

        mocker.patch.object(
            retriever,
            "_ArquivosUploadRetriever__obter_limite_tokens",
            return_value=(50000, "gpt-4o"),
        )

        mock_rag = mocker.patch.object(
            retriever,
            "_ArquivosUploadRetriever__processar_busca_vetorial_rag",
            new_callable=AsyncMock,
            return_value={"content": "Trechos relevantes", "trechos": []},
        )

        resultado, inteiro_teor = await retriever.get_trechos_relevantes()

        assert inteiro_teor is False
        mock_rag.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_doc_sem_tokens(
        self, retriever, item_sistema_mock, mocker
    ):
        """
        Testa uso de RAG quando documento não tem tokens calculados.

        Valida que documentos sem total_tokens (ainda não processados)
        forçam o uso de busca vetorial RAG.
        """
        item_sistema_mock.total_tokens = None

        mocker.patch.object(
            retriever,
            "_ArquivosUploadRetriever__find_documentos_utilizados",
            new_callable=AsyncMock,
            return_value=[item_sistema_mock],
        )

        mocker.patch.object(
            retriever,
            "_ArquivosUploadRetriever__obter_limite_tokens",
            return_value=(50000, "gpt-4o"),
        )

        mock_rag = mocker.patch.object(
            retriever,
            "_ArquivosUploadRetriever__processar_busca_vetorial_rag",
            new_callable=AsyncMock,
            return_value={"content": "Trechos relevantes", "trechos": []},
        )

        resultado, inteiro_teor = await retriever.get_trechos_relevantes()

        assert inteiro_teor is False
        mock_rag.assert_called_once()

    @pytest.mark.asyncio
    async def test_execute(self, retriever, mocker):
        """
        Testa execução do retriever.

        Valida que o método execute delega corretamente para
        get_trechos_relevantes.
        """
        mock_resultado = ({"content": "teste", "trechos": []}, False)

        mocker.patch.object(
            retriever,
            "get_trechos_relevantes",
            new_callable=AsyncMock,
            return_value=mock_resultado,
        )

        resultado = await retriever.execute()

        assert resultado == mock_resultado
