import unittest

from src.domain.schemas import ChatTokenResponse
from src.util.token_util import adicionar_atualizar_quantidade_tokens


class TestAdicionarAtualizarQuantidadeTokens(unittest.TestCase):
    def teste_atualizar_com_valores_menores(self):
        contador = ChatTokenResponse(
            completion_tokens=100,
            prompt_tokens=50,
            total_tokens=150,
            reasoning_tokens=20,
        )
        novo = ChatTokenResponse(
            completion_tokens=30, prompt_tokens=20, total_tokens=90, reasoning_tokens=10
        )
        resultado = adicionar_atualizar_quantidade_tokens(contador, novo)
        self.assertEqual(resultado.completion_tokens, 130)
        self.assertEqual(resultado.prompt_tokens, 70)
        self.assertEqual(resultado.total_tokens, 240)
        self.assertEqual(resultado.reasoning_tokens, 30)

    def teste_atualizar_com_valores_maiores(self):
        contador = ChatTokenResponse(
            completion_tokens=100,
            prompt_tokens=50,
            total_tokens=150,
            reasoning_tokens=20,
        )
        novo = ChatTokenResponse(
            completion_tokens=200,
            prompt_tokens=60,
            total_tokens=300,
            reasoning_tokens=50,
        )
        resultado = adicionar_atualizar_quantidade_tokens(contador, novo)
        self.assertEqual(resultado.completion_tokens, 200)
        self.assertEqual(resultado.prompt_tokens, 60)
        self.assertEqual(resultado.total_tokens, 300)
        self.assertEqual(resultado.reasoning_tokens, 50)

    def teste_atualizar_com_valores_iguais(self):
        contador = ChatTokenResponse(
            completion_tokens=100,
            prompt_tokens=50,
            total_tokens=150,
            reasoning_tokens=20,
        )
        novo = ChatTokenResponse(
            completion_tokens=100,
            prompt_tokens=50,
            total_tokens=150,
            reasoning_tokens=20,
        )
        resultado = adicionar_atualizar_quantidade_tokens(contador, novo)
        self.assertEqual(resultado.completion_tokens, 100)
        self.assertEqual(resultado.prompt_tokens, 50)
        self.assertEqual(resultado.total_tokens, 150)
        self.assertEqual(resultado.reasoning_tokens, 20)

    def teste_atualizar_com_valores_zeros(self):
        contador = ChatTokenResponse(
            completion_tokens=0, prompt_tokens=0, total_tokens=0, reasoning_tokens=0
        )
        novo = ChatTokenResponse(
            completion_tokens=0, prompt_tokens=0, total_tokens=0, reasoning_tokens=0
        )
        resultado = adicionar_atualizar_quantidade_tokens(contador, novo)
        self.assertEqual(resultado.completion_tokens, 0)
        self.assertEqual(resultado.prompt_tokens, 0)
        self.assertEqual(resultado.total_tokens, 0)
        self.assertEqual(resultado.reasoning_tokens, 0)

    def teste_atualizar_com_atributos_faltando(self):
        contador = ChatTokenResponse(
            completion_tokens=100,
            prompt_tokens=50,
            total_tokens=150,
            reasoning_tokens=20,
        )
        novo = ChatTokenResponse(completion_tokens=30)  # Apenas um atributo preenchido
        resultado = adicionar_atualizar_quantidade_tokens(contador, novo)
        self.assertEqual(resultado.completion_tokens, 130)
        self.assertEqual(resultado.prompt_tokens, 50)
        self.assertEqual(resultado.total_tokens, 150)
        self.assertEqual(resultado.reasoning_tokens, 20)
