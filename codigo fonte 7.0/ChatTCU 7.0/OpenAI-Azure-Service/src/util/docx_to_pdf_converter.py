import gc
import logging
import os
import platform
import tempfile
from abc import ABC
from io import BytesIO
from subprocess import Popen


class Converter(ABC):
    def _get_destiny_and_command(self, source):
        pasta_destino = "/tmp"
        cmd_libre_office = "soffice"

        so = platform.system()

        if so == "Windows" and os.getenv("PROFILE") == "local":
            path = source.name.split("\\")
            pasta_destino = "\\".join(path[0 : len(path) - 1])

            cmd_libre_office = (
                "C:\\Program Files\\LibreOffice\\program\\" + cmd_libre_office + ".exe"
            )

        if so == "Darwin" and os.getenv("PROFILE") == "local":
            """MACOS"""
            pasta_destino = os.path.dirname(source.name)
            logging.info(source.name + " -> pasta destino: " + pasta_destino)
            cmd_libre_office = (
                "/Applications/LibreOffice.app/Contents/MacOS/" + cmd_libre_office
            )

        return pasta_destino, cmd_libre_office


class DocumentUtil(ABC):
    @staticmethod
    def cria_um_arquivo_temporario(stream: BytesIO):
        stream.seek(0)
        with tempfile.NamedTemporaryFile(delete=False) as temp_file:
            temp_file.write(stream.read())

            return temp_file

    @staticmethod
    def ler_arq_e_converter_para_bytesio(nome_arquivo):
        with open(nome_arquivo, "rb") as arquivo:
            doc_bytesio = BytesIO()
            doc_bytesio.write(arquivo.read())
            doc_bytesio.seek(0)
        return doc_bytesio


class DocxToPdfConverter(Converter):
    def converter(
        self, arquivo_de_entrada: tempfile._TemporaryFileWrapper, timeout: int = 60
    ) -> str:
        ext = arquivo_de_entrada.name.split(".")[-1]
        arquivo_de_saida = f"{arquivo_de_entrada.name.replace(f'.{ext}', '')}.pdf"

        print(arquivo_de_saida)

        pasta_destino, cmd_libre_office = self._get_destiny_and_command(
            source=arquivo_de_entrada
        )

        with Popen(
            [
                cmd_libre_office,
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                pasta_destino,
                arquivo_de_entrada.name,
            ]
        ) as p:
            p.communicate(timeout=timeout)

        return arquivo_de_saida

    def converter_bytesio(self, arquivo_de_entrada: BytesIO) -> BytesIO:
        """
        Converte um arquivo DOCX em PDF e retorna um objeto BytesIO com o conteúdo do PDF.
        :param arquivo_de_entrada: BytesIO contendo o arquivo DOCX a ser convertido.
        :return doc_bytesio: BytesIO contendo o PDF convertido.
        """
        temp_file = None
        caminho_pdf = None
        try:
            # Cria arquivo temporário e mantém referência para garantir remoção
            temp_file = DocumentUtil.cria_um_arquivo_temporario(arquivo_de_entrada)
            caminho_pdf = self.converter(temp_file)

            # Lê o PDF convertido em um BytesIO
            doc_bytesio = DocumentUtil.ler_arq_e_converter_para_bytesio(caminho_pdf)

            return doc_bytesio
        finally:
            # Garante que os arquivos temporários sejam removidos mesmo em caso de erro
            if temp_file and os.path.exists(temp_file.name):
                os.remove(temp_file.name)
            if caminho_pdf and os.path.exists(caminho_pdf):
                os.remove(caminho_pdf)
            gc.collect()
