import asyncio
from typing import Any, Dict, List, Optional

import fitz
import pytest
from langchain_core.language_models import BaseChatModel

from src.util.pdf_extrator_pagina.extrator_conteudo_pagina_pdf import (
    ExtratorConteudoPaginaPDF,
)
from src.util.pdf_extrator_pagina.modelo_auxiliar.resultado_extracao_bloco_conteudo import (
    ResultadoExtracaoBlocoConteudo,
)


class ModeloChatFalso(BaseChatModel):
    """Modelo de chat falso apenas para satisfazer a dependência de tipo."""

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        raise NotImplementedError

    @property
    def _llm_type(self) -> str:
        return "modelo-falso"


class ExtratorTextoFalso:
    """Dublê de teste para extrator de texto."""

    def __init__(
        self, resultados: Optional[List[ResultadoExtracaoBlocoConteudo]] = None
    ):
        self.resultados = resultados or []
        self.blocos_recebidos: List[Dict[str, Any]] = []

    def extrair(
        self, bloco: Dict[str, Any], indice_bloco: int
    ) -> ResultadoExtracaoBlocoConteudo:
        self.blocos_recebidos.append(bloco)
        if self.resultados:
            return self.resultados.pop(0)
        return ResultadoExtracaoBlocoConteudo(
            conteudo="conteudo-texto",
            tipo_bloco="texto",
            indice_bloco=indice_bloco,
            sucesso=True,
            mensagem_erro=None,
        )


class ExtratorImagemFalso:
    """Dublê de teste para extrator de imagem."""

    def __init__(
        self, resultados: Optional[List[ResultadoExtracaoBlocoConteudo]] = None
    ):
        self.resultados = resultados or []
        self.chamadas: List[Dict[str, Any]] = []

    async def extrair(
        self, bloco: Dict[str, Any], pdf: fitz.Document, indice_bloco: int
    ) -> ResultadoExtracaoBlocoConteudo:
        self.chamadas.append({"bloco": bloco, "indice": indice_bloco})
        if self.resultados:
            return self.resultados.pop(0)
        return ResultadoExtracaoBlocoConteudo(
            conteudo="conteudo-imagem",
            tipo_bloco="imagem",
            indice_bloco=indice_bloco,
            sucesso=True,
            mensagem_erro=None,
        )


@pytest.fixture
def modelo_chat_falso() -> BaseChatModel:
    return ModeloChatFalso()


@pytest.fixture
def metadados_falsos() -> Dict[str, Any]:
    return {"chave": "valor"}


async def _executar_extracao(
    extrator: ExtratorConteudoPaginaPDF, bytes_pdf: bytes
) -> str:
    """Auxiliar para executar método assíncrono dentro dos testes."""

    return await extrator.extrair_conteudo_estruturado(bytes_pdf)


def teste_extrair_conteudo_estruturado_pdf_vazio(
    modelo_chat_falso: BaseChatModel,
    metadados_falsos: Dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verifica se, ao receber um PDF vazio, o método retorna string vazia."""

    extrator = ExtratorConteudoPaginaPDF(modelo_chat_falso, metadados_falsos)

    class DocumentoVazioFalso:
        def __len__(self) -> int:
            return 0

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_val, exc_tb):
            return False

    def abrir_pdf_falso(stream: bytes, filetype: str) -> DocumentoVazioFalso:
        return DocumentoVazioFalso()

    monkeypatch.setattr(
        "src.util.pdf_extrator_pagina.extrator_conteudo_pagina_pdf.fitz.open",
        abrir_pdf_falso,
    )

    resultado = asyncio.run(_executar_extracao(extrator, b"qualquer-coisa"))

    assert resultado == ""


def teste_extrair_conteudo_estruturado_fallback_texto_simples(
    modelo_chat_falso: BaseChatModel,
    metadados_falsos: Dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Garante que, ao falhar na extração de blocos, o método usa get_text da página."""

    extrator = ExtratorConteudoPaginaPDF(modelo_chat_falso, metadados_falsos)

    class PaginaFalsa:
        def get_text(self, tipo: str | None = None) -> str:
            return "texto-simples"

    class DocumentoFalso:
        def __len__(self) -> int:
            return 1

        def __getitem__(self, idx: int) -> PaginaFalsa:
            return PaginaFalsa()

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_val, exc_tb):
            return False

    def abrir_pdf_falso(stream: bytes, filetype: str) -> DocumentoFalso:
        return DocumentoFalso()

    async def extrair_blocos_nulo(self, pagina: fitz.Page):
        return None

    monkeypatch.setattr(
        "src.util.pdf_extrator_pagina.extrator_conteudo_pagina_pdf.fitz.open",
        abrir_pdf_falso,
    )
    monkeypatch.setattr(
        ExtratorConteudoPaginaPDF,
        "_extrair_blocos_com_seguranca_com_ordenacao_bbox",
        lambda self, pagina: None,
    )

    resultado = asyncio.run(_executar_extracao(extrator, b"qualquer-coisa"))

    assert resultado == "texto-simples"


# def teste_processar_blocos_apenas_texto(
#     modelo_chat_falso: BaseChatModel,
#     metadados_falsos: Dict[str, Any],
#     monkeypatch: pytest.MonkeyPatch,
# ) -> None:
#     """Valida processamento de blocos apenas de texto e construção do conteúdo final."""

#     extrator = ExtratorConteudoPaginaPDF(modelo_chat_falso, metadados_falsos)

#     extrator.extrator_texto = ExtratorTextoFalso(
#         resultados=[
#             ResultadoExtracaoBlocoConteudo(
#                 conteudo="linha-1",
#                 tipo_bloco="texto",
#                 indice_bloco=0,
#                 sucesso=True,
#                 mensagem_erro=None,
#             ),
#             ResultadoExtracaoBlocoConteudo(
#                 conteudo="linha-2",
#                 tipo_bloco="texto",
#                 indice_bloco=1,
#                 sucesso=True,
#                 mensagem_erro=None,
#             ),
#         ]
#     )

#     blocos = [
#         {"type": 0, "bbox": [0, 0, 10, 10]},
#         {"type": 0, "bbox": [0, 15, 10, 25]},
#     ]

#     class DocumentoVazioFalso:
#         pass

#     resultados = asyncio.run(extrator._processar_blocos(blocos, DocumentoVazioFalso()))

#     conteudo_final = extrator._construir_conteudo_final(resultados)

#     assert conteudo_final == "linha-1\nlinha-2"


# def teste_processar_blocos_apenas_imagens(
#     modelo_chat_falso: BaseChatModel, metadados_falsos: Dict[str, Any]
# ) -> None:
#     """Garante que blocos apenas de imagem são envolvidos pelas tags de imagem interpretada."""

#     extrator = ExtratorConteudoPaginaPDF(modelo_chat_falso, metadados_falsos)

#     extrator.extrator_imagem = ExtratorImagemFalso(
#         resultados=[
#             ResultadoExtracaoBlocoConteudo(
#                 conteudo="descricao-imagem-1",
#                 tipo_bloco="imagem",
#                 indice_bloco=0,
#                 sucesso=True,
#                 mensagem_erro=None,
#             ),
#             ResultadoExtracaoBlocoConteudo(
#                 conteudo="descricao-imagem-2",
#                 tipo_bloco="imagem",
#                 indice_bloco=1,
#                 sucesso=True,
#                 mensagem_erro=None,
#             ),
#         ]
#     )

#     blocos = [
#         {"type": 1, "bbox": [0, 0, 10, 10]},
#         {"type": 1, "bbox": [0, 15, 10, 25]},
#     ]

#     class DocumentoVazioFalso:
#         pass

#     resultados = asyncio.run(extrator._processar_blocos(blocos, DocumentoVazioFalso()))

#     conteudo_final = extrator._construir_conteudo_final(resultados)

#     assert (
#         conteudo_final
#         == "<imagem_interpretada>descricao-imagem-1</imagem_interpretada>\n<imagem_interpretada>descricao-imagem-2</imagem_interpretada>"
#     )


# def teste_processar_blocos_texto_e_imagem(
#     modelo_chat_falso: BaseChatModel,
#     metadados_falsos: Dict[str, Any],
#     monkeypatch: pytest.MonkeyPatch,
# ) -> None:
#     """Verifica se a ordem entre blocos de texto e de imagem é mantida no conteúdo final."""

#     extrator = ExtratorConteudoPaginaPDF(modelo_chat_falso, metadados_falsos)

#     extrator.extrator_texto = ExtratorTextoFalso(
#         resultados=[
#             ResultadoExtracaoBlocoConteudo(
#                 conteudo="antes-da-imagem",
#                 tipo_bloco="texto",
#                 indice_bloco=0,
#                 sucesso=True,
#                 mensagem_erro=None,
#             ),
#             ResultadoExtracaoBlocoConteudo(
#                 conteudo="depois-da-imagem",
#                 tipo_bloco="texto",
#                 indice_bloco=2,
#                 sucesso=True,
#                 mensagem_erro=None,
#             ),
#         ]
#     )

#     extrator.extrator_imagem = ExtratorImagemFalso(
#         resultados=[
#             ResultadoExtracaoBlocoConteudo(
#                 conteudo="imagem-central",
#                 tipo_bloco="imagem",
#                 indice_bloco=1,
#                 sucesso=True,
#                 mensagem_erro=None,
#             )
#         ]
#     )

#     blocos = [
#         {"type": 0, "bbox": [0, 0, 10, 10]},
#         {"type": 1, "bbox": [0, 12, 10, 22]},
#         {"type": 0, "bbox": [0, 24, 10, 34]},
#     ]

#     class DocumentoVazioFalso:
#         pass

#     resultados = asyncio.run(extrator._processar_blocos(blocos, DocumentoVazioFalso()))

#     conteudo_final = extrator._construir_conteudo_final(resultados)

#     assert (
#         conteudo_final
#         == "antes-da-imagem\n<imagem_interpretada>imagem-central</imagem_interpretada>\ndepois-da-imagem"
#     )


def teste_extrair_blocos_com_ordenacao_visual(
    modelo_chat_falso: BaseChatModel,
    metadados_falsos: Dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Garante que os blocos são ordenados respeitando coordenadas do bbox (y, depois x)."""

    extrator = ExtratorConteudoPaginaPDF(modelo_chat_falso, metadados_falsos)

    class PaginaFalsa:
        def get_text(self, tipo: str) -> Dict[str, Any]:
            return {
                "blocks": [
                    {"bbox": [50, 100, 60, 110], "type": 0},  # segunda linha, meio
                    {"bbox": [10, 10, 20, 20], "type": 0},  # primeira linha, esquerda
                    {"bbox": [30, 10, 40, 20], "type": 0},  # primeira linha, meio
                ]
            }

    blocos_ordenados = extrator._extrair_blocos_com_seguranca_com_ordenacao_bbox(
        PaginaFalsa()
    )

    assert blocos_ordenados is not None
    assert [b["bbox"] for b in blocos_ordenados] == [
        [10, 10, 20, 20],
        [30, 10, 40, 20],
        [50, 100, 60, 110],
    ]
