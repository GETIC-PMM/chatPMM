"""
Testes abrangentes para o módulo clima_actions.

Este módulo contém testes unitários para a classe ClimaActions,
cobrindo todos os métodos principais com mocks apropriados.
"""

import io
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.agents.clima.clima_actions import ClimaActions
from src.core.agents.clima.clima_state import ClimaState
from src.domain.agent_core import AgentCore
from src.exceptions.clima_exception import ClimaException


class TestClimaActions:
    """Testes para as ações base do agente Clima."""

    def test_heranca_de_agent_core(self):
        """Testa que ClimaActions herda de AgentCore."""
        assert issubclass(ClimaActions, AgentCore)

    def test_classe_possui_metodos_principais(self):
        """Testa que a classe possui todos os métodos principais."""
        metodos = [
            "_mount_base_prompt",
            "initialize_risk_assessment_state",
            "_get_csv_data_filtered_by_region",
            "_load_component_file",
            "_processar_eixo",
            "load_jsons_and_create_processing_lists",
            "process_evidence_entry",
            "montar_evidencias_no_prompt",
            "_filter_main_csv_in_memory",
            "_update_agent_state",
            "finalize_risk_assessment",
        ]
        for metodo in metodos:
            assert hasattr(ClimaActions, metodo)

    def test_constantes_projeto(self):
        """Testa que as constantes do projeto estão definidas corretamente."""
        from src.core.agents.clima import clima_actions

        assert clima_actions.PROJECT_ID == "gcp-tcu-chattcu-sandbox"
        assert clima_actions.LOCATION == "us-central1"


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def mock_state():
    """Cria um estado mock completo para testes."""
    state = ClimaState(
        id_agente="CLIMATE_SCANNER",
        usuario="test_user",
        current_region="brasil",
        main_csv_file=[
            {
                "regiao": "Brasil",
                "componente": "F1",
                "item": "A",
                "setor": "Energia",
                "subsetor": "Solar",
                "processar": "true",
                "finish_assessment": "true",
                "cod_evidencia": "123",
                "evidence": "Evidência teste",
                "evidence_document": "doc1.pdf",
                "evidence_hyperlink": None,
                "score": "5",
                "sai_comment": "Comentário",
                "assessment_justification": "Justificativa",
                "description_comment": "-",
            }
        ],
        base_prompt="Base prompt [COMPONENT NAME] [AXIS NAME]",
        components_data={
            "componentes": {
                "F1": {
                    "axis_name": "Finance",
                    "axis_description": "Financial axis",
                    "component_name": "F1 Component",
                    "component_description": "Component desc",
                    "items": [
                        {
                            "item_code": "F1A",
                            "item_name": "Item F1A",
                            "item_description": "Item description",
                        }
                    ],
                }
            }
        },
        axis_to_process=["F"],
        componente_to_process=["F1"],
        item_to_process=["F1A"],
        current_item="F1A",
        current_prompt="",
        risk_assessment_data={},
        item_processed=[],
        component_processed=[],
        axis_processed=[],
        unprocessed_evidences_by_code=[],
        unprocessed_evidences_by_link=[],
    )
    return state


@pytest.fixture
def mock_chatinput():
    """Cria um ChatGptInput mock."""
    chatinput = MagicMock()
    chatinput.prompt_usuario = "Brasil"
    chatinput.arquivos_selecionados = ["test_data.csv"]
    chatinput.parametro_modelo_llm = MagicMock()
    chatinput.correlacao_chamada_id = "test-correlation-id"
    return chatinput


@pytest.fixture
def mock_agent():
    """Cria um Agent mock."""
    agent = MagicMock()
    agent.id = "CLIMATE_SCANNER"
    agent.nome = "Climate Scanner"
    return agent


@pytest.fixture
def mock_sse_handler():
    """Cria um EventSseStreamHandler mock."""
    handler = MagicMock()
    handler.send_start_step = AsyncMock()
    handler.send_end_step = AsyncMock()
    handler.send_business_error = AsyncMock()
    return handler


@pytest.fixture
def mock_token(decoded_token):
    """Usa o decoded_token do conftest."""
    return decoded_token


# ============================================================================
# Testes de _mount_base_prompt
# ============================================================================


class TestMountBasePrompt:
    """Testes para o método _mount_base_prompt."""

    @pytest.mark.asyncio
    async def test_mount_base_prompt_sucesso(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa montagem do base prompt com sucesso."""
        mock_agente_dict = {
            "prompts": [
                {"base_prompt": "Prompt base teste"},
                {"componentes": {"F1": {"items": [{"item_code": "F1A"}]}}},
            ]
        }

        with (
            patch("src.core.agents.clima.clima_actions.store_service") as mock_store,
            patch(
                "src.core.agents.clima.clima_actions.AgenteMongo"
            ) as mock_agente_mongo,
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            mock_store.obter_agente_por_id = AsyncMock()
            mock_agente_mongo.obter_agente_por_id = AsyncMock(
                return_value=mock_agente_dict
            )

            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            resultado = await instance._mount_base_prompt(mock_state)

            assert "base_prompt" in resultado
            assert "components_data" in resultado
            assert resultado["base_prompt"] == "Prompt base teste"

    @pytest.mark.asyncio
    async def test_mount_base_prompt_agente_nao_encontrado(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa erro quando agente não é encontrado."""
        with (
            patch("src.core.agents.clima.clima_actions.store_service") as mock_store,
            patch(
                "src.core.agents.clima.clima_actions.AgenteMongo"
            ) as mock_agente_mongo,
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            mock_store.obter_agente_por_id = AsyncMock()
            mock_agente_mongo.obter_agente_por_id = AsyncMock(return_value=None)

            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            with pytest.raises(ClimaException, match="Agente não encontrado"):
                await instance._mount_base_prompt(mock_state)

    @pytest.mark.asyncio
    async def test_mount_base_prompt_sem_campo_prompts(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa erro quando campo 'prompts' está ausente."""
        mock_agente_dict = {"nome": "Teste", "prompts": [None, {}]}

        with (
            patch("src.core.agents.clima.clima_actions.store_service") as mock_store,
            patch(
                "src.core.agents.clima.clima_actions.AgenteMongo"
            ) as mock_agente_mongo,
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            mock_store.obter_agente_por_id = AsyncMock()
            mock_agente_mongo.obter_agente_por_id = AsyncMock(
                return_value=mock_agente_dict
            )

            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            with pytest.raises(ClimaException, match="'prompts' não encontrado"):
                await instance._mount_base_prompt(mock_state)


# ============================================================================
# Testes de initialize_risk_assessment_state
# ============================================================================


class TestInitializeRiskAssessment:
    """Testes para o método initialize_risk_assessment_state."""

    @pytest.mark.asyncio
    async def test_initialize_com_dados_existentes(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa inicialização com dados já existentes no state."""
        mock_state.risk_assessment_data = {"existing": "data"}

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            resultado = await instance.initialize_risk_assessment_state(mock_state)

            assert resultado["risk_assessment_data"] == {"existing": "data"}
            assert resultado["error"] is None

    @pytest.mark.asyncio
    async def test_initialize_carrega_do_blob(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa carregamento do blob quando state está vazio."""
        mock_state.risk_assessment_data = None
        mock_data = {"risk": "assessment"}

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob") as mock_blob_class,
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            mock_blob_instance = MagicMock()
            mock_blob_instance.lista_blobs_com_prefixo = AsyncMock(
                return_value=["test_data-brasil-consolidated_risk_assessment-v01.json"]
            )
            mock_blob_instance.download_blob = AsyncMock(
                return_value=json.dumps(mock_data).encode("utf-8")
            )
            mock_blob_class.return_value = mock_blob_instance

            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            resultado = await instance.initialize_risk_assessment_state(mock_state)

            assert resultado["risk_assessment_data"] == mock_data

    @pytest.mark.asyncio
    async def test_initialize_sem_arquivo_blob(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa inicialização quando não há arquivo no blob."""
        mock_state.risk_assessment_data = None

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob") as mock_blob_class,
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            mock_blob_instance = MagicMock()
            mock_blob_instance.lista_blobs_com_prefixo = AsyncMock(return_value=[])
            mock_blob_class.return_value = mock_blob_instance

            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            resultado = await instance.initialize_risk_assessment_state(mock_state)

            assert resultado["risk_assessment_data"] == {}


# ============================================================================
# Testes de _get_csv_data_filtered_by_region
# ============================================================================


class TestGetCsvDataFiltered:
    """Testes para o método _get_csv_data_filtered_by_region."""

    @pytest.mark.asyncio
    async def test_get_csv_sucesso(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa obtenção de dados do CSV com sucesso."""
        csv_content = """regiao,componente,item,processar,finish_assessment
Brasil,F1,A,true,true
Brasil,F1,B,true,true
Argentina,G2,A,true,true"""

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob") as mock_blob_class,
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            mock_blob_instance = MagicMock()
            mock_blob_instance.download_blob = AsyncMock(
                return_value=csv_content.encode("utf-8")
            )
            mock_blob_class.return_value = mock_blob_instance

            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            resultado = await instance._get_csv_data_filtered_by_region(mock_state)

            assert "main_csv_file" in resultado
            assert len(resultado["main_csv_file"]) == 2
            assert resultado["current_region"] == "brasil"

    @pytest.mark.asyncio
    async def test_get_csv_regiao_nao_encontrada(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa erro quando região não existe no CSV."""
        csv_content = """regiao,componente,item,processar,finish_assessment
Argentina,F1,A,true,true
Chile,G2,B,true,true"""

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob") as mock_blob_class,
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            mock_blob_instance = MagicMock()
            mock_blob_instance.download_blob = AsyncMock(
                return_value=csv_content.encode("utf-8")
            )
            mock_blob_class.return_value = mock_blob_instance

            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            resultado = await instance._get_csv_data_filtered_by_region(mock_state)

            assert resultado["error"] is not None
            assert "não foi encontrado" in resultado["error"]


# ============================================================================
# Testes de _load_component_file
# ============================================================================


class TestLoadComponentFile:
    """Testes para o método _load_component_file."""

    @pytest.mark.asyncio
    async def test_load_component_sucesso(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa carregamento de componente com sucesso."""
        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            resultado = await instance._load_component_file("F1", mock_state)

            assert resultado is not None
            assert "items" in resultado
            assert resultado["component_name"] == "F1 Component"

    @pytest.mark.asyncio
    async def test_load_component_nao_encontrado(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa erro quando componente não existe."""
        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            with pytest.raises(ValueError, match="não encontrado no estado"):
                await instance._load_component_file("Z9", mock_state)

    @pytest.mark.asyncio
    async def test_load_component_nome_vazio(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa erro quando nome do componente está vazio."""
        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            with pytest.raises(ValueError, match="Nome do componente não fornecido"):
                await instance._load_component_file("", mock_state)


# ============================================================================
# Testes de _processar_eixo
# ============================================================================


class TestProcessarEixo:
    """Testes para o método _processar_eixo."""

    @pytest.mark.asyncio
    async def test_processar_eixo_sucesso(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa processamento de eixo com sucesso."""
        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            resultado = await instance._processar_eixo(mock_state)

            assert "current_prompt" in resultado
            assert "current_item" in resultado
            assert resultado["current_item"] == "F1A"

    @pytest.mark.asyncio
    async def test_processar_eixo_sem_itens(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa quando não há itens para processar."""
        mock_state.item_to_process = []
        mock_state.componente_to_process = []

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            resultado = await instance._processar_eixo(mock_state)

            assert resultado["next_action"] == "Finalizar_Arquivo"

    @pytest.mark.asyncio
    async def test_processar_eixo_item_code_invalido(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa erro com item code inválido."""
        mock_state.item_to_process = ["A"]

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            with pytest.raises(ValueError, match="Código do item inválido"):
                await instance._processar_eixo(mock_state)


# ============================================================================
# Testes de load_jsons_and_create_processing_lists
# ============================================================================


class TestLoadJsonsAndCreateLists:
    """Testes para o método load_jsons_and_create_processing_lists."""

    @pytest.mark.asyncio
    async def test_load_jsons_sucesso(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa carregamento e criação de listas com sucesso."""
        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
            patch(
                "src.core.agents.clima.clima_actions.filtar_lista_pelo_eixo"
            ) as mock_filtrar,
            patch(
                "src.core.agents.clima.clima_actions.processar_compomentes_do_estado"
            ) as mock_processar,
            patch("src.core.agents.clima.clima_actions.Bcolors"),
        ):
            mock_filtrar.return_value = (["F1"], ["F1A"])
            mock_processar.return_value = (["F1"], ["F1A"])

            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            resultado = await instance.load_jsons_and_create_processing_lists(
                mock_state
            )

            assert "axis_to_process" in resultado
            assert "componente_to_process" in resultado
            assert "item_to_process" in resultado

    @pytest.mark.asyncio
    async def test_load_jsons_components_data_invalido(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa erro quando components_data é inválido."""
        mock_state.components_data = None

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            with pytest.raises(ClimaException, match="components_data não encontrado"):
                await instance.load_jsons_and_create_processing_lists(mock_state)


# ============================================================================
# Testes de _filter_main_csv_in_memory
# ============================================================================


class TestFilterMainCsvInMemory:
    """Testes para o método _filter_main_csv_in_memory."""

    @pytest.mark.asyncio
    async def test_filter_csv_remove_processados(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa remoção de itens processados."""
        mock_state.main_csv_file = [
            {"componente": "F1", "item": "A"},
            {"componente": "F1", "item": "B"},
            {"componente": "G2", "item": "A"},
        ]
        mock_state.item_processed = ["F1A", "G2A"]

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            resultado = await instance._filter_main_csv_in_memory(mock_state)

            assert len(resultado["main_csv_file"]) == 1
            assert resultado["main_csv_file"][0]["item"] == "B"

    @pytest.mark.asyncio
    async def test_filter_csv_vazio(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa quando main_csv_file está vazio."""
        mock_state.main_csv_file = None

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            resultado = await instance._filter_main_csv_in_memory(mock_state)

            assert resultado is None


# ============================================================================
# Testes de _update_agent_state
# ============================================================================


class TestUpdateAgentState:
    """Testes para o método _update_agent_state."""

    @pytest.mark.asyncio
    async def test_update_agent_state_sucesso(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa atualização do estado do agente."""
        response = "Resposta do assessment"

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
            patch(
                "src.core.agents.clima.clima_actions.update_consolidated_risk_assessment"
            ) as mock_update,
            patch(
                "src.core.agents.clima.clima_actions.salva_response_com_versao_azure_blob"
            ) as mock_salva,
        ):
            mock_update.return_value = AsyncMock()
            mock_salva.return_value = "brasil-F1A-v01.txt"

            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            resultado = await instance._update_agent_state(mock_state, response)

            assert "item_to_process" in resultado
            mock_salva.assert_awaited_once()


# ============================================================================
# Testes de finalize_risk_assessment
# ============================================================================


class TestFinalizeRiskAssessment:
    """Testes para o método finalize_risk_assessment."""

    @pytest.mark.asyncio
    async def test_finalize_sucesso(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa finalização do risk assessment."""
        mock_state.risk_assessment_data = {"final": "data"}

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob") as mock_blob_class,
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            mock_blob_instance = MagicMock()
            mock_blob_instance.lista_blobs_com_prefixo = AsyncMock(return_value=[])
            mock_blob_instance.upload_blob = AsyncMock()
            mock_blob_class.return_value = mock_blob_instance

            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            await instance.finalize_risk_assessment(mock_state)

            mock_blob_instance.upload_blob.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_finalize_sem_dados(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa finalização quando não há dados."""
        mock_state.risk_assessment_data = None

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob") as mock_blob_class,
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            mock_blob_instance = MagicMock()
            mock_blob_instance.upload_blob = AsyncMock()
            mock_blob_class.return_value = mock_blob_instance

            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            await instance.finalize_risk_assessment(mock_state)

            # Não deve chamar upload quando não há dados
            mock_blob_instance.upload_blob.assert_not_called()


# ============================================================================
# Testes de process_evidence_entry
# ============================================================================


class TestProcessEvidenceEntry:
    """Testes para o método process_evidence_entry."""

    @pytest.mark.asyncio
    async def test_process_evidence_com_cod_evidencia_sucesso(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa processamento de evidência com cod_evidencia válido."""
        row = {
            "cod_evidencia": "123",
            "evidence": "Test evidence",
            "evidence_document": "doc.pdf",
            "evidence_hyperlink": None,
            "description_comment": "-",
        }

        pdf_content = b"%PDF-1.4 test content"

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
            patch(
                "src.core.agents.clima.clima_actions.fetch_evidence_file"
            ) as mock_fetch,
            patch(
                "src.core.agents.clima.clima_actions.upload_util.calcula_hash"
            ) as mock_hash,
            patch(
                "src.core.agents.clima.clima_actions.converter_para_pdf"
            ) as mock_converter,
            patch(
                "src.core.agents.clima.clima_actions.get_pdf_do_blob"
            ) as mock_get_blob,
            patch(
                "src.core.agents.clima.clima_actions.salva_pdf_em_texto_no_blob"
            ) as mock_salva_blob,
            patch(
                "src.core.agents.clima.clima_actions.pdf_processing_async.process_all_pages_parallel_async"
            ) as mock_process,
            patch(
                "src.core.agents.clima.clima_actions.pdf_processing_async.documents_to_text"
            ) as mock_to_text,
            patch(
                "src.core.agents.clima.clima_actions.pdf_processing_async.clean_text"
            ) as mock_clean,
        ):
            mock_fetch.return_value = (io.BytesIO(pdf_content), "pdf")
            mock_hash.return_value = "abc123"
            mock_converter.return_value = (io.BytesIO(pdf_content), "pdf")
            mock_get_blob.return_value = None
            mock_process.return_value = ["Page 1 text"]
            mock_to_text.return_value = "Extracted text"
            mock_clean.return_value = "Clean extracted text"
            mock_salva_blob.return_value = AsyncMock()

            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            def is_valid_url(url):
                return isinstance(url, str) and url.lower().startswith(
                    ("http://", "https://")
                )

            (
                source_text,
                added_to_entries,
                evidence_tokens,
            ) = await instance.process_evidence_entry(
                row=row,
                entry_text="Test entry",
                state=mock_state,
                is_valid_url=is_valid_url,
                pdfs_to_prompt={},
                evidence_entries_texts=[],
                download_path="http://example.com/file",
            )

            assert "Clean extracted text" in source_text
            assert added_to_entries is False
            assert evidence_tokens > 0

    @pytest.mark.asyncio
    async def test_process_evidence_com_texto_em_cache(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa processamento com texto já em cache no blob."""
        row = {
            "cod_evidencia": "456",
            "evidence": "Cached evidence",
            "evidence_document": "cached.pdf",
            "evidence_hyperlink": None,
            "description_comment": "-",
        }

        pdf_content = b"%PDF-1.4 cached"

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
            patch(
                "src.core.agents.clima.clima_actions.fetch_evidence_file"
            ) as mock_fetch,
            patch(
                "src.core.agents.clima.clima_actions.upload_util.calcula_hash"
            ) as mock_hash,
            patch(
                "src.core.agents.clima.clima_actions.converter_para_pdf"
            ) as mock_converter,
            patch(
                "src.core.agents.clima.clima_actions.get_pdf_do_blob"
            ) as mock_get_blob,
        ):
            mock_fetch.return_value = (io.BytesIO(pdf_content), "pdf")
            mock_hash.return_value = "cached_hash"
            mock_converter.return_value = (io.BytesIO(pdf_content), "pdf")
            mock_get_blob.return_value = "Texto já extraído do cache"

            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            def is_valid_url(url):
                return isinstance(url, str) and url.lower().startswith(
                    ("http://", "https://")
                )

            (
                source_text,
                added_to_entries,
                evidence_tokens,
            ) = await instance.process_evidence_entry(
                row=row,
                entry_text="",
                state=mock_state,
                is_valid_url=is_valid_url,
                pdfs_to_prompt={},
                evidence_entries_texts=[],
                download_path="http://example.com/cached",
            )

            assert "Texto já extraído do cache" in source_text
            assert added_to_entries is False

    @pytest.mark.asyncio
    async def test_process_evidence_sem_cod_evidencia(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa processamento quando cod_evidencia é None."""
        row = {
            "cod_evidencia": None,
            "evidence": "No code",
            "evidence_document": "nocode.pdf",
            "evidence_hyperlink": None,
        }

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            def is_valid_url(url):
                return isinstance(url, str) and url.lower().startswith(
                    ("http://", "https://")
                )

            evidence_entries_texts = []

            (
                source_text,
                added_to_entries,
                evidence_tokens,
            ) = await instance.process_evidence_entry(
                row=row,
                entry_text="",
                state=mock_state,
                is_valid_url=is_valid_url,
                pdfs_to_prompt={},
                evidence_entries_texts=evidence_entries_texts,
                download_path="http://example.com/nocode",
            )

            # Quando cod_evidencia é None, o fluxo chega ao else final
            # que adiciona uma mensagem à lista evidence_entries_texts
            assert "[No accessible evidence provided for this entry]" in " ".join(
                evidence_entries_texts
            )
            assert added_to_entries is True

    @pytest.mark.asyncio
    async def test_process_evidence_com_hyperlink_fallback(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa fallback para hyperlink quando arquivo falha."""
        row = {
            "cod_evidencia": "789",
            "evidence": "Link fallback",
            "evidence_document": "missing.pdf",
            "evidence_hyperlink": "https://example.com/document.pdf",
        }

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
            patch(
                "src.core.agents.clima.clima_actions.fetch_evidence_file"
            ) as mock_fetch,
            patch(
                "src.core.agents.clima.clima_actions.processar_link"
            ) as mock_processar_link,
            patch(
                "src.core.agents.clima.clima_actions.upload_util.calcula_hash"
            ) as mock_hash,
            patch(
                "src.core.agents.clima.clima_actions.get_pdf_do_blob"
            ) as mock_get_blob,
            patch(
                "src.core.agents.clima.clima_actions.salva_pdf_em_texto_no_blob"
            ) as mock_salva_blob,
            patch(
                "src.core.agents.clima.clima_actions.pdf_processing_async.clean_text"
            ) as mock_clean,
        ):
            mock_fetch.side_effect = Exception("File not found")
            mock_processar_link.return_value = "Extracted link content"
            mock_clean.return_value = "Clean link content"
            mock_hash.return_value = "link_hash"
            mock_get_blob.return_value = None
            mock_salva_blob.return_value = AsyncMock()

            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            def is_valid_url(url):
                return isinstance(url, str) and url.lower().startswith(
                    ("http://", "https://")
                )

            evidence_entries_texts = []

            (
                source_text,
                added_to_entries,
                evidence_tokens,
            ) = await instance.process_evidence_entry(
                row=row,
                entry_text="Link entry",
                state=mock_state,
                is_valid_url=is_valid_url,
                pdfs_to_prompt={},
                evidence_entries_texts=evidence_entries_texts,
                download_path="http://example.com/missing",
            )

            assert added_to_entries is True
            assert len(evidence_entries_texts) > 0

    @pytest.mark.asyncio
    async def test_process_evidence_com_description_comment(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa processamento com description_comment para filtrar páginas."""
        row = {
            "cod_evidencia": "999",
            "evidence": "Filtered evidence",
            "evidence_document": "filtered.pdf",
            "evidence_hyperlink": None,
            "description_comment": "páginas 1-5",
        }

        pdf_content = b"%PDF-1.4 full content"
        filtered_pdf = b"%PDF-1.4 filtered content"

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
            patch(
                "src.core.agents.clima.clima_actions.fetch_evidence_file"
            ) as mock_fetch,
            patch(
                "src.core.agents.clima.clima_actions.upload_util.calcula_hash"
            ) as mock_hash,
            patch(
                "src.core.agents.clima.clima_actions.converter_para_pdf"
            ) as mock_converter,
            patch(
                "src.core.agents.clima.clima_actions.extractor.extract_pages_pdf_by_comment"
            ) as mock_extract_pages,
            patch(
                "src.core.agents.clima.clima_actions.get_pdf_do_blob"
            ) as mock_get_blob,
            patch(
                "src.core.agents.clima.clima_actions.salva_pdf_em_texto_no_blob"
            ) as mock_salva_blob,
            patch(
                "src.core.agents.clima.clima_actions.pdf_processing_async.process_all_pages_parallel_async"
            ) as mock_process,
            patch(
                "src.core.agents.clima.clima_actions.pdf_processing_async.documents_to_text"
            ) as mock_to_text,
            patch(
                "src.core.agents.clima.clima_actions.pdf_processing_async.clean_text"
            ) as mock_clean,
        ):
            mock_fetch.return_value = (io.BytesIO(pdf_content), "pdf")
            mock_hash.return_value = "filter_hash"
            mock_converter.return_value = (io.BytesIO(pdf_content), "pdf")
            mock_extract_pages.return_value = filtered_pdf
            mock_get_blob.return_value = None
            mock_process.return_value = ["Filtered page text"]
            mock_to_text.return_value = "Filtered extracted text"
            mock_clean.return_value = "Clean filtered text"
            mock_salva_blob.return_value = AsyncMock()

            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            def is_valid_url(url):
                return isinstance(url, str) and url.lower().startswith(
                    ("http://", "https://")
                )

            (
                source_text,
                added_to_entries,
                evidence_tokens,
            ) = await instance.process_evidence_entry(
                row=row,
                entry_text="",
                state=mock_state,
                is_valid_url=is_valid_url,
                pdfs_to_prompt={},
                evidence_entries_texts=[],
                download_path="http://example.com/filter",
            )

            assert "Clean filtered text" in source_text
            mock_extract_pages.assert_awaited_once()


# ============================================================================
# Testes de montar_evidencias_no_prompt
# ============================================================================


class TestMontarEvidenciasNoPrompt:
    """Testes para o método montar_evidencias_no_prompt."""

    @pytest.mark.asyncio
    async def test_montar_evidencias_sucesso(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa montagem de evidências no prompt com sucesso."""
        mock_state.current_item = "F1A"
        mock_state.current_prompt = "Base prompt for assessment"

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
            patch.object(
                ClimaActions, "process_evidence_entry"
            ) as mock_process_evidence,
        ):
            mock_process_evidence.return_value = (
                "Source: Evidence text",
                False,
                100,
            )

            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            resultado = await instance.montar_evidencias_no_prompt(mock_state)

            assert resultado["status"] == "READY"
            assert "current_prompt" in resultado
            assert "EVIDENCE DETAILS" in resultado["current_prompt"]

    @pytest.mark.asyncio
    async def test_montar_evidencias_sem_prompt_base(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa erro quando prompt base não existe."""
        mock_state.current_prompt = None

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            resultado = await instance.montar_evidencias_no_prompt(mock_state)

            assert resultado["status"] == "ERROR"
            assert "Prompt base não encontrado" in resultado["error_msg"]

    @pytest.mark.asyncio
    async def test_montar_evidencias_sem_csv_data(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa erro quando dados CSV não estão disponíveis."""
        mock_state.current_prompt = "Test prompt"
        mock_state.main_csv_file = None

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            resultado = await instance.montar_evidencias_no_prompt(mock_state)

            assert resultado["status"] == "ERROR"
            assert "Dados CSV não disponíveis" in resultado["error_msg"]

    @pytest.mark.asyncio
    async def test_montar_evidencias_sem_dados_filtrados(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa quando não há dados após filtrar por item."""
        mock_state.current_item = "Z9X"  # Item que não existe no mock_state
        mock_state.current_prompt = "Base prompt"

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
        ):
            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            resultado = await instance.montar_evidencias_no_prompt(mock_state)

            assert resultado["goto"] == "Process_Axis"
            assert "ROLLBACK" in resultado["update"]["messages"]

    @pytest.mark.asyncio
    async def test_montar_evidencias_com_limite_tokens(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa limite de tokens de evidências."""
        mock_state.current_item = "F1A"
        mock_state.current_prompt = "Base prompt"

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
            patch.object(
                ClimaActions, "process_evidence_entry"
            ) as mock_process_evidence,
        ):
            # Simula evidência que excede limite de tokens
            mock_process_evidence.return_value = (
                "Large source text",
                False,
                1_000_000,  # Excede o limite de 900k
            )

            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            resultado = await instance.montar_evidencias_no_prompt(mock_state)

            assert resultado["status"] == "READY"
            assert "passou o limite permitido" in resultado["current_prompt"]

    @pytest.mark.asyncio
    async def test_montar_evidencias_com_erros_processamento(
        self, mock_state, mock_chatinput, mock_agent, mock_sse_handler, mock_token
    ):
        """Testa inclusão de mensagens de erro quando há evidências não processadas."""
        mock_state.current_item = "F1A"
        mock_state.current_prompt = "Base prompt"
        mock_state.unprocessed_evidences_by_code = ["123", "456"]
        mock_state.unprocessed_evidences_by_link = ["http://broken.link"]

        with (
            patch("src.core.agents.clima.clima_actions.UploadMongo"),
            patch("src.core.agents.clima.clima_actions.AzureBlob"),
            patch("src.core.agents.clima.clima_actions.SummarizeHandler"),
            patch.object(
                ClimaActions, "process_evidence_entry"
            ) as mock_process_evidence,
        ):
            mock_process_evidence.return_value = (
                "Source text",
                False,
                50,
            )

            instance = ClimaActions(
                chat_id="test-chat",
                chatinput=mock_chatinput,
                agent=mock_agent,
                app_origem="test",
                token=mock_token,
                sse_handler=mock_sse_handler,
            )

            resultado = await instance.montar_evidencias_no_prompt(mock_state)

            assert resultado["status"] == "READY"
            assert "ISSUES ENCOUNTERED" in resultado["current_prompt"]
            assert "123" in resultado["current_prompt"]
            assert "http://broken.link" in resultado["current_prompt"]
