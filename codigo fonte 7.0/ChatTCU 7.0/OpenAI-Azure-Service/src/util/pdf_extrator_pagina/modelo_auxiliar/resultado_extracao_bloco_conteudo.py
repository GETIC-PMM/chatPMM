from dataclasses import dataclass
from typing import Optional


@dataclass
class ResultadoExtracaoBlocoConteudo:
    """Resultado da extração de um bloco (texto ou imagem)"""

    conteudo: str
    # 'texto' ou 'imagem'
    tipo_bloco: str
    indice_bloco: int
    sucesso: bool = True
    mensagem_erro: Optional[str] = None
    hashid_imagem: Optional[str] = None
