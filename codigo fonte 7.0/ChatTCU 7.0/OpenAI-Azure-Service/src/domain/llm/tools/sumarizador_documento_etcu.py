import logging
import traceback

from langchain.schema import HumanMessage
from langchain.tools import StructuredTool

from src.core.agents.base_agent import BaseAgente
from src.core.tools.etcu_tools import ETCUTools
from src.domain.llm.tools.sumarizacao_peca_processo import SumarizacaoPecaProcesso
from src.domain.mensagem import Mensagem
from src.domain.trecho import Trecho
from src.infrastructure.env import VERBOSE
from src.infrastructure.security_tokens import DecodedToken

logger = logging.getLogger(__name__)


class SumarizadorDocumentoETCU(SumarizacaoPecaProcesso):
    def __init__(self, stream, msg: Mensagem, llm, token: DecodedToken):
        super().__init__(stream, msg, token=token, llm=llm)

        logger.info(
            f">> {self.token.login} - Instanciei uma tool de sumarização de documentos"
        )

    async def sumarizar_documento_focado(
        self,
        numero_documento: str,
        input: str,
        # otimizar=False
    ) -> str:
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

        **Restrições importantes:**
        * **NÃO APLIQUE** esta ferramenta para tratar de **JURISPRUDÊNCIAS** ou **NORMATIVOS**
         (ex: portarias, resoluções, decisões normativas, instruções normativas).
        * **NÃO COMBINE** esta ferramenta com outras ferramentas no mesmo contexto.
        """
        # """Ferramenta que sumariza em Português do Brasil um documento.
        # Parâmetros válidos incluem:
        # "numero_documento": "numero_documento" """

        logger.info("Executanto sumarizar documento etcu")

        # define a fonte de informação antecipadamente para registro de que entrou na tool
        self.msg.arquivos_busca = "Processos e-TCU"

        try:
            docs = await BaseAgente.invoca_ferramenta(
                ETCUTools(self.token, self.get_janela_dinamica()).get_tools(),
                "obter_insumos_sumarizacao_peca_por_id_documento",
                {
                    "numero_documento": str(numero_documento),
                },
            )

            # define os demais atributos
            self.msg.parametro_tipo_busca = None
            self.msg.parametro_nome_indice_busca = None
            self.msg.parametro_quantidade_trechos_relevantes_busca = 1

            resumo = None

            if len(docs) == 1:
                logger.info("Texto curto -> pode sumarizar diretamente.")

                content = f"""Considerando que o conteúdo do documento {numero_documento}
                 é: "{docs[0].page_content}", {input[0].lower()}{input[1:]}"""

                result = self.llm([HumanMessage(content=content)])
                resumo = result.content
            else:
                logger.info("Texto longo -> sumarizar usando refine.")

                preffix = (
                    f"Considerando que o conteúdo do documento {numero_documento} é"
                )

                resumo = await self._gerar_resumo_final_focado(
                    docs, preffix=preffix, input_prompt=input, verbose=VERBOSE
                )
                resumo = resumo["output_text"]

            # quando o resumo é feito com o gemini que retorna uma lista contendo o thinking(dict) e o resumo(str)
            if isinstance(resumo, list):
                if isinstance(resumo[0], dict):
                    if "thinking" in resumo[0]:
                        thinking = resumo[0].get("thinking", "")
                    elif "reasoning_content" in resumo[0]:
                        thinking = resumo[0].get("reasoning_content", "")

                if isinstance(resumo[1], str):
                    resumo = resumo[1]

                # ajusta para o retorno do claude
                elif isinstance(resumo[1], dict):
                    resumo = resumo[1].get("text", "")

            logger.info(f"RESUMO => {resumo}")

            trecho = Trecho(conteudo=resumo)

            self.msg.trechos = [trecho]

            return resumo
        except Exception as erro:
            logger.error(erro)
            traceback.print_exc()
            return str(erro)

    def get_tool_focado(self) -> StructuredTool:
        sumarizar_documento_tool = self._troca_func_por_coroutine_tool(
            StructuredTool.from_function(
                self.sumarizar_documento_focado, verbose=VERBOSE
            )
        )

        return sumarizar_documento_tool
