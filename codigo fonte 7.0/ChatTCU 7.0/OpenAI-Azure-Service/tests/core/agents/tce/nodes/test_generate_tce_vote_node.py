from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.messages import HumanMessage, SystemMessage

from src.core.agents.tce.nodes.generate_tce_vote_node import GenerateVoteTCENode
from src.infrastructure.lang_graph.dto.vote_request import TipoDocumentoEquivalenteEnum


@pytest.fixture
def mock_llm_handler():
    """Mock do LLMHandler e do fluxo de SSE."""
    handler = MagicMock()
    handler.call_llm_response = AsyncMock(
        return_value=("Conteúdo do Voto de Mérito", "Raciocínio detalhado", None, None)
    )

    mock_sse = MagicMock()
    mock_sse.send_start_step = AsyncMock()
    mock_sse.send_metadata_as_done = AsyncMock()
    mock_sse.send_end_step = AsyncMock()
    handler.get_sse_handle.return_value = mock_sse

    return handler


@pytest.fixture
def mock_pecas():
    """Cria peças fakes para o estado."""
    peca_instrucao = MagicMock()
    peca_instrucao.conteudo_peca = "Conteúdo da instrução técnica."
    peca_instrucao.tipo_documento_equivalente = TipoDocumentoEquivalenteEnum.INSTRUCAO
    peca_instrucao.numero_ordem_peca = 1
    peca_instrucao.tipo_documento = "Instrução"

    peca_parecer = MagicMock()
    peca_parecer.conteudo_peca = "Conteúdo do parecer do MP."
    peca_parecer.tipo_documento_equivalente = TipoDocumentoEquivalenteEnum.PARECER
    peca_parecer.numero_ordem_peca = 2
    peca_parecer.tipo_documento = "Parecer"

    return [peca_instrucao, peca_parecer]


@pytest.fixture
def mock_state(mock_pecas):
    """Estado inicial para o Vote2State."""
    vote_request = MagicMock()
    vote_request.tipo_geracao = "geracao_teste"
    vote_request.stream = True

    return {
        "chat_id": "chat_123",
        "vote_request": vote_request,
        "historico_voto": "Relatório aprovado anteriormente.",
        "pecas": mock_pecas,
        "feedback_voto": None,
    }


@pytest.mark.asyncio
class TestGenerateVoteTCENode:
    @patch("src.core.agents.tce.nodes.generate_tce_vote_node.PROMPTS_CONFIG")
    @patch("src.core.agents.tce.nodes.generate_tce_vote_node.VoteElasticService")
    @patch("src.core.agents.tce.nodes.generate_tce_vote_node.Bcolors")
    async def test_call_success_flow(
        self,
        mock_bcolors,
        mock_elastic_class,
        mock_prompts_config,
        mock_llm_handler,
        mock_state,
    ):
        """Testa o fluxo principal de sucesso do nó."""
        mock_prompts_config.get.return_value = {
            "voto": {"instrucao": "Instrução Base de Sistema"}
        }

        mock_elastic_instance = mock_elastic_class.return_value
        mock_elastic_instance.add_message_to_chat = AsyncMock(return_value="msg_456")

        node = GenerateVoteTCENode(mock_llm_handler)

        result = await node(mock_state)

        assert result["voto_merito"] == "Conteúdo do Voto de Mérito"
        mock_llm_handler.call_llm_response.assert_called_once()
        mock_elastic_instance.add_message_to_chat.assert_called_once()

        sse = mock_llm_handler.get_sse_handle()
        sse.send_start_step.assert_called()
        sse.send_metadata_as_done.assert_called_with(
            {"code_msg": "msg_456", "voto_merito": "Conteúdo do Voto de Mérito"},
            "GenerateVoteTCENode",
        )

    @patch("src.core.agents.tce.nodes.generate_tce_vote_node.PROMPTS_CONFIG")
    @patch("src.core.agents.tce.nodes.generate_tce_vote_node.VoteElasticService")
    async def test_call_with_feedback_revision(
        self, mock_elastic_class, mock_prompts_config, mock_llm_handler, mock_state
    ):
        """Verifica se o feedback do usuário é incluído no prompt de revisão."""

        mock_prompts_config.get.return_value = {"voto": {"instrucao": "Instrução Base"}}

        mock_elastic_instance = mock_elastic_class.return_value
        mock_elastic_instance.add_message_to_chat = AsyncMock(
            return_value="msg_code_123"
        )

        mock_state["vote_request"].parametro_modelo_llm = "gpt-4o"
        mock_state["vote_request"].tipo_geracao = "voto_tce"

        feedback_usuario = "O voto deve focar mais na prescrição."
        mock_state["feedback_voto"] = feedback_usuario

        node = GenerateVoteTCENode(mock_llm_handler)
        await node(mock_state)

        args, kwargs = mock_llm_handler.call_llm_response.call_args
        messages = kwargs["messages"]

        human_content = messages[1].content
        assert feedback_usuario in human_content
        assert "⚠️ INSTRUÇÃO DE CORREÇÃO" in human_content

        mock_elastic_instance.add_message_to_chat.assert_called_once()

    @patch("src.core.agents.tce.nodes.generate_tce_vote_node.PROMPTS_CONFIG", {})
    async def test_call_missing_config_raises_exception(
        self, mock_llm_handler, mock_state
    ):
        """Verifica erro quando a configuração do tipo de geração não existe."""
        node = GenerateVoteTCENode(mock_llm_handler)

        with pytest.raises(Exception) as excinfo:
            await node(mock_state)

        assert "Configuração 'voto' não encontrada" in str(excinfo.value)

    def test_build_vote_prompt_structure(self, mock_llm_handler):
        """Testa se a construção do prompt injeta as instruções de controle."""
        node = GenerateVoteTCENode(mock_llm_handler)
        config_voto = {"instrucao": "Siga o estilo TCU."}
        prompt_input = "Dados do processo."

        messages = node._build_vote_prompt(prompt_input, config_voto)

        assert len(messages) == 2
        assert isinstance(messages[0], SystemMessage)
        assert isinstance(messages[1], HumanMessage)
        assert "PRÓXIMOS PASSOS: Validação Final" in messages[0].content
        assert "Siga o estilo TCU." in messages[0].content

    @patch("src.core.agents.tce.nodes.generate_tce_vote_node.PROMPTS_CONFIG")
    @patch("src.core.agents.tce.nodes.generate_tce_vote_node.VoteElasticService")
    async def test_document_processing_logic(
        self, mock_elastic_class, mock_prompts, mock_llm_handler, mock_state
    ):
        """Valida se o nó separa corretamente Instrução de Parecer no prompt final."""

        mock_prompts.get.return_value = {"voto": {"instrucao": "..."}}

        mock_elastic_instance = mock_elastic_class.return_value
        mock_elastic_instance.add_message_to_chat = AsyncMock(return_value="msg_123")

        node = GenerateVoteTCENode(mock_llm_handler)

        await node(mock_state)

        args, kwargs = mock_llm_handler.call_llm_response.call_args
        prompt_final = kwargs["messages"][1].content

        assert "CONTEÚDO DA INSTRUÇÃO TÉCNICA" in prompt_final
        assert "CONTEÚDO DO PARECER DO MINISTÉRIO PÚBLICO" in prompt_final
