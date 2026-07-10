import os
from unittest.mock import MagicMock, patch

import pytest

from src.util.vertexai_util import (
    generete_vertexai_credentials_file,
    remove_vertexai_credentials_file,
)


@pytest.mark.asyncio
async def test_cria_arquivo_credenciais_vertexai():
    """
    Testa se a função `generete_vertexai_credentials_file` cria corretamente o arquivo
    de credenciais do Vertex AI e configura a variável de ambiente necessária.

    Cenário:
    - Um arquivo temporário é criado para armazenar as credenciais.
    - As credenciais são obtidas do segredo `GCP_GEMINI_SECRET`.
    - A variável de ambiente `GOOGLE_APPLICATION_CREDENTIALS` é configurada com o caminho do arquivo.
    - O logger registra a operação.

    Verificações:
    - Confirma que o arquivo temporário é criado.
    - Confirma que o segredo `GCP_GEMINI_SECRET` é acessado.
    - Confirma que a variável de ambiente `GOOGLE_APPLICATION_CREDENTIALS` é configurada.
    - Confirma que o logger registra a operação.
    """
    mock_tempfile_instance = MagicMock()
    mock_tempfile_instance.__enter__.return_value.name = "/tmp/fake.json"
    mock_tempfile_instance.__enter__.return_value.write = MagicMock()

    with (
        patch(
            "src.util.vertexai_util.configs.GCP_GEMINI_SECRET.get_secret_value",
            return_value='{"key": "value"}',
        ) as mock_secret,
        patch(
            "src.util.vertexai_util.NamedTemporaryFile",
            return_value=mock_tempfile_instance,
        ) as mock_tempfile,
        patch.dict(os.environ, {}, clear=True),
        patch("src.util.vertexai_util.logger") as mock_logger,
    ):
        await generete_vertexai_credentials_file()

        mock_tempfile.assert_called_once()
        mock_secret.assert_called_once()
        assert "GOOGLE_APPLICATION_CREDENTIALS" in os.environ
        assert mock_logger.info.called


@pytest.mark.asyncio
async def test_remove_arquivo_credenciais_vertexai():
    """
    Testa se a funcão `remove_vertexai_credentials_file` remove corretamente o arquivo
    de credenciais do Vertex AI e registra a operação no logger.

    Cenário:
    - A variável de ambiente `GOOGLE_APPLICATION_CREDENTIALS` está configurada com o caminho
      de um arquivo temporário.
    - O método `os.remove` é chamado para excluir o arquivo.
    - O logger registra a operação.

    Verificações:
    - Confirma que `os.remove` é chamado com o caminho correto.
    - Confirma que o logger registra a operação.
    """
    with (
        patch.dict(
            os.environ,
            {"GOOGLE_APPLICATION_CREDENTIALS": "/path/to/tempfile"},
            clear=True,
        ),
        patch("os.remove") as mock_remove,
        patch("src.util.vertexai_util.logger") as mock_logger,
    ):
        await remove_vertexai_credentials_file()

        mock_remove.assert_called_once_with("/path/to/tempfile")
        mock_logger.info.assert_called()


@pytest.mark.asyncio
async def test_remove_arquivo_credenciais_vertexai_file_not_found():
    """
    Testa se a função `remove_vertexai_credentials_file` lida corretamente
    com o caso em que o arquivo de credenciais não existe (FileNotFoundError).

    Cenário:
    - A variável de ambiente `GOOGLE_APPLICATION_CREDENTIALS` está configurada.
    - O arquivo não existe e `os.remove` lança `FileNotFoundError`.
    - A exceção deve ser capturada e o programa deve continuar normalmente.

    Verificações:
    - Confirma que `os.remove` é chamado.
    - Confirma que a exceção `FileNotFoundError` não propaga.
    """
    with (
        patch.dict(
            os.environ,
            {"GOOGLE_APPLICATION_CREDENTIALS": "/path/to/nonexistent"},
            clear=True,
        ),
        patch("os.remove", side_effect=FileNotFoundError) as mock_remove,
        patch("src.util.vertexai_util.logger") as mock_logger,
    ):
        # Não deve lançar exceção
        await remove_vertexai_credentials_file()

        mock_remove.assert_called_once_with("/path/to/nonexistent")
        # Logger não deve ser chamado quando arquivo não existe
        mock_logger.info.assert_not_called()
