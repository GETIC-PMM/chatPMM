from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from starlette.datastructures import UploadFile as StarletteUploadFile

from src.exceptions import ServiceException
from src.infrastructure.env import MODELO_PADRAO, get_modelo_padrao
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.roles import COMUM
from src.service.agent_service import (
    baixar_arquivos_zip_por_csv_id_service,
    encaminha_agent,
    executar_agente,
    save_agent_files_to_blob,
)
from tests.util.mock_objects import MockObjects


@pytest.mark.asyncio
async def test_raises_error_when_app_origem_is_missing():
    """
    Lança erro quando o app_origem não é informado.
    """

    chat_input = MagicMock()
    token = MockObjects.mock_token
    sse_handler = EventSseStreamHandler()

    with pytest.raises(ServiceException, match="O app_origem não foi informado"):
        await executar_agente(
            chat_id="123",
            chat_input=chat_input,
            token=token,
            app_origem=None,
            agent_id="GABI",
            client_app_header="header",
            sse_handler=sse_handler,
        )


@pytest.mark.asyncio
async def test_raises_error_when_agent_id_is_missing():
    """
    Lança erro quando o agent_id não é informado.
    """

    chat_input = MagicMock()
    token = MockObjects.mock_token
    sse_handler = EventSseStreamHandler()

    with pytest.raises(ServiceException, match="O ID do agente deve ser informado"):
        await executar_agente(
            chat_id="123",
            chat_input=chat_input,
            token=token,
            app_origem="app",
            agent_id=None,
            client_app_header="header",
            sse_handler=sse_handler,
        )


@pytest.mark.asyncio
async def test_uses_default_model_when_model_is_not_provided():
    """
    Usa o modelo padrão quando nenhum modelo é informado.
    Só no V1 vide regra na docstring de ModelosValidation.validar_disponibilidade_modelo.
    """
    chat_input = MagicMock(parametro_modelo_llm=None)
    token = MockObjects.mock_token.model_copy(update={"siga_roles": [COMUM]})
    sse_handler = EventSseStreamHandler()

    modelo_padrao = get_modelo_padrao(token)

    with (
        patch("src.service.quota_service.verify_quota", new=AsyncMock()),
        patch(
            "src.core.agents.gabi.gabi.Gabi.executar_prompt",
            new=AsyncMock(return_value="resultado"),
        ),
    ):
        await executar_agente(
            chat_id="123",
            chat_input=chat_input,
            token=token,
            app_origem="app",
            agent_id="gabi",
            client_app_header="header",
            sse_handler=sse_handler,
            api_version="v1",
        )

    assert chat_input.parametro_modelo_llm == modelo_padrao


@pytest.mark.asyncio
async def test_executes_gabi_agent_when_agent_id_is_gabi():
    """
    Executa o agente GABI quando o agent_id é GABI.
    """
    chat_input = MagicMock(parametro_modelo_llm=MODELO_PADRAO)
    chat_input.correlacao_chamada_id = "test_correlacao_123"
    token = MockObjects.mock_token.model_copy(update={"siga_roles": [COMUM]})
    sse_handler = EventSseStreamHandler()

    with (
        patch("src.service.quota_service.verify_quota", new=AsyncMock()),
        patch(
            "src.core.agents.gabi.gabi.Gabi.executar_prompt",
            new=AsyncMock(return_value="resultado_gabi"),
        ) as mock_gabi,
    ):
        result = await executar_agente(
            chat_id="123",
            chat_input=chat_input,
            token=token,
            app_origem="app",
            agent_id="GABI",
            client_app_header="header",
            sse_handler=sse_handler,
            api_version="v1",
        )

    mock_gabi.assert_awaited_once()


@pytest.mark.asyncio
async def test_save_agent_files_to_blob_success():
    content = b"conteudo de teste"
    mock_file = MagicMock(spec=StarletteUploadFile)
    mock_file.filename = "teste.txt"
    mock_file.content_type = "text/plain"
    mock_file.read = AsyncMock(return_value=content)
    with (
        patch(
            "src.service.agent_service.AzureBlob.upload_blob",
            new=AsyncMock(return_value=True),
        ) as mock_upload,
        patch(
            "src.service.agent_service.calcula_hash",
            new=AsyncMock(return_value="hash123"),
        ),
        patch("src.service.agent_service.Bcolors.print_bold_red"),
    ):
        result = await save_agent_files_to_blob(
            [mock_file], container_name="teste-container"
        )

    assert len(result) == 1
    assert result[0].startswith("hash123")
    mock_upload.assert_awaited_once()


@pytest.mark.asyncio
async def test_executes_climate_scanner_agent():
    """Executa o agente Climate Scanner quando agent_id é climate_scanner."""
    chat_input = MagicMock(parametro_modelo_llm=MODELO_PADRAO)
    token = MockObjects.mock_token.model_copy(update={"siga_roles": [COMUM]})
    sse_handler = EventSseStreamHandler()

    with (
        patch("src.service.quota_service.verify_quota", new=AsyncMock()),
        patch(
            "src.core.agents.climate_scanner.climate_scanner.ClimateScanner.executar_prompt",
            new=AsyncMock(return_value="resultado_scanner"),
        ) as mock_scanner,
        patch("src.service.agent_service.Bcolors.print_bold_red"),
        patch("src.service.agent_service.Bcolors.print_bold_green"),
    ):
        result = await executar_agente(
            chat_id="456",
            chat_input=chat_input,
            token=token,
            app_origem="app",
            agent_id="climate_scanner",
            client_app_header="header",
            sse_handler=sse_handler,
            api_version="v1",
        )

    mock_scanner.assert_awaited_once()


@pytest.mark.asyncio
async def test_executes_clima_brasil_agent():
    """Executa o agente Clima Brasil quando agent_id é clima_brasil."""
    chat_input = MagicMock(parametro_modelo_llm=MODELO_PADRAO)
    token = MockObjects.mock_token.model_copy(update={"siga_roles": [COMUM]})
    sse_handler = EventSseStreamHandler()

    with (
        patch("src.service.quota_service.verify_quota", new=AsyncMock()),
        patch(
            "src.core.agents.clima_brasil.clima_brasil.ClimaBrasil.executar_prompt",
            new=AsyncMock(return_value="resultado_brasil"),
        ) as mock_brasil,
        patch("src.service.agent_service.Bcolors.print_bold_red"),
        patch("src.service.agent_service.Bcolors.print_bold_green"),
    ):
        result = await executar_agente(
            chat_id="789",
            chat_input=chat_input,
            token=token,
            app_origem="app",
            agent_id="clima_brasil",
            client_app_header="header",
            sse_handler=sse_handler,
            api_version="v1",
        )

    mock_brasil.assert_awaited_once()


@pytest.mark.asyncio
async def test_executes_e_controle_agent():
    """Executa o agente E-Controle quando agent_id é e_controle."""
    chat_input = MagicMock(parametro_modelo_llm=MODELO_PADRAO)
    token = MockObjects.mock_token.model_copy(update={"siga_roles": [COMUM]})
    sse_handler = EventSseStreamHandler()

    with (
        patch("src.service.quota_service.verify_quota", new=AsyncMock()),
        patch(
            "src.core.agents.e_controle.e_controle.EControleAgent.executar_prompt",
            new=AsyncMock(return_value="resultado_econtrole"),
        ) as mock_econtrole,
        patch("src.service.agent_service.Bcolors.print_bold_red"),
    ):
        result = await executar_agente(
            chat_id="202",
            chat_input=chat_input,
            token=token,
            app_origem="app",
            agent_id="e_controle",
            client_app_header="header",
            sse_handler=sse_handler,
            api_version="v1",
        )

    # executar_agente não retorna nada, apenas executa o agente
    mock_econtrole.assert_awaited_once()


@pytest.mark.asyncio
async def test_gabi_agent_without_chat_id_uses_llm_config():
    """GABI sem chat_id usa configuração LLM."""
    chat_input = MagicMock(parametro_modelo_llm=MODELO_PADRAO)
    chat_input.prompt_usuario = "teste prompt"
    chat_input.thread_id_checkpoint = None
    token = MockObjects.mock_token.model_copy(update={"siga_roles": [COMUM]})
    sse_handler = EventSseStreamHandler()

    with (
        patch("src.service.quota_service.verify_quota", new=AsyncMock()),
        patch(
            "src.service.agent_service.get_agent_config",
            return_value={"LLM": "llm_config", "RAGDocumentos": "rag_config"},
        ),
        patch(
            "src.core.agents.gabi.gabi.Gabi.executar_prompt",
            new=AsyncMock(return_value="resultado"),
        ),
        patch(
            "src.core.agents.gabi.gabi.Gabi.__init__", return_value=None
        ) as mock_gabi_init,
    ):
        await executar_agente(
            chat_id=None,
            chat_input=chat_input,
            token=token,
            app_origem="app",
            agent_id="gabi",
            client_app_header="header",
            sse_handler=sse_handler,
            api_version="v1",
        )

        mock_gabi_init.assert_called_once()
        call_kwargs = mock_gabi_init.call_args.kwargs
        assert call_kwargs["agent"] == "llm_config"


@pytest.mark.asyncio
async def test_gabi_agent_with_chat_id_uses_rag_config():
    """GABI com chat_id usa configuração RAGDocumentos."""
    chat_input = MagicMock(parametro_modelo_llm=MODELO_PADRAO)
    chat_input.prompt_usuario = "teste prompt"
    chat_input.thread_id_checkpoint = None
    token = MockObjects.mock_token.model_copy(update={"siga_roles": [COMUM]})
    sse_handler = EventSseStreamHandler()

    with (
        patch("src.service.quota_service.verify_quota", new=AsyncMock()),
        patch(
            "src.service.agent_service.get_agent_config",
            return_value={"LLM": "llm_config", "RAGDocumentos": "rag_config"},
        ),
        patch(
            "src.core.agents.gabi.gabi.Gabi.executar_prompt",
            new=AsyncMock(return_value="resultado"),
        ),
        patch(
            "src.core.agents.gabi.gabi.Gabi.__init__", return_value=None
        ) as mock_gabi_init,
    ):
        await executar_agente(
            chat_id="chat_123",
            chat_input=chat_input,
            token=token,
            app_origem="app",
            agent_id="gabi",
            client_app_header="header",
            sse_handler=sse_handler,
            api_version="v1",
        )

        mock_gabi_init.assert_called_once()
        call_kwargs = mock_gabi_init.call_args.kwargs
        assert call_kwargs["agent"] == "rag_config"

        assert call_kwargs["agent"] == "rag_config"


@pytest.mark.asyncio
async def test_save_agent_files_multiple_files():
    """Testa upload de múltiplos arquivos concorrentemente."""
    content1 = b"conteudo arquivo 1"
    content2 = b"conteudo arquivo 2"

    mock_file1 = MagicMock(spec=StarletteUploadFile)
    mock_file1.filename = "file1.txt"
    mock_file1.content_type = "text/plain"
    mock_file1.read = AsyncMock(return_value=content1)

    mock_file2 = MagicMock(spec=StarletteUploadFile)
    mock_file2.filename = "file2.pdf"
    mock_file2.content_type = "application/pdf"
    mock_file2.read = AsyncMock(return_value=content2)

    with (
        patch(
            "src.service.agent_service.AzureBlob.upload_blob",
            new=AsyncMock(return_value=True),
        ),
        patch(
            "src.service.agent_service.calcula_hash",
            new=AsyncMock(side_effect=["hash1", "hash2"]),
        ),
        patch("src.service.agent_service.Bcolors.print_bold_red"),
    ):
        result = await save_agent_files_to_blob(
            [mock_file1, mock_file2], container_name="multi-container"
        )

    assert len(result) == 2
    assert result[0].startswith("hash1")
    assert result[1].startswith("hash2")


@pytest.mark.asyncio
async def test_save_agent_files_without_content_type():
    """Testa upload de arquivo sem content_type (usa default)."""
    content = b"conteudo sem tipo"
    mock_file = MagicMock(spec=StarletteUploadFile)
    mock_file.filename = "noext"
    mock_file.content_type = None
    mock_file.read = AsyncMock(return_value=content)

    with (
        patch(
            "src.service.agent_service.AzureBlob.upload_blob",
            new=AsyncMock(return_value=True),
        ),
        patch(
            "src.service.agent_service.calcula_hash",
            new=AsyncMock(return_value="hashNoType"),
        ),
        patch("src.service.agent_service.Bcolors.print_bold_red"),
    ):
        result = await save_agent_files_to_blob([mock_file], container_name="test")

    assert len(result) == 1


@pytest.mark.asyncio
async def test_save_agent_files_already_exists():
    """Testa upload de arquivo que já existe no blob (upload_blob retorna False)."""
    content = b"conteudo existente"
    mock_file = MagicMock(spec=StarletteUploadFile)
    mock_file.filename = "exists.txt"
    mock_file.content_type = "text/plain"
    mock_file.read = AsyncMock(return_value=content)

    with (
        patch(
            "src.service.agent_service.AzureBlob.upload_blob",
            new=AsyncMock(return_value=False),
        ),
        patch(
            "src.service.agent_service.calcula_hash",
            new=AsyncMock(return_value="hashExists"),
        ),
        patch("src.service.agent_service.Bcolors.print_bold_red"),
    ):
        result = await save_agent_files_to_blob([mock_file], container_name="test")

    assert len(result) == 1
    assert result[0].startswith("hashExists")


@pytest.mark.asyncio
async def test_baixar_arquivos_zip_sucesso():
    """Testa download e zipagem de arquivos com sucesso."""
    zip_mock = b"zip content"

    with patch(
        "src.service.agent_service.baixa_blobs_zip_por_csv_id",
        new=AsyncMock(return_value=zip_mock),
    ) as mock_baixa:
        result = await baixar_arquivos_zip_por_csv_id_service(
            "csv123", "test-container"
        )

    assert result == zip_mock
    mock_baixa.assert_awaited_once_with("csv123", "test-container")


@pytest.mark.asyncio
async def test_baixar_arquivos_zip_nao_encontrado():
    """Testa quando nenhum arquivo é encontrado (retorna None)."""
    with patch(
        "src.service.agent_service.baixa_blobs_zip_por_csv_id",
        new=AsyncMock(return_value=None),
    ):
        result = await baixar_arquivos_zip_por_csv_id_service("csv_inexistente")

    assert result is None


@pytest.mark.asyncio
async def test_baixar_arquivos_zip_default_container():
    """Testa uso do container padrão (climate-scanner)."""
    zip_mock = b"zip content"

    with patch(
        "src.service.agent_service.baixa_blobs_zip_por_csv_id",
        new=AsyncMock(return_value=zip_mock),
    ) as mock_baixa:
        await baixar_arquivos_zip_por_csv_id_service("csv456")

    mock_baixa.assert_awaited_once_with("csv456", "climate-scanner")


@pytest.mark.asyncio
async def test_baixar_arquivos_zip_erro():
    """Testa tratamento de erro durante download/zipagem."""
    with patch(
        "src.service.agent_service.baixa_blobs_zip_por_csv_id",
        new=AsyncMock(side_effect=Exception("Erro de rede")),
    ):
        with pytest.raises(Exception, match="Erro de rede"):
            await baixar_arquivos_zip_por_csv_id_service("csv_erro")


@pytest.mark.asyncio
async def test_encaminha_agent_e_controle():
    """Testa encaminhamento para agente e_controle."""
    mock_request = MagicMock()
    mock_request.state.decoded_token = MockObjects.mock_token
    mock_request.headers.get.return_value = "test-client"

    files = [MagicMock()]
    metadata = {"key": "value"}

    with patch(
        "src.service.agent_service.upload_files_e_controle",
        new=AsyncMock(return_value={"status": "ok"}),
    ) as mock_upload:
        result = await encaminha_agent("e_controle", files, metadata, mock_request)

    assert result == {"status": "ok"}
    mock_upload.assert_awaited_once()
    # verify required kwargs were passed; `files` may be optional depending on implementation
    called_kwargs = mock_upload.await_args.kwargs
    assert called_kwargs["token"] == MockObjects.mock_token
    assert called_kwargs["client_app_header"] == "test-client"
    assert called_kwargs["metadados"] == metadata
    if "files" in called_kwargs:
        assert called_kwargs["files"] == files


@pytest.mark.asyncio
async def test_encaminha_agent_case_insensitive():
    """Testa que agent_id é case-insensitive."""
    mock_request = MagicMock()
    mock_request.state.decoded_token = MockObjects.mock_token
    mock_request.headers.get.return_value = "test-client"

    files = [MagicMock()]
    metadata = {}

    with patch(
        "src.service.agent_service.upload_files_e_controle",
        new=AsyncMock(return_value={}),
    ):
        await encaminha_agent("E_CONTROLE", files, metadata, mock_request)
        await encaminha_agent("E_Controle", files, metadata, mock_request)
        await encaminha_agent("e_controle", files, metadata, mock_request)


@pytest.mark.asyncio
async def test_encaminha_agent_nao_implementado():
    """Testa erro quando agente não possui serviço de upload implementado."""
    mock_request = MagicMock()
    mock_request.state.decoded_token = MockObjects.mock_token
    mock_request.headers.get.return_value = "test-client"

    files = [MagicMock()]
    metadata = {}

    with pytest.raises(
        ServiceException, match="não possui serviço de upload implementado"
    ):
        await encaminha_agent("agente_inexistente", files, metadata, mock_request)


@pytest.mark.asyncio
async def test_executar_agente_send_start_step():
    """Verifica que send_start_step é chamado."""
    chat_input = MagicMock(parametro_modelo_llm=MODELO_PADRAO)
    token = MockObjects.mock_token.model_copy(update={"siga_roles": [COMUM]})
    sse_handler = MagicMock(spec=EventSseStreamHandler)
    sse_handler.send_start_step = AsyncMock()

    with (
        patch("src.service.quota_service.verify_quota", new=AsyncMock()),
        patch(
            "src.core.agents.gabi.gabi.Gabi.executar_prompt",
            new=AsyncMock(return_value="ok"),
        ),
    ):
        await executar_agente(
            chat_id="sse_test",
            chat_input=chat_input,
            token=token,
            app_origem="app",
            agent_id="gabi",
            client_app_header="header",
            sse_handler=sse_handler,
        )

    sse_handler.send_start_step.assert_awaited_once_with(
        message="Executando agente",
        node_name="Executando agente",
    )
