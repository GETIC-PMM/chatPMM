import base64
import io
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Type

from fastapi import HTTPException
from pydantic import BaseModel, Field, create_model

from src.conf.env import get_configs
from src.domain.agent_core import AgentCore
from src.domain.llm.rag.engine_factory import EngineFactory
from src.domain.llm.tools.image_handler import verificar_modelo_com_imagem
from src.domain.mensagem import MensagemAdapter
from src.domain.papel_enum import PapelEnum
from src.domain.schemas import (
    TYPE_MAP,
    ChatGptInput,
    ChatInput,
    FiltrosChat,
    MessageOut,
    PaginatedChatsResponse,
)
from src.exceptions import BusinessException
from src.infrastructure.azure_blob.azure_blob import AzureBlob
from src.infrastructure.elasticsearch.elasticsearch import ElasticSearch
from src.infrastructure.env import (
    CONTAINER_NAME,
    FUSO_HORARIO,
    INDICE_ELASTIC,
    MODELOS,
    get_modelo_padrao,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.mongo.compatilhamento_mongo import CompartilhamentoMongo
from src.infrastructure.mongo.feedback_metadata_mongo import (
    FeedbackMetadataMongo,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedToken
from src.service.image_service import salva_imagem_no_blob
from src.service.quota_service import verify_quota
from src.util.app_verification import verificar_app_origem
from src.util.modelo_util import buscar_modelo
from src.util.modelos_validation import ModelosValidation

configs = get_configs()
logger = logging.getLogger(__name__)


VERBOSE = True

MSG_USR_NAO_IDENTIFICADO = "Não foi possível identificar o usuário!"


def __create_elastic_search():
    return ElasticSearch(
        configs.ELASTIC_LOGIN.get_secret_value(),
        configs.ELASTIC_PASSWORD.get_secret_value(),
        configs.ELASTIC_URL,
        INDICE_ELASTIC,
    )


def __create_azure_blob_client():
    return AzureBlob()


class OpenAICompatibleModel(BaseModel):
    """Base model que garante compatibilidade com o strict mode do OpenAI,
    adicionando todos os campos em 'required' (campos opcionais usam tipo nullable)."""

    @classmethod
    def model_json_schema(cls, **kwargs):
        schema = super().model_json_schema(**kwargs)
        return cls.__patch_schema(schema)

    @classmethod
    def __patch_schema(cls, schema: dict) -> dict:
        # Aplica recursivamente nos modelos aninhados ($defs)
        for definition in schema.get("$defs", {}).values():
            cls.__patch_schema(definition)

        # Adiciona required no nível atual se houver propriedades definidas e desabilita additionalProperties
        if "properties" in schema:
            schema["required"] = list(schema["properties"].keys())
            schema["additionalProperties"] = False

        return schema


def __build_model_from_schema(model_name: str, schema_dict: dict) -> Type:
    """
    Constrói um modelo Pydantic a partir de um dict de schema JSON.
    Suporta objetos aninhados e arrays de objetos recursivamente.
    """
    properties = schema_dict.get("properties", {})
    required_fields = schema_dict.get("required", [])
    fields = {}

    for name, prop in properties.items():
        t = __get_python_type(prop, field_name=name)
        desc = (
            prop.get("description", f"O campo {name}")
            if isinstance(prop, dict)
            else getattr(prop, "description", f"O campo {name}")
        )

        if name in required_fields:
            fields[name] = (t, Field(..., description=desc))
        else:
            fields[name] = (Optional[t], Field(default=None, description=desc))

    return __create_structured_model(model_name, fields)


# def __get_python_type(prop: Any) -> Type:
#     """Traduz o JSON Schema para tipos Python."""

#     prop_type = getattr(prop, "type", "string")

#     # Se for um array, extraímos o tipo do schema contido em 'items'
#     if prop_type == "array":
#         # Se 'items' for um dict, acessamos as chaves com .get()
#         # Se for um PropertyDefinition, usamos getattr
#         items = getattr(prop, "items", {})
#         item_type_str = (
#             items.get("type", "string")
#             if isinstance(items, dict)
#             else getattr(items, "type", "string")
#         )

#         inner_type = TYPE_MAP.get(item_type_str, str)
#         return List[inner_type]

#     # Se for um objeto simples
#     return TYPE_MAP.get(prop_type, str)


def __get_python_type(prop: Any, field_name: str = "Field") -> Type:
    """Traduz o JSON Schema para tipos Python, suportando arrays de objetos recursivamente."""

    if isinstance(prop, dict):
        prop_type = prop.get("type", "string")
        items = prop.get("items", {})
    else:
        prop_type = getattr(prop, "type", "string")
        items = getattr(prop, "items", {}) or {}

    if prop_type == "array":
        items_dict = (
            items if isinstance(items, dict) else getattr(items, "__dict__", {})
        )
        item_type_str = items_dict.get("type", "string")

        # ← array de objetos: cria modelo recursivamente
        if item_type_str == "object":
            nested_model = __build_model_from_schema(
                f"{field_name.capitalize()}Item", items_dict
            )
            return List[nested_model]

        # array de escalares
        inner_type = TYPE_MAP.get(item_type_str, str)
        return List[inner_type]

    # objeto inline como propriedade
    if prop_type == "object":
        return __build_model_from_schema(
            field_name.capitalize(), prop if isinstance(prop, dict) else {}
        )

    return TYPE_MAP.get(prop_type, str)


def __create_structured_model(name: str, fields: dict):
    # return create_model(name, __config__=ConfigDict(extra="forbid"), **fields)
    return create_model(name, __base__=OpenAICompatibleModel, **fields)


def __get_dynamic_result(inner_content: Any) -> Type:
    """Cria um modelo dinâmico para o resultado da resposta, baseado no conteúdo interno."""
    return __create_structured_model(
        "ApiResponse",
        {
            "result": (
                inner_content,
                Field(..., description="O conteúdo solicitado"),
            ),
            "metadata": (
                Optional[Dict[str, Any]],
                Field(default=None, description="Metadados da resposta"),
            ),
        },
    )


# def __get_dynamic_model(chat_input: ChatInput) -> Any:
#     if not chat_input.output_schema:
#         return None

#     Bcolors.print_bold_orange(
#         f"Gerando modelo dinâmico para o schema: {chat_input.output_schema}"
#     )

#     schema = chat_input.output_schema

#     # Se for array
#     if schema.type == "array":
#         items_dict = (
#             schema.items.model_dump()
#             if hasattr(schema.items, "model_dump")
#             else schema.items
#         )

#         item_fields = {}
#         properties = items_dict.get("properties", {})

#         for name, p in properties.items():
#             t = __get_python_type(p)
#             desc = p.get("description", f"O campo {name}")

#             item_fields[name] = (t, Field(..., description=desc))

#         item_model = __create_structured_model("ItemModel", {**item_fields})

#         return __get_dynamic_result(List[item_model])

#     # Se for objeto simples
#     fields = {}
#     for name, prop in schema.properties.items():
#         # Aqui prop é o objeto PropertyDefinition, acesse via ponto
#         t = __get_python_type(prop)
#         fields[name] = (t, Field(..., description=prop.description))

#     return __get_dynamic_result(
#         __create_structured_model("StructuredResponse", {**fields})
#     )


def __get_dynamic_model(chat_input: ChatInput) -> Any:
    if not chat_input.output_schema:
        return None

    schema = chat_input.output_schema

    if schema.type == "array":
        items_dict = (
            schema.items.model_dump()
            if hasattr(schema.items, "model_dump")
            else schema.items
        )
        item_model = __build_model_from_schema("ItemModel", items_dict)
        return __get_dynamic_result(List[item_model])

    if schema.type == "object":
        schema_dict = schema.model_dump()
        structured_model = __build_model_from_schema("StructuredResponse", schema_dict)
        return __get_dynamic_result(structured_model)

    raise ValueError(f"Schema root type não suportado: {schema.type}")


async def executar_prompt(
    chat_input: ChatGptInput,
    token: DecodedToken,
    app_origem: str,
    client_app_header: str,
    **kwargs,
):
    chat_id: Optional[str] = kwargs.get("chat_id", None)
    sse_handler: Optional[EventSseStreamHandler] = kwargs.get("sse_handler", None)
    api_version: Optional[str] = kwargs.get("api_version", "v1")

    logger.info(
        f"chamou o executar prompt com o tool: {chat_input.tool_selecionada} usuário: {token.login}"
    )

    if chat_input is None:
        raise BusinessException("Parâmetros de entrada inválidos!", 400)

    if chat_input.prompt_usuario is None or chat_input.prompt_usuario.strip() == "":
        raise BusinessException("O prompt do usuário não pode ser vazio!", 400)

    if chat_input.output_schema:
        if api_version != "v2":
            raise BusinessException(
                "Uso de retorno estruturado só é permitido na API v2!", 400
            )
        # modelos da AWS não suportam raciocínio quando usa saida estruturada.
        chat_input.raciocinio = False

    if chat_input.imagens:
        if (
            await verificar_modelo_com_imagem(chat_input.parametro_modelo_llm)
            is not None
        ):
            await salva_imagem_no_blob(chat_input.imagens)
        else:
            logger.error(
                f"Modelo sem recurso de imagem:{chat_input.parametro_modelo_llm}"
            )
            raise BusinessException(
                f"Modelo {chat_input.parametro_modelo_llm} não suporta uso de imagem.",
                100,
            )

    if (
        chat_input.parametro_modelo_llm
        and chat_input.parametro_modelo_llm in ["o1", "o1-mini"]
        and client_app_header == "chat-tcu-playground"
    ) or (
        chat_input.parametro_modelo_llm
        and chat_input.parametro_modelo_llm in ["DeepSeek R1"]
        and chat_input.tool_selecionada is None
    ):
        chat_input.stream = False

    # FIXME ao encerrar o V1
    # ver regra completa na docstring da classe: ModelosValidation
    # não foi internalizado em ModelosValidation para não aumentar a dependencia com o modelo ChatInput, e classe ficar impura
    if api_version == "v1" and not chat_input.parametro_modelo_llm:
        chat_input.parametro_modelo_llm = get_modelo_padrao(token)

    ModelosValidation(token, MODELOS, api_version).validar_disponibilidade_modelo(
        chat_input.parametro_modelo_llm
    )

    # trata chaves { e } que podem estar vindo do cliente
    if chat_input.prompt_usuario and (
        "{" in chat_input.prompt_usuario or "}" in chat_input.prompt_usuario
    ):
        chat_input.prompt_usuario = chat_input.prompt_usuario.replace(
            "{", "{{"
        ).replace("}", "}}")

    if chat_input.prompt_sistema and (
        "{" in chat_input.prompt_sistema or "}" in chat_input.prompt_sistema
    ):
        chat_input.prompt_sistema = chat_input.prompt_sistema.replace(
            "{", "{{"
        ).replace("}", "}}")

    # desabilita websearch caso a base de conhecimento não seja CONHECIMENTOGERAL (v1)
    # para reduzir a latência evitanto uso desnecessário da websearch
    if api_version == "v1" and chat_input.tool_selecionada != "CONHECIMENTOGERAL":
        logger.info(
            Bcolors.string_bold_orange(
                "v1 - Desabilitando web search para ferramenta selecionada: "
                + str(chat_input.tool_selecionada)
                + (
                    " (Seletor Automático)"
                    if chat_input.tool_selecionada is None
                    else ""
                )
            )
        )
        chat_input.busca_web = False

    # desabilita websearch caso a base de conhecimento não seja CONHECIMENTOGERAL ou
    # SeletorAutomatico (None), para reduzir a latência evitanto uso desnecessário da websearch
    # O SeletorAutomático gerencia internamente essa configuração
    if api_version == "v2" and chat_input.tool_selecionada not in [
        "CONHECIMENTOGERAL",
        None,
    ]:
        logger.info(
            Bcolors.string_bold_orange(
                "v2 - Desabilitando web search para ferramenta selecionada: "
                + str(chat_input.tool_selecionada)
                + (
                    " (Seletor Automático)"
                    if chat_input.tool_selecionada is None
                    else ""
                )
            )
        )
        chat_input.busca_web = False

    dynamic_model = __get_dynamic_model(chat_input)

    if dynamic_model:
        Bcolors.print_bold_red(str(dynamic_model.schema_json(indent=2)))

    # invoca o serviço de quota para verificar se a quota de suo do modelo foi atingida
    await verify_quota(chat_input.parametro_modelo_llm, token.login)

    engine: AgentCore = await EngineFactory.create_engine(
        chat_id=chat_id,
        chat_input=chat_input,
        token=token,
        app_origem=app_origem,
        client_app_header=client_app_header,
        sse_handler=sse_handler,
        structured_output=dynamic_model if chat_input.output_schema else None,
    )
    return await engine.executar_prompt()


async def regerar_mensagem(
    chat_id: str,
    msg_id: str,
    chat_input: ChatInput,
    app_origem: str,
    token: DecodedToken,
    **kwargs,
):
    async def __buscar_mensagem_existente(chat_id: str, msg_id: str, app_origem: str):
        list_app_origem = await verificar_app_origem(app_origem)

        # localiza a mensagem a ser regerada da lista de mensagens do chat
        chat = await __create_elastic_search().buscar_chat(
            chat_id=chat_id, login=token.login, app_origem=list_app_origem
        )

        if not chat:
            raise BusinessException("Chat não encontrado", 404)

        mensagem_sys_existente = None
        # mensagem_ai_existente = None
        proximas_mensagens = []
        mensagem_existente = None
        for i, msg in enumerate(chat.mensagens):
            if msg.codigo == msg_id and msg.papel == PapelEnum.USER.value:
                mensagem_existente = msg

                # só vale se a mensagem anterior for do sistema
                mensagem_sys_existente = chat.mensagens[i - 1] if i > 0 else None
                if (
                    mensagem_sys_existente
                    and mensagem_sys_existente.papel != PapelEnum.SYSTEM.value
                ):
                    mensagem_sys_existente = None

                # pega as próximas mensagens
                proximas_mensagens = (
                    chat.mensagens[i + 1 :] if i + 1 < len(chat.mensagens) else []
                )

                break

        if not mensagem_existente:
            raise BusinessException("Mensagem para regeneração não encontrada", 404)

        return mensagem_existente, mensagem_sys_existente, proximas_mensagens

    async def __define_parametros_regeracao(
        chat_input: ChatInput, mensagem_existente: MessageOut
    ):
        # preenche o chat input com os dados da mensagem existente
        # prompt_sistema, temperatura, top_p e quantidade_trechos_contexto serão considerados os que o frontend (preferencias)
        #  enviar ou os definidos como padrão
        chat_input.base_conhecimento_selecionada = (
            mensagem_existente.especialista_utilizado
        )
        chat_input.arquivos_selecionados = mensagem_existente.arquivos_selecionados
        chat_input.arquivos_selecionados_prontos = (
            mensagem_existente.arquivos_selecionados_prontos
        )

        chat_input.llm = buscar_modelo(mensagem_existente.parametro_modelo_llm)

        if mensagem_existente.imagens:
            # obtem os binarios das imagens do blob storage
            images_b = await __create_azure_blob_client().download_varios_arquivos_blob(
                container_name=CONTAINER_NAME, filenames=mensagem_existente.imagens
            )

            # converte as imagens para base64
            chat_input.imagens = [
                base64.b64encode(io.BytesIO(img.data).getvalue()).decode("utf-8")
                for img in images_b
            ]

    logger.info(
        Bcolors.string_bold_blue(
            f"Regerar mensagem chamada para o chat_id: {chat_id} e msg_id: {msg_id}"
        )
    )

    if not chat_id or not msg_id:
        raise ValueError("Identificador de chat ou mensagem inválido!")

    client_app_header: str = kwargs.get("client_app_header", "")
    sse_handler: Optional[EventSseStreamHandler] = kwargs.get("sse_handler", None)

    es = __create_elastic_search()

    (
        mensagem_alvo,
        mensagem_sys_alvo,
        proximas_mensagens,
    ) = await __buscar_mensagem_existente(
        chat_id=chat_id, msg_id=msg_id, app_origem=app_origem
    )

    await __define_parametros_regeracao(
        chat_input=chat_input, mensagem_existente=mensagem_alvo
    )

    # marca a mensagem como editada no elasticsearch
    await es.marcar_mensagem_como_editada(chat_id=chat_id, mensagem_id=msg_id)

    if mensagem_sys_alvo:
        await es.marcar_mensagem_como_editada(
            chat_id=chat_id, mensagem_id=mensagem_sys_alvo.codigo
        )

    # se houver mensagens posteriores, também marca como editadas
    if proximas_mensagens:
        for mensagem in proximas_mensagens:
            await es.marcar_mensagem_como_editada(
                chat_id=chat_id, mensagem_id=mensagem.codigo
            )

    return await executar_prompt(
        chat_input=chat_input.to_chat_gpt_input(),
        token=token,
        app_origem=app_origem,
        chat_id=chat_id,
        client_app_header=client_app_header,
        sse_handler=sse_handler,
    )


async def buscar_chat(chat_id, login: str, app_origem: str):
    """
    Busca um chat específico do Elasticsearch.
    Faz JOIN com MongoDB em lote para pegar campos de resolução dos feedbacks.
    """
    if not chat_id:
        raise ValueError("Identificador de chat inválido!")

    try:
        list_app_origem = await verificar_app_origem(app_origem)
        chat = await __create_elastic_search().buscar_chat(
            chat_id=chat_id, login=login, app_origem=list_app_origem
        )
        if not chat:
            raise BusinessException("Chat não encontrado", 404)

        if chat.mensagens:
            # Coleta apenas mensagens que têm feedback real
            ids_com_feedback = [
                (chat_id, mensagem.codigo)
                for mensagem in chat.mensagens
                if mensagem.feedback and not isinstance(mensagem.feedback, str)
            ]

            if ids_com_feedback:
                # Busca todos os metadados em uma única query
                metadados_map = await FeedbackMetadataMongo.buscar_em_lote(
                    ids_com_feedback
                )

                #  Aplica os metadados em cada mensagem
                for mensagem in chat.mensagens:
                    if not mensagem.feedback or isinstance(mensagem.feedback, str):
                        continue

                    doc_id = f"{chat_id}_{mensagem.codigo}"
                    metadata = metadados_map.get(doc_id)

                    if metadata:
                        mensagem.feedback.resolvido = metadata.get("resolvido", False)
                        mensagem.feedback.motivo_resolucao = metadata.get(
                            "motivo_resolucao"
                        )
                        mensagem.feedback.data_resolucao = metadata.get(
                            "data_resolucao"
                        )

        return chat

    except HTTPException as e:
        raise e
    except BusinessException as e:
        logger.error(f"Erro de negócio ao buscar chat: {e}")
        raise HTTPException(status_code=404, detail=str(e)) from e
    except Exception as e:
        logger.error(f"Erro inesperado ao buscar chat: {str(e)}")
        raise HTTPException(
            status_code=500, detail="Erro inesperado ao buscar chat."
        ) from e


async def renomear(
    chat_id: str,
    novo_titulo: str,
    usuario: str,
    app_origem: str,
    query_string: str = None,
):
    if chat_id and novo_titulo:
        list_app_origem = await verificar_app_origem(app_origem)
        await __create_elastic_search().renomear(
            chat_id=chat_id,
            novo_titulo=novo_titulo,
            usuario=usuario,
            app_origem=list_app_origem,
            query_string=query_string,
        )
    else:
        raise ValueError("Identificador de chat ou titulo inválido!")


async def apagar_todos(usuario: str, app_origem: str, chatids: List[str]):
    if usuario:
        list_app_origem = await verificar_app_origem(app_origem)
        es = __create_elastic_search()
        if chatids:
            logger.info(f"Dentro de Apagar todos com id {chatids}")
            await es.apagar_todos(
                usuario=usuario, app_origem=list_app_origem, chatids=chatids
            )

            results = await CompartilhamentoMongo.remover_todos_enviados_por_chats_ids(
                usr=usuario, ids_chats=chatids
            )
            if (total := sum(r.matched_count for r in results)) > 0:
                logger.info(f"Sucesso: {total} compartilhamento(s) removido(s).")
    else:
        raise ValueError(MSG_USR_NAO_IDENTIFICADO)


async def alterna_fixar_por_ids(
    usuario: str,
    chatids: List[str],
    fixar: bool,
    app_origem: str,
    query_string: str = None,
):
    if usuario:
        list_app_origem = await verificar_app_origem(app_origem)
        return await __create_elastic_search().alterna_fixar_chats_por_ids(
            usuario=usuario,
            chatids=chatids,
            fixar=fixar,
            app_origem=list_app_origem,
            query_string=query_string,
        )

    raise ValueError(MSG_USR_NAO_IDENTIFICADO)


async def alterna_arquivar_por_ids(
    usuario: str, chatids: List[str], arquivar: bool, app_origem: str
):
    if usuario:
        list_app_origem = await verificar_app_origem(app_origem)
        logger.info(f"metodo alterna arquivar {arquivar}")
        return await __create_elastic_search().alterna_arquivar_chats_por_ids(
            usuario=usuario,
            chatids=chatids,
            arquivar=arquivar,
            app_origem=list_app_origem,
        )

    raise ValueError(MSG_USR_NAO_IDENTIFICADO)


async def listar_chats_paginados(
    login: str, app_origem: str, filtros: FiltrosChat
) -> PaginatedChatsResponse:
    list_app_origem = await verificar_app_origem(app_origem)

    if login:
        return await __create_elastic_search().listar_chats_paginado(
            login=login,
            app_origem=list_app_origem,
            com_msgs=False,
            filtros=filtros,
        )

    raise ValueError(MSG_USR_NAO_IDENTIFICADO)


async def processar_edicao_mensagem(
    chat_id: str,
    msg_id_original: str,
    novo_conteudo: str,
    app_origem: str,
    usuario: str,
):
    if not chat_id or not msg_id_original:
        raise ValueError("Identificador de chat ou mensagem inválido!")

    list_app_origem = await verificar_app_origem(app_origem)
    es = __create_elastic_search()

    chat = await es.buscar_chat(
        chat_id=chat_id, login=usuario, app_origem=list_app_origem
    )

    if not chat:
        raise BusinessException("Chat não encontrado", 404)

    mensagem_original = None

    for msg in chat.mensagens:
        if msg.codigo == msg_id_original:
            mensagem_original = msg
            break

    if not mensagem_original:
        raise BusinessException("Mensagem original não encontrada", 404)

    if mensagem_original.papel != "ASSISTANT":
        raise BusinessException(
            "Apenas mensagens do assistente podem ser editadas.", 400
        )

    versao_atual = (
        mensagem_original.versao if mensagem_original.versao is not None else 0
    )
    nova_versao_calculada = versao_atual + 1
    id_base = msg_id_original.split("_v")[0]
    novo_id = f"{id_base}_v{nova_versao_calculada}"

    campos_nova_mensagem = {
        "codigo": novo_id,
        "conteudo": novo_conteudo,
        "versao": nova_versao_calculada,
        "papel": mensagem_original.papel,
        "data_envio": datetime.now(FUSO_HORARIO).strftime("%d.%m.%Y %H:%M"),
        "editada": False,
    }
    if isinstance(mensagem_original.papel, str):
        try:
            campos_nova_mensagem["papel"] = PapelEnum[mensagem_original.papel]
        except KeyError:
            pass
    try:
        nova_mensagem = mensagem_original.model_copy(update=campos_nova_mensagem)
    except AttributeError:
        nova_mensagem = mensagem_original.copy(update=campos_nova_mensagem)

    logger.info(
        f"Processando versionamento. Chat: {chat_id}. Original: {msg_id_original} -> Nova: {novo_id}"
    )

    await es.marcar_mensagem_como_editada(chat_id=chat_id, mensagem_id=msg_id_original)
    msg_para_repo = MensagemAdapter(
        msg_out=nova_mensagem,
        # Forçamos o Enum com .name
        papel_enum=PapelEnum.ASSISTANT,
        # Forçamos o datetime com .strftime
        data_envio_dt=datetime.now(FUSO_HORARIO).strftime("%d.%m.%Y %H:%M"),
        chat_id=chat_id,
    )
    await es.adicionar_mensagem_editada(cod_chat=chat_id, mensagem=msg_para_repo)

    return nova_mensagem
