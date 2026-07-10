from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import Request

from src.domain.schemas import ChatInput
from src.infrastructure.benchmark.sumarizacao_etcu.modelo_auxiliar_teste.resposta_juiz import (
    RespostaJuiz,
)
from src.infrastructure.benchmark.sumarizacao_etcu.modelo_auxiliar_teste.resultado_benchmark_sumarizacao import (
    AvaliacaoJuiz,
)
from src.infrastructure.benchmark.sumarizacao_etcu.sumarizacao_etcu_bench import (
    SumarizacaoEtcuBench,
)


@pytest.fixture
def mock_request():
    """Fixture para criar um mock de Request da FastAPI."""
    req = MagicMock(spec=Request)
    req.state.decoded_token = "fake-token"
    req.headers = {"Authorization": "Bearer fake-token"}
    return req


@pytest.fixture
def bench_instance(mock_request):
    """Fixture para criar uma instância de SumarizacaoEtcuBench com mocks."""
    return SumarizacaoEtcuBench(
        request=mock_request,
        modelo="test-model",
        percentual_janela=0.5,
    )


@pytest.mark.asyncio
async def test_obter_resumo_via_api_deve_retornar_resumo_com_sucesso(bench_instance):
    """
    Teste: _obter_resumo_via_api deve fazer uma requisição HTTP e retornar o resumo.
    """
    # Arrange
    mock_client = AsyncMock()
    mock_client.post.return_value.text = "resumo da api"

    # Act
    with patch(
        "src.infrastructure.benchmark.util.benchmark_requests.BenchmarkRequests._fazer_requisicao",
        new_callable=AsyncMock,
    ) as mock_fazer_requisicao:
        mock_fazer_requisicao.return_value = "resumo da api"
        resultado = await bench_instance._obter_resumo_via_api(mock_client)

    assert resultado == "resumo da api"
    mock_fazer_requisicao.assert_called_once()

    chat_input_arg = mock_fazer_requisicao.call_args[0][1]
    assert isinstance(chat_input_arg, ChatInput)
    assert chat_input_arg.llm == "test-model"
    assert chat_input_arg.base_conhecimento_selecionada == "SUMARIZACAO"


@pytest.mark.asyncio
async def test_avaliar_com_juiz_deve_retornar_avaliacao_e_resposta_estruturada(
    bench_instance,
):
    """
    Teste: _avaliar_com_juiz deve chamar o LLM e retornar a avaliação estruturada.
    """

    nome_juiz = "juiz-mock"
    resumo_gerado = "Este é o resumo gerado."
    resumos_referencia = "Estes são os resumos de referência."

    mock_resposta_juiz = RespostaJuiz(
        entidade=8,
        fidelidade=9,
        relevancia=7,
        concatenacao=10,
        consideracoes="Considerações do juiz.",
        consideracoes_vs_avaliacao_humana="vs Humano.",
        consideracoes_avaliacoes_sinteticas="vs Sintético.",
        conclusao_final="Conclusão.",
    )

    mock_llm_handler_instance = MagicMock()
    mock_llm_handler_instance.call_llm_structured_without_event = AsyncMock(
        return_value=mock_resposta_juiz
    )

    # Act
    with patch(
        "src.infrastructure.benchmark.sumarizacao_etcu.sumarizacao_etcu_bench.LLMHandler",
        return_value=mock_llm_handler_instance,
    ) as mock_llm_handler:
        avaliacao, resposta = await bench_instance._avaliar_com_juiz(
            nome_juiz, resumo_gerado, resumos_referencia
        )

    # Assert
    mock_llm_handler.assert_called_once_with(
        entraid_token="fake-token",
        model_name=nome_juiz,
        verbose=False,
        temperature=0,
        stream=False,
        sse_handler=None,
    )
    mock_llm_handler_instance.call_llm_structured_without_event.assert_called_once()
    assert isinstance(avaliacao, AvaliacaoJuiz)
    assert isinstance(resposta, RespostaJuiz)
    assert avaliacao.juiz == nome_juiz
    assert avaliacao.media == (8 + 9 + 7 + 10) / 4
    assert resposta == mock_resposta_juiz


def test_formatar_resumos_referencia_deve_retornar_string_formatada(bench_instance):
    """
    Teste: _formatar_resumos_referencia deve consolidar os resumos de referência em uma string.
    """

    mock_resumo_ref = MagicMock()
    mock_resumo_ref.descricao_origem = "Origem 1"
    mock_resumo_ref.conteudo = "Conteúdo 1"

    with patch(
        "src.infrastructure.benchmark.sumarizacao_etcu.sumarizacao_etcu_bench.ResumosConsolidados.get_todos_resumos_referencia",
        return_value=[mock_resumo_ref],
    ) as mock_get_resumos:
        resultado = bench_instance._formatar_resumos_referencia()

    mock_get_resumos.assert_called_once()
    assert "### Origem 1" in resultado
    assert "Conteúdo 1" in resultado


@pytest.mark.asyncio
async def test_iniciar_teste_deve_orquestrar_fluxo_completo_e_retornar_relatorio(
    bench_instance,
):
    """
    Teste: iniciar_teste deve orquestrar todas as etapas do benchmark e retornar o relatório.
    """

    with (
        patch.object(
            bench_instance, "_obter_resumo_via_api", new_callable=AsyncMock
        ) as mock_obter_resumo,
        patch.object(
            bench_instance, "_formatar_resumos_referencia"
        ) as mock_formatar_resumos,
        patch.object(
            bench_instance, "_avaliar_com_juiz", new_callable=AsyncMock
        ) as mock_avaliar,
        patch.object(bench_instance, "_montar_relatorio_final") as mock_montar,
        patch.object(bench_instance, "_salvar_relatorio") as mock_salvar,
    ):
        mock_obter_resumo.return_value = "resumo gerado"
        mock_formatar_resumos.return_value = "resumos de referencia"

        mock_avaliacao = MagicMock(spec=AvaliacaoJuiz)
        mock_resposta = MagicMock(spec=RespostaJuiz)
        mock_avaliar.return_value = (mock_avaliacao, mock_resposta)

        mock_resultado_final = MagicMock()
        mock_resultado_final.relatorio_markdown = "# Relatório Final"
        mock_montar.return_value = mock_resultado_final

        resultado = await bench_instance.iniciar_teste()

        mock_obter_resumo.assert_called_once()
        mock_formatar_resumos.assert_called_once()
        assert mock_avaliar.call_count == 2  # Chamado para cada juiz
        mock_montar.assert_called_once()
        mock_salvar.assert_called_once_with("# Relatório Final")
        assert resultado == "# Relatório Final"
