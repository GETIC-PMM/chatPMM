from unittest.mock import AsyncMock, Mock, patch

import pytest

from src.service.image_service import CACHE_IMAGEM_LOGIN, buscar_imagem_login


class TestCacheImagemLogin:
    def test_cache_ttl_criado_com_valores_corretos(self):
        """Testa se o cache TTL foi criado com os valores esperados."""
        assert CACHE_IMAGEM_LOGIN.maxsize == 250
        assert CACHE_IMAGEM_LOGIN.ttl == 60 * 60 * 2

    @pytest.mark.asyncio
    async def test_cache_hit_por_user_name(self):
        """Testa cache hit quando usuario_id e content_type são iguais."""
        user_token = "mock_token"
        user_name = "usuario_cache_test"
        content_type = "application/json"

        # Limpar cache antes do teste
        CACHE_IMAGEM_LOGIN.clear()

        with (
            patch(
                "src.service.image_service.auth_service.obter_obo_token",
                new_callable=AsyncMock,
            ),
            patch("src.service.image_service.requests.get") as mock_requests_get,
            patch(
                "src.service.image_service.RespostaImagem.preparar_resposta"
            ) as mock_preparar_resposta,
        ):
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.content = b"fake_image"
            mock_requests_get.return_value = mock_response

            mock_resultado = {"imagem_base64": "data123"}
            mock_preparar_resposta.return_value = mock_resultado

            # Primeira chamada - deve chamar o Graph
            resultado1 = await buscar_imagem_login(user_token, user_name, content_type)
            chamadas_graph_1 = mock_requests_get.call_count

            # Segunda chamada - deve vir do cache
            resultado2 = await buscar_imagem_login(user_token, user_name, content_type)
            chamadas_graph_2 = mock_requests_get.call_count

            # Verificações
            assert resultado1 == mock_resultado
            assert resultado2 == mock_resultado
            assert chamadas_graph_1 == 1  # Primeira chamada hit
            assert chamadas_graph_2 == 1  # Segunda chamada não fez nova requisição

    @pytest.mark.asyncio
    async def test_cache_miss_por_content_type_diferente(self):
        """Testa cache miss quando content_type é diferente."""
        user_token = "mock_token"
        user_name = "usuario_cache_test"

        # Limpar cache antes do teste
        CACHE_IMAGEM_LOGIN.clear()

        with (
            patch(
                "src.service.image_service.auth_service.obter_obo_token",
                new_callable=AsyncMock,
            ),
            patch("src.service.image_service.requests.get") as mock_requests_get,
            patch(
                "src.service.image_service.RespostaImagem.preparar_resposta"
            ) as mock_preparar_resposta,
        ):
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.content = b"fake_image"
            mock_requests_get.return_value = mock_response

            mock_resultado_json = {"imagem_base64": "data123"}
            mock_resultado_image = Mock()
            mock_preparar_resposta.side_effect = [
                mock_resultado_json,
                mock_resultado_image,
            ]

            # Primeira chamada com application/json
            resultado1 = await buscar_imagem_login(
                user_token, user_name, "application/json"
            )
            chamadas_graph_1 = mock_requests_get.call_count

            # Segunda chamada com image/jpeg - deve fazer nova requisição
            resultado2 = await buscar_imagem_login(user_token, user_name, "image/jpeg")
            chamadas_graph_2 = mock_requests_get.call_count

            # Verificações
            assert chamadas_graph_1 == 1  # Primeira chamada
            assert chamadas_graph_2 == 2  # Segunda chamada com content_type diferente

    @pytest.mark.asyncio
    async def test_cache_isolado_por_user_name(self):
        """Testa se o cache é isolado por user_name."""
        user_token = "mock_token"
        content_type = "application/json"

        # Limpar cache antes do teste
        CACHE_IMAGEM_LOGIN.clear()

        with (
            patch(
                "src.service.image_service.auth_service.obter_obo_token",
                new_callable=AsyncMock,
            ),
            patch("src.service.image_service.requests.get") as mock_requests_get,
            patch(
                "src.service.image_service.RespostaImagem.preparar_resposta"
            ) as mock_preparar_resposta,
        ):
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.content = b"fake_image"
            mock_requests_get.return_value = mock_response

            mock_resultado_user1 = {"imagem_base64": "data_user1"}
            mock_resultado_user2 = {"imagem_base64": "data_user2"}
            mock_preparar_resposta.side_effect = [
                mock_resultado_user1,
                mock_resultado_user2,
                mock_resultado_user1,  # Cache hit para user1
            ]

            # Requisição de user1
            resultado1 = await buscar_imagem_login(user_token, "usuario1", content_type)

            # Requisição de user2
            resultado2 = await buscar_imagem_login(user_token, "usuario2", content_type)

            # Segunda requisição de user1 - deve vir do cache
            resultado3 = await buscar_imagem_login(user_token, "usuario1", content_type)

            # Verificações
            assert resultado1 == mock_resultado_user1
            assert resultado2 == mock_resultado_user2
            assert resultado3 == mock_resultado_user1
            # Devem ser 2 chamadas ao Graph (user1 e user2), não 3
            assert mock_requests_get.call_count == 2

    @pytest.mark.asyncio
    async def test_chave_cache_formato_correto(self):
        """Testa se a chave do cache tem o formato correto: user_name:content_type."""
        user_token = "mock_token"
        user_name = "usuario_teste"
        content_type = "application/json"

        # Limpar cache antes do teste
        CACHE_IMAGEM_LOGIN.clear()

        with (
            patch(
                "src.service.image_service.auth_service.obter_obo_token",
                new_callable=AsyncMock,
            ),
            patch("src.service.image_service.requests.get") as mock_requests_get,
            patch(
                "src.service.image_service.RespostaImagem.preparar_resposta"
            ) as mock_preparar_resposta,
        ):
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.content = b"fake_image"
            mock_requests_get.return_value = mock_response

            mock_resultado = {"imagem_base64": "data123"}
            mock_preparar_resposta.return_value = mock_resultado

            # Fazer requisição
            await buscar_imagem_login(user_token, user_name, content_type)

            # Verificar chave no cache - deve conter os bytes da imagem
            chave_esperada = f"{user_name}:{content_type}"
            assert chave_esperada in CACHE_IMAGEM_LOGIN
            # O cache armazena imagem_bytes, não a resposta formatada
            assert CACHE_IMAGEM_LOGIN[chave_esperada] == b"fake_image"
