import asyncio
from typing import List

from fastapi import Request, UploadFile
from starlette.datastructures import UploadFile

from src.core.agents.tic.tic_state import AnalisePrestacaoContas
from src.domain.schemas import ChatGptInput
from src.domain.status_processamento_enum import StatusProcessamento
from src.infrastructure.azure_blob.azure_blob import AzureBlob
from src.infrastructure.env import CONTAINER_NAME, get_modelo_padrao
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.mongo.processamento_mongo import ProcessamentoMongo
from src.service.agent_service import executar_agente, save_agent_files_to_blob


class ProcessamentoService:
    def __init__(
        self,
        agent_id: str = None,
        files: List[UploadFile] = None,
        request: Request = None,
        acao_ao_finalizar: dict = None,
    ):
        self.agent_id = agent_id
        self.files = files
        self.request = request
        self.acao_ao_finalizar = acao_ao_finalizar

    async def iniciar_processamento(self):
        mongo = ProcessamentoMongo()
        analise = AnalisePrestacaoContas()

        id_processamento = await mongo.criar_registro_processamento(
            agent_id=self.agent_id, acao_referencia=self.acao_ao_finalizar
        )

        saved_files = await save_agent_files_to_blob(
            self.files, container_name=CONTAINER_NAME
        )

        asyncio.create_task(
            self._processar_em_background(id_processamento, analise, saved_files)
        )

        return str(id_processamento)

    async def _processar_em_background(self, id_processamento, analise, file_ids):
        mongo = ProcessamentoMongo()
        analise.processamento_id = id_processamento
        analise.modelo = get_modelo_padrao(self.request.state.decoded_token)

        try:
            print(f"Processando arquivos para o agente {self.agent_id}...")

            azure_blob = AzureBlob()
            files_recriados = []

            for file_id in file_ids:
                file_stream = await azure_blob.download_blob_as_stream(
                    container_name=CONTAINER_NAME, filename=file_id
                )
                files_recriados.append(UploadFile(filename=file_id, file=file_stream))

            analise.arquivo_id = file_ids[0]

            is_accept_requested_applicationjson = (
                "application/json" in self.request.headers.get("Accept", "").lower()
            )

            sse_handler = EventSseStreamHandler(is_accept_requested_applicationjson)

            await executar_agente(
                token=self.request.state.decoded_token,
                app_origem=self.request.state.decoded_token.azp,
                agent_id=self.agent_id,
                client_app_header=self.request.headers.get("X-Client-App"),
                sse_handler=sse_handler,
                files=files_recriados,
                chat_input=ChatGptInput(
                    parametro_modelo_llm=get_modelo_padrao(
                        self.request.state.decoded_token
                    ),
                    prompt_usuario="",
                ),
                processamento=analise,
            )

            await mongo.atualizar_status_processamento(
                id_processamento, StatusProcessamento.FINALIZADO.value, None
            )

        except Exception as e:
            await mongo.atualizar_status_processamento(
                id_processamento, StatusProcessamento.FALHA.value, str(e)
            )
            raise e

    async def buscar_processamento_por_id(self, id_processamento):
        mongo = ProcessamentoMongo()
        processamento = await mongo.buscar_processamento_por_id(id_processamento)

        if (
            processamento
            and processamento.get("status") == StatusProcessamento.FINALIZADO.value
        ):
            acao_ao_finalizar = processamento.get("acao_ao_finalizar")
            if acao_ao_finalizar:
                resultado_acao = await self.executar_acao(
                    acao_ao_finalizar, processamento
                )

                from fastapi.responses import StreamingResponse

                if isinstance(resultado_acao, StreamingResponse):
                    return resultado_acao

        return processamento

    async def executar_acao(self, acao_referencia, processamento):
        try:
            if isinstance(acao_referencia, dict):
                modulo_nome = acao_referencia.get("modulo")
                funcao_nome = acao_referencia.get("funcao")
                parametros = acao_referencia.get("parametros", {})

                if modulo_nome and funcao_nome:
                    import importlib

                    modulo = importlib.import_module(modulo_nome)

                    funcao = getattr(modulo, funcao_nome)

                    if parametros:
                        if (
                            "processamento_id" not in parametros
                            and "id" in processamento
                        ):
                            parametros["processamento_id"] = processamento["id"]

                        resultado = await funcao(**parametros)
                    else:
                        if "_id" in processamento:
                            resultado = await funcao(
                                processamento_id=processamento["_id"]
                            )
                        else:
                            resultado = await funcao()

                    print(f"Ação executada com sucesso: {modulo_nome}.{funcao_nome}")
                    return resultado
            else:
                print(f"Formato de ação não suportado: {acao_referencia}")
        except Exception as e:
            print(f"Erro ao executar ação: {e}")

        return None
