import pytest

from src.util.pdf_extrator_pagina.modelo_auxiliar.imagem_controle import ImagemControle
from src.util.pdf_extrator_pagina.store_cached_imagem import StoreCachedImagem


@pytest.mark.asyncio
async def test_deve_inserir_novo_controle_de_imagem_apenas_com_inferencia():
    """Verifica a inserção de um novo controle de imagem, informando apenas o texto de inferência."""
    store = StoreCachedImagem()
    hash_imagem = "hash_teste_1"
    texto_inferido = "Texto inferido da imagem."

    await store.upsert_controle_imagem_somente_inferencia(hash_imagem, texto_inferido)

    assert hash_imagem in store.store_controle_imagems
    controle_imagem = store.store_controle_imagems[hash_imagem]
    assert controle_imagem.texto_inferido == texto_inferido
    assert not controle_imagem.is_upload_concluido


@pytest.mark.asyncio
async def test_deve_atualizar_controle_de_imagem_existente_apenas_com_inferencia():
    """Garante a atualização do texto de inferência para um controle de imagem que já existe."""
    hash_imagem = "hash_teste_2"
    controle_inicial = ImagemControle(
        hashid=hash_imagem, texto_inferido="Texto antigo.", is_upload_concluido=True
    )
    store = StoreCachedImagem(store_controle_imagems={hash_imagem: controle_inicial})
    novo_texto_inferido = "Novo texto inferido."

    await store.upsert_controle_imagem_somente_inferencia(
        hash_imagem, novo_texto_inferido
    )

    controle_imagem_atualizado = store.store_controle_imagems[hash_imagem]
    assert controle_imagem_atualizado.texto_inferido == novo_texto_inferido
    assert controle_imagem_atualizado.is_upload_concluido


@pytest.mark.asyncio
async def test_deve_inserir_novo_controle_de_imagem_apenas_com_status_upload():
    """Testa a inserção de um novo controle de imagem, definindo apenas o status do upload."""
    store = StoreCachedImagem()
    hash_imagem = "hash_teste_3"
    status_upload = True

    await store.upsert_controle_imagem_somente_upload(hash_imagem, status_upload)

    assert hash_imagem in store.store_controle_imagems
    controle_imagem = store.store_controle_imagems[hash_imagem]
    assert controle_imagem.is_upload_concluido == status_upload
    assert controle_imagem.texto_inferido is None


@pytest.mark.asyncio
async def test_deve_atualizar_controle_de_imagem_existente_apenas_com_status_upload():
    """Verifica a atualização do status de upload para um controle de imagem existente."""
    hash_imagem = "hash_teste_4"
    controle_inicial = ImagemControle(
        hashid=hash_imagem,
        texto_inferido="Texto qualquer.",
        is_upload_concluido=False,
    )
    store = StoreCachedImagem(store_controle_imagems={hash_imagem: controle_inicial})
    novo_status_upload = True

    await store.upsert_controle_imagem_somente_upload(hash_imagem, novo_status_upload)

    controle_imagem_atualizado = store.store_controle_imagems[hash_imagem]
    assert controle_imagem_atualizado.is_upload_concluido == novo_status_upload
    assert controle_imagem_atualizado.texto_inferido == "Texto qualquer."


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "hash_id, esperado",
    [("hash_existente", True), ("hash_inexistente", False)],
)
async def test_deve_verificar_status_upload_corretamente(hash_id, esperado):
    """Confere se o status de upload é retornado corretamente para hashes existentes e inexistentes."""
    hash_existente = "hash_existente"
    store = StoreCachedImagem(
        store_controle_imagems={
            hash_existente: ImagemControle(
                hashid=hash_existente, is_upload_concluido=True
            )
        }
    )

    resultado = await store.is_uploaded_by_hash(hash_id)
    assert resultado == esperado


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "hash_id, texto_esperado",
    [
        ("hash_com_texto", "Texto inferido aqui."),
        ("hash_sem_texto", None),
        ("hash_inexistente", None),
    ],
)
async def test_deve_retornar_texto_inferido_corretamente(hash_id, texto_esperado):
    """Assegura que o texto inferido seja obtido corretamente para diferentes casos."""
    hash_com_texto = "hash_com_texto"
    hash_sem_texto = "hash_sem_texto"
    store = StoreCachedImagem(
        store_controle_imagems={
            hash_com_texto: ImagemControle(
                hashid=hash_com_texto, texto_inferido="Texto inferido aqui."
            ),
            hash_sem_texto: ImagemControle(hashid=hash_sem_texto, texto_inferido=None),
        }
    )

    resultado = await store.get_texto_inferido_by_hash(hash_id)
    assert resultado == texto_esperado
