import logging
from typing import Any, Dict, List, Optional, Tuple

import fitz
from langchain_core.language_models import BaseChatModel

from src.util.pdf_extrator_pagina.extrator_bloco_imagem import ExtratorBlocoImagem
from src.util.pdf_extrator_pagina.extrator_bloco_texto import ExtratorBlocoTexto
from src.util.pdf_extrator_pagina.modelo_auxiliar.resultado_extracao_bloco_conteudo import (
    ResultadoExtracaoBlocoConteudo,
)
from src.util.pdf_extrator_pagina.store_cached_imagem import StoreCachedImagem

logger = logging.getLogger(__name__)


class ExtratorConteudoPaginaPDF:
    """Extrator de conteúdo de páginas PDF com leitura híbrida.

    Somente submete ao LLM às imagens encontradas na página.
    O texto é extraído diretamente do PDF.

    Realiza a extração de forma estruturada, mantendo a ordem dos elementos (texto e imagens).
    O texto inferido das imagens é envolvido entre as tags, exemplo:
        Texto
        <imagem_interpretada> ... </imagem_interpretada>.
        Texto
        Texto
        <imagem_interpretada> ... </imagem_interpretada>.

    A princípio, o extrator lida com dois tipos de blocos:
        - Texto
        - Imagem
        - Outros tipos podem ser adicionados conforme a necessidade. (vetoriais, gráficos, tabelas, etc.)

    Obs.: A heurística de extração de imagem: com base no tamanho que a imagem ocupa no layout pode ser definida.

    Args:
        cliente_llm: Cliente LLM para inferência de imagens (pode ser Modelos da Fábrica ou genai.Client.)
        metadados: Metadados da página
        prompt: Prompt opcional para inferência
        min_height_imagem: Altura mínima da imagem para ser considerada (em pixels)
        min_width_imagem: Largura mínima da imagem para ser considerada (em pixels)
        min_area_imagem: Área mínima da imagem para ser considerada (em pixels quadrados)
        extrair_somente_hashid: Se True, o conteúdo retornado para blocos de imagem será somente o hashid
        container_para_upload: Se passado, as imagens inferidas serão armazenadas nesse container do Azure Blob Storage
        is_retornar_blocos_sem_sucesso: Se True, o conteúdo retornado para blocos que tem sucesso como falso.
    """

    def __init__(
        self,
        cliente_llm: BaseChatModel,
        metadados: Dict[str, Any],
        prompt: Optional[str] = None,
        min_height_imagem: int = 80,
        min_width_imagem: int = 80,
        min_area_imagem: int = 1_500,
        extrair_somente_hashid: bool = False,
        store_imagens_inferidas: StoreCachedImagem = None,
        container_para_upload: str = None,
        is_retornar_blocos_sem_sucesso: bool = False,
    ):
        self.cliente_llm = cliente_llm
        self.metadados = metadados
        self.prompt = prompt
        self.extrator_texto = ExtratorBlocoTexto()
        self.extrator_imagem = ExtratorBlocoImagem(
            cliente_llm,
            metadados,
            prompt,
            min_height_imagem,
            min_width_imagem,
            min_area_imagem,
            extrair_somente_hashid,
            store_imagens_inferidas,
            container_para_upload,
        )
        self.is_retornar_blocos_sem_sucesso = is_retornar_blocos_sem_sucesso

    async def extrair_conteudo_estruturado(self, bytes_pdf: bytes) -> str:
        """
        Extrai o conteúdo textual de uma página PDF de forma estruturada,
        mantendo a ordem dos elementos (texto e imagens).
        O texto inferido das imagens é envolvido entre as tags:

        <imagem_interpretada></imagem_interpretada>.

        Args:
            bytes_pdf: Bytes do PDF (uma única página)

        Returns:
            str: Texto extraído + imagens interpretadas entre tags na ordem correta
        """
        try:
            with fitz.open(stream=bytes_pdf, filetype="pdf") as pdf:
                if len(pdf) == 0:
                    logger.warning("PDF vazio recebido")
                    return ""

                pagina = pdf[0]

                blocos = self._extrair_blocos_com_seguranca_com_ordenacao_bbox(pagina)

                if blocos is None:
                    logger.warning("Fallback para extração de texto simples")
                    return pagina.get_text()

                resultados = await self._processar_blocos(blocos, pdf)

                return self._construir_conteudo_final(resultados)

        except Exception as e:
            logger.error(f"Erro crítico ao processar PDF: {e}")
            return f"[Erro ao processar documento: {str(e)}]"

    def _extrair_blocos_com_seguranca_com_ordenacao_bbox(
        self, pagina: fitz.Page
    ) -> Optional[List[Dict[str, Any]]]:
        """Extrai blocos da página de forma segura, observando bbox para ordenação visual"""
        try:
            dicionario_pagina = pagina.get_text("dict")
            blocos = dicionario_pagina.get("blocks", [])

            if not blocos:
                return []

            # ordenaçã visual obedecendo o layout do bbox:
            # 1. b['bbox'][1] é o y0 (topo do bloco), ordeno de cima para baixo.
            # 2. b['bbox'][0] é o x0 (esquerda do bloco), desempate (esquerda para direita).
            blocos_ordenados = sorted(
                blocos, key=lambda b: (b["bbox"][1], b["bbox"][0])
            )
            return blocos_ordenados

        except Exception as e:
            logger.error(f"Erro ao extrair blocos da página: {e}")
            return None

    async def _processar_blocos(
        self, blocos: List[Dict[str, Any]], pdf: fitz.Document
    ) -> List[ResultadoExtracaoBlocoConteudo]:
        """Processa todos os blocos da página


        OBS.: Foram implementados dois TIPO DE BLOCOS, até o presente momento, visando atender necessidade específica:
            - Tipo 0 = Texto
            - Tipo 1 = Imagem
            - ADICIONE MAIS TIPOS CONFORME A NECESSIDADE, OS IMPLEMENTE NA CLASSE e realize a submissão ao LLM
              (ex.: tabelas, gráficos, vetoriais, etc.)
        """
        resultados = []

        for indice_bloco, bloco in enumerate(blocos):
            try:
                tipo_bloco = bloco.get("type")

                # tipo 0 = Texto
                if tipo_bloco == 0:
                    resultado = self.extrator_texto.extrair(bloco, indice_bloco)
                    if resultado.conteudo.strip():
                        resultados.append(resultado)

                # tipo 1 = Imagem
                elif tipo_bloco == 1:
                    resultado = await self.extrator_imagem.extrair(
                        bloco, pdf, indice_bloco
                    )
                    resultados.append(resultado)
                else:
                    logger.warning(
                        f"Tipo de bloco desconhecido: {tipo_bloco} no índice {indice_bloco}"
                    )

            except Exception as e:
                logger.error(f"Erro ao processar bloco {indice_bloco}: {e}")
                resultados.append(
                    ResultadoExtracaoBlocoConteudo(
                        conteudo=f"[Erro no bloco {indice_bloco}]",
                        tipo_bloco="desconhecido",
                        indice_bloco=indice_bloco,
                        sucesso=False,
                        mensagem_erro=str(e),
                    )
                )

        return resultados

    def _construir_conteudo_final(
        self, resultados: List[ResultadoExtracaoBlocoConteudo]
    ) -> Tuple[str, str]:
        """Monta o conteúdo final com as tags apropriadas"""
        partes_conteudo = []

        hashids_imagens = []
        for resultado in resultados:
            # se não for para retornar blocos sem sucesso, ignoro blocos que tem sucesso como falso
            if not self.is_retornar_blocos_sem_sucesso and not resultado.sucesso:
                logger.info(
                    f"EXTRATOR Ignorando bloco {resultado.indice_bloco} com sucesso=False no conteúdo a ser retornado."
                )
                continue

            if resultado.tipo_bloco == "texto":
                partes_conteudo.append(resultado.conteudo)

            elif resultado.tipo_bloco == "imagem":
                partes_conteudo.append(
                    f"<imagem_interpretada>{resultado.conteudo}</imagem_interpretada>"
                )
                if resultado.hashid_imagem:
                    hashids_imagens.append(resultado.hashid_imagem)

        return "\n".join(partes_conteudo).strip(), hashids_imagens
