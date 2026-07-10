from langchain.agents import agent_toolkits
from langchain.tools import Tool

from src.core.retriever.agp_retriever import AgpRetriever
from src.domain.mensagem import Mensagem
from src.infrastructure.env import (
    INDEX_NAME_AGENTE_AGP_CONECTA,
)


class AgpConectaTool:
    def __init__(
        self,
        msg: Mensagem,
        llm,
        prompt_usuario: str,
        top_documents: int,
        usr_roles=[],
        token=None,
    ):
        self.msg = msg
        self.llm = llm
        self.usr_roles = usr_roles
        self.prompt_usuario = prompt_usuario
        self.top_documents = top_documents
        self.token = token

    def get_tool(self) -> Tool:
        descricao_tool = """Ferramenta especializada em recuperação e fornecimento de informações sobre a Plataforma de \
        Serviços Digitais **Conecta‑TCU.** Capaz de descrever suas funcionalidades, serviços e contextos de utilização para \
        diferentes perfis de usuários; explicar como a plataforma centraliza, consolida e estrutura informações e serviços \
        integrados entre o TCU e instituições usuárias; orientar sobre acesso on-line a deliberações, processos, recursos, \
        envio de documentos e respostas a comunicações, determinações e recomendações; e esclarecer seu papel na migração de \
        modelos físicos para digitais, bem como no apoio à transparência, governança, gestão de comunicações e cumprimento de \
        prazos processuais."""

        agp_conecta_retriever = AgpRetriever(
            system_message=self.msg,
            top_k=self.top_documents,
            prompt_usuario=self.prompt_usuario,
            usr_roles=self.usr_roles,
            llm=self.llm,
            token=self.token,
            indice_alvo=INDEX_NAME_AGENTE_AGP_CONECTA,
        )

        agp_conecta_tool = agent_toolkits.create_retriever_tool(
            agp_conecta_retriever, "search_agp_conecta", descricao_tool
        )

        return agp_conecta_tool
