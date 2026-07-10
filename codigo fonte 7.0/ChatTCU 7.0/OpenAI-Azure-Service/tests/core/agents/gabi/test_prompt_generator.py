"""
Testes para o módulo PromptGenerator.

Este módulo testa a classe PromptGenerator que é responsável por gerar
prompts para processamento de áudio/vídeo do GABI (Assistente de Gestão de Áudio e Vídeo).
"""

import pytest

from src.core.agents.gabi.prompt_generator import PromptGenerator


class TestPromptGeneratorInit:
    """Testa a inicialização do PromptGenerator."""

    def test_inicializa_com_tipo_geral(self):
        """Testa inicialização com tipo de mídia 'conteudo_diverso'."""
        generator = PromptGenerator("conteudo_diverso")
        assert generator.type_of_media == "conteudo_diverso"

    def test_inicializa_com_tipo_reuniao(self):
        """Testa inicialização com tipo de mídia 'reuniao'."""
        generator = PromptGenerator("reuniao")
        assert generator.type_of_media == "reuniao"

    def test_inicializa_com_tipo_invalido(self):
        """Testa que inicialização com tipo inválido não falha na construção."""
        generator = PromptGenerator("tipo_invalido")
        assert generator.type_of_media == "tipo_invalido"


class TestPromptGeneratorGetSizeOf:
    """Testa o método get_size_of do PromptGenerator."""

    def test_get_size_of_conteudo_diverso(self):
        """Testa tamanho da lista de prompts para 'conteudo_diverso'."""
        generator = PromptGenerator("conteudo_diverso")
        size = generator.get_size_of()
        # De acordo com env.py, 'conteudo_diverso' tem 1 prompt
        assert size == 1
        assert isinstance(size, int)

    def test_get_size_of_reuniao(self):
        """Testa tamanho da lista de prompts para 'reuniao'."""
        generator = PromptGenerator("reuniao")
        size = generator.get_size_of()
        # De acordo com env.py, 'reuniao' tem 3 prompts
        assert size == 3
        assert isinstance(size, int)

    def test_get_size_of_tipo_invalido_levanta_erro(self):
        """Testa que get_size_of com tipo inválido levanta ValueError."""
        generator = PromptGenerator("tipo_invalido")
        with pytest.raises(ValueError) as exc_info:
            generator.get_size_of()

        assert "Invalid media type: tipo_invalido" in str(exc_info.value)
        assert "Valid types are:" in str(exc_info.value)

    def test_get_size_of_erro_contem_tipos_validos(self):
        """Testa que mensagem de erro contém os tipos válidos."""
        generator = PromptGenerator("inexistente")
        with pytest.raises(ValueError) as exc_info:
            generator.get_size_of()

        error_message = str(exc_info.value)
        assert "conteudo_diverso" in error_message
        assert "reuniao" in error_message


class TestPromptGeneratorGetPromptsAndFunctions:
    """Testa o método get_prompts_and_functions do PromptGenerator."""

    def test_get_prompts_and_functions_conteudo_diverso(self):
        """Testa obtenção de prompts e funções para 'conteudo_diverso'."""
        generator = PromptGenerator("conteudo_diverso")
        prompts = generator.get_prompts_and_functions()

        assert isinstance(prompts, list)
        assert len(prompts) == 1

        # Verifica estrutura do primeiro prompt
        primeiro_prompt = prompts[0]
        assert isinstance(primeiro_prompt, dict)
        assert "stage" in primeiro_prompt
        assert "prompt" in primeiro_prompt
        assert "function" in primeiro_prompt
        assert "cascade" in primeiro_prompt
        assert primeiro_prompt["stage"] == "Resumos-Destaques"

    def test_get_prompts_and_functions_reuniao(self):
        """Testa obtenção de prompts e funções para 'reuniao'."""
        generator = PromptGenerator("reuniao")
        prompts = generator.get_prompts_and_functions()

        assert isinstance(prompts, list)
        assert len(prompts) == 3

        # Verifica estrutura e estágios de cada prompt
        stages = [p["stage"] for p in prompts]
        assert "Participantes" in stages
        assert "Objetivos-Resumo" in stages
        assert "Destaques-Conclusões" in stages

    def test_get_prompts_and_functions_contem_campos_obrigatorios(self):
        """Testa que cada prompt contém os campos obrigatórios."""
        generator = PromptGenerator("reuniao")
        prompts = generator.get_prompts_and_functions()

        campos_obrigatorios = [
            "stage",
            "msg-start-node",
            "msg-end-node",
            "prompt",
            "function",
            "cascade",
        ]

        for prompt in prompts:
            for campo in campos_obrigatorios:
                assert campo in prompt, f"Campo '{campo}' não encontrado no prompt"

    def test_get_prompts_and_functions_tipo_invalido_levanta_erro(self):
        """Testa que get_prompts_and_functions com tipo inválido levanta ValueError."""
        generator = PromptGenerator("tipo_invalido")
        with pytest.raises(ValueError) as exc_info:
            generator.get_prompts_and_functions()

        assert "Invalid media type: tipo_invalido" in str(exc_info.value)
        assert "Valid types are:" in str(exc_info.value)

    def test_get_prompts_and_functions_retorna_copia_ou_referencia(self):
        """Testa que o método retorna a lista de prompts."""
        generator = PromptGenerator("conteudo_diverso")
        prompts1 = generator.get_prompts_and_functions()
        prompts2 = generator.get_prompts_and_functions()

        # Verifica que ambas retornam a mesma estrutura
        assert prompts1 == prompts2
        assert len(prompts1) == len(prompts2)


class TestPromptGeneratorGetAsyncGeneratorPromptsAndFunctions:
    """Testa o método assíncrono get_async_generator_prompts_and_functions."""

    @pytest.mark.asyncio
    async def test_async_generator_conteudo_diverso(self):
        """Testa gerador assíncrono para 'conteudo_diverso'."""
        generator = PromptGenerator("conteudo_diverso")
        prompts = []

        async for prompt in generator.get_async_generator_prompts_and_functions():
            prompts.append(prompt)

        assert len(prompts) == 1
        assert prompts[0]["stage"] == "Resumos-Destaques"

    @pytest.mark.asyncio
    async def test_async_generator_reuniao(self):
        """Testa gerador assíncrono para 'reuniao'."""
        generator = PromptGenerator("reuniao")
        prompts = []

        async for prompt in generator.get_async_generator_prompts_and_functions():
            prompts.append(prompt)

        assert len(prompts) == 3

        stages = [p["stage"] for p in prompts]
        assert stages == ["Participantes", "Objetivos-Resumo", "Destaques-Conclusões"]

    @pytest.mark.asyncio
    async def test_async_generator_tipo_invalido_levanta_erro(self):
        """Testa que gerador assíncrono com tipo inválido levanta ValueError."""
        generator = PromptGenerator("tipo_invalido")

        with pytest.raises(ValueError) as exc_info:
            async for _ in generator.get_async_generator_prompts_and_functions():
                pass

        assert "Invalid media type: tipo_invalido" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_async_generator_ordem_correta(self):
        """Testa que o gerador assíncrono retorna prompts na ordem correta."""
        generator = PromptGenerator("reuniao")
        prompts = []

        async for prompt in generator.get_async_generator_prompts_and_functions():
            prompts.append(prompt["stage"])

        # Verifica ordem esperada
        assert prompts == ["Participantes", "Objetivos-Resumo", "Destaques-Conclusões"]

    @pytest.mark.asyncio
    async def test_async_generator_cada_item_eh_dict(self):
        """Testa que cada item gerado é um dicionário válido."""
        generator = PromptGenerator("reuniao")

        async for prompt in generator.get_async_generator_prompts_and_functions():
            assert isinstance(prompt, dict)
            assert "stage" in prompt
            assert "prompt" in prompt
            assert "function" in prompt
            assert "cascade" in prompt

    @pytest.mark.asyncio
    async def test_async_generator_pode_ser_iterado_multiplas_vezes(self):
        """Testa que o gerador pode ser chamado múltiplas vezes."""
        generator = PromptGenerator("conteudo_diverso")

        # Primeira iteração
        prompts1 = []
        async for prompt in generator.get_async_generator_prompts_and_functions():
            prompts1.append(prompt)

        # Segunda iteração
        prompts2 = []
        async for prompt in generator.get_async_generator_prompts_and_functions():
            prompts2.append(prompt)

        assert len(prompts1) == len(prompts2) == 1
        assert prompts1[0] == prompts2[0]


class TestPromptGeneratorIntegracao:
    """Testes de integração entre os métodos do PromptGenerator."""

    def test_get_size_of_corresponde_ao_tamanho_da_lista(self):
        """Testa que get_size_of retorna o tamanho correto da lista de prompts."""
        for tipo in ["conteudo_diverso", "reuniao"]:
            generator = PromptGenerator(tipo)
            size = generator.get_size_of()
            prompts = generator.get_prompts_and_functions()
            assert size == len(prompts)

    @pytest.mark.asyncio
    async def test_async_generator_retorna_mesmos_items_que_get_prompts(self):
        """Testa que o gerador assíncrono retorna os mesmos items que get_prompts_and_functions."""
        generator = PromptGenerator("reuniao")

        # Obtém via método síncrono
        prompts_sync = generator.get_prompts_and_functions()

        # Obtém via gerador assíncrono
        prompts_async = []
        async for prompt in generator.get_async_generator_prompts_and_functions():
            prompts_async.append(prompt)

        assert len(prompts_sync) == len(prompts_async)
        assert prompts_sync == prompts_async

    def test_todos_os_erros_tem_mesma_mensagem(self):
        """Testa que todos os métodos levantam ValueError com mesma mensagem para tipo inválido."""
        generator = PromptGenerator("tipo_invalido")

        # Testa get_size_of
        with pytest.raises(ValueError) as exc1:
            generator.get_size_of()

        # Testa get_prompts_and_functions
        with pytest.raises(ValueError) as exc2:
            generator.get_prompts_and_functions()

        # As mensagens devem ser consistentes
        assert str(exc1.value) == str(exc2.value)

    @pytest.mark.asyncio
    async def test_validacao_de_tipo_antes_de_processar(self):
        """Testa que a validação de tipo ocorre antes de qualquer processamento."""
        generator = PromptGenerator("tipo_invalido")

        # Deve falhar imediatamente ao tentar iterar
        with pytest.raises(ValueError):
            async for _ in generator.get_async_generator_prompts_and_functions():
                # Não deve chegar aqui
                pytest.fail("Não deveria ter iterado sobre tipo inválido")


class TestPromptGeneratorCamposEspecificos:
    """Testa campos específicos dos prompts."""

    def test_conteudo_diverso_nao_tem_function(self):
        """Testa que 'conteudo_diverso' não tem function definida."""
        generator = PromptGenerator("conteudo_diverso")
        prompts = generator.get_prompts_and_functions()

        for prompt in prompts:
            assert prompt["function"] == ""

    def test_reuniao_primeiro_prompt_tem_function(self):
        """Testa que o primeiro prompt de 'reuniao' tem function."""
        generator = PromptGenerator("reuniao")
        prompts = generator.get_prompts_and_functions()

        # Primeiro prompt (Participantes) deve ter function
        assert prompts[0]["function"] == "extract_participants"

    def test_cascade_sempre_false(self):
        """Testa que o campo cascade é sempre False."""
        for tipo in ["conteudo_diverso", "reuniao"]:
            generator = PromptGenerator(tipo)
            prompts = generator.get_prompts_and_functions()

            for prompt in prompts:
                assert prompt["cascade"] is False

    def test_todos_prompts_tem_msg_start_e_end(self):
        """Testa que todos os prompts têm msg-start-node e msg-end-node."""
        for tipo in ["conteudo_diverso", "reuniao"]:
            generator = PromptGenerator(tipo)
            prompts = generator.get_prompts_and_functions()

            for prompt in prompts:
                assert "msg-start-node" in prompt
                assert "msg-end-node" in prompt
                assert isinstance(prompt["msg-start-node"], str)
                assert isinstance(prompt["msg-end-node"], str)
                assert len(prompt["msg-start-node"]) > 0
                assert len(prompt["msg-end-node"]) > 0
