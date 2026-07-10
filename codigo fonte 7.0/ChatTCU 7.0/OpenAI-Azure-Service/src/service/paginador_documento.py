class PaginadorDocumento:
    def __init__(self, qtd_caracteres_pagina: int):
        self.qtd_caracteres_pagina = qtd_caracteres_pagina

    def paginar(self, texto: str) -> list[str]:
        """
        Recebe um texto e o divide em páginas, respeitando o limite de caracteres por página.
        Uma folha A4 tem em média 2000 caracteres, considerando espaços e quebras de linha.

        Args:
            texto (str): O texto a ser paginado.

        Returns:
            list[str]: Uma lista de strings, onde cada string representa uma página.
        """
        return [
            texto[i : i + self.qtd_caracteres_pagina]
            for i in range(0, len(texto), self.qtd_caracteres_pagina)
        ]
