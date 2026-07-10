from http.client import INTERNAL_SERVER_ERROR
from typing import Optional

from pydantic import BaseModel

from src.conf.env import get_configs
from src.exceptions import BusinessException

configs = get_configs()


class RepresentanteLegalETCU(BaseModel):
    """
    Entidade que representa um representante legal (ADVOGADO) associado a um processo.

        Atenção especial para datas que determina a vigência do representante legal.
        (necessário para estabelecer se a comunicação posse ser feita com o representante legal):
        - data_hr_inicio_vigencia
        - data_hr_fim_vigencia
        - codigo_representado: Código do responsável representado (PF/PJ que é alvo do processo).
    Args:
        BaseModel (_type_): _description_
    """

    nome_representante: Optional[str] = ""
    cpf_representante: Optional[int] = 0
    codigo: Optional[int] = 0
    nome_representado: Optional[str] = ""
    cod_representante: Optional[int] = 0
    data_hora_cadastro: Optional[str] = ""
    data_hr_inicio_vigencia: Optional[str] = ""
    data_hr_fim_vigencia: Optional[str] = ""
    ind_situacao_atual: Optional[str] = ""
    descricao_situacao_atual: Optional[str] = ""
    codigo_processo: Optional[int] = 0
    codigo_representado: Optional[int] = 0
    data_hora_revogacao: Optional[str] = ""
    data_hora_renuncia: Optional[str] = ""
    recebe_comunicacao_preferencial: bool = False
    acesso_apenas_copia_pecas: bool = False
    data_termino_representacao: Optional[str] = ""
    is_esta_valido: bool = False

    @staticmethod
    def representante_legal_etcu_assembly(
        representante_externo,
    ) -> "RepresentanteLegalETCU":
        try:

            def get_value(key, default=None):
                return representante_externo.get(key, default)

            return RepresentanteLegalETCU(
                nome_representante=get_value("nomeRepresentante", ""),
                cpf_representante=get_value("cpfRepresentante", 0),
                codigo=get_value("codigo", 0),
                nome_representado=get_value("nomeRepresentado", ""),
                cod_representante=get_value("codRepresentante", 0),
                data_hora_cadastro=get_value("dataHoraCadastro", ""),
                data_hr_inicio_vigencia=get_value("dataHrInicioVigencia", ""),
                data_hr_fim_vigencia=get_value("dataHrFimVigencia", ""),
                ind_situacao_atual=get_value("indSituacaoAtual", ""),
                descricao_situacao_atual=get_value("descricaoSituacaoAtual", ""),
                codigo_processo=get_value("codigoProcesso", 0),
                codigo_representado=get_value("codigoRepresentado", 0),
                data_hora_revogacao=get_value("dataHoraRevogacao", ""),
                data_hora_renuncia=get_value("dataHoraRenuncia", ""),
                recebe_comunicacao_preferencial=get_value(
                    "recebeComunicacaoPreferencial", False
                ),
                acesso_apenas_copia_pecas=get_value("acessoApenasCopiaPecas", False),
                data_termino_representacao=get_value("dataTerminoRepresentacao", ""),
                is_esta_valido=get_value("isEstaValido", False),
            )
        except Exception as e:
            raise BusinessException(
                f"Erro ao montar Representante Legal ETCU: {e}",
                code=INTERNAL_SERVER_ERROR,
            ) from e
