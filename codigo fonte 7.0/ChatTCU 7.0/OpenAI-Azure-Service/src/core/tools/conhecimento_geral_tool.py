from langchain_core.messages import (
    HumanMessage,
    SystemMessage,
)
from langchain_core.tools import tool

from src.core.agents.base_agent import BaseAgente
from src.domain.llm.util.util import get_prefixo_prompt
from src.domain.mensagem import WebSearchMetadata
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.service.base_conhecimento_service import verifica_prompt_customizado


class ConhecimentoGeralTool:
    @classmethod
    def get_tool(cls, instance: BaseAgente):
        @tool
        async def conhecimento_geral():
            """
            Esta ferramenta, chamada 'conhecimento_geral', é a sua principal opção
            para responder a perguntas gerais, conversas abertas e qualquer solicitação
            do usuário que não se encaixe em nenhuma outra ferramenta especializada
            disponível. Use-a para fornecer respostas diretas e informativas sobre
            uma vasta gama de tópicos, como história, ciência, tecnologia, arte,
            definições de palavras, curiosidades, biografias, ou para manter uma
            conversa fluida com o usuário.

            É fundamental que você invoque esta ferramenta nas seguintes situações:

            1.  Quando a pergunta do usuário for claramente uma busca por conhecimento
            geral que não requer consulta a bancos de dados, APIs externas ou arquivos
            específicos (por exemplo: "Quem foi Santos Dumont?", "O que é a fotossíntese?",
            "Me explique o que é um buraco negro").

            2.  Quando você avaliar todas as outras ferramentas disponíveis e concluir
            que NENHUMA delas é apropriada para responder à pergunta do usuário.

            Esta ferramenta funciona como a sua opção de último recurso ou "fallback".

            IMPORTANTE: Não use esta ferramenta se a pergunta do usuário puder ser
            respondida de forma mais precisa por uma ferramenta mais específica. Nesses
            casos você DEVE obrigatoriamente usar essas ferramentas para suas respectivas tarefas
            e não a 'conhecimento_geral'.

            Em resumo: se nenhuma outra ferramenta especializada se aplica, ou se a pergunta
            é puramente sobre conhecimento geral, esta é a ferramenta correta a ser usada
            para formular uma resposta completa e direta ao usuário."""

            # define a tool selecionada como conhecimento geral para buscar o prompt na base de conhecimento
            instance.chatinput.tool_selecionada = "CONHECIMENTOGERAL"

            await instance.sse_handler.send_start_step(
                "Respondendo a solicitação com conhecimento geral",
                instance.__class__.__name__,
            )

            sys_msg = await verifica_prompt_customizado(instance.chatinput)
            sys_msg = f"{get_prefixo_prompt()}{sys_msg}"

            # garante que a tool selecionada será conhecimento geral apenas para esta chamada
            instance.chatinput.tool_selecionada = None

            instance.mensagem_sistema.conteudo = sys_msg
            instance.mensagem_sistema.arquivos_busca = "Conhecimento Geral"

            human_msg_content = []

            if instance.chatinput.imagens:
                human_msg_content = [
                    {
                        "type": "image",
                        "source_type": "base64",
                        "data": img,
                        "mime_type": "image/jpeg",
                    }
                    for img in instance.chatinput.imagens
                ]

            human_msg_content.insert(
                0, {"type": "text", "text": instance.chatinput.prompt_usuario}
            )

            messages = [
                SystemMessage(content=sys_msg),
                HumanMessage(content=human_msg_content),
            ]

            messages = instance.historico + messages

            if instance.saida_estruturada:
                Bcolors.print_bold_pink("Saída estruturada esperada")

            (
                full_response,
                reasoning_content,
                trechos_utilizados,
                response,
            ) = await instance.call_model(
                messages=messages,
                llm=instance.llm,
                output_schema=instance.saida_estruturada,
            )

            instance.mensagem_ia.web_search_metadados = (
                WebSearchMetadata.model_validate(
                    response.response_metadata.get("web_search_metadata")
                )
                if hasattr(response, "response_metadata")
                and response.response_metadata
                and "web_search_metadata" in response.response_metadata
                else None
            )

            await instance.define_tool_or_answer(
                full_response, trechos_utilizados, reasoning_content
            )

            return full_response

        return conhecimento_geral
