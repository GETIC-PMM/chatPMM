"""
Testes para o comando PartProcessUpsertCommand.

Valida o comportamento do comando que persiste ou atualiza uma configuração
de componente com dados de processo judicial (PartProcess).
"""

from http.client import BAD_REQUEST, CREATED
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.domain.component_config import ComponentConfig
from src.exceptions import BusinessException
from src.infrastructure.lang_graph.command.commands.part_process_upsert_command import (
    PartProcessUpsertCommand,
)
from src.infrastructure.lang_graph.dto.command_dtos import ComponentConfigRequestDTO
from src.infrastructure.security_tokens import DecodedToken


@pytest.fixture
def mock_decoded_token():
    """Cria um token decodificado mockado para os testes."""
    token = MagicMock(spec=DecodedToken)
    token.login = "usuario.teste"
    return token


@pytest.fixture
def valid_component_config_dto():
    """Cria um DTO válido de configuração de componente."""
    return ComponentConfigRequestDTO(
        chat_id="chat_123",
        agent_id="agent_456",
        component_name="part_process",
        thread_id="thread_789",
        autor="usuario.inicial",
        content_data=[
            {
                "codigo": 12345,
                "numero_ordem_peca": 1,
                "tipo_documento": "Petição",
                "tipo_documento_equivalente": "PET",
                "assunto": "Assunto do documento",
                "data_hora_juntada": "2024-01-15T10:30:00",
            }
        ],
        cache=[],
    )


@pytest.fixture
def mock_component_config():
    """Cria um ComponentConfig mockado para retorno dos services."""
    config = MagicMock(spec=ComponentConfig)
    config.chat_id = "chat_123"
    config.agent_id = "agent_456"
    config.component_name = "part_process"
    config.thread_id = "thread_789"
    config.autor = "usuario.teste"
    config.model_dump_json.return_value = '{"chat_id": "chat_123"}'
    return config


class TestPartProcessUpsertCommand:
    """Testes para a classe PartProcessUpsertCommand."""

    @pytest.mark.asyncio
    async def test_deve_executar_comando_com_sucesso(
        self, valid_component_config_dto, mock_decoded_token, mock_component_config
    ):
        """Deve executar o comando e retornar resposta JSON com status CREATED."""
        with patch(
            "src.infrastructure.lang_graph.command.commands.part_process_upsert_command.component_service.inserir_ou_atualizar_component_config",
            new_callable=AsyncMock,
        ) as mock_service:
            mock_service.return_value = mock_component_config

            command = PartProcessUpsertCommand(
                valid_component_config_dto, mock_decoded_token
            )
            response = await command.execute()

            assert response.status_code == CREATED
            body = response.body.decode()
            # O JSON está escapado dentro do campo "data"
            assert "chat_123" in body
            assert "status" in body
            mock_service.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_deve_sobrescrever_autor_com_login_do_token(
        self, valid_component_config_dto, mock_decoded_token
    ):
        """Deve substituir o autor do DTO pelo login do token decodificado."""
        mock_config = MagicMock(spec=ComponentConfig)
        mock_config.autor = None
        mock_config.thread_id = "thread_789"
        mock_config.model_dump_json.return_value = "{}"

        with (
            patch(
                "src.infrastructure.lang_graph.command.commands.part_process_upsert_command.component_service.inserir_ou_atualizar_component_config",
                new_callable=AsyncMock,
            ) as mock_service,
            patch.object(ComponentConfig, "from_dto", return_value=mock_config),
        ):
            mock_service.return_value = mock_config

            command = PartProcessUpsertCommand(
                valid_component_config_dto, mock_decoded_token
            )
            await command.execute()

            # Verifica que o autor foi sobrescrito com o login do token
            assert mock_config.autor == "usuario.teste"

    @pytest.mark.asyncio
    async def test_deve_chamar_service_com_is_cache_false(
        self, valid_component_config_dto, mock_decoded_token, mock_component_config
    ):
        """Deve chamar o service com is_cache=False."""
        with patch(
            "src.infrastructure.lang_graph.command.commands.part_process_upsert_command.component_service.inserir_ou_atualizar_component_config",
            new_callable=AsyncMock,
        ) as mock_service:
            mock_service.return_value = mock_component_config

            command = PartProcessUpsertCommand(
                valid_component_config_dto, mock_decoded_token
            )
            await command.execute()

            # Verifica que foi chamado com is_cache=False
            call_args = mock_service.call_args
            assert call_args[1]["is_cache"] is False

    @pytest.mark.asyncio
    async def test_deve_rejeitar_thread_id_vazio(
        self, valid_component_config_dto, mock_decoded_token
    ):
        """Deve lançar BusinessException quando thread_id está vazio."""
        valid_component_config_dto.thread_id = ""

        with patch.object(
            ComponentConfig, "from_dto", return_value=MagicMock(thread_id="")
        ):
            command = PartProcessUpsertCommand(
                valid_component_config_dto, mock_decoded_token
            )

            with pytest.raises(BusinessException) as exc_info:
                await command.execute()

            assert "thread_id não pode ser vazio" in str(exc_info.value)
            assert exc_info.value.code == BAD_REQUEST

    @pytest.mark.asyncio
    async def test_deve_rejeitar_thread_id_none(
        self, valid_component_config_dto, mock_decoded_token
    ):
        """Deve lançar BusinessException quando thread_id é None."""
        valid_component_config_dto.thread_id = None

        with patch.object(
            ComponentConfig, "from_dto", return_value=MagicMock(thread_id=None)
        ):
            command = PartProcessUpsertCommand(
                valid_component_config_dto, mock_decoded_token
            )

            with pytest.raises(BusinessException) as exc_info:
                await command.execute()

            assert "thread_id não pode ser vazio ou nulo" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_deve_validar_content_data_com_part_process(self, mock_decoded_token):
        """Deve validar os dados de content_data contra o modelo PartProcess."""
        invalid_dto = ComponentConfigRequestDTO(
            chat_id="chat_123",
            agent_id="agent_456",
            component_name="part_process",
            thread_id="thread_789",
            content_data=[
                {
                    "codigo": "abc",  # Deve ser int
                    "numero_ordem_peca": 1,
                    "tipo_documento": "DOC",
                    "tipo_documento_equivalente": "DOC",
                    "assunto": "Teste",
                    "data_hora_juntada": "2024-01-01",
                }
            ],
        )

        command = PartProcessUpsertCommand(invalid_dto, mock_decoded_token)

        with pytest.raises(BusinessException) as exc_info:
            await command.execute()

        assert "Erro de validação" in str(exc_info.value)
        assert exc_info.value.code == BAD_REQUEST

    @pytest.mark.asyncio
    async def test_deve_retornar_json_com_status_zero(
        self, valid_component_config_dto, mock_decoded_token, mock_component_config
    ):
        """Deve retornar JSON com status 0 indicando sucesso."""
        with patch(
            "src.infrastructure.lang_graph.command.commands.part_process_upsert_command.component_service.inserir_ou_atualizar_component_config",
            new_callable=AsyncMock,
        ) as mock_service:
            mock_service.return_value = mock_component_config

            command = PartProcessUpsertCommand(
                valid_component_config_dto, mock_decoded_token
            )
            response = await command.execute()

            body = response.body.decode()
            assert '"status": 0' in body or '"status":0' in body

    @pytest.mark.asyncio
    async def test_deve_aceitar_multiplos_itens_em_content_data(
        self, mock_decoded_token, mock_component_config
    ):
        """Deve validar e aceitar múltiplos itens em content_data."""
        dto_multiplos = ComponentConfigRequestDTO(
            chat_id="chat_123",
            agent_id="agent_456",
            component_name="part_process",
            thread_id="thread_789",
            content_data=[
                {
                    "codigo": 1,
                    "numero_ordem_peca": 1,
                    "tipo_documento": "DOC1",
                    "tipo_documento_equivalente": "D1",
                    "assunto": "Assunto 1",
                    "data_hora_juntada": "2024-01-01",
                },
                {
                    "codigo": 2,
                    "numero_ordem_peca": 2,
                    "tipo_documento": "DOC2",
                    "tipo_documento_equivalente": "D2",
                    "assunto": "Assunto 2",
                    "data_hora_juntada": "2024-01-02",
                },
            ],
        )

        with patch(
            "src.infrastructure.lang_graph.command.commands.part_process_upsert_command.component_service.inserir_ou_atualizar_component_config",
            new_callable=AsyncMock,
        ) as mock_service:
            mock_service.return_value = mock_component_config

            command = PartProcessUpsertCommand(dto_multiplos, mock_decoded_token)
            response = await command.execute()

            assert response.status_code == CREATED

    @pytest.mark.asyncio
    async def test_deve_falhar_quando_content_data_incompleto(self, mock_decoded_token):
        """Deve lançar BusinessException quando content_data tem campos faltando."""
        dto_incompleto = ComponentConfigRequestDTO(
            chat_id="chat_123",
            agent_id="agent_456",
            component_name="part_process",
            thread_id="thread_789",
            content_data=[
                {
                    "codigo": 123,
                    # Faltam campos obrigatórios
                }
            ],
        )

        command = PartProcessUpsertCommand(dto_incompleto, mock_decoded_token)

        with pytest.raises(BusinessException) as exc_info:
            await command.execute()

        assert exc_info.value.code == BAD_REQUEST

    @pytest.mark.asyncio
    async def test_deve_propagar_excecao_do_service(
        self, valid_component_config_dto, mock_decoded_token
    ):
        """Deve propagar exceções lançadas pelo service."""
        with patch(
            "src.infrastructure.lang_graph.command.commands.part_process_upsert_command.component_service.inserir_ou_atualizar_component_config",
            new_callable=AsyncMock,
        ) as mock_service:
            mock_service.side_effect = Exception("Erro de banco de dados")

            command = PartProcessUpsertCommand(
                valid_component_config_dto, mock_decoded_token
            )

            with pytest.raises(Exception) as exc_info:
                await command.execute()

            assert "Erro de banco de dados" in str(exc_info.value)
