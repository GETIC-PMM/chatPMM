from typing import Optional, TypedDict

from langgraph.graph import MessagesState

from src.domain.documento import Documento
from src.infrastructure.lang_graph.dto.vote_request import (
    PecaVotoSelectedDTO,
    TipoDocumentoEquivalenteEnum,
    VoteRequestDTO,
)
from src.infrastructure.security_tokens import DecodedToken


class DocumentoVoto(Documento):
    conteudo_peca: str
    tipo_documento_equivalente: TipoDocumentoEquivalenteEnum
    extensao_arquivo: Optional[str] = ""


class SumarizerState(TypedDict):
    chat_id: Optional[str]
    agent_id: str
    vote_request: VoteRequestDTO
    token: DecodedToken
    app_origem: str
    client_app_header: str
    messages: list[MessagesState]
    errors: list[str]
    current_node: str = ""
    pecas: Optional[list[DocumentoVoto]]
    pecas_selected: Optional[list[PecaVotoSelectedDTO]]
    nome_relator: Optional[str] = None


class Assinatur(TypedDict):
    chat_id: Optional[str]
    agent_id: str
    vote_request: VoteRequestDTO
    token: DecodedToken
    app_origem: str
    client_app_header: str
    messages: list[MessagesState]
    errors: list[str]
    current_node: str = ""
    pecas: Optional[list[DocumentoVoto]]
    pecas_selected: Optional[list[PecaVotoSelectedDTO]]
    nome_relator: Optional[str] = None


class UtilState:
    @staticmethod
    def create_initial_state_sumarizer(
        vote_request, token, app_origem, client_app_header, chat_id
    ):
        initial_state = {
            "chat_id": chat_id,
            "vote_request": vote_request,
            "token": token,
            "app_origem": app_origem,
            "client_app_header": client_app_header,
            "messages": [],
            "errors": [],
        }

        return initial_state
