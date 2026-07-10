import logging

from langchain_core.messages import SystemMessage

from src.domain.enum.type_tools_enum import TypeToolsEnum
from src.domain.llm.tools.adiministrativo import Administrativo
from src.domain.llm.tools.agp_conecta_tool import AgpConectaTool
from src.domain.llm.tools.agp_rudi_tool import AgpRudiTool
from src.domain.llm.tools.jurisprudencia_selecionada import JurisprudenciaSelecionada
from src.domain.llm.tools.normas import Normas
from src.domain.llm.tools.perfis_etcu import PerfisETCU
from src.domain.llm.tools.sumarizacao_peca_processo import SumarizacaoPecaProcesso
from src.domain.llm.tools.sumarizador import Sumarizador
from src.domain.llm.tools.sumarizador_documento_etcu import SumarizadorDocumentoETCU
from src.domain.schemas import ChatGptInput
from src.infrastructure.env import MODELOS, VERBOSE
from src.infrastructure.realtimeaudio.util_realtime import Bcolors

logger = logging.getLogger(__name__)


class ToolsFactory:
    @staticmethod
    def create_tools(
        type_tools: TypeToolsEnum,
        system_message: SystemMessage,
        instance,
        chatinput: ChatGptInput,
    ):
        logger.info(
            Bcolors.string_bold_blue(f"Criando ferramenta para tipo: {type_tools}")
        )

        llm_instance = instance._get_llm(
            arg_model=MODELOS[chatinput.parametro_modelo_llm],
            arg_streaming=False,
            arg_verbose=VERBOSE,
            arg_callback=[
                # OpenAICallbackHandler()
            ],
            # para a geração dos filtros não há necessidade de usar o websearch
            arg_websearch=False,
            arg_raciocinio=chatinput.raciocinio,
        )

        tool = None

        if type_tools == TypeToolsEnum.JURISPRUDENCIA.value:
            logger.info(f">> {instance.token.login} - Tool jusrisprudencia definida")
            tool = JurisprudenciaSelecionada(
                instance.msg,
                usr_roles=instance.token.siga_roles,
                prompt_usuario=chatinput.prompt_usuario,
                top_documents=chatinput.top_documentos,
                llm=llm_instance,
            ).get_tool()

        elif type_tools == TypeToolsEnum.ADMINISTRATIVA.value:
            logger.info(f">> {instance.token.login} - Tool adiministrativa definida")
            tool = Administrativo(
                instance.msg,
                top_documents=chatinput.top_documentos,
                prompt_usuario=chatinput.prompt_usuario,
                llm=llm_instance,
                usr_roles=instance.token.siga_roles,
                login=instance.token.login,
            ).get_tool()

        elif type_tools == TypeToolsEnum.SUMARIZACAO.value:
            sumarizar_peca_processo_tool = SumarizacaoPecaProcesso(
                stream=instance.stream,
                msg=instance.msg,
                llm=llm_instance,
                token=instance.token,
            )
            logger.info(
                f">> {instance.token.login} - Tool sumarização peça processo definida"
            )
            sumarizador_documento_etcu_tool = SumarizadorDocumentoETCU(
                stream=instance.stream,
                msg=instance.msg,
                llm=llm_instance,
                token=instance.token,
            )
            logger.info(
                f">> {instance.token.login} - Tool sumarização documento etcu definida"
            )
            logger.info(f">> {instance.token.login} - Sumarizador(Unificação) definido")
            tool = Sumarizador(
                sumarizar_peca_processo_tool=(
                    sumarizar_peca_processo_tool.get_tool_focado()
                ),
                sumarizador_documento_etcu_tool=(
                    sumarizador_documento_etcu_tool.get_tool_focado()
                ),
                modelo=llm_instance,
                system_message=system_message,
                prompt_usuario=chatinput.prompt_usuario,
                usr_roles=instance.token.siga_roles,
            ).get_tool()

        elif type_tools == TypeToolsEnum.NORMA.value:
            logger.info(">> Tool normas definida")
            tool = Normas(
                instance.msg,
                usr_roles=instance.token.siga_roles,
                prompt_usuario=chatinput.prompt_usuario,
                top_documents=chatinput.top_documentos,
                llm=llm_instance,
            ).get_tool()

        elif type_tools == TypeToolsEnum.PERFISETCU.value:
            logger.info(">> Tool perfis etcu definida")
            tool = PerfisETCU(
                instance.msg,
                usr_roles=instance.token.siga_roles,
                prompt_usuario=chatinput.prompt_usuario,
                top_documents=chatinput.top_documentos,
                llm=llm_instance,
                token=instance.token,
                login=instance.token.login,
            ).get_tool()
        elif type_tools == TypeToolsEnum.AGP_RUDI.value:
            logger.info(">> Tool AGP_RUDI definida")

            # TODO é possível que seja necessário adicionar uma chamada LLM para definir a subtool
            # quando aparecerem outras ferramentas AGP além da RUDI, como conceito parecido ao DeepAgent

            tool = AgpRudiTool(
                instance.msg,
                llm=llm_instance,
                prompt_usuario=chatinput.prompt_usuario,
                top_documents=chatinput.top_documentos,
                usr_roles=instance.token.siga_roles,
                token=instance.token,
            ).get_tool()

        elif type_tools == TypeToolsEnum.AGP_CONECTA.value:
            logger.info(">> Tool AGP_CONECTA definida")

            tool = AgpConectaTool(
                instance.msg,
                llm=llm_instance,
                prompt_usuario=chatinput.prompt_usuario,
                top_documents=chatinput.top_documentos,
                usr_roles=instance.token.siga_roles,
                token=instance.token,
            ).get_tool()

        else:
            raise ValueError(f"Unknown tool type: {type_tools}")

        return tool
