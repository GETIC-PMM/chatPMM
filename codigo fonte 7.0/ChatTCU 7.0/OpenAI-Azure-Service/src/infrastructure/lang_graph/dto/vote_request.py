from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel


class TipoGeracaoEnum(str, Enum):
    NONE = ""
    ACORDAO = "ACORDAO"
    VOTO = "VOTO"
    EMBARGO_DECLARACAO = "EMBARGO_DECLARACAO"
    OUTRO = "OUTRO"
    TCE = "TCE"
    AC = "AC"
    CC = "CC"


class VoteRequestDTO(BaseModel):
    stream: Optional[bool] = False
    prompt_usuario: str
    prompt_sistema: Optional[str] = "Prompt definido externamente"
    parametro_modelo_llm: Optional[str] = "o1"
    thread_id_checkpoint: Optional[str] = None
    checkpoint_id: Optional[str] = None
    correlacao_chamada_id: Optional[str] = None
    tipo_geracao: Optional[TipoGeracaoEnum] = TipoGeracaoEnum.VOTO
    incluir_steps: Optional[bool] = False


class TipoDocumentoEquivalenteEnum(str, Enum):
    NONE = ""

    # VOTO
    ALEGACAO = "ALEGACAO"
    DESPACHO_ADMISSIBILIDADE = "DESPACHO_ADMISSIBILIDADE"
    DECISAO_CONDENATORIA = "DECISAO_CONDENATORIA"
    OUTRAS_INFORMACOES = "OUTRAS_INFORMACOES"

    # VOTO, ACORDAO
    INSTRUCAO = "INSTRUCAO"
    PARECER = "PARECER"

    # EMBARGO_DECLARACAO
    EMBARGO_ACORDAO = "EMBARGO_ACORDAO"
    EMBARGO_RECURSO = "EMBARGO_RECURSO"
    EMBARGO_VOTO = "EMBARGO_VOTO"
    EMBARGO_RELATORIO = "EMBARGO_RELATORIO"


class PecaVotoSelectedDTO(BaseModel):
    numero_documento: int
    tipo_documento_equivalente: TipoDocumentoEquivalenteEnum
    numero_ordem_peca: int
    tipo_documento: str
    assunto: str


class DocumentoVotePartProcessDTO(BaseModel):
    codigo: int
    numero_ordem_peca: int
    tipo_documento: str = "TIPO NÃO INFORMADO"
    assunto: str = "ASSUNTO NÃO INFORMADO"
    data_hora_juntada: datetime
    # quantidade_paginas: Optional[int] = 0
    # codigo_confidencialidade: Optional[int] = 0
    # confidencialidade: Optional[str] = ""
    link_documento: Optional[str] = ""
    checked: bool = False
    tipo_documento_equivalente: Optional[str] = ""
