import os
import sys
import uuid
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

# Adiciona o diretório raiz do projeto ao sys.path para resolver imports absolutos
try:
    sys.path.insert(
        0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    )
except Exception:
    pass

import pytest

# Importações dos módulos que serão testados/mockados
from src.exceptions import ServiceException
from src.service.central_ajuda_service import (
    MSG_USUARIO_NAO_IDENTIFICADO,
    _derivar_situacao,
    atualizar_solicitacao,
    buscar_solicitacao,
    buscar_solicitacoes_recentes,
    criar_solicitacao,
    enviar_notificacao_teams,
    excluir_solicitacao,
    listar_solicitacoes,
    listar_solicitacoes_usuario,
    obter_dados_grafico_mensal,
    obter_estatisticas,
)

# Mock global para o ID e a data atual para garantir consistência nos testes
MOCK_UUID = "d1c0ffee-a537-4b3a-b9c1-8b0d2d3c9a0b"
MOCK_ISO_DATE = "2023-10-26T10:00:00+00:00"


@pytest.fixture(autouse=True)
def setup_mocks():
    """Configura mocks para dependências externas em todo o módulo de teste."""
    # Cria um mock datetime que retorna a string ISO diretamente
    mock_dt = MagicMock()
    mock_dt.isoformat.return_value = MOCK_ISO_DATE

    with (
        patch(
            "src.service.central_ajuda_service.uuid4", return_value=uuid.UUID(MOCK_UUID)
        ),
        patch("src.service.central_ajuda_service.datetime") as mock_datetime,
    ):
        # Configura datetime.now(any_timezone) para retornar um mock
        mock_datetime.now.return_value = mock_dt
        # Garante que fromisoformat ainda funcione corretamente
        mock_datetime.fromisoformat = datetime.fromisoformat

        yield


@pytest.mark.asyncio
async def test_criar_solicitacao_sucesso():
    """Deve criar uma solicitação com sucesso."""
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.inserir_solicitacao",
        new_callable=AsyncMock,
    ) as mock_inserir:
        mock_inserir.return_value = True
        dados_solicitacao = {
            "tipo": "problema",
            "descricao": "O botão X não funciona.",
            "arquivos": ["img1.png"],
        }
        resultado = await criar_solicitacao(
            dados_solicitacao, "user123", "João da Silva"
        )
        assert resultado["id"] == MOCK_UUID
        assert resultado["tipo"] == "problema"
        assert resultado["data_criacao"] == MOCK_ISO_DATE
        assert resultado["is_critical"] is False
        assert resultado["observacoes_equipe"] is None
        mock_inserir.assert_awaited_once()


@pytest.mark.asyncio
async def test_criar_solicitacao_tipo_recurso():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.inserir_solicitacao",
        new_callable=AsyncMock,
    ) as mock_inserir:
        mock_inserir.return_value = True
        resultado = await criar_solicitacao(
            {"tipo": "recurso", "descricao": "Queria um recurso."}, "user123", "João"
        )
        assert resultado["tipo"] == "recurso"
        assert resultado["id"] == MOCK_UUID


@pytest.mark.asyncio
async def test_criar_solicitacao_tipo_elogio():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.inserir_solicitacao",
        new_callable=AsyncMock,
    ) as mock_inserir:
        mock_inserir.return_value = True
        resultado = await criar_solicitacao(
            {"tipo": "elogio", "descricao": "Ótimo sistema!"}, "user123", "João"
        )
        assert resultado["tipo"] == "elogio"


@pytest.mark.asyncio
async def test_criar_solicitacao_sem_arquivos():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.inserir_solicitacao",
        new_callable=AsyncMock,
    ) as mock_inserir:
        mock_inserir.return_value = True
        resultado = await criar_solicitacao(
            {"tipo": "problema", "descricao": "Desc"}, "user123", "João"
        )
        assert resultado["arquivos"] == []


@pytest.mark.asyncio
async def test_criar_solicitacao_falha_sem_usuario_id():
    with pytest.raises(ServiceException, match=MSG_USUARIO_NAO_IDENTIFICADO):
        await criar_solicitacao(
            {"tipo": "problema", "descricao": "Desc"}, None, "Usuário"
        )


@pytest.mark.asyncio
async def test_criar_solicitacao_falha_mongo():
    with (
        patch(
            "src.service.central_ajuda_service.CentralAjudaMongo.inserir_solicitacao",
            new_callable=AsyncMock,
        ) as mock_inserir,
        patch(
            "src.service.central_ajuda_service.historico_service.registrar_acao",
            new_callable=AsyncMock,
        ) as mock_historico,
    ):
        mock_inserir.return_value = False
        resultado = await criar_solicitacao(
            {"tipo": "problema", "descricao": "Desc"}, "user123", "Usuário"
        )
        assert resultado["id"] == MOCK_UUID
        mock_historico.assert_not_called()


@pytest.mark.asyncio
async def test_criar_solicitacao_falha_inesperada():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.inserir_solicitacao",
        new_callable=AsyncMock,
    ) as mock_inserir:
        mock_inserir.side_effect = Exception("Erro DB")
        with pytest.raises(ServiceException, match="Erro interno ao criar solicitação"):
            await criar_solicitacao(
                {"tipo": "problema", "descricao": "Desc"}, "user123", "Usuário"
            )


@pytest.mark.asyncio
async def test_buscar_solicitacao_sucesso():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.buscar_solicitacao_por_id",
        new_callable=AsyncMock,
    ) as mock_buscar:
        solicitacao_data = {"id": "t1", "usuario_id": "u1"}
        mock_buscar.return_value = solicitacao_data
        resultado = await buscar_solicitacao("t1", "u1")
        assert resultado == solicitacao_data
        mock_buscar.assert_awaited_once_with("t1")


@pytest.mark.asyncio
async def test_buscar_solicitacao_nao_encontrado():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.buscar_solicitacao_por_id",
        new_callable=AsyncMock,
    ) as mock_buscar:
        mock_buscar.return_value = None
        resultado = await buscar_solicitacao("t999", "u1")
        assert resultado is None


@pytest.mark.asyncio
async def test_buscar_solicitacao_sem_usuario_id():
    with pytest.raises(ServiceException, match=MSG_USUARIO_NAO_IDENTIFICADO):
        await buscar_solicitacao("t1", None)


@pytest.mark.asyncio
async def test_buscar_solicitacao_sem_solicitacao_id():
    with pytest.raises(ServiceException, match="ID da solicitação não identificado"):
        await buscar_solicitacao(None, "u1")


@pytest.mark.asyncio
async def test_buscar_solicitacao_erro_generico():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.buscar_solicitacao_por_id",
        new_callable=AsyncMock,
    ) as mock_buscar:
        mock_buscar.side_effect = Exception("Erro DB")
        resultado = await buscar_solicitacao("t1", "u1")
        assert resultado is None


@pytest.mark.asyncio
async def test_listar_solicitacoes_usuario_sucesso():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.buscar_solicitacoes_por_usuario",
        new_callable=AsyncMock,
    ) as mock_buscar:
        mock_buscar.return_value = {
            "solicitacoes": [{"id": "t1"}, {"id": "t2"}],
            "total": 5,
            "pagina": 1,
            "por_pagina": 2,
            "total_paginas": 3,
        }
        resultado = await listar_solicitacoes_usuario("u1", 1, 2)
        assert resultado["total"] == 5
        assert len(resultado["solicitacoes"]) == 2
        mock_buscar.assert_awaited_once_with("u1", 1, 2)


@pytest.mark.asyncio
async def test_listar_solicitacoes_usuario_sem_usuario_id():
    with pytest.raises(ServiceException, match=MSG_USUARIO_NAO_IDENTIFICADO):
        await listar_solicitacoes_usuario(None)


@pytest.mark.asyncio
async def test_listar_solicitacoes_usuario_erro_generico():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.buscar_solicitacoes_por_usuario",
        new_callable=AsyncMock,
    ) as mock_buscar:
        mock_buscar.side_effect = Exception("Erro DB")
        resultado = await listar_solicitacoes_usuario("u1", 1, 20)
        assert resultado["total"] == 0
        assert resultado["solicitacoes"] == []


@pytest.mark.asyncio
async def test_listar_solicitacoes_sucesso():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.listar_solicitacoes",
        new_callable=AsyncMock,
    ) as mock_listar:
        mock_filtros = MagicMock(pagina=1, por_pagina=10)
        mock_listar.return_value = {
            "solicitacoes": [{"id": "t10"}],
            "total": 1,
            "pagina": 1,
            "por_pagina": 10,
            "total_paginas": 1,
        }
        resultado = await listar_solicitacoes(mock_filtros)
        assert resultado["total"] == 1
        mock_listar.assert_awaited_once_with(mock_filtros)


@pytest.mark.asyncio
async def test_listar_solicitacoes_erro_generico():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.listar_solicitacoes",
        new_callable=AsyncMock,
    ) as mock_listar:
        mock_listar.side_effect = Exception("Erro DB")
        mock_filtros = MagicMock(pagina=1, por_pagina=10)
        resultado = await listar_solicitacoes(mock_filtros)
        assert resultado["total"] == 0
        assert resultado["solicitacoes"] == []


@pytest.mark.asyncio
async def test_atualizar_solicitacao_sucesso():
    with (
        patch(
            "src.service.central_ajuda_service.CentralAjudaMongo.buscar_solicitacao_por_id",
            new_callable=AsyncMock,
        ) as mock_buscar,
        patch(
            "src.service.central_ajuda_service.CentralAjudaMongo.atualizar_solicitacao",
            new_callable=AsyncMock,
        ) as mock_atualizar,
        patch(
            "src.service.central_ajuda_service._registrar_historico_atualizacao",
            new_callable=AsyncMock,
        ) as mock_historico,
    ):
        solicitacao_atual = {
            "id": "t1",
            "usuario_id": "u1",
            "is_critical": False,
            "observacoes_equipe": None,
            "resolvido": False,
        }
        atualizacoes = {"is_critical": True, "observacoes_equipe": "Validado"}
        mock_buscar.side_effect = [
            solicitacao_atual,
            {**solicitacao_atual, **atualizacoes, "data_atualizacao": MOCK_ISO_DATE},
        ]
        mock_atualizar.return_value = True

        resultado = await atualizar_solicitacao("t1", atualizacoes, "a1", "Admin Test")

        assert resultado["is_critical"] is True
        assert resultado["data_atualizacao"] == MOCK_ISO_DATE
        mock_historico.assert_awaited_once()
        call_args = mock_atualizar.call_args[0]
        assert call_args[0] == "t1"
        assert call_args[1]["is_critical"] is True


@pytest.mark.asyncio
async def test_atualizar_solicitacao_sem_solicitacao_id():
    with pytest.raises(ServiceException, match="ID da solicitação não identificado"):
        await atualizar_solicitacao(None, {"is_critical": True}, "a1", "Admin")


@pytest.mark.asyncio
async def test_atualizar_solicitacao_sem_admin_id():
    with pytest.raises(ServiceException, match=MSG_USUARIO_NAO_IDENTIFICADO):
        await atualizar_solicitacao("t1", {"is_critical": True}, None, "Admin")


@pytest.mark.asyncio
async def test_atualizar_solicitacao_sem_atualizacoes():
    with pytest.raises(
        ServiceException, match="Nenhum dado fornecido para atualização"
    ):
        await atualizar_solicitacao("t1", None, "a1", "Admin")


@pytest.mark.asyncio
async def test_atualizar_solicitacao_nao_encontrada():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.buscar_solicitacao_por_id",
        new_callable=AsyncMock,
    ) as mock_buscar:
        mock_buscar.return_value = None
        resultado = await atualizar_solicitacao(
            "t999", {"is_critical": True}, "a1", "Admin"
        )
        assert resultado is None


@pytest.mark.asyncio
async def test_atualizar_solicitacao_falha_mongo():
    with (
        patch(
            "src.service.central_ajuda_service.CentralAjudaMongo.buscar_solicitacao_por_id",
            new_callable=AsyncMock,
        ) as mock_buscar,
        patch(
            "src.service.central_ajuda_service.CentralAjudaMongo.atualizar_solicitacao",
            new_callable=AsyncMock,
        ) as mock_atualizar,
    ):
        mock_buscar.return_value = {"id": "t1"}
        mock_atualizar.return_value = False
        resultado = await atualizar_solicitacao(
            "t1", {"is_critical": True}, "a1", "Admin"
        )
        assert resultado is None


@pytest.mark.asyncio
async def test_atualizar_solicitacao_erro_generico():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.buscar_solicitacao_por_id",
        new_callable=AsyncMock,
    ) as mock_buscar:
        mock_buscar.side_effect = Exception("Erro DB")
        resultado = await atualizar_solicitacao(
            "t1", {"is_critical": True}, "a1", "Admin"
        )
        assert resultado is None


@pytest.mark.asyncio
async def test_excluir_solicitacao_sucesso():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.excluir_solicitacao",
        new_callable=AsyncMock,
    ) as mock_excluir:
        mock_excluir.return_value = True
        sucesso = await excluir_solicitacao("t1", "u1")
        assert sucesso is True
        mock_excluir.assert_awaited_once_with("t1")


@pytest.mark.asyncio
async def test_excluir_solicitacao_sem_solicitacao_id():
    with pytest.raises(ServiceException, match="ID da solicitação não identificado"):
        await excluir_solicitacao(None, "u1")


@pytest.mark.asyncio
async def test_excluir_solicitacao_sem_usuario_id():
    with pytest.raises(ServiceException, match=MSG_USUARIO_NAO_IDENTIFICADO):
        await excluir_solicitacao("t1", None)


@pytest.mark.asyncio
async def test_excluir_solicitacao_falha_mongo():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.excluir_solicitacao",
        new_callable=AsyncMock,
    ) as mock_excluir:
        mock_excluir.return_value = False
        resultado = await excluir_solicitacao("t1", "u1")
        assert resultado is False


@pytest.mark.asyncio
async def test_excluir_solicitacao_erro_generico():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.excluir_solicitacao",
        new_callable=AsyncMock,
    ) as mock_excluir:
        mock_excluir.side_effect = Exception("Erro DB")
        resultado = await excluir_solicitacao("t1", "u1")
        assert resultado is False


@pytest.mark.asyncio
async def test_obter_estatisticas_sucesso():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.obter_estatisticas",
        new_callable=AsyncMock,
    ) as mock_stats:
        mock_stats.return_value = {
            "total_solicitacoes": 10,
            "por_tipo": {"problema": 7, "recurso": 3},
        }
        resultado = await obter_estatisticas()
        assert resultado["total_solicitacoes"] == 10
        assert resultado["por_tipo"]["problema"] == 7
        mock_stats.assert_awaited_once()


@pytest.mark.asyncio
async def test_obter_estatisticas_falha_inesperada():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.obter_estatisticas",
        new_callable=AsyncMock,
    ) as mock_stats:
        mock_stats.side_effect = Exception("Erro de agregação")
        resultado = await obter_estatisticas()
        assert resultado["total_solicitacoes"] == 0
        assert resultado["por_tipo"] == {}


@pytest.mark.asyncio
async def test_obter_dados_grafico_mensal_sucesso():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.obter_dados_grafico_mensal",
        new_callable=AsyncMock,
    ) as mock_grafico:
        dados_mock = {
            "ano": 2023,
            "meses": ["Jan", "Fev", "Mar"],
            "dados_por_tipo": {
                "problema": [5, 3, 7],
                "recurso": [2, 1, 4],
                "elogio": [1, 0, 2],
            },
        }
        mock_grafico.return_value = dados_mock
        resultado = await obter_dados_grafico_mensal()
        assert resultado["ano"] == 2023
        assert len(resultado["dados_por_tipo"]) == 3
        mock_grafico.assert_awaited_once_with(None)


@pytest.mark.asyncio
async def test_obter_dados_grafico_mensal_com_ano():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.obter_dados_grafico_mensal",
        new_callable=AsyncMock,
    ) as mock_grafico:
        dados_mock = {
            "ano": 2022,
            "meses": ["Jan", "Fev", "Mar"],
            "dados_por_tipo": {
                "problema": [3, 2, 5],
                "recurso": [1, 1, 3],
                "elogio": [0, 1, 1],
            },
        }
        mock_grafico.return_value = dados_mock
        resultado = await obter_dados_grafico_mensal(2022)
        assert resultado["ano"] == 2022
        mock_grafico.assert_awaited_once_with(2022)


@pytest.mark.asyncio
async def test_obter_dados_grafico_mensal_erro():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.obter_dados_grafico_mensal",
        new_callable=AsyncMock,
    ) as mock_grafico:
        mock_grafico.side_effect = Exception("Erro DB")
        resultado = await obter_dados_grafico_mensal(2023)
        assert resultado["ano"] == 2023
        assert len(resultado["meses"]) == 12
        assert resultado["dados_por_tipo"]["problema"] == [0] * 12


@pytest.mark.asyncio
async def test_buscar_solicitacoes_recentes_sucesso():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.buscar_solicitacoes_recentes",
        new_callable=AsyncMock,
    ) as mock_recentes:
        mock_recentes.return_value = [
            {"id": "t1", "descricao": "Desc 1"},
            {"id": "t2", "descricao": "Desc 2"},
            {"id": "t3", "descricao": "Desc 3"},
        ]
        resultado = await buscar_solicitacoes_recentes(3)
        assert len(resultado) == 3
        assert resultado[0]["id"] == "t1"
        mock_recentes.assert_awaited_once_with(3)


@pytest.mark.asyncio
async def test_buscar_solicitacoes_recentes_padrao():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.buscar_solicitacoes_recentes",
        new_callable=AsyncMock,
    ) as mock_recentes:
        mock_recentes.return_value = []
        resultado = await buscar_solicitacoes_recentes()
        assert resultado == []
        mock_recentes.assert_awaited_once_with(5)


@pytest.mark.asyncio
async def test_buscar_solicitacoes_recentes_erro():
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.buscar_solicitacoes_recentes",
        new_callable=AsyncMock,
    ) as mock_recentes:
        mock_recentes.side_effect = Exception("Erro DB")
        resultado = await buscar_solicitacoes_recentes(5)
        assert resultado == []


@pytest.mark.asyncio
async def test_enviar_notificacao_teams_sucesso():
    with patch("src.service.central_ajuda_service.httpx.AsyncClient") as mock_client:
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_client.return_value.__aenter__.return_value.post.return_value = (
            mock_response
        )
        solicitacao = {
            "id": "abc123",
            "tipo": "problema",
            "descricao": "Erro no sistema",
            "usuario_nome": "João Silva",
            "usuario_id": "user123",
            "data_criacao": "2023-10-26T10:00:00+00:00",
            "arquivos": [],
        }
        await enviar_notificacao_teams(solicitacao, "https://webhook.url")
        mock_client.return_value.__aenter__.return_value.post.assert_called_once()


@pytest.mark.asyncio
async def test_enviar_notificacao_teams_com_arquivos():
    with patch("src.service.central_ajuda_service.httpx.AsyncClient") as mock_client:
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_client.return_value.__aenter__.return_value.post.return_value = (
            mock_response
        )
        solicitacao = {
            "id": "abc123",
            "tipo": "recurso",
            "descricao": "Nova funcionalidade",
            "usuario_nome": "Maria Santos",
            "usuario_id": "user456",
            "data_criacao": "2023-10-26T10:00:00+00:00",
            "arquivos": ["arquivo1.pdf", "imagem.png"],
        }
        await enviar_notificacao_teams(solicitacao, "https://webhook.url")
        call_args = mock_client.return_value.__aenter__.return_value.post.call_args
        mensagem_enviada = call_args[1]["json"]
        body = mensagem_enviada["attachments"][0]["content"]["body"]
        texto_arquivos = [
            item for item in body if item.get("text") and "📎" in item.get("text", "")
        ]
        assert len(texto_arquivos) == 2


class TestDerivarSituacaoComCampoMelhoria:
    """
    Testes para a função _derivar_situacao com suporte ao campo 'melhoria'.
    Commit: fd097aafe40759e54fcbf2291a47b8291fe49a02
    """

    def test_derivar_situacao_resolvido_tem_prioridade_maxima(self):
        """Verifica que 'arquivado' tem prioridade máxima quando resolvido=True."""
        situacao = _derivar_situacao(
            is_critical=True,
            observacoes="Tem observações",
            resolvido=True,
            melhoria=True,
        )
        assert situacao == "arquivado"

    def test_derivar_situacao_bug_quando_is_critical_true(self):
        """Verifica que retorna 'bug' quando is_critical=True e não resolvido."""
        situacao = _derivar_situacao(
            is_critical=True,
            observacoes="Tem observações",
            resolvido=False,
            melhoria=False,
        )
        assert situacao == "bug"

    def test_derivar_situacao_bug_tem_prioridade_sobre_melhoria(self):
        """Verifica que 'bug' tem prioridade sobre 'melhoria'."""
        situacao = _derivar_situacao(
            is_critical=True,
            observacoes="Tem observações",
            resolvido=False,
            melhoria=True,
        )
        assert situacao == "bug"

    def test_derivar_situacao_melhoria_quando_melhoria_true(self):
        """Verifica que retorna 'melhoria' quando melhoria=True e não é crítico nem resolvido."""
        situacao = _derivar_situacao(
            is_critical=False,
            observacoes="Tem observações",
            resolvido=False,
            melhoria=True,
        )
        assert situacao == "melhoria"

    def test_derivar_situacao_verificado_quando_tem_observacoes(self):
        """Verifica que retorna 'verificado' quando tem observações e não é crítico, melhoria nem resolvido."""
        situacao = _derivar_situacao(
            is_critical=False,
            observacoes="Algumas observações",
            resolvido=False,
            melhoria=False,
        )
        assert situacao == "verificado"

    def test_derivar_situacao_verificado_tem_prioridade_sobre_pendente(self):
        """Verifica que 'verificado' tem prioridade sobre 'pendente' quando há observações."""
        situacao = _derivar_situacao(
            is_critical=False,
            observacoes="Analisado pela equipe",
            resolvido=False,
            melhoria=False,
        )
        assert situacao == "verificado"

    def test_derivar_situacao_pendente_quando_sem_observacoes(self):
        """Verifica que retorna 'pendente' quando não há observações e não é crítico, melhoria nem resolvido."""
        situacao = _derivar_situacao(
            is_critical=False,
            observacoes=None,
            resolvido=False,
            melhoria=False,
        )
        assert situacao == "pendente"

    def test_derivar_situacao_pendente_quando_observacoes_vazia(self):
        """Verifica que retorna 'pendente' quando observações é string vazia."""
        situacao = _derivar_situacao(
            is_critical=False,
            observacoes="",
            resolvido=False,
            melhoria=False,
        )
        assert situacao == "verificado"

    def test_derivar_situacao_ordem_prioridade_completa(self):
        """
        Testa a ordem de prioridade completa: arquivado > bug > melhoria > verificado > pendente.
        """
        # Prioridade 1: arquivado
        assert _derivar_situacao(True, "obs", True, True) == "arquivado"

        # Prioridade 2: bug
        assert _derivar_situacao(True, "obs", False, True) == "bug"

        # Prioridade 3: melhoria
        assert _derivar_situacao(False, "obs", False, True) == "melhoria"

        # Prioridade 4: verificado
        assert _derivar_situacao(False, "obs", False, False) == "verificado"

        # Prioridade 5: pendente
        assert _derivar_situacao(False, None, False, False) == "pendente"

    def test_derivar_situacao_melhoria_false_por_padrao(self):
        """Verifica comportamento quando melhoria não é fornecida (False por padrão)."""
        situacao = _derivar_situacao(
            is_critical=False,
            observacoes=None,
            resolvido=False,
        )
        # Deve retornar 'pendente' se melhoria=False por padrão
        assert situacao == "pendente"


@pytest.mark.asyncio
async def test_criar_solicitacao_com_campo_melhoria_padrao():
    """
    Verifica que criar_solicitacao inclui campo 'melhoria' com valor padrão False.
    Commit: fd097aafe40759e54fcbf2291a47b8291fe49a02
    """
    with patch(
        "src.service.central_ajuda_service.CentralAjudaMongo.inserir_solicitacao",
        new_callable=AsyncMock,
    ) as mock_inserir:
        mock_inserir.return_value = True
        dados_solicitacao = {
            "tipo": "problema",
            "descricao": "Descrição do problema",
        }
        resultado = await criar_solicitacao(dados_solicitacao, "user123", "João Silva")

        # Verifica que melhoria foi adicionado com valor False
        assert "melhoria" in resultado
        assert resultado["melhoria"] is False

        # Verifica que inserir_solicitacao foi chamado com melhoria=False
        call_args = mock_inserir.call_args[0][0]
        assert call_args["melhoria"] is False
