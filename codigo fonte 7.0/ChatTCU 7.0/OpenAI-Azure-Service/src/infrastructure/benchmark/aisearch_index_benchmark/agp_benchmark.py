import json
import traceback
from time import time_ns
from typing import List

import httpx
from fastapi import Request
from langchain_core.messages import HumanMessage, SystemMessage

from src.conf.env import _PROFILE
from src.domain.enum.agente_rudi_enum import AgpRudiEnum
from src.domain.schemas import ChatInput
from src.infrastructure.benchmark.aisearch_index_benchmark.modelo_auxiliar_teste.pergunta_resposta_teste import (
    PerguntaRespostaTeste,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import LLMHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors


class AGPBenchmark:
    def __init__(
        self,
        request: Request,
        tool: str,
        modelo: str = "GPT-4.1",
    ):
        self.request = request
        self.tool = tool
        self.modelo = modelo
        self.token = request.state.decoded_token

    async def _fazer_requisicao(
        self, client: httpx.AsyncClient, chat_input: ChatInput, headers: dict
    ):
        try:
            headers["Accept"] = "application/json"
            headers["Content-Type"] = "application/json"
            headers["X-Client-App"] = "chat-tcu-playground"

            if _PROFILE == "prod":
                url = "http://chat-tcu.producao.rancher.tcu.gov.br/api/v2/chats/"
            else:
                url = "http://localhost:3030/api/v2/chats/"

            response = await client.post(
                url,
                json=chat_input.model_dump(),
                headers=headers,
                timeout=900,
            )
            response.raise_for_status()

            if not response.content:
                return "Erro: Resposta vazia do servidor."

            # está retornando b'' no content...
            text_content = await response.aread()
            data_lines = [
                line
                for line in text_content.decode("utf-8").split("\n")
                if line.startswith("data:")
            ]

            if not data_lines:
                return "Erro: Nenhuma linha de dados encontrada na resposta."

            resposta_llm = None
            for line in reversed(data_lines):
                try:
                    json_str = line[len("data: ") :]
                    chunk = json.loads(json_str)
                    if chunk.get("type_msg") == "CHAT_CONTENT":
                        resposta_llm = chunk.get("content", "")
                        break
                except json.JSONDecodeError:
                    continue

            Bcolors.print_bold_pink(f"Resposta LLM: {resposta_llm}")
            return resposta_llm
        except httpx.HTTPStatusError as e:
            traceback.print_exc()
            return f"Erro na requisição: {e.response.status_code} - {e.response.text}"
        except Exception as e:
            traceback.print_exc()
            return f"Ocorreu um erro: {str(e)}"

    async def _coletar_respostas_chattchu_indice(self) -> List[str]:
        lista_perguntas_respostas = self._obter_lista_perguntas_respostas()

        async with httpx.AsyncClient() as client:
            # para executar em paralelo
            # tasks = []
            resultados = []
            for pergunta_resposta in lista_perguntas_respostas:
                chat_input = ChatInput(
                    arquivos_selecionados=[],
                    arquivos_selecionados_prontos=[],
                    base_conhecimento_selecionada=self.tool,
                    correlacao_chamada_id=f"benchmark-agp-{pergunta_resposta.pergunta[:10]}-{time_ns()}",
                    imagens=[],
                    llm=self.modelo,
                    prompt_usuario=pergunta_resposta.pergunta,
                    quantidade_trechos_contexto=15,
                    stream=False,
                    temperatura=0,
                )

                resultado = await self._fazer_requisicao(
                    client, chat_input, dict(self.request.headers)
                )
                resultados.append(resultado)
            #     task = asyncio.create_task(
            #         self._fazer_requisicao(
            #             client, chat_input, dict(self.request.headers)
            #         )
            #     )
            #     tasks.append(task)

            # resultados = await asyncio.gather(*tasks)
            return resultados

    async def iniciar_teste(self) -> List[PerguntaRespostaTeste]:
        # pega respostas do chattchu com base na coleta dos trechos do índice AGP Conecta
        respostas_chattchu = await self._coletar_respostas_chattchu_indice()

        # pega as perguntas e respostas já definidas para teste, que rodaram em um fluxo apartado, onde o gemini teve acesso ao
        # conteúdo completo do guia de credenciamento e acesso à plataforma conecta-tcu, e formulou pergunta e respostas corretas
        lista_perguntas_respostas = self._obter_lista_perguntas_respostas()

        # mergeia as listas de respostas
        for pr, resultado_str in zip(lista_perguntas_respostas, respostas_chattchu):
            pr.resposta_base_indice_aisearch = str(resultado_str)

        # submeter a modelos para geração de relatório de acurácia, RESULTADO BASE e CONTRASTE COMO RESULTADO ÍNDICE AGP.
        llm = LLMHandler(
            entraid_token=self.token,
            model_name=self.modelo,
            verbose=False,
            temperature=0,
            stream=False,
            sse_handler=None,
        )

        msg_sistema = f"""\
        Você é um avaliador de respostas de um modelo de linguagem. \
        Sua tarefa é comparar a resposta gerada pelo modelo com a resposta correta fornecida. \
        Você receberá umas lista de perguntas e respostas, onde cada item contém uma pergunta, a resposta correta e a resposta \
        gerada pelo modelo. Para cada par de respostas, você deve classificar a resposta como [CORRETA, PARCIAL, INCORRETA].

        Ao final, forneça um benchmark de acurácia em porcentagem, considerando CORRETA como 100%, PARCIAL como 50% \
        e INCORRETA como 0%. Além disso, destaque os principais pontos fortes e fracos do modelo com base nas respostas \
        fornecidas, em uma conclusão final apartada.
        Forneça o relatório no formato MARKDOWN com conclusão tabular.

        Ao enumerar as respostas, de forma tabular, utilize a seguinte formatação:
        - Pergunta: <pergunta>
        - Resposta Correta: <resposta correta>
        - Resposta do Modelo: <resposta do modelo>
        - Classificação: <CORRETA, PARCIAL ou INCORRETA>

        No título do relatório, mencione que é uma avaliação do modelo {self.modelo} utilizando a ferramenta {self.tool}.
        """

        msg_insumos = """\
        Seguem os insumos para avaliação:\n\n
        [{}]
        """.format(
            "\n".join(
                f"""- Pergunta: {pr.pergunta}\n
                Resposta Correta: {pr.resposta_correta}\n
                Resposta do Modelo: {pr.resposta_base_indice_aisearch}"""
                for pr in lista_perguntas_respostas
            )
        )

        Bcolors.print_bold_pink("Iniciando avaliação de respostas pelo LLM...")
        Bcolors.print_bold_pink(f"Mensagem Sistema: {msg_sistema}")
        Bcolors.print_bold_orange(f"Mensagem Insumos: {msg_insumos}")

        resposta = await llm.call_llm_structured_without_event(
            messages=[
                SystemMessage(content=msg_sistema),
                HumanMessage(content=msg_insumos),
            ]
        )

        Bcolors.print_bold_green("Avaliação concluída pelo LLM.")
        Bcolors.print_bold_green(f"Relatório de Avaliação:\n{resposta.content}")

        resposta.content = resposta.content.replace("\\n", "\n")
        return resposta.content

    def _obter_lista_perguntas_respostas(self):
        if self.tool == AgpRudiEnum.AGP_CONECTA.value:
            lista_perguntas_respostas = (
                PerguntaRespostaTeste.get_stub_vinte_perguntas_respostas_conecta()
            )
        else:
            lista_perguntas_respostas = (
                PerguntaRespostaTeste.get_stub_vinte_perguntas_respostas_teste_rudi()
            )

        return lista_perguntas_respostas
