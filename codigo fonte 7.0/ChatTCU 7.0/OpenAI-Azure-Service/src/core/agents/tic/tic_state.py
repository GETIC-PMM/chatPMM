from typing import Optional, TypedDict

from src.infrastructure.security_tokens import DecodedToken


class TicStateDTO(TypedDict):
    token: DecodedToken
    errors: list[str]
    current_node: str
    app_origem: str
    client_app_header: str
    nome_beneficiario: Optional[str] = None
    cpf_beneficiario: Optional[str] = None
    matricula_beneficiario: Optional[str] = None
    telefone_beneficiario: Optional[str] = None
    codigo_formulario_preenchido: Optional[str] = None
    prompt_regras: Optional[str] = None
    prompt_insumos: Optional[str] = None
    ano_exercicio: Optional[str] = None
    check_list_validacoes: list[dict]
    analise = None
    num_processo: Optional[str] = None
    is_pecas_processo: bool = True
    contatos_indicador: Optional[str] = None


class AnalisePrestacaoContas:
    processamento_id: Optional[str] = None
    modelo: Optional[str] = None
    analise: Optional[str] = None
    arquivo_id: Optional[str] = None
    num_processo: Optional[str] = None


class TicState:
    @staticmethod
    def create_initial_state_tic(token, app_origem, client_app_header):
        initial_state: TicStateDTO = {
            "token": token,
            "current_node": "",
            "app_origem": app_origem,
            "client_app_header": client_app_header,
            "errors": [],
            "nome_beneficiario": None,
            "cpf_beneficiario": None,
            "matricula_beneficiario": "",
            "telefone_beneficiario": None,
            "codigo_formulario_preenchido": None,
            "prompt_regras": None,
            "prompt_insumos": None,
            "check_list_validacoes": [],
            "ano_exercicio": None,
            "num_processo": "",
            "is_pecas_processo": True,
            "contatos_indicador": None,
        }
        return initial_state
