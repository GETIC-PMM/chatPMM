from dataclasses import dataclass

import fitz


@dataclass
class DimensoesImagem:
    """Representa as dimensões calculadas para inserção da imagem"""

    x0: float
    y0: float
    x1: float
    y1: float

    def para_rect(self) -> fitz.Rect:
        """Converte para fitz.Rect"""
        return fitz.Rect(self.x0, self.y0, self.x1, self.y1)
