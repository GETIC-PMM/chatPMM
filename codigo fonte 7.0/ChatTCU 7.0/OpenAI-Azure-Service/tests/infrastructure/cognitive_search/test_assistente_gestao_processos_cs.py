"""Testes para a classe AssistenteGestaoProcessosCS.

Este módulo contém testes unitários para validar o comportamento da classe
AssistenteGestaoProcessosCS, incluindo métodos de split de texto, substituição
de imagens por placeholders, normalização de texto e inferência de metadados.
"""

import os
import tempfile
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from langchain.docstore.document import Document

from src.infrastructure.cognitive_search.assistente_gestao_processos_cs import (
    CHUNK_SIZE_STANDART_FOR_AGP,
    AssistenteGestaoProcessosCS,
)


class TestReSplitSecaoTratandoTagImagens(unittest.TestCase):
    """Testes para o método re_split_secao_tratando_tag_imagens."""

    def setUp(self):
        """Configura o mock para AssistenteGestaoProcessosCS para os testes."""
        self.instance = AssistenteGestaoProcessosCS(
            index_name="test_index",
            chunk_size=CHUNK_SIZE_STANDART_FOR_AGP,
            chunk_overlap=0,
            login=MagicMock(),
        )

    def test_texto_sem_tags(self):
        """Testa o split de um texto sem nenhuma tag <imagem_interpretada>."""
        texto = "a" * (CHUNK_SIZE_STANDART_FOR_AGP + 500)
        doc = Document(page_content=texto)
        trechos = self.instance.re_split_secao_tratando_tag_imagens(
            doc, tamanho_trecho=CHUNK_SIZE_STANDART_FOR_AGP
        )
        self.assertEqual(len(trechos), 2)
        self.assertEqual(len(trechos[0]), CHUNK_SIZE_STANDART_FOR_AGP)
        self.assertEqual(len(trechos[1]), 500)

    def test_tag_ultrapassando_limite(self):
        """Testa se o trecho é estendido para incluir uma tag que ultrapassa o tamanho_trecho."""
        texto_antes = "a" * (CHUNK_SIZE_STANDART_FOR_AGP - 50)
        tag_conteudo = "conteudo da imagem" * 10  # 190 chars
        tag = f"<imagem_interpretada>{tag_conteudo}</imagem_interpretada>"  # 190 + 42 = 232 chars
        texto_depois = "b" * 100
        texto = texto_antes + tag + texto_depois
        doc = Document(page_content=texto)

        trechos = self.instance.re_split_secao_tratando_tag_imagens(
            doc, tamanho_trecho=CHUNK_SIZE_STANDART_FOR_AGP
        )

        self.assertEqual(len(trechos), 2)
        # primeiro trecho deve conter o texto_antes e a tag completa.
        self.assertEqual(len(trechos[0]), len(texto_antes) + len(tag))
        self.assertTrue(trechos[0].endswith("</imagem_interpretada>"))
        # segundo trecho deve conter o resto do texto.
        self.assertEqual(trechos[1], texto_depois)

    def test_tag_dentro_do_limite(self):
        """Testa o split quando a tag está completamente dentro do tamanho_trecho."""
        texto_antes = "a" * 500
        tag = "<imagem_interpretada>conteudo</imagem_interpretada>"
        texto_meio = "b" * (CHUNK_SIZE_STANDART_FOR_AGP - 600)
        texto_final = "c" * 500
        texto = texto_antes + tag + texto_meio + texto_final
        doc = Document(page_content=texto)

        trechos = self.instance.re_split_secao_tratando_tag_imagens(
            doc, tamanho_trecho=CHUNK_SIZE_STANDART_FOR_AGP
        )

        self.assertEqual(len(trechos), 2)
        self.assertEqual(len(trechos[0]), CHUNK_SIZE_STANDART_FOR_AGP)
        self.assertEqual(
            len(trechos[1]),
            len(texto_final)
            + (len(texto_antes + tag + texto_meio) - CHUNK_SIZE_STANDART_FOR_AGP),
        )

    def test_texto_menor_que_tamanho_trecho(self):
        """Testa se o texto, sendo menor que o tamanho do trecho, retorna em um único trecho."""
        texto = "texto curto"
        doc = Document(page_content=texto)
        trechos = self.instance.re_split_secao_tratando_tag_imagens(
            doc, tamanho_trecho=CHUNK_SIZE_STANDART_FOR_AGP
        )
        self.assertEqual(len(trechos), 1)
        self.assertEqual(trechos[0], texto)

    def test_texto_vazio(self):
        """Testa o comportamento com um texto vazio."""
        texto = ""
        doc = Document(page_content=texto)
        trechos = self.instance.re_split_secao_tratando_tag_imagens(
            doc, tamanho_trecho=CHUNK_SIZE_STANDART_FOR_AGP
        )
        self.assertEqual(len(trechos), 0)

    def test_multiplas_tags_uma_ultrapassando(self):
        """Testa com múltiplas tags, onde uma delas cruza a fronteira do trecho."""
        texto = (
            "a" * (CHUNK_SIZE_STANDART_FOR_AGP - 500)
            + "<imagem_interpretada>img1</imagem_interpretada>"
            + "b" * 400
            + "<imagem_interpretada>"
            + "c" * 100
            + "</imagem_interpretada>"
            + "d" * 500
        )
        doc = Document(page_content=texto)
        trechos = self.instance.re_split_secao_tratando_tag_imagens(
            doc, tamanho_trecho=CHUNK_SIZE_STANDART_FOR_AGP
        )

        expected_split_point = (
            (CHUNK_SIZE_STANDART_FOR_AGP - 500)
            + len("<imagem_interpretada>img1</imagem_interpretada>")
            + 400
            + len("<imagem_interpretada>" + "c" * 100 + "</imagem_interpretada>")
        )
        self.assertEqual(len(trechos), 2)
        self.assertEqual(len(trechos[0]), expected_split_point)
        self.assertEqual(trechos[1], "d" * 500)

    def test_tag_sem_fechamento_no_texto(self):
        """Testa o caso de uma tag aberta que nunca é fechada no texto."""
        texto = (
            "a" * (CHUNK_SIZE_STANDART_FOR_AGP - 50) + "<imagem_interpretada>conteudo"
        )
        texto += "b" * 100
        doc = Document(page_content=texto)
        trechos = self.instance.re_split_secao_tratando_tag_imagens(
            doc, tamanho_trecho=CHUNK_SIZE_STANDART_FOR_AGP
        )
        self.assertEqual(len(trechos), 2)
        self.assertEqual(len(trechos[0]), CHUNK_SIZE_STANDART_FOR_AGP)
        self.assertEqual(trechos[1], texto[CHUNK_SIZE_STANDART_FOR_AGP:])

    def test_texto_termina_exatamente_no_limite(self):
        """Testa quando o texto tem exatamente o tamanho do trecho."""
        texto = "a" * CHUNK_SIZE_STANDART_FOR_AGP
        doc = Document(page_content=texto)
        trechos = self.instance.re_split_secao_tratando_tag_imagens(
            doc, tamanho_trecho=CHUNK_SIZE_STANDART_FOR_AGP
        )
        self.assertEqual(len(trechos), 1)
        self.assertEqual(trechos[0], texto)

    def test_texto_com_multiplos_trechos_exatos(self):
        """Testa quando o texto é um múltiplo exato do tamanho do trecho."""
        texto = "a" * (CHUNK_SIZE_STANDART_FOR_AGP * 2)
        doc = Document(page_content=texto)
        trechos = self.instance.re_split_secao_tratando_tag_imagens(
            doc, tamanho_trecho=CHUNK_SIZE_STANDART_FOR_AGP
        )
        self.assertEqual(len(trechos), 2)
        self.assertEqual(len(trechos[0]), CHUNK_SIZE_STANDART_FOR_AGP)
        self.assertEqual(len(trechos[1]), CHUNK_SIZE_STANDART_FOR_AGP)


class TestSubstituirImagensPorPlaceholders(unittest.TestCase):
    """Testes para o método _substituir_imagens_por_placeholders."""

    def setUp(self):
        """Configura o mock para AssistenteGestaoProcessosCS para os testes."""
        self.instance = AssistenteGestaoProcessosCS(
            index_name="test_index",
            chunk_size=CHUNK_SIZE_STANDART_FOR_AGP,
            chunk_overlap=0,
            login=MagicMock(),
        )

    def test_substituir_uma_imagem(self):
        """Testa a substituição de uma única tag de imagem por placeholder."""
        texto = "Texto antes <imagem_interpretada><hashid_imagem>abc123</hashid_imagem></imagem_interpretada> texto depois"
        mapa = {}
        resultado = self.instance._substituir_imagens_por_placeholders(texto, mapa)

        self.assertIn("<img_easy_id>1</img_easy_id>", resultado)
        self.assertNotIn("<imagem_interpretada>", resultado)
        self.assertEqual(len(mapa), 1)
        self.assertIn("<img_easy_id>1</img_easy_id>", mapa)

    def test_substituir_multiplas_imagens(self):
        """Testa a substituição de múltiplas tags de imagem por placeholders."""
        texto = """
        <imagem_interpretada><hashid_imagem>hash1</hashid_imagem>  </imagem_interpretada>
        Texto no meio
        <imagem_interpretada><hashid_imagem>hash2</hashid_imagem>   </imagem_interpretada>
        """
        mapa = {}
        resultado = self.instance._substituir_imagens_por_placeholders(texto, mapa)

        self.assertIn("<img_easy_id>1</img_easy_id>", resultado)
        self.assertIn("<img_easy_id>2</img_easy_id>", resultado)
        self.assertEqual(len(mapa), 2)

    def test_texto_sem_imagens(self):
        """Testa que texto sem tags de imagem permanece inalterado."""
        texto = "Este é um texto simples sem nenhuma tag de imagem."
        mapa = {}
        resultado = self.instance._substituir_imagens_por_placeholders(texto, mapa)

        self.assertEqual(resultado, texto)
        self.assertEqual(len(mapa), 0)

    def test_mapa_preexistente(self):
        """Testa que o mapa com valores preexistentes continua numeração correta."""
        texto = "<imagem_interpretada><hashid_imagem>novo</hashid_imagem></imagem_interpretada>"
        mapa = {
            "<img_easy_id>1</img_easy_id>": "conteudo1",
            "<img_easy_id>2</img_easy_id>": "conteudo2",
        }
        resultado = self.instance._substituir_imagens_por_placeholders(texto, mapa)

        self.assertIn("<img_easy_id>3</img_easy_id>", resultado)
        self.assertEqual(len(mapa), 3)

    def test_preserva_conteudo_interpretado(self):
        """Testa que o conteúdo original é preservado no mapa de restauração."""
        conteudo_original = "<imagem_interpretada><hashid_imagem>xyz789</hashid_imagem>  </imagem_interpretada>"
        texto = f"Início {conteudo_original} Fim"
        mapa = {}
        self.instance._substituir_imagens_por_placeholders(texto, mapa)

        # O mapa armazena o conteúdo original
        self.assertEqual(len(mapa), 1)
        self.assertIn("<img_easy_id>1</img_easy_id>", mapa)
        # Verifica que o conteúdo original está preservado
        self.assertIn("xyz789", mapa["<img_easy_id>1</img_easy_id>"])


class TestRestaurarImagensDePlaceholders(unittest.TestCase):
    """Testes para o método _restaurar_imagens_de_placeholders."""

    def setUp(self):
        """Configura o mock para AssistenteGestaoProcessosCS para os testes."""
        self.instance = AssistenteGestaoProcessosCS(
            index_name="test_index",
            chunk_size=CHUNK_SIZE_STANDART_FOR_AGP,
            chunk_overlap=0,
            login=MagicMock(),
        )

    def test_restaurar_uma_imagem(self):
        """Testa a restauração de um único placeholder para tag de imagem."""
        conteudo_original = "<imagem_interpretada><hashid_imagem>abc123</hashid_imagem></imagem_interpretada>"
        mapa = {"<img_easy_id>1</img_easy_id>": conteudo_original}
        texto = "Texto antes <img_easy_id>1</img_easy_id> texto depois"

        resultado = self.instance._restaurar_imagens_de_placeholders(texto, mapa)

        self.assertIn(conteudo_original, resultado)
        self.assertNotIn("<img_easy_id>", resultado)

    def test_restaurar_multiplas_imagens(self):
        """Testa a restauração de múltiplos placeholders para tags de imagem."""
        conteudo1 = "<imagem_interpretada><hashid_imagem>hash1</hashid_imagem></imagem_interpretada>"
        conteudo2 = "<imagem_interpretada><hashid_imagem>hash2</hashid_imagem>Interpretado</imagem_interpretada>"
        mapa = {
            "<img_easy_id>1</img_easy_id>": conteudo1,
            "<img_easy_id>2</img_easy_id>": conteudo2,
        }
        texto = "<img_easy_id>1</img_easy_id> meio <img_easy_id>2</img_easy_id>"

        resultado = self.instance._restaurar_imagens_de_placeholders(texto, mapa)

        self.assertIn(conteudo1, resultado)
        self.assertIn(conteudo2, resultado)
        self.assertNotIn("<img_easy_id>", resultado)

    def test_texto_sem_placeholders(self):
        """Testa que texto sem placeholders permanece inalterado."""
        texto = "Este é um texto simples sem placeholders."
        mapa = {}
        resultado = self.instance._restaurar_imagens_de_placeholders(texto, mapa)

        self.assertEqual(resultado, texto)

    def test_placeholder_nao_encontrado_no_mapa(self):
        """Testa o comportamento quando placeholder não existe no mapa."""
        mapa = {"<img_easy_id>1</img_easy_id>": "conteudo1"}
        texto = "Texto com <img_easy_id>999</img_easy_id> inexistente"

        resultado = self.instance._restaurar_imagens_de_placeholders(texto, mapa)

        self.assertIn("[Imagem original não encontrada]", resultado)

    def test_placeholder_com_espacos(self):
        r"""Testa que placeholders com espaços não são capturados pelo regex.

        Nota: O regex atual r'<img_easy_id>(\d+)</img_easy_id>' não aceita
        espaços dentro do placeholder, então este caso não é tratado.
        """
        conteudo_original = "<imagem_interpretada><hashid_imagem>test</hashid_imagem>  </imagem_interpretada>"
        mapa = {"<img_easy_id>1</img_easy_id>": conteudo_original}
        texto = "Texto com <img_easy_id> 1 </img_easy_id> com espaços"

        resultado = self.instance._restaurar_imagens_de_placeholders(texto, mapa)

        # O placeholder com espaços não é capturado pelo regex, então permanece inalterado
        self.assertEqual(resultado, texto)


class TestNormalizarTextoParaBusca(unittest.TestCase):
    """Testes para o método normalizar_texto_para_busca."""

    def setUp(self):
        """Configura o mock para AssistenteGestaoProcessosCS para os testes."""
        self.instance = AssistenteGestaoProcessosCS(
            index_name="test_index",
            chunk_size=CHUNK_SIZE_STANDART_FOR_AGP,
            chunk_overlap=0,
            login=MagicMock(),
        )

    def test_normalizar_texto_simples(self):
        """Testa a normalização de um texto simples."""
        texto = "Texto Simples"
        resultado = self.instance.normalizar_texto_para_busca(texto)

        self.assertEqual(resultado, "texto simples")

    def test_remover_multiplos_espacos(self):
        """Testa a remoção de múltiplos espaços consecutivos."""
        texto = "Texto    com      muitos       espaços"
        resultado = self.instance.normalizar_texto_para_busca(texto)

        self.assertEqual(resultado, "texto com muitos espaços")

    def test_remover_quebras_de_linha(self):
        """Testa a remoção de quebras de linha e tabs."""
        texto = "Texto\ncom\nquebras\t\tde\nlinha"
        resultado = self.instance.normalizar_texto_para_busca(texto)

        self.assertEqual(resultado, "texto com quebras de linha")

    def test_remover_espacos_inicio_fim(self):
        """Testa a remoção de espaços no início e fim do texto."""
        texto = "   texto com espaços nas extremidades   "
        resultado = self.instance.normalizar_texto_para_busca(texto)

        self.assertEqual(resultado, "texto com espaços nas extremidades")

    def test_texto_vazio(self):
        """Testa o comportamento com texto vazio."""
        resultado = self.instance.normalizar_texto_para_busca("")

        self.assertEqual(resultado, "")

    def test_texto_none(self):
        """Testa o comportamento com texto None."""
        resultado = self.instance.normalizar_texto_para_busca(None)  # type: ignore

        self.assertEqual(resultado, "")

    def test_texto_complexo(self):
        """Testa normalização de texto complexo com múltiplas características."""
        texto = "  TEXTO   Com\n\n  VÁRIAS\t\tCaracterísticas    DIFERENTES   "
        resultado = self.instance.normalizar_texto_para_busca(texto)

        self.assertEqual(resultado, "texto com várias características diferentes")


class TestInferirMetadataDaSecao(unittest.TestCase):
    """Testes para o método inferir_metadata_da_secao."""

    def setUp(self):
        """Configura o mock para AssistenteGestaoProcessosCS para os testes."""
        self.instance = AssistenteGestaoProcessosCS(
            index_name="test_index",
            chunk_size=CHUNK_SIZE_STANDART_FOR_AGP,
            chunk_overlap=0,
            login=MagicMock(),
        )

    def test_inferir_metadata_encontra_pagina_correta(self):
        """Testa que os metadados da página correta são inferidos."""
        pages = [
            Document(
                page_content="Este é o conteúdo da página 1",
                metadata={"page": 1, "source": "doc.pdf"},
            ),
            Document(
                page_content="Este é o conteúdo da página 2 com informações específicas",
                metadata={"page": 2, "source": "doc.pdf"},
            ),
        ]
        secao = "Este é o conteúdo da página 2 com informações específicas e mais texto"

        resultado = self.instance.inferir_metadata_da_secao(pages, secao)

        self.assertEqual(resultado["page"], 2)

    def test_inferir_metadata_extrai_images_hash(self):
        """Testa que os hashes de imagem são extraídos da seção quando há match.

        O match é feito comparando os primeiros 90 caracteres normalizados da seção
        com o conteúdo normalizado da página. O conteúdo da página deve conter o início
        da seção (sem as tags de imagem).
        """
        # Texto longo o suficiente para que 90 chars não incluam a tag
        secao_inicio = "Este é um documento muito importante de exemplo com conteúdo bem relevante para análise técnica e processamento completo de informações"
        pages = [
            Document(
                page_content=f"{secao_inicio} aqui temos mais texto na página original com detalhes",
                metadata={"page": 1, "source": "doc.pdf"},
            ),
        ]
        # A seção começa igual à página, mas adiciona tags de imagem depois
        secao = f"{secao_inicio} <imagem_interpretada><hashid_imagem>hash123</hashid_imagem>  </imagem_interpretada>"

        resultado = self.instance.inferir_metadata_da_secao(pages, secao)

        self.assertIn("images_hash", resultado)
        self.assertIn("hash123", resultado["images_hash"])

    def test_inferir_metadata_multiplos_hashes(self):
        """Testa extração de múltiplos hashes de imagem quando há match.

        O match é feito comparando os primeiros 90 caracteres normalizados da seção
        com o conteúdo normalizado da página.
        """
        secao_inicio = "Documento técnico apresentando informações detalhadas sobre o projeto desenvolvido"
        pages = [
            Document(
                page_content=f"{secao_inicio} com diversas análises e conclusões importantes",
                metadata={"page": 1, "source": "doc.pdf"},
            ),
        ]
        # A seção começa igual à página, mas adiciona tags de imagem depois dos primeiros 90 chars
        secao = f"""{secao_inicio}
        <imagem_interpretada><hashid_imagem>hash1</hashid_imagem>  </imagem_interpretada>
        <imagem_interpretada><hashid_imagem>hash2</hashid_imagem>  </imagem_interpretada>
        com mais detalhes
        """

        resultado = self.instance.inferir_metadata_da_secao(pages, secao)

        self.assertEqual(len(resultado["images_hash"]), 2)
        self.assertIn("hash1", resultado["images_hash"])
        self.assertIn("hash2", resultado["images_hash"])

    def test_inferir_metadata_sem_match_usa_ultima_pagina(self):
        """Testa que quando não há match, usa os metadados da última página."""
        pages = [
            Document(
                page_content="Conteúdo página 1",
                metadata={"page": 1, "source": "doc.pdf"},
            ),
            Document(
                page_content="Conteúdo página 2",
                metadata={"page": 2, "source": "doc.pdf"},
            ),
        ]
        secao = "Texto completamente diferente que não existe em nenhuma página"

        resultado = self.instance.inferir_metadata_da_secao(pages, secao)

        self.assertEqual(resultado["page"], 2)

    def test_inferir_metadata_normaliza_texto_para_comparacao(self):
        """Testa que o texto é normalizado antes da comparação."""
        pages = [
            Document(
                page_content="TEXTO   COM    ESPAÇOS\n\nE QUEBRAS",
                metadata={"page": 1, "source": "doc.pdf"},
            ),
        ]
        secao = "texto com espaços e quebras e mais conteúdo"

        resultado = self.instance.inferir_metadata_da_secao(pages, secao)

        self.assertEqual(resultado["page"], 1)


class TestVerificaExistenciaDocumento(unittest.IsolatedAsyncioTestCase):
    """Testes para o método verifica_existencia_documento."""

    async def asyncSetUp(self):
        """Configura o mock para AssistenteGestaoProcessosCS para os testes async."""
        self.instance = AssistenteGestaoProcessosCS(
            index_name="test_index",
            chunk_size=CHUNK_SIZE_STANDART_FOR_AGP,
            chunk_overlap=0,
            login=MagicMock(),
        )

    async def test_documento_existe(self):
        """Testa quando o documento existe no índice."""

        async def mock_generator():
            yield {"id": "doc1", "hash": "test_hash"}

        self.instance.buscar_trechos_relevantes = AsyncMock(
            return_value=mock_generator()
        )

        resultado = await self.instance.verifica_existencia_documento("test_hash")

        self.assertTrue(resultado)

    async def test_documento_nao_existe(self):
        """Testa quando o documento não existe no índice."""

        async def mock_generator():
            return
            yield  # Generator vazio

        self.instance.buscar_trechos_relevantes = AsyncMock(
            return_value=mock_generator()
        )

        resultado = await self.instance.verifica_existencia_documento(
            "test_hash_inexistente"
        )

        self.assertFalse(resultado)

    async def test_verifica_parametros_busca(self):
        """Testa que os parâmetros corretos são passados para buscar_trechos_relevantes."""

        async def mock_generator():
            return
            yield

        self.instance.buscar_trechos_relevantes = AsyncMock(
            return_value=mock_generator()
        )

        await self.instance.verifica_existencia_documento("test_filename")

        self.instance.buscar_trechos_relevantes.assert_called_once_with(
            search_text="*",
            top=1,
            filtro="hash eq 'test_filename'",
            selecao=None,
            search_fields=None,
        )


class TestBuscarResumoPorIdSecao(unittest.IsolatedAsyncioTestCase):
    """Testes para o método buscar_resumo_por_id_secao."""

    async def asyncSetUp(self):
        """Configura o mock para AssistenteGestaoProcessosCS para os testes async."""
        self.instance = AssistenteGestaoProcessosCS(
            index_name="test_index",
            chunk_size=CHUNK_SIZE_STANDART_FOR_AGP,
            chunk_overlap=0,
            login=MagicMock(),
        )

    async def test_buscar_resumo_encontrado(self):
        """Testa quando o resumo é encontrado."""

        async def mock_generator():
            yield {"trecho": "Este é o resumo do documento"}

        self.instance.buscar_trechos_relevantes = AsyncMock(
            return_value=mock_generator()
        )

        resultado = await self.instance.buscar_resumo_por_id_secao("doc_id_resumo")

        self.assertEqual(resultado, "Este é o resumo do documento")

    async def test_buscar_resumo_nao_encontrado(self):
        """Testa quando o resumo não é encontrado."""

        async def mock_generator():
            return
            yield

        self.instance.buscar_trechos_relevantes = AsyncMock(
            return_value=mock_generator()
        )

        resultado = await self.instance.buscar_resumo_por_id_secao("doc_id_inexistente")

        self.assertEqual(resultado, "Não encontrado!")

    async def test_buscar_resumo_sem_conteudo(self):
        """Testa quando o documento é encontrado mas sem campo 'trecho'."""

        async def mock_generator():
            yield {"id": "doc_id", "other_field": "value"}

        self.instance.buscar_trechos_relevantes = AsyncMock(
            return_value=mock_generator()
        )

        resultado = await self.instance.buscar_resumo_por_id_secao("doc_id")

        self.assertEqual(resultado, "Não encontrado (sem conteúdo)")

    async def test_buscar_resumo_parametros_corretos(self):
        """Testa que os parâmetros corretos são passados para buscar_trechos_relevantes."""

        async def mock_generator():
            return
            yield

        self.instance.buscar_trechos_relevantes = AsyncMock(
            return_value=mock_generator()
        )

        await self.instance.buscar_resumo_por_id_secao("test_hash_id")

        self.instance.buscar_trechos_relevantes.assert_called_once_with(
            top=1,
            filtro="id eq 'test_hash_id'",
            selecao=["trecho"],
            search_fields=["id"],
        )


class TestGetVetores(unittest.IsolatedAsyncioTestCase):
    """Testes para o método _get_vetores."""

    async def asyncSetUp(self):
        """Configura o mock para AssistenteGestaoProcessosCS para os testes async."""
        self.instance = AssistenteGestaoProcessosCS(
            index_name="test_index",
            chunk_size=CHUNK_SIZE_STANDART_FOR_AGP,
            chunk_overlap=0,
            login=MagicMock(),
        )

    async def test_get_vetores_chama_super_com_parametros_corretos(self):
        """Testa que _get_vetores chama o método da classe pai com os parâmetros corretos."""
        # Mock do método pai
        mock_super_result = [{"id": "doc1", "score": 0.95}]

        async def mock_super_get_vetores(self, question, top, fields):
            return mock_super_result

        # Substitui o método da classe pai
        with patch(
            "src.infrastructure.cognitive_search.cognitive_search.CognitiveSearch._get_vetores",
            new=mock_super_get_vetores,
        ):
            resultado = await self.instance._get_vetores(
                question="teste de busca", top=10
            )

            self.assertEqual(resultado, mock_super_result)


class TestGravarRelatorioTextoAgentbasedChunk(unittest.TestCase):
    """Testes para o método gravar_relatorio_texto_agentbased_chunk."""

    def setUp(self):
        """Configura o mock para AssistenteGestaoProcessosCS para os testes."""
        self.instance = AssistenteGestaoProcessosCS(
            index_name="test_index",
            chunk_size=CHUNK_SIZE_STANDART_FOR_AGP,
            chunk_overlap=0,
            login=MagicMock(),
        )

    def test_gravar_relatorio_com_string(self):
        """Testa a gravação de relatório com string simples."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Mock do diretório
            with patch("os.path.dirname", return_value=temp_dir):
                texto = "Este é o resultado do LLM"
                self.instance.gravar_relatorio_texto_agentbased_chunk(texto)

                # Verifica se o arquivo foi criado
                arquivo_esperado = os.path.join(
                    temp_dir, f"relatorio-retorno-{self.instance.index_name}.txt"
                )
                self.assertTrue(os.path.exists(arquivo_esperado))

                # Verifica o conteúdo
                with open(arquivo_esperado, "r", encoding="utf-8") as f:
                    conteudo = f.read()
                self.assertEqual(conteudo, texto)

    def test_gravar_relatorio_com_lista(self):
        """Testa a gravação de relatório com lista de strings."""
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch("os.path.dirname", return_value=temp_dir):
                lista_texto = ["linha 1", "linha 2", "linha 3"]
                self.instance.gravar_relatorio_texto_agentbased_chunk(lista_texto)

                arquivo_esperado = os.path.join(
                    temp_dir, f"relatorio-retorno-{self.instance.index_name}.txt"
                )
                self.assertTrue(os.path.exists(arquivo_esperado))

                with open(arquivo_esperado, "r", encoding="utf-8") as f:
                    conteudo = f.read()
                self.assertEqual(conteudo, "\n".join(lista_texto))


class TestGravarRelatorioTextResplitSecoes(unittest.TestCase):
    """Testes para o método gravar_relatorio_text_resplit_secoes."""

    def setUp(self):
        """Configura o mock para AssistenteGestaoProcessosCS para os testes."""
        self.instance = AssistenteGestaoProcessosCS(
            index_name="test_index",
            chunk_size=CHUNK_SIZE_STANDART_FOR_AGP,
            chunk_overlap=0,
            login=MagicMock(),
        )

    def test_gravar_relatorio_trechos(self):
        """Testa a gravação de relatório com múltiplos trechos."""
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch("os.path.dirname", return_value=temp_dir):
                trechos = [
                    Document(
                        page_content="Conteúdo do trecho 1",
                        metadata={"page": 1, "source": "doc.pdf"},
                    ),
                    Document(
                        page_content="Conteúdo do trecho 2",
                        metadata={"page": 2, "source": "doc.pdf"},
                    ),
                ]

                self.instance.gravar_relatorio_text_resplit_secoes(trechos)

                arquivo_esperado = os.path.join(
                    temp_dir,
                    f"relatorio-trechos-resplitados-{self.instance.index_name}.txt",
                )
                self.assertTrue(os.path.exists(arquivo_esperado))

                with open(arquivo_esperado, "r", encoding="utf-8") as f:
                    conteudo = f.read()

                # Verifica que contém informações dos trechos
                self.assertIn("INÍCIO TRECHO", conteudo)
                self.assertIn("FIM TRECHO", conteudo)
                self.assertIn("Conteúdo do trecho 1", conteudo)
                self.assertIn("Conteúdo do trecho 2", conteudo)
                self.assertIn("METADADOS", conteudo)

    def test_gravar_relatorio_lista_vazia(self):
        """Testa a gravação de relatório com lista vazia."""
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch("os.path.dirname", return_value=temp_dir):
                self.instance.gravar_relatorio_text_resplit_secoes([])

                arquivo_esperado = os.path.join(
                    temp_dir,
                    f"relatorio-trechos-resplitados-{self.instance.index_name}.txt",
                )
                self.assertTrue(os.path.exists(arquivo_esperado))

                with open(arquivo_esperado, "r", encoding="utf-8") as f:
                    conteudo = f.read()
                self.assertEqual(conteudo, "")


class TestGeraSecao(unittest.IsolatedAsyncioTestCase):
    """Testes para o método __gera_secao."""

    async def asyncSetUp(self):
        """Configura o mock para AssistenteGestaoProcessosCS para os testes async."""
        self.instance = AssistenteGestaoProcessosCS(
            index_name="test_index",
            chunk_size=CHUNK_SIZE_STANDART_FOR_AGP,
            chunk_overlap=0,
            login=MagicMock(),
        )

    async def test_gera_secao_sem_images_hash(self):
        """Testa a geração de seção sem hashes de imagens."""
        # Mock do método _get_embeddings
        mock_embeddings = MagicMock()
        mock_embeddings.data = [MagicMock(embedding=[0.1, 0.2, 0.3])]

        mock_client = MagicMock()
        mock_client.create = AsyncMock(return_value=mock_embeddings)

        self.instance._get_embeddings = MagicMock(return_value=mock_client)

        resultado = await self.instance._AssistenteGestaoProcessosCS__gera_secao(
            id_secao="secao_1",
            trecho="Conteúdo da seção",
            pagina_arquivo="doc.pdf-1",
            numero_pagina=1,
            hash_arquivo="hash123",
            tamanho_trecho=100,
            execution_id="exec_id",
            images_hash=None,
        )

        self.assertEqual(resultado["id"], "secao_1")
        self.assertEqual(resultado["trecho"], "Conteúdo da seção")
        self.assertEqual(resultado["pagina_arquivo"], "doc.pdf-1")
        self.assertEqual(resultado["numero_pagina"], 1)
        self.assertEqual(resultado["hash"], "hash123")
        self.assertEqual(resultado["tamanho_trecho"], 100)
        self.assertEqual(resultado["trechoVector"], [0.1, 0.2, 0.3])
        self.assertNotIn("images_hash", resultado)

    async def test_gera_secao_com_images_hash(self):
        """Testa a geração de seção com hashes de imagens."""
        mock_embeddings = MagicMock()
        mock_embeddings.data = [MagicMock(embedding=[0.1, 0.2, 0.3])]

        mock_client = MagicMock()
        mock_client.create = AsyncMock(return_value=mock_embeddings)

        self.instance._get_embeddings = MagicMock(return_value=mock_client)

        images = ["hash_img1", "hash_img2"]
        resultado = await self.instance._AssistenteGestaoProcessosCS__gera_secao(
            id_secao="secao_2",
            trecho="Conteúdo com imagens",
            pagina_arquivo="doc.pdf-2",
            numero_pagina=2,
            hash_arquivo="hash456",
            tamanho_trecho=150,
            execution_id="exec_id",
            images_hash=images,
        )

        self.assertIn("images_hash", resultado)
        self.assertEqual(resultado["images_hash"], images)


class TestCriarSecoesAgenteAgp(unittest.IsolatedAsyncioTestCase):
    """Testes para o método __criar_secoes_agente_agp."""

    async def asyncSetUp(self):
        """Configura o mock para AssistenteGestaoProcessosCS para os testes async."""
        self.instance = AssistenteGestaoProcessosCS(
            index_name="test_index",
            chunk_size=CHUNK_SIZE_STANDART_FOR_AGP,
            chunk_overlap=0,
            login=MagicMock(),
        )

    async def test_criar_secoes_com_sucesso(self):
        """Testa a criação bem-sucedida de seções."""
        # Mock do método __gera_secao
        mock_secao = {
            "id": "doc-0",
            "trecho": "Conteúdo",
            "trechoVector": [0.1, 0.2],
        }

        self.instance._AssistenteGestaoProcessosCS__gera_secao = AsyncMock(
            return_value=mock_secao
        )

        trechos = [
            Document(page_content="Trecho 1", metadata={"page": 1}),
            Document(page_content="Trecho 2", metadata={"page": 2}),
        ]

        resultado = (
            await self.instance._AssistenteGestaoProcessosCS__criar_secoes_agente_agp(
                real_filename="doc123", user_filename="documento.pdf", trechos=trechos
            )
        )

        self.assertEqual(len(resultado), 2)
        self.assertEqual(
            self.instance._AssistenteGestaoProcessosCS__gera_secao.call_count, 2
        )

    async def test_criar_secoes_fecha_cliente_azure(self):
        """Testa que o cliente Azure é fechado após criar seções."""
        mock_secao = {
            "id": "doc-0",
            "trecho": "Conteúdo",
            "trechoVector": [0.1, 0.2],
        }

        self.instance._AssistenteGestaoProcessosCS__gera_secao = AsyncMock(
            return_value=mock_secao
        )

        # Mock do cliente Azure
        mock_azure_cliente = MagicMock()
        mock_azure_cliente.is_closed = MagicMock(return_value=False)
        mock_azure_cliente.close = AsyncMock()
        self.instance.azure_cliente = mock_azure_cliente

        trechos = [Document(page_content="Trecho 1", metadata={"page": 1})]

        await self.instance._AssistenteGestaoProcessosCS__criar_secoes_agente_agp(
            real_filename="doc123", user_filename="documento.pdf", trechos=trechos
        )

        # Verifica que o cliente foi fechado
        mock_azure_cliente.close.assert_called_once()
        self.assertIsNone(self.instance.azure_cliente)

    async def test_criar_secoes_com_resumo(self):
        """Testa a criação de seções incluindo RESUMO."""
        mock_secao = {
            "id": "doc-RESUMO",
            "trecho": "Resumo",
            "trechoVector": [0.1, 0.2],
        }

        async def mock_gera_secao(*args, **kwargs):
            return mock_secao

        self.instance._AssistenteGestaoProcessosCS__gera_secao = mock_gera_secao

        trechos = [Document(page_content="Resumo do doc", metadata={"page": "RESUMO"})]

        resultado = (
            await self.instance._AssistenteGestaoProcessosCS__criar_secoes_agente_agp(
                real_filename="doc123", user_filename="documento.pdf", trechos=trechos
            )
        )

        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado[0]["id"], "doc-RESUMO")


class TestPersisteDocumentosAgenteAgp(unittest.IsolatedAsyncioTestCase):
    """Testes para o método persiste_documentos_agente_agp."""

    async def asyncSetUp(self):
        """Configura o mock para AssistenteGestaoProcessosCS para os testes async."""
        self.instance = AssistenteGestaoProcessosCS(
            index_name="test_index",
            chunk_size=CHUNK_SIZE_STANDART_FOR_AGP,
            chunk_overlap=0,
            login=MagicMock(),
        )

    async def test_persiste_documento_nao_existente(self):
        """Testa persistência quando o documento não existe no índice."""
        self.instance.verifica_existencia_documento = AsyncMock(return_value=False)

        mock_process = AsyncMock()
        with patch(
            "src.infrastructure.cognitive_search.assistente_gestao_processos_cs.LocalFileProcessorAgenteAGP.process",
            new=mock_process,
        ):
            mock_content = MagicMock()
            mock_token = MagicMock()

            await self.instance.persiste_documentos_agente_agp(
                real_filename="hash123",
                user_filename="doc.pdf",
                content_bytes=mock_content,
                extensao="pdf",
                token=mock_token,
                prompt=None,
            )

            # Verifica que o processo foi chamado
            mock_process.assert_called_once()

    async def test_persiste_documento_ja_existente(self):
        """Testa que não processa documento que já existe no índice."""
        self.instance.verifica_existencia_documento = AsyncMock(return_value=True)

        mock_process = AsyncMock()
        with patch(
            "src.infrastructure.cognitive_search.assistente_gestao_processos_cs.LocalFileProcessorAgenteAGP.process",
            new=mock_process,
        ):
            mock_content = MagicMock()
            mock_token = MagicMock()

            await self.instance.persiste_documentos_agente_agp(
                real_filename="hash_existente",
                user_filename="doc.pdf",
                content_bytes=mock_content,
                extensao="pdf",
                token=mock_token,
                prompt=None,
            )

            # Verifica que o processo NÃO foi chamado
            mock_process.assert_not_called()


class TestTextSpliter(unittest.IsolatedAsyncioTestCase):
    """Testes para o método __text_spliter."""

    async def asyncSetUp(self):
        """Configura o mock para AssistenteGestaoProcessosCS para os testes async."""
        self.instance = AssistenteGestaoProcessosCS(
            index_name="test_index",
            chunk_size=CHUNK_SIZE_STANDART_FOR_AGP,
            chunk_overlap=0,
            login=MagicMock(),
        )

    async def test_text_spliter_com_pages_none(self):
        """Testa que retorna lista vazia quando pages é None."""
        resultado = await self.instance._AssistenteGestaoProcessosCS__text_spliter(
            pages=None, token=None
        )
        self.assertEqual(resultado, [])

    async def test_text_spliter_processa_paginas(self):
        """Testa o processamento de páginas com LLM mockado."""
        # Mock do LLM
        mock_llm_response = MagicMock()
        mock_llm_response.content = (
            "Texto processado |=====================================| Segunda seção"
        )

        mock_llm = MagicMock()
        mock_llm.ainvoke = AsyncMock(return_value=mock_llm_response)

        # Mock do ModelFactory
        with patch(
            "src.infrastructure.cognitive_search.assistente_gestao_processos_cs.ModelFactory.get_model",
            return_value=mock_llm,
        ):
            # Mock do LLMHandler
            with patch(
                "src.infrastructure.cognitive_search.assistente_gestao_processos_cs.LLMHandler._parse_chunk_content",
                return_value=(
                    "Texto processado |=====================================| Segunda seção",
                    None,
                    None,
                ),
            ):
                # Mock dos métodos de gravação
                self.instance.gravar_relatorio_texto_agentbased_chunk = MagicMock()
                self.instance.gravar_relatorio_text_resplit_secoes = MagicMock()

                pages = [
                    Document(
                        page_content="Conteúdo da página 1",
                        metadata={"page": 1, "source": "doc.pdf"},
                    ),
                ]

                resultado = (
                    await self.instance._AssistenteGestaoProcessosCS__text_spliter(
                        pages=pages, token=None
                    )
                )

                # Verifica que retornou trechos
                self.assertIsInstance(resultado, list)
                # Verifica que os métodos de gravação foram chamados
                self.instance.gravar_relatorio_texto_agentbased_chunk.assert_called_once()
                self.instance.gravar_relatorio_text_resplit_secoes.assert_called_once()
