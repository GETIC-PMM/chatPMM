class TicException(Exception):
    """
    Exceção personalizada para erros relacionados ao agente TIC
    """

    @classmethod
    def from_string(cls, mensagem: str = None):
        """
        Cria uma TIC a partir de uma mensagem de erro.
        """
        if mensagem is None:
            mensagem = "None"
        return cls(mensagem)
