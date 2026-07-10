from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel

from src.domain.papel_enum import PapelEnum
from src.domain.schemas import ChatOut, MessageOut

from .mensagem import Mensagem, elastic_para_mensage_dict


class Credencial(BaseModel):
    aplicacao_origem: str
    usuario: str


class Chat(BaseModel):
    id: Optional[str] = None
    usuario: str
    titulo: str
    data_criacao: datetime
    data_ultima_iteracao: datetime
    fixado: bool = False
    apagado: bool = False
    arquivado: bool = False
    mensagens: List[Mensagem]
    credencial: Credencial
    id_agente: Optional[str] = None
    data_atualizacao_conteudo: Optional[datetime] = None
    thread_id_checkpoint: Optional[str] = None


async def elastic_para_chat_dict(dado, com_mensagem: bool = False) -> ChatOut | None:
    """Converte um documento Elasticsearch em um objeto `ChatOut`."""
    if not dado:
        return None

    # Dados do Chat
    chat = ChatOut(
        id=dado["_id"],
        usuario=dado["_source"]["chat"]["usuario"],
        titulo=dado["_source"]["chat"]["titulo"],
        data_ultima_iteracao=dado["_source"]["chat"]["data_ultima_iteracao"],
        fixado=dado["_source"]["chat"]["fixado"],
        arquivado=dado["_source"]["chat"]["arquivado"],
        mensagens=None,
        id_agente=dado["_source"]["chat"].get("id_agente"),
        data_atualizacao_conteudo=dado["_source"]["chat"]["data_atualizacao_conteudo"],
        thread_id_checkpoint=dado["_source"]["chat"].get("thread_id_checkpoint", None),
    )

    mensagens: Optional[List[MessageOut]] = []

    if com_mensagem and len(dado["_source"]["mensagens"]) > 0:
        for msg in dado["_source"]["mensagens"]:
            # a fim de implementar o fluxo mais fácil de regeração de mensagens,
            # ignorar mensagens editadas
            if msg.get("editada", False):
                continue

            if dado["_source"]["chat"].get("id_agente"):
                msg["especialista_utilizado"] = dado["_source"]["chat"]["id_agente"]
                mensagens.append(await elastic_para_mensage_dict(msg))
            else:
                if msg["papel"] != PapelEnum.SYSTEM.value:
                    mensagens.append(await elastic_para_mensage_dict(msg))

    chat.mensagens = mensagens

    return chat
