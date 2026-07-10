import asyncio
import logging
import os
import re
from tempfile import NamedTemporaryFile

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt

from src.core.agents.gabi.file_handler import FileHandler
from src.infrastructure.azure_blob.azure_blob import AzureBlob
from src.infrastructure.env import CONTAINER_NAME

logger = logging.getLogger(__name__)
PATH_TO_REPORT_MODEL = os.path.join("resources", "MODELO.docx")


class ReportHandler:
    async def set_font(self, paragraph, font_name, font_size):
        for run in paragraph.runs:
            run.font.name = font_name
            run.font.size = Pt(font_size)
            r = run._element
            r.rPr.rFonts.set(qn("w:eastAsia"), font_name)

    async def replace_placeholder(
        self,
        doc,
        placeholder,
        replacement,
        font_name="Times New Roman",
        font_size=12,
        align_justify=True,
    ):
        for paragraph in doc.paragraphs:
            if placeholder in paragraph.text:
                paragraph.text = paragraph.text.replace(placeholder, replacement)
                await self.set_font(paragraph, font_name, font_size)
                if align_justify:
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                else:
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT

        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    await self.replace_placeholder_in_cell(
                        cell,
                        placeholder,
                        replacement,
                        font_name,
                        font_size,
                        align_justify,
                    )

    async def replace_placeholder_in_cell(
        self,
        cell,
        placeholder,
        replacement,
        font_name="Times New Roman",
        font_size=12,
        align_justify=True,
    ):
        for paragraph in cell.paragraphs:
            if placeholder in paragraph.text:
                paragraph.text = paragraph.text.replace(placeholder, replacement)
                await self.set_font(paragraph, font_name, font_size)
                if align_justify:
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                else:
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT

    async def replace_placeholder_in_paragraph(
        self, header, placeholder, replacement, font_name, font_size
    ):
        for paragraph in header.paragraphs:
            if placeholder in paragraph.text:
                paragraph.text = paragraph.text.replace(placeholder, replacement)
                await self.set_font(paragraph, font_name, font_size)

    async def replace_placeholder_in_tables(
        self, header, placeholder, replacement, font_name, font_size
    ):
        for table in header.tables:
            for row in table.rows:
                for cell in row.cells:
                    await self.replace_placeholder_in_cell(
                        cell,
                        placeholder,
                        replacement,
                        font_name,
                        font_size,
                        align_justify=False,
                    )
                    for paragraph in cell.paragraphs:
                        await self.set_font(paragraph, font_name, font_size)

    async def replace_placeholder_in_header(
        self, doc, placeholder, replacement, font_name="Arial", font_size=12
    ):
        for section in doc.sections:
            header = section.header

            await self.replace_placeholder_in_paragraph(
                header, placeholder, replacement, font_name, font_size
            )
            await self.replace_placeholder_in_tables(
                header, placeholder, replacement, font_name, font_size
            )

    async def parse_report_content(self, report_content):
        logger.info("Iniciando o parsing do conteúdo do relatório...")

        try:
            # sections = report_content.split("#### ")

            # Usando expressões regulares para dividir o documento
            # O padrão (?m)(?=^#) faz com que:
            #   - (?m) ative o modo multilinha: ^ e $ passam a representar início e fim de cada linha
            #   - (?=^#) é uma lookahead que procura por linhas que começam com "#", mas não a consome, ou seja, a divisão ocorre antes do "#"
            sections = re.split(r"(?m)(?=^#)", report_content)
            data = {}

            for section in sections:
                if section:
                    lines = section.split("\n")
                    title = lines[0].strip()
                    content = "\n".join(lines[1:]).strip()

                    if "Participantes" in title or "participantes" in title:
                        data["participants"] = content
                    elif "Objetivos" in title or "objetivos" in title:
                        data["objectives"] = content
                    elif "Resumo" in title or "resumo" in title:
                        data["summary"] = content
                    elif "destaques" in title or "Destaques" in title:
                        data["highlights"] = content
                    elif "Conclusões" in title or "conclusões" in title:
                        data["conclusion"] = content

        except Exception as e:
            logger.error(f"Erro ao parsear o conteúdo do relatório: {e}")
            data = {}

        return data

    async def upload_report(
        self,
        report_stream,
        original_midia_name: str,
        chat_id: str,
        upload_container: str,
    ):
        # Create an instance of AzureBlob
        azure_blob_instance = AzureBlob()

        try:
            logger.info("Vamos agora tentar enviar o relatório para o Blob...")

            # Ensure the BytesIO object is at the beginning before hashing
            report_filename = await FileHandler.name_file(
                original_blob_name=original_midia_name,
                description="ata-reuniao",
                chat_id=chat_id,
                extension=".docx",
            )

            logger.info(f"Nome do arquivo a ser enviado: {report_filename}")

            # Ensure the BytesIO object is at the beginning before uploading
            report_stream.seek(0)

            await azure_blob_instance.upload_blob(
                container_name=upload_container,
                filename=report_filename,
                data=report_stream,
            )

            logger.info("Upload do relatório foi realizado com sucesso!")

            return report_filename
        except Exception as e:
            logger.error(f"Erro ao fazer o upload do relatório: {e}")
            return None

    async def generate(
        self, chat_id: str, summary: str, additional_data, original_midia_name: str
    ):
        logger.info("Iniciando a criação do relatório...")

        try:
            data = await self.parse_report_content(summary)
            data.update(additional_data)

            # Debug: Print the data dictionary
            logger.info(f"Parsed Data: {data}")
        except Exception as e:
            logger.error(f"Erro ao processar o conteúdo do relatório: {e}")
            data = {}
            return "", "", f"Erro ao processar o conteúdo do relatório: {e}"

        doc = Document(PATH_TO_REPORT_MODEL)

        try:
            logger.info("Substituindo placeholders no modelo do relatório...")

            await self.replace_placeholder(
                doc,
                "{PARTICIPANTES}",
                data.get("participants", ""),
                font_name="Times New Roman",
                font_size=12,
                align_justify=False,
            )

            # liberando o loop de eventos para evitar deadlock
            await asyncio.sleep(0)

            await self.replace_placeholder(
                doc,
                "{OBJETIVOS_REUNIAO}",
                data.get("objectives", ""),
                font_name="Times New Roman",
                font_size=12,
            )

            await asyncio.sleep(0)

            await self.replace_placeholder(
                doc,
                "{RESUMO_REUNIAO}",
                data.get("summary", ""),
                font_name="Times New Roman",
                font_size=12,
            )

            await asyncio.sleep(0)

            await self.replace_placeholder(
                doc,
                "{DESTAQUES_REUNIAO}",
                data.get("highlights", ""),
                font_name="Times New Roman",
                font_size=12,
                align_justify=False,
            )

            await asyncio.sleep(0)

            await self.replace_placeholder(
                doc,
                "{CONCLUSAO_REUNIAO}",
                data.get("conclusion", ""),
                font_name="Times New Roman",
                font_size=12,
            )

            await asyncio.sleep(0)

            await self.replace_placeholder(
                doc,
                "{NOME_ORGAO}",
                data.get("organization_name", ""),
                font_name="Times New Roman",
                font_size=12,
            )

            await asyncio.sleep(0)

            await self.replace_placeholder(
                doc,
                "{DATA}",
                data.get("date", ""),
                font_name="Times New Roman",
                font_size=12,
            )

            await asyncio.sleep(0)

            await self.replace_placeholder_in_header(
                doc,
                "{UNIDADE_SUPERIOR_AGREGADORA}",
                data.get("superior_unit", ""),
                font_name="Arial",
                font_size=12,
            )

            await asyncio.sleep(0)

            await self.replace_placeholder_in_header(
                doc,
                "{UNIDADE_INTERMEDIARIA_AGREGADORA}",
                data.get("intermediary_unit", ""),
                font_name="Arial",
                font_size=12,
            )

            await asyncio.sleep(0)
        except Exception as e:
            logger.error(f"Erro ao substituir placeholders: {e}")
            return "", "", f"Erro ao substituir placeholders: {e}"

        # Save the document to a BytesIO object instead of a file
        with NamedTemporaryFile(suffix=".docx", delete=False) as report_stream:
            doc.save(report_stream.name)

            await asyncio.sleep(0)

            report_stream.seek(0)

            return await self.upload_report(
                report_stream, original_midia_name, chat_id, CONTAINER_NAME
            )
