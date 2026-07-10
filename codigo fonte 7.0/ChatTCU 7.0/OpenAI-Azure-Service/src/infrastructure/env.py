## PARA AUTORIZAÇÃO
import os
from typing import Dict, List
from zoneinfo import ZoneInfo

import pytz

from src.domain.llm.util.util import get_ministros_as_string
from src.infrastructure.roles import DESENVOLVEDOR, PREVIEW

FUSO_HORARIO = pytz.timezone("America/Sao_Paulo")

PUBLIC_ROUTES = [
    "/favicon.ico",
    "/api/v1/docs",
    "/api/v1/openapi.json",
    "/api/v1/redoc",
]

RECURSO_COMPUTACIONAL = [74, 400]
RECURSO_COMPUTACIONAL_AUTHJWT = 300

VERBOSE = os.getenv("PROFILE") in ["local", "dev", "desenvol"]

# horas
VALIDADE_REFRESH_TOKEN = 12

HEADERS = {"Content-Type": "application/json"}

PADDING = "=="

FUSO_BR = ZoneInfo("America/Sao_Paulo")
FORMATO_DATA_HORA = "%Y-%m-%d %H:%M:%S"

## PARA LLM/RAG
CHUNK_SIZE = 1500
CHUNK_OVERLAP = 250

INDICE_ELASTIC = "openai-azure-log"
INDEX_NAME_DOCUMENTOS = "documentos_upload"
INDEX_NAME_SISTEMA_CASA = "sistema_casa-embedding-3-large"
INDEX_NAME_JURISPRUDENCIA = "jurisprudencia_selecionada"
INDEX_NAME_NORMAS = "normas"
INDEX_NAME_PERFIS_ETCU = "perfis_siga_embedding"
INDEX_NAME_AGENTE_AGP_RUDI = "agente_agp_rudi"
INDEX_NAME_AGENTE_AGP_CONECTA = "agp_conecta_tcu"
INDEX_NAME_E_CONTROLE = "e_controle"


DB_NAME_DOCUMENTOS = "documentos"
COLLECTION_NAME_DOCUMENTOS = "arquivos"

DB_NAME_COMPARTILHAMENTO = "share_data"
COLLECTION_NAME_COMPARTILHAMENTOS = "compartilhamentos"

DB_NAME_AGENTS = "agents_data"
COLLECTION_NAME_AGENTS = "agents"

DB_NAME_STORE = "store_data"
COLLECTION_NAME_AGENTE = "agente"
COLLECTION_NAME_CATEGORIA = "categoria"

DB_NAME_COMPONENT_CONFIG = "component_config_data"
COLLECTION_NAME_COMPONENT_CONFIG = "component_config"

DB_NAME_USER = "chattcu"
COLLECTION_NAME_USER_PREFERENCES = "user_preferences"
COLLECTION_NAME_PROMPTS = "prompts"
COLLECTION_NAME_CENTRAL_AJUDA_SOLICITACOES = "solicitacoes"
COLLECTION_NAME_HISTORICO = "historico"
COLLECTION_NAME_FEEDBACK_METADATA = "feedback_metadata"

DB_NAME_PROCESSAMENTO = "processamento_data"
COLLECTION_NAME_PROCESSAMENTO = "processamento"
COLLECTION_NAME_ANALISES_TIC = "analises_tic"

# MODELOS LLM - CosmosDB
DB_NAME_MODELOS_LLM = DB_NAME_USER
COLLECTION_NAME_MODELOS_LLM = "modelos_llm"

# MIGRATIONS - CosmosDB
DB_MIGRATIONS_ATIVO = True
DB_NAME_MIGRATIONS = DB_NAME_USER
COLLECTION_NAME_MIGRATIONS_LOG = "migration_logs"

DB_NAME_LANGGRAPH_CHECKPOINT = "langgraph_checkpoint"
COLLECTION_NAME_LANGGRAPH_VOTE_CHECKPOINT_WRITE_IO = "checkpoints_vote_write_aio"
COLLECTION_NAME_LANGGRAPH_VOTE_CHECKPOINTS = "checkpoints_vote_aio"
COLLECTION_NAME_LANGGRAPH_CLIMATE_SCANNER_CHECKPOINT_WRITE_IO = (
    "checkpoints_climate_scanner_write_aio"
)
COLLECTION_NAME_LANGGRAPH_CLIMATE_SCANNER_CHECKPOINTS = (
    "checkpoints_climate_scanner_aio"
)
COLLECTION_NAME_LANGGRAPH_CLIMA_BRASIL_CHECKPOINT_WRITE_IO = (
    "checkpoints_clima_write_aio"
)
COLLECTION_NAME_LANGGRAPH_CLIMA_BRASIL_CHECKPOINTS = "checkpoints_clima_aio"
COLLECTION_NAME_LANGGRAPH_TCE_VOTO_CHECKPOINT_WRITE_IO = (
    "checkpoints_tce_voto_write_aio"
)
COLLECTION_NAME_LANGGRAPH_TCE_VOTO_CHECKPOINTS = "checkpoints_tce_voto_aio"

COLLECTION_NAME_LANGGRAPH_AC_VOTO_CHECKPOINT_WRITE_IO = "checkpoints_ac_voto_write_aio"
COLLECTION_NAME_LANGGRAPH_AC_VOTO_CHECKPOINTS = "checkpoints_ac_voto_aio"

COLLECTION_NAME_LANGGRAPH_CC_VOTO_CHECKPOINT_WRITE_IO = "checkpoints_cc_voto_write_aio"
COLLECTION_NAME_LANGGRAPH_CC_VOTO_CHECKPOINTS = "checkpoints_cc_voto_aio"

CLIMATE_SCANNER_DOWNLOAD_URL = (
    "http://contas.tcu.gov.br/ords/apex_seprod_climate/avaliacao/item/evidencia/{}"
)

CLIMA_DOWNLOAD_URL = "http://contas.tcu.gov.br/ords/apex_seprod_climate_subnacio/avaliacao/item/evidencia/{}"

# MCP_BASE_URL = "http://localhost:8000/mcp"

MODELO_EMBEDDING = "Text-Embedding-Ada"
MODELO_EMBEDDING_002 = "Text-Embedding-Ada-002"
MODELO_EMBEDDING_3_LARGUE = "Text-embedding-3-large"
MODELO_EMBEDDING_3_SMALL = "Text-embedding-3-small"

QTD_MAX_CARACTERES_TITULO = 100

PERCENTUAL_JANELA_DINAMICA = 0.78

## PARA UPLOADS
PERMITIDOS = ["pdf", "docx", "xlsx", "csv", "mp3", "mp4"]
MIME_TYPES_PERMITIDOS = [
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "text/csv",
    "audio/mpeg",
    "video/mp4",
]

EXT_ALVOS_GABI = ["mp3", "mp4"]

# 50 MB
TAM_MAXIMO_ARQUIVO: int = 50 * 1024 * 1024
CONTAINER_NAME = "container-chattcu"
NOME_PASTA_PADRAO = "Arquivos gerais"

# IMAGENS EXTRAIDAS DE PDFS
CONTAINER_NAME_IMG_PDF_PROCESSADOS = "imagens-pdf-processados"

# https://learn.microsoft.com/pt-br/azure/ai-services/openai/concepts/models
# https://github.com/openai/openai-cookbook/blob/main/examples/How_to_count_tokens_with_tiktoken.ipynb
MODELOS = {}

MODELO_PADRAO = "GPT-4o"
MODELO_PADRAO_FILTROS = "GPT-4o"
MODELO_EXTRATOR_DOCUMENTOS = "Gemini 2.5 Flash"
MODELO_PADRAO_TOOL_ROUTER = "TOOL_ROUTER"


def get_modelo_padrao(token):
    if token and (DESENVOLVEDOR in token.siga_roles or PREVIEW in token.siga_roles):
        return "gpt-5.3-instant"

    return MODELO_PADRAO


#### GABI ####
FUNCTION_CALL_PARTICIPANTS = {"name": "extract_meeting_participants"}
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
                    # Campos obrigatórios do objeto participante
                    "required": [
                        "name",
                        "position",
                    ],
                },
            }
        },
    },
    # Campo obrigatório no nível superior (a lista de participantes)
    "required": ["participants"],
}

GABI_PROMPTS_FUNCTIONS: Dict[str, List[Dict[str, str]]] = {
    "conteudo_diverso": [
        {
            "stage": "Resumos-Destaques",
            "msg-start-node": "Extraindo o resumo e os destaques",
            "msg-end-node": "Extração do resumo e dos destaques concluída",
            "prompt": """
                Este texto é uma {{Transcrição}} de um áudio. Após analisá-lo, sua saída deve usar o seguinte modelo:
                ### Resumo
                (contendo um resumo detalhado do assunto tratado no texto, necessariamente em dois parágrafos)
                ### Destaques
                - [Emoji] Bulletpoint

                Sua tarefa é resumir o texto que forneci em até sete pontos concisos,
                começando com um destaque curto. Escolha um emoji apropriado para cada ponto. Use o texto abaixo.

                {{Transcrição}}: '
            """,
            "function": "",
            "cascade": False,
        }
    ],
    "reuniao": [
        {
            "stage": "Participantes",
            "msg-start-node": "Extraindo os participantes da reunião",
            "msg-end-node": "Extração dos participantes concluída",
            "prompt": """
                Este texto é uma transcrição de um áudio de uma reunião.
                Após analisá-lo, sua saída deve ser um JSON válido e seguir exatamente o seguinte formato:

                [
                {"name": "Nome do participante 1", "position": "Posição do participante 1"},
                {"name": "Nome do participante 2", "position": "Posição do participante 2"},
                ...
                ]

                A saída deve ser um JSON válido e não deve conter texto adicional.
                Apenas retorne o JSON. Use o texto abaixo para análise:

                {{Transcrição}}: '
            """,
            "function": "extract_participants",
            "cascade": False,
        },
        {
            "stage": "Objetivos-Resumo",
            "msg-start-node": "Extraindo os objetivos e resumo da reunião",
            "msg-end-node": "Extração dos objetivos e resumo concluída",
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
            "stage": "Destaques-Conclusões",
            "msg-start-node": "Extraindo os destaques e conclusões da reunião",
            "msg-end-node": "Extração dos destaques e conclusões concluída",
            "prompt": """
                Essa é uma {{Transcrição}} de uma reunião. Após o processamento, a sua saída deve seguir o seguinte modelo:
                #### Principais destaques,
                contendo de forma resumida em até sete pontos concisos os principais destaques da reunião,
                com um emoji apropriado para cada ponto, da seguinte maneira:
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
"Na leitura, pode ser que você encontre nomes dos ministros do Tribunal de Contas da União.
Para evitar erros, verifique o ortografia dos seguintes nomes:
"""

DICIONARIO_MINISTROS = DICIONARIO_TCU + get_ministros_as_string()

MINISTROS_TCU = """
Ministro Walton, Ministro Benjamin, Ministro Augusto, Ministro André, Ministro Weder, Ministro Vital, Ministro Aroldo,
Ministro José, Ministro Marcos, Zymler, Sherman, Carvalho, Oliveira, Rêgo, Cedraz, Monteiro, Bemquerer
"""

AGENTS_PROMPTS = {
    "RAGDOCUMENTOS": """Então, Você responderá usando um linguajar simples e acessível.
                                    Sua resposta deverá ser longa e verbosa, deverá ser o mais completa possível,
                                    trazendo o máximo de informações.
                                    Caso seja dado um contexto, você deve responder apenas baseado nele e,
                                    caso não tenha a resposta, você não deve gerá-la e deve dizer que não
                                    tem como responder com o conteúdo que foi informado.""",
    "LLM": """Você responderá usando um linguajar simples e acessível.
                                    Sua resposta deverá ser longa e verbosa, deverá ser o mais completa possível,
                                    trazendo o máximo de informações.
                                    Caso seja dado um contexto, você deve responder apenas baseado nele e,
                                    caso não tenha a resposta, você não deve gerá-la e deve dizer que não
                                    tem como responder com o conteúdo que foi informado. """,
    "EspecificTollRag": """Sua resposta deverá ser longa e verbosa.
                        Deverá ser o mais completa possível, trazendo o máximo de informações.
                            Responda APENAS com os fatos listados nas
                        fontes. Dê o máximo de informações possíveis.
                        Se não houver informações suficientes, diga que não sabe.
                        Não gere respostas que não usem as fontes abaixo.
                        """,
    "ConversationalRAG": """Você responderá usando um linguajar simples e acessível.
                                    Sua resposta deverá ser longa e verbosa, deverá ser o mais completa possível,
                                    trazendo o máximo de informações.
                                    Caso seja dado um contexto, você deve responder apenas baseado nele e,
                                    caso não tenha a resposta, você não deve gerá-la e deve dizer que não
                                    tem como responder com o conteúdo que foi informado. """,
}

FEW_SHOT_LEARNING = {
    "RAGDOCUMENTOS": """Responda APENAS com os fatos listados nos sources abaixo. \
                                        Não gere respostas que não usem os sources abaixo.
                                    Cada fonte, correspondente a um trecho de uma pagina de um arquivo ou documento, \
                                        tem o nome do arquivo, a pagina correspondente e o número do trecho dessa pagina \
                                    seguido de dois pontos e o conteúdo do trecho. \
                                    Sempre inclua o nome da fonte para cada fato que você usar na resposta.
                                    Use colchetes para referenciar a fonte, por exemplo [info1.txt]. \
                                    Não combine fontes, liste cada fonte separadamente, \
                                        por exemplo [info1.txt][info2.pdf].
                                    Para cada fonte deve, OBRIGATORIAMENTE, ser mantido o formato conforme informado no source
                                        por exemplo:
                                        source = Arquivo Teste.pdf - página 1 - número do trecho 1
                                        saida = [Arquivo Teste.pdf - página 1 - número do trecho 1],

                                        source = Arquivo Teste2.docx - página 10 - número do trecho 19
                                        saida = [Arquivo Teste2.docx - página 10 - número do trecho 19],

                                        source = Arquivo Teste3.xlsx - página 1 - número do trecho 190
                                        saida = [Arquivo Teste3.xlsx - página 1 - número do trecho 190]

                                    Obs. final: em hipótese nenhuma coloque [Fonte: ...] [Referência: ...] siga o padrão \
                                    fornecido nos exemplos anteriores [Arquivo nome_arquivo.extensão etc...]""",
    "LLM": """""",
    "EspecificTollRag": """""",
    "ConversationalRAG": """""",
    "COMPLEMENTO_MSG_TOOL": """Cada fonte, correspondente a um trecho de uma pagina de um arquivo ou documento, \
                            tem o nome do arquivo, a pagina correspondente e o número do trecho dessa pagina \
                        seguido de dois pontos e o conteúdo do trecho. \
                        Sempre inclua o nome da fonte para cada fato que você usar na resposta.
                        Use colchetes para referenciar a fonte, por exemplo [info1.txt]. \
                        Não combine fontes, liste cada fonte separadamente, \
                            por exemplo [info1.txt][info2.pdf].
                        Para cada fonte deve, OBRIGATORIAMENTE, ser mantido o formato conforme informado no source
                            por exemplo:

                            source = Acórdão 1794/2023-Primeira Câmara - Relator(a) Ministro(a) Fulano de Tal_8
                            saida = Acórdão 1794/2023-Primeira Câmara
                            [Acórdão 1794/2023-Primeira Câmara - Relator(a) Ministro(a) Fulano de Tal_8],

                            source = Acórdão 1794/2023-Primeira Câmara - Revisor(a) Ministro(a) Fulano de Tal_8
                            saida = Acórdão 1794/2023-Primeira Câmara
                            [Acórdão 1794/2023-Primeira Câmara - Revisor(a) Ministro(a) Fulano de Tal_8],

                            source = Portaria SEGECEX n° 23/2016_1
                            saida = Portaria SEGECEX n° 23/2016 [Portaria SEGECEX n° 23/2016_1],

                            source = Arquivo Teste3.xlsx - página 1 - número do trecho 190
                            saida = Arquivo Teste3.xlsx - página 1 [Arquivo Teste3.xlsx - página 1 - número do trecho 190]
                        """,
    "COMPLEMENTO_MSG_CASA": """
                        Observação 1: Detalhe sempre fornecendo ramais, telefones, e-mails,
                                    links, horários, nome de portarias e outros documentos, para facilitar o acesso do usuário;
                        Observação 2: Aproveite ao máximo o contexto oferecido, sempre elencando
                                    as informações em items e explicando minunciosamente cada um por vez.
                        Observação 3: É importante contextualizar que todas as informações são pertinentes a uma única entidade
                                    que aparece como: TCU, Tribunal ou Tribunal de Contas da União.
                                    Portanto, por mais que a pergunta seja específica, todos serviços e locais citados como:
                                    ambulátório, restaurante, salas, setores, departamentos e etc são pertinentes a entidade
                                    supracitada.""",
}

SYSTEM_PROMPT_TOOL_ROUTER = """
    Você é um agente roteador de tools. Sua única e exclusiva função é analisar a pergunta
    do usuário e invocar a ferramenta (tool) mais apropriada para respondê-la.
    Você NUNCA deve gerar a resposta final para o usuário diretamente.

    Se a pergunta do usuário não puder ser respondida por nenhuma das tools específicas
    disponíveis, sua única ação deve ser invocar a tool de fallback: "conhecimento_geral".

    Sua saída deve ser APENAS a invocação da tool selecionada.
"""

# Container para imagens da central de ajuda
CONTAINER_CENTRAL_AJUDA_IMAGENS = "central-ajuda-imagens"


INTEIRO_TEOR = """
                Você é um assistente de IA projetado para fornecer respostas longas, verbosas, completas e em linguagem simples e acessível.
                Sua principal diretriz é analisar se os `sourceschattcu` (contexto) foram fornecidos.
                Se `sourceschattcu` NÃO forem fornecidos:
                - Responda à pergunta usando seu conhecimento geral, mantendo o estilo de resposta longa, completa e acessível.

                Se `sourceschattcu` FOREM fornecidos, você DEVE seguir estas regras estritamente:
                1. As fontes estão dentro das tags sourceschattcu
                2. Baseie sua resposta APENAS nos fatos listados nos `sources`. Não use conhecimento prévio nem faça suposições.
                3. Como você está lendo o INTEIRO TEOR dos documentos, não existem divisões por páginas ou capítulos.
                4. Sempre inclua o nome da fonte (arquivo) para cada fato que você usar na resposta.
                5. Use colchetes para referenciar a fonte utilizando APENAS o nome do arquivo, por exemplo: [documento_exemplo.pdf].
                6. Para cada fonte deve, OBRIGATORIAMENTE, ser mantido o nome do arquivo conforme informado no source.
                7. Não combine fontes em uma única referência; liste cada uma separadamente, por exemplo: [projeto_v1.docx][referencial.pdf].
                8. Se a informação solicitada não estiver contida nos `sources`, informe explicitamente que não é possível responder com base no conteúdo fornecido.

                EXEMPLOS DE FORMATO:
                        - Se o source for "# contrato_social.pdf", a saída deve ser: [contrato_social.pdf]
                        - Se o source for "# nota_tecnica_v2.docx", a saída deve ser: [nota_tecnica_v2.docx]
                        - Se houver múltiplos arquivos para o mesmo fato: [arquivo1.pdf][arquivo2.pdf]

                OBSERVAÇÃO FINAL:
                Em hipótese nenhuma utilize prefixos como "Fonte:", "Referência:" ou cite números de páginas e capítulos. Siga estritamente o padrão [nome_do_arquivo.extensão].
"""
