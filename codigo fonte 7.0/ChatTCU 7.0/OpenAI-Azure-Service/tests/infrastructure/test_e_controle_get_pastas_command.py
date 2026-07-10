import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.infrastructure.lang_graph.command.commands.e_controle_get_pastas_command import (
    EControleGetPastasCommand,
)
from src.infrastructure.lang_graph.dto.command_dtos import ComponentConfigRequestDTO
from src.infrastructure.security_tokens import DecodedToken


@pytest.fixture
def decoded_token():
    return DecodedToken(
        login="testuser",
        siga_culs="culs",
        siga_nuls="nuls",
        siga_clot="clot",
        siga_slot="slot",
        siga_lot="lot",
        siga_luls="luls",
    )


@pytest.fixture
def component_config_listar_pastas():
    return ComponentConfigRequestDTO(
        content_data=[{"operacao": "listar_pastas"}],
        component_name="e_controle_pastas",
        content_object=None,
        chat_id="notebook_test",
        agent_id="e_controle",
    )


@pytest.fixture
def component_config_listar_arquivos():
    return ComponentConfigRequestDTO(
        content_data=[{"operacao": "listar_arquivos", "pasta_nome": "881"}],
        component_name="e_controle_pastas",
        content_object=None,
        chat_id="notebook_test",
        agent_id="e_controle",
    )


@pytest.mark.asyncio
@patch(
    "src.infrastructure.lang_graph.command.commands.e_controle_get_pastas_command.BlobServiceClient"
)
@patch(
    "src.infrastructure.lang_graph.command.commands.e_controle_get_pastas_command.UploadMongo"
)
async def test_listar_arquivos_success(
    mock_upload_mongo,
    mock_blob_service_client,
    component_config_listar_arquivos,
    decoded_token,
):
    mock_upload_mongo.listar_tudo = AsyncMock(
        return_value=[
            {
                "nome_blob": "file1.pdf",
                "nome": "Arquivo Real.pdf",
                "_id": "mongoid1",
                "status": "PRONTO",
                "data_criacao": "2024-01-01T00:00:00",
                "tipo_midia": "application/pdf",
                "tamanho": "12345",
            }
        ]
    )
    mock_container_client = MagicMock()
    mock_container_client.exists.return_value = True
    mock_blob = MagicMock()
    mock_blob.name = "881/file1.pdf"
    mock_blob.size = 12345
    mock_blob.last_modified = MagicMock(isoformat=lambda: "2024-01-01T00:00:00")
    mock_blob.content_settings = MagicMock(content_type="application/pdf")
    mock_container_client.list_blobs.return_value = [mock_blob]
    mock_blob_service_client.from_connection_string.return_value.get_container_client.return_value = mock_container_client

    cmd = EControleGetPastasCommand(component_config_listar_arquivos, decoded_token)
    response = await cmd.execute()
    assert response.status_code == 200
    data = response.body.decode() if hasattr(response.body, "decode") else response.body
    assert "Arquivo Real.pdf" in str(data)
    assert "mongoid1" in str(data)


@pytest.mark.asyncio
@patch(
    "src.infrastructure.lang_graph.command.commands.e_controle_get_pastas_command.BlobServiceClient"
)
async def test_listar_pastas_empty(
    mock_blob_service_client, component_config_listar_pastas, decoded_token
):
    mock_container_client = MagicMock()
    mock_container_client.exists.return_value = False
    mock_blob_service_client.from_connection_string.return_value.get_container_client.return_value = mock_container_client

    cmd = EControleGetPastasCommand(component_config_listar_pastas, decoded_token)
    response = await cmd.execute()
    assert response.status_code == 200
    assert response.body == b"[]"


@pytest.mark.asyncio
@patch(
    "src.infrastructure.lang_graph.command.commands.e_controle_get_pastas_command.BlobServiceClient"
)
@patch(
    "src.infrastructure.lang_graph.command.commands.e_controle_get_pastas_command.UploadMongo"
)
async def test_listar_arquivos_empty(
    mock_upload_mongo,
    mock_blob_service_client,
    component_config_listar_arquivos,
    decoded_token,
):
    mock_upload_mongo.listar_tudo = AsyncMock(return_value=[])
    mock_container_client = MagicMock()
    mock_container_client.exists.return_value = False
    mock_blob_service_client.from_connection_string.return_value.get_container_client.return_value = mock_container_client

    cmd = EControleGetPastasCommand(component_config_listar_arquivos, decoded_token)
    response = await cmd.execute()
    assert response.status_code == 200
    assert response.body == b"[]"


@pytest.mark.asyncio
@patch(
    "src.infrastructure.lang_graph.command.commands.e_controle_get_pastas_command.BlobServiceClient"
)
@patch(
    "src.infrastructure.lang_graph.command.commands.e_controle_get_pastas_command.UploadMongo"
)
async def test_listar_arquivos_sem_nome_blob(
    mock_upload_mongo,
    mock_blob_service_client,
    component_config_listar_arquivos,
    decoded_token,
):
    # Testa arquivo mongo sem nome_blob
    mock_upload_mongo.listar_tudo = AsyncMock(
        return_value=[{"nome": "Arquivo Sem Blob", "_id": "mongoid2"}]
    )
    mock_container_client = MagicMock()
    mock_container_client.exists.return_value = True
    mock_blob = MagicMock()
    mock_blob.name = "881/file2.pdf"
    mock_blob.size = 12345
    mock_blob.last_modified = MagicMock(isoformat=lambda: "2024-01-01T00:00:00")
    mock_blob.content_settings = MagicMock(content_type="application/pdf")
    mock_container_client.list_blobs.return_value = [mock_blob]
    mock_blob_service_client.from_connection_string.return_value.get_container_client.return_value = mock_container_client

    cmd = EControleGetPastasCommand(component_config_listar_arquivos, decoded_token)
    response = await cmd.execute()
    assert response.status_code == 200


@pytest.mark.asyncio
@patch(
    "src.infrastructure.lang_graph.command.commands.e_controle_get_pastas_command.BlobServiceClient"
)
async def test_listar_pastas_success(
    mock_blob_service_client, component_config_listar_pastas, decoded_token
):
    mock_container_client = MagicMock()
    mock_container_client.exists.return_value = True

    # Corrija aqui: defina o atributo .name explicitamente
    mock_blob1 = MagicMock()
    mock_blob1.name = "881/file1.pdf"
    mock_blob2 = MagicMock()
    mock_blob2.name = "882/file2.pdf"
    mock_blob3 = MagicMock()
    mock_blob3.name = "881/file3.pdf"
    mock_container_client.list_blobs.return_value = [mock_blob1, mock_blob2, mock_blob3]

    mock_blob_service_client.from_connection_string.return_value.get_container_client.return_value = mock_container_client

    cmd = EControleGetPastasCommand(component_config_listar_pastas, decoded_token)
    response = await cmd.execute()
    assert response.status_code == 200
    data = response.body.decode() if hasattr(response.body, "decode") else response.body
    assert "881" in str(data)
    assert "882" in str(data)


@pytest.mark.asyncio
@patch(
    "src.infrastructure.lang_graph.command.commands.e_controle_get_pastas_command.BlobServiceClient"
)
async def test_operacao_default(mock_blob_service_client, decoded_token):
    # Testa quando content_data está vazio ou None
    component_config = ComponentConfigRequestDTO(
        content_data=[],
        component_name="e_controle_pastas",
        content_object=None,
        chat_id="notebook_test",
        agent_id="e_controle",
    )
    mock_container_client = MagicMock()
    mock_container_client.exists.return_value = True
    mock_container_client.list_blobs.return_value = []
    mock_blob_service_client.from_connection_string.return_value.get_container_client.return_value = mock_container_client

    cmd = EControleGetPastasCommand(component_config, decoded_token)
    response = await cmd.execute()
    assert response.status_code == 200


@pytest.mark.asyncio
@patch(
    "src.infrastructure.lang_graph.command.commands.e_controle_get_pastas_command.BlobServiceClient"
)
@patch(
    "src.infrastructure.lang_graph.command.commands.e_controle_get_pastas_command.UploadMongo"
)
async def test_listar_arquivos_com_subdiretorio(
    mock_upload_mongo,
    mock_blob_service_client,
    component_config_listar_arquivos,
    decoded_token,
):
    # Mock Mongo
    mock_upload_mongo.listar_tudo = AsyncMock(return_value=[])

    # Mock blobs: um arquivo e um "subdiretório"
    mock_blob_file = MagicMock()
    mock_blob_file.name = "881/arquivo.pdf"
    mock_blob_file.size = 1234
    mock_blob_file.last_modified = MagicMock(isoformat=lambda: "2024-01-01T00:00:00")
    mock_blob_file.content_settings = MagicMock(content_type="application/pdf")

    mock_blob_dir = MagicMock()
    mock_blob_dir.name = "881/subpasta/"
    mock_blob_dir.size = 0

    mock_container_client = MagicMock()
    mock_container_client.exists.return_value = True
    mock_container_client.list_blobs.return_value = [mock_blob_file, mock_blob_dir]
    mock_blob_service_client.from_connection_string.return_value.get_container_client.return_value = mock_container_client

    cmd = EControleGetPastasCommand(component_config_listar_arquivos, decoded_token)
    response = await cmd.execute()
    assert response.status_code == 200
    data = json.loads(response.body.decode())
    # Só o arquivo deve aparecer, não o subdiretório
    assert any("arquivo.pdf" in item["nome"] for item in data)
    assert all(not item["nome"].endswith("/") for item in data)
