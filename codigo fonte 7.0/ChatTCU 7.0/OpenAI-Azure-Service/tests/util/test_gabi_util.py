import io
from unittest.mock import Mock, patch

import pytest

from src.util.gabi_util import (
    calculate_file_size,
    create_chat_messages,
    create_chat_messages_social_media,
    format_general_platform_style_captions,
    format_teams_transcription,
    format_time_unit,
    format_youtube_style_captions,
    name_file,
    truncate_message_to_token_limit,
)


class TestFormatTimeUnit:
    """Testes para a função format_time_unit"""

    @pytest.mark.asyncio
    async def test_format_time_unit_seconds_zero(self):
        """Testa formatação de 0 segundos"""
        resultado = await format_time_unit(0, "seconds")
        assert resultado == "00:00:00.000"

    @pytest.mark.asyncio
    async def test_format_time_unit_seconds_simple(self):
        """Testa formatação de segundos simples (45 segundos)"""
        resultado = await format_time_unit(45, "seconds")
        assert resultado == "00:00:45.000"

    @pytest.mark.asyncio
    async def test_format_time_unit_seconds_with_minutes(self):
        """Testa formatação de segundos com minutos (90 segundos = 1:30)"""
        resultado = await format_time_unit(90, "seconds")
        assert resultado == "00:01:30.000"

    @pytest.mark.asyncio
    async def test_format_time_unit_seconds_with_hours(self):
        """Testa formatação de segundos com horas (3661 segundos = 1:01:01)"""
        resultado = await format_time_unit(3661, "seconds")
        assert resultado == "01:01:01.000"

    @pytest.mark.asyncio
    async def test_format_time_unit_seconds_float(self):
        """Testa formatação de segundos com decimais (1.5 segundos)"""
        resultado = await format_time_unit(1.5, "seconds")
        assert resultado == "00:00:01.500"

    @pytest.mark.asyncio
    async def test_format_time_unit_milliseconds_zero(self):
        """Testa formatação de 0 milissegundos"""
        resultado = await format_time_unit(0, "milliseconds")
        assert resultado == "00:00:00.000"

    @pytest.mark.asyncio
    async def test_format_time_unit_milliseconds_simple(self):
        """Testa formatação de milissegundos simples (1500ms = 1.5s)"""
        resultado = await format_time_unit(1500, "milliseconds")
        assert resultado == "00:00:01.500"

    @pytest.mark.asyncio
    async def test_format_time_unit_milliseconds_with_minutes(self):
        """Testa formatação de milissegundos com minutos (90000ms = 1:30)"""
        resultado = await format_time_unit(90000, "milliseconds")
        assert resultado == "00:01:30.000"

    @pytest.mark.asyncio
    async def test_format_time_unit_milliseconds_complex(self):
        """Testa formatação de milissegundos complexo (3661234ms = 1:01:01.234)"""
        resultado = await format_time_unit(3661234, "milliseconds")
        assert resultado == "01:01:01.234"

    @pytest.mark.asyncio
    async def test_format_time_unit_default_unit(self):
        """Testa formatação com unidade padrão (seconds)"""
        resultado = await format_time_unit(60)
        assert resultado == "00:01:00.000"


class TestFormatYoutubeStyleCaptions:
    """Testes para a função format_youtube_style_captions"""

    @pytest.mark.asyncio
    async def test_format_youtube_style_captions_empty(self):
        """Testa formatação com conteúdo JSON vazio"""
        json_content = {"events": []}
        formatted, text_only = await format_youtube_style_captions(json_content)
        assert formatted == ""
        assert text_only == ""

    @pytest.mark.asyncio
    async def test_format_youtube_style_captions_single_event(self):
        """Testa formatação com um único evento"""
        json_content = {
            "events": [
                {
                    "tStartMs": 1000,
                    "dDurationMs": 2000,
                    "segs": [{"utf8": "Olá mundo"}],
                }
            ]
        }
        formatted, text_only = await format_youtube_style_captions(json_content)
        assert "[00:00:01.000] --> [00:00:03.000]:  Olá mundo" in formatted
        assert text_only == "Olá mundo"

    @pytest.mark.asyncio
    async def test_format_youtube_style_captions_multiple_events(self):
        """Testa formatação com múltiplos eventos"""
        json_content = {
            "events": [
                {
                    "tStartMs": 0,
                    "dDurationMs": 1000,
                    "segs": [{"utf8": "Primeira"}],
                },
                {
                    "tStartMs": 1000,
                    "dDurationMs": 1500,
                    "segs": [{"utf8": "Segunda"}],
                },
            ]
        }
        formatted, text_only = await format_youtube_style_captions(json_content)
        assert "[00:00:00.000] --> [00:00:01.000]:  Primeira" in formatted
        assert "[00:00:01.000] --> [00:00:02.500]:  Segunda" in formatted
        assert "Primeira\nSegunda" == text_only

    @pytest.mark.asyncio
    async def test_format_youtube_style_captions_multiple_segments(self):
        """Testa formatação com múltiplos segmentos em um evento"""
        json_content = {
            "events": [
                {
                    "tStartMs": 1000,
                    "dDurationMs": 2000,
                    "segs": [
                        {"utf8": "Olá"},
                        {"utf8": "mundo"},
                    ],
                }
            ]
        }
        formatted, text_only = await format_youtube_style_captions(json_content)
        # Os segmentos são unidos com espaço
        assert "Olá mundo" in formatted
        assert text_only == "Olá mundo"

    @pytest.mark.asyncio
    async def test_format_youtube_style_captions_empty_segments(self):
        """Testa formatação ignorando segmentos vazios"""
        json_content = {
            "events": [
                {
                    "tStartMs": 1000,
                    "dDurationMs": 2000,
                    "segs": [
                        {"utf8": "Olá"},
                        {"utf8": "  "},
                        {"utf8": ""},
                        {"utf8": "mundo"},
                    ],
                }
            ]
        }
        formatted, text_only = await format_youtube_style_captions(json_content)
        assert "Olá mundo" in formatted

    @pytest.mark.asyncio
    async def test_format_youtube_style_captions_no_duration(self):
        """Testa formatação quando dDurationMs está ausente"""
        json_content = {
            "events": [
                {
                    "tStartMs": 1000,
                    "segs": [{"utf8": "Sem duração"}],
                }
            ]
        }
        formatted, text_only = await format_youtube_style_captions(json_content)
        assert "[00:00:01.000] --> [00:00:01.000]:  Sem duração" in formatted


class TestFormatGeneralPlatformStyleCaptions:
    """Testes para a função format_general_platform_style_captions"""

    @pytest.mark.asyncio
    async def test_format_general_platform_style_captions_single_segment(self):
        """Testa formatação com um único segmento"""
        # Mock transcript object
        transcript = Mock()
        transcript.segments = [{"start": 0, "end": 5, "text": " Olá mundo"}]
        transcript.text = "Olá mundo"

        formatted, text = await format_general_platform_style_captions(
            transcript, duration=10
        )

        assert "[00:00:00.000] --> [00:00:10.000]:  Olá mundo" in formatted
        assert text == "Olá mundo"

    @pytest.mark.asyncio
    async def test_format_general_platform_style_captions_multiple_segments(self):
        """Testa formatação com múltiplos segmentos"""
        transcript = Mock()
        transcript.segments = [
            {"start": 0, "end": 5, "text": " Primeiro"},
            {"start": 5, "end": 10, "text": " Segundo"},
            {"start": 10, "end": 15, "text": " Terceiro"},
        ]
        transcript.text = "Primeiro Segundo Terceiro"

        formatted, text = await format_general_platform_style_captions(
            transcript, duration=20
        )

        assert "[00:00:00.000] --> [00:00:05.000]:  Primeiro" in formatted
        assert "[00:00:05.000] --> [00:00:10.000]:  Segundo" in formatted
        assert "[00:00:10.000] --> [00:00:20.000]:  Terceiro" in formatted

    @pytest.mark.asyncio
    async def test_format_general_platform_style_captions_with_start_time(self):
        """Testa formatação com tempo de início ajustado"""
        transcript = Mock()
        transcript.segments = [
            {"start": 0, "end": 5, "text": " Primeiro"},
            {"start": 5, "end": 10, "text": " Segundo"},
        ]
        transcript.text = "Primeiro Segundo"

        formatted, text = await format_general_platform_style_captions(
            transcript, duration=10, start_time=60
        )

        # Com start_time=60, os timestamps devem ser ajustados
        assert "[00:01:00.000] --> [00:01:05.000]:  Primeiro" in formatted
        assert "[00:01:05.000] --> [00:01:10.000]:  Segundo" in formatted

    @pytest.mark.asyncio
    async def test_format_general_platform_style_captions_last_segment_uses_duration(
        self,
    ):
        """Testa que o último segmento usa o parâmetro duration como end time"""
        transcript = Mock()
        transcript.segments = [
            {"start": 0, "end": 5, "text": " Primeiro"},
            {"start": 5, "end": 8, "text": " Último"},
        ]
        transcript.text = "Primeiro Último"

        formatted, text = await format_general_platform_style_captions(
            transcript, duration=15
        )

        # O último segmento deve ir até duration (15s), não até 8s
        assert "[00:00:05.000] --> [00:00:15.000]:  Último" in formatted


class TestFormatTeamsTranscription:
    """Testes para a função format_teams_transcription"""

    @pytest.mark.asyncio
    async def test_format_teams_transcription_empty(self):
        """Testa formatação de transcrição vazia"""
        resultado = await format_teams_transcription("")
        assert resultado == ""

    @pytest.mark.asyncio
    async def test_format_teams_transcription_single_timestamp(self):
        """Testa remoção de um único timestamp"""
        transcription = "0:00:01.000 --> 0:00:05.000\nOlá mundo"
        resultado = await format_teams_transcription(transcription)
        assert "0:00:01.000 --> 0:00:05.000" not in resultado
        assert "Olá mundo" in resultado

    @pytest.mark.asyncio
    async def test_format_teams_transcription_multiple_timestamps(self):
        """Testa remoção de múltiplos timestamps"""
        transcription = (
            "0:00:01.000 --> 0:00:05.000\nPrimeira linha\n"
            "0:00:05.100 --> 0:00:10.500\nSegunda linha"
        )
        resultado = await format_teams_transcription(transcription)
        assert "0:00:01.000 --> 0:00:05.000" not in resultado
        assert "0:00:05.100 --> 0:00:10.500" not in resultado
        assert "Primeira linha" in resultado
        assert "Segunda linha" in resultado

    @pytest.mark.asyncio
    async def test_format_teams_transcription_removes_extra_whitespace(self):
        """Testa remoção de espaços em branco extras"""
        transcription = (
            "0:00:01.000 --> 0:00:05.000\n\n\nPrimeira linha\n\n\nSegunda linha"
        )
        resultado = await format_teams_transcription(transcription)
        # Deve remover múltiplas linhas em branco consecutivas
        assert "\n\n\n" not in resultado

    @pytest.mark.asyncio
    async def test_format_teams_transcription_different_timestamp_formats(self):
        """Testa remoção de diferentes formatos de timestamp"""
        transcription = (
            "0:00:01.000 --> 0:00:05.000\nFormato 1\n"
            "00:05:30.123 --> 00:10:45.678\nFormato 2\n"
            "1:23:45.999 --> 2:34:56.111\nFormato 3"
        )
        resultado = await format_teams_transcription(transcription)
        assert "-->" not in resultado
        assert "Formato 1" in resultado
        assert "Formato 2" in resultado
        assert "Formato 3" in resultado


class TestCalculateFileSize:
    """Testes para a função calculate_file_size"""

    @pytest.mark.asyncio
    async def test_calculate_file_size_empty(self):
        """Testa cálculo de tamanho de arquivo vazio"""
        data = io.BytesIO(b"")
        tamanho = await calculate_file_size(data)
        assert tamanho == 0
        # Verifica que o ponteiro foi resetado para o início
        assert data.tell() == 0

    @pytest.mark.asyncio
    async def test_calculate_file_size_small_file(self):
        """Testa cálculo de tamanho de arquivo pequeno"""
        content = "Olá mundo!".encode("utf-8")
        data = io.BytesIO(content)
        tamanho = await calculate_file_size(data)
        assert tamanho == len(content)
        assert data.tell() == 0

    @pytest.mark.asyncio
    async def test_calculate_file_size_large_file(self):
        """Testa cálculo de tamanho de arquivo grande"""
        content = b"X" * 1024 * 1024  # 1 MB
        data = io.BytesIO(content)
        tamanho = await calculate_file_size(data)
        assert tamanho == 1024 * 1024
        assert data.tell() == 0

    @pytest.mark.asyncio
    async def test_calculate_file_size_resets_position(self):
        """Testa que a posição do ponteiro é resetada após cálculo"""
        data = io.BytesIO("Conteúdo de teste".encode("utf-8"))
        # Move o ponteiro para o meio do arquivo
        data.seek(5)
        tamanho = await calculate_file_size(data)
        # Deve retornar o tamanho total, não a partir da posição 5
        assert tamanho > 5
        # E resetar o ponteiro para o início
        assert data.tell() == 0


class TestNameFile:
    """Testes para a função name_file"""

    @pytest.mark.asyncio
    async def test_name_file_default_extension(self):
        """Testa nomeação de arquivo com extensão padrão (.txt)"""
        resultado = await name_file("documento.pdf", "transcricao")
        assert resultado == "documento-transcricao.txt"

    @pytest.mark.asyncio
    async def test_name_file_custom_extension(self):
        """Testa nomeação de arquivo com extensão customizada"""
        resultado = await name_file("video.mp4", "legendas", ".srt")
        assert resultado == "video-legendas.srt"

    @pytest.mark.asyncio
    async def test_name_file_multiple_dots_in_name(self):
        """Testa nomeação com múltiplos pontos no nome original"""
        resultado = await name_file("arquivo.backup.old.pdf", "novo")
        assert resultado == "arquivo-novo.txt"

    @pytest.mark.asyncio
    async def test_name_file_no_extension_in_original(self):
        """Testa nomeação quando arquivo original não tem extensão"""
        resultado = await name_file("documento", "processado", ".json")
        assert resultado == "documento-processado.json"

    @pytest.mark.asyncio
    async def test_name_file_empty_description(self):
        """Testa nomeação com descrição vazia"""
        resultado = await name_file("teste.pdf", "")
        assert resultado == "teste-.txt"


class TestTruncateMessageToTokenLimit:
    """Testes para a função truncate_message_to_token_limit"""

    @pytest.mark.asyncio
    async def test_truncate_message_short_message(self):
        """Testa mensagem curta que não precisa ser truncada"""
        message = "Mensagem curta de teste"
        truncated, was_truncated, warning = await truncate_message_to_token_limit(
            message
        )
        assert truncated == message
        assert was_truncated is False
        assert "did not exceed" in warning

    @pytest.mark.asyncio
    async def test_truncate_message_empty_message(self):
        """Testa truncamento de mensagem vazia"""
        message = ""
        truncated, was_truncated, warning = await truncate_message_to_token_limit(
            message
        )
        assert truncated == ""
        assert was_truncated is False

    @pytest.mark.asyncio
    @patch("src.util.gabi_util.sleep")
    async def test_truncate_message_sleep_called_for_large_limit(self, mock_sleep):
        """Testa que sleep é chamado quando token_limit é grande"""
        # Modelo com limite alto que deve acionar sleep
        modelo_grande = {
            "max_tokens": 100000,
            "deployment_name": "gpt-4",
        }
        message = "x" * 10000
        await truncate_message_to_token_limit(message, modelo=modelo_grande)
        # Se token_limit > 50% do max_tokens, deve chamar sleep(15)
        mock_sleep.assert_called_once_with(15)


class TestCreateChatMessages:
    """Testes para a função create_chat_messages"""

    @pytest.mark.asyncio
    async def test_create_chat_messages_structure(self):
        """Testa estrutura das mensagens de chat criadas"""
        content = "Conteúdo de teste para transcrição"
        messages = await create_chat_messages(content)

        assert isinstance(messages, list)
        assert len(messages) == 4

        # Verifica mensagem do sistema
        assert messages[0]["role"] == "system"
        assert "assessor" in messages[0]["content"]

        # Verifica primeira mensagem do usuário
        assert messages[1]["role"] == "user"
        assert "transcrição" in messages[1]["content"]

        # Verifica mensagem do assistente
        assert messages[2]["role"] == "assistant"
        assert "Obrigado" in messages[2]["content"]

        # Verifica última mensagem do usuário com conteúdo
        assert messages[3]["role"] == "user"
        assert messages[3]["content"] == content

    @pytest.mark.asyncio
    async def test_create_chat_messages_empty_content(self):
        """Testa criação de mensagens com conteúdo vazio"""
        messages = await create_chat_messages("")
        assert len(messages) == 4
        assert messages[3]["content"] == ""


class TestCreateChatMessagesSocialMedia:
    """Testes para a função create_chat_messages_social_media"""

    @pytest.mark.asyncio
    async def test_create_chat_messages_social_media_structure(self):
        """Testa estrutura das mensagens para redes sociais"""
        content = "Conteúdo de teste para transcrição"
        messages = await create_chat_messages_social_media(content)

        assert isinstance(messages, list)
        assert len(messages) == 5

        # Verifica mensagem do sistema
        assert messages[0]["role"] == "system"
        assert "assessor" in messages[0]["content"]

        # Verifica primeira mensagem do usuário
        assert messages[1]["role"] == "user"
        assert "transcrição" in messages[1]["content"]

        # Verifica mensagem do assistente
        assert messages[2]["role"] == "assistant"
        assert "Obrigado" in messages[2]["content"]

        # Verifica mensagem do sistema com dicionário
        assert messages[3]["role"] == "system"
        # DICIONARIO_MINISTROS deve estar presente

        # Verifica última mensagem do usuário com conteúdo
        assert messages[4]["role"] == "user"
        assert messages[4]["content"] == content

    @pytest.mark.asyncio
    async def test_create_chat_messages_social_media_empty_content(self):
        """Testa criação de mensagens para redes sociais com conteúdo vazio"""
        messages = await create_chat_messages_social_media("")
        assert len(messages) == 5
        assert messages[4]["content"] == ""

    @pytest.mark.asyncio
    @patch("src.util.gabi_util.DICIONARIO_MINISTROS", "Dicionário de ministros mock")
    async def test_create_chat_messages_social_media_includes_dictionary(self):
        """Testa que o dicionário de ministros é incluído nas mensagens"""
        content = "Teste"
        messages = await create_chat_messages_social_media(content)
        assert messages[3]["role"] == "system"
        assert "Dicionário de ministros mock" in messages[3]["content"]
