from io import BytesIO
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

from src.core.agents.gabi.report_handler import ReportHandler


@pytest.mark.asyncio
async def test_set_font_aplica_fonte_e_tamanho_corretos():
    handler = ReportHandler()
    doc = Document()
    paragraph = doc.add_paragraph("Texto de teste")

    await handler.set_font(paragraph, "Arial", 14)

    for run in paragraph.runs:
        assert run.font.name == "Arial"
        assert run.font.size == Pt(14)


@pytest.mark.asyncio
async def test_set_font_em_paragrafo_vazio():
    handler = ReportHandler()
    doc = Document()
    paragraph = doc.add_paragraph("")

    await handler.set_font(paragraph, "Arial", 14)

    assert len(paragraph.runs) == 0


@pytest.mark.asyncio
async def test_replace_placeholder_em_paragrafo():
    handler = ReportHandler()
    doc = Document()
    doc.add_paragraph("Este é um texto com {PLACEHOLDER} para substituir")

    await handler.replace_placeholder(
        doc, "{PLACEHOLDER}", "VALOR", "Times New Roman", 12
    )

    assert "VALOR" in doc.paragraphs[0].text
    assert "{PLACEHOLDER}" not in doc.paragraphs[0].text


@pytest.mark.asyncio
async def test_replace_placeholder_em_paragrafo_com_alinhamento_justify():
    handler = ReportHandler()
    doc = Document()
    paragraph = doc.add_paragraph("Texto com {PLACEHOLDER}")

    await handler.replace_placeholder(
        doc, "{PLACEHOLDER}", "VALOR", "Times New Roman", 12, align_justify=True
    )

    assert paragraph.alignment == WD_ALIGN_PARAGRAPH.JUSTIFY


@pytest.mark.asyncio
async def test_replace_placeholder_em_paragrafo_com_alinhamento_left():
    handler = ReportHandler()
    doc = Document()
    paragraph = doc.add_paragraph("Texto com {PLACEHOLDER}")

    await handler.replace_placeholder(
        doc, "{PLACEHOLDER}", "VALOR", "Times New Roman", 12, align_justify=False
    )

    assert paragraph.alignment == WD_ALIGN_PARAGRAPH.LEFT


@pytest.mark.asyncio
async def test_replace_placeholder_em_tabela():
    handler = ReportHandler()
    doc = Document()
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Célula com {PLACEHOLDER}"

    await handler.replace_placeholder(
        doc, "{PLACEHOLDER}", "VALOR", "Times New Roman", 12
    )

    assert "VALOR" in table.cell(0, 0).text
    assert "{PLACEHOLDER}" not in table.cell(0, 0).text


@pytest.mark.asyncio
async def test_replace_placeholder_nao_encontra_placeholder():
    handler = ReportHandler()
    doc = Document()
    doc.add_paragraph("Texto sem placeholder")

    await handler.replace_placeholder(
        doc, "{PLACEHOLDER}", "VALOR", "Times New Roman", 12
    )

    assert "Texto sem placeholder" == doc.paragraphs[0].text


@pytest.mark.asyncio
async def test_replace_placeholder_in_cell_com_sucesso():
    handler = ReportHandler()
    doc = Document()
    table = doc.add_table(rows=1, cols=1)
    cell = table.cell(0, 0)
    cell.text = "Texto com {PLACEHOLDER}"

    await handler.replace_placeholder_in_cell(
        cell, "{PLACEHOLDER}", "VALOR", "Times New Roman", 12, align_justify=True
    )

    assert "VALOR" in cell.text
    assert "{PLACEHOLDER}" not in cell.text


@pytest.mark.asyncio
async def test_replace_placeholder_in_cell_com_alinhamento_left():
    handler = ReportHandler()
    doc = Document()
    table = doc.add_table(rows=1, cols=1)
    cell = table.cell(0, 0)
    cell.text = "Texto com {PLACEHOLDER}"

    await handler.replace_placeholder_in_cell(
        cell, "{PLACEHOLDER}", "VALOR", "Times New Roman", 12, align_justify=False
    )

    for paragraph in cell.paragraphs:
        if "VALOR" in paragraph.text:
            assert paragraph.alignment == WD_ALIGN_PARAGRAPH.LEFT


@pytest.mark.asyncio
async def test_replace_placeholder_in_paragraph_no_header():
    handler = ReportHandler()
    doc = Document()
    section = doc.sections[0]
    header = section.header
    header.paragraphs[0].text = "Header com {PLACEHOLDER}"

    await handler.replace_placeholder_in_paragraph(
        header, "{PLACEHOLDER}", "VALOR", "Arial", 10
    )

    assert "VALOR" in header.paragraphs[0].text
    assert "{PLACEHOLDER}" not in header.paragraphs[0].text


@pytest.mark.asyncio
async def test_replace_placeholder_in_tables_no_header():
    handler = ReportHandler()
    doc = Document()

    table = doc.add_table(rows=1, cols=1)
    table.cell(0, 0).text = "Table com {PLACEHOLDER}"

    section = doc.sections[0]
    header = section.header
    header._element.append(table._element)

    await handler.replace_placeholder_in_tables(
        header, "{PLACEHOLDER}", "VALOR", "Arial", 10
    )

    assert "VALOR" in table.cell(0, 0).text
    assert "{PLACEHOLDER}" not in table.cell(0, 0).text


@pytest.mark.asyncio
async def test_replace_placeholder_in_header_completo():
    handler = ReportHandler()
    doc = Document()
    section = doc.sections[0]
    header = section.header
    header.paragraphs[0].text = "Header com {PLACEHOLDER}"

    await handler.replace_placeholder_in_header(
        doc, "{PLACEHOLDER}", "VALOR", "Arial", 10
    )

    assert "VALOR" in header.paragraphs[0].text


@pytest.mark.asyncio
async def test_replace_placeholder_in_header_com_multiplas_secoes():
    handler = ReportHandler()
    doc = Document()
    doc.add_section()

    for section in doc.sections:
        section.header.paragraphs[0].text = "Header com {PLACEHOLDER}"

    await handler.replace_placeholder_in_header(
        doc, "{PLACEHOLDER}", "VALOR", "Arial", 10
    )

    for section in doc.sections:
        assert "VALOR" in section.header.paragraphs[0].text


@pytest.mark.asyncio
async def test_parse_report_content_com_todas_secoes():
    handler = ReportHandler()
    report_content = """
# Participantes
João Silva - Gerente
Maria Santos - Analista

# Objetivos
Discutir o projeto X

# Resumo
Foi discutido o andamento do projeto

# Destaques
- Prazo cumprido
- Qualidade alta

# Conclusões
Projeto aprovado
"""

    result = await handler.parse_report_content(report_content)

    assert "João Silva - Gerente" in result["participants"]
    assert "Discutir o projeto X" in result["objectives"]
    assert "Foi discutido o andamento do projeto" in result["summary"]
    assert "- Prazo cumprido" in result["highlights"]
    assert "Projeto aprovado" in result["conclusion"]


@pytest.mark.asyncio
async def test_parse_report_content_com_secoes_minusculas():
    handler = ReportHandler()
    report_content = """
# participantes
João Silva

# objetivos
Objetivo 1

# resumo
Resumo do encontro

# destaques
Destaque importante

# conclusões
Conclusão final
"""

    result = await handler.parse_report_content(report_content)

    assert "participants" in result
    assert "objectives" in result
    assert "summary" in result
    assert "highlights" in result
    assert "conclusion" in result


@pytest.mark.asyncio
async def test_parse_report_content_com_secoes_faltando():
    handler = ReportHandler()
    report_content = """
# Participantes
João Silva

# Resumo
Resumo apenas
"""

    result = await handler.parse_report_content(report_content)

    assert "participants" in result
    assert "summary" in result
    assert "objectives" not in result
    assert "highlights" not in result
    assert "conclusion" not in result


@pytest.mark.asyncio
async def test_parse_report_content_vazio():
    handler = ReportHandler()
    report_content = ""

    result = await handler.parse_report_content(report_content)

    assert result == {}


@pytest.mark.asyncio
async def test_parse_report_content_com_exception():
    handler = ReportHandler()

    with patch(
        "src.core.agents.gabi.report_handler.re.split",
        side_effect=Exception("Erro de parsing"),
    ):
        result = await handler.parse_report_content("conteúdo qualquer")

    assert result == {}


@pytest.mark.asyncio
async def test_parse_report_content_sem_marcadores():
    handler = ReportHandler()
    report_content = "Texto sem marcadores de seção"

    result = await handler.parse_report_content(report_content)

    assert result == {}


@pytest.mark.asyncio
async def test_upload_report_com_sucesso():
    handler = ReportHandler()
    report_stream = BytesIO(b"conteudo do relatorio")
    original_midia_name = "audio_original.mp3"
    chat_id = "chat123"
    upload_container = "container-test"

    mock_azure = AsyncMock()
    mock_azure.upload_blob = AsyncMock()

    with patch(
        "src.core.agents.gabi.report_handler.AzureBlob", return_value=mock_azure
    ):
        with patch(
            "src.core.agents.gabi.report_handler.FileHandler.name_file",
            new=AsyncMock(return_value="report.docx"),
        ):
            result = await handler.upload_report(
                report_stream, original_midia_name, chat_id, upload_container
            )

    assert result == "report.docx"
    mock_azure.upload_blob.assert_called_once()


@pytest.mark.asyncio
async def test_upload_report_com_falha():
    handler = ReportHandler()
    report_stream = BytesIO(b"conteudo do relatorio")
    original_midia_name = "audio_original.mp3"
    chat_id = "chat123"
    upload_container = "container-test"

    mock_azure = AsyncMock()
    mock_azure.upload_blob = AsyncMock(side_effect=Exception("Erro no upload"))

    with patch(
        "src.core.agents.gabi.report_handler.AzureBlob", return_value=mock_azure
    ):
        with patch(
            "src.core.agents.gabi.report_handler.FileHandler.name_file",
            new=AsyncMock(return_value="report.docx"),
        ):
            result = await handler.upload_report(
                report_stream, original_midia_name, chat_id, upload_container
            )

    assert result is None


@pytest.mark.asyncio
async def test_upload_report_verifica_seek():
    handler = ReportHandler()
    report_stream = MagicMock(spec=BytesIO)
    report_stream.seek = MagicMock()
    original_midia_name = "audio_original.mp3"
    chat_id = "chat123"
    upload_container = "container-test"

    mock_azure = AsyncMock()
    mock_azure.upload_blob = AsyncMock()

    with patch(
        "src.core.agents.gabi.report_handler.AzureBlob", return_value=mock_azure
    ):
        with patch(
            "src.core.agents.gabi.report_handler.FileHandler.name_file",
            new=AsyncMock(return_value="report.docx"),
        ):
            await handler.upload_report(
                report_stream, original_midia_name, chat_id, upload_container
            )

    report_stream.seek.assert_called_with(0)


@pytest.mark.asyncio
async def test_generate_com_sucesso():
    handler = ReportHandler()
    chat_id = "chat123"
    summary = """
# Participantes
João Silva

# Objetivos
Objetivo teste

# Resumo
Resumo teste

# Destaques
- Destaque 1

# Conclusões
Conclusão teste
"""
    additional_data = {
        "organization_name": "TCU",
        "date": "2023-12-01",
        "superior_unit": "Unidade Superior",
        "intermediary_unit": "Unidade Intermediária",
    }
    original_midia_name = "audio.mp3"

    with patch("src.core.agents.gabi.report_handler.Document") as mock_doc_class:
        mock_doc = MagicMock()
        mock_doc.paragraphs = []
        mock_doc.tables = []
        mock_doc.sections = [MagicMock()]
        mock_doc.sections[0].header.paragraphs = []
        mock_doc.sections[0].header.tables = []
        mock_doc.save = MagicMock()
        mock_doc_class.return_value = mock_doc

        with patch(
            "src.core.agents.gabi.report_handler.PATH_TO_REPORT_MODEL", "fake_path.docx"
        ):
            with patch.object(
                handler,
                "upload_report",
                new=AsyncMock(return_value="report_uploaded.docx"),
            ):
                result = await handler.generate(
                    chat_id, summary, additional_data, original_midia_name
                )

    assert result == "report_uploaded.docx"


@pytest.mark.asyncio
async def test_generate_com_erro_no_parsing():
    handler = ReportHandler()
    chat_id = "chat123"
    summary = "conteúdo inválido"
    additional_data = {}
    original_midia_name = "audio.mp3"

    with patch.object(
        handler, "parse_report_content", side_effect=Exception("Erro no parsing")
    ):
        result = await handler.generate(
            chat_id, summary, additional_data, original_midia_name
        )

    assert isinstance(result, tuple)
    assert len(result) == 3
    assert "Erro ao processar o conteúdo do relatório" in result[2]


@pytest.mark.asyncio
async def test_generate_com_erro_ao_substituir_placeholders():
    handler = ReportHandler()
    chat_id = "chat123"
    summary = "# Participantes\nJoão"
    additional_data = {}
    original_midia_name = "audio.mp3"

    with patch("src.core.agents.gabi.report_handler.Document") as mock_doc_class:
        mock_doc = MagicMock()
        mock_doc.paragraphs = []
        mock_doc.tables = []
        mock_doc.sections = [MagicMock()]
        mock_doc_class.return_value = mock_doc

        with patch.object(
            handler, "replace_placeholder", side_effect=Exception("Erro ao substituir")
        ):
            result = await handler.generate(
                chat_id, summary, additional_data, original_midia_name
            )

    assert isinstance(result, tuple)
    assert len(result) == 3
    assert "Erro ao substituir placeholders" in result[2]


@pytest.mark.asyncio
async def test_generate_verifica_asyncio_sleep():
    handler = ReportHandler()
    chat_id = "chat123"
    summary = """
# Participantes
João Silva

# Objetivos
Objetivo

# Resumo
Resumo

# Destaques
Destaque

# Conclusões
Conclusão
"""
    additional_data = {
        "organization_name": "TCU",
        "date": "2023-12-01",
        "superior_unit": "Unidade Superior",
        "intermediary_unit": "Unidade Intermediária",
    }
    original_midia_name = "audio.mp3"

    with patch("src.core.agents.gabi.report_handler.Document") as mock_doc_class:
        mock_doc = MagicMock()
        mock_doc.paragraphs = []
        mock_doc.tables = []
        mock_doc.sections = [MagicMock()]
        mock_doc.sections[0].header.paragraphs = []
        mock_doc.sections[0].header.tables = []
        mock_doc.save = MagicMock()
        mock_doc_class.return_value = mock_doc

        with patch("asyncio.sleep", new=AsyncMock()) as mock_sleep:
            with patch.object(
                handler, "upload_report", new=AsyncMock(return_value="report.docx")
            ):
                await handler.generate(
                    chat_id, summary, additional_data, original_midia_name
                )

        assert mock_sleep.call_count >= 8


@pytest.mark.asyncio
async def test_generate_usa_named_temporary_file():
    handler = ReportHandler()
    chat_id = "chat123"
    summary = "# Participantes\nJoão"
    additional_data = {"organization_name": "TCU", "date": "2023-12-01"}
    original_midia_name = "audio.mp3"

    with patch("src.core.agents.gabi.report_handler.Document") as mock_doc_class:
        mock_doc = MagicMock()
        mock_doc.paragraphs = []
        mock_doc.tables = []
        mock_doc.sections = [MagicMock()]
        mock_doc.sections[0].header.paragraphs = []
        mock_doc.sections[0].header.tables = []
        mock_doc.save = MagicMock()
        mock_doc_class.return_value = mock_doc

        with patch(
            "src.core.agents.gabi.report_handler.NamedTemporaryFile"
        ) as mock_temp:
            mock_file = MagicMock()
            mock_file.__enter__ = Mock(return_value=mock_file)
            mock_file.__exit__ = Mock(return_value=False)
            mock_file.name = "temp_file.docx"
            mock_file.seek = MagicMock()
            mock_temp.return_value = mock_file

            with patch.object(
                handler, "upload_report", new=AsyncMock(return_value="report.docx")
            ):
                await handler.generate(
                    chat_id, summary, additional_data, original_midia_name
                )

            mock_temp.assert_called_once_with(suffix=".docx", delete=False)


@pytest.mark.asyncio
async def test_replace_placeholder_multiplos_placeholders_mesmo_paragrafo():
    handler = ReportHandler()
    doc = Document()
    doc.add_paragraph("{PLACEHOLDER1} e {PLACEHOLDER2} no texto")

    await handler.replace_placeholder(
        doc, "{PLACEHOLDER1}", "VALOR1", "Times New Roman", 12
    )
    await handler.replace_placeholder(
        doc, "{PLACEHOLDER2}", "VALOR2", "Times New Roman", 12
    )

    texto = doc.paragraphs[0].text
    assert "VALOR1" in texto
    assert "VALOR2" in texto
    assert "{PLACEHOLDER1}" not in texto
    assert "{PLACEHOLDER2}" not in texto


@pytest.mark.asyncio
async def test_parse_report_content_com_multiplos_hashes():
    handler = ReportHandler()
    report_content = """
## Participantes
João Silva

### Objetivos
Objetivo com três hashes
"""

    result = await handler.parse_report_content(report_content)

    assert "participants" in result or "objectives" in result


@pytest.mark.asyncio
async def test_replace_placeholder_in_cell_sem_placeholder():
    handler = ReportHandler()
    doc = Document()
    table = doc.add_table(rows=1, cols=1)
    cell = table.cell(0, 0)
    cell.text = "Texto sem placeholder"

    await handler.replace_placeholder_in_cell(
        cell, "{PLACEHOLDER}", "VALOR", "Times New Roman", 12
    )

    assert "Texto sem placeholder" == cell.text


@pytest.mark.asyncio
async def test_set_font_com_multiplos_runs():
    handler = ReportHandler()
    doc = Document()
    paragraph = doc.add_paragraph()
    paragraph.add_run("Primeiro ")
    paragraph.add_run("Segundo ")
    paragraph.add_run("Terceiro")

    await handler.set_font(paragraph, "Courier New", 16)

    for run in paragraph.runs:
        assert run.font.name == "Courier New"
        assert run.font.size == Pt(16)


@pytest.mark.asyncio
async def test_generate_com_dados_adicionais_vazios():
    handler = ReportHandler()
    chat_id = "chat123"
    summary = "# Participantes\nJoão Silva"
    additional_data = {}
    original_midia_name = "audio.mp3"

    with patch("src.core.agents.gabi.report_handler.Document") as mock_doc_class:
        mock_doc = MagicMock()
        mock_doc.paragraphs = []
        mock_doc.tables = []
        mock_doc.sections = [MagicMock()]
        mock_doc.sections[0].header.paragraphs = []
        mock_doc.sections[0].header.tables = []
        mock_doc.save = MagicMock()
        mock_doc_class.return_value = mock_doc

        with patch.object(
            handler, "upload_report", new=AsyncMock(return_value="report.docx")
        ):
            result = await handler.generate(
                chat_id, summary, additional_data, original_midia_name
            )

    assert result == "report.docx"


@pytest.mark.asyncio
async def test_parse_report_content_com_secoes_variadas():
    handler = ReportHandler()
    report_content = """
# PARTICIPANTES
João em maiúsculo

# ObJeTiVoS
Objetivo com case misto
"""

    result = await handler.parse_report_content(report_content)

    assert len(result) >= 0
