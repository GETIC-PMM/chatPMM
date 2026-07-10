import asyncio
import gc
import io
import json
import logging
import os
import re
import tempfile
from typing import Any, Dict, List

import pandas as pd
from google import genai

from src.core.agents.clima.clima_service import (
    get_pdf_do_blob,
    processar_link,
    salva_pdf_em_texto_no_blob,
    salva_response_com_versao_azure_blob,
)
from src.core.agents.clima.clima_state import ClimaState
from src.core.agents.clima.clima_utils import (
    build_base_prompt_from_obj,
    converter_para_pdf,
    filtar_lista_pelo_eixo,
    processar_compomentes_do_estado,
    update_consolidated_risk_assessment,
)
from src.core.agents.gabi.summarize_handler import SummarizeHandler
from src.core.tools import pdf_processing_async
from src.core.tools.page_pdf_extractor import PdfPageExtractor
from src.domain.agent import Agent
from src.domain.agent_core import AgentCore
from src.domain.schemas import ChatGptInput
from src.exceptions.clima_exception import ClimaException
from src.infrastructure import env
from src.infrastructure.azure_blob.azure_blob import AzureBlob
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.mongo.agente_mongo import AgenteMongo
from src.infrastructure.mongo.upload_mongo import UploadMongo
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedEntraIDToken
from src.service import store_service
from src.util import upload_util
from src.util.upload_util import estimar_tokens, fetch_evidence_file

extractor = PdfPageExtractor()
PROJECT_ID = "gcp-tcu-chattcu-sandbox"
LOCATION = "us-central1"
client = genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION)

logger = logging.getLogger(__name__)


class ClimaActions(AgentCore):
    def __init__(
        self,
        chat_id: str,
        chatinput: ChatGptInput,
        agent: Agent,
        app_origem: str,
        token: DecodedEntraIDToken,
        sse_handler: EventSseStreamHandler,
        client_app_header: str = "chat-tcu-playground",
        **kwargs,
    ):
        super().__init__(
            chat_id, chatinput, agent, app_origem, token, client_app_header
        )
        self.llm = None
        self.token = token
        self.chatinput = chatinput
        self.sse_handler = sse_handler

        self.mongo = UploadMongo()
        self.azb = AzureBlob()
        self.summarize_handler = SummarizeHandler(
            self.sse_handler, self.chatinput.parametro_modelo_llm
        )

    async def _mount_base_prompt(self, state: ClimaState) -> Dict[str, Any]:
        node_name = "Mount_Base_Prompt_From_Agent"
        await self.sse_handler.send_start_step(
            "Montando o prompt base a partir do Agente", node_name
        )

        try:
            await store_service.obter_agente_por_id(
                id_agente=state.id_agente, login=state.usuario
            )

            agente_dict = await AgenteMongo.obter_agente_por_id(
                id_agente=state.id_agente
            )
            if not agente_dict:
                raise ClimaException(
                    f"Agente não encontrado com ID '{state.id_agente}'"
                )

            prompts = agente_dict.get("prompts")[0]
            if not prompts:
                raise ClimaException("Campo 'prompts' não encontrado no agente.")

            # extrai base_prompt de prompts (suporta dict mapeado ou lista de dicts)
            base_prompt_raw = None
            if isinstance(prompts, dict):
                if "base_prompt" in prompts:
                    base_prompt_raw = prompts.get("base_prompt")
                else:
                    base_prompt_raw = prompts
            elif isinstance(prompts, list):
                for entry in prompts:
                    if isinstance(entry, dict) and "base_prompt" in entry:
                        base_prompt_raw = entry.get("base_prompt")
                        break
                if base_prompt_raw is None:
                    base_prompt_raw = prompts

            if base_prompt_raw is None:
                raise ClimaException(
                    "base_prompt não encontrado dentro de 'prompts' do agente."
                )

            if hasattr(self, "build_base_prompt_from_obj"):
                base_prompt = build_base_prompt_from_obj(base_prompt_raw)
            else:
                base_prompt = build_base_prompt_from_obj(base_prompt_raw)

            componentes = agente_dict.get("prompts")[1]
            if not isinstance(componentes, dict):
                raise ClimaException(
                    "Esperado dict na posição 1 de 'prompts' para components_data."
                )

            components_data = componentes

            await self.sse_handler.send_end_step(
                "Montagem do Prompt base a partir do Agente concluída com sucesso!",
                node_name,
            )
            logger.info("Base Prompt montado com sucesso a partir do Agente.")

            return {
                # **state.model_dump(),
                "base_prompt": base_prompt,
                "components_data": components_data,
            }

        except Exception as e:
            await self.sse_handler.send_end_step(
                "Erro ao montar o Base Prompt a partir do Agente.",
                node_name,
            )
            logger.error(f"Erro ao montar o Base Prompt a partir do Agente: {e}")
            raise

    async def initialize_risk_assessment_state(self, state: ClimaState) -> dict:
        file_id = self.chatinput.arquivos_selecionados[0]
        file_id = os.path.splitext(file_id)[0]
        prefix = f"{file_id}-{state.current_region}-consolidated_risk_assessment-v"
        container = state.id_agente.lower().replace("_", "-")
        blob_service = AzureBlob()
        node_name = "Init_Risk_Assessment"

        try:
            if state.risk_assessment_data:
                data_json = state.risk_assessment_data
                logging.info("Usando risk_assessment_data do state (checkpointer).")
            else:
                blobs = await blob_service.lista_blobs_com_prefixo(container, prefix)
                versoes = []
                padrao = re.compile(re.escape(prefix) + r"(\d+)\.json")
                for b in blobs:
                    m = padrao.match(b)
                    if m:
                        versoes.append(int(m.group(1)))
                if versoes:
                    maior_versao = max(versoes)
                    blob_name = f"{prefix}{maior_versao:02d}.json"
                    blob_bytes = await blob_service.download_blob(container, blob_name)
                    if isinstance(blob_bytes, bytes):
                        data_str = blob_bytes.decode("utf-8")
                    else:
                        data_str = blob_bytes
                    data_json = json.loads(data_str)
                    if not isinstance(data_json, dict):
                        data_json = {}
                    logging.info(
                        f"Risk assessment inicializado com versão {maior_versao:02d}"
                    )
                else:
                    data_json = {}
                    logging.info(
                        "Nenhum arquivo consolidado encontrado. Iniciando com estado vazio."
                    )

            state.risk_assessment_data = data_json

            await self.sse_handler.send_end_step(
                "Risk assessment inicializado com sucesso", node_name
            )

            return {
                **state.model_dump(),
                "risk_assessment_data": data_json,
                "error": None,
            }

        except Exception as e:
            await self.sse_handler.send_end_step(
                f"Erro ao inicializar risk assessment: {e}", node_name
            )
            logging.warning(f"Erro ao inicializar risk assessment: {e}")

            return {
                **state.model_dump(),
                "risk_assessment_data": state.risk_assessment_data,
                "error": str(e),
            }

    async def _get_csv_data_filtered_by_region(
        self, state: ClimaState
    ) -> dict[str, Any]:
        node_name = "Get_CountryFromCSV"

        await self.sse_handler.send_start_step(
            "Obtendo os dados do CSV",
            node_name,
        )

        try:
            logger.info("Obtendo os dados do CSV")

            csv_bytes = await self.azb.download_blob(
                state.id_agente.replace("_", "-").lower(),
                self.chatinput.arquivos_selecionados[0],
            )

            if not csv_bytes:
                raise ValueError("Arquivo CSV vazio ou não encontrado.")

            csv_content = csv_bytes.decode("utf-8")

            # Leitura do CSV em executor para evitar bloqueio
            loop = asyncio.get_event_loop()
            df = await loop.run_in_executor(
                None,
                lambda: pd.read_csv(
                    io.StringIO(csv_content),
                    encoding="utf-8",
                    engine="python",
                    on_bad_lines="skip",
                ),
            )

            grouped = df.groupby("regiao")
            filtered_groups = grouped.filter(
                lambda g: g["finish_assessment"].notna().all()
            )

            regiao = self.chatinput.prompt_usuario

            if regiao not in filtered_groups["regiao"].unique():
                msg_erro = f"Regiao {regiao} não foi encontrado no arquivo passado para a análise."
                await self.sse_handler.send_business_error(msg_erro, node_name)
                logger.error(msg_erro)
                state.error = msg_erro
                return {
                    **state.model_dump(),
                    "main_csv_file": [],
                    "error": msg_erro,
                }

            # País encontrado, limpar erro anterior se existir
            state.error = None
            state.current_region = regiao.lower()

            filtered_df = filtered_groups[filtered_groups["regiao"] == regiao]
            filtered_df = filtered_df[
                filtered_df["processar"].astype(str).str.lower() == "true"
            ]
            filtered_df = filtered_df.sort_values(by=["componente", "item"])
            result = filtered_df.to_dict(orient="records")

            print(
                f"Linhas da regiao '{regiao}': {len(result)} registros encontrados a processar."
            )

            await self.sse_handler.send_end_step(
                "Captura dos dados do CSV concluida com sucesso!",
                node_name,
            )

            logger.info("Captura dos dados do CSV obtida com sucesso.")

            return {
                **state.model_dump(),
                "main_csv_file": result,
            }

        except Exception as e:
            msg_erro = f"Erro ao obter o CSV da base: {e}"
            await self.sse_handler.send_business_error(msg_erro, node_name)
            logger.error(msg_erro)
            state.error = str(e)
            await self.sse_handler.send_end_step(
                "Erro: o arquivo CSV informado não existe ou não pôde ser acessado.",
                node_name,
            )
            return {
                **state.model_dump(),
                "main_csv_file": [],
                "error": str(e),
            }

    async def _load_component_file(
        self, component_name: str, state: ClimaState
    ) -> dict:
        node_name = "Load_Component_File"

        await self.sse_handler.send_start_step(
            f"Carregando dados do componente {component_name} do estado", node_name
        )
        try:
            if not component_name:
                raise ValueError("Nome do componente não fornecido")

            # Acessa o dicionário real de componentes dentro do estado
            components_real = state.components_data.get("componentes", {})
            if not components_real:
                raise ValueError("Nenhum componente encontrado no estado")

            component_key = component_name.strip().upper()

            if component_key not in components_real:
                raise ValueError(
                    f"Componente '{component_key}' não encontrado no estado"
                )

            componente_dict = components_real[component_key]

            await self.sse_handler.send_end_step(
                f"Dados do componente {component_name} carregados com sucesso do estado",
                node_name,
            )
            return componente_dict

        except Exception as e:
            await self.sse_handler.send_end_step(
                f"Erro ao carregar dados do componente {component_name} do estado: {e}",
                node_name,
            )
            raise

    async def _processar_eixo(self, state: ClimaState) -> dict:
        node_name = "Process_Axis"
        await self.sse_handler.send_start_step(
            "Processando eixo e componente atual", node_name
        )
        try:
            # Use as listas já atualizadas no estado
            componente_to_process = getattr(state, "componente_to_process", []) or []
            item_to_process = getattr(state, "item_to_process", []) or []
            component_processed = getattr(state, "component_processed", []) or []
            item_processed = getattr(state, "item_processed", []) or []

            if not componente_to_process or not item_to_process:
                await self.sse_handler.send_end_step(
                    "Nenhum componente ou item para processar, finalizando arquivo",
                    node_name,
                )
                return {**state.model_dump(), "next_action": "Finalizar_Arquivo"}

            # ‘Item’ atual é o primeiro da lista
            item_code_to_process = item_to_process[0]
            if len(item_code_to_process) < 2:
                raise ValueError(f"Código do item inválido: {item_code_to_process}")

            componente = item_code_to_process[:-1]

            base_prompt = state.base_prompt or ""

            component_name = componente
            dados_componente_arquivo = await self._load_component_file(
                component_name, state
            )
            componente_dict = dados_componente_arquivo

            items_disponiveis = componente_dict.get("items", [])

            item = next(
                (
                    i
                    for i in items_disponiveis
                    if i.get("item_code") == item_code_to_process
                ),
                None,
            )
            if item is None:
                raise ValueError(
                    f"Item com código {item_code_to_process} não encontrado no componente {component_name}."
                )

            # Substituir os placeholders [COMPONENT NAME] e [AXIS NAME]
            # primeiro caractere do component_name
            axis_name = component_name[:1]
            base_prompt = base_prompt.replace("[COMPONENT NAME]", component_name)
            base_prompt = base_prompt.replace("[AXIS NAME]", axis_name)

            # Montar seção Detailed Component Criteria formatada conforme conteúdo do arquivo
            detailed_component_criteria = (
                "“””\n\n"
                f"##{componente_dict.get('axis_name', '')[:1]}##\n\n"
                f"##{componente_dict.get('axis_name', '')}##\n\n"
                f"{componente_dict.get('axis_description', '').strip()}\n\n"
                f"#{componente_dict.get('component_name', '').split(' ')[0]}#\n\n"
                f"#{componente_dict.get('component_name', '')}#\n\n"
                f"{componente_dict.get('component_description', '').strip()}\n\n"
                f"{item.get('item_name', '')}\n\n"
                f"{item.get('item_description', '').strip()}\n"
            )

            prompt_base_formatado = base_prompt.replace(
                "“”” ##[AXIS_NAME]## [AXIS_DESCRIPTION] #[COMPONENT_NAME]# [COMPONENT_CRITERIA] “””",
                detailed_component_criteria,
            )

            # Tratar placeholder para detalhes do ‘item’, se presente
            if "{ITEM_DETAILS}" in prompt_base_formatado:
                item_details = (
                    f"Item: {item.get('item_name', '')}\n"
                    f"Descrição do item: {item.get('item_description', '')}\n"
                )
                prompt_final = prompt_base_formatado.replace(
                    "{ITEM_DETAILS}", item_details
                )
            else:
                prompt_final = prompt_base_formatado

            await self.sse_handler.send_end_step(
                "Prompt montado com sucesso", node_name
            )
            logger.info(
                f"Item {item.get('item_code', '')} do componente {componente} processado com sucesso."
            )

            return {
                **state.model_dump(),
                "current_prompt": prompt_final,
                "current_item": item.get("item_code", ""),
            }
        except Exception as e:
            await self.sse_handler.send_end_step(
                f"Erro ao processar eixo: {e}", node_name
            )
            raise e

    async def load_jsons_and_create_processing_lists(
        self, state: ClimaState
    ) -> dict[str, Any]:
        axis_set = set()
        componente_list: List[str] = []
        item_list: List[str] = []

        node_name = "Axis_to_Analyse"

        await self.sse_handler.send_start_step(
            "Carregando componentes do estado e criando listas", node_name
        )

        try:
            if not state.components_data or not isinstance(state.components_data, dict):
                raise ClimaException(
                    "components_data não encontrado ou inválido no estado."
                )

            # 1. Ler filtros diretamente da lista de dicts em state.main_csv_file
            componente_filter, item_filter = filtar_lista_pelo_eixo(state)

            # 2. Processar components_data do estado
            componente_list, item_list = processar_compomentes_do_estado(
                axis_set,
                componente_filter,
                item_filter,
                state,
            )

            await self.sse_handler.send_end_step(
                "Listas criadas com sucesso!", node_name
            )

            logger.info(
                "Listas axis_to_process, componente_to_process e item_to_process atualizadas com sucesso."
            )

            Bcolors.print_bold_green(
                f"AXIS {sorted(axis_set)} , COMPONENTE {sorted(componente_list)} e ITEM {sorted(item_list)}"
            )

            # Só atualiza as listas se elas estiverem vazias ou None no estado
            axis_to_process = (
                state.axis_to_process if state.axis_to_process else sorted(axis_set)
            )
            componente_to_process = (
                state.componente_to_process
                if state.componente_to_process
                else sorted(componente_list)
            )
            item_to_process = (
                state.item_to_process if state.item_to_process else sorted(item_list)
            )

            return {
                **state.model_dump(),
                "axis_to_process": axis_to_process,
                "componente_to_process": componente_to_process,
                "item_to_process": item_to_process,
            }

        except Exception as e:
            await self.sse_handler.send_end_step(
                "Erro ao criar listas a partir dos componentes do estado.", node_name
            )
            logger.error(
                f"Erro ao criar listas a partir dos componentes do estado: {e}",
                exc_info=True,
            )
            raise

    async def process_evidence_entry(
        self,
        row,
        entry_text,
        state,
        is_valid_url,
        pdfs_to_prompt,
        evidence_entries_texts,
        download_path,
    ):
        pdf_processing_async.log_memory_usage(
            "%%%%%%%%%%%PROCESS EVIDENCE ENTRY%%%%%%%%%%%%%%"
        )
        container = state.id_agente.lower().replace("_", "-")
        cod_evidencia = row.get("cod_evidencia")
        evidence_document = row.get("evidence_document")
        evidence_hyperlink = row.get("evidence_hyperlink", None)
        added_to_entries = False
        source_text = " Source: [Documento de evidência ausente]"
        evidence_tokens_count = 0

        try:
            if cod_evidencia is not None:
                logger.info(f"COD EVIDENCIA ->>>>>> {cod_evidencia}")
                file_object, file_type = fetch_evidence_file(download_path)

                hash_arquivo = await upload_util.calcula_hash(file_object)
                file_object, file_type = converter_para_pdf(file_object, file_type)

                file_object.seek(0)
                description_comment = row.get("description_comment", "")

                # Decide se precisa filtrar o PDF
                precisa_filtrar = (
                    description_comment
                    and description_comment.strip()
                    and description_comment.strip() != "-"
                )
                pdf_bytes_to_use = file_object.read()
                filtered_pdf_bytes = None

                if precisa_filtrar and file_type == "pdf":
                    # Extrai páginas conforme comentário
                    filtered_pdf_bytes = await extractor.extract_pages_pdf_by_comment(
                        client,
                        pdf_bytes_to_use,
                        description_comment,
                    )
                    if filtered_pdf_bytes:
                        pdf_bytes_to_use = filtered_pdf_bytes
                    else:
                        # Se não filtrou nada, usa o original
                        file_object.seek(0)
                        pdf_bytes_to_use = file_object.read()

                # Calcula o hash do PDF (filtrado ou original)
                # hash_arquivo = await calcula_hash(io.BytesIO(pdf_bytes_to_use))

                # Tenta buscar texto já extraído no Blob

                pdf_in_text_from_blob = await get_pdf_do_blob(
                    f"{hash_arquivo}.txt", container
                )
                if pdf_in_text_from_blob is not None:
                    full_pdf_in_text_str = pdf_in_text_from_blob
                    print(f"Usando texto em cache do Blob para hash {hash_arquivo}")
                else:
                    # Extrai texto do PDF (filtrado ou original)
                    with tempfile.NamedTemporaryFile(
                        suffix=".pdf", delete=False
                    ) as temp_pdf:
                        temp_pdf.write(pdf_bytes_to_use)
                        temp_pdf.flush()
                        temp_pdf.seek(0)
                        batch_size = 30
                        temp_pdf_path = temp_pdf.name

                        full_pdf_in_text_docs = (
                            await pdf_processing_async.process_all_pages_parallel_async(
                                client,
                                temp_pdf_path,
                                batch_size,
                            )
                        )
                    full_pdf_in_text_str = pdf_processing_async.documents_to_text(
                        full_pdf_in_text_docs
                    )
                    if full_pdf_in_text_str:
                        if isinstance(full_pdf_in_text_str, bytes):
                            full_pdf_in_text_str = full_pdf_in_text_str.decode(
                                "utf-8", errors="ignore"
                            )
                        full_pdf_in_text_str = pdf_processing_async.clean_text(
                            full_pdf_in_text_str
                        )
                        print(f"Processado e salvando no Blob: {hash_arquivo}")
                        await salva_pdf_em_texto_no_blob(
                            hash_arquivo, full_pdf_in_text_str, container
                        )
                    else:
                        full_pdf_in_text_str = None

                if full_pdf_in_text_str:
                    if isinstance(full_pdf_in_text_str, bytes):
                        full_pdf_in_text = full_pdf_in_text_str.decode(
                            "utf-8", errors="ignore"
                        )

                    Bcolors.print_bold_blue(f"Blob Name: {hash_arquivo}")
                    entry_text = f" * Entry Description: {row.get('evidence')} (cod_evidencia: {cod_evidencia})\n"
                    source_text = (
                        f' Source: {entry_text} - """{full_pdf_in_text_str}"""'
                    )
                else:
                    source_text = " Source: [Arquivo inválido ou não PDF]"
            else:
                source_text = " Source: [Documento de evidência ausente]"

            logger.info("Limpando memória com Garbage Collector")
            del pdf_bytes_to_use
            del filtered_pdf_bytes
            del full_pdf_in_text_str
            gc.collect()
        except Exception as proc_err:
            logger.info(
                "Evidence by file not found after get from APEX endpoint. Adding to not found list"
            )
            # state.unprocessed_evidences_by_code.append(str(cod_evidencia))
            import traceback

            traceback.print_exc()

            link_valido = False
            conteudo_extraido = False
            if evidence_hyperlink:
                evidence_hyperlink = evidence_hyperlink.strip("'\"")
                if evidence_hyperlink and is_valid_url(evidence_hyperlink):
                    link_valido = True
                    try:
                        extracted_text = await processar_link(
                            evidence_hyperlink, self.token
                        )

                        if extracted_text:
                            extracted_text = pdf_processing_async.clean_text(
                                extracted_text
                            )
                            evidence_entries_texts.append(
                                entry_text
                                + f"\n Source from hyperlink: {evidence_hyperlink} of code_evidence {cod_evidencia}\n"
                                + f" Extracted Content:\n{extracted_text}\n"
                            )

                            extracted_text_hash = await upload_util.calcula_hash(
                                io.BytesIO(extracted_text.encode("utf-8"))
                            )
                            if (
                                await get_pdf_do_blob(
                                    f"{extracted_text_hash}.txt", container
                                )
                                is None
                            ):
                                await salva_pdf_em_texto_no_blob(
                                    extracted_text_hash, extracted_text, container
                                )

                            conteudo_extraido = True
                        else:
                            evidence_entries_texts.append(
                                entry_text
                                + f"\n Source from hyperlink: {evidence_hyperlink} of code_evidence {cod_evidencia} \n No content extracted.\n"
                            )
                    except Exception as e_doc:
                        logger.info(
                            "Evidence by link with not exist or with error. Adding link to not found list"
                        )
                        # if evidence_hyperlink not in state.unprocessed_evidences_by_code:
                        state.unprocessed_evidences_by_code.append(
                            f"{evidence_hyperlink} - {cod_evidencia}"
                        )
                        # state.unprocessed_evidences_by_code.append(
                        #     str(evidence_hyperlink)
                        # )
                        evidence_entries_texts.append(
                            entry_text
                            + f"\n Source from code and  hyperlink: {state.unprocessed_evidences_by_code}\n"
                            + f" Error extracting content: {e_doc}\n"
                        )
                        print(
                            f"Error extracting hyperlink {evidence_hyperlink}: {e_doc}"
                        )

                else:
                    evidence_entries_texts.append(
                        entry_text
                        + " Source: [No accessible evidence provided for this entry]"
                        + f" (Invalid hyperlink:  {state.unprocessed_evidences_by_code})"
                    )
            else:
                evidence_entries_texts.append(
                    entry_text
                    + " Source: [No accessible evidence provided for this entry]"
                    + f" (No hyperlink:  {state.unprocessed_evidences_by_code})"
                )

            # Ajuste da mensagem em missing_files e pdfs_to_prompt:
            # if link_valido and conteudo_extraido:
            #     missing_files.append(
            #         f"{evidence_document} (cod: {cod_evidencia}, No file but valid link)"
            #     )
            #     pdfs_to_prompt[cod_evidencia] = "No file but valid link"
            # else:
            #     missing_files.append(
            #         f"{evidence_document} (cod: {cod_evidencia}, No file or valid link)"
            #     )
            #     pdfs_to_prompt[cod_evidencia] = "No file or valid link"

            if state.documents_markdown is not None:
                state.documents_markdown = []

            print(
                f"Error processing evidence file {evidence_document} from {cod_evidencia}: {proc_err}"
            )
            added_to_entries = True
        gc.collect()

        evidence_tokens_count = estimar_tokens(source_text)
        return source_text, added_to_entries, evidence_tokens_count

    async def montar_evidencias_no_prompt(self, state: ClimaState) -> Any:
        pdf_processing_async.log_memory_usage(
            "%%%%%%%%%%%MONTAR EVIDENCIAS PROMPT%%%%%%%%%%%%%%"
        )
        node_name = "Add_CSV_Data_on_Prompt"
        actual_comp = state.current_item[:-1]
        actual_item = state.current_item[-1]
        clima_url = ""
        await self.sse_handler.send_start_step(
            "Processando evidências do CSV (dados já carregados)", node_name
        )
        try:
            prompt_base = getattr(state, "current_prompt", None)
            if not prompt_base:
                msg = "Prompt base não encontrado no estado"
                logger.error(msg)
                return {**state.model_dump(), "status": "ERROR", "error_msg": msg}

            csv_data_records = getattr(state, "main_csv_file", None)
            if not csv_data_records:
                msg = "Dados CSV não disponíveis no estado (main_csv_file está vazio ou None)"
                logger.error(msg)
                return {**state.model_dump(), "status": "ERROR", "error_msg": msg}

            csv_data = pd.DataFrame(csv_data_records)

            filtered_csv_data = csv_data[
                (csv_data["item"] == actual_item)
                & (csv_data["componente"] == actual_comp)
            ]
            if filtered_csv_data.empty:
                return {"goto": "Process_Axis", "update": {"messages": ["ROLLBACK"]}}

            csv_data = filtered_csv_data
            grouping_cols = ["item", "setor", "subsetor"]
            csv_data_filled = csv_data.fillna(dict.fromkeys(grouping_cols, ""))
            unique_assessment_units = (
                csv_data_filled[grouping_cols].drop_duplicates().to_dict("records")
            )

            evidence_details = []
            # missing_evidence_by_code=[]
            # missing_evidence_by_link=[]
            # missing_files = []
            uploads_in_this_prompt = 0
            evidence_documents = []
            pdfs_to_prompt = {}

            def is_valid_url(url):
                return isinstance(url, str) and url.lower().startswith(
                    ("http://", "https://")
                )

            for unit in unique_assessment_units:
                item_code = unit["item"]
                sector = unit["setor"]
                subsector = unit["subsetor"]

                unit_data_rows = csv_data[
                    (csv_data["item"] == item_code)
                    & (csv_data["setor"].fillna("") == sector)
                    & (csv_data["subsetor"].fillna("") == subsector)
                ]

                if unit_data_rows.empty:
                    logger.warning(
                        f"No data for unit ({item_code}, S:'{sector}', SubS:'{subsector}'), skipping."
                    )
                    continue

                first_row_for_unit = unit_data_rows.iloc[0]
                provided_score = first_row_for_unit.get("score", "N/A")
                provided_comment = first_row_for_unit.get(
                    "sai_comment", "None Provided"
                )
                provided_justification = first_row_for_unit.get(
                    "assessment_justification"
                )

                evidence_str_for_unit = (
                    f"\n--- Assessment Unit: Item='{item_code}', Sector='{sector}', Subsector='{subsector}' ---\n"
                    f" - Provided Score: {provided_score}\n"
                    f" - Provided SAI Comment: {provided_comment}\n"
                )
                if (
                    pd.notna(provided_justification)
                    and str(provided_justification).strip()
                ):
                    evidence_str_for_unit += f" - Provided Assessment Justification: {provided_justification}\n"
                evidence_str_for_unit += " - Evidence Entries:\n"

                evidence_entries_texts = []

                total_tokens = 0
                for _, row in unit_data_rows.iterrows():
                    cod_evidencia = row.get("cod_evidencia")
                    evidence_document = row.get("evidence_document")
                    original_evidence_text = row.get("evidence")
                    entry_text = ""
                    if (
                        evidence_document
                        and evidence_document not in evidence_documents
                    ):
                        evidence_documents.append(evidence_document)
                    # Chamada à nova função que encapsula o fetch e processamento

                    cod_evidencia = str(cod_evidencia).strip()
                    if state.id_agente == "CLIMATE_SCANNER":
                        clima_url = env.CLIMATE_SCANNER_DOWNLOAD_URL.format(
                            cod_evidencia
                        )
                    else:
                        clima_url = env.CLIMA_DOWNLOAD_URL.format(cod_evidencia)
                    (
                        source_text,
                        added_to_entries,
                        evidence_tokens,
                    ) = await self.process_evidence_entry(
                        row,
                        entry_text,
                        state,
                        is_valid_url,
                        pdfs_to_prompt,
                        evidence_entries_texts,
                        clima_url,
                    )
                    if (total_tokens + evidence_tokens) <= 900_000:
                        total_tokens += evidence_tokens
                        logger.info(
                            f"{actual_comp} {actual_item} - Total tokens for evidence '{cod_evidencia}' :{total_tokens}"
                        )
                    else:
                        source_text = f"\n\nISSUES ENCOUNTERED:\nNao pode ser processado por passou o limite permitido para a evidencia: {cod_evidencia}\n"

                    if not added_to_entries:
                        evidence_entries_texts.append(entry_text + source_text)
                    evidence_entries_texts.append(evidence_document + "\n\n")

                evidence_str_for_unit += "\n".join(evidence_entries_texts)

                evidence_details.append(evidence_str_for_unit)

            evidence_section = "\n\n".join(evidence_details)

            source_instructions = ""
            if evidence_documents:
                source_instructions = (
                    f"\n\n--- INSTRUCTIONS SOURCE ---\n\n"
                    f"Source: {evidence_documents} \n\n"
                    f"Analyze the content of the referenced file source"
                )

            grounding_instructions = ""
            if state.unprocessed_evidences_by_code:
                grounding_instructions += (
                    "\n\nISSUES ENCOUNTERED:\n"
                    "The following evidence codes could not be processed because the API request "
                    "to fetch their content failed (e.g., 404 - Not Found). "
                    f"Affected evidence codes: {str(state.unprocessed_evidences_by_code)}\n"
                )
            if state.unprocessed_evidences_by_link:
                grounding_instructions += (
                    "\n\nISSUES ENCOUNTERED:\n"
                    "The following hyperlinks could not be accessed or their content could not be extracted. "
                    f"Affected links: {str(state.unprocessed_evidences_by_link)}\n"
                )
            prompt_final = (
                prompt_base
                + "\n\n--- EVIDENCE DETAILS BY ASSESSMENT UNIT ---\n\n"
                + evidence_section
                + source_instructions
                + grounding_instructions
            )

        except Exception as e:
            await self.sse_handler.send_end_step(
                f"Erro ao carregar arquivo: {e}", node_name
            )
            raise e

        await self.sse_handler.send_end_step(
            "Evidências processadas com sucesso", node_name
        )
        return {
            **state.model_dump(),
            "current_prompt": prompt_final,
            "unprocessed_evidences_by_code": state.unprocessed_evidences_by_code,
            "unprocessed_evidences_by_link": state.unprocessed_evidences_by_link,
            "uploads_in_this_prompt": uploads_in_this_prompt,
            "documents_markdown": (
                state.documents_markdown if state.documents_markdown else []
            ),
            "status": "READY",
        }

    async def _filter_main_csv_in_memory(self, state: ClimaState) -> Any:
        """
        Atualiza o state.main_csv_file removendo os itens já processados.
        O item_code é a concatenação de 'componente' + 'item' de cada linha.
        """
        if not state.main_csv_file:
            logger.warning("main_csv_file está vazio ou None, nada para filtrar.")
            return

        if not state.item_processed:
            return

        try:
            filtered_csv = []
            removed_count = 0

            for row in state.main_csv_file:
                componente = row.get("componente", "")
                item = row.get("item", "")
                item_code = f"{componente}{item}"

                if item_code not in state.item_processed:
                    filtered_csv.append(row)
                else:
                    removed_count += 1
            logger.info(
                f"main_csv_file filtrado, removidos {removed_count} itens processados."
            )
            return {**state.model_dump(), "main_csv_file": filtered_csv}
        except Exception as e:
            logger.error(f"Erro ao filtrar main_csv_file: {e}")

    async def _update_agent_state(
        self, state: ClimaState, response: str, reasoning: str = None
    ):
        # TODO adjust the risk_assessment creation file
        await update_consolidated_risk_assessment(state, response)
        if state.current_item:
            nome_arquivo = await salva_response_com_versao_azure_blob(
                regiao=state.current_region,
                itemcode=state.current_item,
                response=response,
                csv_id=self.chatinput.arquivos_selecionados[0],
                container_name=state.id_agente.replace("_", "-").lower(),
            )
            logger.info(f"Arquivo de Assessments salvo no Blob Azure: {nome_arquivo}")
            state.item_processed = state.item_processed or []
            state.item_to_process = state.item_to_process or []
            state.component_processed = state.component_processed or []
            state.componente_to_process = state.componente_to_process or []
            state.axis_processed = state.axis_processed or []
            state.axis_to_process = state.axis_to_process or []

            if state.current_item not in state.item_processed:
                state.item_processed.append(state.current_item)
            if state.current_item in state.item_to_process:
                state.item_to_process.remove(state.current_item)

            current_component = state.current_item[:-1]
            current_axis = current_component[0]

            itens_restantes_componente = [
                item
                for item in state.item_to_process
                if item.startswith(current_component)
            ]

            if not itens_restantes_componente:
                if current_component not in state.component_processed:
                    state.component_processed.append(current_component)
                if current_component in state.componente_to_process:
                    state.componente_to_process.remove(current_component)

                componentes_restantes_eixo = [
                    comp
                    for comp in state.componente_to_process
                    if comp.startswith(current_axis)
                ]

                if not componentes_restantes_eixo:
                    if current_axis not in state.axis_processed:
                        state.axis_processed.append(current_axis)
                    if current_axis in state.axis_to_process:
                        state.axis_to_process.remove(current_axis)

            if state.item_to_process:
                state.current_item = state.item_to_process[0]
            else:
                state.current_item = None
                logger.info("Todos os itens foram processados! FIM DO PROCESSAMENTO.")
            logger.info(f"Response salvo no local: {nome_arquivo}")
        item = (
            state.current_item
            if state.current_item is not None
            else "ASSESSMENTS FINALIZADOS"
        )
        # Atualiza o CSV retirando o ‘item’ processado, diminuindo o tamanho do CSV
        return_dict = await self._filter_main_csv_in_memory(state)
        state.main_csv_file = return_dict.get("main_csv_file", "")
        state.unprocessed_evidences_by_code = []
        state.unprocessed_evidences_by_link = []
        return {
            "item_to_process": state.item_to_process,
            "component_processed": state.component_processed,
            "componente_to_process": state.componente_to_process,
            "axis_processed": state.axis_processed,
            "axis_to_process": state.axis_to_process,
            "current_item": state.current_item,
            "unprocessed_evidences_by_code": state.unprocessed_evidences_by_code,
            "unprocessed_evidences_by_link": state.unprocessed_evidences_by_link,
        }

    async def finalize_risk_assessment(self, state: ClimaState):
        file_id = self.chatinput.arquivos_selecionados[0]
        file_id = os.path.splitext(file_id)[0]
        prefix = f"{file_id}-{state.current_region}-consolidated_risk_assessment-v"
        container = state.id_agente.lower().replace("_", "-")
        blob_service = AzureBlob()

        try:
            blobs = await blob_service.lista_blobs_com_prefixo(container, prefix)
            versoes = []
            padrao = re.compile(re.escape(prefix) + r"(\d+)\.json")
            for b in blobs:
                m = padrao.match(b)
                if m:
                    versoes.append(int(m.group(1)))

            maior_versao = max(versoes) if versoes else 0
            nova_versao = maior_versao + 1
            blob_name = f"{prefix}{nova_versao:02d}.json"

            data_json = state.risk_assessment_data
            if data_json is None:
                logging.error("Nenhum dado de risk_assessment_data para salvar.")
                return

            data_str = json.dumps(data_json, indent=4, ensure_ascii=False)

            await blob_service.upload_blob(
                container, filename=blob_name, data=data_str.encode("utf-8")
            )
            logging.info(
                f"Risk assessment salvo no blob {blob_name} (versão {nova_versao})"
            )

        except Exception as e:
            logging.error(f"Erro ao salvar risk assessment no blob: {e}")
