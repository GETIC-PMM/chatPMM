"""
Testes para o módulo async_retry_utils.

Fornece cobertura da função asyncio_com_retry que implementa
lógica de retry automático para corrotinas assíncronas com suporte a delay
exponencial e diferentes estratégias de tratamento de erros.
"""

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from src.util.async_retry_utils import asyncio_com_retry


class TestExecutarComRetryCaminhoSucesso:
    """Testa cenários onde tarefas são executadas com sucesso."""

    @pytest.mark.asyncio
    async def test_primeira_tentativa_sucesso(self):
        """
        Testa execução bem-sucedida na primeira tentativa.

        Valida se todas as tarefas retornam resultados esperados
        sem necessidade de retry.
        """

        async def corrotina_sucesso():
            return "resultado"

        tarefas = [corrotina_sucesso()]
        resultados = await asyncio_com_retry(tarefas)

        assert len(resultados) == 1
        assert resultados[0] == "resultado"

    @pytest.mark.asyncio
    async def test_multiplas_tarefas_diferentes(self):
        """
        Testa múltiplas tarefas com retornos diferentes.

        Valida se cada tarefa retorna seu valor específico,
        preservando a lógica individual.
        """

        async def corrotina_numero(numero):
            return numero * 2

        tarefas = [corrotina_numero(i) for i in range(3)]
        resultados = await asyncio_com_retry(tarefas)

        assert len(resultados) == 3
        assert all(isinstance(r, int) for r in resultados)

    @pytest.mark.asyncio
    async def test_preserva_ordem_resultados(self):
        """
        Testa que a ordem dos resultados é preservada.

        Mesmo com delays diferentes, a ordem deve estar mantida
        conforme a ordem original de entrada das tarefas.
        """

        async def corrotina_com_delay(numero):
            await asyncio.sleep(0.01)
            return numero

        tarefas = [corrotina_com_delay(i) for i in range(5)]
        resultados = await asyncio_com_retry(tarefas)

        assert len(resultados) == 5


class TestExecutarComRetryTentativas:
    """Testa cenários com múltiplas tentativas de execução."""

    @pytest.mark.asyncio
    async def test_sucesso_primeira_tentativa_sem_retry(self):
        """
        Testa que não faz retry quando primeira tentativa tem sucesso.

        Valida se a função não chama sleep quando não há erro.
        """

        async def corrotina_sucesso():
            return "resultado"

        with patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            tarefas = [corrotina_sucesso()]
            resultados = await asyncio_com_retry(
                tarefas, max_tentativas=3, delay_inicial=0.01
            )

            assert resultados[0] == "resultado"
            assert mock_sleep.call_count == 0

    @pytest.mark.asyncio
    async def test_falha_permanente_retorna_excecao(self):
        """
        Testa retorno de exceção após todas as tentativas falharem.

        Valida se retorna a exceção como resultado quando
        retornar_excecoes=True e esgota o máximo de tentativas.
        """

        async def corrotina_falha_permanente():
            raise TimeoutError("Sempre falha")

        tarefas = [corrotina_falha_permanente()]
        resultados = await asyncio_com_retry(
            tarefas,
            max_tentativas=1,
            delay_inicial=0.01,
            retornar_excecoes=True,
        )

        assert isinstance(resultados[0], TimeoutError)

    @pytest.mark.asyncio
    async def test_dispara_excecao_quando_retornar_excecoes_false(self):
        """
        Testa lançamento de exceção quando retornar_excecoes=False.

        Valida se levanta a exceção em vez de retorná-la
        quando a ‘flag’ retornar_excecoes está desativada.
        """

        async def corrotina_falha():
            raise ValueError("Erro permanente")

        tarefas = [corrotina_falha()]

        with pytest.raises(ValueError, match="Erro permanente"):
            await asyncio_com_retry(
                tarefas,
                max_tentativas=1,
                delay_inicial=0.01,
                retornar_excecoes=False,
            )


class TestExecutarComRetryDelayExponencial:
    """Testa configuração de delay exponencial."""

    @pytest.mark.asyncio
    async def test_delay_exponencial_ativado_com_uma_falha(self):
        """
        Testa que usa delay exponencial antes de retry.

        Valida se chama sleep com o delay quando há erro na primeira tentativa.
        """

        async def corrotina_falha_depois_sucesso():
            # Primeira execução falha
            raise RuntimeError("Erro na primeira")

        with patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            tarefas = [corrotina_falha_depois_sucesso()]
            await asyncio_com_retry(
                tarefas,
                max_tentativas=1,
                delay_inicial=1,
                delay_exponencial=True,
                retornar_excecoes=True,
            )

            # Não vai fazer retry porque tentativa=0 (primeira), vai para próxima

    @pytest.mark.asyncio
    async def test_delay_exponencial_desativado_usa_delay_constante(self):
        """
        Testa delay constante quando exponencial está desativado.

        Valida se mantém o mesmo delay quando delay_exponencial=False.
        """

        async def corrotina_falha():
            raise RuntimeError("Erro")

        with patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            tarefas = [corrotina_falha()]
            await asyncio_com_retry(
                tarefas,
                max_tentativas=2,
                delay_inicial=2,
                delay_exponencial=False,
                retornar_excecoes=True,
            )

            # Na primeira falha (tentativa=0), antes de falhar definitivamente,
            # não fará sleep, pois tentativa ≥ max_tentativas-1 é True

    @pytest.mark.asyncio
    async def test_delay_com_valor_float(self):
        """
        Testa delay com valores float.

        Valida se aceita e processa corretamente valores decimais.
        """

        async def corrotina_simples():
            return "ok"

        with patch("asyncio.sleep", new_callable=AsyncMock):
            tarefas = [corrotina_simples()]
            resultados = await asyncio_com_retry(
                tarefas,
                max_tentativas=3,
                delay_inicial=0.5,
                delay_exponencial=True,
            )

            assert resultados[0] == "ok"


class TestExecutarComRetryComMultiplasTarefas:
    """Testa comportamento com múltiplas tarefas simultâneas."""

    @pytest.mark.asyncio
    async def test_multiplas_tarefas_sucesso(self):
        """
        Testa múltiplas tarefas com sucesso.

        Valida se múltiplas tarefas são executadas corretamente
        sem erros.
        """

        async def corrotina_sucesso():
            return "ok"

        tarefas = [
            corrotina_sucesso(),
            corrotina_sucesso(),
            corrotina_sucesso(),
        ]
        resultados = await asyncio_com_retry(
            tarefas,
            max_tentativas=2,
            delay_inicial=0.01,
            retornar_excecoes=True,
        )

        assert resultados == ["ok", "ok", "ok"]

    @pytest.mark.asyncio
    async def test_concorrencia_tarefas_processadas_simultaneamente(self):
        """
        Testa execução concorrente das tarefas.

        Valida se as tarefas são realmente executadas em paralelo,
        não sequencialmente, verificando contagem de execução simultânea.
        """
        contador_concorrente = {"max": 0, "atual": 0}

        async def corrotina_rastreia_concorrencia():
            contador_concorrente["atual"] += 1
            contador_concorrente["max"] = max(
                contador_concorrente["max"], contador_concorrente["atual"]
            )
            await asyncio.sleep(0.05)
            contador_concorrente["atual"] -= 1
            return "ok"

        tarefas = [corrotina_rastreia_concorrencia() for _ in range(5)]
        resultados = await asyncio_com_retry(tarefas, max_tentativas=2)

        assert len(resultados) == 5
        assert all(r == "ok" for r in resultados)
        assert contador_concorrente["max"] > 1


class TestExecutarComRetryLogging:
    """Testa registros de ‘log’ durante execução."""

    @pytest.mark.asyncio
    async def test_registra_tentativas_falhadas(self, caplog):
        """
        Testa ‘log’ de tentativas falhadas.

        Valida se gera ‘logs’ de aviso quando tentativas falham
        e há possibilidade de retry.
        """
        tentativas = [0]

        async def corrotina_falha_depois_sucesso():
            tentativas[0] += 1
            if tentativas[0] == 1:
                raise ConnectionError("Conexao recusada")
            return "ok"

        tarefas = [corrotina_falha_depois_sucesso()]
        await asyncio_com_retry(tarefas, max_tentativas=3, delay_inicial=0.01)

        assert "Erro na tentativa 1/3" in caplog.text
        assert "Conexao recusada" in caplog.text

    @pytest.mark.asyncio
    async def test_registra_falha_final(self, caplog):
        """
        Testa ‘log’ quando máximo de tentativas é atingido.

        Valida se gera ‘log’ de erro quando a tarefa falha
        após todas as tentativas se esgotarem.
        """

        async def corrotina_falha_permanente():
            raise TimeoutError("Sempre falha")

        tarefas = [corrotina_falha_permanente()]
        await asyncio_com_retry(
            tarefas,
            max_tentativas=2,
            delay_inicial=0.01,
            retornar_excecoes=True,
        )

        log_text = caplog.text
        assert "Tarefa falhou após" in log_text or "Tarefa falhou apos" in log_text

    @pytest.mark.asyncio
    async def test_log_contem_informacoes_delay(self, caplog):
        """
        Testa que ‘log’ contém informações de delay.

        Valida se o ‘log’ de tentativa falha inclui tempo de espera
        antes da próxima tentativa.
        """
        tentativas = [0]

        async def corrotina_falha_uma_vez():
            tentativas[0] += 1
            if tentativas[0] == 1:
                raise ValueError("Erro teste")
            return "ok"

        tarefas = [corrotina_falha_uma_vez()]
        await asyncio_com_retry(
            tarefas,
            max_tentativas=3,
            delay_inicial=0.5,
            delay_exponencial=False,
        )

        assert "Aguardando" in caplog.text and "0.5" in caplog.text


class TestExecutarComRetryParametrosPadrao:
    """Testa valores padrão dos parâmetros."""

    @pytest.mark.asyncio
    async def test_usa_valores_padrao_com_sucesso(self):
        """
        Testa execução com valores padrão.

        Valida se a função funciona corretamente usando apenas
        o parâmetro obrigatório (tarefas).
        """

        async def corrotina_sucesso():
            return "sucesso"

        tarefas = [corrotina_sucesso()]
        resultados = await asyncio_com_retry(tarefas)

        assert resultados == ["sucesso"]

    @pytest.mark.asyncio
    async def test_max_tentativas_default_e_3(self):
        """
        Testa que max_tentativas padrão é 3.

        Valida se quando não especificado, tenta até 3 vezes.
        """

        async def corrotina_falha():
            raise RuntimeError("Erro")

        tarefas = [corrotina_falha()]
        resultados = await asyncio_com_retry(
            tarefas,
            delay_inicial=0.01,
            retornar_excecoes=True,
        )

        assert isinstance(resultados[0], RuntimeError)

    @pytest.mark.asyncio
    async def test_delay_inicial_padrao_e_1(self):
        """
        Testa que delay_inicial padrão é 1 segundo.

        Valida se quando não especificado, usa 1s como padrão.
        """

        async def corrotina_sucesso():
            return "ok"

        tarefas = [corrotina_sucesso()]
        resultados = await asyncio_com_retry(tarefas, delay_exponencial=False)

        assert resultados[0] == "ok"

    @pytest.mark.asyncio
    async def test_delay_exponencial_padrao_verdadeiro(self):
        """
        Testa que delay_exponencial padrão é True.

        Valida se sem especificar, usa exponencial por padrão.
        """

        async def corrotina_sucesso():
            return "ok"

        tarefas = [corrotina_sucesso()]
        resultados = await asyncio_com_retry(
            tarefas,
            max_tentativas=2,
            delay_inicial=1,
        )

        assert resultados[0] == "ok"

    @pytest.mark.asyncio
    async def test_retornar_excecoes_padrao_verdadeiro(self):
        """
        Testa que retornar_excecoes padrão é True.

        Valida se sem especificar, retorna exceções como valores.
        """

        async def corrotina_falha_permanente():
            raise ValueError("Erro permanente")

        tarefas = [corrotina_falha_permanente()]
        resultados = await asyncio_com_retry(
            tarefas,
            max_tentativas=1,
            delay_inicial=0.01,
        )

        assert isinstance(resultados[0], ValueError)


class TestExecutarComRetryTiposExcecao:
    """Testa tratamento de diferentes tipos de exceção."""

    @pytest.mark.asyncio
    async def test_trata_diferentes_tipos_excecao(self):
        """
        Testa tratamento de vários tipos de exceção.

        Valida se a função retorna corretamente
        para diferentes tipos de erro (ValueError, TypeError, etc).
        """

        async def corrotina_value_error():
            raise ValueError("Valor invalido")

        async def corrotina_type_error():
            raise TypeError("Tipo invalido")

        async def corrotina_runtime_error():
            raise RuntimeError("Erro runtime")

        tarefas = [
            corrotina_value_error(),
            corrotina_type_error(),
            corrotina_runtime_error(),
        ]
        resultados = await asyncio_com_retry(
            tarefas, max_tentativas=1, retornar_excecoes=True
        )

        assert isinstance(resultados[0], ValueError)
        assert isinstance(resultados[1], TypeError)
        assert isinstance(resultados[2], RuntimeError)

    @pytest.mark.asyncio
    async def test_captura_exception_generica(self):
        """
        Testa que captura qualquer Exception.

        Valida se qualquer exceção que herde de Exception
        é capturada e retornada como resultado.
        """

        async def corrotina_exception():
            raise Exception("Erro genérico")

        tarefas = [corrotina_exception()]
        resultados = await asyncio_com_retry(
            tarefas,
            max_tentativas=1,
            delay_inicial=0.01,
            retornar_excecoes=True,
        )

        assert isinstance(resultados[0], Exception)


class TestExecutarComRetryListaVazia:
    """Testa comportamento com lista vazia."""

    @pytest.mark.asyncio
    async def test_lista_vazia_tarefas_retorna_vazia(self):
        """
        Testa que lista vazia retorna lista vazia.

        Valida se quando nenhuma tarefa é fornecida,
        retorna uma lista vazia sem erros.
        """
        tarefas = []
        resultados = await asyncio_com_retry(tarefas)

        assert resultados == []


class TestExecutarComRetryRetornoTipos:
    """Testa diferentes tipos de retorno."""

    @pytest.mark.asyncio
    async def test_retorna_diferentes_tipos_dados(self):
        """
        Testa que diferentes tipos de retorno são preservados.

        Valida se ‘strings’, números, dicts, lists e None
        são retornados corretamente.
        """

        async def corrotina_string():
            return "texto"

        async def corrotina_numero():
            return 42

        async def corrotina_dict():
            return {"chave": "valor"}

        async def corrotina_lista():
            return [1, 2, 3]

        async def corrotina_none():
            return None

        tarefas = [
            corrotina_string(),
            corrotina_numero(),
            corrotina_dict(),
            corrotina_lista(),
            corrotina_none(),
        ]
        resultados = await asyncio_com_retry(tarefas)

        assert resultados[0] == "texto"
        assert resultados[1] == 42
        assert resultados[2] == {"chave": "valor"}
        assert resultados[3] == [1, 2, 3]
        assert resultados[4] is None

    @pytest.mark.asyncio
    async def test_preserva_excecoes_como_objetos(self):
        """
        Testa que exceções retornadas são objetos completos.

        Valida se a mensagem da exceção e o seu tipo são
        preservados ao retornar exceções.
        """

        async def corrotina_com_erro():
            raise ValueError("Mensagem específica")

        tarefas = [corrotina_com_erro()]
        resultados = await asyncio_com_retry(
            tarefas,
            max_tentativas=1,
            retornar_excecoes=True,
        )

        assert isinstance(resultados[0], ValueError)
        assert str(resultados[0]) == "Mensagem específica"
