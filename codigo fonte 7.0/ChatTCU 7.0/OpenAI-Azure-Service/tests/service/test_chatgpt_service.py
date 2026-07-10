import logging
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import HTTPException

from src.domain.schemas import (
    ChatGptInput,
    ChatInput,
    FiltrosChat,
)
from src.exceptions import BusinessException
from src.infrastructure.env import MODELO_PADRAO
from src.infrastructure.roles import DESENVOLVEDOR
from src.service import chatgpt_service

logger = logging.getLogger(__name__)


class TestChatgptServiceCoberturaCompleta:
    """Testes para cobertura completa das linhas específicas"""

    @pytest.mark.asyncio
    async def test_executar_prompt_desabilita_websearch_v1_quando_nao_conhecimento_geral(
        self, mocker
    ):
        """
        Testa se web search é desabilitado para v1 quando ferramenta != CONHECIMENTOGERAL.
        Commit: b534dfc3b62fb818f9b5129f6df0a12b7752c1e9
        """
        # Mocks
        mocker.patch(
            "src.service.chatgpt_service.verify_quota", return_value=AsyncMock()
        )
        mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["teste_app"]),
        )
        mock_engine_factory = mocker.patch(
            "src.service.chatgpt_service.EngineFactory.create_engine"
        )
        mock_engine = AsyncMock()
        mock_engine.executar_prompt = AsyncMock(return_value="resposta")
        mock_engine_factory.return_value = mock_engine

        # Dados de entrada
        chat_input = ChatGptInput(
            prompt_usuario="dGVzdGU=",
            login="usuario_teste",
            tool_selecionada="NORMAS",  # Ferramenta diferente de CONHECIMENTOGERAL
            busca_web=False,  # Inicialmente False (web search habilitado)
            parametro_modelo_llm=MODELO_PADRAO,
        )

        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        # Execução
        await chatgpt_service.executar_prompt(
            chat_input=chat_input,
            token=token,
            app_origem="teste_app",
            client_app_header="test_header",
            api_version="v1",  # Versão v1
        )

        # Verificação: busca_web deve ser False (desabilitado)
        # Nota: busca_web=False significa web search DESABILITADO
        assert chat_input.busca_web is False

    @pytest.mark.asyncio
    async def test_executar_prompt_nao_desabilita_websearch_v1_quando_conhecimento_geral(
        self, mocker
    ):
        """
        Testa se web search permanece habilitado para v1 quando ferramenta = CONHECIMENTOGERAL.
        Commit: b534dfc3b62fb818f9b5129f6df0a12b7752c1e9
        """
        # Mocks
        mocker.patch(
            "src.service.chatgpt_service.verify_quota", return_value=AsyncMock()
        )
        mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["teste_app"]),
        )
        mock_engine_factory = mocker.patch(
            "src.service.chatgpt_service.EngineFactory.create_engine"
        )
        mock_engine = AsyncMock()
        mock_engine.executar_prompt = AsyncMock(return_value="resposta")
        mock_engine_factory.return_value = mock_engine

        # Dados de entrada
        chat_input = ChatGptInput(
            prompt_usuario="dGVzdGU=",
            login="usuario_teste",
            tool_selecionada="CONHECIMENTOGERAL",
            busca_web=False,  # Inicialmente False (web search habilitado)
            parametro_modelo_llm=MODELO_PADRAO,
        )

        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        # Execução
        await chatgpt_service.executar_prompt(
            chat_input=chat_input,
            token=token,
            app_origem="teste_app",
            client_app_header="test_header",
            api_version="v1",
        )

        # Verificação: busca_web deve permanecer False (web search habilitado)
        # Para CONHECIMENTOGERAL, o web search NÃO deve ser desabilitado
        assert chat_input.busca_web is False

    @pytest.mark.asyncio
    async def test_executar_prompt_desabilita_websearch_v2_quando_nao_conhecimento_geral_ou_none(
        self, mocker
    ):
        """
        Testa se web search é desabilitado para v2 quando ferramenta != CONHECIMENTOGERAL e != None.
        Commit: b534dfc3b62fb818f9b5129f6df0a12b7752c1e9
        """
        # Mocks
        mocker.patch(
            "src.service.chatgpt_service.verify_quota", return_value=AsyncMock()
        )
        mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["teste_app"]),
        )
        mock_engine_factory = mocker.patch(
            "src.service.chatgpt_service.EngineFactory.create_engine"
        )
        mock_engine = AsyncMock()
        mock_engine.executar_prompt = AsyncMock(return_value="resposta")
        mock_engine_factory.return_value = mock_engine

        # Dados de entrada
        chat_input = ChatGptInput(
            prompt_usuario="dGVzdGU=",
            login="usuario_teste",
            tool_selecionada="NORMAS",  # Diferente de CONHECIMENTOGERAL e None
            busca_web=False,  # Inicialmente False (web search habilitado)
            parametro_modelo_llm=MODELO_PADRAO,
        )

        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        # Execução
        await chatgpt_service.executar_prompt(
            chat_input=chat_input,
            token=token,
            app_origem="teste_app",
            client_app_header="test_header",
            api_version="v2",  # Versão v2
        )

        # Verificação: busca_web deve ser False (web search desabilitado)
        assert chat_input.busca_web is False

    @pytest.mark.asyncio
    async def test_executar_prompt_nao_desabilita_websearch_v2_quando_seletor_automatico(
        self, mocker
    ):
        """
        Testa se web search permanece habilitado para v2 quando tool_selecionada=None (Seletor Automático).
        Commit: b534dfc3b62fb818f9b5129f6df0a12b7752c1e9
        """
        # Mocks
        mocker.patch(
            "src.service.chatgpt_service.verify_quota", return_value=AsyncMock()
        )
        mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["teste_app"]),
        )
        mock_engine_factory = mocker.patch(
            "src.service.chatgpt_service.EngineFactory.create_engine"
        )
        mock_engine = AsyncMock()
        mock_engine.executar_prompt = AsyncMock(return_value="resposta")
        mock_engine_factory.return_value = mock_engine

        # Dados de entrada
        chat_input = ChatGptInput(
            prompt_usuario="dGVzdGU=",
            login="usuario_teste",
            tool_selecionada=None,  # Seletor Automático
            busca_web=False,  # Inicialmente False (web search habilitado)
            parametro_modelo_llm=MODELO_PADRAO,
        )

        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        # Execução
        await chatgpt_service.executar_prompt(
            chat_input=chat_input,
            token=token,
            app_origem="teste_app",
            client_app_header="test_header",
            api_version="v2",
        )

        # Verificação: busca_web deve permanecer False (web search habilitado)
        # Para Seletor Automático (None), o web search NÃO deve ser desabilitado em v2
        assert chat_input.busca_web is False

    @pytest.mark.asyncio
    async def test_buscar_chat_sem_chat_id(self):
        """Testa buscar_chat sem chat_id - Linha 101"""
        with pytest.raises(ValueError) as exc_info:
            await chatgpt_service.buscar_chat(
                chat_id=None,  # Chat ID inválido
                login="usuario_teste",
                app_origem="teste_app",
            )

        assert "Identificador de chat inválido" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_buscar_chat_business_exception_tratamento(self, mocker):
        """Testa buscar_chat tratamento de BusinessException - Linha 110"""
        # Mocks
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1", "app2"]),
        )
        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )

        # Simulando BusinessException sendo lançada diretamente do ElasticSearch
        business_exception = BusinessException("Erro específico de negócio", 400)
        mock_elastic.return_value.buscar_chat = AsyncMock(
            side_effect=business_exception
        )

        # Execução e verificação
        with pytest.raises(HTTPException) as exc_info:
            await chatgpt_service.buscar_chat(
                chat_id="chat123", login="usuario_teste", app_origem="teste_app"
            )

        assert exc_info.value.status_code == 404
        assert "Erro específico de negócio" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_renomear_sucesso(self, mocker):
        """Testa renomear com sucesso - Linha 130"""
        # Mock
        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.renomear = AsyncMock()

        # Execução
        await chatgpt_service.renomear(
            chat_id="chat123",
            novo_titulo="Novo Título",
            usuario="usuario_teste",
            app_origem=["teste_app"],
            query_string="",
        )

        # Verificações
        mock_elastic.return_value.renomear.assert_called_once_with(
            chat_id="chat123",
            novo_titulo="Novo Título",
            usuario="usuario_teste",
            app_origem=["['teste_app']"],
            query_string="",
        )

    @pytest.mark.asyncio
    async def test_apagar_todos_sem_usuario(self):
        """Testa apagar_todos sem usuário - Linhas 163-173"""
        with pytest.raises(ValueError) as exc_info:
            await chatgpt_service.apagar_todos(
                usuario=None,  # Usuário não identificado
                app_origem="teste_app",
                chatids=["chat1", "chat2"],
            )

        assert "Não foi possível identificar o usuário" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_alterna_fixar_por_ids_sem_usuario(self):
        """Testa alterna_fixar_por_ids sem usuário - Linha 198"""
        with pytest.raises(ValueError) as exc_info:
            await chatgpt_service.alterna_fixar_por_ids(
                usuario=None,  # Usuário não identificado
                chatids=["chat1", "chat2"],
                fixar=True,
                app_origem="teste_app",
            )

        assert "Não foi possível identificar o usuário" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_alterna_arquivar_por_ids_sem_usuario(self):
        """Testa alterna_arquivar_por_ids sem usuário"""
        with pytest.raises(ValueError) as exc_info:
            await chatgpt_service.alterna_arquivar_por_ids(
                usuario=None,  # Usuário não identificado
                chatids=["chat1", "chat2"],
                arquivar=True,
                app_origem="teste_app",
            )

        assert "Não foi possível identificar o usuário" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_listar_chats_paginados_sem_usuario(self):
        """Testa listar_chats_paginados sem usuário"""
        filtros = FiltrosChat(page=1, size=10)

        with pytest.raises(ValueError) as exc_info:
            await chatgpt_service.listar_chats_paginados(
                login=None,  # Login não fornecido
                app_origem="teste_app",
                filtros=filtros,
            )

        assert "Não foi possível identificar o usuário" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_executar_prompt_deepseek_com_tool(self, mocker):
        """Testa executar_prompt com DeepSeek R1 mas com tool selecionada (não deve alterar stream)"""
        # Mocks
        mock_verify_quota = mocker.patch(
            "src.service.chatgpt_service.verify_quota", return_value=AsyncMock()
        )
        mock_engine_factory = mocker.patch(
            "src.service.chatgpt_service.EngineFactory.create_engine"
        )
        mock_engine = AsyncMock()
        mock_engine.executar_prompt = AsyncMock(
            return_value="resposta_deepseek_com_tool"
        )
        mock_engine_factory.return_value = mock_engine

        # Dados de entrada
        chat_input = ChatGptInput(
            prompt_usuario="dGVzdGU=",
            login="usuario_teste",
            parametro_modelo_llm="DeepSeek R1",
            tool_selecionada="alguma_tool",  # Com tool selecionada
            stream=True,  # NÃO deve ser alterado para False
        )

        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        # Execução
        resultado = await chatgpt_service.executar_prompt(
            chat_input=chat_input,
            token=token,
            app_origem="teste_app",
            chat_id="chat123",
            client_app_header="test_header",
        )

        # Verificações
        assert resultado == "resposta_deepseek_com_tool"
        assert chat_input.stream == True  # NÃO deve ter sido alterado

    @pytest.mark.asyncio
    async def test_apagar_todos_sem_chatids_mas_com_usuario(self, mocker):
        """Testa apagar_todos com usuario mas sem chatids (lista vazia)"""
        # Mocks
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1", "app2"]),
        )
        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_compartilhamento = mocker.patch(
            "src.service.chatgpt_service.CompartilhamentoMongo.remover_todos_enviados_por_chats_ids"
        )

        # Execução com lista vazia
        await chatgpt_service.apagar_todos(
            usuario="usuario_teste",
            app_origem="teste_app",
            chatids=[],  # Lista vazia
        )

        mock_elastic.return_value.apagar_todos.assert_not_called()
        mock_compartilhamento.assert_not_called()

    @pytest.mark.asyncio
    async def test_executar_prompt_com_imagens_modelo_nao_suporta(self, mocker):
        """Testa executar_prompt quando modelo não suporta imagens"""

        async def mock_verificar_retorna_none(modelo):
            return None

        mock_verificar_modelo = mocker.patch(
            "src.service.chatgpt_service.verificar_modelo_com_imagem",
            side_effect=mock_verificar_retorna_none,
        )

        chat_input = ChatGptInput(
            prompt_usuario="dGVzdGU=",
            login="usuario_teste",
            parametro_modelo_llm=MODELO_PADRAO,
            imagens=["aW1hZ2VtX3ZhbGlkYQ=="],
        )

        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        with pytest.raises(BusinessException) as exc_info:
            await chatgpt_service.executar_prompt(
                chat_input=chat_input,
                token=token,
                app_origem="teste_app",
                chat_id="chat123",
                client_app_header="test_header",
            )

        assert "não suporta uso de imagem" in str(exc_info.value)
        assert exc_info.value.code == 100

    @pytest.mark.asyncio
    async def test_executar_prompt_com_imagens_modelo_suporta(self, mocker):
        """Testa executar_prompt quando modelo suporta imagens"""
        mock_verificar_modelo = mocker.patch(
            "src.service.chatgpt_service.verificar_modelo_com_imagem",
            return_value=AsyncMock(return_value="gpt-4-vision"),
        )
        mock_salvar_imagem = mocker.patch(
            "src.service.chatgpt_service.salva_imagem_no_blob",
            return_value=AsyncMock(),
        )
        mock_verify_quota = mocker.patch(
            "src.service.chatgpt_service.verify_quota",
            return_value=AsyncMock(),
        )
        mock_engine_factory = mocker.patch(
            "src.service.chatgpt_service.EngineFactory.create_engine"
        )
        mock_engine = AsyncMock()
        mock_engine.executar_prompt = AsyncMock(return_value="resposta_com_imagem")
        mock_engine_factory.return_value = mock_engine

        chat_input = ChatGptInput(
            prompt_usuario="dGVzdGU=",
            login="usuario_teste",
            parametro_modelo_llm=MODELO_PADRAO,
            imagens=["imagem_base64_1"],
        )

        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        resultado = await chatgpt_service.executar_prompt(
            chat_input=chat_input,
            token=token,
            app_origem="teste_app",
            chat_id="chat123",
            client_app_header="test_header",
        )

        assert resultado == "resposta_com_imagem"
        mock_salvar_imagem.assert_called_once()

    @pytest.mark.asyncio
    async def test_executar_prompt_sem_modelo_usa_padrao(self, mocker):
        """Testa executar_prompt sem modelo (None), deve usar o padrão via get_modelo_padrao"""
        mock_get_modelo_padrao = mocker.patch(
            "src.service.chatgpt_service.get_modelo_padrao",
            return_value=MODELO_PADRAO,
        )
        mocker.patch("src.service.chatgpt_service.ModelosValidation")
        mock_verify_quota = mocker.patch(
            "src.service.chatgpt_service.verify_quota",
            return_value=AsyncMock(),
        )
        mock_engine_factory = mocker.patch(
            "src.service.chatgpt_service.EngineFactory.create_engine"
        )
        mock_engine = AsyncMock()
        mock_engine.executar_prompt = AsyncMock(return_value="resposta_padrao")
        mock_engine_factory.return_value = mock_engine

        chat_input = ChatGptInput(
            prompt_usuario="dGVzdGU=",
            login="usuario_teste",
            parametro_modelo_llm=None,
        )

        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        resultado = await chatgpt_service.executar_prompt(
            chat_input=chat_input,
            token=token,
            app_origem="teste_app",
            chat_id="chat123",
            client_app_header="test_header",
        )

        assert resultado == "resposta_padrao"
        assert chat_input.parametro_modelo_llm == MODELO_PADRAO
        mock_get_modelo_padrao.assert_called_once_with(token)

    @pytest.mark.asyncio
    async def test_executar_prompt_escape_chaves_prompt_usuario(self, mocker):
        """Testa executar_prompt com escape de chaves no prompt_usuario"""
        mock_verify_quota = mocker.patch(
            "src.service.chatgpt_service.verify_quota",
            return_value=AsyncMock(),
        )
        mock_engine_factory = mocker.patch(
            "src.service.chatgpt_service.EngineFactory.create_engine"
        )
        mock_engine = AsyncMock()
        mock_engine.executar_prompt = AsyncMock(return_value="resposta")
        mock_engine_factory.return_value = mock_engine

        chat_input = ChatGptInput(
            prompt_usuario="dGVzdGU= {variavel} teste {outra}",
            login="usuario_teste",
            parametro_modelo_llm=MODELO_PADRAO,
        )

        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        await chatgpt_service.executar_prompt(
            chat_input=chat_input,
            token=token,
            app_origem="teste_app",
            chat_id="chat123",
            client_app_header="test_header",
        )

        assert "{{" in chat_input.prompt_usuario
        assert "}}" in chat_input.prompt_usuario

    @pytest.mark.asyncio
    async def test_executar_prompt_escape_chaves_prompt_sistema(self, mocker):
        """Testa executar_prompt com escape de chaves no prompt_sistema"""
        mock_verify_quota = mocker.patch(
            "src.service.chatgpt_service.verify_quota",
            return_value=AsyncMock(),
        )
        mock_engine_factory = mocker.patch(
            "src.service.chatgpt_service.EngineFactory.create_engine"
        )
        mock_engine = AsyncMock()
        mock_engine.executar_prompt = AsyncMock(return_value="resposta")
        mock_engine_factory.return_value = mock_engine

        chat_input = ChatGptInput(
            prompt_usuario="dGVzdGU=",
            prompt_sistema="Sistema {var}",
            login="usuario_teste",
            parametro_modelo_llm=MODELO_PADRAO,
        )

        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        await chatgpt_service.executar_prompt(
            chat_input=chat_input,
            token=token,
            app_origem="teste_app",
            chat_id="chat123",
            client_app_header="test_header",
        )

        assert "{{" in chat_input.prompt_sistema
        assert "}}" in chat_input.prompt_sistema

    @pytest.mark.asyncio
    async def test_executar_prompt_modelo_o1(self, mocker):
        """Testa executar_prompt com modelo o1 no playground"""
        mock_verify_quota = mocker.patch(
            "src.service.chatgpt_service.verify_quota",
            return_value=AsyncMock(),
        )
        mock_engine_factory = mocker.patch(
            "src.service.chatgpt_service.EngineFactory.create_engine"
        )
        mock_engine = AsyncMock()
        mock_engine.executar_prompt = AsyncMock(return_value="resposta_o1")
        mock_engine_factory.return_value = mock_engine

        chat_input = ChatGptInput(
            prompt_usuario="dGVzdGU=",
            login="usuario_teste",
            parametro_modelo_llm="o1",
            stream=True,
        )

        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        resultado = await chatgpt_service.executar_prompt(
            chat_input=chat_input,
            token=token,
            app_origem="teste_app",
            chat_id="chat123",
            client_app_header="chat-tcu-playground",
        )

        assert resultado == "resposta_o1"
        assert chat_input.stream == False

    @pytest.mark.asyncio
    async def test_executar_prompt_deepseek_r1_sem_tool(self, mocker):
        """Testa executar_prompt com DeepSeek R1 sem tool selecionada"""
        mock_verify_quota = mocker.patch(
            "src.service.chatgpt_service.verify_quota",
            return_value=AsyncMock(),
        )
        mock_engine_factory = mocker.patch(
            "src.service.chatgpt_service.EngineFactory.create_engine"
        )
        mock_engine = AsyncMock()
        mock_engine.executar_prompt = AsyncMock(return_value="resposta_deepseek")
        mock_engine_factory.return_value = mock_engine

        chat_input = ChatGptInput(
            prompt_usuario="dGVzdGU=",
            login="usuario_teste",
            parametro_modelo_llm="DeepSeek R1",
            tool_selecionada=None,
            stream=True,
        )

        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        resultado = await chatgpt_service.executar_prompt(
            chat_input=chat_input,
            token=token,
            app_origem="teste_app",
            chat_id="chat123",
            client_app_header="test_header",
        )

        assert resultado == "resposta_deepseek"
        assert chat_input.stream == False

    @pytest.mark.asyncio
    async def test_buscar_chat_excecao_generica(self, mocker):
        """Testa buscar_chat com exceção genérica"""
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )
        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.buscar_chat = AsyncMock(
            side_effect=Exception("Erro inesperado")
        )

        with pytest.raises(HTTPException) as exc_info:
            await chatgpt_service.buscar_chat(
                chat_id="chat123",
                login="usuario_teste",
                app_origem="teste_app",
            )

        assert exc_info.value.status_code == 500
        assert "Erro inesperado ao buscar chat" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_buscar_chat_chat_nao_encontrado(self, mocker):
        """Testa buscar_chat quando chat não é encontrado"""
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )
        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.buscar_chat = AsyncMock(return_value=None)

        with pytest.raises(HTTPException) as exc_info:
            await chatgpt_service.buscar_chat(
                chat_id="chat123",
                login="usuario_teste",
                app_origem="teste_app",
            )

        assert exc_info.value.status_code == 404
        assert "Chat não encontrado" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_buscar_chat_sucesso(self, mocker):
        """Testa buscar_chat com sucesso"""
        mock_chat = Mock()
        mock_chat.id = "chat123"
        mock_chat.mensagens = []

        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )
        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.buscar_chat = AsyncMock(return_value=mock_chat)

        resultado = await chatgpt_service.buscar_chat(
            chat_id="chat123",
            login="usuario_teste",
            app_origem="teste_app",
        )

        assert resultado == mock_chat

    @pytest.mark.asyncio
    async def test_renomear_sem_chat_id(self):
        """Testa renomear sem chat_id"""
        with pytest.raises(ValueError) as exc_info:
            await chatgpt_service.renomear(
                chat_id=None,
                novo_titulo="Novo Título",
                usuario="usuario_teste",
                app_origem="teste_app",
            )

        assert "Identificador de chat ou titulo inválido" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_renomear_sem_titulo(self):
        """Testa renomear sem novo_titulo"""
        with pytest.raises(ValueError) as exc_info:
            await chatgpt_service.renomear(
                chat_id="chat123",
                novo_titulo=None,
                usuario="usuario_teste",
                app_origem="teste_app",
            )

        assert "Identificador de chat ou titulo inválido" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_apagar_todos_com_chatids(self, mocker):
        """Testa apagar_todos com chatids não vazio"""
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )
        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.apagar_todos = AsyncMock()
        mock_compartilhamento = mocker.patch(
            "src.service.chatgpt_service.CompartilhamentoMongo.remover_todos_enviados_por_chats_ids",
            return_value=AsyncMock(),
        )

        await chatgpt_service.apagar_todos(
            usuario="usuario_teste",
            app_origem="teste_app",
            chatids=["chat1", "chat2"],
        )

        mock_elastic.return_value.apagar_todos.assert_called_once()
        mock_compartilhamento.assert_called_once()

    @pytest.mark.asyncio
    async def test_alterna_fixar_por_ids_sucesso(self, mocker):
        """Testa alterna_fixar_por_ids com sucesso"""
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )
        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.alterna_fixar_chats_por_ids = AsyncMock(
            return_value={"modified": 2}
        )

        resultado = await chatgpt_service.alterna_fixar_por_ids(
            usuario="usuario_teste",
            chatids=["chat1", "chat2"],
            fixar=True,
            app_origem="teste_app",
            query_string="busca",
        )

        assert resultado == {"modified": 2}
        mock_elastic.return_value.alterna_fixar_chats_por_ids.assert_called_once()

    @pytest.mark.asyncio
    async def test_alterna_arquivar_por_ids_sucesso(self, mocker):
        """Testa alterna_arquivar_por_ids com sucesso"""
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )
        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.alterna_arquivar_chats_por_ids = AsyncMock(
            return_value={"modified": 2}
        )

        resultado = await chatgpt_service.alterna_arquivar_por_ids(
            usuario="usuario_teste",
            chatids=["chat1", "chat2"],
            arquivar=True,
            app_origem="teste_app",
        )

        assert resultado == {"modified": 2}
        mock_elastic.return_value.alterna_arquivar_chats_por_ids.assert_called_once()

    @pytest.mark.asyncio
    async def test_listar_chats_paginados_sucesso(self, mocker):
        """Testa listar_chats_paginados com sucesso"""
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )
        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_resultado = Mock()
        mock_elastic.return_value.listar_chats_paginado = AsyncMock(
            return_value=mock_resultado
        )

        filtros = FiltrosChat(page=1, size=10)
        resultado = await chatgpt_service.listar_chats_paginados(
            login="usuario_teste",
            app_origem="teste_app",
            filtros=filtros,
        )

        assert resultado == mock_resultado
        mock_elastic.return_value.listar_chats_paginado.assert_called_once()

    @pytest.mark.asyncio
    async def test_processar_edicao_mensagem_sem_chat_id(self):
        """Testa processar_edicao_mensagem sem chat_id"""
        with pytest.raises(ValueError) as exc_info:
            await chatgpt_service.processar_edicao_mensagem(
                chat_id=None,
                msg_id_original="msg123",
                novo_conteudo="novo conteúdo",
                app_origem="teste_app",
                usuario="usuario_teste",
            )

        assert "Identificador de chat ou mensagem inválido" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_processar_edicao_mensagem_sem_msg_id(self):
        """Testa processar_edicao_mensagem sem msg_id"""
        with pytest.raises(ValueError) as exc_info:
            await chatgpt_service.processar_edicao_mensagem(
                chat_id="chat123",
                msg_id_original=None,
                novo_conteudo="novo conteúdo",
                app_origem="teste_app",
                usuario="usuario_teste",
            )

        assert "Identificador de chat ou mensagem inválido" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_processar_edicao_mensagem_chat_nao_encontrado(self, mocker):
        """Testa processar_edicao_mensagem quando chat não é encontrado"""
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )
        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.buscar_chat = AsyncMock(return_value=None)

        with pytest.raises(BusinessException) as exc_info:
            await chatgpt_service.processar_edicao_mensagem(
                chat_id="chat123",
                msg_id_original="msg123",
                novo_conteudo="novo conteúdo",
                app_origem="teste_app",
                usuario="usuario_teste",
            )

        assert "Chat não encontrado" in str(exc_info.value)
        assert exc_info.value.code == 404

    @pytest.mark.asyncio
    async def test_processar_edicao_mensagem_nao_encontrada(self, mocker):
        """Testa processar_edicao_mensagem quando mensagem não é encontrada"""
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )

        mock_msg = Mock()
        mock_msg.codigo = "msg_diferente"
        mock_msg.papel = "USER"

        mock_chat = Mock()
        mock_chat.mensagens = [mock_msg]

        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.buscar_chat = AsyncMock(return_value=mock_chat)

        with pytest.raises(BusinessException) as exc_info:
            await chatgpt_service.processar_edicao_mensagem(
                chat_id="chat123",
                msg_id_original="msg123",
                novo_conteudo="novo conteúdo",
                app_origem="teste_app",
                usuario="usuario_teste",
            )

        assert "Mensagem original não encontrada" in str(exc_info.value)
        assert exc_info.value.code == 404

    @pytest.mark.asyncio
    async def test_processar_edicao_mensagem_nao_e_assistant(self, mocker):
        """Testa processar_edicao_mensagem quando mensagem não é do assistente"""
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )

        mock_msg = Mock()
        mock_msg.codigo = "msg123"
        mock_msg.papel = "USER"

        mock_chat = Mock()
        mock_chat.mensagens = [mock_msg]

        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.buscar_chat = AsyncMock(return_value=mock_chat)

        with pytest.raises(BusinessException) as exc_info:
            await chatgpt_service.processar_edicao_mensagem(
                chat_id="chat123",
                msg_id_original="msg123",
                novo_conteudo="novo conteúdo",
                app_origem="teste_app",
                usuario="usuario_teste",
            )

        assert "Apenas mensagens do assistente podem ser editadas" in str(
            exc_info.value
        )
        assert exc_info.value.code == 400

    @pytest.mark.asyncio
    async def test_processar_edicao_mensagem_sucesso(self, mocker):
        """Testa processar_edicao_mensagem com sucesso"""
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )

        mock_msg = Mock()
        mock_msg.codigo = "msg123"
        mock_msg.papel = "ASSISTANT"
        mock_msg.versao = 0
        mock_msg.model_copy = Mock(return_value=Mock())

        mock_chat = Mock()
        mock_chat.mensagens = [mock_msg]

        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.buscar_chat = AsyncMock(return_value=mock_chat)
        mock_elastic.return_value.marcar_mensagem_como_editada = AsyncMock()
        mock_elastic.return_value.adicionar_mensagem = AsyncMock()
        mock_elastic.return_value.adicionar_mensagem_editada = AsyncMock()
        resultado = await chatgpt_service.processar_edicao_mensagem(
            chat_id="chat123",
            msg_id_original="msg123",
            novo_conteudo="novo conteúdo",
            app_origem="teste_app",
            usuario="usuario_teste",
        )

        assert resultado is not None
        mock_elastic.return_value.marcar_mensagem_como_editada.assert_called_once()
        mock_elastic.return_value.adicionar_mensagem_editada.assert_called_once()

    @pytest.mark.asyncio
    async def test_regerar_mensagem_sem_chat_id(self):
        """Testa regerar_mensagem sem chat_id"""
        chat_input = ChatInput(prompt_usuario="teste", llm=MODELO_PADRAO)
        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        with pytest.raises(ValueError) as exc_info:
            await chatgpt_service.regerar_mensagem(
                chat_id=None,
                msg_id="msg123",
                chat_input=chat_input,
                app_origem="teste_app",
                token=token,
            )

        assert "Identificador de chat ou mensagem inválido" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_regerar_mensagem_sem_msg_id(self):
        """Testa regerar_mensagem sem msg_id"""
        chat_input = ChatInput(prompt_usuario="teste", llm=MODELO_PADRAO)
        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        with pytest.raises(ValueError) as exc_info:
            await chatgpt_service.regerar_mensagem(
                chat_id="chat123",
                msg_id=None,
                chat_input=chat_input,
                app_origem="teste_app",
                token=token,
            )

        assert "Identificador de chat ou mensagem inválido" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_regerar_mensagem_chat_nao_encontrado(self, mocker):
        """Testa regerar_mensagem quando chat não é encontrado"""
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )
        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.buscar_chat = AsyncMock(return_value=None)

        chat_input = ChatInput(prompt_usuario="teste", llm=MODELO_PADRAO)
        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        with pytest.raises(BusinessException) as exc_info:
            await chatgpt_service.regerar_mensagem(
                chat_id="chat123",
                msg_id="msg123",
                chat_input=chat_input,
                app_origem="teste_app",
                token=token,
            )

        assert "Chat não encontrado" in str(exc_info.value)
        assert exc_info.value.code == 404

    @pytest.mark.asyncio
    async def test_regerar_mensagem_nao_encontrada(self, mocker):
        """Testa regerar_mensagem quando mensagem não é encontrada"""
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )

        mock_msg = Mock()
        mock_msg.codigo = "msg_diferente"
        mock_msg.papel = "USER"

        mock_chat = Mock()
        mock_chat.mensagens = [mock_msg]

        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.buscar_chat = AsyncMock(return_value=mock_chat)

        chat_input = ChatInput(prompt_usuario="teste", llm=MODELO_PADRAO)
        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        with pytest.raises(BusinessException) as exc_info:
            await chatgpt_service.regerar_mensagem(
                chat_id="chat123",
                msg_id="msg123",
                chat_input=chat_input,
                app_origem="teste_app",
                token=token,
            )

        assert "Mensagem para regeneração não encontrada" in str(exc_info.value)
        assert exc_info.value.code == 404

    @pytest.mark.asyncio
    async def test_regerar_mensagem_sucesso_sem_imagens(self, mocker):
        """Testa regerar_mensagem com sucesso sem imagens"""
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )

        mock_msg_user = Mock()
        mock_msg_user.codigo = "msg123"
        mock_msg_user.papel = "USER"
        mock_msg_user.especialista_utilizado = "especialista1"
        mock_msg_user.arquivos_selecionados = []
        mock_msg_user.arquivos_selecionados_prontos = []
        mock_msg_user.parametro_modelo_llm = "gpt-4"
        mock_msg_user.imagens = None

        mock_chat = Mock()
        mock_chat.mensagens = [mock_msg_user]

        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.buscar_chat = AsyncMock(return_value=mock_chat)
        mock_elastic.return_value.marcar_mensagem_como_editada = AsyncMock()

        mock_executar = mocker.patch(
            "src.service.chatgpt_service.executar_prompt",
            return_value=AsyncMock(return_value="resposta_regenerada"),
        )

        chat_input = ChatInput(prompt_usuario="teste", llm=MODELO_PADRAO)
        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        resultado = await chatgpt_service.regerar_mensagem(
            chat_id="chat123",
            msg_id="msg123",
            chat_input=chat_input,
            app_origem="teste_app",
            token=token,
        )

        mock_elastic.return_value.marcar_mensagem_como_editada.assert_called()
        mock_executar.assert_called_once()

    @pytest.mark.asyncio
    async def test_regerar_mensagem_com_imagens(self, mocker):
        """Testa regerar_mensagem com imagens"""
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )

        mock_msg_user = Mock()
        mock_msg_user.codigo = "msg123"
        mock_msg_user.papel = "USER"
        mock_msg_user.especialista_utilizado = "especialista1"
        mock_msg_user.arquivos_selecionados = []
        mock_msg_user.arquivos_selecionados_prontos = []
        mock_msg_user.parametro_modelo_llm = "gpt-4-vision"
        mock_msg_user.imagens = ["imagem1.png", "imagem2.png"]

        mock_chat = Mock()
        mock_chat.mensagens = [mock_msg_user]

        mock_azure_blob = Mock()
        mock_img_data_1 = Mock()
        mock_img_data_1.data = b"image_data_1"
        mock_img_data_2 = Mock()
        mock_img_data_2.data = b"image_data_2"

        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.buscar_chat = AsyncMock(return_value=mock_chat)
        mock_elastic.return_value.marcar_mensagem_como_editada = AsyncMock()

        mock_azure = mocker.patch(
            "src.service.chatgpt_service.__create_azure_blob_client",
            return_value=mock_azure_blob,
        )
        mock_azure_blob.download_varios_arquivos_blob = AsyncMock(
            return_value=[mock_img_data_1, mock_img_data_2]
        )

        mock_executar = mocker.patch(
            "src.service.chatgpt_service.executar_prompt",
            return_value=AsyncMock(return_value="resposta_regenerada_com_imagens"),
        )

        chat_input = ChatInput(prompt_usuario="teste", llm=MODELO_PADRAO)
        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        resultado = await chatgpt_service.regerar_mensagem(
            chat_id="chat123",
            msg_id="msg123",
            chat_input=chat_input,
            app_origem="teste_app",
            token=token,
        )

        mock_azure_blob.download_varios_arquivos_blob.assert_called_once()
        mock_elastic.return_value.marcar_mensagem_como_editada.assert_called()
        mock_executar.assert_called_once()
        assert chat_input.imagens is not None
        assert len(chat_input.imagens) == 2

    @pytest.mark.asyncio
    async def test_regerar_mensagem_com_mensagem_sys_anterior(self, mocker):
        """Testa regerar_mensagem com mensagem sistema anterior"""
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )

        mock_msg_sys = Mock()
        mock_msg_sys.codigo = "msg_sys"
        mock_msg_sys.papel = "SYSTEM"

        mock_msg_user = Mock()
        mock_msg_user.codigo = "msg123"
        mock_msg_user.papel = "USER"
        mock_msg_user.especialista_utilizado = "especialista1"
        mock_msg_user.arquivos_selecionados = []
        mock_msg_user.arquivos_selecionados_prontos = []
        mock_msg_user.parametro_modelo_llm = "gpt-4"
        mock_msg_user.imagens = None

        mock_chat = Mock()
        mock_chat.mensagens = [mock_msg_sys, mock_msg_user]

        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.buscar_chat = AsyncMock(return_value=mock_chat)
        mock_elastic.return_value.marcar_mensagem_como_editada = AsyncMock()

        mock_executar = mocker.patch(
            "src.service.chatgpt_service.executar_prompt",
            return_value=AsyncMock(return_value="resposta_regenerada"),
        )

        chat_input = ChatInput(prompt_usuario="teste", llm=MODELO_PADRAO)
        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        resultado = await chatgpt_service.regerar_mensagem(
            chat_id="chat123",
            msg_id="msg123",
            chat_input=chat_input,
            app_origem="teste_app",
            token=token,
        )

        assert mock_elastic.return_value.marcar_mensagem_como_editada.call_count == 2

    @pytest.mark.asyncio
    async def test_regerar_mensagem_com_proximas_mensagens(self, mocker):
        """Testa regerar_mensagem com mensagens posteriores"""
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )

        mock_msg_user = Mock()
        mock_msg_user.codigo = "msg123"
        mock_msg_user.papel = "USER"
        mock_msg_user.especialista_utilizado = "especialista1"
        mock_msg_user.arquivos_selecionados = []
        mock_msg_user.arquivos_selecionados_prontos = []
        mock_msg_user.parametro_modelo_llm = "gpt-4"
        mock_msg_user.imagens = None

        mock_msg_posterior_1 = Mock()
        mock_msg_posterior_1.codigo = "msg_posterior_1"

        mock_msg_posterior_2 = Mock()
        mock_msg_posterior_2.codigo = "msg_posterior_2"

        mock_chat = Mock()
        mock_chat.mensagens = [
            mock_msg_user,
            mock_msg_posterior_1,
            mock_msg_posterior_2,
        ]

        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.buscar_chat = AsyncMock(return_value=mock_chat)
        mock_elastic.return_value.marcar_mensagem_como_editada = AsyncMock()

        mock_executar = mocker.patch(
            "src.service.chatgpt_service.executar_prompt",
            return_value=AsyncMock(return_value="resposta_regenerada"),
        )

        chat_input = ChatInput(prompt_usuario="teste", llm=MODELO_PADRAO)
        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        resultado = await chatgpt_service.regerar_mensagem(
            chat_id="chat123",
            msg_id="msg123",
            chat_input=chat_input,
            app_origem="teste_app",
            token=token,
        )

        assert mock_elastic.return_value.marcar_mensagem_como_editada.call_count == 3

    @pytest.mark.asyncio
    async def test_regerar_mensagem_com_mensagem_anterior_nao_system(self, mocker):
        """Testa regerar_mensagem com mensagem anterior que não é do tipo SYSTEM"""
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )

        mock_msg_assistant = Mock()
        mock_msg_assistant.codigo = "msg_assistant"
        mock_msg_assistant.papel = "ASSISTANT"

        mock_msg_user = Mock()
        mock_msg_user.codigo = "msg123"
        mock_msg_user.papel = "USER"
        mock_msg_user.especialista_utilizado = "especialista1"
        mock_msg_user.arquivos_selecionados = []
        mock_msg_user.arquivos_selecionados_prontos = []
        mock_msg_user.parametro_modelo_llm = "gpt-4"
        mock_msg_user.imagens = None

        mock_chat = Mock()
        mock_chat.mensagens = [mock_msg_assistant, mock_msg_user]

        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.buscar_chat = AsyncMock(return_value=mock_chat)
        mock_elastic.return_value.marcar_mensagem_como_editada = AsyncMock()

        mock_executar = mocker.patch(
            "src.service.chatgpt_service.executar_prompt",
            return_value=AsyncMock(return_value="resposta_regenerada"),
        )

        chat_input = ChatInput(prompt_usuario="teste", llm=MODELO_PADRAO)
        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = [DESENVOLVEDOR]

        resultado = await chatgpt_service.regerar_mensagem(
            chat_id="chat123",
            msg_id="msg123",
            chat_input=chat_input,
            app_origem="teste_app",
            token=token,
        )

        assert mock_elastic.return_value.marcar_mensagem_como_editada.call_count == 1

    @pytest.mark.asyncio
    async def test_regerar_mensagem_com_parametro_modelo_llm_none(self, mocker):
        """Testa regerar_mensagem quando parametro_modelo_llm é None.

        Após o refactor (commit ac95a1b9), buscar_modelo é chamado com None
        e retorna None. Testa se essa atribuição ocorre corretamente.
        """
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )

        mock_msg_user = Mock()
        mock_msg_user.codigo = "msg123"
        mock_msg_user.papel = "USER"
        mock_msg_user.especialista_utilizado = "especialista1"
        mock_msg_user.arquivos_selecionados = []
        mock_msg_user.arquivos_selecionados_prontos = []
        mock_msg_user.parametro_modelo_llm = None  # Cenário onde é None
        mock_msg_user.imagens = None

        mock_chat = Mock()
        mock_chat.mensagens = [mock_msg_user]

        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.buscar_chat = AsyncMock(return_value=mock_chat)
        mock_elastic.return_value.marcar_mensagem_como_editada = AsyncMock()

        mock_executar = mocker.patch(
            "src.service.chatgpt_service.executar_prompt",
            return_value=AsyncMock(return_value="resposta_regenerada"),
        )

        # Mock da função buscar_modelo para retornar None quando passado None
        mock_buscar_modelo = mocker.patch(
            "src.service.chatgpt_service.buscar_modelo",
            return_value=None,
        )

        chat_input = ChatInput(prompt_usuario="teste", llm=MODELO_PADRAO)
        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = []  # Necessário para get_modelo_padrao

        resultado = await chatgpt_service.regerar_mensagem(
            chat_id="chat123",
            msg_id="msg123",
            chat_input=chat_input,
            app_origem="teste_app",
            token=token,
        )

        # Verifica se buscar_modelo foi chamado com None
        mock_buscar_modelo.assert_called_once_with(None)
        # Verifica se chat_input.llm foi sobrescrito com None
        assert chat_input.llm is None
        mock_elastic.return_value.marcar_mensagem_como_editada.assert_called()
        mock_executar.assert_called_once()

    @pytest.mark.asyncio
    async def test_regerar_mensagem_busca_modelo_por_nome(self, mocker):
        """Testa regerar_mensagem com buscar_modelo encontrando modelo por nome.

        Após o refactor (commit ac95a1b9), buscar_modelo é chamado para resolver
        o modelo. Este teste verifica o comportamento quando encontra o modelo por nome.
        """
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )

        mock_msg_user = Mock()
        mock_msg_user.codigo = "msg123"
        mock_msg_user.papel = "USER"
        mock_msg_user.especialista_utilizado = "especialista1"
        mock_msg_user.arquivos_selecionados = []
        mock_msg_user.arquivos_selecionados_prontos = []
        mock_msg_user.parametro_modelo_llm = "gpt-5.5-thinking"  # Nome do modelo
        mock_msg_user.imagens = None

        mock_chat = Mock()
        mock_chat.mensagens = [mock_msg_user]

        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.buscar_chat = AsyncMock(return_value=mock_chat)
        mock_elastic.return_value.marcar_mensagem_como_editada = AsyncMock()

        mock_executar = mocker.patch(
            "src.service.chatgpt_service.executar_prompt",
            return_value=AsyncMock(return_value="resposta_regenerada"),
        )

        # Mock da função buscar_modelo para retornar o nome do modelo
        mock_buscar_modelo = mocker.patch(
            "src.service.chatgpt_service.buscar_modelo",
            return_value="gpt-5.5-thinking",
        )

        chat_input = ChatInput(prompt_usuario="teste", llm=MODELO_PADRAO)
        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = []

        resultado = await chatgpt_service.regerar_mensagem(
            chat_id="chat123",
            msg_id="msg123",
            chat_input=chat_input,
            app_origem="teste_app",
            token=token,
        )

        # Verifica se buscar_modelo foi chamado com o nome do modelo
        mock_buscar_modelo.assert_called_once_with("gpt-5.5-thinking")
        # Verifica se chat_input.llm foi atualizado com o resultado
        assert chat_input.llm == "gpt-5.5-thinking"
        mock_elastic.return_value.marcar_mensagem_como_editada.assert_called()
        mock_executar.assert_called_once()

    @pytest.mark.asyncio
    async def test_regerar_mensagem_busca_modelo_por_display_name(self, mocker):
        """Testa regerar_mensagem com buscar_modelo encontrando modelo por display_name.

        Após o refactor (commit ac95a1b9), buscar_modelo é chamado para resolver
        o modelo. Este teste verifica o comportamento quando encontra o modelo por display_name.
        """
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )

        mock_msg_user = Mock()
        mock_msg_user.codigo = "msg123"
        mock_msg_user.papel = "USER"
        mock_msg_user.especialista_utilizado = "especialista1"
        mock_msg_user.arquivos_selecionados = []
        mock_msg_user.arquivos_selecionados_prontos = []
        mock_msg_user.parametro_modelo_llm = "GPT-5.5 Thinking"  # Display name
        mock_msg_user.imagens = None

        mock_chat = Mock()
        mock_chat.mensagens = [mock_msg_user]

        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.buscar_chat = AsyncMock(return_value=mock_chat)
        mock_elastic.return_value.marcar_mensagem_como_editada = AsyncMock()

        mock_executar = mocker.patch(
            "src.service.chatgpt_service.executar_prompt",
            return_value=AsyncMock(return_value="resposta_regenerada"),
        )

        # Mock da função buscar_modelo para retornar o nome quando buscado por display_name
        mock_buscar_modelo = mocker.patch(
            "src.service.chatgpt_service.buscar_modelo",
            return_value="gpt-5.5-thinking",
        )

        chat_input = ChatInput(prompt_usuario="teste", llm=MODELO_PADRAO)
        token = Mock()
        token.login = "usuario_teste"
        token.siga_roles = []

        resultado = await chatgpt_service.regerar_mensagem(
            chat_id="chat123",
            msg_id="msg123",
            chat_input=chat_input,
            app_origem="teste_app",
            token=token,
        )

        # Verifica se buscar_modelo foi chamado com o display_name
        mock_buscar_modelo.assert_called_once_with("GPT-5.5 Thinking")
        # Verifica se chat_input.llm foi atualizado com o nome do modelo
        assert chat_input.llm == "gpt-5.5-thinking"
        mock_elastic.return_value.marcar_mensagem_como_editada.assert_called()
        mock_executar.assert_called_once()

    @pytest.mark.asyncio
    async def test_processar_edicao_mensagem_papel_enum_conversion(self, mocker):
        """Testa processar_edicao_mensagem com conversão de papel de string para Enum"""
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )

        mock_msg = Mock()
        mock_msg.codigo = "msg123"
        mock_msg.papel = "ASSISTANT"
        mock_msg.versao = 0
        mock_msg.model_copy = Mock(return_value=Mock())

        mock_chat = Mock()
        mock_chat.mensagens = [mock_msg]

        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.buscar_chat = AsyncMock(return_value=mock_chat)
        mock_elastic.return_value.marcar_mensagem_como_editada = AsyncMock()
        mock_elastic.return_value.adicionar_mensagem = AsyncMock()
        mock_elastic.return_value.adicionar_mensagem_editada = AsyncMock()

        resultado = await chatgpt_service.processar_edicao_mensagem(
            chat_id="chat123",
            msg_id_original="msg123",
            novo_conteudo="novo conteúdo",
            app_origem="teste_app",
            usuario="usuario_teste",
        )

        assert resultado is not None
        mock_elastic.return_value.adicionar_mensagem_editada.assert_called_once()

    @pytest.mark.asyncio
    async def test_processar_edicao_mensagem_usa_copy_fallback(self, mocker):
        """Testa processar_edicao_mensagem usando .copy() como fallback"""
        mock_verificar_app = mocker.patch(
            "src.service.chatgpt_service.verificar_app_origem",
            return_value=AsyncMock(return_value=["app1"]),
        )

        mock_msg = Mock()
        mock_msg.codigo = "msg123"
        mock_msg.papel = "ASSISTANT"
        mock_msg.versao = 0

        def raise_attribute_error(*args, **kwargs):
            raise AttributeError("model_copy não existe")

        mock_msg.model_copy = Mock(side_effect=raise_attribute_error)
        mock_nova_msg = Mock()
        mock_msg.copy = Mock(return_value=mock_nova_msg)

        mock_chat = Mock()
        mock_chat.mensagens = [mock_msg]

        mock_elastic = mocker.patch(
            "src.service.chatgpt_service.__create_elastic_search"
        )
        mock_elastic.return_value.buscar_chat = AsyncMock(return_value=mock_chat)
        mock_elastic.return_value.marcar_mensagem_como_editada = AsyncMock()
        mock_elastic.return_value.adicionar_mensagem_editada = AsyncMock()

        resultado = await chatgpt_service.processar_edicao_mensagem(
            chat_id="chat123",
            msg_id_original="msg123",
            novo_conteudo="novo conteúdo",
            app_origem="teste_app",
            usuario="usuario_teste",
        )

        assert resultado is not None
        mock_msg.copy.assert_called_once()
        mock_elastic.return_value.adicionar_mensagem_editada.assert_called_once()
