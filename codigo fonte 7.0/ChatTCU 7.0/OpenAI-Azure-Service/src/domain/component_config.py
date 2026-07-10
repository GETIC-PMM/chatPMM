from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel

from src.infrastructure.lang_graph.dto.command_dtos import ComponentConfigRequestDTO


class ComponentConfig(BaseModel):
    """Classe entidade do dominio que representa uma Componente configurado, faz se útil em endpoints genérico
    command que implementa o pattern command, onde o content_object é um ComponentConfig, pemitindo interações
    genéricas através de uma interface comum, salvar, listar, e etc pelo mesmo endpoint, de acordo com a classe
    de comando passada.

    Args:
        content_data (List[dict]): Dados a serem validados que serão objeto de manipulação em tela
        autor: str login do usuário que fez a requisição
    """

    # formam uma chave composta
    chat_id: str
    agent_id: str
    # Remover atributo abaixo após publicação V2
    component_name: str
    nome_componente: Optional[str] = None

    thread_id: str
    cache: List[dict]
    # Remover atributo abaixo após publicação V2
    content_data: List[dict]
    dados: Optional[List[dict]] = []
    autor: str
    # Remover atributo abaixo após publicação V2
    created_at: Optional[datetime] = None
    data_criacao: Optional[datetime] = None

    @classmethod
    def from_dto(cls, dto: ComponentConfigRequestDTO, autor: str) -> "ComponentConfig":
        """Converte um DTO para a entidade ComponentConfig"""
        data = dto.model_dump()
        compoenent = cls(
            **data,
        )
        compoenent.autor = autor
        return compoenent
