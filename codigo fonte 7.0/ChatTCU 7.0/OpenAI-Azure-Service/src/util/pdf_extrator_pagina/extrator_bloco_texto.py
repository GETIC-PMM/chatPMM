import logging
from typing import Any, Dict

from src.util.pdf_extrator_pagina.modelo_auxiliar.resultado_extracao_bloco_conteudo import (
    ResultadoExtracaoBlocoConteudo,
)

logger = logging.getLogger(__name__)


class ExtratorBlocoTexto:
    """Extrator de conteúdo de blocos de texto"""

    @staticmethod
    def extrair(
        bloco: Dict[str, Any], indice_bloco: int
    ) -> ResultadoExtracaoBlocoConteudo:
        """
        Extrai texto de um bloco de texto, tratando estruturas aninhadas.

        Args:
            bloco: Dicionário contendo informações do bloco de texto
            indice_bloco: Índice do bloco (para logging)

        Returns:
            ResultadoExtracaoBlocoConteudo com o texto extraído
        """
        try:
            linhas = bloco.get("lines", [])
            texto_linhas = []

            for linha in linhas:
                if not isinstance(linha, dict):
                    continue

                spans = linha.get("spans", [])
                texto_spans = []

                for span in spans:
                    if not isinstance(span, dict):
                        continue

                    texto = span.get("text", "")
                    if texto:
                        texto_spans.append(texto)

                if texto_spans:
                    linha_texto = " ".join(texto_spans).strip()
                    if linha_texto:
                        texto_linhas.append(linha_texto)

            conteudo = "\n".join(texto_linhas)

            return ResultadoExtracaoBlocoConteudo(
                conteudo=conteudo,
                tipo_bloco="texto",
                indice_bloco=indice_bloco,
                sucesso=True,
            )

        except Exception as e:
            logger.error(f"Erro ao extrair texto do bloco {indice_bloco}: {e}")
            return ResultadoExtracaoBlocoConteudo(
                conteudo="",
                tipo_bloco="texto",
                indice_bloco=indice_bloco,
                sucesso=False,
                mensagem_erro=str(e),
            )
