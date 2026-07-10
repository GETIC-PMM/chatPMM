import io
import os
import unicodedata
from datetime import datetime
from typing import Dict, List

import pandas as pd

from src.core.tools.pdf_processing_async import clean_text
from src.domain.eventos_documento import Evento
from src.infrastructure.cognitive_search.local_file_processor import LocalFileProcessor
from src.infrastructure.lang_graph.dto.vote_request import TipoDocumentoEquivalenteEnum
from src.infrastructure.lang_graph.state.vote_states import DocumentoVoto


def setar_nome_matricula_xlsx_no_state(state, caminho_arquivo_xlsx):
    try:
        with pd.ExcelFile(caminho_arquivo_xlsx, engine="openpyxl") as xls:
            df = pd.read_excel(xls, sheet_name=0, header=None)
        nome_valor = None
        matricula_valor = None
        ano_valor = None

        max_linha = min(15, len(df))
        for row in range(max_linha):
            for col in range(df.shape[1]):
                val = str(df.iloc[row, col]).strip().lower()
                if val == "nome":
                    if col + 1 < df.shape[1]:
                        valor_nome = df.iloc[row, col + 2]
                        if pd.notna(valor_nome) and valor_nome != "":
                            nome_valor = valor_nome
                if val in ("matrícula", "matricula"):
                    if col + 1 < df.shape[1]:
                        valor_mat = df.iloc[row, col + 2]
                        if pd.notna(valor_mat) and valor_mat != "":
                            matricula_valor = valor_mat
                if val == "exercício":
                    if col + 1 < df.shape[1]:
                        valor_ano = df.iloc[row, col + 2]
                        if pd.notna(valor_ano) and valor_ano != "":
                            ano_valor = valor_ano

        if nome_valor:
            state["nome_beneficiario"] = str(nome_valor)
        if matricula_valor:
            state["matricula_beneficiario"] = str(matricula_valor)
        if ano_valor:
            state["ano_exercicio"] = str(ano_valor)
    except Exception as erro:
        raise erro


def normalizar_coluna(col: str):
    """Remover acentos em colunas e converter para minúsculas"""
    if col:
        return (
            unicodedata.normalize("NFKD", col)
            .encode("ascii", "ignore")
            .decode("utf-8")
            .strip()
            .lower()
        )
    else:
        return ""


def normalizar_telefone(telefone: str) -> str:
    if not telefone:
        return ""
    import re

    return re.sub(r"\D", "", telefone)


async def extrair_matricula_nome(arquivo_response):
    chunks = []
    async for chunk in arquivo_response.body_iterator:
        chunks.append(chunk)

    texto = b"".join(chunks).decode(arquivo_response.charset or "utf-8")

    with io.StringIO(texto) as f:
        df = pd.read_csv(f, sep=";", engine="python")

    df.columns = [normalizar_coluna(c) for c in df.columns]

    return df[["matricula", "nome"]].to_dict(orient="records")


def processar_check_list(check_list):
    resultado_processado = []

    for item in check_list:
        if isinstance(item, list):
            if len(item) > 1:
                resultado_processado.append(item[1])
            else:
                resultado_processado.append("")
        else:
            resultado_processado.append(item)

    return resultado_processado


def get_documentos_nao_assinados(
    eventos: List[Evento], unidade_secfinancas: Dict[str, int]
) -> List[int]:
    documentos_assinados_na_unidade = set()

    for evento in eventos:
        if str(evento.cod_unidade_registro) == str(unidade_secfinancas["codigo"]):
            documentos_assinados_na_unidade.add(evento.cod_documento)

    todos_os_documentos = {evento.cod_documento for evento in eventos}
    return list(todos_os_documentos - documentos_assinados_na_unidade)


def is_documentos_assinados(
    eventos: List[Evento], unidade_secfinancas: Dict[str, int]
) -> bool:
    return len(get_documentos_nao_assinados(eventos, unidade_secfinancas)) == 0


async def carregar_arquivo_disco(
    caminho: str,
    codigo: int,
    assunto: str,
    tipo_documento: str,
    numero_ordem_peca: int,
    max_concurrent_pdfs: int = 3,
) -> DocumentoVoto:
    """Carrega um arquivo do disco e retorna um DocumentoVoto com o conteúdo extraído.

    Exemplo:
        doc = await carregar_arquivo_disco(caminho="/tmp/meu_arquivo.pdf",
            codigo="78282487",
            assunto="Relatório de Prestação de Contas",
            tipo_documento="RELATORIO",
            numero_ordem_peca=8,
            max_concurrent_pdfs=3)
    """
    extensao = os.path.splitext(caminho)[1].lstrip(".").lower()
    conteudo_peca = ""

    with open(caminho, "rb") as f:
        documentos = await LocalFileProcessor.load_document(
            temp_file=f,
            filename=assunto or f"documento_{codigo}",
            extensao=extensao,
            versao="v2",
            max_concurrent_requests=max_concurrent_pdfs,
        )

    for doc in documentos or []:
        page_content = getattr(doc, "page_content", None)
        if page_content:
            if conteudo_peca:
                conteudo_peca += "\n"
            conteudo_peca += page_content

    return DocumentoVoto(
        tipo_documento=tipo_documento,
        assunto=assunto,
        data_hora_juntada=datetime.now(),
        quantidade_paginas=0,
        codigo_confidencialidade=0,
        confidencialidade="",
        link_documento="",
        codigo=codigo,
        conteudo_peca=clean_text(conteudo_peca) if conteudo_peca else conteudo_peca,
        numero_ordem_peca=numero_ordem_peca,
        tipo_documento_equivalente=TipoDocumentoEquivalenteEnum.NONE,
        extensao_arquivo=extensao,
    )


def adicionar_msg_state(state, regra, explicacao, is_atendida=False):
    state["check_list_validacoes"].append(
        {
            "regra": regra,
            "explicacao": explicacao,
            "atendida": is_atendida,
        }
    )
