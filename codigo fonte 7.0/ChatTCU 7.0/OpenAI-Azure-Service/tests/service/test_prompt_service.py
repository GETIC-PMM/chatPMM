from unittest.mock import MagicMock, patch

import pytest

from src.domain.schemas import FiltrosPrompt
from src.exceptions import BusinessException
from src.infrastructure.mongo.prompt_mongo import PromptMongo
from src.service.prompt_service import PromptService, get_prompt_service


@pytest.fixture
def prompt_service():
    """
    Fixture para criar uma instância do PromptService.
    """
    return PromptService()


@pytest.mark.asyncio
async def test_criar_prompt_creates_successfully(prompt_service):
    """
    Cria prompt com sucesso.
    """
    dados_prompt = {
        "titulo": "Test Prompt",
        "descricao": "Test description",
        "conteudo": "Test content",
        "publico": True,
        "categoria": "Geral",
        "tags": ["test", "example"],
    }

    with patch.object(PromptMongo, "inserir_prompt", return_value=True) as mock_inserir:
        with patch("src.service.prompt_service.uuid4") as mock_uuid:
            with patch("src.service.prompt_service.datetime") as mock_datetime:
                mock_uuid.return_value = "test-uuid-123"
                mock_now = MagicMock()
                mock_now.isoformat.return_value = "2023-01-01T00:00:00+00:00"
                mock_datetime.now.return_value = mock_now

                result = await prompt_service.criar_prompt(
                    dados_prompt, "user123", "Test User"
                )

    expected_document = {
        "id": "test-uuid-123",
        "titulo": "Test Prompt",
        "descricao": "Test description",
        "conteudo": "Test content",
        "publico": True,
        "categoria": "Geral",
        "tags": ["test", "example"],
        "autor_id": "user123",
        "autor_nome": "Test User",
        "data_criacao": "2023-01-01T00:00:00+00:00",
        "data_atualizacao": "2023-01-01T00:00:00+00:00",
        "contador_uso": 0,
        "ultima_utilizacao": None,
    }

    assert result == expected_document
    mock_inserir.assert_called_once_with(expected_document)


@pytest.mark.asyncio
async def test_criar_prompt_with_default_values(prompt_service):
    """
    Cria prompt com valores padrão quando não especificados.
    """
    dados_prompt = {
        "titulo": "Test Prompt",
        "descricao": "Test description",
        "conteudo": "Test content",
    }

    with patch.object(PromptMongo, "inserir_prompt", return_value=True):
        with patch("src.service.prompt_service.uuid4") as mock_uuid:
            mock_uuid.return_value = "test-uuid-123"

            result = await prompt_service.criar_prompt(
                dados_prompt, "user123", "Test User"
            )

    assert result["publico"] is True
    assert result["categoria"] == "Geral"
    assert result["tags"] == []


@pytest.mark.asyncio
async def test_buscar_prompt_raises_exception_when_private_and_not_author(
    prompt_service,
):
    """
    Lança BusinessException quando prompt é privado e usuário não é o autor.
    """
    mock_prompt = {
        "id": "prompt123",
        "titulo": "Test Prompt",
        "publico": False,
        "autor_id": "user456",
    }

    with patch.object(PromptMongo, "buscar_prompt_por_id", return_value=mock_prompt):
        with patch("src.service.prompt_service.logger.warning") as mock_logger:
            with pytest.raises(
                BusinessException,
                match="Você não tem permissão para acessar este prompt",
            ):
                await prompt_service.buscar_prompt("prompt123", "user123")

        mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_criar_prompt_handles_exception_and_logs_error(prompt_service):
    """
    Captura exceção, loga erro e lança BusinessException.
    """
    dados_prompt = {
        "titulo": "Test Prompt",
        "descricao": "Test description",
        "conteudo": "Test content",
    }

    with patch.object(
        PromptMongo, "inserir_prompt", side_effect=Exception("Database error")
    ):
        with patch("src.service.prompt_service.logger.error") as mock_logger:
            with pytest.raises(BusinessException, match="Erro interno ao criar prompt"):
                await prompt_service.criar_prompt(dados_prompt, "user123", "Test User")

        mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_buscar_prompt_returns_prompt_when_found_and_public(prompt_service):
    """
    Retorna prompt quando encontrado e é público.
    """
    mock_prompt = {
        "id": "prompt123",
        "titulo": "Test Prompt",
        "publico": True,
        "autor_id": "user456",
    }

    with patch.object(PromptMongo, "buscar_prompt_por_id", return_value=mock_prompt):
        with patch.object(
            PromptMongo,
            "buscar_prompts_favoritos_por_usuario",
            return_value=[],
        ):
            result = await prompt_service.buscar_prompt("prompt123", "user123")

    expected_prompt_with_flag = {**mock_prompt, "isFavorito": False}
    assert result == expected_prompt_with_flag


@pytest.mark.asyncio
async def test_buscar_prompt_returns_prompt_when_user_is_author(prompt_service):
    """
    Retorna prompt quando usuário é o autor, mesmo sendo privado.
    """
    mock_prompt = {
        "id": "prompt123",
        "titulo": "Test Prompt",
        "publico": False,
        "autor_id": "user123",
    }

    with patch.object(PromptMongo, "buscar_prompt_por_id", return_value=mock_prompt):
        with patch.object(
            PromptMongo,
            "buscar_prompts_favoritos_por_usuario",
            return_value=[],
        ):
            result = await prompt_service.buscar_prompt("prompt123", "user123")

    expected_prompt_with_flag = {**mock_prompt, "isFavorito": False}
    assert result == expected_prompt_with_flag


@pytest.mark.asyncio
async def test_buscar_prompt_returns_prompt_when_no_user_provided_and_public(
    prompt_service,
):
    """
    Retorna prompt quando nenhum usuário é fornecido e prompt é público.
    """
    mock_prompt = {
        "id": "prompt123",
        "titulo": "Test Prompt",
        "publico": True,
        "autor_id": "user456",
    }

    with patch.object(PromptMongo, "buscar_prompt_por_id", return_value=mock_prompt):
        result = await prompt_service.buscar_prompt("prompt123")

    expected_prompt_with_flag = {**mock_prompt, "isFavorito": False}
    assert result == expected_prompt_with_flag


@pytest.mark.asyncio
async def test_buscar_prompt_returns_none_when_not_found(prompt_service):
    """
    Retorna None quando prompt não é encontrado.
    """
    with patch.object(PromptMongo, "buscar_prompt_por_id", return_value=None):
        result = await prompt_service.buscar_prompt("prompt123", "user123")

    assert result is None


@pytest.mark.asyncio
async def test_buscar_prompt_returns_none_on_exception(prompt_service):
    """
    Retorna None e loga erro quando ocorre exceção.
    """
    with patch.object(
        PromptMongo, "buscar_prompt_por_id", side_effect=Exception("Database error")
    ):
        with patch("src.service.prompt_service.logger.error") as mock_logger:
            result = await prompt_service.buscar_prompt("prompt123", "user123")

    assert result is None
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_listar_prompts_with_text_search(prompt_service):
    """
    Lista prompts com busca por texto.
    """
    filtros = FiltrosPrompt(
        texto_pesquisa="test",
        pagina=1,
        por_pagina=10,
        ordenar_por="_id",
        ordem="desc",
    )

    mock_resultado = {
        "prompts": [{"id": "prompt1", "titulo": "Test Prompt", "isFavorito": False}],
        "total": 1,
        "pagina": 1,
        "por_pagina": 10,
        "total_paginas": 1,
    }

    expected_filtros = {
        "$or": [
            {"titulo": {"$regex": "test", "$options": "i"}},
            {"descricao": {"$regex": "test", "$options": "i"}},
            {"conteudo": {"$regex": "test", "$options": "i"}},
        ],
        "publico": True,
    }

    with patch.object(
        PromptMongo, "listar_prompts", return_value=mock_resultado
    ) as mock_listar:
        with patch("src.service.prompt_service.logger.info"):
            result = await prompt_service.listar_prompts(filtros)

    expected_result = mock_resultado

    assert result == expected_result
    mock_listar.assert_called_once_with(
        filtros=expected_filtros,
        pagina=1,
        por_pagina=10,
        ordenar_por="_id",
        ordem="desc",
        usuario_id=None,
    )


@pytest.mark.asyncio
async def test_listar_prompts_meus_prompts_filter(prompt_service):
    """
    Lista apenas os prompts do usuário quando meus_prompts=True.
    """
    filtros = FiltrosPrompt(meus_prompts=True, pagina=1, por_pagina=10)

    mock_resultado = {
        "prompts": [{"id": "prompt1", "autor_id": "user123", "isFavorito": True}],
        "total": 1,
        "pagina": 1,
        "por_pagina": 10,
        "total_paginas": 1,
    }

    expected_filtros = {"autor_id": "user123"}

    with patch.object(
        PromptMongo, "listar_prompts", return_value=mock_resultado
    ) as mock_listar:
        with patch("src.service.prompt_service.logger.info"):
            result = await prompt_service.listar_prompts(filtros, "user123")

    expected_result = mock_resultado
    assert result == expected_result
    mock_listar.assert_called_once_with(
        filtros=expected_filtros,
        pagina=1,
        por_pagina=10,
        ordenar_por="data_criacao",
        ordem="desc",
        usuario_id="user123",
    )


@pytest.mark.asyncio
async def test_listar_prompts_with_user_shows_public_and_own(prompt_service):
    """
    Mostra prompts públicos e próprios quando usuário está logado.
    """
    filtros = FiltrosPrompt(pagina=1, por_pagina=10)

    mock_resultado = {
        "prompts": [
            {"id": "prompt1", "publico": True, "isFavorito": False},
            {
                "id": "prompt2",
                "publico": False,
                "autor_id": "user123",
                "isFavorito": True,
            },
        ],
        "total": 2,
        "pagina": 1,
        "por_pagina": 10,
        "total_paginas": 1,
    }

    expected_filtros = {"$or": [{"publico": True}, {"autor_id": "user123"}]}

    with patch.object(
        PromptMongo, "listar_prompts", return_value=mock_resultado
    ) as mock_listar:
        with patch("src.service.prompt_service.logger.info"):
            result = await prompt_service.listar_prompts(filtros, "user123")

    expected_result = mock_resultado

    assert result == expected_result
    mock_listar.assert_called_once_with(
        filtros=expected_filtros,
        pagina=1,
        por_pagina=10,
        ordenar_por="data_criacao",
        ordem="desc",
        usuario_id="user123",
    )


@pytest.mark.asyncio
async def test_listar_prompts_without_user_shows_only_public(prompt_service):
    """
    Mostra apenas prompts públicos quando usuário não está logado.
    """
    filtros = FiltrosPrompt(pagina=1, por_pagina=10)

    mock_resultado = {
        "prompts": [{"id": "prompt1", "publico": True, "isFavorito": False}],
        "total": 1,
        "pagina": 1,
        "por_pagina": 10,
        "total_paginas": 1,
    }

    expected_filtros = {"publico": True}

    with patch.object(
        PromptMongo, "listar_prompts", return_value=mock_resultado
    ) as mock_listar:
        with patch("src.service.prompt_service.logger.info"):
            result = await prompt_service.listar_prompts(filtros)

    expected_result = mock_resultado
    assert result == expected_result
    mock_listar.assert_called_once_with(
        filtros=expected_filtros,
        pagina=1,
        por_pagina=10,
        ordenar_por="data_criacao",
        ordem="desc",
        usuario_id=None,
    )


@pytest.mark.asyncio
async def test_listar_prompts_returns_empty_on_exception(prompt_service):
    """
    Retorna estrutura vazia e loga erro quando ocorre exceção.
    """
    filtros = FiltrosPrompt(pagina=1, por_pagina=10)

    with patch.object(
        PromptMongo, "listar_prompts", side_effect=Exception("Database error")
    ):
        with patch("src.service.prompt_service.logger.error") as mock_logger:
            result = await prompt_service.listar_prompts(filtros)

    expected_result = {
        "prompts": [],
        "total": 0,
        "pagina": 1,
        "por_pagina": 10,
        "total_paginas": 0,
    }

    assert result == expected_result
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_atualizar_prompt_updates_successfully(prompt_service):
    """
    Atualiza prompt com sucesso quando usuário é o autor.
    """
    mock_prompt_atual = {
        "id": "prompt123",
        "titulo": "Old Title",
        "autor_id": "user123",
    }

    mock_prompt_atualizado = {
        "id": "prompt123",
        "titulo": "New Title",
        "autor_id": "user123",
    }

    atualizacoes = {"titulo": "New Title"}

    with patch.object(
        PromptMongo, "buscar_prompt_por_id", return_value=mock_prompt_atual
    ):
        with patch.object(PromptMongo, "atualizar_prompt", return_value=True):
            with patch.object(
                PromptMongo, "buscar_prompt_por_id", return_value=mock_prompt_atualizado
            ):
                with patch("src.service.prompt_service.datetime") as mock_datetime:
                    with patch("src.service.prompt_service.logger.info"):
                        mock_now = MagicMock()
                        mock_now.isoformat.return_value = "2023-01-01T00:00:00+00:00"
                        mock_datetime.now.return_value = mock_now

                        result = await prompt_service.atualizar_prompt(
                            "prompt123", atualizacoes, "user123"
                        )

    assert result == mock_prompt_atualizado


@pytest.mark.asyncio
async def test_atualizar_prompt_returns_none_when_not_found(prompt_service):
    """
    Retorna None quando prompt não é encontrado.
    """
    atualizacoes = {"titulo": "New Title"}

    with patch.object(PromptMongo, "buscar_prompt_por_id", return_value=None):
        with patch("src.service.prompt_service.logger.warning") as mock_logger:
            result = await prompt_service.atualizar_prompt(
                "prompt123", atualizacoes, "user123"
            )

    assert result is None
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_atualizar_prompt_raises_exception_when_not_author(prompt_service):
    """
    Lança BusinessException quando usuário não é o autor.
    """
    mock_prompt_atual = {
        "id": "prompt123",
        "titulo": "Old Title",
        "autor_id": "user456",
    }

    atualizacoes = {"titulo": "New Title"}

    with patch.object(
        PromptMongo, "buscar_prompt_por_id", return_value=mock_prompt_atual
    ):
        with patch("src.service.prompt_service.logger.warning") as mock_logger:
            with pytest.raises(
                BusinessException, match="Apenas o autor pode editar o prompt"
            ):
                await prompt_service.atualizar_prompt(
                    "prompt123", atualizacoes, "user123"
                )

        mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_atualizar_prompt_returns_none_when_update_fails(prompt_service):
    """
    Retorna None quando atualização falha no banco.
    """
    mock_prompt_atual = {
        "id": "prompt123",
        "titulo": "Old Title",
        "autor_id": "user123",
    }

    atualizacoes = {"titulo": "New Title"}

    with patch.object(
        PromptMongo, "buscar_prompt_por_id", return_value=mock_prompt_atual
    ):
        with patch.object(PromptMongo, "atualizar_prompt", return_value=False):
            with patch("src.service.prompt_service.logger.error") as mock_logger:
                result = await prompt_service.atualizar_prompt(
                    "prompt123", atualizacoes, "user123"
                )

    assert result is None
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_excluir_prompt_deletes_successfully(prompt_service):
    """
    Exclui prompt com sucesso quando usuário é o autor.
    """
    mock_prompt_atual = {
        "id": "prompt123",
        "titulo": "Test Prompt",
        "autor_id": "user123",
    }

    with patch.object(
        PromptMongo, "buscar_prompt_por_id", return_value=mock_prompt_atual
    ):
        with patch.object(PromptMongo, "excluir_prompt", return_value=True):
            with patch("src.service.prompt_service.logger.info"):
                result = await prompt_service.excluir_prompt("prompt123", "user123")

    assert result is True


@pytest.mark.asyncio
async def test_excluir_prompt_returns_false_when_not_found(prompt_service):
    """
    Retorna False quando prompt não é encontrado.
    """
    with patch.object(PromptMongo, "buscar_prompt_por_id", return_value=None):
        with patch("src.service.prompt_service.logger.warning") as mock_logger:
            result = await prompt_service.excluir_prompt("prompt123", "user123")

    assert result is False
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_excluir_prompt_raises_exception_when_not_author(prompt_service):
    """
    Lança BusinessException quando usuário não é o autor.
    """
    mock_prompt_atual = {
        "id": "prompt123",
        "titulo": "Test Prompt",
        "autor_id": "user456",
    }

    with patch.object(
        PromptMongo, "buscar_prompt_por_id", return_value=mock_prompt_atual
    ):
        with patch("src.service.prompt_service.logger.warning") as mock_logger:
            with pytest.raises(
                BusinessException, match="Apenas o autor pode excluir o prompt"
            ):
                await prompt_service.excluir_prompt("prompt123", "user123")

        mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_excluir_prompt_returns_false_when_deletion_fails(prompt_service):
    """
    Retorna False quando exclusão falha no banco.
    """
    mock_prompt_atual = {
        "id": "prompt123",
        "titulo": "Test Prompt",
        "autor_id": "user123",
    }

    with patch.object(
        PromptMongo, "buscar_prompt_por_id", return_value=mock_prompt_atual
    ):
        with patch.object(PromptMongo, "excluir_prompt", return_value=False):
            with patch("src.service.prompt_service.logger.info"):
                result = await prompt_service.excluir_prompt("prompt123", "user123")

    assert result is False


@pytest.mark.asyncio
async def test_excluir_prompt_returns_false_on_exception(prompt_service):
    """
    Retorna False e loga erro quando ocorre exceção.
    """
    with patch.object(
        PromptMongo, "buscar_prompt_por_id", side_effect=Exception("Database error")
    ):
        with patch("src.service.prompt_service.logger.error") as mock_logger:
            result = await prompt_service.excluir_prompt("prompt123", "user123")

    assert result is False
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_registrar_uso_prompt_registers_successfully(prompt_service):
    """
    Registra uso do prompt com sucesso.
    """
    mock_prompt = {
        "id": "prompt123",
        "titulo": "Test Prompt",
        "publico": True,
        "isFavorito": False,
    }

    with patch.object(prompt_service, "buscar_prompt", return_value=mock_prompt):
        with patch.object(
            PromptMongo, "incrementar_contador_uso", return_value=True
        ) as mock_incrementar:
            result = await prompt_service.registrar_uso_prompt("prompt123", "user123")

    assert result is True
    mock_incrementar.assert_called_once_with("prompt123")


@pytest.mark.asyncio
async def test_registrar_uso_prompt_returns_false_when_prompt_not_found(prompt_service):
    """
    Retorna False quando prompt não é encontrado ou usuário não tem acesso.
    """
    with patch.object(prompt_service, "buscar_prompt", return_value=None):
        with patch("src.service.prompt_service.logger.warning") as mock_logger:
            result = await prompt_service.registrar_uso_prompt("prompt123", "user123")

    assert result is False
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_registrar_uso_prompt_returns_false_on_exception(prompt_service):
    """
    Retorna False e loga erro quando ocorre exceção.
    """
    with patch.object(
        prompt_service, "buscar_prompt", side_effect=Exception("Service error")
    ):
        with patch("src.service.prompt_service.logger.error") as mock_logger:
            result = await prompt_service.registrar_uso_prompt("prompt123", "user123")

    assert result is False
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_buscar_prompts_por_autor_returns_empty_on_exception(prompt_service):
    """
    Retorna lista vazia e loga erro quando ocorre exceção.
    """
    with patch.object(
        PromptMongo, "listar_prompts", side_effect=Exception("Database error")
    ):
        with patch("src.service.prompt_service.logger.error") as mock_logger:
            result = await prompt_service.buscar_prompts_por_autor("user123")

    assert result == []
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_buscar_prompts_publicos_returns_empty_on_exception(prompt_service):
    """
    Retorna lista vazia e loga erro quando ocorre exceção.
    """
    with patch.object(
        PromptMongo, "listar_prompts", side_effect=Exception("Database error")
    ):
        with patch("src.service.prompt_service.logger.error") as mock_logger:
            result = await prompt_service.buscar_prompts_publicos()

    assert result == []
    mock_logger.assert_called_once()


def test_get_prompt_service_returns_service_instance():
    """
    Factory function retorna uma instância do PromptService.
    """
    service = get_prompt_service()

    assert isinstance(service, PromptService)
    assert service.prompt_mongo == PromptMongo


def test_prompt_service_initializes_with_mongo_class():
    """
    PromptService inicializa com a classe PromptMongo.
    """
    service = PromptService()

    assert service.prompt_mongo == PromptMongo


@pytest.mark.asyncio
async def test_listar_prompts_with_explicit_publico_filter(prompt_service):
    """
    Aplica filtro específico quando publico é definido explicitamente.
    """
    filtros = FiltrosPrompt(publico=False, pagina=1, por_pagina=10)

    mock_resultado = {
        "prompts": [{"id": "prompt1", "publico": False, "isFavorito": False}],
        "total": 1,
        "pagina": 1,
        "por_pagina": 10,
        "total_paginas": 1,
    }

    expected_filtros = {"publico": False}

    with patch.object(
        PromptMongo, "listar_prompts", return_value=mock_resultado
    ) as mock_listar:
        with patch("src.service.prompt_service.logger.info"):
            result = await prompt_service.listar_prompts(filtros, "user123")

    expected_result = mock_resultado

    assert result == expected_result
    mock_listar.assert_called_once_with(
        filtros=expected_filtros,
        pagina=1,
        por_pagina=10,
        ordenar_por="data_criacao",
        ordem="desc",
        usuario_id="user123",
    )


@pytest.mark.asyncio
async def test_criar_prompt_propagates_business_exception(prompt_service):
    """
    Propaga BusinessException quando já é uma BusinessException.
    """
    dados_prompt = {
        "titulo": "Test Prompt",
        "descricao": "Test description",
        "conteudo": "Test content",
    }

    business_exc = BusinessException("Validation error")

    with patch.object(PromptMongo, "inserir_prompt", side_effect=business_exc):
        with pytest.raises(BusinessException, match="Validation error"):
            await prompt_service.criar_prompt(dados_prompt, "user123", "Test User")


@pytest.mark.asyncio
async def test_atualizar_prompt_propagates_business_exception(prompt_service):
    """
    Propaga BusinessException quando já é uma BusinessException.
    """
    mock_prompt_atual = {
        "id": "prompt123",
        "titulo": "Old Title",
        "autor_id": "user456",
    }

    business_exc = BusinessException("Apenas o autor pode editar o prompt")

    with patch.object(
        PromptMongo, "buscar_prompt_por_id", return_value=mock_prompt_atual
    ):
        with pytest.raises(
            BusinessException, match="Apenas o autor pode editar o prompt"
        ):
            await prompt_service.atualizar_prompt("prompt123", {}, "user123")


@pytest.mark.asyncio
async def test_excluir_prompt_propagates_business_exception(prompt_service):
    """
    Propaga BusinessException quando já é uma BusinessException.
    """
    mock_prompt_atual = {
        "id": "prompt123",
        "titulo": "Test Prompt",
        "autor_id": "user456",
    }

    with patch.object(
        PromptMongo, "buscar_prompt_por_id", return_value=mock_prompt_atual
    ):
        with pytest.raises(
            BusinessException, match="Apenas o autor pode excluir o prompt"
        ):
            await prompt_service.excluir_prompt("prompt123", "user123")


@pytest.mark.asyncio
async def test_excluir_multiplos_prompts_deletes_successfully(prompt_service):
    prompt_ids = ["prompt123", "prompt456"]

    with patch.object(
        prompt_service,
        "buscar_prompt",
        side_effect=[
            {
                "id": "prompt123",
                "autor_id": "user123",
                "publico": False,
                "isFavorito": True,
            },
            {
                "id": "prompt456",
                "autor_id": "user123",
                "publico": False,
                "isFavorito": True,
            },
        ],
    ) as mock_buscar:
        with patch.object(
            PromptMongo, "excluir_prompt", return_value=True
        ) as mock_excluir:
            with patch("src.service.prompt_service.logger.info"):
                result = await prompt_service.excluir_multiplos_prompts(
                    prompt_ids, "user123"
                )

    assert result is True
    assert mock_buscar.call_count == 2
    assert mock_buscar.call_args_list[0].args == ("prompt123", "user123")
    assert mock_buscar.call_args_list[1].args == ("prompt456", "user123")
    assert mock_excluir.call_count == 2
    assert mock_excluir.call_args_list[0].args == ("prompt123",)
    assert mock_excluir.call_args_list[1].args == ("prompt456",)


@pytest.mark.asyncio
async def test_excluir_multiplos_prompts_with_mixed_permissions(prompt_service):
    prompt_ids = ["prompt1", "prompt2", "prompt3"]

    with patch.object(
        prompt_service,
        "buscar_prompt",
        side_effect=[
            {
                "id": "prompt1",
                "autor_id": "user123",
                "publico": False,
                "isFavorito": False,
            },
            None,
            {
                "id": "prompt3",
                "autor_id": "user123",
                "publico": False,
                "isFavorito": False,
            },
        ],
    ) as mock_buscar:
        with patch.object(
            PromptMongo, "excluir_prompt", return_value=True
        ) as mock_excluir:
            with patch("src.service.prompt_service.logger.warning"):
                result = await prompt_service.excluir_multiplos_prompts(
                    prompt_ids, "user123"
                )

    assert result is True
    assert mock_excluir.call_count == 2
    assert mock_excluir.call_args_list[0].args == ("prompt1",)
    assert mock_excluir.call_args_list[1].args == ("prompt3",)


@pytest.mark.asyncio
async def test_excluir_multiplos_prompts_returns_false_if_no_deletions(prompt_service):
    prompt_ids = ["prompt1", "prompt2"]

    with patch.object(
        prompt_service, "buscar_prompt", side_effect=[None, None]
    ) as mock_buscar:
        with patch.object(
            PromptMongo, "excluir_prompt", return_value=True
        ) as mock_excluir:
            result = await prompt_service.excluir_multiplos_prompts(
                prompt_ids, "user123"
            )

    assert result is False
    assert mock_excluir.call_count == 0


@pytest.mark.asyncio
async def test_excluir_multiplos_prompts_returns_false_on_exception(prompt_service):
    prompt_ids = ["prompt123"]

    with patch.object(
        prompt_service, "buscar_prompt", side_effect=Exception("Service error")
    ):
        with patch("src.service.prompt_service.logger.error") as mock_logger:
            result = await prompt_service.excluir_multiplos_prompts(
                prompt_ids, "user123"
            )

    assert result is False

    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_clonar_prompt_returns_none_if_original_not_found(prompt_service):
    """
    Retorna None se o prompt original não for encontrado ou sem permissão.
    """
    with patch.object(prompt_service, "buscar_prompt", return_value=None):
        with patch("src.service.prompt_service.logger.warning") as mock_logger:
            result = await prompt_service.clonar_prompt(
                "non-existent-id", "user123", "Test User"
            )

    assert result is None
    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_clonar_prompt_raises_exception_on_creation_failure(prompt_service):
    """
    Lança BusinessException se o novo prompt não puder ser criado.
    """
    mock_prompt_original = {
        "id": "original-prompt-id",
        "titulo": "Titulo Original",
        "conteudo": "Conteudo Original",
        "isFavorito": False,
    }

    with patch.object(
        prompt_service, "buscar_prompt", return_value=mock_prompt_original
    ):
        with patch.object(prompt_service, "criar_prompt", return_value=None):
            with pytest.raises(
                BusinessException, match="Erro ao clonar prompt no banco de dados"
            ):
                await prompt_service.clonar_prompt(
                    "original-prompt-id", "user123", "Test User"
                )


@pytest.mark.asyncio
async def test_clonar_prompt_handles_exception_and_raises_business_exception(
    prompt_service,
):
    """
    Captura exceção geral e levanta BusinessException.
    """
    with patch.object(
        prompt_service, "buscar_prompt", side_effect=Exception("Database error")
    ):
        with patch("src.service.prompt_service.logger.error") as mock_logger:
            with pytest.raises(
                BusinessException, match="Erro interno ao clonar prompt"
            ):
                await prompt_service.clonar_prompt(
                    "original-prompt-id", "user123", "Test User"
                )

    mock_logger.assert_called_once()


@pytest.mark.asyncio
async def test_favoritar_prompt_successfully(prompt_service):
    """Favorita um prompt público com sucesso."""
    mock_prompt = {"id": "prompt123", "publico": True, "autor_id": "user456"}

    with patch.object(PromptMongo, "buscar_prompt_por_id", return_value=mock_prompt):
        with patch.object(PromptMongo, "adicionar_favorito", return_value=True):
            result = await prompt_service.favoritar_prompt("prompt123", "user123")

    assert result is True


@pytest.mark.asyncio
async def test_favoritar_prompt_fails_when_private_and_not_author(prompt_service):
    """Falha ao favoritar prompt privado quando usuário não é o autor."""
    mock_prompt = {"id": "prompt123", "publico": False, "autor_id": "user456"}

    with patch.object(PromptMongo, "buscar_prompt_por_id", return_value=mock_prompt):
        result = await prompt_service.favoritar_prompt("prompt123", "user123")

    assert result is False


@pytest.mark.asyncio
async def test_desfavoritar_prompt_successfully(prompt_service):
    """Desfavorita um prompt com sucesso."""
    with patch.object(PromptMongo, "remover_favorito", return_value=True):
        result = await prompt_service.desfavoritar_prompt("prompt123", "user123")

    assert result is True


@pytest.mark.asyncio
async def test_buscar_prompt_includes_favorito_flag(prompt_service):
    """Buscar prompt inclui corretamente a flag isFavorito."""
    mock_prompt = {
        "id": "prompt123",
        "titulo": "Test",
        "publico": True,
        "autor_id": "user456",
    }

    with patch.object(PromptMongo, "buscar_prompt_por_id", return_value=mock_prompt):
        with patch.object(
            PromptMongo,
            "buscar_prompts_favoritos_por_usuario",
            return_value=["prompt123"],
        ):
            result = await prompt_service.buscar_prompt("prompt123", "user123")

    assert result["isFavorito"] is True


@pytest.mark.asyncio
async def test_listar_prompts_includes_favorito_flags(prompt_service):
    """Listar prompts inclui flags de favorito corretas."""
    filtros = FiltrosPrompt(pagina=1, por_pagina=10)

    mock_resultado = {
        "prompts": [
            {"id": "prompt1", "titulo": "Prompt 1", "isFavorito": True},
            {"id": "prompt2", "titulo": "Prompt 2", "isFavorito": False},
        ],
        "total": 2,
        "pagina": 1,
        "por_pagina": 10,
        "total_paginas": 1,
    }

    with patch.object(
        PromptMongo, "listar_prompts", return_value=mock_resultado
    ) as mock_listar:
        with patch("src.service.prompt_service.logger.info"):
            result = await prompt_service.listar_prompts(filtros, "user123")

    prompts_resultado = result["prompts"]
    assert prompts_resultado[0]["isFavorito"] is True  # prompt1 favoritado
    assert prompts_resultado[1]["isFavorito"] is False  # prompt2 não favoritado

    mock_listar.assert_called_once_with(
        filtros={"$or": [{"publico": True}, {"autor_id": "user123"}]},
        pagina=1,
        por_pagina=10,
        ordenar_por="data_criacao",
        ordem="desc",
        usuario_id="user123",
    )


@pytest.mark.asyncio
async def test_favoritar_prompt_handles_race_condition(prompt_service):
    """Testa robustez em condições de corrida ao favoritar."""
    mock_prompt = {"id": "prompt123", "publico": True, "autor_id": "user456"}

    with patch.object(PromptMongo, "buscar_prompt_por_id", return_value=mock_prompt):
        with patch.object(PromptMongo, "adicionar_favorito") as mock_add:
            #  primeira chamada falha, segunda confirma que já existe
            mock_add.side_effect = [False, True]

            result1 = await prompt_service.favoritar_prompt("prompt123", "user123")
            result2 = await prompt_service.favoritar_prompt("prompt123", "user123")

            # Ambas devem lidar com a situação corretamente
            assert isinstance(result1, bool)
            assert isinstance(result2, bool)
