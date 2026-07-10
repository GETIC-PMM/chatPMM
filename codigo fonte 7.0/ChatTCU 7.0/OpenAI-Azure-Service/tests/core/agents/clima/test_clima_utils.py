"""Testes para clima_utils - funções principais"""

from src.core.agents.clima.clima_utils import (
    build_base_prompt_from_obj,
    filtar_lista_pelo_eixo,
    processar_compomentes_do_estado,
)


class TestBuildBasePromptFromObj:
    """Testa função build_base_prompt_from_obj com diferentes tipos de entrada"""

    def test_build_prompt_com_string(self):
        """Testa conversão de string simples"""
        entrada = "Este é um prompt simples"
        resultado = build_base_prompt_from_obj(entrada)

        assert resultado == "Este é um prompt simples"
        assert isinstance(resultado, str)

    def test_build_prompt_com_string_espacos(self):
        """Testa que strings com espaços extras são preservadas"""
        entrada = "  Prompt com  espaços  "
        resultado = build_base_prompt_from_obj(entrada)

        assert resultado == "Prompt com  espaços"

    def test_build_prompt_com_dict_simples(self):
        """Testa conversão de dicionário simples"""
        entrada = {"secao": "conteudo da secao"}
        resultado = build_base_prompt_from_obj(entrada)

        assert "secao:" in resultado
        assert "conteudo da secao" in resultado

    def test_build_prompt_com_dict_multiplas_secoes(self):
        """Testa conversão de dicionário com múltiplas seções"""
        entrada = {
            "introducao": "Texto introdutório",
            "corpo": "Texto do corpo",
            "conclusao": "Texto conclusivo",
        }
        resultado = build_base_prompt_from_obj(entrada)

        assert "introducao:" in resultado
        assert "corpo:" in resultado
        assert "conclusao:" in resultado
        assert "Texto introdutório" in resultado

    def test_build_prompt_com_dict_aninhado(self):
        """Testa conversão de dicionário com valores que são dicts"""
        entrada = {"secao": {"subsecao": "valor"}}
        resultado = build_base_prompt_from_obj(entrada)

        assert "secao:" in resultado
        assert isinstance(resultado, str)

    def test_build_prompt_com_lista(self):
        """Testa conversão de lista simples"""
        entrada = ["item1", "item2", "item3"]
        resultado = build_base_prompt_from_obj(entrada)

        assert "item1" in resultado
        assert "item2" in resultado
        assert "item3" in resultado

    def test_build_prompt_com_lista_dicts(self):
        """Testa conversão de lista com dicionários"""
        entrada = [{"secao1": "conteudo1"}, {"secao2": "conteudo2"}]
        resultado = build_base_prompt_from_obj(entrada)

        assert "secao1:" in resultado
        assert "secao2:" in resultado
        assert "conteudo1" in resultado
        assert "conteudo2" in resultado

    def test_build_prompt_com_lista_mista(self):
        """Testa conversão de lista com elementos mistos"""
        entrada = ["texto simples", {"secao": "conteudo"}]
        resultado = build_base_prompt_from_obj(entrada)

        assert "texto simples" in resultado
        assert "secao:" in resultado

    def test_build_prompt_com_numero(self):
        """Testa conversão de número"""
        entrada = 42
        resultado = build_base_prompt_from_obj(entrada)

        assert resultado == "42"

    def test_build_prompt_com_dict_valor_lista(self):
        """Testa dicionário com valor que é lista"""
        entrada = {"items": ["a", "b", "c"]}
        resultado = build_base_prompt_from_obj(entrada)

        assert "items:" in resultado

    def test_build_prompt_espacos_em_branco_normalizados(self):
        """Testa que múltiplos espaços são normalizados para um"""
        entrada = {"secao": "texto   com    espaços     múltiplos"}
        resultado = build_base_prompt_from_obj(entrada)

        assert "espaços múltiplos" in resultado
        assert "espaços     múltiplos" not in resultado

    def test_build_prompt_com_unicode(self):
        """Testa suporte a caracteres unicode"""
        entrada = {"secao": "São Paulo, Ação, Café"}
        resultado = build_base_prompt_from_obj(entrada)

        assert "São Paulo" in resultado
        assert "Ação" in resultado
        assert "Café" in resultado


class TestProcessarCompomentes:
    """Testa função processar_compomentes_do_estado"""

    def test_processa_componentes_vazio(self):
        """Testa processamento com estado vazio"""
        mock_state = type("MockState", (), {"components_data": {}})()

        axis_set = set()
        componente_list, item_list = processar_compomentes_do_estado(
            axis_set, None, None, mock_state
        )

        assert componente_list == []
        assert item_list == []

    def test_processa_componentes_simples(self):
        """Testa processamento com componentes simples"""
        mock_state = type(
            "MockState", (), {"components_data": {"componentes": {"A1": {"items": []}}}}
        )()

        axis_set = set()
        componente_list, item_list = processar_compomentes_do_estado(
            axis_set, None, None, mock_state
        )

        assert "A1" in componente_list
        assert "A" in axis_set

    def test_processa_componentes_com_items(self):
        """Testa processamento com items nos componentes"""
        mock_state = type(
            "MockState",
            (),
            {
                "components_data": {
                    "componentes": {
                        "A1": {"items": [{"item_code": "001"}, {"item_code": "002"}]}
                    }
                }
            },
        )()

        axis_set = set()
        componente_list, item_list = processar_compomentes_do_estado(
            axis_set, None, None, mock_state
        )

        assert "001" in item_list
        assert "002" in item_list

    def test_processa_componentes_com_filtro(self):
        """Testa processamento com filtro de componentes"""
        mock_state = type(
            "MockState",
            (),
            {
                "components_data": {
                    "componentes": {
                        "A1": {"items": []},
                        "B2": {"items": []},
                        "C3": {"items": []},
                    }
                }
            },
        )()

        axis_set = set()
        componente_filter = {"A1", "B2"}
        componente_list, item_list = processar_compomentes_do_estado(
            axis_set, componente_filter, None, mock_state
        )

        assert "A1" in componente_list
        assert "B2" in componente_list
        assert "C3" not in componente_list

    def test_processa_componentes_com_filtro_item(self):
        """Testa processamento com filtro de items"""
        mock_state = type(
            "MockState",
            (),
            {
                "components_data": {
                    "componentes": {
                        "A1": {
                            "items": [
                                {"item_code": "001"},
                                {"item_code": "002"},
                                {"item_code": "003"},
                            ]
                        }
                    }
                }
            },
        )()

        axis_set = set()
        item_filter = {"001", "002"}
        componente_list, item_list = processar_compomentes_do_estado(
            axis_set, None, item_filter, mock_state
        )

        assert "001" in item_list
        assert "002" in item_list
        assert "003" not in item_list


class TestFiltarListaPeloEixo:
    """Testa função filtar_lista_pelo_eixo"""

    def test_filtra_lista_vazia(self):
        """Testa filtragem com lista vazia"""
        mock_state = type("MockState", (), {"main_csv_file": []})()

        componente_filter, item_filter = filtar_lista_pelo_eixo(mock_state)

        assert componente_filter == set()
        assert item_filter == set()

    def test_filtra_lista_com_componentes(self):
        """Testa filtragem com componentes"""
        mock_state = type(
            "MockState",
            (),
            {
                "main_csv_file": [
                    {"componente": "A1", "item": "001"},
                    {"componente": "B2", "item": "002"},
                ]
            },
        )()

        componente_filter, item_filter = filtar_lista_pelo_eixo(mock_state)

        assert "A1" in componente_filter
        assert "B2" in componente_filter

    def test_filtra_lista_com_items(self):
        """Testa filtragem com items"""
        mock_state = type(
            "MockState", (), {"main_csv_file": [{"componente": "A1", "item": "001"}]}
        )()

        componente_filter, item_filter = filtar_lista_pelo_eixo(mock_state)

        assert "A1001" in item_filter

    def test_filtra_lista_normaliza_maiusculas(self):
        """Testa que valores são normalizados para maiúsculas"""
        mock_state = type(
            "MockState", (), {"main_csv_file": [{"componente": "a1", "item": "xyz"}]}
        )()

        componente_filter, item_filter = filtar_lista_pelo_eixo(mock_state)

        assert "A1" in componente_filter
        assert "A1XYZ" in item_filter

    def test_filtra_lista_extrai_eixo(self):
        """Testa extração de eixo (primeira letra do componente)"""
        mock_state = type(
            "MockState",
            (),
            {
                "main_csv_file": [
                    {"componente": "A1"},
                    {"componente": "B2"},
                    {"componente": "C3"},
                ]
            },
        )()

        componente_filter, item_filter = filtar_lista_pelo_eixo(mock_state)

        # Verifica que eixos foram extraídos
        assert "A1" in componente_filter
        assert "B2" in componente_filter
        assert "C3" in componente_filter

    def test_filtra_lista_sem_item(self):
        """Testa filtragem quando item está ausente"""
        mock_state = type(
            "MockState",
            (),
            {
                "main_csv_file": [
                    {"componente": "A1"},
                    {"componente": "B2", "item": "001"},
                ]
            },
        )()

        componente_filter, item_filter = filtar_lista_pelo_eixo(mock_state)

        assert "A1" in componente_filter
        assert "B2" in componente_filter
        assert "B2001" in item_filter

    def test_filtra_lista_main_csv_none(self):
        """Testa filtragem quando main_csv_file é None"""
        mock_state = type("MockState", (), {"main_csv_file": None})()

        componente_filter, item_filter = filtar_lista_pelo_eixo(mock_state)

        assert componente_filter == set()
        assert item_filter == set()
