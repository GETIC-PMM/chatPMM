from http.client import INTERNAL_SERVER_ERROR
from typing import List, Optional

from pydantic import BaseModel

from src.conf.env import get_configs
from src.domain.tempestividade.representante_legal_etcu import (
    RepresentanteLegalETCU,
)
from src.exceptions import BusinessException

configs = get_configs()


class ResponsavelETCU(BaseModel):
    """
    Entidade que representa um orgão, pessoa jurídica ou pessoa física associada a um processo.

    Args:
        BaseModel (_type_): _description_
    """

    codigo: Optional[int] = 0
    nome: Optional[str] = ""
    tipo_pessoa: Optional[int] = 0
    identificador: Optional[str] = ""
    cpf_cnpj: Optional[int] = 0
    situacao_comunicacao: Optional[str] = ""
    audiencias_ou_citacoes_ciencia_endereco_receita: Optional[bool] = False
    audiencias_ou_citacoes_resposta_outros_enderecos: Optional[bool] = False
    audiencias_ou_citacoes_tem_despacho_saneador: Optional[bool] = False
    endereco_receita: Optional[str] = ""
    endereco_renach: Optional[str] = ""
    endereco_tse: Optional[str] = ""
    representantes_legais: List[Optional[RepresentanteLegalETCU]] = []

    @staticmethod
    def responsavel_etcu_assembly(responsavel_externo) -> "ResponsavelETCU":
        try:
            return ResponsavelETCU(
                codigo=responsavel_externo.get("codigo", 0),
                nome=responsavel_externo.get("nome", ""),
                tipo_pessoa=responsavel_externo.get("tipoPessoa", 0),
                identificador=responsavel_externo.get("identificador", ""),
                cpf_cnpj=responsavel_externo.get("cpfCnpj", 0),
                situacao_comunicacao=responsavel_externo.get("situacaoComunicacao", ""),
                audiencias_ou_citacoes_ciencia_endereco_receita=responsavel_externo.get(
                    "audienciasOuCitacoesCienciaEnderecoReceita", False
                ),
                audiencias_ou_citacoes_resposta_outros_enderecos=responsavel_externo.get(
                    "audienciasOuCitacoesRespostaOutrosEnderecos", False
                ),
                audiencias_ou_citacoes_tem_despacho_saneador=responsavel_externo.get(
                    "audienciasOuCitacoesTemDespachoSaneador", False
                ),
                endereco_receita=responsavel_externo.get("enderecoReceita", ""),
                endereco_renach=responsavel_externo.get("enderecoRenach", ""),
                endereco_tse=responsavel_externo.get("enderecoTse", ""),
                representantes_legais=[
                    RepresentanteLegalETCU.representante_legal_etcu_assembly(rep)
                    for rep in responsavel_externo.get("representantesLegais", [])
                ],
            )
        except Exception as e:
            raise BusinessException(
                f"Erro ao montar Responsável ETCU: {e}", code=INTERNAL_SERVER_ERROR
            ) from e
