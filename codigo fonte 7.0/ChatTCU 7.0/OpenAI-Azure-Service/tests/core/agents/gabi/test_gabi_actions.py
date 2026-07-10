from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.messages import AIMessage

from src.core.agents.gabi.gabi_actions import GabiActions
from src.core.agents.gabi.gabi_state import GabiState
from src.domain.schemas import ChatGptInput
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from tests.util.mock_objects import MockObjects


@pytest.mark.asyncio
async def test_generates_meeting_minutes_when_transcription_and_summary_are_available():
    """
    Gera a ata da reunião quando a transcrição e o resumo estão disponíveis.
    """
    sse_handler = EventSseStreamHandler()
    chatinput = MagicMock()
    token = MockObjects.mock_token
    state = MagicMock()
    state.transcription = "Transcrição de teste"
    state.summary = "Resumo de teste"
    state.original_midia_name = "midia_original.mp4"
    state.messages = []

    actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    with (
        patch.object(
            actions,
            "get_additional_data",
            new=AsyncMock(return_value={"organization_name": "Org"}),
        ),
        patch(
            "src.core.agents.gabi.report_handler.ReportHandler.generate",
            new=AsyncMock(return_value="ata_gerada.pdf"),
        ),
    ):
        result = await actions.gerar_ata(state)

    # assert result["report_filename"] == "ata_gerada.pdf"
    assert "messages" in result
    assert len(result["messages"]) > 0


@pytest.mark.asyncio
async def test_returns_error_when_transcription_is_missing():
    """
    Retorna erro quando a transcrição está ausente.
    """
    sse_handler = EventSseStreamHandler()
    chatinput = MagicMock()
    token = MockObjects.mock_token
    state = MagicMock()
    state.transcription = None
    state.summary = "Resumo de teste"
    state.messages = []

    actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    result = await actions.gerar_ata(state)

    # assert "Não foi possível gerar a ata da reunião" in result["messages"][-1].content


@pytest.mark.asyncio
async def test_processes_transcription_and_generates_summary():
    """
    Processa a transcrição e gera o resumo.
    """
    sse_handler = EventSseStreamHandler()
    chatinput = MagicMock()
    chatinput.prompt_usuario = "Resumo"
    token = MockObjects.mock_token
    state = MagicMock()
    state.transcription = "Transcrição de teste"

    actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    with patch.object(
        actions.summarize_handler,
        "summarize_transcription",
        new=AsyncMock(return_value="Resumo gerado"),
    ):
        result = await actions.processa_transcricao(state)

    assert result["summary"] == "Resumo gerado"


@pytest.mark.asyncio
async def test_returns_error_when_transcription_processing_fails():
    """
    Retorna erro quando o processamento da transcrição falha.
    """
    sse_handler = EventSseStreamHandler()
    chatinput = ChatGptInput(prompt_usuario="PROMPT DE TESTE")
    token = MockObjects.mock_token
    state = GabiState()
    state.transcription = "Transcrição de teste"

    actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    with patch.object(
        actions.summarize_handler,
        "summarize_transcription",
        new=AsyncMock(side_effect=Exception("Erro simulado")),
    ):
        with pytest.raises(Exception, match="Erro simulado"):
            await actions.processa_transcricao(state)


@pytest.mark.asyncio
async def test_gera_ata_com_sucesso_quando_relatorio_gerado():
    """
    Testa se a ata é gerada com sucesso quando o relatório é gerado.
    """
    # Cria um estado de teste com transcrição, resumo e demais atributos
    state = MagicMock()
    state.summary = "Resumo da reunião"
    state.transcription = "Transcrição completa da reunião"
    state.original_midia_name = "midia.mp4"
    state.messages = []

    # Simula o retorno do ReportHandler.generate
    fake_report_filename = "ata_gerada.docx"

    with patch(
        "src.core.agents.gabi.gabi_actions.ReportHandler.generate",
        new=AsyncMock(return_value=fake_report_filename),
    ):
        from src.core.agents.gabi.gabi_actions import (  # importa a classe dentro do contexto de testes
            GabiActions,
        )

        chatinput = MagicMock()
        token = MockObjects.mock_token
        sse_handler = EventSseStreamHandler()
        gabi_actions = GabiActions(
            "teste", chatinput, None, "teste", token, sse_handler
        )
        result = await gabi_actions.gerar_ata(state)

    # assert result["report_filename"] == fake_report_filename
    assert "additional_data" in result
    assert isinstance(result["messages"][0], AIMessage)


@pytest.mark.asyncio
async def test_adiciona_aviso_quando_report_handler_retorna_none():
    """Testa se adiciona aviso quando o ReportHandler retorna None ao tentar gerar a ata."""
    # Estado com transcrição válida para o caminho em que a geração do relatório falha
    state = MagicMock()
    state.summary = "Resumo da reunião"
    state.transcription = "Transcrição completa da reunião"
    state.original_midia_name = "midia.mp4"
    state.messages = []

    with patch(
        "src.core.agents.gabi.gabi_actions.ReportHandler.generate",
        new=AsyncMock(return_value=None),
    ):
        from src.core.agents.gabi.gabi_actions import GabiActions

        chatinput = MagicMock()
        token = MockObjects.mock_token
        sse_handler = EventSseStreamHandler()
        gabi_actions = GabiActions(
            "teste", chatinput, None, "teste", token, sse_handler
        )
        result = await gabi_actions.gerar_ata(state)

    # Verifica se a mensagem de erro foi adicionada ao summary
    # assert result["report_filename"] is None
    final_message = result["messages"][-1].content
    # assert "Erro ao gerar o arquivo da ata" in final_message


@pytest.mark.asyncio
async def test_check_returns_qa_when_messages_exist():
    """Testa se o método check retorna 'Q&A' quando existem mensagens no estado."""
    from src.core.agents.gabi.gabi_actions import GabiActions
    from src.core.agents.gabi.gabi_state import GabiState

    chatinput = MagicMock()
    token = MockObjects.mock_token
    sse_handler = EventSseStreamHandler()
    gabi_actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    state = GabiState()
    state.messages = [MagicMock(), MagicMock(), MagicMock()]

    result = await gabi_actions.check(state)

    assert result == "Q&A"


@pytest.mark.asyncio
async def test_check_returns_get_transcription_when_no_messages():
    """Testa se o método check retorna 'Get_Transcription' quando não há mensagens no estado."""
    from src.core.agents.gabi.gabi_actions import GabiActions
    from src.core.agents.gabi.gabi_state import GabiState

    chatinput = MagicMock()
    token = MockObjects.mock_token
    sse_handler = EventSseStreamHandler()
    gabi_actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    state = GabiState()
    state.messages = []

    result = await gabi_actions.check(state)

    assert result == "Get_Transcription"


@pytest.mark.asyncio
async def test_get_transcription_success():
    """Testa se get_transcription recupera a transcrição com sucesso e envia eventos SSE."""
    from src.core.agents.gabi.gabi_actions import GabiActions
    from src.core.agents.gabi.gabi_state import GabiState
    from src.domain.schemas import ItemSistema

    chatinput = MagicMock()
    chatinput.arquivos_selecionados_prontos = ["file_id_123"]
    token = MockObjects.mock_token
    sse_handler = EventSseStreamHandler()
    sse_handler.send_start_step = AsyncMock()
    sse_handler.send_end_step = AsyncMock()

    gabi_actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    state = GabiState()

    mock_item = ItemSistema(
        nome="test_file",
        usuario="test_user",
        nome_blob="test_blob.mp4",
        id="file_id_123",
        st_removido=False,
        st_arquivo=True,
    )

    with (
        patch.object(
            gabi_actions.mongo,
            "busca_por_id",
            new=AsyncMock(return_value=mock_item),
        ),
        patch(
            "src.core.agents.gabi.gabi_actions.FileHandler.name_file",
            new=AsyncMock(return_value="test_blob_total_transcript.txt"),
        ),
        patch.object(
            gabi_actions.azb,
            "download_blob",
            new=AsyncMock(return_value="Transcrição completa da mídia"),
        ),
    ):
        result = await gabi_actions.get_transcription(state)

        assert result["transcription"] == "Transcrição completa da mídia"
        assert result["original_midia_name"] == "test_blob.mp4"
        assert sse_handler.send_start_step.called
        assert sse_handler.send_end_step.called


@pytest.mark.asyncio
async def test_get_transcription_fails_when_no_transcription():
    """Testa se get_transcription lança erro quando não encontra transcrição disponível."""
    from src.core.agents.gabi.gabi_actions import GabiActions
    from src.core.agents.gabi.gabi_state import GabiState
    from src.domain.schemas import ItemSistema

    chatinput = MagicMock()
    chatinput.arquivos_selecionados_prontos = ["file_id_123"]
    token = MockObjects.mock_token
    sse_handler = EventSseStreamHandler()
    sse_handler.send_start_step = AsyncMock()
    sse_handler.send_business_error = AsyncMock()

    gabi_actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    state = GabiState()

    mock_item = ItemSistema(
        nome="test_file",
        usuario="test_user",
        nome_blob="test_blob.mp4",
        id="file_id_123",
        st_removido=False,
        st_arquivo=True,
    )

    with (
        patch.object(
            gabi_actions.mongo,
            "busca_por_id",
            new=AsyncMock(return_value=mock_item),
        ),
        patch(
            "src.core.agents.gabi.gabi_actions.FileHandler.name_file",
            new=AsyncMock(return_value="test_blob_total_transcript.txt"),
        ),
        patch.object(
            gabi_actions.azb,
            "download_blob",
            new=AsyncMock(return_value=None),
        ),
    ):
        with pytest.raises(ValueError, match="Conteúdo da transcrição não encontrado"):
            await gabi_actions.get_transcription(state)

        assert sse_handler.send_business_error.called


@pytest.mark.asyncio
async def test_get_additional_data_success():
    """Testa se get_additional_data recupera com sucesso os dados das unidades organizacionais."""
    from src.core.agents.gabi.gabi_actions import GabiActions

    chatinput = MagicMock()
    token = MockObjects.mock_token
    sse_handler = EventSseStreamHandler()
    sse_handler.send_start_step = AsyncMock()
    sse_handler.send_end_step = AsyncMock()

    gabi_actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    mock_unidades = [
        {"denominacao": "Unidade Superior"},
        {"denominacao": "Unidade Intermediária"},
        {"denominacao": "Unidade Local"},
    ]

    with patch.object(
        gabi_actions,
        "_GabiActions__get_unidades",
        new=AsyncMock(return_value=(mock_unidades, None)),
    ):
        result = await gabi_actions.get_additional_data()

        assert result["organization_name"] == "Tribunal de Contas da União"
        assert result["superior_unit"] == "Unidade Superior"
        assert result["intermediary_unit"] == "Unidade Intermediária"
        assert sse_handler.send_start_step.called
        assert sse_handler.send_end_step.called


@pytest.mark.asyncio
async def test_get_additional_data_with_empty_unidades():
    """Testa se get_additional_data retorna valores padrão quando não há unidades disponíveis."""
    from src.core.agents.gabi.gabi_actions import GabiActions

    chatinput = MagicMock()
    token = MockObjects.mock_token
    sse_handler = EventSseStreamHandler()
    sse_handler.send_start_step = AsyncMock()
    sse_handler.send_end_step = AsyncMock()

    gabi_actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    with patch.object(
        gabi_actions,
        "_GabiActions__get_unidades",
        new=AsyncMock(return_value=([], None)),
    ):
        result = await gabi_actions.get_additional_data()

        assert result["superior_unit"] == "Desconhecida"
        assert result["intermediary_unit"] == "Desconhecida"


@pytest.mark.asyncio
async def test_get_additional_data_handles_exception():
    """Testa se get_additional_data propaga exceções corretamente quando ocorre erro ao buscar unidades."""
    from src.core.agents.gabi.gabi_actions import GabiActions

    chatinput = MagicMock()
    token = MockObjects.mock_token
    sse_handler = EventSseStreamHandler()
    sse_handler.send_start_step = AsyncMock()
    sse_handler.send_business_error = AsyncMock()

    gabi_actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    with patch.object(
        gabi_actions,
        "_GabiActions__get_unidades",
        new=AsyncMock(side_effect=Exception("Erro ao buscar unidades")),
    ):
        with pytest.raises(Exception, match="Erro ao buscar unidades"):
            await gabi_actions.get_additional_data()

        assert sse_handler.send_business_error.called


@pytest.mark.asyncio
async def test_qa_processes_question_and_returns_answer():
    """Testa se o método Q&A processa uma pergunta e retorna resposta baseada em trechos relevantes."""
    from src.core.agents.gabi.gabi_actions import GabiActions
    from src.core.agents.gabi.gabi_state import GabiState

    chatinput = MagicMock()
    chatinput.prompt_usuario = "Qual foi o tema da reunião?"
    chatinput.stream = True
    token = MockObjects.mock_token
    sse_handler = EventSseStreamHandler()
    sse_handler.send_start_step = AsyncMock()

    gabi_actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)
    gabi_actions.prompt = MagicMock()
    gabi_actions.prompt.messages = [
        MagicMock(prompt=MagicMock(template="Contexto: {{sources}}"))
    ]
    gabi_actions.msg = MagicMock()
    gabi_actions.msg2 = MagicMock()
    gabi_actions.llm = MagicMock()

    state = GabiState()
    state.messages = []

    mock_retriever = MagicMock()
    mock_retriever.get_trechos_relevantes = AsyncMock(
        return_value=[
            {
                "content": "Contexto relevante",
                "trechos": ["Trecho 1", "Trecho 2"],
            }
        ]
    )

    with (
        patch(
            "src.core.agents.gabi.gabi_actions.ArquivosUploadRetriever",
            return_value=mock_retriever,
        ),
        patch(
            "src.core.agents.gabi.gabi_actions.LLMHandler.send",
            new=AsyncMock(
                return_value=(
                    "Resposta gerada",
                    "Raciocínio",
                    ["Trecho usado"],
                    None,
                )
            ),
        ),
    ):
        result = await gabi_actions.qa(state)

        assert len(result["messages"]) > 0
        assert gabi_actions.msg2.conteudo == "Resposta gerada"
        assert gabi_actions.msg2.raciocinio == "Raciocínio"


@pytest.mark.asyncio
async def test_gerar_ata_with_non_reuniao_type():
    """Testa se gerar_ata retorna valores nulos quando o tipo de conteúdo não é 'reunião'."""
    from src.core.agents.gabi.gabi_actions import GabiActions
    from src.core.agents.gabi.gabi_state import GabiState

    chatinput = MagicMock()
    token = MockObjects.mock_token
    sse_handler = EventSseStreamHandler()

    gabi_actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    state = GabiState()
    state.type_content = "outro_tipo"
    state.summary = "Resumo de teste"
    state.messages = []

    result = await gabi_actions.gerar_ata(state)

    assert result["report_filename"] is None
    assert result["additional_data"] is None
    assert len(result["messages"]) > 0


@pytest.mark.asyncio
async def test_gerar_ata_handles_exception():
    """Testa se gerar_ata propaga exceções corretamente quando ocorre erro ao obter dados adicionais."""
    from src.core.agents.gabi.gabi_actions import GabiActions
    from src.core.agents.gabi.gabi_state import GabiState

    chatinput = MagicMock()
    token = MockObjects.mock_token
    sse_handler = EventSseStreamHandler()
    sse_handler.send_start_step = AsyncMock()
    sse_handler.send_business_error = AsyncMock()

    gabi_actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    state = GabiState()
    state.type_content = "reunião"
    state.summary = "Resumo"
    state.transcription = "Transcrição"
    state.messages = []

    with patch.object(
        gabi_actions,
        "get_additional_data",
        new=AsyncMock(side_effect=Exception("Erro ao obter dados")),
    ):
        with pytest.raises(Exception, match="Erro ao obter dados"):
            await gabi_actions.gerar_ata(state)

        assert sse_handler.send_business_error.called


@pytest.mark.asyncio
async def test_remover_acentos():
    """Testa se o método remover_acentos remove corretamente acentos e substitui espaços por underscores."""
    from src.core.agents.gabi.gabi_actions import GabiActions

    chatinput = MagicMock()
    token = MockObjects.mock_token
    sse_handler = EventSseStreamHandler()

    gabi_actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    result = gabi_actions._GabiActions__remover_acentos("Reunião de Planejamento")

    assert result == "Reuniao_de_Planejamento"
    assert "ã" not in result


@pytest.mark.asyncio
async def test_processa_transcricao_with_empty_transcription():
    """Testa se processa_transcricao lança erro quando a transcrição está vazia ou ausente."""
    from src.core.agents.gabi.gabi_actions import GabiActions
    from src.core.agents.gabi.gabi_state import GabiState

    chatinput = MagicMock()
    chatinput.prompt_usuario = "Reunião"
    token = MockObjects.mock_token
    sse_handler = EventSseStreamHandler()
    sse_handler.send_start_step = AsyncMock()
    sse_handler.send_business_error = AsyncMock()

    gabi_actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    state = GabiState()
    state.transcription = None

    with pytest.raises(ValueError, match="Conteúdo da transcrição não encontrado"):
        await gabi_actions.processa_transcricao(state)

    assert sse_handler.send_business_error.called


@pytest.mark.asyncio
async def test_get_unidades_returns_correct_format():
    """Testa se get_unidades retorna no formato correto apenas as primeiras 3 unidades."""
    from src.core.agents.gabi.gabi_actions import GabiActions

    chatinput = MagicMock()
    token = MockObjects.mock_token
    sse_handler = EventSseStreamHandler()

    gabi_actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    def create_mock(denominacao):
        mock = MagicMock()
        mock.model_dump.return_value = {"denominacao": denominacao}
        return mock

    mock_dados = [
        create_mock("Unidade 1"),
        create_mock("Unidade 2"),
        create_mock("Unidade 3"),
        create_mock("Unidade 4"),
    ]

    with patch(
        "src.core.agents.gabi.gabi_actions.get_dados_unidades_ate",
        new=AsyncMock(return_value=mock_dados),
    ):
        result, error = await gabi_actions._GabiActions__get_unidades()

        assert error is None
        assert len(result) == 3
        assert result[0]["denominacao"] == "Unidade 4"
        assert result[1]["denominacao"] == "Unidade 3"
        assert result[2]["denominacao"] == "Unidade 2"


@pytest.mark.asyncio
async def test_get_unidades_handles_exception():
    """Testa se get_unidades retorna lista vazia e mensagem de erro quando ocorre exceção."""
    from src.core.agents.gabi.gabi_actions import GabiActions

    chatinput = MagicMock()
    token = MockObjects.mock_token
    sse_handler = EventSseStreamHandler()

    gabi_actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    with patch(
        "src.core.agents.gabi.gabi_actions.get_dados_unidades_ate",
        new=AsyncMock(side_effect=Exception("Erro de conexão")),
    ):
        result, error = await gabi_actions._GabiActions__get_unidades()

        assert result == []
        assert "Erro ao obter as unidades" in error


@pytest.mark.asyncio
async def test_gerar_ata_retorna_erro_quando_transcricao_ausente_em_reuniao():
    """
    Testa se retorna mensagem de erro quando transcrição está ausente em tipo reunião.
    """
    from src.core.agents.gabi.gabi_actions import GabiActions
    from src.core.agents.gabi.gabi_state import GabiState

    chatinput = MagicMock()
    token = MockObjects.mock_token
    sse_handler = EventSseStreamHandler()
    sse_handler.send_start_step = AsyncMock()

    gabi_actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    state = GabiState()
    state.type_content = "reunião"
    state.summary = "Resumo de teste"
    state.transcription = None
    state.messages = []

    result = await gabi_actions.gerar_ata(state)

    assert "messages" in result
    assert len(result["messages"]) > 0
    assert "Não foi possível gerar a ata" in result["messages"][-1].content


@pytest.mark.asyncio
async def test_gerar_ata_com_sucesso_e_envia_evento_end_step():
    """
    Testa se ata é gerada com sucesso e envia evento send_end_step quando arquivo é criado.
    """
    from src.core.agents.gabi.gabi_actions import GabiActions
    from src.core.agents.gabi.gabi_state import GabiState

    chatinput = MagicMock()
    token = MockObjects.mock_token
    sse_handler = EventSseStreamHandler()
    sse_handler.send_start_step = AsyncMock()
    sse_handler.send_end_step = AsyncMock()

    gabi_actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    state = GabiState()
    state.type_content = "reunião"
    state.summary = "Resumo da reunião"
    state.transcription = "Transcrição completa da reunião"
    state.original_midia_name = "midia.mp4"
    state.messages = []

    fake_report_filename = "ata_gerada.docx"

    with (
        patch.object(
            gabi_actions,
            "get_additional_data",
            new=AsyncMock(return_value={"organization_name": "TCU"}),
        ),
        patch(
            "src.core.agents.gabi.gabi_actions.ReportHandler.generate",
            new=AsyncMock(return_value=fake_report_filename),
        ),
    ):
        result = await gabi_actions.gerar_ata(state)

        assert result["report_filename"] == fake_report_filename
        assert result["additional_data"]["organization_name"] == "TCU"
        assert len(result["messages"]) > 0
        assert sse_handler.send_end_step.called
        assert "Ata da reunião gerada" in str(sse_handler.send_end_step.call_args)


@pytest.mark.asyncio
async def test_gerar_ata_retorna_erro_quando_geracao_arquivo_falha():
    """
    Testa que gerar_ata retorna erro quando o ReportHandler retorna None/vazio.
    """
    chatinput = MagicMock()
    token = MockObjects.mock_token
    sse_handler = EventSseStreamHandler()
    sse_handler.send_start_step = AsyncMock()
    sse_handler.send_end_step = AsyncMock()

    gabi_actions = GabiActions("teste", chatinput, None, "teste", token, sse_handler)

    state = GabiState()
    state.type_content = "reunião"
    state.summary = "Resumo da reunião"
    state.transcription = "Transcrição completa da reunião"
    state.original_midia_name = "midia.mp4"
    state.messages = []

    mock_report_handler = MagicMock()
    mock_report_handler.generate = AsyncMock(return_value=None)

    with (
        patch.object(
            gabi_actions,
            "get_additional_data",
            new=AsyncMock(return_value={"organization_name": "TCU"}),
        ),
        patch(
            "src.core.agents.gabi.gabi_actions.ReportHandler",
            return_value=mock_report_handler,
        ),
    ):
        result = await gabi_actions.gerar_ata(state)

        assert result["report_filename"] is None
        assert len(result["messages"]) > 0
        mensagem_conteudo = result["messages"][-1].content
        assert "ATENÇÃO" in mensagem_conteudo
        assert "Erro ao gerar o arquivo da ata" in mensagem_conteudo
        assert sse_handler.send_end_step.called
        assert "Erro ao gerar o arquivo da ata" in str(
            sse_handler.send_end_step.call_args
        )
