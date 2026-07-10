from langchain.agents import agent_toolkits
from langchain.tools import Tool

from src.core.retriever.agp_retriever import AgpRetriever
from src.domain.mensagem import Mensagem
from src.infrastructure.env import INDEX_NAME_AGENTE_AGP_RUDI


class AgpRudiTool:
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
        # TODO: melhorar a descrição da tool uma vez que virão outras como AGP_CONECTA_TCU e ETC...
        descricao_tool = """Ferramenta especializada em recuperação e fornecimento de informações sobre o **Roteiro de \
        Atendimento ao Público Externo do TCU**. Capaz de descrever detalhadamente os procedimentos necessários, orientar \
        sobre como obter informações nos sistemas internos do TCU e indicar contatos relevantes sobre fluxos de trabalho \
        e processos administrativos relacionados."""

        agp_rudi_retriever = AgpRetriever(
            system_message=self.msg,
            top_k=self.top_documents,
            prompt_usuario=self.prompt_usuario,
            usr_roles=self.usr_roles,
            llm=self.llm,
            token=self.token,
            indice_alvo=INDEX_NAME_AGENTE_AGP_RUDI,
        )

        agp_rudi_tool = agent_toolkits.create_retriever_tool(
            agp_rudi_retriever, "search_agp_rudi", descricao_tool
        )

        return agp_rudi_tool
