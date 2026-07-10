"""
Módulo de validação de disponibilidade de modelos LLM baseado em perfil de usuário.

Este módulo encapsula a lógica de validação de modelos, permitindo determinar
quais modelos estão disponíveis para um usuário baseado em seu perfil (role).
"""

import logging
import traceback
from typing import Dict, List, Set

from src.infrastructure.roles import APEX, COMUM, DASHBOARD, DESENVOLVEDOR, PREVIEW
from src.infrastructure.security_tokens import DecodedToken

logger = logging.getLogger(__name__)


class ModelosValidation:
    """
    Validador de disponibilidade de modelos LLM por perfil de usuário.

    Implementa a lógica de determinação de quais modelos estão disponíveis
    para um usuário baseado em seu perfil (DESENVOLVEDOR, PREVIEW e COMUM).

    Demais perfils (ex: DASHBOARD, APEX) podem ser implementados futuramente seguindo a mesma estrutura.
    Ou simplesmente usar OUTROS.


    Uso:
    - Instanciar a classe passando o token decodificado do usuário e a configuração completa (lista do `env.MODELOS`)
    - chamar método `modelos_disponiveis_para_perfil` para obter os modelos disponíveis para o usuário

    ----------------
    Regra antiga:
    ----------------
    V1 -> Lança exceção genérica, quebrando, porém se passado qq modelo de lista acessa o modelo, independentemente de disponivel.

    V2 -> Joga para:
    - Desenvolvedor -> GPT 5.1...
    - Comum -> Gpt4o...

    ----------------
    Regra Nova (28/04/2026):
    ----------------
    V1
    - Modelo desconhecido ->  **Modelo passado deve existir na lista geral de modelo (Caso integração Zello)**;
        <i>
        --obs.: foi decidido que a V1 não deve quebrar, evitar problemas de integração, e sim jogar p/ modelo padrão, fato que
        fora verificado em incidente de integração onde o Zello estava passando um modelo fora da lista do perfil passado
        o código permite a execução mesmo o modelo estando como não disponível para o perfil, sendo assim fora deixado como antes.
        somente tendo a melhoria de informar a listagem na resposta de erro para facilitar a correção do cliente, em caso
        de modelo, não existente.
        </i>
    - Modelo None -> Joga para modelo Padrão;

    V2
    - Modelo desconhecido -> Lança Exceção, enviando lista dos permitidos;
    - Modelo None -> Lança Exceção, enviando a lista dos permitidos;

    ----------------
    Regras por Perfil (Vide exceções V1):
    ----------------
    - Desenvolvedor: todos da lista;
    - Preview: idem desenvolvedor;
    - Comum: somente "disponivel" == True
    - Impessoal: idem comum.
    """

    def __init__(
        self,
        token: DecodedToken,
        modelos_dict: Dict[str, Dict],
        api_version: str = "v2",
    ):
        self._token = token
        self._modelos_dict = modelos_dict
        self._api_version = api_version.lower()

    @property
    def eh_desenvolvedor(self) -> bool:
        """Verifica se o usuário tem role de DESENVOLVEDOR."""
        return DESENVOLVEDOR in self._token.siga_roles

    @property
    def eh_preview(self) -> bool:
        """Verifica se o usuário tem role de PREVIEW."""
        return PREVIEW in self._token.siga_roles

    @property
    def eh_comum(self) -> bool:
        """Verifica se o usuário é um usuário comum (sem roles especiais)."""
        return COMUM in self._token.siga_roles

    @property
    def eh_impessoal(self) -> bool:
        """Verifica se o usuário tem role de impessoal (ex: DASHBOARD, APEX)."""
        return DASHBOARD in self._token.siga_roles or APEX in self._token.siga_roles

    @property
    def modelos_disponiveis_para_perfil(self) -> Set[str]:
        """Retorna um set de chaves de modelos disponíveis para o perfil do usuário passado."""
        modelos_validos = []
        for key_modelo in self._modelos_dict.keys():
            try:
                # exclui modelos com keys totalmente em maiúscula: TOOL_ROUTER, WHISPER....
                if key_modelo.isupper():
                    continue
                if self._validar_para_algum_perfil(key_modelo):
                    modelos_validos.append(key_modelo)
            except ValueError:
                continue
        return modelos_validos

    def _validar_para_desenvolvedor(self, key_modelo) -> bool:
        """
        ## desenvolvedor acessa modelos:
        ###  - qualquer que estiver na MODELOS
        ###  - desenvolvedor acessa tudo da list
        """
        self.get_modelo_config(key_modelo)
        return True

    def _validar_para_usuario_preview(self, key_modelo) -> bool:
        """
        ## preview acessa modelos:
        ###  - qualquer que estiver na MODELOS
        ###  - seguindo a regra de DESENVOLVEDOR (por ora).
        """
        self.get_modelo_config(key_modelo)
        return True

    def _validar_para_usuario_comum(self, key_modelo) -> bool:
        """
        ## usuário comum acessa modelos:
        ###  - disponivel == True
        """
        modelo = self.get_modelo_config(key_modelo)
        return modelo.get("disponivel", False)

    def _validar_para_usuario_impessoal(self, key_modelo) -> bool:
        """
        ## usuário impessoal acessa modelos:
        ###  - impessoal acessa tudo que o COMUM

        """
        modelo = self.get_modelo_config(key_modelo)
        return modelo.get("disponivel", False)

    def _validar_para_algum_perfil(self, key_modelo: str) -> bool:
        """Valida se o modelo é válido para o usuário baseado em seu perfil."""

        if self.eh_desenvolvedor:
            return self._validar_para_desenvolvedor(key_modelo)
        if self.eh_preview:
            return self._validar_para_usuario_preview(key_modelo)
        if self.eh_impessoal:
            return self._validar_para_usuario_impessoal(key_modelo)
        if self.eh_comum:
            return self._validar_para_usuario_comum(key_modelo)

        raise ValueError(f"Perfil de usuário desconhecido! {self._token.siga_roles}")

    def get_modelo_config(self, key_modelo: str) -> dict:
        """
        Retorna a configuração de um modelo específico por nome.

        Esse método pega da RAW LIST, ou seja, da lista completa de modelos,
        **sem considerar o perfil do usuário.**
        """
        if key_modelo not in self._modelos_dict:
            raise ValueError(
                f"Modelo '{key_modelo}' não encontrado! Lista de modelos(RAW LIST): {list(self._modelos_dict.keys())}"
            )

        return self._modelos_dict[key_modelo]

    def lista_keys_modelos_disponiveis(self) -> List[str]:
        """
        Retorna uma lista de chaves de modelos disponíveis para o perfil do usuário.
        """
        keys_disponiveis = []
        for key_modelo in self.modelos_disponiveis_para_perfil:
            keys_disponiveis.append(key_modelo)
        return keys_disponiveis

    def validar_disponibilidade_modelo(self, key_modelo: str) -> None:
        """Valida se um modelo específico está disponível para o perfil do usuário.
        **Levanta ValueError** caso o modelo não seja válido para o perfil do usuário.

        Com as listas de modelos filtradas por perfil e lista de modelos RAW.
        """
        try:
            if "v1" == self._api_version:
                if key_modelo not in self._modelos_dict:
                    # V1 para None não deve quebrar, é tratado como modelo default externamente (onde é definido o modelo padrão)
                    # V1 não olha para lista de modelos por perfil, e sim para lista geral, como no caso do incidente de
                    # integração onde o Zello estava passando um modelo fora da lista do perfil passado,
                    # mas que existia na lista geral, inclusive consumindo este, mesmo estando disponivel == False.
                    raise ValueError(
                        f"Modelo ({key_modelo}) não consta na listagem disponível! "
                        f"Lista de modelos disponíveis para o perfil: {self.lista_keys_modelos_disponiveis()}"
                    )

                # não faz as validações por perfil restantes para V1
                return

            if "v2" == self._api_version:
                if key_modelo == None:
                    # V2 deve quebrar e mostrar a lista de modelos disponíveis, pois o modelo é obrigatório em V2
                    raise ValueError(
                        "Modelo não especificado! Lista de modelos disponíveis para o perfil: "
                        f" {self.lista_keys_modelos_disponiveis()}"
                    )

            # segue para validação de lista para o perfil
            if self._validar_para_algum_perfil(key_modelo):
                return

        except ValueError:
            pass
        except Exception as e:
            logger.error(f"Erro ao validar modelo '{key_modelo}': {str(e)}")
            traceback.print_exc()
            raise ValueError(f"Erro ao validar modelo '{key_modelo}': {str(e)}")

        raise ValueError(
            f"Modelo '{key_modelo}' não localizado para os perfis do usuário. "
            f"Modelos disponíveis (Perfil Passado): {self.lista_keys_modelos_disponiveis()}\n"
            # f"Modelos disponíveis (RAW LIST):\n {list(self._modelos_dict.keys())}"
        )
