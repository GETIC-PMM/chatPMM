import logging
import os

from src.config.env import get_profile
from src.services.auth import get_azure_credential


class GerenciadorAutenticacao:
    def __init__(
        self,
        authority: str,
        escopos: list[str],
        chattcu_object_id: str = None,
        chattcu_client_secret: str = None,
    ):
        self.authority = authority
        self.scopes = escopos
        self.chattcu_object_id = chattcu_object_id
        self.chattcu_client_secret = chattcu_client_secret

        # Usa DefaultAzureCredential que detecta automaticamente:
        # - Local: credenciais do az login (AzureCliCredential)
        # - Container/Produção: Managed Identity ou variáveis de ambiente
        if get_profile() == "local":
            # Local: usa az login (não precisa de client_id)
            self.credential = get_azure_credential()
            logging.info("Usando credenciais do Azure CLI (az login) para ambiente local")
        else:
            # Produção: usa client credentials se fornecidos
            if chattcu_object_id and chattcu_client_secret:
                os.environ["AZURE_CLIENT_ID"] = chattcu_object_id
                os.environ["AZURE_CLIENT_SECRET"] = chattcu_client_secret
                os.environ["AZURE_TENANT_ID"] = authority.split("/")[-1] if "/" in authority else authority
                logging.info("Usando client credentials para ambiente de produção")
            self.credential = get_azure_credential()

    def acquire_and_use_token(self):
        """
        Obtém token de acesso usando DefaultAzureCredential.
        - Local: usa az login
        - Produção: usa Managed Identity ou client credentials
        """
        try:
            # Remove o sufixo '/.default' se existir para extrair o scope base
            scope = self.scopes[0] if isinstance(self.scopes, list) else self.scopes

            if get_profile() == "local":
                logging.info("Adquirindo token via Azure CLI (az login)...")

            # DefaultAzureCredential.get_token() retorna um AccessToken
            token = self.credential.get_token(scope)

            if token and token.token:
                logging.info("Token obtido com sucesso")
                return token.token

            logging.error("Falha ao obter token: token vazio")
            return None

        except Exception as e:
            logging.error("Falha na aquisição do token: %s", str(e))
            return None
