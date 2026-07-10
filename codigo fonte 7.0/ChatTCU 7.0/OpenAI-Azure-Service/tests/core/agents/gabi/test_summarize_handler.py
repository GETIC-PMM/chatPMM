import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.agents.gabi.summarize_handler import (
    SummarizeHandler,
    extract_participants,
    participants_list_to_string,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from tests.util.mock_objects import MockObjects

dummy_token = MockObjects.mock_token


@pytest.mark.asyncio
async def test_retorna_string_vazia_para_lista_vazia():
    """
    Retorna uma string vazia quando a lista de participantes está vazia.
    """
    participants = []
    result = await participants_list_to_string(participants)
    assert result == ""


@pytest.mark.asyncio
async def test_retorna_string_formatada_para_um_participante():
    """
    Retorna uma string formatada corretamente para um único participante.
    """
    participants = [{"name": "João", "position": "Gerente"}]
    result = await participants_list_to_string(participants)
    expected = "Nome: João, Cargo/Função: Gerente\n"
    assert result == expected


@pytest.mark.asyncio
async def test_retorna_string_formatada_para_varios_participantes():
    """
    Retorna uma string formatada corretamente para vários participantes.
    """
    participants = [
        {"name": "João", "position": "Gerente"},
        {"name": "Maria", "position": "Analista"},
        {"name": "Carlos", "position": "Desenvolvedor"},
    ]
    result = await participants_list_to_string(participants)
    expected = (
        "Nome: João, Cargo/Função: Gerente\n"
        "Nome: Maria, Cargo/Função: Analista\n"
        "Nome: Carlos, Cargo/Função: Desenvolvedor\n"
    )
    assert result == expected


@pytest.mark.asyncio
async def test_lida_com_participante_sem_nome_ou_cargo():
    """
    Lida com participantes que não possuem nome ou cargo.
    """
    participants = [
        {"name": "João", "position": "Gerente"},
        {"name": None, "position": "Analista"},
        {"name": "Carlos", "position": None},
    ]
    result = await participants_list_to_string(participants)
    expected = (
        "Nome: João, Cargo/Função: Gerente\n"
        "Nome: None, Cargo/Função: Analista\n"
        "Nome: Carlos, Cargo/Função: None\n"
    )
    assert result == expected


@pytest.mark.asyncio
async def test_retorna_resultado_com_participantes_extraidos():
    """
    Valida o caminho feliz da função extract_participants, retornando
    a lista formatada dos participantes.
    """
    transcription_text = "Transcrição exemplo"
    dummy_token = MockObjects.mock_token

    fake_prompt = "Prompt de reunião: "
    fake_prompts_and_functions = [{"prompt": fake_prompt, "function": "dummy"}]

    fake_message = [{"role": "user", "content": fake_prompt + transcription_text + "'"}]
    fake_participants = [{"name": "Alice", "position": "Desenvolvedora"}]
    fake_function_call = MagicMock()
    fake_function_call.arguments = json.dumps({"participants": fake_participants})
    fake_choice = MagicMock()
    fake_choice.message.function_call = fake_function_call
    fake_response = MagicMock()
    fake_response.choices = [fake_choice]

    # Patch PromptGenerator.get_prompts_and_functions, create_chat_messages e ModelFactory.get_generic_azure_openai_model
    with (
        patch(
            "src.core.agents.gabi.summarize_handler.PromptGenerator"
        ) as mock_prompt_generator,
        patch(
            "src.core.agents.gabi.summarize_handler.create_chat_messages",
            new=AsyncMock(return_value=fake_message),
        ),
        patch(
            "src.core.agents.gabi.summarize_handler.ModelFactory"
        ) as mock_model_factory,
        patch(
            "src.core.agents.gabi.summarize_handler.participants_list_to_string",
            new=AsyncMock(side_effect=participants_list_to_string),
        ),
    ):
        mock_prompt_generator.return_value.get_prompts_and_functions.return_value = (
            fake_prompts_and_functions
        )

        fake_llm = MagicMock()
        fake_llm.chat.completions.create = AsyncMock(return_value=fake_response)
        mock_model_factory.get_generic_azure_openai_model.return_value = fake_llm

        result = await extract_participants(transcription_text, dummy_token)

        expected_lista = "Nome: Alice, Cargo/Função: Desenvolvedora\n"
        assert result == "#### Participantes\n" + expected_lista


@pytest.mark.asyncio
async def test_retorna_mensagem_de_erro_quando_exception_ocorre_em_extract_participants():
    """
    Valida o tratamento de exceção da função extract_participants, retornando a
    mensagem de erro esperada em caso de falha na chamada do modelo.
    """
    transcription_text = "Transcrição exemplo"
    dummy_token = MockObjects.mock_token

    fake_prompt = "Prompt de reunião: "
    fake_prompts_and_functions = [{"prompt": fake_prompt, "function": "dummy"}]
    fake_message = [{"role": "user", "content": fake_prompt + transcription_text + "'"}]

    with (
        patch(
            "src.core.agents.gabi.summarize_handler.PromptGenerator"
        ) as mock_prompt_generator,
        patch(
            "src.core.agents.gabi.summarize_handler.create_chat_messages",
            new=AsyncMock(return_value=fake_message),
        ),
        patch(
            "src.core.agents.gabi.summarize_handler.ModelFactory"
        ) as mock_model_factory,
    ):
        mock_prompt_generator.return_value.get_prompts_and_functions.return_value = (
            fake_prompts_and_functions
        )

        fake_llm = MagicMock()
        # Força a exceção na chamada da API
        fake_llm.chat.completions.create = AsyncMock(
            side_effect=Exception("Erro simulado")
        )
        mock_model_factory.get_generic_azure_openai_model.return_value = fake_llm

        result = await extract_participants(transcription_text, dummy_token)
        assert "Erro ao extrair participantes: Erro simulado" in result


@pytest.mark.asyncio
async def test_process_prompt_exception():
    """
    Testa __process_prompt tratando a exceção durante a chamada ao modelo.
    Força a ocorrência de exceção e valida a mensagem de erro retornada.
    """
    sse_handler = EventSseStreamHandler()
    handler = SummarizeHandler(sse_handler, "teste")
    pf = {
        "prompt": "Erro: ",
        "function": "non_existent_function",
        "msg-start-node": "start",
        "stage": "stage",
        "msg-end-node": "end",
    }
    message = "Texto"
    previous_response = "Anterior"

    with (
        patch(
            "src.core.agents.gabi.summarize_handler.create_chat_messages_social_media",
            new=AsyncMock(return_value=[{"role": "user", "content": message}]),
        ),
        patch(
            "src.core.agents.gabi.summarize_handler.ModelFactory.get_model",
            side_effect=Exception("Erro simulado"),
        ),
    ):
        result = await handler._SummarizeHandler__process_prompt(
            pf, message, dummy_token, False, previous_response
        )
        assert "Erro ao sumarizar com o prompt" in result


@pytest.mark.asyncio
async def test_summarize_transcription():
    """
    Testa o método summarize_transcription, verificando se o resumo combinado
    é retornado ao invocar a lógica interna (__gabi_summ).
    """
    sse_handler = EventSseStreamHandler()
    handler = SummarizeHandler(sse_handler, "teste")

    transcription_text = "Transcrição de teste"
    tipo_conteudo = "teste"

    with patch.object(
        handler,
        "_SummarizeHandler__gabi_summ",
        new=AsyncMock(return_value="sumário combinado"),
    ):
        result = await handler.summarize_transcription(
            transcription_text, dummy_token, tipo_conteudo
        )
        assert result == "sumário combinado"
