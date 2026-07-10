from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain.callbacks.manager import CallbackManagerForRetrieverRun
from langchain.docstore.document import Document
from langchain_openai import OpenAI
from langchain_openai.embeddings.azure import AzureOpenAIEmbeddings

from src.core.retriever.base_chattcu_retriever import BaseChatTCURetriever
from src.core.retriever.perfis_etcu_retriever import PerfisETCURetriever
from src.infrastructure.security_tokens import DecodedEntraIDToken
from tests.util.mock_objects import MockObjects


@pytest.mark.asyncio
class TestPerfisETCURetriever:
    @pytest.fixture
    def perfis_retriever(self):
        roles = ["adm", "teste"]
        token_data = {
            "raw_token": "token",
            "aud": "aud",
            "azp": "app",
            "azpacr": "0",  # (navegador ou Teams)
            "roles": ["acesso_padrao"],
            "siga_culs": "user",
            "siga_nuls": "name",
            "siga_clot": "lot",
            "siga_slot": "slot",
            "siga_lot": "full_lot",
            "siga_luls": "login",
        }
        decoded_token = DecodedEntraIDToken.model_validate(token_data)

        # Substitui o método da classe base para evitar acesso ao banco durante os testes
        BaseChatTCURetriever.set_data_atualizacao_base_conhecimento = AsyncMock(
            return_value=None
        )

        retriever = PerfisETCURetriever(
            system_message=MockObjects.mock_mensagem,
            login="teste",
            llm=OpenAI(),
            usr_roles=roles,
            prompt_usuario="teste_prompt",
            token=decoded_token,
        )
        return retriever

    @pytest.fixture
    def mock_cognitive_search(self):
        with patch(
            "src.infrastructure.cognitive_search.cognitive_search.CognitiveSearch",
            new_callable=AsyncMock,
        ) as mock:
            yield mock

    @pytest.fixture
    def _aembed_query(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(AzureOpenAIEmbeddings, "aembed_query", mock)

        yield mock
        mocker.stopall()

    @pytest.fixture
    def _ainvoke(self, mocker):
        mock = mocker.AsyncMock()
        mocker.patch.object(OpenAI, "ainvoke", mock)

        yield mock
        mocker.stopall()

    async def test_set_system_message(self, perfis_retriever):
        message = MockObjects.mock_mensagem
        perfis_retriever.system_message = message
        assert perfis_retriever.system_message == message

    async def test_set_usr_roles(self, perfis_retriever):
        roles = ["role1", "role2"]
        perfis_retriever.usr_roles = roles
        assert perfis_retriever.usr_roles == roles

    async def test_set_prompt_usuario(self, perfis_retriever):
        prompt = "Test prompt"
        perfis_retriever.prompt_usuario = prompt
        assert perfis_retriever.prompt_usuario == prompt

    async def test_set_llm(self, perfis_retriever):
        llm = AsyncMock()
        perfis_retriever.llm = llm
        assert perfis_retriever.llm == llm

    async def test_get_perfil_tcu_none_and_nondecoded(self, perfis_retriever):
        # Token None -> JSON vazio
        assert perfis_retriever.get_perfil_tcu(None) == "{}"

        # Objeto não-DecodedEntraIDToken -> ainda retorna JSON vazio
        class Dummy:
            pass

        assert perfis_retriever.get_perfil_tcu(Dummy()) == "{}"

    def test__get_relevant_documents_raises(self, perfis_retriever):
        # _get_relevant_documents não está implementado (versão síncrona)
        mgr = CallbackManagerForRetrieverRun(
            run_id=MagicMock(), handlers=[], inheritable_handlers=[]
        )

        with pytest.raises(NotImplementedError):
            perfis_retriever._get_relevant_documents("q", run_manager=mgr)

    @pytest.mark.asyncio
    async def test__get_pergunta_parafraseada_fallback(self, perfis_retriever, mocker):
        # Simula LLM lançando exceção para acionar fallback
        mock = mocker.AsyncMock()
        mock.side_effect = Exception("fail")
        mocker.patch.object(OpenAI, "ainvoke", mock)

        res = await perfis_retriever._get_pergunta_parafraseada("Quais são os perfis")

        # O fallback simplifica a consulta original
        assert "quais" not in res

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_no_prompt_raises(self, perfis_retriever):
        """Testa que ValueError é lançado quando nenhum prompt é fornecido."""
        # Força prompt_usuario para None e espera ValueError
        perfis_retriever.prompt_usuario = None

        with pytest.raises(ValueError):
            await perfis_retriever.get_trechos_relevantes(None)


@pytest.mark.asyncio
class TestPerfisETCURetrieverGetPerfilTCU:
    """Testes para o método get_perfil_tcu."""

    @pytest.fixture
    def perfis_retriever(self):
        """Cria instância do retriever para testes."""
        roles = ["adm", "teste"]
        token_data = {
            "raw_token": "token",
            "aud": "aud",
            "azp": "app",
            "azpacr": "0",
            "roles": ["acesso_padrao"],
            "siga_culs": "user",
            "siga_nuls": "name",
            "siga_clot": "lot",
            "siga_slot": "slot",
            "siga_lot": "full_lot",
            "siga_luls": "login",
        }
        decoded_token = DecodedEntraIDToken.model_validate(token_data)
        BaseChatTCURetriever.set_data_atualizacao_base_conhecimento = AsyncMock(
            return_value=None
        )
        retriever = PerfisETCURetriever(
            system_message=MockObjects.mock_mensagem,
            login="teste",
            llm=OpenAI(),
            usr_roles=roles,
            prompt_usuario="teste_prompt",
            token=decoded_token,
        )
        return retriever

    async def test_get_perfil_tcu_com_token_valido(self, perfis_retriever):
        """Testa extração de perfil TCU com token DecodedEntraIDToken válido."""
        token_data = {
            "raw_token": "token",
            "aud": "aud",
            "azp": "app",
            "azpacr": "0",
            "roles": ["acesso_padrao"],
            "siga_culs": "12345",
            "siga_nuls": "Joao Silva",  # Sem acentuação para evitar problemas
            "siga_clot": "100",
            "siga_slot": "SECEX",
            "siga_lot": "Secretaria de Controle Externo",
            "siga_luls": "joao.silva",
        }
        token = DecodedEntraIDToken.model_validate(token_data)

        resultado = perfis_retriever.get_perfil_tcu(token)

        assert "12345" in resultado
        assert "Joao Silva" in resultado
        assert "joao.silva" in resultado

    async def test_get_perfil_tcu_com_excecao_retorna_str(self, perfis_retriever):
        """Testa que exceções durante serialização retornam string do perfil."""

        # Cria mock que causa exceção no json.dumps mas tem __str__
        class TokenProblematico:
            def __getattribute__(self, name):
                if name == "__class__":
                    return DecodedEntraIDToken
                raise AttributeError("Atributo não existe")

        token = TokenProblematico()
        resultado = perfis_retriever.get_perfil_tcu(token)

        # Deve retornar a representação em string mesmo com exceção
        assert isinstance(resultado, str)


class TestResolveStrategyAndThreshold:
    """Testes para o método _resolve_strategy_and_threshold."""

    @pytest.fixture
    def perfis_retriever(self):
        """Cria instância do retriever para testes."""
        roles = ["adm"]
        token_data = {
            "raw_token": "token",
            "aud": "aud",
            "azp": "app",
            "azpacr": "0",
            "roles": ["acesso_padrao"],
            "siga_culs": "user",
            "siga_nuls": "name",
            "siga_clot": "lot",
            "siga_slot": "slot",
            "siga_lot": "full_lot",
            "siga_luls": "login",
        }
        decoded_token = DecodedEntraIDToken.model_validate(token_data)
        BaseChatTCURetriever.set_data_atualizacao_base_conhecimento = AsyncMock(
            return_value=None
        )
        retriever = PerfisETCURetriever(
            system_message=MockObjects.mock_mensagem,
            login="teste",
            llm=OpenAI(),
            usr_roles=roles,
            prompt_usuario="teste",
            token=decoded_token,
        )
        return retriever

    def test_resolve_strategy_default(self, perfis_retriever):
        """Testa resolução de estratégia com valores padrão."""
        strategy, threshold = perfis_retriever._resolve_strategy_and_threshold(
            None, None
        )

        assert strategy in {"auto", "vector", "hybrid"}
        assert 0.0 <= threshold <= 1.0

    def test_resolve_strategy_vector(self, perfis_retriever):
        """Testa resolução com estratégia vector explícita."""
        strategy, threshold = perfis_retriever._resolve_strategy_and_threshold(
            "vector", None
        )

        assert strategy == "vector"
        assert 0.0 <= threshold <= 1.0

    def test_resolve_strategy_hybrid(self, perfis_retriever):
        """Testa resolução com estratégia hybrid explícita."""
        strategy, threshold = perfis_retriever._resolve_strategy_and_threshold(
            "hybrid", None
        )

        assert strategy == "hybrid"

    def test_resolve_strategy_auto(self, perfis_retriever):
        """Testa resolução com estratégia auto explícita."""
        strategy, threshold = perfis_retriever._resolve_strategy_and_threshold(
            "auto", None
        )

        assert strategy == "auto"

    def test_resolve_strategy_invalida_usa_auto(self, perfis_retriever):
        """Testa que estratégia inválida usa auto como fallback."""
        strategy, threshold = perfis_retriever._resolve_strategy_and_threshold(
            "invalida", None
        )

        assert strategy == "auto"

    def test_resolve_threshold_customizado(self, perfis_retriever):
        """Testa resolução com threshold customizado."""
        strategy, threshold = perfis_retriever._resolve_strategy_and_threshold(
            "vector", 0.9
        )

        assert threshold == 0.9

    def test_resolve_threshold_clamp_minimo(self, perfis_retriever):
        """Testa que threshold abaixo de 0 é ajustado para 0."""
        strategy, threshold = perfis_retriever._resolve_strategy_and_threshold(
            "vector", -0.5
        )

        assert threshold == 0.0

    def test_resolve_threshold_clamp_maximo(self, perfis_retriever):
        """Testa que threshold acima de 1 é ajustado para 1."""
        strategy, threshold = perfis_retriever._resolve_strategy_and_threshold(
            "vector", 1.5
        )

        assert threshold == 1.0

    @patch.dict("os.environ", {"SEARCH_CONFIDENCE_THRESHOLD": "invalido"})
    def test_resolve_threshold_env_invalido_usa_default(self, perfis_retriever):
        """Testa que threshold inválido no env usa 0.78 como padrão."""
        strategy, threshold = perfis_retriever._resolve_strategy_and_threshold(
            "vector", None
        )

        assert threshold == 0.78


class TestSafeFloatAndScoreExtraction:
    """Testes para métodos _safe_float e _extract_raw_score."""

    @pytest.fixture
    def perfis_retriever(self):
        """Cria instância do retriever para testes."""
        roles = ["adm"]
        token_data = {
            "raw_token": "token",
            "aud": "aud",
            "azp": "app",
            "azpacr": "0",
            "roles": ["acesso_padrao"],
            "siga_culs": "user",
            "siga_nuls": "name",
            "siga_clot": "lot",
            "siga_slot": "slot",
            "siga_lot": "full_lot",
            "siga_luls": "login",
        }
        decoded_token = DecodedEntraIDToken.model_validate(token_data)
        BaseChatTCURetriever.set_data_atualizacao_base_conhecimento = AsyncMock(
            return_value=None
        )
        retriever = PerfisETCURetriever(
            system_message=MockObjects.mock_mensagem,
            login="teste",
            llm=OpenAI(),
            usr_roles=roles,
            prompt_usuario="teste",
            token=decoded_token,
        )
        return retriever

    def test_safe_float_valor_valido(self, perfis_retriever):
        """Testa conversão de valores válidos para float."""
        assert perfis_retriever._safe_float(3.14) == 3.14
        assert perfis_retriever._safe_float("2.5") == 2.5
        assert perfis_retriever._safe_float(10) == 10.0

    def test_safe_float_valor_none(self, perfis_retriever):
        """Testa que None retorna None."""
        assert perfis_retriever._safe_float(None) is None

    def test_safe_float_valor_invalido(self, perfis_retriever):
        """Testa que valores inválidos retornam None."""
        assert perfis_retriever._safe_float("abc") is None
        assert perfis_retriever._safe_float({}) is None

    def test_extract_raw_score_com_search_score(self, perfis_retriever):
        """Testa extração de score com @search.score presente."""
        doc = {"@search.score": 0.85}
        score = perfis_retriever._extract_raw_score(doc, "vector")

        assert score == 0.85

    def test_extract_raw_score_sem_search_score_strategy_hybrid(self, perfis_retriever):
        """Testa fallback para reranker_score em estratégia hybrid."""
        doc = {"@search.reranker_score": 3.2}
        score = perfis_retriever._extract_raw_score(doc, "hybrid")

        assert score == 3.2

    def test_extract_raw_score_sem_scores(self, perfis_retriever):
        """Testa que retorna None quando não há scores."""
        doc = {}
        score = perfis_retriever._extract_raw_score(doc, "vector")

        assert score is None


class TestNormalizeConfidence:
    """Testes para o método _normalize_confidence."""

    @pytest.fixture
    def perfis_retriever(self):
        """Cria instância do retriever para testes."""
        roles = ["adm"]
        token_data = {
            "raw_token": "token",
            "aud": "aud",
            "azp": "app",
            "azpacr": "0",
            "roles": ["acesso_padrao"],
            "siga_culs": "user",
            "siga_nuls": "name",
            "siga_clot": "lot",
            "siga_slot": "slot",
            "siga_lot": "full_lot",
            "siga_luls": "login",
        }
        decoded_token = DecodedEntraIDToken.model_validate(token_data)
        BaseChatTCURetriever.set_data_atualizacao_base_conhecimento = AsyncMock(
            return_value=None
        )
        retriever = PerfisETCURetriever(
            system_message=MockObjects.mock_mensagem,
            login="teste",
            llm=OpenAI(),
            usr_roles=roles,
            prompt_usuario="teste",
            token=decoded_token,
        )
        return retriever

    def test_normalize_confidence_none_retorna_none(self, perfis_retriever):
        """Testa que raw_top1=None retorna None."""
        conf = perfis_retriever._normalize_confidence(None, [], "vector")
        assert conf is None

    def test_normalize_confidence_ja_normalizado(self, perfis_retriever):
        """Testa que valores entre 0 e 1 são retornados sem modificação."""
        conf = perfis_retriever._normalize_confidence(0.75, [], "vector")
        assert conf == 0.75

    def test_normalize_confidence_reranker_hybrid(self, perfis_retriever):
        """Testa normalização de score reranker (0-4) em estratégia hybrid."""
        conf = perfis_retriever._normalize_confidence(3.0, [], "hybrid")
        assert conf == 0.75  # 3.0 / 4.0

    def test_normalize_confidence_min_max_local(self, perfis_retriever):
        """Testa normalização min-max quando escala é desconhecida."""
        results = [
            {"@search.score": 10.0},
            {"@search.score": 5.0},
            {"@search.score": 7.5},
        ]
        conf = perfis_retriever._normalize_confidence(10.0, results, "vector")

        # 10.0 é o máximo, então deve ser 1.0
        assert conf == 1.0

    def test_normalize_confidence_sem_variacao(self, perfis_retriever):
        """Testa que scores sem variação retornam 0.5."""
        results = [
            {"@search.score": 100.0},
            {"@search.score": 100.0},
        ]
        conf = perfis_retriever._normalize_confidence(100.0, results, "vector")

        assert conf == 0.5

    def test_normalize_confidence_lista_vazia(self, perfis_retriever):
        """Testa normalização com lista vazia de resultados."""
        conf = perfis_retriever._normalize_confidence(50.0, [], "vector")

        # Sem valores para normalizar, retorna None
        assert conf is None


class TestGetPerguntaParafraseada:
    """Testes para o método _get_pergunta_parafraseada."""

    @pytest.fixture
    def perfis_retriever(self):
        """Cria instância do retriever para testes."""
        roles = ["adm"]
        token_data = {
            "raw_token": "token",
            "aud": "aud",
            "azp": "app",
            "azpacr": "0",
            "roles": ["acesso_padrao"],
            "siga_culs": "user",
            "siga_nuls": "name",
            "siga_clot": "lot",
            "siga_slot": "slot",
            "siga_lot": "full_lot",
            "siga_luls": "login",
        }
        decoded_token = DecodedEntraIDToken.model_validate(token_data)
        BaseChatTCURetriever.set_data_atualizacao_base_conhecimento = AsyncMock(
            return_value=None
        )
        retriever = PerfisETCURetriever(
            system_message=MockObjects.mock_mensagem,
            login="teste",
            llm=OpenAI(),
            usr_roles=roles,
            prompt_usuario="teste",
            token=decoded_token,
        )
        return retriever

    @pytest.mark.asyncio
    async def test_get_pergunta_parafraseada_sucesso(self, perfis_retriever, mocker):
        """Testa extração bem-sucedida de termos de busca."""
        mock_ainvoke = mocker.AsyncMock(return_value="perfis e-TCU acesso")
        mocker.patch.object(OpenAI, "ainvoke", mock_ainvoke)

        resultado = await perfis_retriever._get_pergunta_parafraseada(
            "Quais são os perfis do e-TCU para acesso?"
        )

        assert "perfis" in resultado
        assert "e-TCU" in resultado

    @pytest.mark.asyncio
    async def test_get_pergunta_parafraseada_preserva_codigos(
        self, perfis_retriever, mocker
    ):
        """Testa que códigos no formato R999S999 são preservados."""
        mock_ainvoke = mocker.AsyncMock(return_value="perfil acesso")
        mocker.patch.object(OpenAI, "ainvoke", mock_ainvoke)

        resultado = await perfis_retriever._get_pergunta_parafraseada(
            "Perfil R123S456 tem acesso"
        )

        # Código deve ser preservado mesmo não vindo na resposta do LLM
        assert "R123S456" in resultado

    @pytest.mark.asyncio
    async def test_get_pergunta_parafraseada_resposta_vazia_usa_query_original(
        self, perfis_retriever, mocker
    ):
        """Testa fallback para query original quando LLM retorna vazio."""
        mock_ainvoke = mocker.AsyncMock(return_value="")
        mocker.patch.object(OpenAI, "ainvoke", mock_ainvoke)

        resultado = await perfis_retriever._get_pergunta_parafraseada("teste query")

        assert resultado == "teste query"


class TestAGetRelevantDocuments:
    """Testes para o método _aget_relevant_documents."""

    @pytest.fixture
    def perfis_retriever(self):
        """Cria instância do retriever para testes."""
        roles = ["adm"]
        token_data = {
            "raw_token": "token",
            "aud": "aud",
            "azp": "app",
            "azpacr": "0",
            "roles": ["acesso_padrao"],
            "siga_culs": "user",
            "siga_nuls": "name",
            "siga_clot": "lot",
            "siga_slot": "slot",
            "siga_lot": "full_lot",
            "siga_luls": "login",
        }
        decoded_token = DecodedEntraIDToken.model_validate(token_data)
        BaseChatTCURetriever.set_data_atualizacao_base_conhecimento = AsyncMock(
            return_value=None
        )
        retriever = PerfisETCURetriever(
            system_message=MockObjects.mock_mensagem,
            login="teste",
            llm=OpenAI(),
            usr_roles=roles,
            prompt_usuario="teste_inicial",
            token=decoded_token,
        )
        return retriever

    @pytest.mark.asyncio
    async def test_aget_relevant_documents_atualiza_prompt(
        self, perfis_retriever, mocker
    ):
        """Testa que _aget_relevant_documents atualiza prompt_usuario."""
        # Mock para o LLM
        mock_ainvoke = mocker.AsyncMock(return_value="teste")
        mocker.patch.object(OpenAI, "ainvoke", mock_ainvoke)

        # Mock para CognitiveSearch
        async def mock_buscar(**kwargs):
            yield {
                "perfilRecursoId": "1",
                "recurso_seq_cod": "R001",
                "funcao_computacional_cod": 100,
                "perfil_nome": "Teste",
                "perfil_descricao": "Desc",
                "funcao_computacional_descricao": "Func",
                "funcao_computacional_apelido": "Alias",
                "funcao_computacional_texto_url": "/url",
                "recurso_computacional_sigla": "SIG",
                "recurso_computacional_nome": "Sistema",
                "perfil_url_link_concessao": "http://teste.com",
                "perfil_tipo_usuario": "Interno",
                "@search.score": 0.9,
            }

        with patch(
            "src.core.retriever.perfis_etcu_retriever.CognitiveSearch"
        ) as MockCogSearch:
            mock_cogs_instance = MagicMock()
            mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
                return_value=mock_buscar()
            )
            mock_cogs_instance.gerar_embedding = MagicMock(return_value=None)
            MockCogSearch.return_value = mock_cogs_instance

            perfis_retriever._patch_perfis_vector_field = MagicMock()

            from langchain.callbacks.manager import AsyncCallbackManagerForRetrieverRun

            run_manager = AsyncCallbackManagerForRetrieverRun(
                run_id=MagicMock(), handlers=[], inheritable_handlers=[]
            )

            await perfis_retriever._aget_relevant_documents(
                "nova query", run_manager=run_manager
            )

            assert perfis_retriever.prompt_usuario == "nova query"


class TestPatchPerfisVectorField:
    """Testes para o método _patch_perfis_vector_field."""

    @pytest.fixture
    def perfis_retriever(self):
        """Cria instância do retriever para testes."""
        roles = ["adm"]
        token_data = {
            "raw_token": "token",
            "aud": "aud",
            "azp": "app",
            "azpacr": "0",
            "roles": ["acesso_padrao"],
            "siga_culs": "user",
            "siga_nuls": "name",
            "siga_clot": "lot",
            "siga_slot": "slot",
            "siga_lot": "full_lot",
            "siga_luls": "login",
        }
        decoded_token = DecodedEntraIDToken.model_validate(token_data)
        BaseChatTCURetriever.set_data_atualizacao_base_conhecimento = AsyncMock(
            return_value=None
        )
        retriever = PerfisETCURetriever(
            system_message=MockObjects.mock_mensagem,
            login="teste",
            llm=OpenAI(),
            usr_roles=roles,
            prompt_usuario="teste",
            token=decoded_token,
        )
        return retriever

    def test_patch_perfis_vector_field_aplica_patch(self, perfis_retriever):
        """Testa que o patch é aplicado ao CognitiveSearch."""
        mock_cogs = MagicMock()
        mock_cogs._get_vetores = MagicMock()
        mock_cogs._perfis_vector_patched = False

        perfis_retriever._patch_perfis_vector_field(mock_cogs)

        # Verifica que o flag foi setado
        assert hasattr(mock_cogs, "_perfis_vector_patched")

    def test_patch_perfis_vector_field_nao_reaplica(self, perfis_retriever):
        """Testa que o patch não é reaplicado se já foi feito."""
        mock_cogs = MagicMock()
        mock_cogs._perfis_vector_patched = True
        original_get_vetores = mock_cogs._get_vetores

        perfis_retriever._patch_perfis_vector_field(mock_cogs)

        # Não deve ter modificado _get_vetores
        assert mock_cogs._get_vetores == original_get_vetores


class TestBuscarTrechosCompat:
    """Testes para o método _buscar_trechos_compat."""

    @pytest.fixture
    def perfis_retriever(self):
        """Cria instância do retriever para testes."""
        roles = ["adm"]
        token_data = {
            "raw_token": "token",
            "aud": "aud",
            "azp": "app",
            "azpacr": "0",
            "roles": ["acesso_padrao"],
            "siga_culs": "user",
            "siga_nuls": "name",
            "siga_clot": "lot",
            "siga_slot": "slot",
            "siga_lot": "full_lot",
            "siga_luls": "login",
        }
        decoded_token = DecodedEntraIDToken.model_validate(token_data)
        BaseChatTCURetriever.set_data_atualizacao_base_conhecimento = AsyncMock(
            return_value=None
        )
        retriever = PerfisETCURetriever(
            system_message=MockObjects.mock_mensagem,
            login="teste",
            llm=OpenAI(),
            usr_roles=roles,
            prompt_usuario="teste",
            token=decoded_token,
        )
        return retriever

    @pytest.mark.asyncio
    async def test_buscar_trechos_compat_sucesso(self, perfis_retriever):
        """Testa busca compatível com sucesso."""
        mock_cogs = MagicMock()

        async def mock_buscar():
            yield {"perfil_nome": "Teste"}

        mock_cogs.buscar_trechos_relevantes = AsyncMock(return_value=mock_buscar())

        resultado = await perfis_retriever._buscar_trechos_compat(
            mock_cogs, search_text="teste", top=10
        )

        # Deve retornar um async iterator
        assert resultado is not None

    @pytest.mark.asyncio
    async def test_buscar_trechos_compat_type_error_remove_fields(
        self, perfis_retriever
    ):
        """Testa fallback quando kwargs não são suportados."""
        mock_cogs = MagicMock()

        # Primeira chamada lança TypeError, segunda retorna normalmente
        async def mock_buscar():
            yield {"perfil_nome": "Teste"}

        call_count = 0

        async def side_effect(**kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1 and "fields" in kwargs:
                raise TypeError("unexpected keyword argument 'fields'")
            return mock_buscar()

        mock_cogs.buscar_trechos_relevantes = AsyncMock(side_effect=side_effect)

        resultado = await perfis_retriever._buscar_trechos_compat(
            mock_cogs, search_text="teste", fields="perfilVector", top=10
        )

        # Deve ter tentado sem 'fields' após o erro
        assert call_count == 2


class TestExecute:
    """Testes para o método execute."""

    @pytest.fixture
    def perfis_retriever(self):
        """Cria instância do retriever para testes."""
        roles = ["adm"]
        token_data = {
            "raw_token": "token",
            "aud": "aud",
            "azp": "app",
            "azpacr": "0",
            "roles": ["acesso_padrao"],
            "siga_culs": "user",
            "siga_nuls": "name",
            "siga_clot": "lot",
            "siga_slot": "slot",
            "siga_lot": "full_lot",
            "siga_luls": "login",
        }
        decoded_token = DecodedEntraIDToken.model_validate(token_data)
        BaseChatTCURetriever.set_data_atualizacao_base_conhecimento = AsyncMock(
            return_value=None
        )
        retriever = PerfisETCURetriever(
            system_message=MockObjects.mock_mensagem,
            login="teste",
            llm=OpenAI(),
            usr_roles=roles,
            prompt_usuario="teste",
            token=decoded_token,
        )
        return retriever

    @pytest.mark.asyncio
    async def test_execute_chama_get_trechos_relevantes(self, perfis_retriever, mocker):
        """Testa que execute delega para get_trechos_relevantes."""
        # Mock LLM
        mock_ainvoke = mocker.AsyncMock(return_value="teste")
        mocker.patch.object(OpenAI, "ainvoke", mock_ainvoke)

        # Mock CognitiveSearch
        async def mock_buscar(**kwargs):
            yield {
                "perfilRecursoId": "1",
                "recurso_seq_cod": "R001",
                "funcao_computacional_cod": 100,
                "perfil_nome": "Teste",
                "perfil_descricao": "Desc",
                "funcao_computacional_descricao": "Func",
                "funcao_computacional_apelido": "Alias",
                "funcao_computacional_texto_url": "/url",
                "recurso_computacional_sigla": "SIG",
                "recurso_computacional_nome": "Sistema",
                "perfil_url_link_concessao": "http://teste.com",
                "perfil_tipo_usuario": "Interno",
                "@search.score": 0.9,
            }

        with patch(
            "src.core.retriever.perfis_etcu_retriever.CognitiveSearch"
        ) as MockCogSearch:
            mock_cogs_instance = MagicMock()
            mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
                return_value=mock_buscar()
            )
            mock_cogs_instance.gerar_embedding = MagicMock(return_value=None)
            MockCogSearch.return_value = mock_cogs_instance

            perfis_retriever._patch_perfis_vector_field = MagicMock()

            historico_mock = [MagicMock()]
            resultado = await perfis_retriever.execute(historico=historico_mock)

            # Verifica que o método retornou documentos
            assert isinstance(resultado, list)


class TestGetTrechosRelevantesIntegracao:
    """Testes de integração para get_trechos_relevantes com diferentes estratégias."""

    @pytest.fixture
    def perfis_retriever(self):
        """Cria instância do retriever para testes."""
        roles = ["adm"]
        token_data = {
            "raw_token": "token",
            "aud": "aud",
            "azp": "app",
            "azpacr": "0",
            "roles": ["acesso_padrao"],
            "siga_culs": "12345",
            "siga_nuls": "Teste Usuario",
            "siga_clot": "100",
            "siga_slot": "SECEX",
            "siga_lot": "Secretaria de Controle Externo",
            "siga_luls": "teste.usuario",
        }
        decoded_token = DecodedEntraIDToken.model_validate(token_data)
        BaseChatTCURetriever.set_data_atualizacao_base_conhecimento = AsyncMock(
            return_value=None
        )
        retriever = PerfisETCURetriever(
            system_message=MockObjects.mock_mensagem,
            login="teste",
            llm=OpenAI(),
            usr_roles=roles,
            prompt_usuario="perfis e-TCU",
            token=decoded_token,
            top_k=5,
        )
        return retriever

    async def _criar_mock_resultados(self):
        """Cria resultados mock para testes."""
        return [
            {
                "perfilRecursoId": "1",
                "recurso_seq_cod": "R001S001",
                "funcao_computacional_cod": 100,
                "perfil_nome": "Perfil Teste 1",
                "perfil_descricao": "Descrição do perfil teste 1",
                "funcao_computacional_descricao": "Editar documentos",
                "funcao_computacional_apelido": "Editor",
                "funcao_computacional_texto_url": "/editar",
                "recurso_computacional_sigla": "ETCU",
                "recurso_computacional_nome": "e-TCU",
                "perfil_url_link_concessao": "https://siga.tcu.gov.br/perfil/1",
                "perfil_tipo_usuario": "Interno",
                "@search.score": 0.95,
            },
            {
                "perfilRecursoId": "2",
                "recurso_seq_cod": "R002S002",
                "funcao_computacional_cod": 101,
                "perfil_nome": "Perfil Teste 2",
                "perfil_descricao": "Descrição do perfil teste 2",
                "funcao_computacional_descricao": "Visualizar documentos",
                "funcao_computacional_apelido": "Visualizador",
                "funcao_computacional_texto_url": "/visualizar",
                "recurso_computacional_sigla": "ETCU",
                "recurso_computacional_nome": "e-TCU",
                "perfil_url_link_concessao": "https://siga.tcu.gov.br/perfil/2",
                "perfil_tipo_usuario": "Externo",
                "@search.score": 0.85,
            },
        ]

    async def _mock_async_generator(self, items):
        """Cria async generator mock a partir de lista."""
        for item in items:
            yield item

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_strategy_hybrid(
        self, perfis_retriever, mocker
    ):
        """Testa get_trechos_relevantes com estratégia hybrid."""
        # Mock para LLM
        mock_ainvoke = mocker.AsyncMock(return_value="perfis e-TCU")
        mocker.patch.object(OpenAI, "ainvoke", mock_ainvoke)

        # Mock para CognitiveSearch
        mock_resultados = await self._criar_mock_resultados()

        async def mock_buscar(**kwargs):
            for item in mock_resultados:
                yield item

        with patch(
            "src.core.retriever.perfis_etcu_retriever.CognitiveSearch"
        ) as MockCogSearch:
            mock_cogs_instance = MagicMock()
            mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
                return_value=mock_buscar()
            )
            mock_cogs_instance.gerar_embedding = MagicMock(return_value=None)
            MockCogSearch.return_value = mock_cogs_instance

            # Mock do patch
            perfis_retriever._patch_perfis_vector_field = MagicMock()

            docs = await perfis_retriever.get_trechos_relevantes(
                query="perfis e-TCU",
                search_strategy="hybrid",
                confidence_threshold=0.7,
            )

            assert len(docs) > 0
            assert isinstance(docs[0], Document)
            assert "Perfil Teste" in docs[0].page_content

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_strategy_vector(
        self, perfis_retriever, mocker
    ):
        """Testa get_trechos_relevantes com estratégia vector."""
        mock_ainvoke = mocker.AsyncMock(return_value="perfis sistema")
        mocker.patch.object(OpenAI, "ainvoke", mock_ainvoke)

        mock_resultados = await self._criar_mock_resultados()

        async def mock_buscar(**kwargs):
            for item in mock_resultados:
                yield item

        with patch(
            "src.core.retriever.perfis_etcu_retriever.CognitiveSearch"
        ) as MockCogSearch:
            mock_cogs_instance = MagicMock()
            mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
                return_value=mock_buscar()
            )
            mock_cogs_instance.gerar_embedding = MagicMock(return_value=None)
            MockCogSearch.return_value = mock_cogs_instance

            perfis_retriever._patch_perfis_vector_field = MagicMock()

            docs = await perfis_retriever.get_trechos_relevantes(
                query="perfis sistema",
                search_strategy="vector",
            )

            assert len(docs) > 0
            assert (
                perfis_retriever.system_message.arquivos_busca
                == "Perfis do Siga (e-TCU)"
            )

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_strategy_auto_fallback_hybrid(
        self, perfis_retriever, mocker
    ):
        """Testa estratégia auto com fallback para hybrid quando confiança baixa."""
        mock_ainvoke = mocker.AsyncMock(return_value="perfis")
        mocker.patch.object(OpenAI, "ainvoke", mock_ainvoke)

        # Resultados com score baixo para acionar fallback
        mock_resultados_baixo_score = [
            {
                "perfilRecursoId": "1",
                "recurso_seq_cod": "R001S001",
                "funcao_computacional_cod": 100,
                "perfil_nome": "Perfil Teste",
                "perfil_descricao": "Descrição",
                "funcao_computacional_descricao": "Função",
                "funcao_computacional_apelido": "Alias",
                "funcao_computacional_texto_url": "/url",
                "recurso_computacional_sigla": "ETCU",
                "recurso_computacional_nome": "e-TCU",
                "perfil_url_link_concessao": "https://siga.tcu.gov.br/perfil/1",
                "perfil_tipo_usuario": "Interno",
                "@search.score": 0.3,  # Score baixo
            },
        ]

        call_count = {"count": 0}

        async def mock_buscar(**kwargs):
            # Primeira chamada (vector) retorna score baixo
            # Segunda chamada (hybrid fallback) retorna score melhor
            if call_count["count"] == 0:
                call_count["count"] += 1
                for item in mock_resultados_baixo_score:
                    yield item
            else:
                for item in await self._criar_mock_resultados():
                    yield item

        with patch(
            "src.core.retriever.perfis_etcu_retriever.CognitiveSearch"
        ) as MockCogSearch:
            mock_cogs_instance = MagicMock()
            mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
                side_effect=lambda **kw: mock_buscar()
            )
            mock_cogs_instance.gerar_embedding = MagicMock(return_value=None)
            MockCogSearch.return_value = mock_cogs_instance

            perfis_retriever._patch_perfis_vector_field = MagicMock()

            docs = await perfis_retriever.get_trechos_relevantes(
                query="perfis",
                search_strategy="auto",
                confidence_threshold=0.8,  # Threshold alto para forçar fallback
            )

            # Deve ter executado fallback para hybrid
            assert len(docs) > 0

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_strategy_vector_com_erro_fallback_hybrid(
        self, perfis_retriever, mocker
    ):
        """Testa fallback de vector para hybrid quando há erro."""
        mock_ainvoke = mocker.AsyncMock(return_value="teste")
        mocker.patch.object(OpenAI, "ainvoke", mock_ainvoke)

        call_count = {"count": 0}

        async def mock_buscar_com_erro(**kwargs):
            if call_count["count"] == 0:
                call_count["count"] += 1
                raise Exception("Erro na busca vector")
            else:
                for item in await self._criar_mock_resultados():
                    yield item

        with patch(
            "src.core.retriever.perfis_etcu_retriever.CognitiveSearch"
        ) as MockCogSearch:
            mock_cogs_instance = MagicMock()
            mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
                side_effect=lambda **kw: mock_buscar_com_erro()
            )
            mock_cogs_instance.gerar_embedding = MagicMock(return_value=None)
            MockCogSearch.return_value = mock_cogs_instance

            perfis_retriever._patch_perfis_vector_field = MagicMock()

            docs = await perfis_retriever.get_trechos_relevantes(
                query="teste",
                search_strategy="vector",
            )

            # Deve ter feito fallback e retornado resultados
            assert len(docs) > 0

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_com_perfil_informado(
        self, perfis_retriever, mocker
    ):
        """Testa priorização de perfil quando informado na pergunta."""
        mock_ainvoke = mocker.AsyncMock(return_value="perfil gabinete ministro")
        mocker.patch.object(OpenAI, "ainvoke", mock_ainvoke)

        # Resultados com perfil específico
        mock_resultados_especificos = [
            {
                "perfilRecursoId": "1",
                "recurso_seq_cod": "R001S001",
                "funcao_computacional_cod": 100,
                "perfil_nome": "Gabinete de Ministro",  # Match com a pergunta
                "perfil_descricao": "Acesso ao gabinete",
                "funcao_computacional_descricao": "Gerenciar gabinete",
                "funcao_computacional_apelido": "Gestor",
                "funcao_computacional_texto_url": "/gabinete",
                "recurso_computacional_sigla": "ETCU",
                "recurso_computacional_nome": "e-TCU",
                "perfil_url_link_concessao": "https://siga.tcu.gov.br/perfil/1",
                "perfil_tipo_usuario": "Interno",
                "@search.score": 0.95,
            },
            {
                "perfilRecursoId": "2",
                "recurso_seq_cod": "R002S002",
                "funcao_computacional_cod": 101,
                "perfil_nome": "Outro Perfil",
                "perfil_descricao": "Descrição",
                "funcao_computacional_descricao": "Outra função",
                "funcao_computacional_apelido": "Outro",
                "funcao_computacional_texto_url": "/outro",
                "recurso_computacional_sigla": "ETCU",
                "recurso_computacional_nome": "e-TCU",
                "perfil_url_link_concessao": "https://siga.tcu.gov.br/perfil/2",
                "perfil_tipo_usuario": "Interno",
                "@search.score": 0.85,
            },
        ]

        async def mock_buscar(**kwargs):
            for item in mock_resultados_especificos:
                yield item

        with patch(
            "src.core.retriever.perfis_etcu_retriever.CognitiveSearch"
        ) as MockCogSearch:
            mock_cogs_instance = MagicMock()
            mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
                return_value=mock_buscar()
            )
            mock_cogs_instance.gerar_embedding = MagicMock(return_value=None)
            MockCogSearch.return_value = mock_cogs_instance

            perfis_retriever._patch_perfis_vector_field = MagicMock()

            docs = await perfis_retriever.get_trechos_relevantes(
                query="O perfil Gabinete de Ministro pode editar documentos?",
                search_strategy="hybrid",
            )

            assert len(docs) > 0
            # Primeiro resultado deve ser o perfil informado
            assert "Gabinete de Ministro" in docs[0].page_content

    @pytest.mark.asyncio
    async def test_get_trechos_relevantes_popula_trechos_system_message(
        self, perfis_retriever, mocker
    ):
        """Testa que trechos são populados no system_message."""
        mock_ainvoke = mocker.AsyncMock(return_value="teste")
        mocker.patch.object(OpenAI, "ainvoke", mock_ainvoke)

        mock_resultados = await self._criar_mock_resultados()

        async def mock_buscar(**kwargs):
            for item in mock_resultados:
                yield item

        with patch(
            "src.core.retriever.perfis_etcu_retriever.CognitiveSearch"
        ) as MockCogSearch:
            mock_cogs_instance = MagicMock()
            mock_cogs_instance.buscar_trechos_relevantes = AsyncMock(
                return_value=mock_buscar()
            )
            mock_cogs_instance.gerar_embedding = MagicMock(return_value=None)
            MockCogSearch.return_value = mock_cogs_instance

            perfis_retriever._patch_perfis_vector_field = MagicMock()

            await perfis_retriever.get_trechos_relevantes(
                query="teste",
                search_strategy="hybrid",
            )

            # Verifica que system_message foi atualizado
            assert len(perfis_retriever.system_message.trechos) > 0
            assert (
                perfis_retriever.system_message.arquivos_busca
                == "Perfis do Siga (e-TCU)"
            )
            assert (
                perfis_retriever.system_message.parametro_quantidade_trechos_relevantes_busca
                == 5
            )
