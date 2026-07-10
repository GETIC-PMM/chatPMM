import logging
import traceback
from enum import Enum

from src.infrastructure import env
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


class ETipoModelo(Enum):
    """
    Enumeração que define os tipos de modelos disponíveis.

    Attributes:
        GERAL (str): Representa o modelo deployment_name geral.
        EXTRATOR_DOCUMENTOS (str): Representa o modelo deployment_name de documentos.
        FILTROS (str): Representa o modelo deployment_name de filtros.
    """

    GERAL = "GERAL"
    EXTRATOR_DOCUMENTOS = "EXTRATOR_DOCUMENTOS"
    FILTROS = "FILTROS"


def retornar_modelo_padrao(tipo: ETipoModelo) -> str:
    """
    Retorna o nome do deployment do modelo padrão com base no tipo de modelo fornecido.

    A função utiliza o tipo de modelo especificado para acessar as configurações
    armazenadas no módulo `env` e retorna o nome do deployment correspondente.
    Caso o tipo de modelo seja desconhecido, uma exceção é levantada.

    Args:
        tipo (ETipoModelo): O tipo do modelo (GERAL, EXTRATOR_DOCUMENTOS ou FILTROS).

    Returns:
        str: O nome do deployment do modelo padrão associado ao tipo fornecido.
    """
    match tipo:
        case ETipoModelo.GERAL:
            return env.MODELOS[env.MODELO_PADRAO]["deployment_name"]
        case ETipoModelo.EXTRATOR_DOCUMENTOS:
            return env.MODELOS[env.MODELO_EXTRATOR_DOCUMENTOS]["deployment_name"]
        case ETipoModelo.FILTROS:
            return env.MODELOS[env.MODELO_PADRAO_FILTROS]["deployment_name"]
        case _:
            raise ValueError(f"Tipo de modelo desconhecido: {tipo}")


def get_janela_dinamica_contexto(modelo: dict) -> int:
    try:
        janela_modelo = modelo.get("max_tokens", 100_000)
        janela_dinamica = int(janela_modelo * env.PERCENTUAL_JANELA_DINAMICA)

        logger.info(
            Bcolors.string_bold_blue(
                f"Janela dinâmica calculada para o modelo {modelo.get('deployment_name')}: {janela_dinamica} tokens."
            )
        )

        return janela_dinamica
    except Exception as e:
        traceback.print_exc()
        logger.error(
            f"Erro ao calcular janela dinâmica para o modelo {modelo.get('deployment_name', 'desconhecido')}: {e}"
        )
        return 100_000
