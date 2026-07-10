from src.domain.agent import Agent
from src.domain.nome_indice_enum import NomeIndiceEnum
from src.domain.tipo_busca_enum import TipoBuscaEnum
from src.infrastructure.env import AGENTS_PROMPTS, FEW_SHOT_LEARNING


def get_agent_config():
    return {
        "RAGDocumentos": Agent(
            msg_sistema=AGENTS_PROMPTS.get("RAGDOCUMENTOS", "")
            + FEW_SHOT_LEARNING.get("RAGDOCUMENTOS", "")
            + """Sources:
                                        {sources}""",
            parametro_tipo_busca=TipoBuscaEnum.ADA,
            parametro_nome_indice_busca=NomeIndiceEnum.DOC,
            use_llm_chain=True,
            tools=[],
            arquivos_busca="Arquivos",
        ),
        "LLM": Agent(
            msg_sistema=AGENTS_PROMPTS.get("LLM", "")
            + FEW_SHOT_LEARNING.get("LLM", ""),
            parametro_tipo_busca=TipoBuscaEnum.NA,
            parametro_nome_indice_busca=NomeIndiceEnum.NA,
            use_llm_chain=True,
            tools=[],
            arquivos_busca="Conhecimento Geral",
        ),
        "EspecificTollRag": Agent(
            msg_sistema=AGENTS_PROMPTS.get("EspecificTollRag", "")
            + FEW_SHOT_LEARNING.get("EspecificTollRag", ""),
            parametro_tipo_busca=TipoBuscaEnum.ADA,
            parametro_nome_indice_busca=NomeIndiceEnum.DOC,
            use_llm_chain=True,
            tools=[],
        ),
        "ConversationalRAGWithToolAGP": Agent(
            msg_sistema=AGENTS_PROMPTS.get(
                "RAGDOCUMENTOS",
                "",
                # pode deixar pegando daqui pq o que vem do Cosmos Sobreescreve.
            )
            + FEW_SHOT_LEARNING.get("RAGDOCUMENTOS", "")
            + """Sources:\n {sources}""",
            parametro_tipo_busca=TipoBuscaEnum.ADA,
            parametro_nome_indice_busca=NomeIndiceEnum.DOC,
            use_llm_chain=True,
            tools=[
                "AGP_RUDI",
                "AGP_CONECTA",
            ],
            arquivos_busca="Arquivos",
        ),
        "ConversationalRAG": Agent(
            msg_sistema=AGENTS_PROMPTS.get("ConversationalRAG", "")
            + FEW_SHOT_LEARNING.get("ConversationalRAG", ""),
            parametro_tipo_busca=TipoBuscaEnum.NA,
            parametro_nome_indice_busca=NomeIndiceEnum.NA,
            use_llm_chain=False,
            tools=[
                "JURISPRUDENCIA",
                "ADMINISTRATIVA",
                "SUMARIZACAO",
                "NORMA",
                "PERFISETCU",
                "AGP_RUDI",
                "AGP_CONECTA",
            ],
            arquivos_busca="Conhecimento Geral",
        ),
        "SOURCE": """Sources:
                        {sources}
                        """,
        "COMPLEMENTO_MSG_TOOL": FEW_SHOT_LEARNING.get("COMPLEMENTO_MSG_TOOL", ""),
        "COMPLEMENTO_MSG_CASA": FEW_SHOT_LEARNING.get("COMPLEMENTO_MSG_CASA", ""),
    }
