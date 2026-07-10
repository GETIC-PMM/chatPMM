import json
import os
from contextlib import ExitStack

import requests

from src.config import env
from src.core.agp import autenticacao




def autenticar(chattcu_object_id, chattcu_client_secret):
    scopes = ["api://d17f9b30-94ec-4e8b-8ff8-998c1bf741cd/.default"]
    authority = "https://login.microsoftonline.com/bf158188-9a11-44c2-b7fc-21e85613ba27"
    return autenticacao.GerenciadorAutenticacao(
        authority=authority,
        escopos=scopes,
        chattcu_object_id=chattcu_object_id,
        chattcu_client_secret=chattcu_client_secret,
    ).acquire_and_use_token()


def upload_file(base_url, arquivos, agent_name, token, tempo_leitura_segundos=env.REQUEST_TEMPO_LEITURA_PADRAO_SEGUNDOS):
    url = f"{base_url}/api/v2/agent/{agent_name}/indices/"
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    files_to_upload = []

    # ExitStack gerencia o ciclo de vida (abertura/fechamento) de todos os arquivos.
    with ExitStack() as stack:
        for file_path in arquivos:
            # Abre o arquivo e registra seu fechamento no ExitStack
            file_obj = stack.enter_context(open(file_path, "rb"))

            # Adiciona a tupla do arquivo à lista.
            files_to_upload.append(("arquivo", (os.path.basename(file_path), file_obj, "application/pdf")))
        try:
            print(f"Enviando {len(files_to_upload)} arquivos...")

            response = requests.post(url, headers=headers,
                                     files=files_to_upload,
                                     timeout=(30, tempo_leitura_segundos))
            response.raise_for_status()

            print("Arquivos enviados e armazenados com os ids:")
            print(json.dumps(response.json(), indent=4))

            return response
        except requests.exceptions.RequestException as e:
            print(f"Ocorreu um erro no upload dos arquivos: {e}")
            return None
