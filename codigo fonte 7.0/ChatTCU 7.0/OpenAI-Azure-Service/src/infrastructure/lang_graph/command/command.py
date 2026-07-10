from abc import ABC, abstractmethod
from http.client import BAD_REQUEST
from typing import List, Type, TypeVar

from pydantic import ValidationError

from src.exceptions import BusinessException

T = TypeVar("T")


class Command(ABC):
    @abstractmethod
    async def execute(self, *args, **kwargs):
        pass

    def is_valid_content_data(self, content_data: List[dict], model: Type[T]):
        """Valida cada item da lista content_data contra o modelo Pydantic esperado.

        Args:
            content_data (List[dict]): Dados a serem validados
            model (Type[T]): Classe Pydantic usada para validar os dados
        """
        try:
            [model(**item) for item in content_data]
        except ValidationError as e:
            raise BusinessException(f"Erro de validação: {e}", BAD_REQUEST)
