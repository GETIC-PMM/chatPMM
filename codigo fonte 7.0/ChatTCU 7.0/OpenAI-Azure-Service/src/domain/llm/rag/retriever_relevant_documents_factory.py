import logging
from abc import ABC

from src.core.retriever.adm_search_retriever import AdmSearchRetriever
from src.core.retriever.agp_retriever import AgpRetriever
from src.core.retriever.base_chattcu_retriever import BaseChatTCURetriever
from src.core.retriever.jurisprudencia_selecionada_search_retriever import (
    JurisprudenciaSearchRetriever,
)
from src.core.retriever.normas_retriever import NormasRetriever
from src.core.retriever.perfis_etcu_retriever import PerfisETCURetriever
from src.domain.enum.type_tools_enum import TypeToolsEnum
from src.domain.llm.base.llm_base import LLMBase
from src.domain.llm.tools.upload_documento_full_context import (
    UploadDocumentoFullContext,
)
from src.domain.schemas import ChatGptInput
from src.infrastructure.env import (
    INDEX_NAME_AGENTE_AGP_CONECTA,
    INDEX_NAME_AGENTE_AGP_RUDI,
    MODELOS,
    VERBOSE,
)

logger = logging.getLogger(__name__)


class RetrieverRelevantDocumentsFactory(ABC):
    @staticmethod
    def create_retriever(
        type_tools: TypeToolsEnum, chat: ChatGptInput, instance: LLMBase
    ) -> BaseChatTCURetriever:
        llm_instance = instance._get_llm(
            arg_model=MODELOS[chat.parametro_modelo_llm],
            arg_streaming=False,
            arg_verbose=VERBOSE,
            arg_callback=[
                # OpenAICallbackHandler()
            ],
            arg_websearch=False,
            arg_raciocinio=False,
        )

        retriever = None

        if type_tools == TypeToolsEnum.JURISPRUDENCIA.value:
            retriever = JurisprudenciaSearchRetriever(
                system_message=instance.msg,
                top_k=chat.top_documentos,
                prompt_usuario=chat.prompt_usuario,
                usr_roles=instance.token.siga_roles,
                llm=llm_instance,
            )
        elif type_tools == TypeToolsEnum.ADMINISTRATIVA.value:
            retriever = AdmSearchRetriever(
                system_message=instance.msg,
                usr_roles=instance.token.siga_roles,
                login=instance.token.login,
                top_k=chat.top_documentos,
                llm=llm_instance,
                prompt_usuario=chat.prompt_usuario,
            )
        # elif type_tools == TypeToolsEnum.SUMARIZACAO.value:
        #     sumarizar_peca_processo_tool = SumarizacaoPecaProcesso(
        #         stream=instance.stream,
        #         msg=instance.msg,
        #         llm=llm_instance,
        #         token=instance.token,
        #     )

        #     sumarizador_documento_etcu_tool = SumarizadorDocumentoETCU(
        #         stream=instance.stream,
        #         msg=instance.msg,
        #         llm=llm_instance,
        #         token=instance.token,
        #     )
        #     retriever = Sumarizador(
        #         sumarizar_peca_processo_tool=(
        #             sumarizar_peca_processo_tool.get_tool_focado()
        #         ),
        #         sumarizador_documento_etcu_tool=(
        #             sumarizador_documento_etcu_tool.get_tool_focado()
        #         ),
        #         modelo=llm_instance,
        #         system_message=SystemMessage(content=instance.msg.conteudo),
        #         prompt_usuario=chat.prompt_usuario,
        #         usr_roles=instance.token.siga_roles,
        #     )
        elif type_tools == TypeToolsEnum.NORMA.value:
            retriever = NormasRetriever(
                system_message=instance.msg,
                top_k=chat.top_documentos,
                usr_roles=instance.token.siga_roles,
                prompt_usuario=chat.prompt_usuario,
                llm=llm_instance,
            )
        elif type_tools == TypeToolsEnum.RESUMOFOCADODOCUMENTOS.value:
            retriever = UploadDocumentoFullContext(
                chat=chat,
                system_message=instance.msg,
                prompt_usuario=chat.prompt_usuario,
                llm=llm_instance,
                token=instance.token,
            )
        elif type_tools == TypeToolsEnum.PERFISETCU.value:
            retriever = PerfisETCURetriever(
                system_message=instance.msg,
                usr_roles=instance.token.siga_roles,
                login=instance.token.login,
                prompt_usuario=chat.prompt_usuario,
                top_k=chat.top_documentos,
                llm=llm_instance,
                token=instance.token,
            )
        elif type_tools == TypeToolsEnum.AGP_RUDI.value:
            retriever = AgpRetriever(
                system_message=instance.msg,
                top_k=chat.top_documentos,
                prompt_usuario=chat.prompt_usuario,
                usr_roles=instance.token.siga_roles,
                llm=llm_instance,
                token=instance.token,
                indice_alvo=INDEX_NAME_AGENTE_AGP_RUDI,
            )
        elif type_tools == TypeToolsEnum.AGP_CONECTA.value:
            retriever = AgpRetriever(
                system_message=instance.msg,
                top_k=chat.top_documentos,
                prompt_usuario=chat.prompt_usuario,
                usr_roles=instance.token.siga_roles,
                llm=llm_instance,
                token=instance.token,
                indice_alvo=INDEX_NAME_AGENTE_AGP_CONECTA,
            )
        else:
            raise ValueError(f"Unknown tool retriever: {type_tools}")

        return retriever
