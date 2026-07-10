import pytest
from pydantic import ValidationError

from src.domain.schemas import (
    ChatGptInput,
    ChatInput,
    SolicitacaoOut,
    SolicitacaoUpdateIn,
    SwaggerUIConfig,
)
from src.infrastructure.env import MODELO_PADRAO


class TestSwaggerUIConfig:
    """Testes para a classe SwaggerUIConfig."""

    def test_deve_criar_instancia_com_valores_padrao(self):
        """Verifica que a instância é criada com valores padrão corretos."""
        config = SwaggerUIConfig()

        assert (
            config.url_js
            == "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"
        )
        assert (
            config.url_css
            == "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css"
        )
        assert config.url_icone == "https://fastapi.tiangolo.com/img/favicon.png"
        assert (
            config.url_preset_autonomo
            == "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-standalone-preset.js"
        )

    def test_deve_aceitar_urls_customizadas(self):
        """Verifica que URLs customizadas podem ser fornecidas."""
        config = SwaggerUIConfig(
            url_js="https://custom.com/js",
            url_css="https://custom.com/css",
            url_icone="https://custom.com/icon.png",
            url_preset_autonomo="https://custom.com/preset.js",
        )

        assert config.url_js == "https://custom.com/js"
        assert config.url_css == "https://custom.com/css"
        assert config.url_icone == "https://custom.com/icon.png"
        assert config.url_preset_autonomo == "https://custom.com/preset.js"

    def test_deve_aceitar_urls_parcialmente_customizadas(self):
        """Verifica que apenas algumas URLs podem ser customizadas."""
        config = SwaggerUIConfig(
            url_js="https://custom.com/js",
            url_css="https://custom.com/css",
        )

        assert config.url_js == "https://custom.com/js"
        assert config.url_css == "https://custom.com/css"
        assert config.url_icone == "https://fastapi.tiangolo.com/img/favicon.png"
        assert (
            config.url_preset_autonomo
            == "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-standalone-preset.js"
        )

    def test_deve_validar_tipo_string_para_url_js(self):
        """Verifica que url_js deve ser uma *string*."""
        with pytest.raises(ValidationError) as exc_info:
            SwaggerUIConfig(url_js=123)

        erros = exc_info.value.errors()
        assert len(erros) == 1
        assert erros[0]["loc"] == ("url_js",)
        assert erros[0]["type"] == "string_type"

    def test_deve_validar_tipo_string_para_url_css(self):
        """Verifica que url_css deve ser uma *string*."""
        with pytest.raises(ValidationError) as exc_info:
            SwaggerUIConfig(url_css=123)

        erros = exc_info.value.errors()
        assert len(erros) == 1
        assert erros[0]["loc"] == ("url_css",)
        assert erros[0]["type"] == "string_type"

    def test_deve_validar_tipo_string_para_url_icone(self):
        """Verifica que url_icone deve ser uma *string*."""
        with pytest.raises(ValidationError) as exc_info:
            SwaggerUIConfig(url_icone=123)

        erros = exc_info.value.errors()
        assert len(erros) == 1
        assert erros[0]["loc"] == ("url_icone",)
        assert erros[0]["type"] == "string_type"

    def test_deve_validar_tipo_string_para_url_preset_autonomo(self):
        """Verifica que url_preset_autonomo deve ser uma *string*."""
        with pytest.raises(ValidationError) as exc_info:
            SwaggerUIConfig(url_preset_autonomo=123)

        erros = exc_info.value.errors()
        assert len(erros) == 1
        assert erros[0]["loc"] == ("url_preset_autonomo",)
        assert erros[0]["type"] == "string_type"

    def test_deve_permitir_strings_vazias(self):
        """Verifica que *strings* vazias são aceitas para URLs."""
        config = SwaggerUIConfig(
            url_js="",
            url_css="",
            url_icone="",
            url_preset_autonomo="",
        )

        assert config.url_js == ""
        assert config.url_css == ""
        assert config.url_icone == ""
        assert config.url_preset_autonomo == ""

    def test_deve_rejeitar_valores_none_para_campos_obrigatorios(self):
        """Verifica que valores None não são aceitos para campos com valores padrão."""
        with pytest.raises(ValidationError) as exc_info:
            SwaggerUIConfig(url_js=None)

        erros = exc_info.value.errors()
        assert len(erros) == 1
        assert erros[0]["loc"] == ("url_js",)
        assert erros[0]["type"] == "string_type"

    def test_deve_serializar_para_dict(self):
        """Verifica que a configuração pode ser serializada para dicionário."""
        config = SwaggerUIConfig(
            url_js="https://custom.com/js",
            url_css="https://custom.com/css",
        )

        resultado = config.model_dump()

        assert isinstance(resultado, dict)
        assert resultado["url_js"] == "https://custom.com/js"
        assert resultado["url_css"] == "https://custom.com/css"
        assert resultado["url_icone"] == "https://fastapi.tiangolo.com/img/favicon.png"
        assert (
            resultado["url_preset_autonomo"]
            == "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-standalone-preset.js"
        )

    def test_deve_criar_instancia_a_partir_de_dict(self):
        """Verifica que a configuração pode ser criada a partir de um dicionário."""
        dados = {
            "url_js": "https://custom.com/js",
            "url_css": "https://custom.com/css",
            "url_icone": "https://custom.com/icon.png",
            "url_preset_autonomo": "https://custom.com/preset.js",
        }

        config = SwaggerUIConfig(**dados)

        assert config.url_js == "https://custom.com/js"
        assert config.url_css == "https://custom.com/css"
        assert config.url_icone == "https://custom.com/icon.png"
        assert config.url_preset_autonomo == "https://custom.com/preset.js"


class TestChatGptInputBuscaWeb:
    """
    Testes para validar mudanças no campo busca_web (anteriormente desabilitar_websearch).
    Commits: f72e32561a1292e032f2e0d3a3e199fd19585a7b, 0e62172842bd40932804ed2a5b147bafc07e45d5
    """

    def test_chatgptinput_busca_web_padrao_false(self):
        """
        Verifica que busca_web tem valor padrão False.
        """
        input_data = ChatGptInput(
            prompt_usuario="dGVzdGU=",  # "teste" em base64
            login="usuario_teste",
        )

        assert input_data.busca_web is False, "busca_web deveria ter valor padrão False"

    def test_chatgptinput_busca_web_pode_ser_false(self):
        """Verifica que busca_web pode ser explicitamente definido como False."""
        input_data = ChatGptInput(
            prompt_usuario="dGVzdGU=",
            login="usuario_teste",
            busca_web=False,
        )

        assert input_data.busca_web is False

    def test_chatgptinput_busca_web_pode_ser_true(self):
        """Verifica que busca_web pode ser explicitamente definido como True."""
        input_data = ChatGptInput(
            prompt_usuario="dGVzdGU=",
            login="usuario_teste",
            busca_web=True,
        )

        assert input_data.busca_web is True

    def test_chatinput_busca_web_padrao_false(self):
        """
        Verifica que ChatInput.busca_web tem valor padrão False.
        """
        input_data = ChatInput(
            prompt_usuario="teste",
            llm=MODELO_PADRAO,
        )

        assert input_data.busca_web is False, "busca_web deveria ter valor padrão False"

    def test_chatinput_busca_web_pode_ser_true(self):
        """Verifica que ChatInput.busca_web pode ser explicitamente True."""
        input_data = ChatInput(
            prompt_usuario="teste",
            llm=MODELO_PADRAO,
            busca_web=True,
        )

        assert input_data.busca_web is True

    def test_chatinput_to_chat_gpt_input_preserva_busca_web(self):
        """Verifica que to_chat_gpt_input preserva o valor de busca_web."""
        input_data = ChatInput(
            prompt_usuario="teste",
            llm=MODELO_PADRAO,
            busca_web=False,
        )

        chat_gpt_input = input_data.to_chat_gpt_input()

        assert chat_gpt_input.busca_web is False


class TestChatGptInputRaciocinio:
    """
    Testes para validar mudanças no campo raciocinio (anteriormente desabilitar_raciocinio).
    Commit: 0e62172842bd40932804ed2a5b147bafc07e45d5
    """

    def test_chatgptinput_raciocinio_padrao_true(self):
        """Verifica que raciocinio tem valor padrão True."""
        input_data = ChatGptInput(
            prompt_usuario="dGVzdGU=",
            login="usuario_teste",
        )

        assert input_data.raciocinio is True

    def test_chatgptinput_raciocinio_pode_ser_true(self):
        """Verifica que raciocinio pode ser explicitamente True."""
        input_data = ChatGptInput(
            prompt_usuario="dGVzdGU=",
            login="usuario_teste",
            raciocinio=True,
        )

        assert input_data.raciocinio is True

    def test_chatinput_raciocinio_padrao_true(self):
        """Verifica que ChatInput.raciocinio tem valor padrão true."""
        input_data = ChatInput(
            prompt_usuario="teste",
            llm=MODELO_PADRAO,
        )

        assert input_data.raciocinio is True

    def test_chatinput_raciocinio_pode_ser_false(self):
        """Verifica que ChatInput.raciocinio pode ser True."""
        input_data = ChatInput(
            prompt_usuario="teste",
            llm=MODELO_PADRAO,
            raciocinio=False,
        )

        assert input_data.raciocinio is False


class TestSolicitacaoSchemasComCampoMelhoria:
    """
    Testes para validar adição do campo 'melhoria' nos schemas de solicitação.
    Commit: fd097aafe40759e54fcbf2291a47b8291fe49a02
    """

    def test_solicitacao_update_in_aceita_campo_melhoria(self):
        """Verifica que SolicitacaoUpdateIn aceita o campo 'melhoria'."""
        update_data = SolicitacaoUpdateIn(
            melhoria=True,
        )

        assert update_data.melhoria is True

    def test_solicitacao_update_in_melhoria_pode_ser_false(self):
        """Verifica que SolicitacaoUpdateIn.melhoria pode ser False."""
        update_data = SolicitacaoUpdateIn(
            melhoria=False,
        )

        assert update_data.melhoria is False

    def test_solicitacao_update_in_melhoria_opcional(self):
        """Verifica que melhoria é opcional em SolicitacaoUpdateIn."""
        update_data = SolicitacaoUpdateIn(
            observacoes_equipe="Algumas observações",
        )

        assert update_data.melhoria is None

    def test_solicitacao_out_campo_melhoria_padrao_false(self):
        """Verifica que SolicitacaoOut.melhoria tem valor padrão False."""
        solicitacao = SolicitacaoOut(
            id="123",
            tipo="problema",
            descricao="Descrição do problema",
            data_criacao="2023-01-01T00:00:00",
            usuario_id="user123",
            usuario_nome="João Silva",
        )

        assert solicitacao.melhoria is False, (
            "Campo 'melhoria' deveria ter valor padrão False"
        )

    def test_solicitacao_out_melhoria_pode_ser_true(self):
        """Verifica que SolicitacaoOut.melhoria pode ser True."""
        solicitacao = SolicitacaoOut(
            id="123",
            tipo="problema",
            descricao="Descrição do problema",
            data_criacao="2023-01-01T00:00:00",
            usuario_id="user123",
            usuario_nome="João Silva",
            melhoria=True,
        )

        assert solicitacao.melhoria is True

    def test_solicitacao_out_validacao_campos_obrigatorios_com_melhoria(self):
        """Verifica que campos obrigatórios ainda são validados com campo melhoria."""
        with pytest.raises(ValidationError) as exc_info:
            SolicitacaoOut(
                # Faltando campos obrigatórios
                melhoria=True,
            )

        errors = exc_info.value.errors()
        campos_faltantes = {error["loc"][0] for error in errors}

        # Verifica que os campos obrigatórios estão sendo requeridos
        assert "id" in campos_faltantes
        assert "tipo" in campos_faltantes
        assert "descricao" in campos_faltantes
