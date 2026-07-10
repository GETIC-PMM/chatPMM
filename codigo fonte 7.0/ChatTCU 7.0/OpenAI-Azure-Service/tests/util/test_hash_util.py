import hashlib
import unittest

from src.util.hash_util import (
    gerar_nome_arquivo,
    md5,
    md5_bytes,
    sha256,
    sha256_bytes,
    sha512,
    sha512_bytes,
)


class HashUtilTests(unittest.TestCase):
    def test_sha256_returns_correct_hash_for_non_empty_string(self):
        expected = hashlib.sha256(b"content").hexdigest()
        self.assertEqual(sha256("content"), expected)

    def test_sha256_returns_correct_hash_for_empty_string(self):
        expected = hashlib.sha256(b"").hexdigest()
        self.assertEqual(sha256(""), expected)

    def test_md5_returns_correct_hash_for_simple_input(self):
        expected = hashlib.md5(b"example").hexdigest()
        self.assertEqual(md5("example"), expected)

    def test_md5_returns_correct_hash_for_empty_string(self):
        expected = hashlib.md5(b"").hexdigest()
        self.assertEqual(md5(""), expected)

    def test_sha512_handles_different_characters(self):
        expected = hashlib.sha512(b"Abc123!@#").hexdigest()
        self.assertEqual(sha512("Abc123!@#"), expected)

    def test_sha512_returns_correct_hash_for_empty_string(self):
        expected = hashlib.sha512(b"").hexdigest()
        self.assertEqual(sha512(""), expected)

    def test_gerar_nome_arquivo_removes_http_and_special_chars(self):
        result = gerar_nome_arquivo("https://exemplo.com/some\\ path", "txt")
        self.assertTrue(result.endswith(".txt"))
        self.assertNotIn(" ", result)

    def test_gerar_nome_arquivo_transforms_accents_into_ascii(self):
        result = gerar_nome_arquivo("http://exemplo.com/áéíóú", "doc")
        self.assertTrue(result.endswith(".doc"))
        self.assertNotRegex(result, r"[áéíóú]")

    def test_gerar_nome_arquivo_handles_empty_url(self):
        result = gerar_nome_arquivo("", "pdf")
        self.assertTrue(result.endswith(".pdf"))
        self.assertEqual(result, ".pdf")

    def test_gerar_nome_arquivo_handles_url_without_protocol(self):
        result = gerar_nome_arquivo("exemplo.com/path", "jpg")
        self.assertTrue(result.endswith(".jpg"))
        self.assertNotIn(" ", result)

    def test_sha256_bytes_returns_correct_hash(self):
        """Testa sha256_bytes com dados binários"""
        dados = b"test binary data"
        expected = hashlib.sha256(dados).hexdigest()
        self.assertEqual(sha256_bytes(dados), expected)

    def test_sha256_bytes_empty_data(self):
        """Testa sha256_bytes com dados vazios"""
        dados = b""
        expected = hashlib.sha256(dados).hexdigest()
        self.assertEqual(sha256_bytes(dados), expected)

    def test_md5_bytes_returns_correct_hash(self):
        """Testa md5_bytes com dados binários"""
        dados = b"another test"
        expected = hashlib.md5(dados).hexdigest()
        self.assertEqual(md5_bytes(dados), expected)

    def test_md5_bytes_empty_data(self):
        """Testa md5_bytes com dados vazios"""
        dados = b""
        expected = hashlib.md5(dados).hexdigest()
        self.assertEqual(md5_bytes(dados), expected)

    def test_sha512_bytes_returns_correct_hash(self):
        """Testa sha512_bytes com dados binários"""
        dados = b"complex binary data 123!@#"
        expected = hashlib.sha512(dados).hexdigest()
        self.assertEqual(sha512_bytes(dados), expected)

    def test_sha512_bytes_empty_data(self):
        """Testa sha512_bytes com dados vazios"""
        dados = b""
        expected = hashlib.sha512(dados).hexdigest()
        self.assertEqual(sha512_bytes(dados), expected)
