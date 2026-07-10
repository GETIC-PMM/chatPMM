from enum import Enum

from src.infrastructure.env import MODELO_PADRAO


class Tools:
    def __init__(self, modelo, especialista, msg_sistema_tool):
        self.modelo = modelo
        self.especialista = especialista
        self.msg_sistema_tool = msg_sistema_tool

    def __repr__(self):
        return f"{self.modelo} modelo {self.especialista} especialista."


class TypeToolsEnum(Enum):
    JURISPRUDENCIA = Tools("JURISPRUDENCIA", "GPT-4-Turbo", "")
    ADMINISTRATIVA = Tools("ADMINISTRATIVA", "GPT-4-Turbo", "")
    SUMARIZACAO = Tools("SUMARIZACAO", "GPT-4-Turbo", "")
    NORMA = Tools("NORMA", "GPT-4-Turbo", "")
    RESUMOFOCADODOCUMENTOS = Tools("RESUMOFOCADODOCUMENTOS", "GPT-4-Turbo", "")
    PERFISETCU = Tools("PERFISETCU", "GPT-4-Turbo", "")
    AGP_RUDI = Tools("AGP_RUDI", MODELO_PADRAO, "")
    AGP_CONECTA = Tools("AGP_CONECTA", MODELO_PADRAO, "")

    @staticmethod
    def get_tool(name_tools):
        try:
            return TypeToolsEnum[name_tools].value
        except AttributeError:
            raise ValueError(f"Invalid Tools: {name_tools}")
