import hashlib
import re
import unicodedata


def sha256(texto: str) -> str:
    """
    Calcula o hash SHA-256 de uma string.

    :param texto: Texto de entrada que será convertido para hash.
    :return: Hash SHA-256 em formato hexadecimal.
    """
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def md5(texto: str) -> str:
    """
    Calcula o hash MD5 de uma string.

    :param texto: Texto de entrada que será convertido para hash.
    :return: Hash MD5 em formato hexadecimal.
    """
    return hashlib.md5(texto.encode("utf-8")).hexdigest()


def sha512(texto: str) -> str:
    """
    Calcula o hash SHA-512 de uma string.

    :param texto: Texto de entrada que será convertido para hash.
    :return: Hash SHA-512 em formato hexadecimal.
    """
    return hashlib.sha512(texto.encode("utf-8")).hexdigest()


def sha256_bytes(dados: bytes) -> str:
    """
    Calcula o hash SHA-256 de um objeto em bytes.

    :param dados: Dados binários que serão convertidos para hash.
    :return: Hash SHA-256 em formato hexadecimal.
    """
    return hashlib.sha256(dados).hexdigest()


def md5_bytes(dados: bytes) -> str:
    """
    Calcula o hash MD5 de um objeto em bytes.

    :param dados: Dados binários que serão convertidos para hash.
    :return: Hash MD5 em formato hexadecimal.
    """
    return hashlib.md5(dados).hexdigest()


def sha512_bytes(dados: bytes) -> str:
    """
    Calcula o hash SHA-512 de um objeto em bytes.

    :param dados: Dados binários que serão convertidos para hash.
    :return: Hash SHA-512 em formato hexadecimal.
    """
    return hashlib.sha512(dados).hexdigest()


def gerar_nome_arquivo(url: str, extensao: str) -> str:
    """
    Gera um nome de arquivo a partir de uma URL.

    O nome gerado é baseado na URL fornecida, com caracteres especiais
    normalizados e substituídos por sublinhados. O nome é convertido
    para letras minúsculas e a extensão fornecida é adicionada ao final.

    :param url: URL que será usada para gerar o nome do arquivo.
    :param extensao: Extensão do arquivo a ser adicionada ao nome gerado.
    :return: Nome do arquivo gerado com a extensão fornecida.
    """
    name = re.sub(r"^https?://", "", url)
    name = unicodedata.normalize("NFKD", name).encode("ASCII", "ignore").decode("ASCII")
    name = re.sub(r"[ ./]", "_", name)
    name = name.lower()
    return f"{name}.{extensao}"
