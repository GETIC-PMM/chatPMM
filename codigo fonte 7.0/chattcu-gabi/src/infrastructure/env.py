import os
import re
from typing import Dict, List

import pytz

from src.util.util import get_ministros_as_string

VERBOSE = os.getenv("PROFILE") == "local"

FUSO_HORARIO = pytz.timezone("America/Sao_Paulo")

HEADERS = {"Content-Type": "application/json"}

PADDING = "=="

RECURSO_COMPUTACIONAL = [74, 400]
RECURSO_COMPUTACIONAL_AUTHJWT = 300

# horas
VALIDADE_REFRESH_TOKEN = 12

CONTAINER_NAME = "container-chattcu"

DB_NAME_DOCUMENTOS = "documentos"
COLLECTION_NAME_DOCUMENTOS = "arquivos"

TIPOS_VIDEOS_PERMITIDOS = ["video/mp4"]

MODELOS = {
    "GPT-4o": {
        "model_type": "LLM",
        "deployment_name": "gpt-4o",
        "version": "2024-02-15-preview",  # "2024-08-06" comentado alteração do Selmison visto dar 404
        "max_tokens": 128000,
        "max_words": 60000,
        "max_tokens_out": 16384,
        "icon": "icon-gpt",
        "description": "Excelente para a maioria das tarefas",
        "tiktoken_modelo": "gpt-4o-2024-08-06",
        "tiktoken_encodding": "o200k_base",
        "fornecedora": "AZURE",
        "regiao": None,
        "disponivel": True,
        "is_beta": False,
    },
    "GPT-4o-mini": {
        "model_type": "LLM",
        "deployment_name": "gpt-4o-mini",
        "version": "2024-02-15-preview",  # "2024-08-06" comentado alteração do Selmison visto dar 404
        "max_tokens": 128000,
        "max_words": 60000,
        "max_tokens_out": 16384,
        "icon": "icon-gpt",
        "description": "Mais rápido para as tarefas do dia a dia",
        "tiktoken_modelo": "gpt-4o-mini-2024-07-18",
        "tiktoken_encodding": "o200k_base",
        "fornecedora": "AZURE",
        "regiao": None,
        "disponivel": True,
        "is_beta": False,
    },
    "WHISPER": {
        "model_type": "ASR",  # Automatic Speech Recognition
        "deployment_name": "whisper",
        "version": "2024-05-01-preview",
        "max_tokens": 0,
        "max_words": 0,
        "max_tokens_out": 0,
        "icon": "",
        "description": "",
        "tiktoken_modelo": "",
        "tiktoken_encodding": "",
        "fornecedora": "AZURE",
        "regiao": None,
        "disponivel": False,
        "is_beta": False,
    },
}

MODELO_PADRAO = "GPT-4o"
MODELO_PADRAO_FILTROS = "GPT-4o"

#### GABI ####
FUNCTION_SCHEMA_PARTICIPANTS = {
    "name": "extract_meeting_participants",
    "parameters": {
        "type": "object",
        "properties": {
            "participants": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "The name of the participant",
                        },
                        "position": {
                            "type": "string",
                            "description": "The position of the participant",
                        },
                    },
                    "required": [
                        "name",
                        "position",
                    ],  # Campos obrigatórios do objeto participante
                },
            }
        },
    },
    "required": [
        "participants"
    ],  # Campo obrigatório no nível superior (a lista de participantes)
}


GABI_PROMPTS_FUNCTIONS: Dict[str, List[Dict[str, str]]] = {
    "geral": [
        {
            "prompt": """
                Este texto é uma {{Transcrição}} de um áudio. Após analisá-lo, sua saída deve usar o seguinte modelo:
                ### Resumo
                (contendo um resumo detalhado do assunto tratado no texto, necessariamente em dois parágrafos)
                ### Destaques
                - [Emoji] Bulletpoint

                Sua tarefa é resumir o texto que forneci em até sete pontos concisos, começando com um destaque curto. Escolha um emoji apropriado para cada ponto. Use o texto abaixo.

                {{Transcrição}}: '
            """,
            "function": "",
            "cascade": False,
        }
    ],
    "reuniao": [
        {
            "prompt": """
                Este texto é uma transcrição de um áudio de uma reunião. Após analisá-lo, sua saída deve ser um JSON válido e seguir exatamente o seguinte formato:

                [
                {"name": "Nome do participante 1", "position": "Posição do participante 1"},
                {"name": "Nome do participante 2", "position": "Posição do participante 2"},
                ...
                ]

                A saída deve ser um JSON válido e não deve conter texto adicional. Apenas retorne o JSON. Use o texto abaixo para análise:

                {{Transcrição}}: '
            """,
            "function": "extract_participants",
            "cascade": False,
        },
        {
            "prompt": """
                Essa é uma {{Transcrição}} de uma reunião. Após o processamento, a sua saída deve seguir o seguinte modelo:
                #### Objetivos da reunião 
                - Aqui você deve listar os objetivos da reunião, em dois parágrafos.
                #### Resumo 
                - Aqui você deve resumir o conteúdo da reunião, em três parágrafos completos e verbosos.


                {{Transcrição}}: '
            """,
            "function": "",
            "cascade": False,
        },
        {
            "prompt": """
                Essa é uma {{Transcrição}} de uma reunião. Após o processamento, a sua saída deve seguir o seguinte modelo:
                #### Principais destaques, contendo de forma resumida em até sete pontos concisos os principais destaques da reunião, com um emoji apropriado para cada ponto, da seguinte maneira:
                - [Emoji] Tópico)
                #### Conclusões 
                - Aqui você deve listar as conclusões da reunião, em três parágrafos completos e verbosos.

                Use o texto abaixo.

                {{Transcrição}}: '
            """,
            "function": "",
            "cascade": False,
        },
    ],
}


# Dicionários
DICIONARIO_TCU = """
"Na leitura, pode ser que você encontre nomes dos ministros do Tribunal de Contas da União. Para evitar erros, verifique o ortografia dos seguintes nomes:
"""

DICIONARIO_MINISTROS = DICIONARIO_TCU + get_ministros_as_string()

MINISTROS_TCU = """
Ministro Walton, Ministro Benjamin, Ministro Augusto, Ministro André, Ministro Weder, Ministro Vital, Ministro Aroldo, Ministro José, Ministro Marcos, Zymler, Sherman, Carvalho, Oliveira, Rêgo, Cedraz, Monteiro, Bemquerer
"""

ORIGIN_MATCHER = {
    "youtube": re.compile(
        r"^(https?://)?(www\.)?(youtube\.com|youtu\.be)/(watch\?v=[A-Za-z0-9-_]+|shorts/[A-Za-z0-9-_]+|live/[A-Za-z0-9-_]+|[A-Za-z0-9-_]{11})([&?][A-Za-z0-9-_=&]*)?$"
    ),
    "file_mp3": re.compile(r"^[A-Za-z0-9]{64}-\d{7}\.mp3$|.+\.mp3$"),
    "file_mp4": re.compile(r"^[A-Za-z0-9]{64}-\d{7}\.mp4$|.+\.mp4$"),
    "file_doc": re.compile(r"^[A-Za-z0-9]{64}-\d{7}\.doc$|.+\.doc$"),
    "file_docx": re.compile(r"^[A-Za-z0-9]{64}-\d{7}\.docx$|.+\.docx$"),
}
