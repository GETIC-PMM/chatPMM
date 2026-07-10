import asyncio
import base64
import io
import logging
import traceback
from time import perf_counter
from typing import Any, Dict, List, Optional, Tuple

import fitz
from google import genai
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser

from src.core.tools.pdf_processing_async import (
    _generate_async_text_from_pdf_image_context,
)
from src.exceptions import BusinessException
from src.infrastructure.azure_blob.azure_blob import AzureBlob
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.util import hash_util
from src.util.pdf_extrator_pagina.modelo_auxiliar.dimensoes_imagem import (
    DimensoesImagem,
)
from src.util.pdf_extrator_pagina.modelo_auxiliar.resultado_extracao_bloco_conteudo import (
    ResultadoExtracaoBlocoConteudo,
)
from src.util.pdf_extrator_pagina.store_cached_imagem import StoreCachedImagem

logger = logging.getLogger(__name__)


class ExtratorBlocoImagem:
    """Extrator de conteúdo de blocos de imagem"""

    LARGURA_A4 = 595
    ALTURA_A4 = 842
    MARGEM_PADRAO = 50

    def __init__(
        self,
        cliente_llm: BaseChatModel,
        metadados: Dict[str, Any],
        prompt: str = "Descreva o conteúdo desta imagem em detalhes.",
        # heurística de tamanho mínimo para considerar a imagem relevante
        min_height_imagem: int = 80,
        min_width_imagem: int = 80,
        min_area_imagem: int = 1_500,
        extrair_somente_hashid: bool = False,
        store_imagens_inferidas: StoreCachedImagem = None,
        container_para_upload: str = None,
    ):
        """
        Inicializa o extrator de imagens.

        Args:
            cliente_llm: Cliente para inferência (ex: Google GenAI)
            metadados: Metadados da página
            prompt: Prompt opcional para inferência
        """
        self.cliente_llm = cliente_llm
        self.metadados = metadados
        self.prompt = prompt
        self.min_height_imagem = min_height_imagem
        self.min_width_imagem = min_width_imagem
        self.min_area_imagem = min_area_imagem
        self.extrair_somente_hashid = extrair_somente_hashid
        self.store_imagens_inferidas = store_imagens_inferidas
        self.container_para_upload = container_para_upload

        if container_para_upload:
            logger.info(
                f"EXTRATOR configurado para upload de imagens inferidas em blob: container {container_para_upload}"
            )
            self.is_to_upload = True
        else:
            logger.info(
                "EXTRATOR NÃO configurado, imagens inferidas não serão armazenadas em blob"
            )
            self.is_to_upload = False

    async def extrair(
        self, bloco: Dict[str, Any], pdf: fitz.Document, indice_bloco: int
    ) -> ResultadoExtracaoBlocoConteudo:
        """
        Processa uma imagem de um bloco, extraindo e inferindo seu conteúdo.

        Args:
            bloco: Dicionário contendo informações do bloco de imagem
            pdf: Documento PDF
            indice_bloco: Índice do bloco (para logging)

        Returns:
            ResultadoExtracaoBlocoConteudo com o texto inferido da imagem
        """
        try:
            if not self.deve_inferir_imagem_pelo_tamanho_layout(bloco, pdf):
                return ResultadoExtracaoBlocoConteudo(
                    conteudo="[Imagem ignorada por heurística]",
                    tipo_bloco="imagem",
                    indice_bloco=indice_bloco,
                    sucesso=False,
                )

            tipo_imagem_marcacao = self.image_bloco_eh_inline_ou_xobject(bloco)

            bytes_imagem = None
            if tipo_imagem_marcacao == "inline":
                bytes_imagem = bloco.get("image")
                if not isinstance(bytes_imagem, (bytes, bytearray)):
                    return ResultadoExtracaoBlocoConteudo(
                        conteudo="[Imagem inline inválida]",
                        tipo_bloco="imagem",
                        indice_bloco=indice_bloco,
                        sucesso=False,
                        mensagem_erro="Bytes da imagem inline inválidos",
                    )

            elif tipo_imagem_marcacao == "xobject":
                xref = self._extrair_xref_imagem(bloco)
                if xref is None:
                    return ResultadoExtracaoBlocoConteudo(
                        conteudo="[Imagem sem referência válida]",
                        tipo_bloco="imagem",
                        indice_bloco=indice_bloco,
                        sucesso=False,
                        mensagem_erro="xref não encontrado",
                    )
                bytes_imagem = self._extrair_bytes_imagem_por_xref(
                    pdf, xref, indice_bloco
                )

            if bytes_imagem is None:
                return ResultadoExtracaoBlocoConteudo(
                    conteudo="[Erro ao extrair imagem]",
                    tipo_bloco="imagem",
                    indice_bloco=indice_bloco,
                    sucesso=False,
                    mensagem_erro="Falha ao extrair bytes",
                )

            tentativa = 1
            while tentativa <= 3:
                try:
                    texto_inferido, hashid_imagem = await self._executar_inferencia(
                        bytes_imagem, indice_bloco, self.extrair_somente_hashid
                    )

                    # se inferiu a imagem e tem texto, faz upload para blob se configurado
                    if self.is_to_upload and texto_inferido and len(texto_inferido) > 0:
                        await self.realizar_upload_imagem(
                            hash_imagem=hashid_imagem, bytes_imagem=bytes_imagem
                        )

                    break
                except BusinessException as be:
                    logger.error(f"Erro de negócio: {indice_bloco}: {be}")
                    return ResultadoExtracaoBlocoConteudo(
                        conteudo=f"[Erro Negocial: {str(be)}]",
                        tipo_bloco="imagem",
                        indice_bloco=indice_bloco,
                        sucesso=False,
                        mensagem_erro=str(be),
                    )

                except Exception as e:
                    logger.error(
                        f"Erro na tentativa {tentativa} ao inferir texto da imagem do bloco {indice_bloco}: {e}"
                    )
                    await asyncio.sleep(5)
                    tentativa += 1
                    if tentativa > 10:
                        return ResultadoExtracaoBlocoConteudo(
                            conteudo=f"[Erro na inferência após 10 tentativas: {str(e)}]",
                            tipo_bloco="imagem",
                            indice_bloco=indice_bloco,
                            sucesso=False,
                            mensagem_erro=str(e),
                        )

            if texto_inferido is None or texto_inferido.strip() == "":
                return ResultadoExtracaoBlocoConteudo(
                    conteudo="[Erro na inferência da imagem]",
                    tipo_bloco="imagem",
                    indice_bloco=indice_bloco,
                    sucesso=False,
                    mensagem_erro="Texto inferido é None",
                )

            return ResultadoExtracaoBlocoConteudo(
                conteudo=texto_inferido,
                tipo_bloco="imagem",
                indice_bloco=indice_bloco,
                sucesso=True,
                hashid_imagem=hashid_imagem,
            )

        except Exception as e:
            logger.error(f"Erro geral ao processar imagem do bloco {indice_bloco}: {e}")
            return ResultadoExtracaoBlocoConteudo(
                conteudo=f"[Erro ao processar imagem: {str(e)}]",
                tipo_bloco="imagem",
                indice_bloco=indice_bloco,
                sucesso=False,
                mensagem_erro=str(e),
            )

    def deve_inferir_imagem_pelo_tamanho_layout(
        self,
        bloco: Dict[str, Any],
        pdf: fitz.Document,
    ) -> bool:
        """
        Decide se um bloco de imagem deve ser enviado para inferência.
        Assume que bloco["type"] == 1 já foi validado externamente.
        Aceita imagens que tenham width OU height >= min_px.

        Atenção.:
        Quando você usa page.get_text("dict") e itera sobre os blocos,
        os blocos de imagem terão block['type'] == 1 e conterão o xref na chave image
        """

        # só indica que exite, mas pode ser inline ou seja, já tá o binário, ver mais adiante
        is_bloco_imagem = bloco.get("image")[0] if bloco.get("image") else None
        if not isinstance(is_bloco_imagem, int) or is_bloco_imagem < 0:
            return False

        width = 0
        height = 0

        # As dimensões já estão no bloco
        width = bloco.get("width", 0)
        height = bloco.get("height", 0)

        # valida dimensão
        if width < self.min_width_imagem and height < self.min_height_imagem:
            return False

        # validação de área ocupada no layout
        bbox = bloco.get("bbox")
        if not bbox or len(bbox) != 4:
            return False

        x0, y0, x1, y1 = bbox
        area = (x1 - x0) * (y1 - y0)

        if area < self.min_area_imagem:
            logger.debug(
                f"Bloco {bloco.get('number', 0)} rejeitado: área muito pequena "
                f"(area={area:.0f}, min={self.min_area_imagem})"
            )
            return False

        logger.info(
            f"Bloco {bloco.get('number', 0)} ACEITO para inferência: {width}x{height}px, "
            f"área={area:.0f}"
        )
        return True

    @staticmethod
    def image_bloco_eh_inline_ou_xobject(bloco) -> str:
        """
        Retorna:
        - 'xobject' → imagem referenciada por xref (XObject)
        - 'inline'  → imagem embutida (bytes diretos)
        - 'none'    → bloco não é imagem ou formato desconhecido
        """

        img = bloco.get("image")
        if isinstance(img, dict) and "xref" in img:
            return "xobject"

        if isinstance(img, (bytes, bytearray)):
            return "inline"

        return "none"

    @staticmethod
    def _extrair_xref_imagem(bloco):
        """Extrai o xref da imagem do bloco quando xobject"""
        return bloco.get("image").get("xref") if bloco.get("image") else None

    @staticmethod
    def _extrair_bytes_imagem_por_xref(
        pdf: fitz.Document, xref: int, indice_bloco: int
    ) -> Optional[bytes]:
        """Extrai os bytes da imagem do PDF"""
        try:
            # Para imagens inline, onde o byte tá no 'image', (xref=0), o PyMuPDF retorna os bytes diretamente
            # na chamada a extract_image, mesmo que o xref não seja um objeto real.
            info_imagem = pdf.extract_image(xref)
            bytes_imagem = info_imagem.get("image")

            if not bytes_imagem:
                logger.warning(
                    f"Imagem vazia extraída do bloco {indice_bloco} (xref={xref})"
                )
                return None

            return bytes_imagem

        except Exception as e:
            logger.error(f"Erro ao extrair bytes da imagem (xref={xref}): {e}")
            return None

    async def _executar_inferencia(
        self,
        bytes_imagem: bytes,
        indice_bloco: int,
        _extrair_somente_hashid: bool = False,
    ) -> Tuple[str, str]:
        """Prepara a inferência da imagem, criar um arquivo temporário para submissao de fluxo existentes"""

        inicio_tempo = perf_counter()
        pdf_temporario = None
        try:
            pdf_temporario = self._criar_pdf_temporario_com_imagem(
                bytes_imagem, indice_bloco
            )

            # pegar aqui o hashid da imagem pelo bytes dela
            hashid_imagem = hash_util.sha256_bytes(bytes_imagem)
            if hashid_imagem and len(hashid_imagem) != 64:
                logger.warning(
                    Bcolors.string_bold_pink(
                        f"Hash da imagem tem tamanho inesperado ({len(hashid_imagem)} caracteres), hash_id: {hashid_imagem}"
                    )
                )
                raise BusinessException(
                    f"Hash da imagem tem tamanho ({len(hashid_imagem)}) inesperado."
                )

            # caso usuário somente queira o hashid da imagem, sem inferir o conteúdo, retorna já aqui para evitar custo
            if _extrair_somente_hashid:
                return (
                    self._normalizar_texto("[SOMENTE HASH]", hashid_imagem),
                    hashid_imagem,
                )

            # verifico na store de controle de imagens se já existe uma inferências para tal
            texto_imagem_jah_inferido = (
                await self.store_imagens_inferidas.get_texto_inferido_by_hash(
                    hashid_imagem
                )
                if self.store_imagens_inferidas
                else None
            )

            if texto_imagem_jah_inferido:
                logger.info(
                    Bcolors.OKBLUE
                    + f"Imagem já inferida anteriormente, reutilizando resultado. hashid: {hashid_imagem}"
                    + Bcolors.ENDC
                )
                return texto_imagem_jah_inferido, hashid_imagem
            else:
                tamanho_imagem_mb = len(bytes_imagem) / (1024 * 1024)
                if tamanho_imagem_mb >= 1.0:
                    # @TODO trabalhar uma lógica para reduzir custo e tempo de inferência
                    # não é o caso dos arquivos atuais, mas pode ser no futuro
                    logger.warning(
                        Bcolors.WARNING
                        + f"Atenção: Imagem do bloco {indice_bloco} é grande "
                        f"({tamanho_imagem_mb:.2f} MB), pode impactar custo e tempo de inferência."
                        + Bcolors.ENDC
                    )
                logger.info(
                    Bcolors.OKPINK
                    + f"Iniciando inferência da imagem do bloco {indice_bloco} TAMANHO IMAGEM: "
                    f"({tamanho_imagem_mb:.2f} MB)" + Bcolors.ENDC
                )

                if isinstance(self.cliente_llm, genai.Client):
                    # fluxo terceirizado para o extrator de página PDF inteira (genai.Client dependente)
                    bytes_pdf = pdf_temporario.write()
                    doc = await _generate_async_text_from_pdf_image_context(
                        self.cliente_llm, bytes_pdf, self.metadados, self.prompt
                    )
                    if hasattr(doc, "page_content"):
                        texto_inferido = self._normalizar_texto(
                            doc.page_content, hashid_imagem
                        )
                        if self.store_imagens_inferidas:
                            await self.store_imagens_inferidas.upsert_controle_imagem_somente_inferencia(
                                hashid=hashid_imagem, texto_inferido=texto_inferido
                            )
                        return texto_inferido, hashid_imagem
                    else:
                        raise ValueError(
                            "Documento retornado não possui atributo 'page_content'"
                        )

                else:
                    # fluxo utilizando diretamente o cliente LLM oriundo da Factory centralizada
                    imagem_base64 = base64.b64encode(bytes_imagem).decode("utf-8")
                    try:
                        response = await self.cliente_llm.ainvoke(
                            [
                                SystemMessage(content=self.prompt),
                                HumanMessage(
                                    content=[
                                        {
                                            "type": "image_url",
                                            "image_url": {
                                                "url": f"data:image/jpeg;base64,{imagem_base64}"
                                            },
                                        }
                                    ]
                                ),
                            ]
                        )

                        parser = StrOutputParser()
                        texto = parser.invoke(response)
                        texto_inferido = self._normalizar_texto(texto, hashid_imagem)

                        # adiciona a store de controle de imagens inferidas
                        if self.store_imagens_inferidas:
                            await self.store_imagens_inferidas.upsert_controle_imagem_somente_inferencia(
                                hashid=hashid_imagem, texto_inferido=texto_inferido
                            )
                        return texto_inferido, hashid_imagem

                    except Exception as e:
                        traceback.print_exc()
                        logger.error(
                            f"Erro ao chamar Vertex AI para bloco {indice_bloco}: {e}"
                        )
                        raise

        except Exception as e:
            logger.error(f"Erro na inferência da imagem do bloco {indice_bloco}: {e}")
            return f"[Erro na inferência: {str(e)}]", "ERROR_HASH"
        finally:
            self._fechar_pdf_temporario(pdf_temporario, indice_bloco)
            fim_tempo = perf_counter()
            logger.info(
                Bcolors.OKGREEN
                + f"Tipo de cliente LLM usado: {type(self.cliente_llm)} "
                + f"Inferência da imagem do bloco {indice_bloco} concluída em "
                f"{fim_tempo - inicio_tempo:.3f} segundos" + Bcolors.ENDC
            )

    def _criar_pdf_temporario_com_imagem(
        self, bytes_imagem: bytes, indice_bloco: int
    ) -> fitz.Document:
        pdf_temporario = fitz.open()
        pagina = pdf_temporario.new_page(width=self.LARGURA_A4, height=self.ALTURA_A4)

        rect_imagem = self._calcular_dimensoes_imagem(bytes_imagem, indice_bloco)
        pagina.insert_image(rect_imagem, stream=bytes_imagem)

        return pdf_temporario

    def _calcular_dimensoes_imagem(
        self, bytes_imagem: bytes, indice_bloco: int
    ) -> fitz.Rect:
        try:
            dimensoes = self._obter_dimensoes_imagem_real(bytes_imagem)
            return dimensoes.para_rect()
        except Exception as e:
            logger.warning(
                f"Não foi possível obter dimensões da imagem do bloco {indice_bloco}, "
                f"usando retângulo padrão: {e}"
            )
            return self._obter_rect_padrao()

    def _obter_dimensoes_imagem_real(self, bytes_imagem: bytes) -> DimensoesImagem:
        img_temp = fitz.Pixmap(bytes_imagem)
        largura_imagem = img_temp.width
        altura_imagem = img_temp.height

        largura_maxima = self.LARGURA_A4 - (2 * self.MARGEM_PADRAO)
        altura_maxima = self.ALTURA_A4 - (2 * self.MARGEM_PADRAO)

        escala = min(
            largura_maxima / largura_imagem, altura_maxima / altura_imagem, 1.0
        )

        largura_final = largura_imagem * escala
        altura_final = altura_imagem * escala

        x0 = self.MARGEM_PADRAO
        y0 = self.MARGEM_PADRAO
        x1 = x0 + largura_final
        y1 = y0 + altura_final

        return DimensoesImagem(x0=x0, y0=y0, x1=x1, y1=y1)

    def _obter_rect_padrao(self) -> fitz.Rect:
        return fitz.Rect(
            self.MARGEM_PADRAO,
            self.MARGEM_PADRAO,
            self.LARGURA_A4 - self.MARGEM_PADRAO,
            self.ALTURA_A4 - self.MARGEM_PADRAO,
        )

    def _normalizar_texto(self, texto: str, hashid_imagem) -> str:
        texto_normalizado = " ".join(texto.split())
        return (
            texto_normalizado + f"\n<hashid_imagem>{hashid_imagem}</hashid_imagem>"
            if texto_normalizado.strip()
            else "[Imagem sem conteúdo textual]"
        )

    def _fechar_pdf_temporario(
        self, pdf: Optional[fitz.Document], indice_bloco: int
    ) -> None:
        if pdf:
            try:
                pdf.close()
            except Exception as e:
                logger.warning(
                    f"Falha ao fechar PDF temporário do bloco {indice_bloco}: {e}"
                )

    @staticmethod
    def extrair_imagens_da_pagina(pdf: fitz.Document, pagina: fitz.Page) -> List[bytes]:
        """
        Extrai todas as imagens de uma página PDF, incluindo imagens inline.

        Este método é estático e seguro para uso em concorrência (thread-safe/coroutine-safe),
        pois não depende nem modifica o estado da instância da classe.

        Feito para contabilizar imagens de mneira a atender lugares legados onde a contagem da imagem por get_images() não é
        suficiente, pois esta última não captura imagens inline:
        https://github.com/pymupdf/PyMuPDF/discussions/2759
        https://pymupdf.readthedocs.io/en/latest/page.html#Page.get_images

        Args:
            pdf: O documento PDF do PyMuPDF (fitz.Document), precisa deste pois a extração de imagens por xref
            requer acesso ao documento.
            page: O objeto da página do PyMuPDF (fitz.Page).

        Returns:
            Uma tupla contendo o número de imagens encontradas e uma lista
            com os bytes de cada imagem.
        """
        imagens_encontradas = set()
        try:
            # 1. pega pelo que seria o normal get_images()
            for img_info in pagina.get_images(full=True):
                xref = img_info[0]
                bytes_imagem = ExtratorBlocoImagem._extrair_bytes_imagem_por_xref(
                    pdf,
                    xref,
                    # O índice do bloco não é relevante aqui
                    indice_bloco=-1,
                )
                if bytes_imagem:
                    imagens_encontradas.add(bytes_imagem)

            # 2. extrair imagens inline, que get_images() não capturou
            blocos = (
                ExtratorBlocoImagem._extrair_blocos_com_seguranca_com_ordenacao_bbox(
                    pagina
                )
            )

            # itera buscando por blocos de imagem inline
            for bloco in blocos:
                tipo_imagem_marcacao = (
                    ExtratorBlocoImagem.image_bloco_eh_inline_ou_xobject(bloco)
                )

                # focar apenas em imagens inline, já que XObjects foram tratados
                bytes_imagem = None
                if tipo_imagem_marcacao == "inline":
                    bytes_imagem = bloco.get("image")
                    if bytes_imagem not in imagens_encontradas and isinstance(
                        bytes_imagem, (bytes, bytearray)
                    ):
                        imagens_encontradas.add(bytes_imagem)

            return list(imagens_encontradas)
        except Exception as e:
            logger.error(f"Erro ao extrair imagens da página {pagina.number}: {e}")
            raise e

    @staticmethod
    def _extrair_blocos_com_seguranca_com_ordenacao_bbox(
        pagina: fitz.Page,
    ) -> Optional[List[Dict[str, Any]]]:
        """Extrai blocos da página de forma segura, observando bbox para ordenação visual
        Esse método é uma cópia do método presente em ExtratorConteudoPaginaPDF,
        recriado aqui para evitar dependência circular
        """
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

    async def realizar_upload_imagem(self, hash_imagem, bytes_imagem) -> str:
        Bcolors.print_bold_green(
            f"EXTRATOR Iniciando upload da imagem {hash_imagem} para blob..."
        )
        TENTATIVAS = 7
        cliente_blob = AzureBlob()
        for tentativa in range(1, TENTATIVAS):
            try:
                await cliente_blob.upload_blob_fast(
                    self.container_para_upload, hash_imagem, io.BytesIO(bytes_imagem)
                )
                logger.info(
                    f"EXTRATOR Upload da imagem {hash_imagem} bem-sucedido na tentativa {tentativa}."
                )
                return hash_imagem
            except Exception as erro:
                traceback.print_exc()
                logger.error(
                    Bcolors.string_bold_red(
                        f"EXTRATOR >>ERRO<< na tentativa {tentativa}/{TENTATIVAS} ao fazer upload da imagem {hash_imagem}: {erro}"
                    )
                )
                if tentativa < TENTATIVAS:
                    await asyncio.sleep(5)
                else:
                    logger.error(
                        Bcolors.string_bold_red(
                            f"EXTRATOR Falha no upload da imagem {hash_imagem} após {TENTATIVAS} tentativas."
                        )
                    )
        return None
