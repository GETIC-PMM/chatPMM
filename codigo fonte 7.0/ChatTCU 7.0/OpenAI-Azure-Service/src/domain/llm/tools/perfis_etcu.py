from langchain.agents.agent_toolkits import create_retriever_tool
from langchain.tools import Tool

from src.core.retriever.perfis_etcu_retriever import PerfisETCURetriever
from src.domain.mensagem import Mensagem


class PerfisETCU:
    def __init__(
        self,
        msg: Mensagem,
        llm,
        prompt_usuario: str,
        top_documents: int,
        usr_roles=[],
        token=None,
        login: str | None = None,
    ):
        self.msg = msg
        self.llm = llm
        self.usr_roles = usr_roles
        self.prompt_usuario = prompt_usuario
        self.top_documents = top_documents
        self.token = token
        self.login = login

    def get_tool(self) -> Tool:
        descricao_perfis = (
            "Perfis do Tribunal de Contas da União (TCU). "
            + "Ferramenta de busca de Perfis do Siga (e-TCU) destinada a localizar perfis e"
            + " serviços relacionados a recursos e funções computacionais, permitindo identificar o"
            + " perfil permitido e obter o link para solicitação ou concessão de acesso."
        )

        perfis_retriever = PerfisETCURetriever(
            system_message=self.msg,
            top_k=self.top_documents,
            login=self.login,
            prompt_usuario=self.prompt_usuario,
            usr_roles=self.usr_roles,
            llm=self.llm,
            token=self.token,
        )

        perfis_tool = create_retriever_tool(
            perfis_retriever, "search_perfis", descricao_perfis
        )
        return perfis_tool
