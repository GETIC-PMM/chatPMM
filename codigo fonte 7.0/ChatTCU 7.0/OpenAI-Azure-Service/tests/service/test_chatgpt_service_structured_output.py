"""Testes unitários para o fluxo de saída estruturada (structured output)
em src/service/chatgpt_service.py.

Cobre: OpenAICompatibleModel, __build_model_from_schema, __get_python_type,
__create_structured_model, __get_dynamic_result e __get_dynamic_model.
"""

from typing import List

import pytest
from pydantic import BaseModel, Field, create_model

from src.domain.schemas import ChatGptInput, OutputSchemaDefinition, PropertyDefinition
from src.service import chatgpt_service

# ---------------------------------------------------------------------------
# Atalhos para funções privadas do módulo (module-level, sem name-mangling).
# Funções definidas no topo do módulo com prefixo __ não sofrem name-mangling
# em Python; são acessíveis diretamente via getattr.
# ---------------------------------------------------------------------------
_OpenAICompatibleModel = chatgpt_service.OpenAICompatibleModel
_build_model_from_schema = getattr(chatgpt_service, "__build_model_from_schema")
_get_python_type = getattr(chatgpt_service, "__get_python_type")
_get_dynamic_result = getattr(chatgpt_service, "__get_dynamic_result")
_get_dynamic_model = getattr(chatgpt_service, "__get_dynamic_model")
_create_structured_model = getattr(chatgpt_service, "__create_structured_model")


# =================== Testes: OpenAICompatibleModel ==========================


class TestOpenAICompatibleModel:
    """Testa o patch de schema que garante compatibilidade com o strict mode da OpenAI."""

    def test_model_json_schema_adiciona_required_e_additional_properties_false(self):
        """Verifica que todos os campos aparecem em 'required' e additionalProperties=false."""
        Modelo = create_model(
            "Exemplo",
            __base__=_OpenAICompatibleModel,
            titulo=(str, Field(..., description="Título")),
            descricao=(str, Field(..., description="Descrição")),
        )

        schema = Modelo.model_json_schema()

        assert "required" in schema
        assert set(schema["required"]) == {"titulo", "descricao"}
        assert schema["additionalProperties"] is False

    def test_model_json_schema_modelos_aninhados(self):
        """Verifica que $defs (modelos aninhados) também recebem required e additionalProperties."""
        Interno = create_model(
            "Interno",
            __base__=_OpenAICompatibleModel,
            campo_a=(str, Field(..., description="A")),
            campo_b=(int, Field(..., description="B")),
        )

        Externo = create_model(
            "Externo",
            __base__=_OpenAICompatibleModel,
            nome=(str, Field(..., description="Nome")),
            detalhe=(Interno, Field(..., description="Detalhe")),
        )

        schema = Externo.model_json_schema()

        # Verifica o nível raiz
        assert set(schema["required"]) == {"nome", "detalhe"}
        assert schema["additionalProperties"] is False

        # Verifica as definições internas ($defs)
        assert "$defs" in schema
        for def_name, definition in schema["$defs"].items():
            if "properties" in definition:
                assert "required" in definition
                assert definition["additionalProperties"] is False


# =================== Testes: __get_python_type ==============================


class TestGetPythonType:
    """Testa a tradução de JSON Schema types para tipos Python."""

    @pytest.mark.parametrize(
        "json_type, expected_python_type",
        [
            ("string", str),
            ("integer", int),
            ("number", float),
            ("boolean", bool),
        ],
    )
    def test_tipos_escalares(self, json_type, expected_python_type):
        """Verifica mapeamento de tipos escalares."""
        prop = {"type": json_type}
        result = _get_python_type(prop, field_name="campo")
        assert result is expected_python_type

    def test_tipo_desconhecido_fallback_str(self):
        """Tipo inexistente no TYPE_MAP deve retornar str como fallback."""
        prop = {"type": "desconhecido"}
        result = _get_python_type(prop, field_name="campo")
        assert result is str

    def test_array_de_escalares_string(self):
        """Array de strings deve retornar List[str]."""
        prop = {"type": "array", "items": {"type": "string"}}
        result = _get_python_type(prop, field_name="tags")
        assert result == List[str]

    def test_array_de_escalares_inteiros(self):
        """Array de inteiros deve retornar List[int]."""
        prop = {"type": "array", "items": {"type": "integer"}}
        result = _get_python_type(prop, field_name="ids")
        assert result == List[int]

    def test_array_de_objetos_cria_modelo(self):
        """Array de objetos deve criar um sub-modelo Pydantic e retornar List[Modelo]."""
        prop = {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "nome": {"type": "string", "description": "Nome do item"},
                    "valor": {"type": "number", "description": "Valor"},
                },
                "required": ["nome", "valor"],
            },
        }
        result = _get_python_type(prop, field_name="itens")

        # Deve ser List[<algum modelo>]
        assert hasattr(result, "__origin__")  # é um tipo genérico
        assert result.__origin__ is list
        inner = result.__args__[0]
        assert issubclass(inner, BaseModel)

        # Verifica os campos do modelo interno
        fields = inner.model_fields
        assert "nome" in fields
        assert "valor" in fields

    def test_objeto_inline_cria_modelo(self):
        """Propriedade type=object deve criar e retornar um sub-modelo Pydantic."""
        prop = {
            "type": "object",
            "properties": {
                "endereco": {"type": "string", "description": "Endereço"},
                "cep": {"type": "string", "description": "CEP"},
            },
            "required": ["endereco"],
        }
        result = _get_python_type(prop, field_name="localizacao")

        assert issubclass(result, BaseModel)
        fields = result.model_fields
        assert "endereco" in fields
        assert "cep" in fields

    def test_aceita_property_definition_como_objeto(self):
        """Deve funcionar quando recebe um PropertyDefinition (com atributos, não dict)."""
        prop = PropertyDefinition(
            type="string",
            description="Campo texto",
        )
        result = _get_python_type(prop, field_name="texto")
        assert result is str


# =================== Testes: __build_model_from_schema ======================


class TestBuildModelFromSchema:
    """Testa a construção de modelos Pydantic a partir de dicts de schema JSON."""

    def test_objeto_simples_com_campos_obrigatorios(self):
        """Modelo com campos string, int e bool obrigatórios."""
        schema = {
            "properties": {
                "titulo": {"type": "string", "description": "Título"},
                "paginas": {"type": "integer", "description": "Páginas"},
                "ativo": {"type": "boolean", "description": "Ativo"},
            },
            "required": ["titulo", "paginas", "ativo"],
        }

        Model = _build_model_from_schema("DocumentoSimples", schema)

        assert issubclass(Model, BaseModel)
        fields = Model.model_fields
        assert "titulo" in fields
        assert "paginas" in fields
        assert "ativo" in fields

        # Deve instanciar corretamente
        inst = Model(titulo="Teste", paginas=10, ativo=True)
        assert inst.titulo == "Teste"
        assert inst.paginas == 10
        assert inst.ativo is True

    def test_campo_opcional_quando_fora_de_required(self):
        """Campos fora da lista 'required' devem ser Optional com default=None."""
        schema = {
            "properties": {
                "nome": {"type": "string", "description": "Nome"},
                "apelido": {"type": "string", "description": "Apelido"},
            },
            "required": ["nome"],
        }

        Model = _build_model_from_schema("Pessoa", schema)

        # 'apelido' deve ser opcional
        inst = Model(nome="Fulano")
        assert inst.nome == "Fulano"
        assert inst.apelido is None

    def test_objeto_aninhado_cria_sub_modelo(self):
        """Propriedade type=object deve gerar um sub-modelo aninhado."""
        schema = {
            "properties": {
                "nome": {"type": "string", "description": "Nome"},
                "endereco": {
                    "type": "object",
                    "description": "Endereço",
                    "properties": {
                        "rua": {"type": "string", "description": "Rua"},
                        "numero": {"type": "integer", "description": "Número"},
                    },
                    "required": ["rua", "numero"],
                },
            },
            "required": ["nome", "endereco"],
        }

        Model = _build_model_from_schema("PessoaComEndereco", schema)

        fields = Model.model_fields
        assert "endereco" in fields

        # O tipo de 'endereco' deve ser um sub-modelo
        endereco_type = fields["endereco"].annotation
        assert issubclass(endereco_type, BaseModel)

        # Instanciação completa
        inst = Model(nome="João", endereco={"rua": "Rua A", "numero": 42})
        assert inst.endereco.rua == "Rua A"
        assert inst.endereco.numero == 42

    def test_array_de_objetos_cria_lista_de_sub_modelos(self):
        """Propriedade type=array com items type=object deve gerar List[SubModelo]."""
        schema = {
            "properties": {
                "produtos": {
                    "type": "array",
                    "description": "Lista de produtos",
                    "items": {
                        "type": "object",
                        "properties": {
                            "nome": {"type": "string", "description": "Nome"},
                            "preco": {"type": "number", "description": "Preço"},
                        },
                        "required": ["nome", "preco"],
                    },
                },
            },
            "required": ["produtos"],
        }

        Model = _build_model_from_schema("Catalogo", schema)

        inst = Model(
            produtos=[
                {"nome": "Caneta", "preco": 2.5},
                {"nome": "Caderno", "preco": 15.0},
            ]
        )
        assert len(inst.produtos) == 2
        assert inst.produtos[0].nome == "Caneta"
        assert inst.produtos[1].preco == 15.0

    def test_herda_de_openai_compatible_model(self):
        """Modelo gerado deve herdar de OpenAICompatibleModel."""
        schema = {
            "properties": {
                "campo": {"type": "string", "description": "Um campo"},
            },
            "required": ["campo"],
        }

        Model = _build_model_from_schema("ModeloBase", schema)
        assert issubclass(Model, _OpenAICompatibleModel)


# =================== Testes: __create_structured_model ======================


class TestCreateStructuredModel:
    """Testa a criação de modelos com create_model usando OpenAICompatibleModel como base."""

    def test_cria_modelo_com_base_correta(self):
        """Deve criar modelo herdando de OpenAICompatibleModel."""
        fields = {
            "nome": (str, Field(..., description="Nome")),
            "idade": (int, Field(..., description="Idade")),
        }

        Model = _create_structured_model("TestModel", fields)

        assert issubclass(Model, _OpenAICompatibleModel)
        inst = Model(nome="Ana", idade=30)
        assert inst.nome == "Ana"
        assert inst.idade == 30


# =================== Testes: __get_dynamic_result ===========================


class TestGetDynamicResult:
    """Testa a criação do modelo ApiResponse com result e metadata."""

    def test_cria_modelo_com_result_e_metadata(self):
        """O modelo gerado deve ter campos 'result' e 'metadata'."""
        InnerModel = create_model(
            "Inner",
            __base__=_OpenAICompatibleModel,
            texto=(str, Field(..., description="Texto")),
        )

        ApiResponse = _get_dynamic_result(InnerModel)
        fields = ApiResponse.model_fields

        assert "result" in fields
        assert "metadata" in fields

        # metadata deve ser Optional (default None)
        inst = ApiResponse(result=InnerModel(texto="Olá"))
        assert inst.result.texto == "Olá"
        assert inst.metadata is None

    def test_result_aceita_lista_de_modelos(self):
        """O campo 'result' deve funcionar com List[Modelo]."""
        ItemModel = create_model(
            "Item",
            __base__=_OpenAICompatibleModel,
            valor=(int, Field(..., description="Valor")),
        )

        ApiResponse = _get_dynamic_result(List[ItemModel])

        inst = ApiResponse(
            result=[ItemModel(valor=1), ItemModel(valor=2)],
            metadata={"total": 2},
        )
        assert len(inst.result) == 2
        assert inst.result[0].valor == 1
        assert inst.metadata == {"total": 2}

    def test_herda_de_openai_compatible_model(self):
        """ApiResponse deve herdar de OpenAICompatibleModel."""
        inner = create_model(
            "X",
            __base__=_OpenAICompatibleModel,
            a=(str, Field(..., description="a")),
        )
        ApiResponse = _get_dynamic_result(inner)
        assert issubclass(ApiResponse, _OpenAICompatibleModel)


# =================== Testes: __get_dynamic_model ============================


class TestGetDynamicModel:
    """Testa o ponto de entrada que converte OutputSchemaDefinition em um modelo dinâmico."""

    def _make_chat_input(self, output_schema=None) -> ChatGptInput:
        return ChatGptInput(
            prompt_usuario="dGVzdGU=",
            output_schema=output_schema,
        )

    def test_retorna_none_sem_output_schema(self):
        """Quando output_schema é None, deve retornar None."""
        chat = self._make_chat_input(output_schema=None)
        result = _get_dynamic_model(chat)
        assert result is None

    def test_schema_tipo_object_cria_api_response(self):
        """Schema tipo 'object' deve gerar ApiResponse com StructuredResponse no campo result."""
        schema = OutputSchemaDefinition(
            type="object",
            properties={
                "titulo": PropertyDefinition(type="string", description="Título"),
                "nota": PropertyDefinition(type="integer", description="Nota"),
            },
            required=["titulo", "nota"],
        )

        chat = self._make_chat_input(output_schema=schema)
        Model = _get_dynamic_model(chat)

        assert Model is not None
        fields = Model.model_fields
        assert "result" in fields
        assert "metadata" in fields

        # Instanciação funcional
        inst = Model(result={"titulo": "Teste", "nota": 10})
        assert inst.result.titulo == "Teste"
        assert inst.result.nota == 10

    def test_schema_tipo_array_cria_api_response_com_lista(self):
        """Schema tipo 'array' deve gerar ApiResponse com List[ItemModel] no campo result."""
        schema = OutputSchemaDefinition(
            type="array",
            items={
                "type": "object",
                "properties": {
                    "nome": {"type": "string", "description": "Nome"},
                    "ativo": {"type": "boolean", "description": "Ativo"},
                },
                "required": ["nome", "ativo"],
            },
        )

        chat = self._make_chat_input(output_schema=schema)
        Model = _get_dynamic_model(chat)

        assert Model is not None

        inst = Model(
            result=[
                {"nome": "Item A", "ativo": True},
                {"nome": "Item B", "ativo": False},
            ]
        )
        assert len(inst.result) == 2
        assert inst.result[0].nome == "Item A"
        assert inst.result[1].ativo is False

    def test_schema_tipo_nao_suportado_levanta_value_error(self):
        """Tipo raiz diferente de 'object' ou 'array' deve lançar ValueError."""
        schema = OutputSchemaDefinition(type="string")

        chat = self._make_chat_input(output_schema=schema)

        with pytest.raises(ValueError, match="Schema root type não suportado"):
            _get_dynamic_model(chat)

    def test_schema_objeto_com_propriedades_aninhadas(self):
        """Objeto com sub-objetos e arrays de objetos deve funcionar corretamente."""
        schema = OutputSchemaDefinition(
            type="object",
            properties={
                "resumo": PropertyDefinition(type="string", description="Resumo"),
                "itens": PropertyDefinition(
                    type="array",
                    description="Lista de itens",
                    items={
                        "type": "object",
                        "properties": {
                            "descricao": {
                                "type": "string",
                                "description": "Descrição",
                            },
                            "quantidade": {
                                "type": "integer",
                                "description": "Quantidade",
                            },
                        },
                        "required": ["descricao", "quantidade"],
                    },
                ),
            },
            required=["resumo", "itens"],
        )

        chat = self._make_chat_input(output_schema=schema)
        Model = _get_dynamic_model(chat)

        inst = Model(
            result={
                "resumo": "Resumo geral",
                "itens": [
                    {"descricao": "Item 1", "quantidade": 5},
                    {"descricao": "Item 2", "quantidade": 3},
                ],
            }
        )
        assert inst.result.resumo == "Resumo geral"
        assert len(inst.result.itens) == 2
        assert inst.result.itens[0].descricao == "Item 1"

    def test_model_dump_json_funciona_no_modelo_gerado(self):
        """O modelo dinâmico gerado deve serializar corretamente para JSON."""
        schema = OutputSchemaDefinition(
            type="object",
            properties={
                "resposta": PropertyDefinition(type="string", description="Resposta"),
            },
            required=["resposta"],
        )

        chat = self._make_chat_input(output_schema=schema)
        Model = _get_dynamic_model(chat)

        inst = Model(result={"resposta": "OK"})
        json_str = inst.model_dump_json()

        assert '"result"' in json_str
        assert '"resposta"' in json_str
        assert '"OK"' in json_str

    def test_schema_json_do_modelo_gerado_tem_strict_mode(self):
        """O schema JSON do modelo gerado deve ter required e additionalProperties: false."""
        schema = OutputSchemaDefinition(
            type="object",
            properties={
                "campo": PropertyDefinition(type="string", description="Campo"),
            },
            required=["campo"],
        )

        chat = self._make_chat_input(output_schema=schema)
        Model = _get_dynamic_model(chat)
        json_schema = Model.model_json_schema()

        assert json_schema.get("additionalProperties") is False
        assert "required" in json_schema
        assert "result" in json_schema["required"]
