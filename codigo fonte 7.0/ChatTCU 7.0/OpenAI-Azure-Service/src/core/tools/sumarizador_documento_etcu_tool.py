from langchain_core.tools import tool

from src.core.agents.base_agent import BaseAgente
from src.core.agents.sumarizador_etcu.sumarizador_documento_etcu import (
    SumarizadorDocumentoETCU,
)


class SumarizadorDocumentoETCUTool:
    @classmethod
    def get_tool(cls, instance: BaseAgente):
        @tool(name_or_callable="sumarizar_documento_etcu")
        async def sumarizar_documento_etcu(numero_documento: str, prompt_usuario: str):
            """
            Utilize esta ferramenta **EXCLUSIVAMENTE** para gerar **RESUMOS** em Português do Brasil
            ou **RESPONDER QUESTÕES** sobre um **DOCUMENTO DO E-TCU** específico.
            Esta ferramenta deve ser acionada quando o foco da análise é um documento administrativo
            ou processual individualizado do sistema E-TCU.

            **Exemplos de pedidos que esta ferramenta atende:**
            * **Resumo do conteúdo do documento**;
            * **Lista de entidades nomeadas** citadas no documento;
            * **Questão específica** sobre o texto do documento administrativo ou processual.

            **Parâmetros obrigatórios para funcionamento:**
            Para utilizar esta ferramenta, você deve fornecer o seguinte parâmetro:
            * **numero_documento**: O identificador único do documento.
            * **prompt_usuario**: O prompt ou questão específica do usuário.

            **Restrições importantes:**
            * **NÃO APLIQUE** esta ferramenta para tratar de **JURISPRUDÊNCIAS** ou **NORMATIVOS**
            (ex: portarias, resoluções, decisões normativas, instruções normativas).
            * **NÃO COMBINE** esta ferramenta com outras ferramentas no mesmo contexto.
            """
            # """Ferramenta que sumariza, em Português do Brasil, SOMENTE documentos do E-TCU.

            # Parâmetros válidos incluem:
            # "numero_documento": "numero_documento", "prompt_usuario": "prompt_usuario"
            # """

            sumarizador = SumarizadorDocumentoETCU(
                chatinput=instance.chatinput,
                mensagem_sistema=instance.mensagem_sistema,
                mensagem_ia=instance.mensagem_ia,
                llm=instance.llm,
                sse_handler=instance.sse_handler,
                token=instance.token,
                output_schema=instance.saida_estruturada,
            )

            return await sumarizador.sumarizar(
                numero_documento=numero_documento, prompt_usuario=prompt_usuario
            )

        return sumarizar_documento_etcu
