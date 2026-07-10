"""
Testes para o módulo file_validation.

Verifica:
- Validação de extensões de arquivo
- Validação de tamanho de arquivo
- Tratamento de erros para arquivos inválidos
"""

import io

import pytest
from fastapi import HTTPException, UploadFile

from src.util.file_validation import FileValidator


class TestFileValidator:
    """Testes para a classe FileValidator."""

    def criar_upload_file_mock(self, filename: str, tamanho_bytes: int) -> UploadFile:
        """Cria um mock de UploadFile para testes."""
        conteudo = b"x" * tamanho_bytes
        arquivo_mock = io.BytesIO(conteudo)

        upload_file = UploadFile(filename=filename, file=arquivo_mock)
        return upload_file

    def test_deve_validar_extensao_valida(self):
        """Testa se aceita arquivos com extensões válidas."""
        validator = FileValidator(valid_extensions=[".pdf", ".txt"], max_size_mb=10)

        arquivo = self.criar_upload_file_mock("documento.pdf", 1024)

        # Não deve lançar exceção
        validator.validate_file(arquivo)

    def test_deve_rejeitar_extensao_invalida(self):
        """Testa se rejeita arquivos com extensões inválidas."""
        validator = FileValidator(valid_extensions=[".pdf", ".txt"], max_size_mb=10)

        arquivo = self.criar_upload_file_mock("imagem.jpg", 1024)

        with pytest.raises(HTTPException) as exc_info:
            validator.validate_file(arquivo)

        assert exc_info.value.status_code == 400
        assert ".jpg" in exc_info.value.detail
        assert "não é permitida" in exc_info.value.detail

    def test_deve_validar_tamanho_dentro_limite(self):
        """Testa se aceita arquivos dentro do limite de tamanho."""
        # 1 MB de limite
        validator = FileValidator(valid_extensions=[".pdf"], max_size_mb=1)

        # Arquivo com 0.5 MB
        arquivo = self.criar_upload_file_mock("arquivo.pdf", 512 * 1024)

        # Não deve lançar exceção
        validator.validate_file(arquivo)

    def test_deve_rejeitar_arquivo_muito_grande(self):
        """Testa se rejeita arquivos que excedem o limite de tamanho."""
        # 1 MB de limite
        validator = FileValidator(valid_extensions=[".pdf"], max_size_mb=1)

        # Arquivo com 2 MB
        arquivo = self.criar_upload_file_mock("grande.pdf", 2 * 1024 * 1024)

        with pytest.raises(HTTPException) as exc_info:
            validator.validate_file(arquivo)

        assert exc_info.value.status_code == 400
        assert "excede o tamanho máximo" in exc_info.value.detail
        assert "grande.pdf" in exc_info.value.detail

    def test_deve_aceitar_quando_lista_extensoes_vazia(self):
        """Testa se aceita qualquer extensão quando a lista está vazia."""
        validator = FileValidator(valid_extensions=[], max_size_mb=10)

        arquivo = self.criar_upload_file_mock("arquivo.xyz", 1024)

        # Não deve lançar exceção
        validator.validate_file(arquivo)

    def test_deve_tratar_extensoes_case_insensitive(self):
        """Testa se a validação de extensões é case-insensitive."""
        validator = FileValidator(valid_extensions=[".PDF", ".TXT"], max_size_mb=10)

        arquivo1 = self.criar_upload_file_mock("doc.pdf", 1024)
        arquivo2 = self.criar_upload_file_mock("doc.PDF", 1024)
        arquivo3 = self.criar_upload_file_mock("doc.Pdf", 1024)

        # Nenhum deve lançar exceção
        validator.validate_file(arquivo1)
        validator.validate_file(arquivo2)
        validator.validate_file(arquivo3)

    def test_deve_armazenar_extensoes_em_minusculo(self):
        """Testa se as extensões são armazenadas em minúsculo."""
        validator = FileValidator(valid_extensions=[".PDF", ".TXT"], max_size_mb=10)

        assert validator.valid_extensions == [".pdf", ".txt"]

    def test_deve_converter_max_size_mb_para_bytes(self):
        """Testa se o tamanho máximo em MB é convertido corretamente para bytes."""
        validator = FileValidator(valid_extensions=[], max_size_mb=5)

        # 5 MB = 5 * 1024 * 1024 bytes
        assert validator.max_size_bytes == 5 * 1024 * 1024

    def test_deve_retornar_posicao_arquivo_para_inicio_apos_validacao(self):
        """Testa se o ponteiro do arquivo retorna ao início após validação."""
        validator = FileValidator(valid_extensions=[".txt"], max_size_mb=1)

        arquivo = self.criar_upload_file_mock("teste.txt", 1024)

        validator.validate_file(arquivo)

        # O ponteiro deve estar no início
        assert arquivo.file.tell() == 0

    def test_deve_validar_arquivo_no_limite_exato_tamanho(self):
        """Testa se aceita arquivo exatamente no limite de tamanho."""
        validator = FileValidator(valid_extensions=[".txt"], max_size_mb=1)

        # Exatamente 1 MB
        arquivo = self.criar_upload_file_mock("exato.txt", 1024 * 1024)

        # Não deve lançar exceção
        validator.validate_file(arquivo)

    def test_deve_rejeitar_arquivo_um_byte_acima_limite(self):
        """Testa se rejeita arquivo com um byte acima do limite."""
        validator = FileValidator(valid_extensions=[".txt"], max_size_mb=1)

        # 1 MB + 1 byte
        arquivo = self.criar_upload_file_mock("grande.txt", (1024 * 1024) + 1)

        with pytest.raises(HTTPException) as exc_info:
            validator.validate_file(arquivo)

        assert exc_info.value.status_code == 400

    def test_deve_incluir_extensoes_validas_na_mensagem_erro(self):
        """Testa se a mensagem de erro inclui lista de extensões válidas."""
        validator = FileValidator(
            valid_extensions=[".pdf", ".doc", ".txt"], max_size_mb=10
        )

        arquivo = self.criar_upload_file_mock("arquivo.xyz", 1024)

        with pytest.raises(HTTPException) as exc_info:
            validator.validate_file(arquivo)

        assert ".pdf" in exc_info.value.detail
        assert ".doc" in exc_info.value.detail
        assert ".txt" in exc_info.value.detail

    def test_deve_aceitar_arquivo_sem_extensao_quando_lista_vazia(self):
        """Testa se aceita arquivo sem extensão quando lista de extensões está vazia."""
        validator = FileValidator(valid_extensions=[], max_size_mb=10)

        arquivo = self.criar_upload_file_mock("arquivo_sem_extensao", 1024)

        # Não deve lançar exceção
        validator.validate_file(arquivo)
