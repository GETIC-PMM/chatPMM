"""
Testes para o módulo e_controle_retriever.

Este módulo testa a funcionalidade do EControleRetriever que realiza
buscas híbridas (vetorial + semântica) no índice E-Controle do Azure
Cognitive Search.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest
from langchain.docstore.document import Document

from src.core.retriever.e_controle_retriever import EControleRetriever
from src.domain.mensagem import Mensagem
from src.domain.nome_indice_enum import NomeIndiceEnum
from src.domain.papel_enum import PapelEnum
from src.domain.tipo_busca_enum import TipoBuscaEnum
from src.domain.trecho import Trecho


@pytest.fixture
def mensagem_sistema_e_controle():
    """
    Cria uma mensagem de sistema para testes do E-Controle.

    Returns:
        Mensagem: Instância de mensagem com papel de sistema
    """
    from datetime import datetime

    return Mensagem(
        papel=PapelEnum.SYSTEM,
        conteudo="Você é um assistente do E-Controle",
        chat_id="test-chat-e-controle-123",
        codigo="1",
        data_envio=datetime.now(),
    )


@pytest.fixture
def mock_llm():
    """
    Cria um mock de modelo LLM para testes.

    Returns:
        MagicMock: Mock configurado do modelo LLM
    """
    llm = MagicMock()
    llm.callbacks = []
    return llm


@pytest.fixture
def retriever_e_controle(mensagem_sistema_e_controle, mock_llm):
    """
    Cria uma instância de EControleRetriever para testes.

    Args:
        mensagem_sistema_e_controle: Mensagem de sistema
        mock_llm: Mock do modelo LLM

    Returns:
        EControleRetriever: Instância configurada do retriever
    """
    return EControleRetriever(
        system_message=mensagem_sistema_e_controle,
        usr_roles=["ROLE_USER"],
        login="usuario.teste",
        llm=mock_llm,
        prompt_usuario="Qual é o status do processo?",
        acao_controle="AC-2024-001",
        top_k=5,
    )


class TestEControleRetriever:
    """Testes para a classe EControleRetriever."""

    @pytest.mark.asyncio
    async def test_init(self, retriever_e_controle, mensagem_sistema_e_controle):
        """
        Testa a inicialização do EControleRetriever.

        Valida que todos os atributos são corretamente atribuídos
        durante a construção da instância.
        """
        assert retriever_e_controle.system_message == mensagem_sistema_e_controle
        assert retriever_e_controle.login == "usuario.teste"
        assert retriever_e_controle.acao_controle == "AC-2024-001"
        assert retriever_e_controle.prompt_usuario == "Qual é o status do processo?"
        assert retriever_e_controle.top_k == 5
        assert retriever_e_controle.usr_roles == ["ROLE_USER"]

    @pytest.mark.asyncio
    async def test_get_pergunta_parafraseada_sucesso(
        self, retriever_e_controle, mocker
    ):
        """
        Testa a paráfrase da pergunta do usuário.

        Valida que o LLM consegue reformular a pergunta para otimizar
        a busca textual, removendo artigos e termos comuns.
        """
        # Arrange
        query = "O que é o processo do TCU relacionado ao tema X?"
        resposta_esperada = "processo tema X"

        mock_chain = AsyncMock()
        mock_chain.ainvoke = AsyncMock(return_value=resposta_esperada)

        mock_prompt = MagicMock()
        mock_prompt.__or__ = lambda self, other: MagicMock(
            __or__=lambda self, other: mock_chain
        )
        mock_prompt.format = MagicMock(return_value="formatted prompt")

        mocker.patch(
            "src.core.retriever.e_controle_retriever.ChatPromptTemplate.from_template",
            return_value=mock_prompt,
        )

        # Act
        resultado = await retriever_e_controle._get_pergunta_parafraseada(query)

        # Assert
        assert resultado == resposta_esperada
        mock_chain.ainvoke.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_pergunta_parafraseada_com_callbacks(
        self, retriever_e_controle, mocker
    ):
        """
        Testa paráfrase da pergunta com callbacks configurados.

        Valida que quando há callbacks no LLM, o sistema tenta
        atualizar o prompt via callback.set_prompt().
        """
        # Arrange
        query = "Buscar informações sobre auditoria"
        resposta_esperada = "auditoria"

        mock_callback = MagicMock()
        mock_callback.set_prompt = MagicMock()
        retriever_e_controle.llm.callbacks = [mock_callback]

        mock_chain = AsyncMock()
        mock_chain.ainvoke = AsyncMock(return_value=resposta_esperada)

        mock_prompt = MagicMock()
        mock_prompt.__or__ = lambda self, other: MagicMock(
            __or__=lambda self, other: mock_chain
        )
        mock_prompt.format = MagicMock(return_value="formatted prompt")

        mocker.patch(
            "src.core.retriever.e_controle_retriever.ChatPromptTemplate.from_template",
            return_value=mock_prompt,
        )

        # Act
        resultado = await retriever_e_controle._get_pergunta_parafraseada(query)

        # Assert
        assert resultado == resposta_esperada
        mock_callback.set_prompt.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_sucesso(self, retriever_e_controle, mocker):
        """
        Testa recuperação bem-sucedida de trechos relevantes.

        Valida que a busca híbrida no E-Controle retorna documentos
        corretamente formatados com metadados adequados.
        """
        # Arrange
        mock_docs_cs = [
            {
                "id": "doc-001",
                "acao_controle": "AC-2024-001",
                "file_name": "relatorio_auditoria.pdf",
                "conteudo": "Este é o conteúdo do documento",
                "resumo": "Resumo do documento",
                "@search.score": 0.95,
                "@search.rerankerScore": 3.5,
            },
            {
                "id": "doc-002",
                "acao_controle": "AC-2024-001",
                "file_name": "parecer_tecnico.pdf",
                "conteudo": "Conteúdo do parecer técnico",
                "resumo": "Resumo do parecer",
                "@search.score": 0.88,
                "@search.rerankerScore": 3.2,
            },
        ]

        async def async_gen_docs():
            """Async generator que retorna documentos."""
            for doc in mock_docs_cs:
                yield doc

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=async_gen_docs()
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.EControleCS",
            return_value=mock_cogs_instance,
        )

        mocker.patch.object(
            retriever_e_controle,
            "_get_pergunta_parafraseada",
            new_callable=AsyncMock,
            return_value="auditoria",
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.BaseChatTCURetriever.set_data_atualizacao_base_conhecimento",
            new_callable=AsyncMock,
        )

        # Act
        resultado = await retriever_e_controle.get_trechos_relevantes()

        # Assert
        assert len(resultado) == 2
        assert all(isinstance(doc, Document) for doc in resultado)
        # Validar que os metadados estão no cabeçalho
        cabecalho = resultado[0].page_content.split("[/CABECALHO_ECONTROLE]")[0]
        assert "acao_controle=AC-2024-001" in cabecalho
        assert "file_name=relatorio_auditoria.pdf" in cabecalho
        assert "codigo_ged=" in cabecalho
        assert resultado[0].metadata["source"] == "relatorio_auditoria.pdf"
        assert resultado[0].metadata["acao_controle"] == "AC-2024-001"
        assert resultado[0].metadata["reranker_score"] == 3.5

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_sem_acao_controle(self, retriever_e_controle):
        """
        Testa erro quando acao_controle está vazio.

        Valida que uma exceção ValueError é lançada quando
        acao_controle não está definido.
        """
        # Arrange
        retriever_e_controle.acao_controle = ""

        # Act & Assert
        with pytest.raises(ValueError, match="acao_controle não pode estar vazio"):
            await retriever_e_controle.get_trechos_relevantes()

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_sem_acao_controle_none(
        self, retriever_e_controle
    ):
        """
        Testa erro quando acao_controle é None.

        Valida que uma exceção ValueError é lançada quando
        acao_controle é None.
        """
        # Arrange
        retriever_e_controle.acao_controle = None

        # Act & Assert
        with pytest.raises(ValueError, match="acao_controle não pode estar vazio"):
            await retriever_e_controle.get_trechos_relevantes()

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_com_resumo_vazio(
        self, retriever_e_controle, mocker
    ):
        """
        Testa recuperação quando resumo está vazio.

        Valida que quando o resumo não existe, o sistema usa
        apenas o conteúdo para construir o trecho.
        """
        # Arrange
        mock_docs_cs = [
            {
                "id": "doc-003",
                "acao_controle": "AC-2024-001",
                "file_name": "documento.pdf",
                "conteudo": "Conteúdo principal",
                "resumo": None,
                "@search.score": 0.85,
            }
        ]

        async def async_gen_docs():
            """Async generator que retorna documentos."""
            for doc in mock_docs_cs:
                yield doc

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=async_gen_docs()
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.EControleCS",
            return_value=mock_cogs_instance,
        )

        mocker.patch.object(
            retriever_e_controle,
            "_get_pergunta_parafraseada",
            new_callable=AsyncMock,
            return_value="busca",
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.BaseChatTCURetriever.set_data_atualizacao_base_conhecimento",
            new_callable=AsyncMock,
        )

        # Act
        resultado = await retriever_e_controle.get_trechos_relevantes()

        # Assert
        assert len(resultado) == 1
        # Validar que os metadados estão no cabeçalho
        cabecalho = resultado[0].page_content.split("[/CABECALHO_ECONTROLE]")[0]
        assert "acao_controle=AC-2024-001" in cabecalho
        assert "file_name=documento.pdf" in cabecalho
        # Validar que conteúdo está após o cabeçalho
        assert "Conteúdo: Conteúdo principal" in resultado[0].page_content
        # O código strip() converte None em string vazia ''
        assert resultado[0].metadata["resumo"] == ""

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_com_conteudo_vazio_usa_resumo(
        self, retriever_e_controle, mocker
    ):
        """
        Testa recuperação quando conteúdo está vazio.

        Valida que quando o conteúdo está vazio, o sistema usa
        o resumo como fallback.
        """
        # Arrange
        mock_docs_cs = [
            {
                "id": "doc-004",
                "acao_controle": "AC-2024-001",
                "file_name": "documento_resumido.pdf",
                "conteudo": "",
                "resumo": "Apenas resumo disponível",
                "@search.score": 0.90,
            }
        ]

        async def async_gen_docs():
            """Async generator que retorna documentos."""
            for doc in mock_docs_cs:
                yield doc

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=async_gen_docs()
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.EControleCS",
            return_value=mock_cogs_instance,
        )

        mocker.patch.object(
            retriever_e_controle,
            "_get_pergunta_parafraseada",
            new_callable=AsyncMock,
            return_value="resumo",
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.BaseChatTCURetriever.set_data_atualizacao_base_conhecimento",
            new_callable=AsyncMock,
        )

        # Act
        resultado = await retriever_e_controle.get_trechos_relevantes()

        # Assert
        assert len(resultado) == 1
        assert "Conteúdo: Apenas resumo disponível" in resultado[0].page_content

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_atualiza_system_message(
        self, retriever_e_controle, mocker
    ):
        """
        Testa atualização da system_message após busca.

        Valida que os atributos da mensagem do sistema são
        corretamente atualizados com metadados da busca.
        """
        # Arrange
        mock_docs_cs = [
            {
                "id": "doc-005",
                "acao_controle": "AC-2024-001",
                "file_name": "relatorio.pdf",
                "conteudo": "Texto do relatório",
                "resumo": "Resumo",
                "@search.score": 0.92,
            }
        ]

        async def async_gen_docs():
            """Async generator que retorna documentos."""
            for doc in mock_docs_cs:
                yield doc

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=async_gen_docs()
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.EControleCS",
            return_value=mock_cogs_instance,
        )

        mocker.patch.object(
            retriever_e_controle,
            "_get_pergunta_parafraseada",
            new_callable=AsyncMock,
            return_value="relatório",
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.BaseChatTCURetriever.set_data_atualizacao_base_conhecimento",
            new_callable=AsyncMock,
        )

        # Act
        await retriever_e_controle.get_trechos_relevantes()

        # Assert
        assert retriever_e_controle.system_message.arquivos_busca == "E-Controle"
        assert len(retriever_e_controle.system_message.trechos) == 1
        assert isinstance(retriever_e_controle.system_message.trechos[0], Trecho)
        assert (
            retriever_e_controle.system_message.parametro_tipo_busca
            == TipoBuscaEnum.ADA
        )
        assert (
            retriever_e_controle.system_message.parametro_nome_indice_busca
            == NomeIndiceEnum.E_CONTROLE
        )
        assert (
            retriever_e_controle.system_message.parametro_quantidade_trechos_relevantes_busca
            == 5
        )

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_com_top_k_none(
        self, retriever_e_controle, mocker
    ):
        """
        Testa busca quando top_k é None.

        Valida que quando top_k é None, o sistema usa 5 como padrão
        na chamada ao Cognitive Search.
        """
        # Arrange
        retriever_e_controle.top_k = None

        mock_docs_cs = []

        async def async_gen_docs():
            """Async generator que retorna documentos."""
            for doc in mock_docs_cs:
                yield doc

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=async_gen_docs()
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.EControleCS",
            return_value=mock_cogs_instance,
        )

        mocker.patch.object(
            retriever_e_controle,
            "_get_pergunta_parafraseada",
            new_callable=AsyncMock,
            return_value="teste",
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.BaseChatTCURetriever.set_data_atualizacao_base_conhecimento",
            new_callable=AsyncMock,
        )

        # Act
        await retriever_e_controle.get_trechos_relevantes()

        # Assert
        call_args = mock_cogs_instance.buscar_trechos_relevantes.call_args
        assert call_args.kwargs["top"] == 5

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_filtro_correto(
        self, retriever_e_controle, mocker
    ):
        """
        Testa que o filtro OData é construído corretamente.

        Valida que o filtro de acao_controle é formatado
        adequadamente para o Cognitive Search.
        """
        # Arrange
        mock_docs_cs = []

        async def async_gen_docs():
            """Async generator que retorna documentos."""
            for doc in mock_docs_cs:
                yield doc

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=async_gen_docs()
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.EControleCS",
            return_value=mock_cogs_instance,
        )

        mocker.patch.object(
            retriever_e_controle,
            "_get_pergunta_parafraseada",
            new_callable=AsyncMock,
            return_value="filtro teste",
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.BaseChatTCURetriever.set_data_atualizacao_base_conhecimento",
            new_callable=AsyncMock,
        )

        # Act
        await retriever_e_controle.get_trechos_relevantes()

        # Assert
        call_args = mock_cogs_instance.buscar_trechos_relevantes.call_args
        assert call_args.kwargs["filtro"] == "acao_controle eq 'AC-2024-001'"

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_remove_quebras_linha(
        self, retriever_e_controle, mocker
    ):
        """
        Testa remoção de quebras de linha do conteúdo.

        Valida que caracteres chr(10) e chr(13) são removidos
        do conteúdo dos documentos.
        """
        # Arrange
        mock_docs_cs = [
            {
                "id": "doc-006",
                "acao_controle": "AC-2024-001",
                "file_name": "doc_com_quebras.pdf",
                "conteudo": f"Linha 1{chr(10)}Linha 2{chr(13)}Linha 3",
                "resumo": "Resumo",
                "@search.score": 0.88,
            }
        ]

        async def async_gen_docs():
            """Async generator que retorna documentos."""
            for doc in mock_docs_cs:
                yield doc

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=async_gen_docs()
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.EControleCS",
            return_value=mock_cogs_instance,
        )

        mocker.patch.object(
            retriever_e_controle,
            "_get_pergunta_parafraseada",
            new_callable=AsyncMock,
            return_value="quebras",
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.BaseChatTCURetriever.set_data_atualizacao_base_conhecimento",
            new_callable=AsyncMock,
        )

        # Act
        resultado = await retriever_e_controle.get_trechos_relevantes()

        # Assert
        # Quebras de linha chr(10) e chr(13) são removidas apenas do conteúdo do documento
        # mas o page_content tem \n nas linhas de "Ação de Controle" e "Arquivo"
        # Validar que os metadados estão no cabeçalho
        cabecalho = resultado[0].page_content.split("[/CABECALHO_ECONTROLE]")[0]
        assert "acao_controle=AC-2024-001" in cabecalho
        # Validar que quebras de linha foram removidas do conteúdo
        conteudo_texto = resultado[0].page_content.split("[/CABECALHO_ECONTROLE]\n\n")[
            -1
        ]
        conteudo_linha = conteudo_texto.split("Conteúdo: ")[1]
        assert chr(10) not in conteudo_linha
        assert chr(13) not in conteudo_linha
        assert "Linha 1 Linha 2 Linha 3" in conteudo_linha

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_cria_trecho_objeto(
        self, retriever_e_controle, mocker
    ):
        """
        Testa criação de objetos Trecho.

        Valida que cada documento é convertido em um objeto Trecho
        com todos os atributos corretos.
        """
        # Arrange
        mock_docs_cs = [
            {
                "id": "doc-007",
                "acao_controle": "AC-2024-001",
                "file_name": "arquivo_teste.pdf",
                "conteudo": "Conteúdo de teste",
                "resumo": "Resumo de teste",
                "@search.score": 0.97,
                "blob": "https://storage.azure.com/blob123",
            }
        ]

        async def async_gen_docs():
            """Async generator que retorna documentos."""
            for doc in mock_docs_cs:
                yield doc

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=async_gen_docs()
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.EControleCS",
            return_value=mock_cogs_instance,
        )

        mocker.patch.object(
            retriever_e_controle,
            "_get_pergunta_parafraseada",
            new_callable=AsyncMock,
            return_value="teste",
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.BaseChatTCURetriever.set_data_atualizacao_base_conhecimento",
            new_callable=AsyncMock,
        )

        # Act
        await retriever_e_controle.get_trechos_relevantes()

        # Assert
        trechos = retriever_e_controle.system_message.trechos
        assert len(trechos) == 1
        assert trechos[0].pagina_arquivo is None
        assert "Conteúdo de teste" in trechos[0].conteudo
        assert trechos[0].parametro_tamanho_trecho is None
        assert trechos[0].search_score == 0.97
        assert trechos[0].id_registro == "doc-007"
        assert trechos[0].link_sistema == "https://storage.azure.com/blob123"

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_blob_ausente(
        self, retriever_e_controle, mocker
    ):
        """
        Testa quando campo blob está ausente no documento.

        Valida que quando o campo blob não existe, o link_sistema
        do Trecho é definido como string vazia.
        """
        # Arrange
        mock_docs_cs = [
            {
                "id": "doc-008",
                "acao_controle": "AC-2024-001",
                "file_name": "sem_blob.pdf",
                "conteudo": "Conteúdo sem blob",
                "resumo": "Resumo",
                "@search.score": 0.80,
            }
        ]

        async def async_gen_docs():
            """Async generator que retorna documentos."""
            for doc in mock_docs_cs:
                yield doc

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=async_gen_docs()
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.EControleCS",
            return_value=mock_cogs_instance,
        )

        mocker.patch.object(
            retriever_e_controle,
            "_get_pergunta_parafraseada",
            new_callable=AsyncMock,
            return_value="sem blob",
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.BaseChatTCURetriever.set_data_atualizacao_base_conhecimento",
            new_callable=AsyncMock,
        )

        # Act
        await retriever_e_controle.get_trechos_relevantes()

        # Assert
        trechos = retriever_e_controle.system_message.trechos
        assert len(trechos) == 1
        assert trechos[0].link_sistema == ""

    @pytest.mark.asyncio
    async def test_aget_relevant_documents(self, retriever_e_controle, mocker):
        """
        Testa método _aget_relevant_documents.

        Valida que o método delega corretamente para
        get_trechos_relevantes e atualiza prompt_usuario.
        """
        # Arrange
        mock_docs_cs = [
            {
                "id": "doc-test",
                "acao_controle": "AC-2024-001",
                "file_name": "teste.pdf",
                "conteudo": "Conteúdo teste",
                "resumo": "Resumo teste",
                "@search.score": 0.90,
            }
        ]

        async def async_gen_docs():
            """Async generator que retorna documentos."""
            for doc in mock_docs_cs:
                yield doc

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=async_gen_docs()
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.EControleCS",
            return_value=mock_cogs_instance,
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.EControleRetriever._get_pergunta_parafraseada",
            new_callable=AsyncMock,
            return_value="teste",
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.BaseChatTCURetriever.set_data_atualizacao_base_conhecimento",
            new_callable=AsyncMock,
        )

        mock_run_manager = MagicMock()
        query = "Nova pergunta de teste"

        # Act
        resultado = await retriever_e_controle._aget_relevant_documents(
            query, run_manager=mock_run_manager
        )

        # Assert
        assert retriever_e_controle.prompt_usuario == query
        assert len(resultado) == 1
        assert isinstance(resultado[0], Document)

    @pytest.mark.asyncio
    async def test_execute(self, retriever_e_controle, mocker):
        """
        Testa execução do retriever.

        Valida que o método execute delega corretamente para
        get_trechos_relevantes.
        """
        # Arrange
        mock_docs_cs = [
            {
                "id": "doc-exec",
                "acao_controle": "AC-2024-001",
                "file_name": "exec.pdf",
                "conteudo": "Documento de execução",
                "resumo": "Resumo exec",
                "@search.score": 0.93,
            }
        ]

        async def async_gen_docs():
            """Async generator que retorna documentos."""
            for doc in mock_docs_cs:
                yield doc

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=async_gen_docs()
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.EControleCS",
            return_value=mock_cogs_instance,
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.EControleRetriever._get_pergunta_parafraseada",
            new_callable=AsyncMock,
            return_value="execução",
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.BaseChatTCURetriever.set_data_atualizacao_base_conhecimento",
            new_callable=AsyncMock,
        )

        # Act
        resultado = await retriever_e_controle.execute()

        # Assert
        assert len(resultado) == 1
        assert isinstance(resultado[0], Document)

    @pytest.mark.asyncio
    async def test_execute_com_historico(self, retriever_e_controle, mocker):
        """
        Testa execução do retriever com histórico.

        Valida que o método execute aceita parâmetro de histórico
        mas não o utiliza (compatibilidade com interface).
        """
        # Arrange
        mock_docs_cs = [
            {
                "id": "doc-hist",
                "acao_controle": "AC-2024-001",
                "file_name": "historico.pdf",
                "conteudo": "Documento com histórico",
                "resumo": "Resumo histórico",
                "@search.score": 0.89,
            }
        ]

        async def async_gen_docs():
            """Async generator que retorna documentos."""
            for doc in mock_docs_cs:
                yield doc

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=async_gen_docs()
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.EControleCS",
            return_value=mock_cogs_instance,
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.EControleRetriever._get_pergunta_parafraseada",
            new_callable=AsyncMock,
            return_value="histórico",
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.BaseChatTCURetriever.set_data_atualizacao_base_conhecimento",
            new_callable=AsyncMock,
        )

        historico_mock = [MagicMock()]

        # Act
        resultado = await retriever_e_controle.execute(historico=historico_mock)

        # Assert
        assert len(resultado) == 1
        assert isinstance(resultado[0], Document)

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_configuracao_busca(
        self, retriever_e_controle, mocker
    ):
        """
        Testa configuração correta da busca híbrida.

        Valida que todos os parâmetros da busca híbrida são
        passados corretamente para o EControleCS.
        """
        # Arrange
        mock_docs_cs = []

        async def async_gen_docs():
            """Async generator que retorna documentos."""
            for doc in mock_docs_cs:
                yield doc

        mock_cogs_instance = MagicMock()
        mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
            return_value=async_gen_docs()
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.EControleCS",
            return_value=mock_cogs_instance,
        )

        mocker.patch.object(
            retriever_e_controle,
            "_get_pergunta_parafraseada",
            new_callable=AsyncMock,
            return_value="configuração",
        )

        mocker.patch(
            "src.core.retriever.e_controle_retriever.BaseChatTCURetriever.set_data_atualizacao_base_conhecimento",
            new_callable=AsyncMock,
        )

        # Act
        await retriever_e_controle.get_trechos_relevantes()

        # Assert
        call_args = mock_cogs_instance.buscar_trechos_relevantes.call_args
        assert call_args.kwargs["search_text"] == "configuração"
        assert call_args.kwargs["using_vectors"] is True
        assert call_args.kwargs["query_type"] == "semantic"
        assert (
            call_args.kwargs["semantic_configuration_name"]
            == "cfg-semantica-e-controle-embedding"
        )
        assert call_args.kwargs["search_fields"] is None
        assert "id" in call_args.kwargs["selecao"]
        assert "acao_controle" in call_args.kwargs["selecao"]
        assert "file_name" in call_args.kwargs["selecao"]
        assert "conteudo" in call_args.kwargs["selecao"]
        assert "resumo" in call_args.kwargs["selecao"]
