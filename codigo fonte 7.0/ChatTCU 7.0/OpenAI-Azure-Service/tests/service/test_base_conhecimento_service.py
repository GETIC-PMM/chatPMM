from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.domain.schemas import ChatGptInput
from src.infrastructure import env
from src.infrastructure.mongo.base_conhecimento_mongo import BaseConhecimentoMongo
from src.service import base_conhecimento_service as service
from src.service.base_conhecimento_service import (
    listar_bases_disponiveis,
    logger,
    verifica_prompt_customizado,
)


class TestAgentService:
    @pytest.mark.asyncio
    @patch("src.service.base_conhecimento_service.BaseConhecimentoMongo")
    async def test_listar_agents_disponiveis(self, mock_agent_mongo):
        mock_agent_mongo.listar_bases_disponiveis = AsyncMock(
            return_value=[
                {
                    "label_agente": "Agent1",
                    "value_agente": "Value1",
                    "selected": True,
                    "quebra_gelo": ["Quebra Gelo 1"],
                    "autor": "Autor 1",
                    "descricao": "Descricao 1",
                    "icon": "Icon 1",
                    "instrucoes": "Instrucao de teste",
                }
            ]
        )

        # A função espera um token com atributos login e siga_roles
        token = MagicMock()
        token.login = "test_user"
        token.siga_roles = []

        result = await listar_bases_disponiveis(token)

        assert len(result) == 1
        assert result[0].labelAgente == "Agent1"
        assert result[0].valueAgente == "Value1"
        assert result[0].selected is True
        assert result[0].quebraGelo == ["Quebra Gelo 1"]
        assert result[0].autor == "Autor 1"
        assert result[0].descricao == "Descricao 1"
        assert result[0].icon == "Icon 1"

    @pytest.mark.asyncio
    async def test_verifica_prompt_customizado_exception_branch(self):
        """
        Testa se verifica_prompt_customizado retorna None quando ocorre exceção
        na busca do agente específico para a tool, acionando o branch de except.
        """
        # Cria um objeto ChatGptInput com prompt_sistema como None e tool_selecionada definida.
        chat_input = MagicMock(spec=ChatGptInput)
        chat_input.prompt_sistema = None
        chat_input.tool_selecionada = "tool_exemplo"

        with (
            patch.object(
                BaseConhecimentoMongo,
                "buscar_base_por_value",
                side_effect=Exception("Erro simulado"),
            ) as mock_busca,
            patch.object(logger, "error") as mock_logger_error,
        ):
            resultado = await verifica_prompt_customizado(chat_input)

            # Verifica que a exceção é capturada e a função retorna None.
            assert resultado is None
            mock_busca.assert_called_once_with("tool_exemplo")
            mock_logger_error.assert_called()

    @pytest.mark.asyncio
    async def test_verifica_prompt_customizado_return_prompt_sistema(self):
        """
        Testa se verifica_prompt_customizado retorna o prompt_sistema quando este já está definido,
        ignorando qualquer lógica de busca.
        """
        # Cria um objeto ChatGptInput com prompt_sistema definido.
        chat_input = MagicMock(spec=ChatGptInput)
        chat_input.prompt_sistema = "Prompt customizado definido"
        chat_input.tool_selecionada = None

        resultado = await verifica_prompt_customizado(chat_input)

        # Verifica que o retorno é exatamente o prompt_sistema definido.
        assert resultado == "Prompt customizado definido"

    @pytest.mark.asyncio
    async def test_listar_bases_disponiveis_login_invalido(self):
        """
        Testa se a função listar_bases_disponiveis lança uma AttributeError quando
        o parâmetro não é um token válido contendo o atributo 'login'.
        """
        # Verifica o caso em que é passado None
        with pytest.raises(AttributeError):
            await listar_bases_disponiveis(None)

        # Verifica o caso em que é passado uma string (sem atributo .login)
        with pytest.raises(AttributeError):
            await listar_bases_disponiveis("")


class DataFixa(datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2024, 1, 1, 12, 0, 0)


@pytest.mark.asyncio
async def atualizar_data_atualizacao_define_data_atual_com_formato_do_fuso(
    mocker, monkeypatch
):
    monkeypatch.setattr(env, "FUSO_BR", None, raising=False)
    monkeypatch.setattr(env, "FORMATO_DATA_HORA", "%Y-%m-%d %H:%M:%S", raising=False)
    mocker.patch.object(service, "datetime", DataFixa)
    base_simulada = {
        "label_agente": "Agente",
        "value_agente": "AGENTE",
        "selected": True,
        "quebra_gelo": "Saudações",
        "autor": "Equipe",
        "descricao": "Descrição",
        "icon": "Ícone",
        "instrucoes": "Diretrizes",
    }
    mocker.patch(
        "src.service.base_conhecimento_service.BaseConhecimentoMongo.buscar_por_value",
        new=AsyncMock(return_value=base_simulada),
    )
    atualizar_base_simulada = mocker.patch(
        "src.service.base_conhecimento_service.BaseConhecimentoMongo.atualizar_base",
        new=AsyncMock(),
    )

    resultado = await service.atualizar_data_atualizacao("AGENTE")

    assert resultado.dataAtualizacao == "2024-01-01 12:00:00"
    enviado = atualizar_base_simulada.await_args.args[0]
    assert enviado.dataAtualizacao == "2024-01-01 12:00:00"


@pytest.mark.asyncio
async def atualizar_data_atualizacao_respeita_data_informada(mocker, monkeypatch):
    monkeypatch.setattr(env, "FUSO_BR", None, raising=False)
    monkeypatch.setattr(env, "FORMATO_DATA_HORA", "%Y-%m-%d %H:%M:%S", raising=False)
    mocker.patch.object(service, "datetime", DataFixa)
    base_simulada = {
        "label_agente": "Agente",
        "value_agente": "AGENTE",
        "selected": True,
        "quebra_gelo": "Saudações",
        "autor": "Equipe",
        "descricao": "Descrição",
        "icon": "Ícone",
        "instrucoes": "Diretrizes",
    }
    mocker.patch(
        "src.service.base_conhecimento_service.BaseConhecimentoMongo.buscar_por_value",
        new=AsyncMock(return_value=base_simulada),
    )
    atualizar_base_simulada = mocker.patch(
        "src.service.base_conhecimento_service.BaseConhecimentoMongo.atualizar_base",
        new=AsyncMock(),
    )
    data_personalizada = "2023-12-31 23:59:59"

    resultado = await service.atualizar_data_atualizacao("AGENTE", data_personalizada)

    assert resultado.dataAtualizacao == data_personalizada
    enviado = atualizar_base_simulada.await_args.args[0]
    assert enviado.dataAtualizacao == data_personalizada


@pytest.mark.asyncio
async def obter_por_value_retorna_base_quando_encontrada(mocker):
    base_esperada = {"value_agente": "AGENTE", "descricao": "Base"}
    mocker.patch(
        "src.service.base_conhecimento_service.BaseConhecimentoMongo.buscar_base_por_value",
        new=AsyncMock(return_value=base_esperada),
    )

    resultado = await service.obter_por_value("AGENTE")

    assert resultado == base_esperada


@pytest.mark.asyncio
async def obter_por_value_retorna_none_quando_nao_existe(mocker):
    mocker.patch(
        "src.service.base_conhecimento_service.BaseConhecimentoMongo.buscar_base_por_value",
        new=AsyncMock(return_value=None),
    )

    resultado = await service.obter_por_value("DESCONHECIDO")

    assert resultado is None
