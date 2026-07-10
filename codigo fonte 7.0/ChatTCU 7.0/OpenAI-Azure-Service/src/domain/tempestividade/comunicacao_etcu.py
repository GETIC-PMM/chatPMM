from http.client import INTERNAL_SERVER_ERROR
from typing import List, Optional

from pydantic import BaseModel

from src.conf.env import get_configs
from src.domain.tempestividade.acordao_comunicacao_etcu import AcordaoEtcu
from src.domain.tempestividade.ciencia_comunicacao_etc import CienciaComunicacaoEtcu
from src.domain.tempestividade.resposta_comunicacao_etcu import RespostaComunicacaoEtcu
from src.exceptions import BusinessException

configs = get_configs()


class ComunicacaoEtcu(BaseModel):
    codigo: int
    numero: int
    ano: int
    codigo_documento: int
    data_hora_criacao: Optional[str] = None
    data_hora_expedicao: Optional[str] = None
    data_hora_inicio_situacao: Optional[str] = None
    codigo_pessoa: int
    nome_pessoa: str
    natureza: str
    descricao_forma: str
    situacao: str
    prazo_resposta_em_dias: Optional[int]
    data_prazo_vencimento: Optional[str] = None
    codigo_destinatario: int
    nome_destinatario: str
    endereco_destinatario: str
    codigo_usuario_criacao: int
    descricao_forma_expedicao: Optional[str] = None
    destinatario_representante_legal: bool
    data_documento_indicacao: Optional[str] = None
    codigo_documento_indicacao: int
    data_hora_primeira_ciencia: Optional[str] = None
    codigo_origem_indicacao_comunicacao: int
    descricao_ausencia_resposta: Optional[str]
    descricao_ausencia_ciencia: Optional[str]
    codigo_documento_motivo_ausencia_ciencia: Optional[int]
    codigo_apreciacao: Optional[int] = None
    acordao: Optional[AcordaoEtcu]
    ciencias: List[CienciaComunicacaoEtcu]
    respostas: List[RespostaComunicacaoEtcu]

    @staticmethod
    def comunicacao_assembly(comunicacao_externa) -> "ComunicacaoEtcu":
        try:
            return ComunicacaoEtcu(
                codigo=comunicacao_externa.get("codigo"),
                numero=comunicacao_externa.get("numero"),
                ano=comunicacao_externa.get("ano"),
                codigo_documento=comunicacao_externa.get("codigoDocumento", 0),
                data_hora_criacao=comunicacao_externa.get("dataHoraCriacao"),
                data_hora_expedicao=comunicacao_externa.get("dataHoraExpedicao"),
                data_hora_inicio_situacao=comunicacao_externa.get(
                    "dataHoraInicioSituacao", None
                ),
                codigo_pessoa=comunicacao_externa.get("codigoPessoa", 0),
                nome_pessoa=comunicacao_externa.get("nomePessoa", "NÃO INFORMADO NOME"),
                natureza=comunicacao_externa.get("natureza", ""),
                descricao_forma=comunicacao_externa.get("descricaoForma", ""),
                situacao=comunicacao_externa.get("situacao", ""),
                prazo_resposta_em_dias=comunicacao_externa.get("prazoRespostaEmDias"),
                data_prazo_vencimento=comunicacao_externa.get("dataPrazoVencimento"),
                codigo_destinatario=comunicacao_externa.get("codigoDestinatario", 0),
                nome_destinatario=comunicacao_externa.get(
                    "nomeDestinatario", "NÃO INFORMADO NOME DESTINATÁRIO"
                ),
                endereco_destinatario=comunicacao_externa.get(
                    "enderecoDestinatario", "NÃO INFORMADO ENDEREÇO DESTINATÁRIO"
                ),
                codigo_usuario_criacao=comunicacao_externa.get(
                    "codigoUsuarioCriacao", 0
                ),
                descricao_forma_expedicao=comunicacao_externa.get(
                    "descricaoFormaExpedicao"
                ),
                destinatario_representante_legal=comunicacao_externa.get(
                    "destinatarioRepresentanteLegal", False
                ),
                data_documento_indicacao=comunicacao_externa.get(
                    "dataDocumentoIndicacao", None
                ),
                codigo_documento_indicacao=comunicacao_externa.get(
                    "codigoDocumentoIndicacao", 0
                ),
                data_hora_primeira_ciencia=comunicacao_externa.get(
                    "dataHoraPrimeiraCiencia", None
                ),
                codigo_origem_indicacao_comunicacao=comunicacao_externa.get(
                    "codigoOrigemIndicacaoComunicacao", 0
                ),
                descricao_ausencia_resposta=comunicacao_externa.get(
                    "descricaoAusenciaResposta", None
                ),
                descricao_ausencia_ciencia=comunicacao_externa.get(
                    "descricaoAusenciaCiencia", None
                ),
                codigo_documento_motivo_ausencia_ciencia=comunicacao_externa.get(
                    "codigoDocumentoMotivoAusenciaCiencia", None
                ),
                codigo_apreciacao=comunicacao_externa.get("codigoApreciacao", None),
                acordao=(
                    AcordaoEtcu(
                        numero=comunicacao_externa["acordao"].get("numero", None),
                        codigo_apreciacao=comunicacao_externa["acordao"].get(
                            "codigoApreciacao", None
                        ),
                        ano=comunicacao_externa["acordao"].get("ano", None),
                        codigo_documento=comunicacao_externa["acordao"].get(
                            "codigoDocumento", None
                        ),
                        colegiado=comunicacao_externa["acordao"].get("colegiado", None),
                        relator=comunicacao_externa["acordao"].get("relator", None),
                        data_sessao=comunicacao_externa["acordao"].get(
                            "dataSessao", None
                        ),
                        grupo_acordao=comunicacao_externa["acordao"].get(
                            "grupoAcordao", None
                        ),
                        relacao_unitario=comunicacao_externa["acordao"].get(
                            "relacaoUnitario", None
                        ),
                        deliberacoes=comunicacao_externa["acordao"].get(
                            "deliberacoes", None
                        ),
                        numero_formatado=comunicacao_externa["acordao"].get(
                            "numeroFormatado", "SEM NUMERO INFORMADO"
                        ),
                        numero_ata=comunicacao_externa["acordao"].get(
                            "numeroAta", "SEM NUMERO ATA INFORMADO"
                        ),
                    )
                    if comunicacao_externa.get("acordao")
                    else None
                ),
                ciencias=[
                    CienciaComunicacaoEtcu(
                        codigo=ciencia.get("codigo"),
                        codigo_comunicacao=ciencia.get("codigoComunicacao"),
                        data_hora_ciencia=ciencia.get("dataHoraCiencia", None),
                        tipo_ciencia=ciencia.get("tipoCiencia", None),
                        documentos=ciencia.get("documentos", []),
                    )
                    for ciencia in comunicacao_externa.get("ciencias", [])
                ],
                respostas=[
                    RespostaComunicacaoEtcu(
                        codigo=resposta.get("codigo"),
                        codigo_comunicacao=resposta.get("codigoComunicacao"),
                        data_hora_resposta=resposta.get("dataHoraResposta", None),
                        documentos=resposta.get("documentos", []),
                    )
                    for resposta in comunicacao_externa.get("respostas", [])
                ],
            )
        except Exception as e:
            raise BusinessException(
                f"Erro ao montar Comunicação ETCU: {e}", code=INTERNAL_SERVER_ERROR
            ) from e
