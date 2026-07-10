from datetime import datetime
from http.client import OK
from typing import Dict, List, Set

from azure.storage.blob import BlobServiceClient
from fastapi.responses import JSONResponse

from src.conf.env import get_configs
from src.domain.schemas import ItemSistemaV2
from src.infrastructure.lang_graph.command.command import Command
from src.infrastructure.lang_graph.dto.command_dtos import ComponentConfigRequestDTO
from src.infrastructure.mongo.upload_mongo import UploadMongo
from src.infrastructure.security_tokens import DecodedToken

configs = get_configs()

CONNECT_STR = (
    f"DefaultEndpointsProtocol=https;AccountName={configs.AZURE_BLOB_STG_NAME};"
    f"AccountKey={configs.AZURE_BLOB_STG_KEY.get_secret_value()};"
    "EndpointSuffix=core.windows.net"
)
CONTAINER_NAME = "e-controle"


class EControleGetPastasCommand(Command):
    """Comando com 2 operações separadas para listar pastas e arquivos do container e-controle.

    Acessa diretamente o Blob Storage Azure: https://stchattcudev.blob.core.windows.net/e-controle

    1. LISTAR PASTAS: lista as pastas/ações de controle (prefixos no Blob)
    2. LISTAR ARQUIVOS: lista os arquivos de uma pasta específica

    Uso via endpoint /vote/command/:

    Para listar pastas:
    {
        "command": "e_controle_get_pastas_command",
        "content_object": {
            "component_name": "e_controle_pastas",
            "content_data": [{"operacao": "listar_pastas"}]
        }
    }

    Para listar arquivos de uma pasta:
    {
        "command": "e_controle_get_pastas_command",
        "content_object": {
            "component_name": "e_controle_pastas",
            "content_data": [{"operacao": "listar_arquivos", "pasta_nome": "881"}]
        }
    }
    """

    def __init__(
        self,
        component_config_dto: ComponentConfigRequestDTO,
        decoded_token: DecodedToken,
    ):
        self.component_config_dto = component_config_dto
        self.decoded_token = decoded_token

    def __get_blob_service_client(self) -> BlobServiceClient:
        """Obtém cliente do Blob Service."""
        return BlobServiceClient.from_connection_string(CONNECT_STR)

    async def execute(self) -> JSONResponse:
        """Executa o comando baseado na operação solicitada."""
        username = self.decoded_token.login
        operacao = "listar_pastas"
        pasta_nome_filtro = None
        content_data = (
            self.component_config_dto.content_data if self.component_config_dto else []
        )

        if isinstance(content_data, list) and len(content_data) > 0:
            operacao = content_data[0].get("operacao", "listar_pastas")
            pasta_nome_filtro = content_data[0].get("pasta_nome")

        resultado: List[ItemSistemaV2] = []

        if operacao == "listar_pastas":
            resultado = await self._listar_pastas(username)
        elif operacao == "listar_arquivos" and pasta_nome_filtro:
            resultado = await self._listar_arquivos(username, pasta_nome_filtro)

        resultado_json = [item.model_dump() for item in resultado]
        return JSONResponse(content=resultado_json, status_code=OK)

    async def _listar_pastas(self, username: str) -> List[ItemSistemaV2]:
        """Lista as pastas (prefixos) do container e-controle."""
        blob_service_client = self.__get_blob_service_client()
        container_client = blob_service_client.get_container_client(
            container=CONTAINER_NAME
        )

        if not container_client.exists():
            return []

        pastas_set: Set[str] = set()

        for blob in container_client.list_blobs():
            blob_name = blob.name
            if "/" in blob_name:
                pasta = blob_name.split("/")[0]
                pastas_set.add(pasta)

        pastas_sorted = sorted(list(pastas_set))
        pastas_v2: List[ItemSistemaV2] = []

        for pasta_nome in pastas_sorted:
            pasta_v2 = ItemSistemaV2(
                id=pasta_nome,
                nome=pasta_nome,
                usuario=username,
                st_removido=False,
                id_pasta_pai=-1,
                st_arquivo=False,
                data_criacao=datetime.now().isoformat(),
            )
            pastas_v2.append(pasta_v2)

        return pastas_v2

    async def _listar_arquivos(
        self, username: str, pasta_nome: str
    ) -> List[ItemSistemaV2]:
        """Lista os arquivos de uma pasta específica com nomes reais do MongoDB."""

        username_lower = username.lower()

        arquivos_mongo = await UploadMongo.listar_tudo(usr=username, arquivos=True)
        if not arquivos_mongo:
            arquivos_mongo = await UploadMongo.listar_tudo(
                usr=username_lower, arquivos=True
            )

        mongo_map: Dict[str, Dict] = {}
        for arq_mongo in arquivos_mongo:
            nome_blob = arq_mongo.get("nome_blob")
            if nome_blob:
                mongo_map[nome_blob] = arq_mongo

        blob_service_client = self.__get_blob_service_client()
        container_client = blob_service_client.get_container_client(
            container=CONTAINER_NAME
        )

        if not container_client.exists():
            return []

        prefixo = f"{pasta_nome}/"
        arquivos_v2: List[ItemSistemaV2] = []

        for blob in container_client.list_blobs(name_starts_with=prefixo):
            blob_name = blob.name
            nome_arquivo_hash = blob_name.replace(prefixo, "", 1)

            if nome_arquivo_hash.endswith("/"):
                continue

            tamanho_bytes = blob.size if hasattr(blob, "size") else 0
            arq_data = mongo_map.get(nome_arquivo_hash)

            if arq_data:
                nome_real = arq_data.get("nome", nome_arquivo_hash)
                mongo_id = str(arq_data.get("_id", blob_name))
                status = arq_data.get("status", "PRONTO")
                data_criacao = arq_data.get("data_criacao")
                tipo_midia = arq_data.get("tipo_midia")
                tamanho_mongo = arq_data.get("tamanho")
            else:
                nome_real = nome_arquivo_hash
                mongo_id = blob_name
                status = "PRONTO"
                data_criacao = (
                    blob.last_modified.isoformat()
                    if hasattr(blob, "last_modified")
                    else None
                )
                tipo_midia = (
                    blob.content_settings.content_type
                    if hasattr(blob, "content_settings")
                    else None
                )
                tamanho_mongo = None

            arq_v2 = ItemSistemaV2(
                id=mongo_id,
                nome=nome_real,
                usuario=username,
                st_removido=False,
                id_pasta_pai=pasta_nome,
                st_arquivo=True,
                nome_blob=nome_arquivo_hash,
                tamanho=tamanho_mongo or str(tamanho_bytes),
                data_criacao=data_criacao,
                tipo_midia=tipo_midia,
                status=status,
            )
            arquivos_v2.append(arq_v2)

        return arquivos_v2
