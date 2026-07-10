from typing import List, Optional

from pydantic import BaseModel


class ComponentConfigRequestDTO(BaseModel):
    """DTO que é submetido no content_object do CommandDTO
    Args:
        content_data (List[dict]): content_data necessita ser um dict,
            será validado pela respectiva classe dinâmica de commando
        autor: str por mais que o cliente envie, sempre é sobreescrito pelo autor do DecodedToken

    """

    chat_id: str
    agent_id: str
    component_name: str
    thread_id: Optional[str] = ""
    autor: Optional[str] = ""
    content_data: List[dict]
    cache: List[dict] = []


class CommandDTO(BaseModel):
    """Comando DTO é o objetos que vem da requisição
        Empacota e desacopla a configuração do comando

    Args:
        command (str): Comando que será executado ex.: "part_process_insert_command"
        content_object (dict): Objeto que será manipulado pelo comando
    """

    command: str
    content_object: ComponentConfigRequestDTO
