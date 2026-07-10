from unittest.mock import AsyncMock

import pytest
from aioresponses import aioresponses

from src.domain.schemas import DestinatarioOut
from src.infrastructure.security_tokens import DecodedToken
from src.service import unidades_service
from src.service.unidades_service import get_dados_unidades_ate


class TestUnidadesService:
    @pytest.mark.asyncio
    async def test_busca_arvore_unidades(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(unidades_service, "autenticar_servico", mock)
        resposta_esperada = [
            {
                "id": 123,
                "sigla": "teste",
                "denominacao": "teste",
                "situacaoUnidade": {"id": 1, "descricao": "teste"},
            }
        ]
        with aioresponses() as mocked:
            url = "http://propriedade-teste/api/v1/unidades/arvore"
            mocked.get(url, payload=resposta_esperada, status=200)
            token = DecodedToken(
                login="test_user",
                siga_culs="value1",
                siga_nuls="value2",
                siga_clot="value3",
                siga_slot="value4",
                siga_lot="value5",
                siga_luls="value6",
            )
            retorno = await unidades_service.busca_arvore_unidades(token)
        assert retorno[0] == resposta_esperada[0]

    @pytest.mark.asyncio
    async def test_get_cod_unidades_ate(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(unidades_service, "autenticar_servico", mock)
        resposta_esperada = [
            {
                "id": 123,
                "sigla": "teste",
                "denominacao": "teste",
                "situacaoUnidade": {"id": 1, "descricao": "teste"},
                "subunidades": [],
            }
        ]
        with aioresponses() as mocked:
            url = "http://propriedade-teste/api/v1/unidades/arvore"
            mocked.get(url, payload=resposta_esperada, status=200)
            token = DecodedToken(
                login="test_user",
                siga_culs="value1",
                siga_nuls="value2",
                siga_clot="value3",
                siga_slot="value4",
                siga_lot="value5",
                siga_luls="value6",
            )
            retorno = await unidades_service.get_cod_unidades_ate(token, "123")
        assert retorno[0] == "123"

    @pytest.mark.asyncio
    async def test_get_dados_unidades_ate(self, mocker):
        # Mock do token decodificado
        mock_token = mocker.Mock()

        # Mock da função busca_arvore_unidades
        mock_busca_arvore_unidades = mocker.patch(
            "src.service.unidades_service.busca_arvore_unidades", new_callable=AsyncMock
        )
        mock_busca_arvore_unidades.return_value = [
            {"id": 1, "sigla": "Teste", "denominacao": "Unidade Teste"}
        ]

        # Mock da classe Unidade e do método obter_dados_ascendentes
        mock_unidade = mocker.Mock()
        mock_unidade.obter_dados_ascendentes = AsyncMock(
            return_value=[DestinatarioOut(codigo="U_1", nome="Teste")]
        )
        mocker.patch(
            "src.domain.unidade.Unidade.model_validate", return_value=mock_unidade
        )

        # Chamada da função
        unidade_alvo = "1"
        resultado = await get_dados_unidades_ate(mock_token, unidade_alvo)

        # Asserções
        assert resultado == [DestinatarioOut(codigo="U_1", nome="Teste")]
        mock_busca_arvore_unidades.assert_called_once_with(mock_token)
        mock_unidade.obter_dados_ascendentes.assert_called_once_with(unidade_alvo)
