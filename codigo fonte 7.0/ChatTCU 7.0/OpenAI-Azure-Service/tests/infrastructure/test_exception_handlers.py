"""
Testes unitários para o módulo exception_handlers.py.

Verifica se os handlers globais de exceção retornam os status codes
e mensagens corretas para cada tipo de exceção registrada na aplicação.
"""

import asyncio
from concurrent.futures import CancelledError

import pytest
from fastapi import FastAPI, status
from fastapi.testclient import TestClient

from src.exceptions import (
    BusinessException,
    ElasticException,
    MongoException,
    QuotaException,
    ServiceException,
    TaskCanceladaPorUsuarioException,
)
from src.exceptions.clima_exception import ClimaException
from src.exceptions.tic_exception import TicException
from src.infrastructure.exception_handlers import registrar_exception_handlers


@pytest.fixture(scope="module")
def app() -> FastAPI:
    """Cria uma instância FastAPI com os handlers registrados e rotas de teste."""
    _app = FastAPI()
    registrar_exception_handlers(_app)

    @_app.get("/raise/timeout")
    async def raise_timeout():
        raise asyncio.TimeoutError()

    @_app.get("/raise/value-error")
    async def raise_value_error():
        raise ValueError("valor inválido")

    @_app.get("/raise/cancelled")
    async def raise_cancelled():
        raise CancelledError("cancelado")

    @_app.get("/raise/task-cancelada")
    async def raise_task_cancelada():
        raise TaskCanceladaPorUsuarioException("usuário cancelou")

    @_app.get("/raise/business")
    async def raise_business():
        raise BusinessException("regra de negócio violada", code=422)

    @_app.get("/raise/quota")
    async def raise_quota():
        raise QuotaException("quota excedida")

    @_app.get("/raise/service")
    async def raise_service():
        raise ServiceException("serviço externo falhou")

    @_app.get("/raise/mongo")
    async def raise_mongo():
        raise MongoException("conexão mongo falhou")

    @_app.get("/raise/elastic")
    async def raise_elastic():
        raise ElasticException("elasticsearch falhou")

    @_app.get("/raise/clima")
    async def raise_clima():
        raise ClimaException("clima falhou")

    @_app.get("/raise/tic")
    async def raise_tic():
        raise TicException("tic falhou")

    @_app.get("/raise/generic")
    async def raise_generic():
        raise RuntimeError("erro inesperado")

    return _app


@pytest.fixture(scope="module")
def client(app: FastAPI) -> TestClient:
    return TestClient(app, raise_server_exceptions=False)


class TestJsonError:
    """Testa o formato padrão da resposta de erro."""

    def test_resposta_contem_status_e_mensagem(self, client: TestClient):
        response = client.get("/raise/value-error")
        body = response.json()
        assert "status" in body
        assert "mensagem" in body

    def test_status_no_body_coincide_com_http_status(self, client: TestClient):
        response = client.get("/raise/value-error")
        body = response.json()
        assert body["status"] == response.status_code


class TestTimeoutHandler:
    def test_retorna_408(self, client: TestClient):
        response = client.get("/raise/timeout")
        assert response.status_code == status.HTTP_408_REQUEST_TIMEOUT

    def test_mensagem_indica_problema_de_conexao(self, client: TestClient):
        response = client.get("/raise/timeout")
        assert "problema de conexão" in response.json()["mensagem"]


class TestValueErrorHandler:
    def test_retorna_400(self, client: TestClient):
        response = client.get("/raise/value-error")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_mensagem_contem_descricao_do_erro(self, client: TestClient):
        response = client.get("/raise/value-error")
        assert "valor inválido" in response.json()["mensagem"]


class TestCancelledHandler:
    def test_retorna_408(self, client: TestClient):
        response = client.get("/raise/cancelled")
        assert response.status_code == status.HTTP_408_REQUEST_TIMEOUT

    def test_mensagem_indica_cancelamento(self, client: TestClient):
        response = client.get("/raise/cancelled")
        assert "cancelamento" in response.json()["mensagem"].lower()


class TestTaskCanceladaHandler:
    def test_retorna_412(self, client: TestClient):
        response = client.get("/raise/task-cancelada")
        assert response.status_code == status.HTTP_412_PRECONDITION_FAILED

    def test_mensagem_indica_cancelamento_pelo_usuario(self, client: TestClient):
        response = client.get("/raise/task-cancelada")
        assert "cancelada" in response.json()["mensagem"].lower()


class TestBusinessHandler:
    def test_retorna_codigo_definido_na_excecao(self, client: TestClient):
        response = client.get("/raise/business")
        assert response.status_code == 422

    def test_mensagem_contem_detalhes_do_erro(self, client: TestClient):
        response = client.get("/raise/business")
        assert "Erro" in response.json()["mensagem"]


class TestBusinessHandlerCodigoDefault:
    """Testa BusinessException com code padrão (400)."""

    def test_retorna_400_quando_code_nao_fornecido(self, client: TestClient):
        app = FastAPI()
        registrar_exception_handlers(app)

        @app.get("/raise/business-default")
        async def raise_business_default():
            raise BusinessException("erro padrão")

        with TestClient(app, raise_server_exceptions=False) as c:
            response = c.get("/raise/business-default")
        assert response.status_code == status.HTTP_400_BAD_REQUEST


class TestQuotaHandler:
    def test_retorna_429(self, client: TestClient):
        response = client.get("/raise/quota")
        assert response.status_code == status.HTTP_429_TOO_MANY_REQUESTS

    def test_mensagem_indica_quota(self, client: TestClient):
        response = client.get("/raise/quota")
        assert "quota" in response.json()["mensagem"].lower()


class TestServiceHandler:
    def test_retorna_502(self, client: TestClient):
        response = client.get("/raise/service")
        assert response.status_code == status.HTTP_502_BAD_GATEWAY

    def test_mensagem_indica_servico_externo(self, client: TestClient):
        response = client.get("/raise/service")
        assert "externo" in response.json()["mensagem"].lower()


class TestMongoHandler:
    def test_retorna_503(self, client: TestClient):
        response = client.get("/raise/mongo")
        assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE

    def test_mensagem_indica_banco_de_dados(self, client: TestClient):
        response = client.get("/raise/mongo")
        assert "banco de dados" in response.json()["mensagem"].lower()


class TestElasticHandler:
    def test_retorna_503(self, client: TestClient):
        response = client.get("/raise/elastic")
        assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE

    def test_mensagem_indica_servico_de_busca(self, client: TestClient):
        response = client.get("/raise/elastic")
        assert "busca" in response.json()["mensagem"].lower()


class TestClimaHandler:
    def test_retorna_500(self, client: TestClient):
        response = client.get("/raise/clima")
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR

    def test_mensagem_indica_agente_clima(self, client: TestClient):
        response = client.get("/raise/clima")
        assert "clima" in response.json()["mensagem"].lower()


class TestTicHandler:
    def test_retorna_500(self, client: TestClient):
        response = client.get("/raise/tic")
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR

    def test_mensagem_indica_agente_tic(self, client: TestClient):
        response = client.get("/raise/tic")
        assert "tic" in response.json()["mensagem"].lower()


class TestGenericHandler:
    def test_retorna_500_para_excecao_nao_tratada(self, client: TestClient):
        response = client.get("/raise/generic")
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR

    def test_mensagem_indica_erro_interno(self, client: TestClient):
        response = client.get("/raise/generic")
        assert "interno" in response.json()["mensagem"].lower()
