from enum import Enum

from pydantic import BaseModel


class ChunkResponseTypeEnum(str, Enum):
    """Enumerador de tipos de mensagens de chunks de resposta para tratamento no Front."""

    # váriáveis de controle: chat_id, thread_id...
    METADATA = "METADATA"
    CHAT_CONTENT = "CHAT_CONTENT"
    CHAT_REASONING = "CHAT_REASONING"
    MESSAGE = "MESSAGE"
    STEPS = "STEPS"


class ChunkStatusTypeEnum(str, Enum):
    """Estabelece o contrato do status em um formato de enumeração

    Obs.: ao adicionar novos status conforme necessário deve ser observado
    o contrato dos consumidores, envio de ChunkResponseTypeEnum.MESSAGE COM O STATUS
    diferente de: ERROR, INFO, WARNING, SUCCESS, poderá acarretar em erros.
    """

    # steps
    BEGIN = "BEGIN"
    PROCESSING = "PROCESSING"
    FOUNDED = "FOUNDED"
    DONE = "DONE"

    # message
    ERROR = "ERROR"
    INFO = "INFO"
    WARNING = "WARNING"
    SUCCESS = "SUCCESS"

    # chat_content
    STREAMING = "STREAMING"
    FULL_RESPONSE = "FULL_RESPONSE"
    RETRY = "RETRY"
    CANCELLED = "CANCELLED"


class ChunkResponseDTO(BaseModel):
    """Classe de transferência de dados para chunks de resposta do LLM para serem tratados no Front."""

    type_msg: ChunkResponseTypeEnum
    node_name: str
    status_node: ChunkStatusTypeEnum
    content: str
