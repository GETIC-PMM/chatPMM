from typing import List


class Bcolors:
    HEADER = "\033[95m"
    OKBLUE = "\033[94m"
    OKCYAN = "\033[96m"
    OKGREEN = "\033[92m"
    OKPINK = "\033[95m"
    WARNING = "\033[93m"
    FAIL = "\033[91m"
    ENDC = "\033[0m"
    BOLD = "\033[1m"
    UNDERLINE = "\033[4m"

    @staticmethod
    def print_color(color: str, message: str):
        print(color + message + Bcolors.ENDC)

    @staticmethod
    def print_bold_color(color: str, message: str):
        print(Bcolors.BOLD + color + message + Bcolors.ENDC)

    @staticmethod
    def print_bold_blue(message: str):
        print(Bcolors.BOLD + Bcolors.OKBLUE + message + Bcolors.ENDC)

    @staticmethod
    def print_bold_green(message: str):
        print(Bcolors.BOLD + Bcolors.OKGREEN + message + Bcolors.ENDC)

    @staticmethod
    def print_bold_red(message: str):
        print(Bcolors.BOLD + Bcolors.FAIL + message + Bcolors.ENDC)

    @staticmethod
    def print_bold_pink(message: str):
        print(Bcolors.BOLD + Bcolors.OKPINK + message + Bcolors.ENDC)


def get_ministros() -> List[str]:
    ministros = []
    # ativos
    ministros.append("ANTONIO ANASTASIA")
    ministros.append("AROLDO CEDRAZ")
    ministros.append("AUGUSTO NARDES")
    ministros.append("AUGUSTO SHERMAN")
    ministros.append("BENJAMIN ZYMLER")
    ministros.append("BRUNO DANTAS")
    ministros.append("JHONATAN DE JESUS")
    ministros.append("JORGE OLIVEIRA")
    ministros.append("MARCOS BEMQUERER")
    ministros.append("VITAL DO RÊGO")
    ministros.append("WALTON ALENCAR RODRIGUES")
    ministros.append("WEDER DE OLIVEIRA")
    # inativos
    ministros.append("ADHEMAR PALADINI GHISI")
    ministros.append("ADYLSON MOTTA")
    ministros.append("ANA ARRAES")
    ministros.append("ANDRÉ DE CARVALHO")
    ministros.append("GUILHERME PALMEIRA")
    ministros.append("HUMBERTO GUIMARÃES SOUTO")
    ministros.append("IRAM SARAIVA")
    ministros.append("JOSÉ JORGE")
    ministros.append("JOSÉ MUCIO MONTEIRO")
    ministros.append("LINCOLN MAGALHÃES DA ROCHA")
    ministros.append("MARCOS VINICIOS VILAÇA")
    ministros.append("OCTÁVIO GALLOTTI")
    ministros.append("RAIMUNDO CARREIRO")
    ministros.append("UBIRATAN AGUIAR")
    ministros.append("VALMIR CAMPELO")

    return ministros


def get_ministros_as_string() -> str:
    return ", ".join(get_ministros())
