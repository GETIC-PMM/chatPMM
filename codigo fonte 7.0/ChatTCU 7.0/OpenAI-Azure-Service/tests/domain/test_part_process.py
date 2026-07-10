"""
Testes para o modelo PartProcess.

Valida a estrutura e comportamento do modelo Pydantic que representa
uma peça processual no sistema e-Processo.
"""

import pytest
from pydantic import ValidationError

from src.domain.part_process import PartProcess


class TestPartProcess:
    """Testes para a classe PartProcess."""

    def test_deve_criar_instancia_com_todos_campos_validos(self):
        """Deve criar uma instância válida do modelo com todos os campos fornecidos."""
        part = PartProcess(
            codigo=12345,
            numero_ordem_peca=1,
            tipo_documento="Documento",
            tipo_documento_equivalente="DOC",
            assunto="Assunto do documento",
            data_hora_juntada="2024-01-15T10:30:00",
        )

        assert part.codigo == 12345
        assert part.numero_ordem_peca == 1
        assert part.tipo_documento == "Documento"
        assert part.tipo_documento_equivalente == "DOC"
        assert part.assunto == "Assunto do documento"
        assert part.data_hora_juntada == "2024-01-15T10:30:00"

    def test_deve_converter_campos_numericos_de_string(self):
        """Deve converter automaticamente strings para inteiros nos campos numéricos."""
        part = PartProcess(
            codigo="99999",
            numero_ordem_peca="5",
            tipo_documento="PDF",
            tipo_documento_equivalente="PDF",
            assunto="Teste",
            data_hora_juntada="2024-01-01",
        )

        assert part.codigo == 99999
        assert part.numero_ordem_peca == 5
        assert isinstance(part.codigo, int)
        assert isinstance(part.numero_ordem_peca, int)

    def test_deve_falhar_com_codigo_invalido(self):
        """Deve lançar ValidationError quando o código não puder ser convertido para int."""
        with pytest.raises(ValidationError) as exc_info:
            PartProcess(
                codigo="abc",
                numero_ordem_peca=1,
                tipo_documento="DOC",
                tipo_documento_equivalente="DOC",
                assunto="Teste",
                data_hora_juntada="2024-01-01",
            )

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("codigo",) for error in errors)

    def test_deve_falhar_com_numero_ordem_peca_invalido(self):
        """Deve lançar ValidationError quando numero_ordem_peca não puder ser convertido."""
        with pytest.raises(ValidationError) as exc_info:
            PartProcess(
                codigo=123,
                numero_ordem_peca="invalido",
                tipo_documento="DOC",
                tipo_documento_equivalente="DOC",
                assunto="Teste",
                data_hora_juntada="2024-01-01",
            )

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("numero_ordem_peca",) for error in errors)

    def test_deve_falhar_quando_campos_obrigatorios_ausentes(self):
        """Deve lançar ValidationError quando campos obrigatórios não são fornecidos."""
        with pytest.raises(ValidationError) as exc_info:
            PartProcess(codigo=123)

        errors = exc_info.value.errors()
        # Todos os campos são obrigatórios
        assert len(errors) == 5  # numero_ordem_peca, tipo_documento, etc

    def test_deve_aceitar_codigo_zero(self):
        """Deve aceitar zero como valor válido para código."""
        part = PartProcess(
            codigo=0,
            numero_ordem_peca=1,
            tipo_documento="DOC",
            tipo_documento_equivalente="DOC",
            assunto="Teste",
            data_hora_juntada="2024-01-01",
        )

        assert part.codigo == 0

    def test_deve_aceitar_numero_ordem_peca_zero(self):
        """Deve aceitar zero como valor válido para numero_ordem_peca."""
        part = PartProcess(
            codigo=123,
            numero_ordem_peca=0,
            tipo_documento="DOC",
            tipo_documento_equivalente="DOC",
            assunto="Teste",
            data_hora_juntada="2024-01-01",
        )

        assert part.numero_ordem_peca == 0

    def test_deve_aceitar_strings_vazias(self):
        """Deve aceitar strings vazias nos campos de texto."""
        part = PartProcess(
            codigo=123,
            numero_ordem_peca=1,
            tipo_documento="",
            tipo_documento_equivalente="",
            assunto="",
            data_hora_juntada="",
        )

        assert part.tipo_documento == ""
        assert part.tipo_documento_equivalente == ""
        assert part.assunto == ""
        assert part.data_hora_juntada == ""

    def test_deve_ser_serializavel_para_dict(self):
        """Deve ser capaz de serializar o modelo para dicionário."""
        part = PartProcess(
            codigo=123,
            numero_ordem_peca=1,
            tipo_documento="DOC",
            tipo_documento_equivalente="DOC",
            assunto="Teste",
            data_hora_juntada="2024-01-01",
        )

        dict_result = part.model_dump()

        assert isinstance(dict_result, dict)
        assert dict_result["codigo"] == 123
        assert dict_result["numero_ordem_peca"] == 1
        assert dict_result["tipo_documento"] == "DOC"

    def test_deve_ser_serializavel_para_json(self):
        """Deve ser capaz de serializar o modelo para JSON."""
        part = PartProcess(
            codigo=123,
            numero_ordem_peca=1,
            tipo_documento="DOC",
            tipo_documento_equivalente="DOC",
            assunto="Teste",
            data_hora_juntada="2024-01-01",
        )

        json_str = part.model_dump_json()

        assert isinstance(json_str, str)
        assert '"codigo":123' in json_str
        assert '"tipo_documento":"DOC"' in json_str

    def test_deve_recriar_instancia_a_partir_de_dict(self):
        """Deve conseguir criar uma nova instância a partir de um dicionário."""
        data = {
            "codigo": 456,
            "numero_ordem_peca": 3,
            "tipo_documento": "Peticao",
            "tipo_documento_equivalente": "PET",
            "assunto": "Assunto da petição",
            "data_hora_juntada": "2024-03-20T14:00:00",
        }

        part = PartProcess(**data)

        assert part.codigo == 456
        assert part.numero_ordem_peca == 3
        assert part.tipo_documento == "Peticao"

    def test_deve_aceitar_codigos_negativos(self):
        """Deve aceitar números negativos nos campos numéricos (se aplicável ao domínio)."""
        part = PartProcess(
            codigo=-1,
            numero_ordem_peca=-1,
            tipo_documento="DOC",
            tipo_documento_equivalente="DOC",
            assunto="Teste",
            data_hora_juntada="2024-01-01",
        )

        assert part.codigo == -1
        assert part.numero_ordem_peca == -1

    def test_deve_preservar_espacos_em_strings(self):
        """Deve preservar espaços em branco nos campos de string."""
        part = PartProcess(
            codigo=123,
            numero_ordem_peca=1,
            tipo_documento="  Documento com espaços  ",
            tipo_documento_equivalente="DOC",
            assunto="  Assunto  ",
            data_hora_juntada="2024-01-01",
        )

        assert part.tipo_documento == "  Documento com espaços  "
        assert part.assunto == "  Assunto  "

    def test_deve_aceitar_caracteres_especiais_em_strings(self):
        """Deve aceitar caracteres especiais e acentuação nos campos de string."""
        part = PartProcess(
            codigo=123,
            numero_ordem_peca=1,
            tipo_documento="Documento — Especial & Único",
            tipo_documento_equivalente="DOC/ESP",
            assunto="Açãõ, petição n° 123/456",
            data_hora_juntada="2024-01-01T10:30:00",
        )

        assert "—" in part.tipo_documento
        assert "Açãõ" in part.assunto
        assert "n°" in part.assunto
