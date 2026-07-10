class ClimaException(Exception):
    """
    Exceção personalizada para erros relacionados ao agente CLIMA
    """

    @classmethod
    def from_string(cls, mensagem: str = None):
        """
        Cria uma ClimaException a partir de uma mensagem de erro.
        """
        if mensagem is None:
            mensagem = "None"
        return cls(mensagem)
