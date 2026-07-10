from langchain_core.tools import tool

from src.core.agents.base_agent import BaseAgente
from src.core.agents.sumarizador_etcu.sumarizador_peca_processo_etcu import (
    SumarizadorPecaProcessoETCU,
)


class SumarizadorPecaProcessoETCUTool:
    @classmethod
    def get_tool(cls, instance: BaseAgente):
        @tool(name_or_callable="sumarizar_peca_processo")
        async def sumarizar_peca_processo(
            numero_peca: str, numero_processo: str, prompt_usuario: str
        ):
            """
            Utilize esta ferramenta **EXCLUSIVAMENTE** para gerar **RESUMOS** em Português do Brasil
            ou **RESPONDER QUESTÕES** sobre uma **PEÇA DE PROCESSO** específica.
            Esta ferramenta é ideal quando você já possui a identificação exata da peça dentro de um
            processo.

            **Exemplos de pedidos que esta ferramenta atende:**
            * **Resumo do conteúdo da peça** de processo especificada;
            * **Lista de entidades nomeadas** presentes na peça;
            * **Questão específica** sobre o conteúdo daquela peça processual.

            **Parâmetros obrigatórios para funcionamento:**
            Para utilizar esta ferramenta, você deve fornecer os seguintes parâmetros:
            * **numero_peca**: O identificador da peça.
            * **numero_processo**: O identificador do processo ao qual a peça pertence.
            * **prompt_usuario**: O prompt ou questão específica do usuário.

            **Restrições importantes:**
            * **NÃO APLIQUE** esta ferramenta para tratar de **JURISPRUDÊNCIAS** ou **NORMATIVOS**
            (ex: portarias, resoluções, decisões normativas, instruções normativas).
            * **NÃO COMBINE** esta ferramenta com outras ferramentas no mesmo contexto.
            """
            # escreva uma melhor descrição para a ferramenta
            # """
            # Esta ferramenta é responsável por sumarizar, em Português do Brasil, SOMENTE peças de processos do E-TCU.

            # Parâmetros válidos incluem:
            # "numero_peca": "numero_peca", "numero_processo": "numero_processo", "prompt_usuario": "prompt_usuario"
            # """

            # """Ferramenta que sumariza em Português do Brasil uma peça de processo.
            # Parâmetros válidos incluem:
            # "numero_peca": "numero_peca", "numero_processo": "numero_processo", "prompt_usuario": "prompt_usuario"
            # """

            sumarizador = SumarizadorPecaProcessoETCU(
                chatinput=instance.chatinput,
                mensagem_sistema=instance.mensagem_sistema,
                mensagem_ia=instance.mensagem_ia,
                llm=instance.llm,
                sse_handler=instance.sse_handler,
                token=instance.token,
                output_schema=instance.saida_estruturada,
            )

            return await sumarizador.sumarizar(
                numero_peca=numero_peca,
                numero_processo=numero_processo,
                prompt_usuario=prompt_usuario,
            )

        return sumarizar_peca_processo
