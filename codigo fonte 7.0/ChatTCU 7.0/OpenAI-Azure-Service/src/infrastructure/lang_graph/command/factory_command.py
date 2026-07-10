import importlib
from http.client import NOT_ACCEPTABLE
from venv import logger
from xmlrpc.client import INTERNAL_ERROR

from src.exceptions import BusinessException
from src.infrastructure.lang_graph.command.command import Command
from src.infrastructure.lang_graph.dto.command_dtos import ComponentConfigRequestDTO
from src.infrastructure.security_tokens import DecodedToken


class CommandFactory:
    """Resgata uma classe de comando específico com base no seu tipo usando reflection.
    E a constroi com base no objeto de conteúdo do comando.

    Args:
        command_type (str): Tipo do comando. ex.: "part_process_insert_command",
            usado para o Cast de PartProcessInsertCommand.
        content_object (dict): Objeto de conteúdo do comando, que é o CommandDTO.
        decoded_token: que é o decoded_token do usuário do EntraID
    """

    # restringe o caminho do módulo de commandos
    MODULE_NAME = "src.infrastructure.lang_graph.command.commands"

    @staticmethod
    def create_command(
        command_type_clazz: str,
        content_object: ComponentConfigRequestDTO,
        decoded_token: DecodedToken,
    ) -> Command:
        module = ""
        recapitalize_class_name = ""
        try:
            # monta o nome da classe com base no nome do comando
            recapitalize_class_name = "".join(
                word.capitalize() for word in command_type_clazz.split("_")
            )

            # monta o caminho do módulo com base no nome do comando
            module = importlib.import_module(
                f"{CommandFactory.MODULE_NAME}.{command_type_clazz}"
            )
            command_class = getattr(module, recapitalize_class_name, None)

            # evita injeção de código, caso tente instanciar uma classe que não seja um comando
            if (
                not command_class
                or not issubclass(command_class, Command)
                or command_class.__module__.startswith(CommandFactory.MODULE_NAME)
                is False
            ):
                raise BusinessException(
                    f"Comando inválido ou não autorizado: {command_type_clazz}",
                    code=NOT_ACCEPTABLE,
                )

            return command_class(content_object, decoded_token)

        except BusinessException as be:
            raise BusinessException(be.message, code=be.code)
        except Exception as e:
            logger.error(
                f"""
                    Comando desconhecido: {command_type_clazz}
                    verifique os nomes
                    module: {module}
                    recapitalize_class_name: {recapitalize_class_name}
                    tentou resgatar em: {CommandFactory.MODULE_NAME}.{command_type_clazz}
                    stacktrace: {e}
                    """
            )
            raise BusinessException(
                f"""Comando desconhecido: {command_type_clazz}""", code=INTERNAL_ERROR
            )
