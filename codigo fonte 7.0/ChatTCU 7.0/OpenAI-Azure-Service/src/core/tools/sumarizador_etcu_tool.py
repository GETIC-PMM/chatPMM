from langchain_core.tools import tool

from src.core.agents.base_agent import BaseAgente
from src.core.agents.sumarizador_etcu.sumarizador_etcu import Sumarizador


class SumarizadorTool:
    @classmethod
    def get_tool(cls, instance: BaseAgente):
        @tool(name_or_callable="sumarizacao")
        async def sumarizacao() -> str:
            """
            Utilize esta ferramenta **EXCLUSIVAMENTE** para gerar **RESUMOS** ou **RESPONDER QUESTÕES**
                sobre **DOCUMENTOS OU PEÇAS DE PROCESSOS**, também chamados de TC.
                Exemplos de pedidos:
                **resumo do conteúdo da peça**, **lista de entidades nomeadas**,
                **questão específica sobre uma peça de processo ou um documento processual ou administrativo**.

            **Restrições importantes:**
            - **NÃO APLIQUE** esta ferramenta para tratar de **JURISPRUDÊNCIAS** ou
                **NORMATIVOS** (ex: portarias, resoluções, decisões normativas, instruções normativas).
            - **NÃO COMBINE** esta ferramenta com outras ferramentas no mesmo contexto.
            """

            # """
            # Utilize esta ferramenta **EXCLUSIVAMENTE** para gerar **RESUMOS DE DOCUMENTOS**
            # ou **PEÇAS DE PROCESSOS**, também chamados de TC, quando for expressamente
            # solicitado o **resumo do conteúdo da peça**.

            # **Restrições importantes:**
            # - **NÃO UTILIZE** esta ferramenta para responder a perguntas gerais ou específicas
            # sobre documentos anexados.
            # - **NÃO APLIQUE** esta ferramenta para tratar de **JURISPRUDÊNCIAS** ou **NORMATIVOS**
            # (ex: portarias, resoluções, decisões normativas, instruções normativas).
            # - **NÃO COMBINE** esta ferramenta com outras ferramentas no mesmo contexto.

            # Seu uso é estritamente limitado à sumarização de documentos ou peças processuais
            # formais.
            # """

            sumarizador = Sumarizador(
                chatinput=instance.chatinput,
                historico=instance.historico,
                mensagem_sistema=instance.mensagem_sistema,
                token=instance.token,
                mensagem_ia=instance.mensagem_ia,
                sse_handler=instance.sse_handler,
                output_schema=instance.saida_estruturada,
            )

            resumo = await sumarizador.sumarizar()

            return (
                resumo["messages"][0].content if resumo and "messages" in resumo else ""
            )

        return sumarizacao
