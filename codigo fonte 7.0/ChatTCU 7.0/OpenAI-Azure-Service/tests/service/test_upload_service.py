import io
from io import BytesIO
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from aioresponses import aioresponses
from fastapi import HTTPException, UploadFile
from starlette import status

from src.domain.enum.agente_rudi_enum import AgpRudiEnum
from src.domain.schemas import GabiResponse, ItemSistema
from src.exceptions import ServiceException
from src.infrastructure.azure_blob.azure_blob import AzureBlob
from src.infrastructure.cognitive_search import cognitive_search
from src.infrastructure.security_tokens import DecodedToken
from src.service import upload_service
from src.service.upload_service import (
    get_link_info,
    processa_link,
    processa_link_yt,
)
from tests.util.mock_objects import MockObjects


@pytest.fixture
def decoded_token_sem_login(token_data):
    token_data["siga_luls"] = ""
    return DecodedToken.model_validate(token_data)


class TestUploadService:
    @pytest.fixture
    def _blob_service_client(self, mocker):
        mock = mocker.Mock()

        mocker.patch.object(
            upload_service.AzureBlob, "_AzureBlob__get_blob_service_client", mock
        )

        yield mock
        mocker.stopall()

    @pytest.fixture
    def _mock_mongo_db(self, mocker):
        mock = {"documentos": mocker.AsyncMock(), "arquivos": mocker.AsyncMock()}

        yield mock
        mocker.stopall()

    @pytest.fixture
    def _arquivo_upload(self, mocker):
        mock = mocker.Mock(spec=UploadFile)
        mock.filename = "teste.pdf"
        mock.content_type = "application/pdf"
        mock.size = 45 * 1024 * 1024
        mock.file = mocker.Mock()

        # Criando um mock para o método read que retorna um objeto bytes
        mock.read = mocker.AsyncMock(return_value=b"dados do arquivo")

        return mock

    @pytest.fixture
    def _search_client(self, mocker):
        trechos = []

        async def async_generator(*args, **kwargs):
            for trecho in trechos:
                yield trecho

        mock = mocker.AsyncMock(side_effect=async_generator)
        mocker.patch.object(cognitive_search.SearchClient, "search", mock)

        yield mock
        mocker.stopall()

    @pytest.fixture
    def _lista_itens(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(upload_service, "lista_itens", mock)

        yield mock
        mocker.stopall()

    @pytest.fixture
    def _busca_por_varios_ids(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(upload_service.UploadMongo, "busca_por_varios_ids", mock)

        yield mock
        mocker.stopall()

    @pytest.fixture
    def _adiciona_pasta(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(upload_service.UploadMongo, "inserir_pasta", mock)

        yield mock
        mocker.stopall()

    @pytest.fixture
    def _remover_varios(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(upload_service.UploadMongo, "remover_varios", mock)

        yield mock
        mocker.stopall()

    @pytest.fixture
    def _renomear_item(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(upload_service.UploadMongo, "renomear_item", mock)

        yield mock
        mocker.stopall()

    @pytest.fixture
    def _listar_filhos(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(upload_service.UploadMongo, "listar_filhos", mock)

        yield mock
        mocker.stopall()

    @pytest.fixture
    def _download_pasta_zipada(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(upload_service, "download_pasta_zipada", mock)

        yield mock
        mocker.stopall()

    @pytest.fixture
    def _busca_por_id(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(upload_service.UploadMongo, "busca_por_id", mock)

        yield mock
        mocker.stopall()

    @pytest.fixture
    def _download_arquivo(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(upload_service, "download_arquivo", mock)

        yield mock
        mocker.stopall()

    @pytest.fixture
    def _download_blob(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(AzureBlob, "download_blob", mock)

        yield mock
        mocker.stopall()

    @pytest.fixture
    def _copiar_item(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(upload_service.UploadMongo, "copiar_item", mock)

        yield mock
        mocker.stopall()

    @pytest.fixture
    def _mover_item(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(upload_service.UploadMongo, "mover_item", mock)

        yield mock
        mocker.stopall()

    @pytest.fixture
    def mock_arquivo(self):
        arquivo = MagicMock(spec=UploadFile)
        arquivo.filename = "test.pdf"
        arquivo.content_type = "application/pdf"
        arquivo.size = 1000
        arquivo.file = io.BytesIO(b"conteudo do arquivo")
        arquivo.read = AsyncMock(return_value=b"conteudo do arquivo")
        return arquivo

    @pytest.mark.asyncio
    async def test_excluir_arquivo_processado(self, mocker):
        mock_collection = mocker.AsyncMock()
        mock_collection.return_value.update_one = mocker.AsyncMock()

        mocker.patch.object(
            upload_service.UploadMongo, "get_collection", return_value=mock_collection
        )

        await upload_service.exclui_item("0123456789abcdef01234567", "teste")

        assert mock_collection.update_one.called is True

    @pytest.mark.asyncio
    async def test_deve_lancar_excecao_excluir_arquivo_processado_sem_nome_arquivo(
        self, mocker
    ):
        mock_collection = mocker.AsyncMock()
        mock_collection.return_value.update_one = mocker.AsyncMock()

        mocker.patch.object(
            upload_service.UploadMongo, "get_collection", return_value=mock_collection
        )

        with pytest.raises(Exception):
            await upload_service.exclui_item("", "teste")

        assert mock_collection.update_one.called is False

    @pytest.mark.asyncio
    async def test_deve_lancar_excecao_excluir_arquivo_processado_sem_usuario(
        self, mocker
    ):
        mock_collection = mocker.AsyncMock()
        mock_collection.return_value.update_one = mocker.AsyncMock()

        mocker.patch.object(
            upload_service.UploadMongo, "get_collection", return_value=mock_collection
        )

        with pytest.raises(Exception):
            await upload_service.exclui_item("teste", "")

        assert mock_collection.update_one.called is False

    @pytest.mark.asyncio
    async def test_listagem_arquivos_processados(self, mocker):
        esperado = [
            {
                "_id": "0123456789abcdef01234567",
                "nome": "teste",
                "usuario": "teste",
                "st_removido": False,
                "id_pasta_pai": -1,
                "data_criacao": "",
                "st_arquivo": True,
                "tamanho": "1024",
                "tipo_midia": "teste",
                "nome_blob": "teste",
                "status": "pronto",
            },
            {
                "_id": "0123456789abcdef01234568",
                "nome": "teste1",
                "usuario": "teste1",
                "st_removido": False,
                "id_pasta_pai": -1,
                "data_criacao": "",
                "st_arquivo": True,
                "tamanho": "1024",
                "tipo_midia": "teste1",
                "nome_blob": "teste1",
                "status": "pronto",
            },
        ]

        mocker.patch.object(
            upload_service.UploadMongo, "listar_tudo", return_value=esperado
        )

        retorno = await upload_service.lista_itens("teste")

        assert retorno[0].nome == esperado[0]["nome"]

    @pytest.mark.asyncio
    async def test_deve_lancar_excecao_listagem_arquivos_processados_sem_usuario(
        self, mocker
    ):
        spy_search = mocker.spy(upload_service.UploadMongo, "listar_tudo")

        with pytest.raises(Exception):
            await upload_service.lista_itens("")

        assert spy_search.called is False

    @pytest.mark.asyncio
    async def test_deve_lancar_excecao_processa_upload_sem_extenssao(
        self, _arquivo_upload, decoded_token, mocker
    ):
        _arquivo_upload.filename = "teste"
        with pytest.raises(Exception) as exc_info:
            await upload_service.processa_upload(
                "0123456789abcdef01234567",
                _arquivo_upload,
                decoded_token,
                "chat-tcu-playground",
            )

        assert exc_info.type == ServiceException
        assert str(exc_info.value) == "Tipo de arquivo não permitido!"

    @pytest.mark.asyncio
    async def test_deve_lancar_excecao_processa_upload_com_extenssao_nao_permitida(
        self, _arquivo_upload, decoded_token, mocker
    ):
        _arquivo_upload.filename = "teste.exe"
        with pytest.raises(Exception) as exc_info:
            await upload_service.processa_upload(
                "0123456789abcdef01234567",
                _arquivo_upload,
                decoded_token,
                "chat-tcu-playground",
            )

        assert exc_info.type == ServiceException
        assert str(exc_info.value) == "Tipo de arquivo não permitido!"

    @pytest.mark.asyncio
    async def test_deve_lancar_excecao_processa_upload_com_mimetype_nao_permitido(
        self, _arquivo_upload, decoded_token, mocker
    ):
        _arquivo_upload.content_type = "application/x-msdownload"
        with pytest.raises(Exception) as exc_info:
            await upload_service.processa_upload(
                "0123456789abcdef01234567",
                _arquivo_upload,
                decoded_token,
                "chat-tcu-playground",
            )

        assert exc_info.type == ServiceException
        assert str(exc_info.value) == "Tipo de arquivo não permitido!"

    @pytest.mark.asyncio
    async def test_deve_lancar_excecao_processa_upload_sem_usuario(
        self, _arquivo_upload, decoded_token_sem_login, mocker
    ):
        with pytest.raises(Exception) as exc_info:
            await upload_service.processa_upload(
                "0123456789abcdef01234567",
                _arquivo_upload,
                decoded_token_sem_login,
                "chat-tcu-playground",
            )

        assert exc_info.type == ServiceException
        assert str(exc_info.value) == "Usuário não identificado"

    # @patch("src.service.upload_service.calcula_hash", new_callable=AsyncMock)
    # @patch("src.service.upload_service.AzureBlob")
    # @patch(
    #     "src.infrastructure.mongo.upload_mongo.UploadMongo.inserir_arquivo",
    #     new_callable=AsyncMock,
    # )
    # @patch(
    #     "src.infrastructure.mongo.upload_mongo.UploadMongo.alterar_status",
    #     new_callable=AsyncMock,
    # )
    # @patch(
    #     "src.infrastructure.cognitive_search.documentos_cs.DocumentoCS.persiste_documentos",
    #     new_callable=AsyncMock,
    # )

    @pytest.mark.asyncio
    async def test_atribuir_arquivos_a_pastas(self):
        pasta = MockObjects.criar_item_sistema(id=1, nome="Pasta", usuario="usuario")
        arquivo = MockObjects.criar_item_sistema(
            id_pasta_pai=1, nome="Arquivo", usuario="usuario"
        )
        mock_list_pasta = [pasta]
        mock_list_arquivo = [arquivo]
        await upload_service.atribuir_arquivos_a_pastas(
            mock_list_pasta, mock_list_arquivo
        )
        assert mock_list_pasta[0].arquivos.__len__() == 1

    @pytest.mark.asyncio
    async def test_lista_pastas_com_arquivos(self, _lista_itens):
        pasta_mock = MockObjects.criar_item_sistema(
            id=1, nome="Pasta", usuario="usuario"
        )
        arquivo_mock = MockObjects.criar_item_sistema(
            id_pasta_pai=1, nome="Arquivo", usuario="usuario"
        )

        # Mock returns pasta for arquivos=False, arquivo for arquivos=True
        _lista_itens.side_effect = [[pasta_mock], [arquivo_mock]]

        resposta = await upload_service.lista_pastas_com_arquivos("Teste")
        assert resposta.__len__() == 2
        # resposta[0] é raiz (id=-1, sem arquivos)
        assert resposta[0].arquivos.__len__() == 0
        # resposta[1] é pasta_mock (id=1, com 1 arquivo)
        assert resposta[1].arquivos.__len__() == 1

    @pytest.mark.asyncio
    async def test_busca_itens_por_ids(self, _busca_por_varios_ids):
        item_mock = MockObjects.mock_item
        _busca_por_varios_ids.return_value = item_mock
        resposta = await upload_service.busca_itens_por_ids(["Teste"], "Teste")
        assert resposta.__len__() == 1
        assert resposta[0].id == item_mock[0]["_id"]

    @pytest.mark.asyncio
    async def test_busca_itens_por_ids_usuario_nao_identificado(self):
        with pytest.raises(Exception) as exc_info:
            await upload_service.busca_itens_por_ids(["Teste"], "")
        assert exc_info.value.args[0] == "Usuário não identificado"

    @pytest.mark.asyncio
    async def test_adiciona_pasta_usuario_nao_identificado(self):
        with pytest.raises(Exception) as exc_info:
            await upload_service.adiciona_pasta("", "Teste")
        assert exc_info.value.args[0] == "Usuário não identificado"

    @pytest.mark.asyncio
    async def test_adiciona_pasta_nome_da_pasta_nao_identificado(self):
        with pytest.raises(Exception) as exc_info:
            await upload_service.adiciona_pasta("Teste", "")
        assert exc_info.value.args[0] == "Nome da pasta não identificado"

    @pytest.mark.asyncio
    async def test_adiciona_pasta(self, _adiciona_pasta):
        mock_item = MockObjects.mock_item_sistema
        _adiciona_pasta.return_value = mock_item
        resposta = await upload_service.adiciona_pasta("Teste", "Teste")
        assert resposta == mock_item

    @pytest.mark.asyncio
    async def test_exclui_varios_itens_sem_itens_para_excluir(self):
        with pytest.raises(Exception) as exc_info:
            await upload_service.exclui_varios_itens([], "Teste")
        assert exc_info.value.args[0] == "Não foi localizado itens para excluir"

    @pytest.mark.asyncio
    async def test_exclui_varios_itens_usuario_nao_identificado(self):
        with pytest.raises(Exception) as exc_info:
            await upload_service.exclui_varios_itens(
                [MockObjects.mock_item_sistema], ""
            )
        assert exc_info.value.args[0] == "Usuário não identificado"

    @pytest.mark.asyncio
    async def test_exclui_varios_itens(self, _busca_por_id, _remover_varios):
        await upload_service.exclui_varios_itens(
            [MockObjects.mock_item_sistema], "Teste"
        )
        assert _remover_varios.called is True

    @pytest.mark.asyncio
    async def test_renomear_item_id_nao_identificado(self):
        with pytest.raises(Exception) as exc_info:
            await upload_service.renomear_item("", "Teste", "Teste")
        assert exc_info.value.args[0] == "Id do item não identificado"

    @pytest.mark.asyncio
    async def test_renomear_item_novo_nome_nao_identificado(self):
        with pytest.raises(Exception) as exc_info:
            await upload_service.renomear_item("Teste", "", "Teste")
        assert exc_info.value.args[0] == "Novo nome para o item não identificado"

    @pytest.mark.asyncio
    async def test_renomear_item_usuario_nao_identificado(self):
        with pytest.raises(Exception) as exc_info:
            await upload_service.renomear_item("Teste", "Teste", "")
        assert exc_info.value.args[0] == "Usuário não identificado"

    @pytest.mark.asyncio
    async def test_renomear_item(self, _renomear_item):
        await upload_service.renomear_item("Teste", "Teste", "Teste")
        assert _renomear_item.called is True

    @pytest.mark.asyncio
    async def test_download_item_usuario_nao_identificado(self):
        item_id_valido = "1234567890abcdef12345678"
        with pytest.raises(Exception) as exc_info:
            await upload_service.download_item(
                item_id_valido, "", transcricao=False, ata=False
            )
        assert exc_info.value.args[0] == "Usuário não identificado"

    @pytest.mark.asyncio
    async def test_download_item_id_nao_identificado(self):
        with pytest.raises(Exception) as exc_info:
            await upload_service.download_item(
                "", "Teste", transcricao=False, ata=False
            )
        assert exc_info.value.args[0] == "Id do item não identificado"

    @pytest.mark.asyncio
    async def test_download_item_item_id_positivo(
        self, _listar_filhos, _busca_por_id, _download_arquivo
    ):
        _listar_filhos.return_value = [MockObjects.mock_item_sistema]
        _listar_filhos.return_value[0].st_arquivo = True
        _listar_filhos.return_value[0].arquivos = []
        _busca_por_id.return_value = MockObjects.mock_item_sistema
        _download_arquivo.return_value = MockObjects.mock_stream

        item_id_valido = "1234567890abcdef12345678"
        resposta = await upload_service.download_item(
            item_id_valido, "Teste", transcricao=False, ata=False
        )

        assert (
            resposta.headers["Content-Disposition"] == "attachment;filename=Teste.zip"
        )

    @pytest.mark.asyncio
    async def test_download_arquivo(self, _download_blob):
        _download_blob.return_value = BytesIO(b"conteudo do arquivo")
        mock_arquivo = MockObjects.criar_item_sistema(
            nome_blob="Nome_Teste.mp3", tipo_midia="audio/mpeg"
        )

        resposta = await upload_service.download_arquivo(mock_arquivo)

        assert (
            resposta.headers["Content-Disposition"]
            == 'attachment; filename="Nome_Teste.mp3"'
        )

    @pytest.mark.asyncio
    async def test_download_arquivo_exception(self, _download_blob):
        _download_blob.side_effect = Exception("Teste exception")
        mock_arquivo = MockObjects.criar_item_sistema()

        with pytest.raises(Exception) as exc_info:
            await upload_service.download_arquivo(mock_arquivo)

        assert (
            str(exc_info.value)
            == "500: Ocorreu um erro inesperado ao processar o download. Tente novamente mais tarde."
        )

    @pytest.mark.asyncio
    async def test_download_pasta_zipada(self, _download_blob):
        _download_blob.return_value = b"Teste: \x00\x01"
        mock_pasta = MockObjects.criar_item_sistema()
        mock_arquivo = MockObjects.criar_item_sistema()
        mock_pasta.arquivos = [mock_arquivo]
        resposta = await upload_service.download_pasta_zipada(mock_pasta)
        assert resposta.headers.values()[0] == "attachment;filename=Nome_Teste.zip"

    @pytest.mark.asyncio
    async def test_download_pasta_zipada_falha_ao_selecionar_arquivos(
        self, _download_blob
    ):
        _download_blob.side_effect = Exception
        mock_pasta = MockObjects.mock_item_sistema
        mock_pasta.arquivos = []
        with pytest.raises(Exception) as exc_info:
            await upload_service.download_pasta_zipada(mock_pasta)
        assert (
            exc_info.value.args[0]
            == "Falha ao selecionar os arquivos da pasta para download"
        )

    @pytest.mark.asyncio
    async def test_copiar_itens(self, _copiar_item):
        _copiar_item.return_value = MockObjects.mock_item_sistema
        _copiar_item.return_value.arquivos = []
        resposta = await upload_service.copiar_itens("Teste", ["1"], "Teste")
        assert resposta.status_code == status.HTTP_201_CREATED
        assert "Itens copiados com sucesso" in resposta.body.decode("utf-8")

    @pytest.mark.asyncio
    async def test_copiar_itens_destino_nao_identificado(self, _download_blob):
        with pytest.raises(Exception) as exc_info:
            await upload_service.copiar_itens("", ["Teste"], "Teste")
        assert exc_info.value.args[0] == "Pasta de destino não identificada"

    @pytest.mark.asyncio
    async def test_copiar_itens_nao_identificado_para_movimentacao(
        self, _download_blob
    ):
        with pytest.raises(Exception) as exc_info:
            await upload_service.copiar_itens("Teste", [], "Teste")
        assert exc_info.value.args[0] == "Itens não identificados para movimentação"

    @pytest.mark.asyncio
    async def test_copiar_itens_usuario_nao_identificado(self, _download_blob):
        with pytest.raises(Exception) as exc_info:
            await upload_service.copiar_itens("Teste", ["Teste"], "")
        assert exc_info.value.args[0] == "Usuário não identificado"

    @pytest.mark.asyncio
    async def test_copiar_itens_erro_ao_copiar_arquivos(
        self, _copiar_item, _busca_por_id
    ):
        _copiar_item.side_effect = Exception("Teste Exception")
        _busca_por_id.return_value = MockObjects.mock_item_sistema
        resposta = await upload_service.copiar_itens("Teste", ["1"], "Teste")
        assert resposta.status_code == status.HTTP_201_CREATED
        assert "Erro ao copiar os arquivos 'Nome Teste!" in resposta.body.decode(
            "utf-8"
        )

    @pytest.mark.asyncio
    async def test_mover_itens_destino_nao_identificado(self, _download_blob):
        with pytest.raises(Exception) as exc_info:
            await upload_service.mover_itens("", ["Teste"], "Teste")
        assert exc_info.value.args[0] == "Pasta de destino não identificada"

    @pytest.mark.asyncio
    async def test_mover_itens_nao_identificado_para_movimentacao(self, _download_blob):
        with pytest.raises(Exception) as exc_info:
            await upload_service.mover_itens("Teste", [], "Teste")
        assert exc_info.value.args[0] == "Itens não identificados para movimentação"

    @pytest.mark.asyncio
    async def test_mover_itens_usuario_nao_identificado(self, _download_blob):
        with pytest.raises(Exception) as exc_info:
            await upload_service.mover_itens("Teste", ["Teste"], "")
        assert exc_info.value.args[0] == "Usuário não identificado"

    @pytest.mark.asyncio
    async def test_mover_itens(self, _mover_item):
        mock_item = MockObjects.mock_item_sistema
        _mover_item.return_value = mock_item
        resposta = await upload_service.mover_itens("Teste", ["1"], "Teste")
        assert resposta.status_code == status.HTTP_200_OK
        assert "Itens movidos com sucesso!" in resposta.body.decode("utf-8")

    @pytest.mark.asyncio
    async def test_mover_itens_erro_ao_copiar_arquivos(
        self, _mover_item, _busca_por_id
    ):
        _mover_item.side_effect = Exception("Teste Exception")
        _busca_por_id.return_value = MockObjects.criar_item_sistema()
        resposta = await upload_service.mover_itens("Teste", ["1"], "Teste")
        assert resposta.status_code == status.HTTP_200_OK
        assert "Erro ao mover os arquivos 'Nome Teste!" in resposta.body.decode("utf-8")

    @pytest.mark.asyncio
    async def test_download_arquivo_sucesso(self, _download_blob):
        mock_arquivo = ItemSistema(
            nome="Nome Teste",
            nome_blob="teste.mp3",
            tipo_midia="audio/mpeg",
            usuario="Usuario Teste",
            st_removido=False,
            id_pasta_pai=1,
            data_criacao=None,
            arquivos=[],
        )

        _download_blob.return_value = BytesIO(b"conteudo do arquivo")

        resposta = await upload_service.download_arquivo(
            mock_arquivo, transcricao=False
        )

        assert resposta.status_code == 200
        assert (
            resposta.headers["Content-Disposition"]
            == 'attachment; filename="teste.mp3"'
        )

    @pytest.mark.asyncio
    async def test_download_arquivo_transcricao_nao_suportada(self):
        mock_arquivo = ItemSistema(
            nome="Nome Teste",
            nome_blob="teste.txt",
            tipo_midia="text/plain",
            usuario="Usuario Teste",
            st_removido=False,
            id_pasta_pai=1,
            data_criacao=None,
            arquivos=[],
        )

        with pytest.raises(HTTPException) as exc_info:
            await upload_service.download_arquivo(mock_arquivo, transcricao=True)

        assert exc_info.value.status_code == 400
        assert "não suporta transcrição" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_download_arquivo_arquivo_nao_encontrado(self, _download_blob):
        mock_arquivo = ItemSistema(
            nome="Nome Teste",
            nome_blob="inexistente.mp3",
            tipo_midia="audio/mpeg",
            usuario="Usuario Teste",
            st_removido=False,
            id_pasta_pai=1,
            data_criacao=None,
            arquivos=[],
        )

        _download_blob.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            await upload_service.download_arquivo(mock_arquivo, transcricao=False)

        assert exc_info.value.status_code == 404
        assert "Arquivo não encontrado no servidor" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_generate_zip_transcricao_sucesso(self):
        mock_azb = AsyncMock(AzureBlob)
        mock_azb.download_blob.return_value = b"conteudo do arquivo de transcricao"
        arquivos_transcricao = ["transcricao1.txt", "transcricao2.txt"]

        with patch("src.service.upload_service.AzureBlob", return_value=mock_azb):
            zip_stream = await upload_service.generate_zip_transcricao(
                arquivos_transcricao, mock_azb
            )

        assert isinstance(zip_stream, BytesIO)

    @pytest.mark.asyncio
    async def test_generate_zip_transcricao_arquivo_nao_encontrado(self):
        mock_azb = AsyncMock(AzureBlob)
        mock_azb.download_blob.return_value = None
        arquivos_transcricao = ["transcricao_inexistente.txt"]

        with patch("src.service.upload_service.AzureBlob", return_value=mock_azb):
            with pytest.raises(HTTPException) as exc_info:
                await upload_service.generate_zip_transcricao(
                    arquivos_transcricao, mock_azb
                )

            assert exc_info.value.status_code == 404
            assert (
                "Arquivo transcricao_inexistente.txt não encontrado no servidor"
                in exc_info.value.detail
            )

    @patch("yt_dlp.YoutubeDL")
    def test_get_link_info_sucesso(self, mock_youtube_dl):
        mock_instance = mock_youtube_dl.return_value.__enter__.return_value
        mock_instance.extract_info.return_value = {
            "title": "Vídeo Teste",
            "id": "abc123",
            "is_live": False,
            "requested_formats": [{"filesize": 1000000}, {"filesize_approx": 2000000}],
        }

        titulo, tamanho, video_id = get_link_info("http://youtube.com/test")

        assert titulo == "Vídeo Teste"
        assert tamanho == 3000000
        assert video_id == "abc123"

    @patch("yt_dlp.YoutubeDL")
    def test_lanca_excecao_para_erro_generico(self, mock_youtube_dl):
        mock_instance = mock_youtube_dl.return_value.__enter__.return_value
        mock_instance.extract_info.side_effect = Exception("Erro genérico")

        with pytest.raises(ServiceException) as exc_info:
            get_link_info("http://youtube.com/test")

        assert str(exc_info.value) == "Erro ao recuperar as informações do video"

    @patch("yt_dlp.YoutubeDL")
    def test_lanca_excecao_quando_formato_nao_disponivel(self, mock_youtube_dl):
        mock_instance = mock_youtube_dl.return_value.__enter__.return_value
        mock_instance.extract_info.side_effect = Exception(
            "Requested format is not available"
        )

        with pytest.raises(ServiceException) as exc_info:
            get_link_info("http://youtube.com/test")

        assert str(exc_info.value) == "Vídeo sem formato disponivel para download"

    @patch("yt_dlp.YoutubeDL")
    def test_lanca_excecao_para_video_ao_vivo_em_transmissao(self, mock_youtube_dl):
        mock_instance = mock_youtube_dl.return_value.__enter__.return_value
        mock_instance.extract_info.return_value = {
            "title": "Live Test",
            "id": "live123",
            "is_live": True,
            "was_live": False,
        }

        with pytest.raises(ServiceException) as exc_info:
            get_link_info("http://youtube.com/test")

        assert (
            str(exc_info.value)
            == "Vídeos ao vivo do YouTube não podem ser transcritos."
        )

    @pytest.mark.asyncio
    async def test_returns_gabiresponse_for_youtube_link(self):
        id_pasta_pai = "123"
        link = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        token = MockObjects.mock_token

        with patch(
            "src.service.upload_service.processa_link_yt", new_callable=AsyncMock
        ) as mock_processa_link_yt:
            mock_processa_link_yt.return_value = GabiResponse(
                transcript="", summary="", itens_filenames=[]
            )
            result = await processa_link(id_pasta_pai, link, token)

        assert isinstance(result, GabiResponse)
        mock_processa_link_yt.assert_awaited_once_with(id_pasta_pai, link, token)

    @pytest.mark.asyncio
    async def test_returns_itemsistema_for_non_youtube_link(self):
        id_pasta_pai = "123"
        link = "https://example.com/document"
        token = MockObjects.mock_token
        with patch(
            "src.service.upload_service.processa_link_comum", new_callable=AsyncMock
        ) as mock_processa_link_comum:
            mock_processa_link_comum.return_value = ItemSistema(
                nome="",
                nome_blob="",
                tipo_midia="",
                usuario="",
                st_removido=False,
                id_pasta_pai=1,
                data_criacao=None,
                arquivos=[],
            )
            result = await processa_link(id_pasta_pai, link, token)

        assert isinstance(result, ItemSistema)
        mock_processa_link_comum.assert_awaited_once_with(id_pasta_pai, link, token)

    @pytest.mark.asyncio
    async def test_processa_link_yt_lanca_excecao_quando_usuario_nao_identificado(self):
        token = token = MockObjects.mock_token.model_copy(update={"login": None})
        id_pasta_pai = "123"
        link = "http://youtube.com/video123"

        with pytest.raises(ServiceException) as exc_info:
            await processa_link_yt(id_pasta_pai, link, token)

        assert "Usuário não identificado" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_processa_link_yt_lanca_excecao_quando_erro_ao_recuperar_informacoes_do_video(
        self,
    ):
        token = MockObjects.mock_token
        id_pasta_pai = "123"
        link = "http://youtube.com/video123"

        with patch("src.service.upload_service.get_link_info") as mock_get_link_info:
            mock_get_link_info.side_effect = ServiceException(
                "Erro ao recuperar as informações do video"
            )

            with pytest.raises(ServiceException) as exc_info:
                await processa_link_yt(id_pasta_pai, link, token)

            assert "Erro ao recuperar as informações do video" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_processa_link_yt_try_except_remove_item_e_relanca_excecao(self):
        token = MockObjects.mock_token
        id_pasta_pai = "123"
        link = "http://youtube.com/video123"
        mock_item = ItemSistema(
            id="mock_id",
            nome="video.mp4",
            id_pasta_pai=id_pasta_pai,
            tipo_midia="video/mp4",
            tamanho="1024",
            usuario=token.login.lower(),
            yt_link=link,
            nome_blob="yt-video123-1024.mp4",
            status="ARMAZENADO",
            st_arquivo=True,
            st_removido=False,
            data_criacao="2023-01-01 00:00:00",
        )

        with (
            patch(
                "src.service.upload_service.get_link_info",
                return_value=("video", 1024, "video123"),
            ),
            patch(
                "src.service.upload_service.UploadMongo.inserir_arquivo",
                return_value=mock_item,
            ),
            patch(
                "src.service.upload_service.processa_com_gabi",
                side_effect=Exception("Erro no processamento"),
            ),
            patch("src.service.upload_service.UploadMongo.remover") as mock_remover,
        ):
            with pytest.raises(Exception) as exc_info:
                await processa_link_yt(id_pasta_pai, link, token)

            # Verifica se a exceção foi relançada
            assert "Erro no processamento" in str(exc_info.value)

            # Verifica se o item foi removido
            mock_remover.assert_called_once_with(
                object_id=mock_item.id, usr=token.login.lower()
            )

    @pytest.mark.asyncio
    async def test_upload_arquivo_agente_agp_rudi_sucesso(self):
        token = MockObjects.mock_token
        mock_arquivo = MagicMock(spec=UploadFile)
        mock_arquivo.filename = "documento_rudi.pdf"
        mock_arquivo.content_type = "application/pdf"
        mock_arquivo.size = 1024
        mock_arquivo.file = io.BytesIO(b"conteudo do arquivo rudi")

        mock_item = ItemSistema(
            id="mocked_id",
            nome=mock_arquivo.filename,
            id_pasta_pai=-1,
            tipo_midia=mock_arquivo.content_type,
            tamanho=str(mock_arquivo.size),
            usuario=token.login.lower(),
            nome_blob="mocked_hash-1024.pdf",
            status="ARMAZENADO",
            st_arquivo=True,
            st_removido=False,
            data_criacao="2023-01-01 00:00:00",
        )

        with (
            patch(
                "src.service.upload_service.AzureBlob.upload_blob",
                new_callable=AsyncMock,
            ),
            patch(
                "src.service.upload_service.UploadMongo.verifica_existencia_by_hash",
                new_callable=AsyncMock,
                return_value=False,
            ),
            patch(
                "src.service.upload_service.UploadMongo.inserir_arquivo",
                new_callable=AsyncMock,
                return_value=mock_item,
            ),
            patch(
                "src.service.upload_service.calcula_hash",
                new_callable=AsyncMock,
                return_value="mocked_hash",
            ),
            patch(
                "src.infrastructure.cognitive_search.assistente_gestao_processos_cs.AssistenteGestaoProcessosCS.limpar_todo_indice",
                new_callable=AsyncMock,
            ) as mock_limpar_indice,
            patch(
                "src.infrastructure.cognitive_search.assistente_gestao_processos_cs.AssistenteGestaoProcessosCS.persiste_documentos_agente_agp",
                new_callable=AsyncMock,
            ) as mock_persiste_agente,
            patch(
                "src.service.upload_service.base_conhecimento_service.atualizar_data_atualizacao",
                new_callable=AsyncMock,
            ),
            patch(
                "src.service.upload_service.UploadMongo.alterar_status",
                new_callable=AsyncMock,
                return_value=mock_item,
            ),
            patch(
                "src.service.upload_service.UploadMongo.remover",
                new_callable=AsyncMock,
            ),
        ):
            await upload_service.upload_arquivo_agente_agp(
                AgpRudiEnum.AGP_RUDI, mock_arquivo, token, "chat-tcu-playground"
            )

            mock_limpar_indice.assert_called_once()
            mock_persiste_agente.assert_called_once()

    @pytest.mark.asyncio
    async def test_upload_arquivo_agente_agp_rudi_sem_login(self):
        token = MockObjects.mock_token.model_copy(update={"login": None})
        mock_arquivo = MagicMock(spec=UploadFile)
        mock_arquivo.filename = "documento_rudi.pdf"
        mock_arquivo.content_type = "application/pdf"

        with pytest.raises(ServiceException) as exc_info:
            await upload_service.upload_arquivo_agente_agp(
                AgpRudiEnum.AGP_RUDI, mock_arquivo, token, "chat-tcu-playground"
            )

        assert "Usuário não identificado" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_upload_arquivo_agente_agp_rudi_arquivo_ja_existe(self):
        token = MockObjects.mock_token
        mock_arquivo = MagicMock(spec=UploadFile)
        mock_arquivo.filename = "documento_rudi.pdf"
        mock_arquivo.content_type = "application/pdf"
        mock_arquivo.size = 1024
        mock_arquivo.file = io.BytesIO(b"conteudo do arquivo rudi")

        mock_item = ItemSistema(
            id="mocked_id",
            nome=mock_arquivo.filename,
            id_pasta_pai=-1,
            tipo_midia=mock_arquivo.content_type,
            tamanho=str(mock_arquivo.size),
            usuario=token.login.lower(),
            nome_blob="mocked_hash-1024.pdf",
            status="ARMAZENADO",
            st_arquivo=True,
            st_removido=False,
            data_criacao="2023-01-01 00:00:00",
        )

        with (
            patch(
                "src.service.upload_service.AzureBlob.upload_blob",
                new_callable=AsyncMock,
            ),
            patch(
                "src.service.upload_service.UploadMongo.verifica_existencia_by_hash",
                new_callable=AsyncMock,
                return_value=True,
            ),
            patch(
                "src.service.upload_service.UploadMongo.buscar_arquivo_by_hash",
                new_callable=AsyncMock,
                return_value=mock_item,
            ),
            patch(
                "src.service.upload_service.calcula_hash",
                new_callable=AsyncMock,
                return_value="mocked_hash",
            ),
            patch(
                "src.infrastructure.cognitive_search.assistente_gestao_processos_cs.AssistenteGestaoProcessosCS.limpar_todo_indice",
                new_callable=AsyncMock,
            ),
            patch(
                "src.infrastructure.cognitive_search.assistente_gestao_processos_cs.AssistenteGestaoProcessosCS.persiste_documentos_agente_agp",
                new_callable=AsyncMock,
            ),
            patch(
                "src.service.upload_service.base_conhecimento_service.atualizar_data_atualizacao",
                new_callable=AsyncMock,
            ),
            patch(
                "src.service.upload_service.UploadMongo.alterar_status",
                new_callable=AsyncMock,
            ),
            patch(
                "src.service.upload_service.UploadMongo.remover",
                new_callable=AsyncMock,
            ),
        ):
            with pytest.raises(BusinessException) as exc_info:
                await upload_service.upload_arquivo_agente_agp(
                    AgpRudiEnum.AGP_RUDI, mock_arquivo, token, "chat-tcu-playground"
                )

                assert (
                    "O arquivo já foi processado anteriormente, ou consta na base!"
                    in str(exc_info.value)
                )
                assert exc_info.value.code == status.HTTP_403_FORBIDDEN

    @pytest.mark.asyncio
    async def test_upload_arquivo_agente_agp_rudi_erro_ao_persistir(self):
        token = MockObjects.mock_token
        mock_arquivo = MagicMock(spec=UploadFile)
        mock_arquivo.filename = "documento_rudi.pdf"
        mock_arquivo.content_type = "application/pdf"
        mock_arquivo.size = 1024
        mock_arquivo.file = io.BytesIO(b"conteudo do arquivo rudi")

        mock_item = ItemSistema(
            id="mocked_id",
            nome=mock_arquivo.filename,
            id_pasta_pai=-1,
            tipo_midia=mock_arquivo.content_type,
            tamanho=str(mock_arquivo.size),
            usuario=token.login.lower(),
            nome_blob="mocked_hash-1024.pdf",
            status="ARMAZENADO",
            st_arquivo=True,
            st_removido=False,
            data_criacao="2023-01-01 00:00:00",
        )

        with (
            patch(
                "src.service.upload_service.AzureBlob.upload_blob",
                new_callable=AsyncMock,
            ),
            patch(
                "src.service.upload_service.UploadMongo.verifica_existencia_by_hash",
                new_callable=AsyncMock,
                return_value=False,
            ),
            patch(
                "src.service.upload_service.UploadMongo.inserir_arquivo",
                new_callable=AsyncMock,
                return_value=mock_item,
            ),
            patch(
                "src.service.upload_service.calcula_hash",
                new_callable=AsyncMock,
                return_value="mocked_hash",
            ),
            patch(
                "src.infrastructure.cognitive_search.assistente_gestao_processos_cs.AssistenteGestaoProcessosCS.limpar_todo_indice",
                new_callable=AsyncMock,
            ),
            patch(
                "src.infrastructure.cognitive_search.assistente_gestao_processos_cs.AssistenteGestaoProcessosCS.persiste_documentos_agente_agp",
                new_callable=AsyncMock,
                side_effect=Exception("Erro ao persistir"),
            ),
            patch(
                "src.service.upload_service.UploadMongo.remover",
                new_callable=AsyncMock,
            ) as mock_remover,
        ):
            with pytest.raises(Exception) as exc_info:
                await upload_service.upload_arquivo_agente_agp(
                    AgpRudiEnum.AGP_RUDI, mock_arquivo, token, "chat-tcu-playground"
                )

            assert "Erro ao persistir" in str(exc_info.value)
            mock_remover.assert_called_once_with(
                object_id=mock_item.id, usr=token.login.lower()
            )

    @pytest.mark.asyncio
    async def test_suporta_transcricao(self):
        assert upload_service.suporta_transcricao("mp3") is True
        assert upload_service.suporta_transcricao("mp4") is True
        assert upload_service.suporta_transcricao("pdf") is False
        assert upload_service.suporta_transcricao("txt") is False

    @pytest.mark.asyncio
    async def test_download_item_id_invalido(self):
        item_id_invalido = "123abc"

        with pytest.raises(ServiceException) as exc_info:
            await upload_service.download_item(
                item_id_invalido, "usuario_teste", transcricao=False, ata=False
            )

        assert "ID do item inválido" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_download_item_raiz(self, _listar_filhos, _download_pasta_zipada):
        _listar_filhos.return_value = [MockObjects.mock_item_sistema]
        _download_pasta_zipada.return_value = MockObjects.mock_stream

        resposta = await upload_service.download_item(
            "-1", "usuario_teste", transcricao=False, ata=False
        )

        assert _listar_filhos.called is True
        assert _download_pasta_zipada.called is True

    @pytest.mark.asyncio
    async def test_download_item_busca_por_id_retorna_none(
        self, _busca_por_id, _listar_filhos
    ):
        _busca_por_id.return_value = None
        _listar_filhos.return_value = []
        item_id_valido = "1234567890abcdef12345678"

        with pytest.raises(ServiceException) as exc_info:
            await upload_service.download_item(
                item_id_valido, "usuario_teste", transcricao=False, ata=False
            )

        assert "Erro ao buscar item para download" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_download_item_erro_ao_buscar(self, _busca_por_id):
        _busca_por_id.side_effect = Exception("Erro de banco de dados")
        item_id_valido = "1234567890abcdef12345678"

        with pytest.raises(ServiceException) as exc_info:
            await upload_service.download_item(
                item_id_valido, "usuario_teste", transcricao=False, ata=False
            )

        assert "Erro ao buscar item para download" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_download_arquivo_com_ata_sem_chatid(self):
        mock_arquivo = ItemSistema(
            nome="Nome Teste",
            nome_blob="teste.mp3",
            tipo_midia="audio/mpeg",
            usuario="Usuario Teste",
            st_removido=False,
            id_pasta_pai=1,
            data_criacao=None,
            arquivos=[],
        )

        with pytest.raises(HTTPException) as exc_info:
            await upload_service.download_arquivo(
                mock_arquivo, transcricao=False, ata=True, chatid=None
            )

        assert exc_info.value.status_code == 400
        assert "Chat ID não informado" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_download_arquivo_com_transcricao(self, _download_blob):
        mock_arquivo = ItemSistema(
            nome="Nome Teste",
            nome_blob="teste.mp3",
            tipo_midia="audio/mpeg",
            usuario="Usuario Teste",
            st_removido=False,
            id_pasta_pai=1,
            data_criacao=None,
            arquivos=[],
        )

        _download_blob.return_value = b"conteudo da transcricao"

        resposta = await upload_service.download_arquivo(
            mock_arquivo, transcricao=True, ata=False
        )

        assert resposta.status_code == 200
        assert _download_blob.called is True

    @pytest.mark.asyncio
    async def test_download_arquivo_com_transcricao_e_ata(self, _download_blob):
        mock_arquivo = ItemSistema(
            nome="Nome Teste",
            nome_blob="teste.mp4",
            tipo_midia="video/mp4",
            usuario="Usuario Teste",
            st_removido=False,
            id_pasta_pai=1,
            data_criacao=None,
            arquivos=[],
        )

        _download_blob.return_value = b"conteudo"

        resposta = await upload_service.download_arquivo(
            mock_arquivo, transcricao=True, ata=True, chatid="chat123"
        )

        assert resposta.status_code == 200

    @pytest.mark.asyncio
    async def test_download_arquivo_conexao_error(self, _download_blob):
        mock_arquivo = ItemSistema(
            nome="Nome Teste",
            nome_blob="teste.pdf",
            tipo_midia="application/pdf",
            usuario="Usuario Teste",
            st_removido=False,
            id_pasta_pai=1,
            data_criacao=None,
            arquivos=[],
        )

        _download_blob.side_effect = ConnectionError("Falha na conexão")

        with pytest.raises(HTTPException) as exc_info:
            await upload_service.download_arquivo(mock_arquivo)

        assert exc_info.value.status_code == 503
        assert "temporariamente indisponível" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_download_arquivo_file_not_found(self, _download_blob):
        mock_arquivo = ItemSistema(
            nome="Nome Teste",
            nome_blob="teste.pdf",
            tipo_midia="application/pdf",
            usuario="Usuario Teste",
            st_removido=False,
            id_pasta_pai=1,
            data_criacao=None,
            arquivos=[],
        )

        _download_blob.side_effect = FileNotFoundError("Arquivo não encontrado")

        with pytest.raises(HTTPException) as exc_info:
            await upload_service.download_arquivo(mock_arquivo)

        assert exc_info.value.status_code == 404

    @pytest.mark.asyncio
    async def test_download_pasta_zipada_com_erros(self, _download_blob):
        _download_blob.return_value = b"conteudo"
        mock_pasta = MockObjects.mock_item_sistema
        mock_item = MockObjects.mock_item_sistema
        mock_pasta.arquivos = [mock_item]

        resposta = await upload_service.download_pasta_zipada(mock_pasta)

        assert resposta.status_code == 200
        assert "application/zip" in resposta.media_type

    @pytest.mark.asyncio
    async def test_generate_zip_stream_com_erro_no_download(self):
        mock_azb = AsyncMock(AzureBlob)
        mock_azb.download_blob.side_effect = FileNotFoundError("Arquivo não encontrado")

        mock_arquivo = ItemSistema(
            nome="arquivo_teste.pdf",
            nome_blob="blob_teste.pdf",
            tipo_midia="application/pdf",
            usuario="usuario",
            st_removido=False,
            id_pasta_pai=1,
            data_criacao=None,
            arquivos=[],
        )

        erros = []
        zip_stream = await upload_service.generate_zip_stream(
            [mock_arquivo], mock_azb, erros
        )

        assert len(erros) == 1
        assert "não encontrado no repositório" in erros[0]
        assert isinstance(zip_stream, io.BytesIO)

    @pytest.mark.asyncio
    async def test_generate_zip_stream_com_erro_generico(self):
        mock_azb = AsyncMock(AzureBlob)
        mock_azb.download_blob.side_effect = Exception("Erro genérico")

        mock_arquivo = ItemSistema(
            nome="arquivo_teste.pdf",
            nome_blob="blob_teste.pdf",
            tipo_midia="application/pdf",
            usuario="usuario",
            st_removido=False,
            id_pasta_pai=1,
            data_criacao=None,
            arquivos=[],
        )

        erros = []
        zip_stream = await upload_service.generate_zip_stream(
            [mock_arquivo], mock_azb, erros
        )

        assert len(erros) == 1
        assert "Erro ao baixar arquivo" in erros[0]

    @pytest.mark.asyncio
    async def test_copiar_itens_com_erro_parcial(self, _copiar_item, _busca_por_id):
        mock_item_sucesso = ItemSistema(
            id="1",
            nome="arquivo1.pdf",
            usuario="usuario",
            st_removido=False,
            id_pasta_pai=1,
            data_criacao="2023-01-01 00:00:00",
            st_arquivo=True,
            tamanho="1024",
            tipo_midia="application/pdf",
            nome_blob="blob1.pdf",
            status="pronto",
            arquivos=[],
        )

        mock_item_erro = ItemSistema(
            id="2",
            nome="arquivo2.pdf",
            usuario="usuario",
            st_removido=False,
            id_pasta_pai=1,
            data_criacao="2023-01-01 00:00:00",
            st_arquivo=True,
            tamanho="1024",
            tipo_midia="application/pdf",
            nome_blob="blob2.pdf",
            status="pronto",
            arquivos=[],
        )

        _copiar_item.side_effect = [
            mock_item_sucesso,
            Exception("Erro ao copiar"),
        ]
        _busca_por_id.return_value = mock_item_erro

        resposta = await upload_service.copiar_itens("destino", ["1", "2"], "usuario")

        assert resposta.status_code == status.HTTP_201_CREATED
        assert "Alguns itens copiados com sucesso" in resposta.body.decode("utf-8")

    @pytest.mark.asyncio
    async def test_mover_itens_com_erro_parcial(self, _mover_item, _busca_por_id):
        mock_item_sucesso = ItemSistema(
            id="1",
            nome="arquivo1.pdf",
            usuario="usuario",
            st_removido=False,
            id_pasta_pai=1,
            data_criacao="2023-01-01 00:00:00",
            st_arquivo=True,
            tamanho="1024",
            tipo_midia="application/pdf",
            nome_blob="blob1.pdf",
            status="pronto",
            arquivos=[],
        )

        mock_item_erro = ItemSistema(
            id="2",
            nome="arquivo2.pdf",
            usuario="usuario",
            st_removido=False,
            id_pasta_pai=1,
            data_criacao="2023-01-01 00:00:00",
            st_arquivo=True,
            tamanho="1024",
            tipo_midia="application/pdf",
            nome_blob="blob2.pdf",
            status="pronto",
            arquivos=[],
        )

        _mover_item.side_effect = [
            mock_item_sucesso,
            Exception("Erro ao mover"),
        ]
        _busca_por_id.return_value = mock_item_erro

        resposta = await upload_service.mover_itens("destino", ["1", "2"], "usuario")

        assert resposta.status_code == status.HTTP_200_OK
        assert "Alguns itens movidos com sucesso" in resposta.body.decode("utf-8")

    @pytest.mark.asyncio
    async def test_processa_link_comum_sem_usuario(self):
        token = MockObjects.mock_token.model_copy(update={"login": None})

        with pytest.raises(ServiceException) as exc_info:
            await upload_service.processa_link_comum("123", "http://example.com", token)

        assert "Usuário não identificado" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_processa_link_comum_sucesso(self):
        token = MockObjects.mock_token
        id_pasta_pai = "123"
        link = "http://example.com"

        with (
            patch(
                "src.util.upload_util.ler_html",
                new_callable=AsyncMock,
                return_value=["conteudo html"],
            ),
            patch(
                "src.util.upload_util.converter_list_text_para_docx",
                return_value=(io.BytesIO(b"docx content"), "arquivo.docx"),
            ),
            patch(
                "src.service.upload_service.processa_upload_url",
                new_callable=AsyncMock,
                return_value=MockObjects.mock_item_sistema,
            ) as mock_upload,
        ):
            resultado = await upload_service.processa_link_comum(
                id_pasta_pai, link, token
            )

            assert resultado == MockObjects.mock_item_sistema
            mock_upload.assert_called_once()

    @pytest.mark.asyncio
    async def test_exclui_item_com_pasta_e_filhos(self, _busca_por_id, mocker):
        mock_item_pasta = MockObjects.mock_item_sistema
        mock_item_pasta.st_arquivo = False

        _busca_por_id.return_value = mock_item_pasta

        mock_remover_filhos = mocker.AsyncMock()
        mocker.patch.object(
            upload_service.UploadMongo, "remover_filhos", mock_remover_filhos
        )

        mock_remover = mocker.AsyncMock()
        mocker.patch.object(upload_service.UploadMongo, "remover", mock_remover)

        await upload_service.exclui_item("item123", "usuario_teste")

        mock_remover_filhos.assert_called_once_with("item123", "usuario_teste")
        mock_remover.assert_called_once_with("item123", "usuario_teste")

    @pytest.mark.asyncio
    async def test_get_link_info_com_filesize_approx_apenas(self):
        mock_info = {
            "title": "Video Teste",
            "id": "video123",
            "is_live": False,
            "was_live": True,
            "filesize_approx": 5000000,
        }

        with patch("yt_dlp.YoutubeDL") as mock_youtube_dl:
            mock_instance = mock_youtube_dl.return_value.__enter__.return_value
            mock_instance.extract_info.return_value = mock_info

            titulo, tamanho, video_id = upload_service.get_link_info(
                "http://youtube.com/test"
            )

            assert titulo == "Video Teste"
            assert tamanho == 5000000
            assert video_id == "video123"

    @pytest.mark.asyncio
    async def test_validar_extensao_suportada_sem_erro(self):
        upload_service.validar_extensao_suportada(False, False, "pdf")

    @pytest.mark.asyncio
    async def test_processar_transcricao_ou_ata_apenas_ata(self):
        nome_arquivo, tipo_midia = upload_service.processar_transcricao_ou_ata(
            "teste.mp3", False, True, "chat123"
        )

        assert nome_arquivo == "teste-ata-reuniao-chat-chat123.docx"
        assert "wordprocessingml" in tipo_midia

    @pytest.mark.asyncio
    async def test_criar_resposta_stream_com_bytes(self):
        data = b"conteudo do arquivo"
        tipo_midia = "application/pdf"
        nome_arquivo = "teste arquivo.pdf"

        resposta = upload_service.criar_resposta_stream(data, tipo_midia, nome_arquivo)

        assert resposta.status_code == 200
        assert "teste_arquivo.pdf" in resposta.headers["Content-Disposition"]

    @pytest.mark.asyncio
    async def test_baixar_arquivo_blob_retorna_none(self):
        mock_azb = AsyncMock(AzureBlob)
        mock_azb.download_blob.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            await upload_service.baixar_arquivo_blob(
                mock_azb, "arquivo_inexistente.pdf"
            )

        assert exc_info.value.status_code == 404

    @pytest.mark.asyncio
    async def test_verifica_extensao_arquivo_sem_filename(self):
        mock_arquivo = MagicMock(spec=UploadFile)
        mock_arquivo.filename = None

        with pytest.raises(ServiceException) as exc_info:
            upload_service._verifica_extensao_arquivo(mock_arquivo)

        assert "Tipo de arquivo não permitido" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_upload_arquivo_agente_agp_rudi_item_sistema_none(self):
        token = MockObjects.mock_token
        mock_arquivo = MagicMock(spec=UploadFile)
        mock_arquivo.filename = "documento_rudi.pdf"
        mock_arquivo.content_type = "application/pdf"
        mock_arquivo.size = 1024
        mock_arquivo.file = io.BytesIO(b"conteudo do arquivo rudi")

        with (
            patch(
                "src.service.upload_service.AzureBlob.upload_blob",
                new_callable=AsyncMock,
            ),
            patch(
                "src.service.upload_service.UploadMongo.verifica_existencia_by_hash",
                new_callable=AsyncMock,
                return_value=False,
            ),
            patch(
                "src.service.upload_service.UploadMongo.inserir_arquivo",
                new_callable=AsyncMock,
                return_value=None,
            ),
            patch(
                "src.service.upload_service.calcula_hash",
                new_callable=AsyncMock,
                return_value="mocked_hash",
            ),
        ):
            with pytest.raises(ServiceException) as exc_info:
                await upload_service.upload_arquivo_agente_agp(
                    AgpRudiEnum.AGP_RUDI, mock_arquivo, token, "chat-tcu-playground"
                )

            assert "Não foi possível registrar o arquivo do agente" in str(
                exc_info.value
            )

    @pytest.mark.asyncio
    async def test_download_pasta_zipada_com_erros_no_zip(self):
        mock_pasta = MockObjects.mock_item_sistema
        mock_item = ItemSistema(
            id="1",
            nome="arquivo1.pdf",
            usuario="usuario",
            st_removido=False,
            id_pasta_pai=1,
            data_criacao="2023-01-01 00:00:00",
            st_arquivo=True,
            tamanho="1024",
            tipo_midia="application/pdf",
            nome_blob="blob1.pdf",
            status="pronto",
            arquivos=[],
        )
        mock_pasta.arquivos = [mock_item]

        with patch("src.service.upload_service.AzureBlob") as mock_azure:
            mock_azure.return_value.download_blob = AsyncMock(
                side_effect=FileNotFoundError("Arquivo não encontrado")
            )

            resposta = await upload_service.download_pasta_zipada(mock_pasta)

            assert resposta.status_code == 200
            assert "application/zip" in resposta.media_type

    @pytest.mark.asyncio
    async def test_download_pasta_zipada_zip_com_erro_txt(self):
        mock_pasta = ItemSistema(
            id="pasta_id",
            nome="pasta_teste",
            usuario="usuario",
            st_removido=False,
            id_pasta_pai=-1,
            data_criacao="2023-01-01 00:00:00",
            st_arquivo=False,
            tamanho=None,
            tipo_midia=None,
            nome_blob=None,
            status=None,
            arquivos=[],
        )

        mock_item = ItemSistema(
            id="1",
            nome="arquivo1.pdf",
            usuario="usuario",
            st_removido=False,
            id_pasta_pai=1,
            data_criacao="2023-01-01 00:00:00",
            st_arquivo=True,
            tamanho="1024",
            tipo_midia="application/pdf",
            nome_blob="blob1.pdf",
            status="pronto",
            arquivos=[],
        )
        mock_pasta.arquivos = [mock_item]

        with patch("src.service.upload_service.AzureBlob") as mock_azure:
            mock_azure.return_value.download_blob = AsyncMock(
                side_effect=Exception("Erro genérico no download")
            )

            resposta = await upload_service.download_pasta_zipada(mock_pasta)

            assert resposta.status_code == 200

    @pytest.mark.asyncio
    async def test_processa_com_gabi_com_link(self):
        token = MockObjects.mock_token
        mock_item = ItemSistema(
            id="item_id",
            nome="video.mp4",
            usuario="usuario",
            st_removido=False,
            id_pasta_pai=-1,
            data_criacao="2023-01-01 00:00:00",
            st_arquivo=True,
            tamanho="1024",
            tipo_midia="video/mp4",
            nome_blob="blob.mp4",
            status="ARMAZENADO",
            arquivos=[],
        )

        retorno_esperado = GabiResponse(
            summary="teste", transcript="teste", itens_filenames=["teste"]
        )

        with aioresponses() as mocked:
            url = f"{upload_service.configs.GABI_URL}/api"
            mocked.post(url, payload=retorno_esperado.model_dump(), status=200)

            resultado = await upload_service.processa_com_gabi(
                token,
                mock_item,
                language="pt",
                tipo_conteudo="geral",
                link="http://youtube.com/test",
            )

            assert resultado.summary == "teste"

    @pytest.mark.asyncio
    async def test_download_item_item_none(self, _busca_por_id, _listar_filhos, mocker):
        _busca_por_id.return_value = MagicMock()
        _busca_por_id.return_value.id = "test_id"
        _busca_por_id.return_value.st_arquivo = False
        _busca_por_id.return_value.arquivos = []
        _listar_filhos.return_value = []

        mock_download = mocker.AsyncMock(return_value=None)
        mocker.patch("src.service.upload_service.download_pasta_zipada", mock_download)

        item_id_valido = "1234567890abcdef12345678"
        resposta = await upload_service.download_item(
            item_id_valido, "usuario_teste", transcricao=False, ata=False
        )

        assert resposta is None


from tempfile import SpooledTemporaryFile
from types import SimpleNamespace

import pytest
from fastapi import UploadFile

from src.domain.enum.agente_rudi_enum import AgpRudiEnum
from src.exceptions import BusinessException
from src.service.upload_service import upload_arquivo_agente_agp


def criar_arquivo_upload(nome="arquivo.txt", conteudo=b"conteudo", tipo="text/plain"):
    arquivo_temporario = SpooledTemporaryFile()
    arquivo_temporario.write(conteudo)
    arquivo_temporario.seek(0)
    arquivo_upload = UploadFile(
        filename=nome, file=arquivo_temporario, content_type=tipo
    )
    arquivo_upload.size = len(conteudo)
    return arquivo_upload


@pytest.mark.asyncio
async def processa_agente_rudi_com_sucesso(mocker):
    arquivo = criar_arquivo_upload(nome="informativo.pdf", tipo="application/pdf")
    token = SimpleNamespace(login="usuario", siga_roles=[], raw_token="token")
    mocker.patch(
        "src.service.upload_service._verifica_extensao_arquivo", return_value="pdf"
    )
    mocker.patch("src.service.upload_service._verifica_permissoes_arquivo")
    mocker.patch("src.service.upload_service._verifica_login_usuario")
    mocker.patch(
        "src.service.upload_service.calcula_hash",
        new=mocker.AsyncMock(return_value="hash"),
    )
    mocker.patch(
        "src.util.pdf_extrator_pagina.prompts.prompts_templates_extracao.PROMPT_AGENTE_AGP_RUDI",
        "roteiro",
    )
    blob_falso = SimpleNamespace(upload_blob=mocker.AsyncMock())
    mocker.patch("src.service.upload_service.AzureBlob", return_value=blob_falso)
    cogs = SimpleNamespace(
        limpar_todo_indice=mocker.AsyncMock(),
        persiste_documentos_agente_agp=mocker.AsyncMock(),
    )
    mocker.patch("src.service.upload_service._get_aisearch_cliente", return_value=cogs)
    mocker.patch(
        "src.service.upload_service.UploadMongo.verifica_existencia_by_hash",
        new=mocker.AsyncMock(return_value=False),
    )
    item_criado = SimpleNamespace(id="123")
    mocker.patch(
        "src.service.upload_service.UploadMongo.inserir_arquivo",
        new=mocker.AsyncMock(return_value=item_criado),
    )
    mocker.patch(
        "src.service.upload_service.UploadMongo.buscar_arquivo_by_hash",
        new=mocker.AsyncMock(),
    )
    mocker.patch(
        "src.service.upload_service.UploadMongo.alterar_status",
        new=mocker.AsyncMock(return_value=item_criado),
    )
    remover_mock = mocker.patch(
        "src.service.upload_service.UploadMongo.remover",
        new=mocker.AsyncMock(),
    )
    mocker.patch(
        "src.service.upload_service.base_conhecimento_service.atualizar_data_atualizacao",
        new=mocker.AsyncMock(),
    )

    await upload_arquivo_agente_agp(AgpRudiEnum.AGP_RUDI, arquivo, token, "cliente")

    cogs.limpar_todo_indice.assert_awaited_once()
    cogs.persiste_documentos_agente_agp.assert_awaited_once()
    remover_mock.assert_awaited_once_with(object_id="123", usr="usuario")


@pytest.mark.asyncio
async def rejeita_agente_invalido(mocker):
    arquivo = criar_arquivo_upload()
    token = SimpleNamespace(login="usuario", siga_roles=[], raw_token="token")
    mocker.patch(
        "src.service.upload_service._verifica_extensao_arquivo", return_value="txt"
    )
    mocker.patch("src.service.upload_service._verifica_permissoes_arquivo")
    mocker.patch("src.service.upload_service._verifica_login_usuario")
    mocker.patch("src.service.upload_service.AzureBlob")
    mocker.patch(
        "src.service.upload_service.calcula_hash",
        new=mocker.AsyncMock(return_value="hash"),
    )

    with pytest.raises(BusinessException):
        await upload_arquivo_agente_agp("invalido", arquivo, token, "cliente")


@pytest.mark.asyncio
async def reutiliza_registro_existente_quando_hash_duplicado(mocker):
    arquivo = criar_arquivo_upload()
    token = SimpleNamespace(login="usuario", siga_roles=[], raw_token="token")
    mocker.patch(
        "src.service.upload_service._verifica_extensao_arquivo", return_value="txt"
    )
    mocker.patch("src.service.upload_service._verifica_permissoes_arquivo")
    mocker.patch("src.service.upload_service._verifica_login_usuario")
    mocker.patch(
        "src.service.upload_service.calcula_hash",
        new=mocker.AsyncMock(return_value="hash"),
    )
    mocker.patch(
        "src.util.pdf_extrator_pagina.prompts.prompts_templates_extracao.PROMPT_AGENTE_AGP_RUDI",
        "roteiro",
    )
    blob_falso = SimpleNamespace(upload_blob=mocker.AsyncMock())
    mocker.patch("src.service.upload_service.AzureBlob", return_value=blob_falso)
    cogs = SimpleNamespace(
        limpar_todo_indice=mocker.AsyncMock(),
        persiste_documentos_agente_agp=mocker.AsyncMock(),
    )
    mocker.patch("src.service.upload_service._get_aisearch_cliente", return_value=cogs)
    mocker.patch(
        "src.service.upload_service.UploadMongo.verifica_existencia_by_hash",
        new=mocker.AsyncMock(return_value=True),
    )
    item_existente = SimpleNamespace(id="existente")
    mocker.patch(
        "src.service.upload_service.UploadMongo.buscar_arquivo_by_hash",
        new=mocker.AsyncMock(return_value=item_existente),
    )
    inserir_mock = mocker.patch(
        "src.service.upload_service.UploadMongo.inserir_arquivo",
        new=mocker.AsyncMock(),
    )
    mocker.patch(
        "src.service.upload_service.UploadMongo.alterar_status",
        new=mocker.AsyncMock(return_value=item_existente),
    )
    remover_mock = mocker.patch(
        "src.service.upload_service.UploadMongo.remover",
        new=mocker.AsyncMock(),
    )
    mocker.patch(
        "src.service.upload_service.base_conhecimento_service.atualizar_data_atualizacao",
        new=mocker.AsyncMock(),
    )

    await upload_arquivo_agente_agp(AgpRudiEnum.AGP_CONECTA, arquivo, token, "cliente")

    inserir_mock.assert_not_called()
    remover_mock.assert_awaited_once_with(object_id="existente", usr="usuario")


@pytest.mark.asyncio
async def remove_registro_quando_falha_persistencia(mocker):
    arquivo = criar_arquivo_upload()
    token = SimpleNamespace(login="usuario", siga_roles=[], raw_token="token")
    mocker.patch(
        "src.service.upload_service._verifica_extensao_arquivo", return_value="txt"
    )
    mocker.patch("src.service.upload_service._verifica_permissoes_arquivo")
    mocker.patch("src.service.upload_service._verifica_login_usuario")
    mocker.patch(
        "src.service.upload_service.calcula_hash",
        new=mocker.AsyncMock(return_value="hash"),
    )
    mocker.patch(
        "src.util.pdf_extrator_pagina.prompts.prompts_templates_extracao.PROMPT_AGENTE_AGP_RUDI",
        "roteiro",
    )
    blob_falso = SimpleNamespace(upload_blob=mocker.AsyncMock())
    mocker.patch("src.service.upload_service.AzureBlob", return_value=blob_falso)
    cogs = SimpleNamespace(
        limpar_todo_indice=mocker.AsyncMock(),
        persiste_documentos_agente_agp=mocker.AsyncMock(
            side_effect=RuntimeError("falha")
        ),
    )
    mocker.patch("src.service.upload_service._get_aisearch_cliente", return_value=cogs)
    mocker.patch(
        "src.service.upload_service.UploadMongo.verifica_existencia_by_hash",
        new=mocker.AsyncMock(return_value=False),
    )
    item_criado = SimpleNamespace(id="123")
    mocker.patch(
        "src.service.upload_service.UploadMongo.inserir_arquivo",
        new=mocker.AsyncMock(return_value=item_criado),
    )
    mocker.patch(
        "src.service.upload_service.UploadMongo.buscar_arquivo_by_hash",
        new=mocker.AsyncMock(),
    )
    mocker.patch(
        "src.service.upload_service.UploadMongo.alterar_status",
        new=mocker.AsyncMock(),
    )
    remover_mock = mocker.patch(
        "src.service.upload_service.UploadMongo.remover",
        new=mocker.AsyncMock(),
    )
    mocker.patch(
        "src.service.upload_service.base_conhecimento_service.atualizar_data_atualizacao",
        new=mocker.AsyncMock(),
    )

    with pytest.raises(RuntimeError):
        await upload_arquivo_agente_agp(AgpRudiEnum.AGP_RUDI, arquivo, token, "cliente")

    remover_mock.assert_awaited_once_with(object_id="123", usr="usuario")
