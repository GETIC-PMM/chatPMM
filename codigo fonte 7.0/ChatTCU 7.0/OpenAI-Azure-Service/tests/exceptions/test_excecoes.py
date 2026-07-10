import unittest

from src.exceptions.clima_exception import ClimaException
from src.exceptions.tic_exception import TicException


class TesteTicException(unittest.TestCase):
    """
    Classe de testes para a exceção TicException.
    Verifica o comportamento da função from_string e a criação de instâncias da exceção.
    """

    def deve_criar_excecao_com_mensagem(self):
        """
        Testa se a exceção é criada corretamente com uma mensagem específica.
        """
        mensagem = "Erro ao processar o agente TIC"
        excecao = TicException.from_string(mensagem)
        self.assertIsInstance(excecao, TicException)
        self.assertEqual(str(excecao), mensagem)

    def deve_criar_excecao_com_mensagem_vazia(self):
        """
        Testa se a exceção é criada corretamente com uma mensagem vazia.
        """
        mensagem = ""
        excecao = TicException.from_string(mensagem)
        self.assertIsInstance(excecao, TicException)
        self.assertEqual(str(excecao), mensagem)

    def deve_criar_excecao_com_mensagem_nula(self):
        """
        Testa se a exceção é criada corretamente com uma mensagem nula (None).
        """
        mensagem = None
        excecao = TicException.from_string(mensagem)
        self.assertIsInstance(excecao, TicException)
        self.assertEqual(str(excecao), "None")


class TesteClimaException(unittest.TestCase):
    """
    Classe de testes para a exceção ClimaException.
    Verifica o comportamento da funcao from_string e a criação de instâncias da exceção.
    """

    def deve_criar_excecao_com_mensagem(self):
        """
        Testa se a exceção é criada corretamente com uma mensagem específica.
        """
        mensagem = "Erro ao processar o agente CLIMA"
        excecao = ClimaException.from_string(mensagem)
        self.assertIsInstance(excecao, ClimaException)
        self.assertEqual(str(excecao), mensagem)

    def deve_criar_excecao_com_mensagem_vazia(self):
        """
        Testa se a exceção é criada corretamente com uma mensagem vazia.
        """
        mensagem = ""
        excecao = ClimaException.from_string(mensagem)
        self.assertIsInstance(excecao, ClimaException)
        self.assertEqual(str(excecao), mensagem)

    def deve_criar_excecao_com_mensagem_nula(self):
        """
        Testa se a exceção é criada corretamente com uma mensagem nula (None).
        """
        mensagem = None
        excecao = ClimaException.from_string(mensagem)
        self.assertIsInstance(excecao, ClimaException)
        self.assertEqual(str(excecao), "None")
