import logging
import traceback
from http.client import BAD_REQUEST, INTERNAL_SERVER_ERROR
from typing import Optional

from src.domain.enum.vote_example_enum import VotoTipoExemploEnum
from src.domain.papel_enum import PapelEnum
from src.exceptions import BusinessException
from src.infrastructure.lang_graph.dto.chunk_response import ChunkStatusTypeEnum
from src.infrastructure.lang_graph.dto.vote_request import (
    TipoDocumentoEquivalenteEnum,
    TipoGeracaoEnum,
)
from src.infrastructure.lang_graph.nodes.vote.fetch_processe_parts_node import (
    FetchProcessPartsNode,
)
from src.infrastructure.lang_graph.service.vote_elastic_service import (
    VoteElasticService,
)
from src.infrastructure.lang_graph.state.vote_states import (
    DocumentoVoto,
    SumarizerState,
)
from src.infrastructure.lang_graph.utils.llm_streams_utils import (
    LLMHandler,
    build_msgs_sys_user_prompt,
)
from src.infrastructure.lang_graph.utils.vote_utils import obter_exemplos_de_voto
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.util.decorators_utils import monitorar_tempo_e_memoria

logger = logging.getLogger(__name__)


class GenerateVoteNode:
    """Classe que efetivamente gera o voto do processo."""

    def __init__(self, llm_handler: LLMHandler):
        self.llm_handler = llm_handler

    @monitorar_tempo_e_memoria
    async def __call__(self, state: SumarizerState):
        try:
            Bcolors.print_bold_red("==========GenerateVoteNode==========")
            vote_elastic = VoteElasticService()

            vote_request = state["vote_request"]
            Bcolors.print_bold_blue(
                f"Gerando voto para o processo {vote_request.tipo_geracao}"
            )

            await self.llm_handler.get_sse_handle().send_start_step(
                f"Gerando {FetchProcessPartsNode.get_tipo_geracao_descricao(vote_request.tipo_geracao)}.",
                node_name=self.__class__.__name__,
            )

            (
                pecas_instrucao,
                pecas_posicionamento,
                pecas_alegacao,
                pecas_exame_admissibilidade,
                pecas_decisao_condenatoria,
                pecas_outras_informacoes,
                pecas_embargo_acordao,
                pecas_embargo_recurso,
                pecas_embargo_voto,
                pecas_embargo_relatorio,
            ) = self._extract_filtered_pecas(state["pecas"])

            if vote_request.tipo_geracao == TipoGeracaoEnum.EMBARGO_DECLARACAO:
                if (
                    not pecas_embargo_acordao
                    or not pecas_embargo_recurso
                    or not pecas_embargo_voto
                    or not pecas_embargo_relatorio
                ):
                    raise BusinessException(
                        "É necessário informar ao menos uma peça de cada tipo: Acordão, Recurso, Voto e Relatório para geração.",
                        BAD_REQUEST,
                    )

                prompt_pecas = self._build_prompt_pecas_embargo_declaracao(
                    pecas_embargo_acordao,
                    pecas_embargo_recurso,
                    pecas_embargo_voto,
                    pecas_embargo_relatorio,
                )
                messages = self._build_final_prompt(prompt_pecas, state)
            else:
                if not pecas_instrucao:
                    raise BusinessException(
                        "É necessário informar ao menos 1 instrução",
                        INTERNAL_SERVER_ERROR,
                    )

                prompt_pecas = self._build_prompt_pecas_comum(
                    pecas_instrucao,
                    pecas_posicionamento,
                    pecas_alegacao,
                    pecas_exame_admissibilidade,
                    pecas_decisao_condenatoria,
                    pecas_outras_informacoes,
                    vote_request,
                )
                messages = self._build_final_prompt(prompt_pecas, state)

            # importante frisar que a resposta do LLM será enviada ao front
            # pelo SSE que está agregado ao LLMHandler, o retorno capturado aqui
            # é somente para persistencia no banco de dados.
            (
                content_resp,
                reasoning_content,
                _,
                _,
            ) = await self.llm_handler.call_llm_response(
                messages=messages,
                _stream=state["vote_request"].stream,
                node="GenerateVoteNode",
                status_node=ChunkStatusTypeEnum.STREAMING.value,
                permitir_truncamento=True,
            )

            code_msg = await self._add_response_message_to_chat(
                state, content_resp, vote_elastic, reasoning_content
            )

            await self.llm_handler.get_sse_handle().send_metadata_as_done(
                {"code_msg": code_msg},
                self.__class__.__name__,
            )

            await self.llm_handler.get_sse_handle().send_end_step(
                "Voto gerado.", self.__class__.__name__
            )

        except BusinessException as be:
            self._handle_exception(be)

    def _extract_filtered_pecas(self, pecas: Optional[list[DocumentoVoto]]):
        """Extrai as peças do processo filtradas por tipo."""

        pecas_instrucao = [
            p
            for p in pecas
            if p.tipo_documento_equivalente == TipoDocumentoEquivalenteEnum.INSTRUCAO
        ]
        pecas_posicionamento = [
            p
            for p in pecas
            if p.tipo_documento_equivalente == TipoDocumentoEquivalenteEnum.PARECER
        ]
        pecas_alegacao = [
            p
            for p in pecas
            if p.tipo_documento_equivalente == TipoDocumentoEquivalenteEnum.ALEGACAO
        ]
        pecas_exame_admissibilidade = [
            p
            for p in pecas
            if p.tipo_documento_equivalente
            == TipoDocumentoEquivalenteEnum.DESPACHO_ADMISSIBILIDADE
        ]

        peca_decisao_condenatoria = [
            p
            for p in pecas
            if p.tipo_documento_equivalente
            == TipoDocumentoEquivalenteEnum.DECISAO_CONDENATORIA
        ]

        peca_outras_informacoes = [
            p
            for p in pecas
            if p.tipo_documento_equivalente
            == TipoDocumentoEquivalenteEnum.OUTRAS_INFORMACOES
        ]

        # embargo de declaração:
        pecas_embargo_acordao = [
            p
            for p in pecas
            if p.tipo_documento_equivalente
            == TipoDocumentoEquivalenteEnum.EMBARGO_ACORDAO
        ]

        pecas_embargo_recurso = [
            p
            for p in pecas
            if p.tipo_documento_equivalente
            == TipoDocumentoEquivalenteEnum.EMBARGO_RECURSO
        ]

        pecas_embargo_voto = [
            p
            for p in pecas
            if p.tipo_documento_equivalente == TipoDocumentoEquivalenteEnum.EMBARGO_VOTO
        ]

        pecas_embargo_relatorio = [
            p
            for p in pecas
            if p.tipo_documento_equivalente
            == TipoDocumentoEquivalenteEnum.EMBARGO_RELATORIO
        ]

        return (
            pecas_instrucao,
            pecas_posicionamento,
            pecas_alegacao,
            pecas_exame_admissibilidade,
            peca_decisao_condenatoria,
            peca_outras_informacoes,
            pecas_embargo_acordao,
            pecas_embargo_recurso,
            pecas_embargo_voto,
            pecas_embargo_relatorio,
        )

    async def _add_response_message_to_chat(
        self,
        state: SumarizerState,
        content_resp: str,
        vote_elastic: VoteElasticService,
        raciocionio_content: Optional[str] = None,
    ):
        """Adiciona a mensagem de resposta do voto ao chat."""

        code_msg = await vote_elastic.add_message_to_chat(
            chat_id=state["chat_id"],
            content=content_resp,
            role=PapelEnum.ASSISTANT,
            vote_request=state["vote_request"],
            raciocionio_content=raciocionio_content,
        )
        return code_msg

    def _format_peca(self, peca):
        """Formata uma peça do processo."""
        return f"Peça nº {peca.numero_ordem_peca} - {peca.tipo_documento} - {peca.assunto}\n {peca.conteudo_peca}"

    def _build_prompt_pecas_comum(
        self,
        pecas_instrucao,
        pecas_posicionamento,
        pecas_alegacao,
        pecas_exame_admissibilidade,
        pecas_decisao_condenatoria,
        pecas_outras_informacoes,
        vote_request,
    ):
        """Constrói o prompt final com os exemplos e as peças do processo selecionadas que vem do front."""

        # 1 - captura dos exemplos
        if vote_request.tipo_geracao == TipoGeracaoEnum.ACORDAO:
            Bcolors.print_bold_blue("Pegando exemplos Acordão de Relação")
            exemplos = obter_exemplos_de_voto(VotoTipoExemploEnum.ACORDAO_RELACAO)
        else:
            Bcolors.print_bold_blue(
                "Pegando exemplos Voto de Recurso de Reconsideração"
            )
            exemplos = obter_exemplos_de_voto(
                VotoTipoExemploEnum.VOTO_RECURSO_RECONSIDECAO_FINAL
            )
        # 2 - montagem das peças selecionadas - Instrução
        prompt = f"""Favor elaborar o {FetchProcessPartsNode.get_tipo_geracao_descricao(vote_request.tipo_geracao)}
        correspondente à instrução abaixo:\n
        {" ".join(self._format_peca(peca) for peca in pecas_instrucao)}\n"""

        # 3 - MPTCU
        if pecas_posicionamento:
            prompt += (
                "O MPTCU, posicionou-se nos seguintes termos:\n"
                + " ".join(self._format_peca(peca) for peca in pecas_posicionamento)
                + "\n"
            )

        # 4 - alegações do recorrente
        if pecas_alegacao:
            prompt += (
                "Considere também as alegações do recorrente nos seguintes termos:\n"
                + " ".join(self._format_peca(peca) for peca in pecas_alegacao)
                + "\n"
            )

        # 5 - despacho de admissibilidade
        if pecas_exame_admissibilidade:
            prompt += (
                "Considere, ainda, o teor do despacho de admissibilidade do presente recurso:\n"
                + " ".join(
                    self._format_peca(peca) for peca in pecas_exame_admissibilidade
                )
                + "\n"
            )

        # 6 - decisão condenatória
        if pecas_decisao_condenatoria:
            prompt += (
                "Considere, ainda, a decisão condenatória:\n"
                + " ".join(
                    self._format_peca(peca) for peca in pecas_decisao_condenatoria
                )
                + "\n"
            )

        # 7 - outras informações
        if pecas_outras_informacoes:
            prompt += (
                "Considere, ainda, as seguintes informações adicionais:\n"
                + " ".join(self._format_peca(peca) for peca in pecas_outras_informacoes)
                + "\n"
            )

        prompt += exemplos
        return prompt

    def _build_prompt_pecas_embargo_declaracao(
        self,
        pecas_embargo_acordao,
        pecas_embargo_recurso,
        pecas_embargo_voto,
        pecas_embargo_relatorio,
    ):
        """Constrói o prompt final com os exemplos e as peças do processo selecionadas
           Repeitando as peculiaridasdes/restrições impostas pelo usuário, que não é 'compatívivel'
           com Voto e Acórdão em estrutura e organização....
        ."""
        recurso_embargo_declaracao_full = ""
        decisao_full = ""
        if pecas_embargo_recurso:
            recurso_embargo_declaracao_full += (
                "O Recurso, segue nos termos abaixo:\n"
                + " ".join(self._format_peca(peca) for peca in pecas_embargo_recurso)
                + "\n"
            )

        if pecas_embargo_acordao:
            decisao_full += (
                "O Acórdão, segue nos termos abaixo:\n"
                + " ".join(self._format_peca(peca) for peca in pecas_embargo_acordao)
                + "\n"
            )

        if pecas_embargo_voto:
            decisao_full += (
                "Considere também o Voto nos seguintes termos:\n"
                + " ".join(self._format_peca(peca) for peca in pecas_embargo_voto)
                + "\n"
            )

        if pecas_embargo_relatorio:
            decisao_full += "Considere, ainda, o teor do Relatório:\n" + " ".join(
                self._format_peca(peca) for peca in pecas_embargo_relatorio
            )

        exemplos = obter_exemplos_de_voto(VotoTipoExemploEnum.EMBARGO_DECLARACAO)

        prompt = f"""
        Você deverá atuar como um Ministro do TCU que vai julgar EMBARGOS DE DECLARAÇÃO
        opostos por partes em um processo de controle externo abaixo:\n\n
        {recurso_embargo_declaracao_full}
        \n[FIM RECURSO]\n
        em face de uma DECISÃO já prolatada e embargada abaixo:\n
        {decisao_full}
        \n[FIM DECISÃO]\n
        \n[INÍCIO INSTRUÇÕES PREENCHIMENTO]
        Lembre-se que os embargos de declaração se destinam a analisar possível
        obscuridade, omissão ou contradição em acórdão do Tribunal, desde que entre
        elementos constantes da própria decisão (relatório, acordão e voto). Não cabem
        embargos de declaração para analisar aspectos que não são intrínsecos aos
        componentes da decisão, como outras decisões, doutrina ou jurisprudência.
        Saiba que a omissão para o acolhimento dos embargos declaratórios é a que diz
        respeito à questão que deveria ter sido apreciada na decisão embargada mas
        não o foi. Não constitui omissão ou contradição a adoção de entendimento
        diverso do preferido pela parte, segundo seus próprios critérios de justiça e de
        acordo com sua particular interpretação das leis e da jurisprudência. Não há falar
        em omissão quando o acórdão analisa todas as questões submetidas a exame
        e as decide com base em teses jurídicas, jurisprudência, interpretação de leis e
        análise dos fatos que são diversos dos que os jurisdicionados entendem como
        mais adequados.
        Saiba ainda que a contradição deve estar contida nos termos da decisão
        embargada, essa compreendido no âmbito do Tribunal de Contas da União como
        o conjunto: Relatório, Voto e Acórdão. Não cabe alegação de contradição entre
        o acórdão embargado e ‘doutrina’, ‘jurisprudência’ ou mesmo ‘comando legal’.
        Essa natureza de alegação seria pertinente em recurso de reconsideração ou
        pedido de reexame, no qual o comando atacado é contrastado com a
        jurisprudência, a doutrina e o ordenamento jurídico. Entretanto, é descabida em
        embargos de declaração, cuja única finalidade é esclarecer ou integrar a decisão
        embargada, excepcionalmente modificando-a ou esclarecendo algum aspecto
        em que o decisor tenha sido omisso, contraditório ou obscuro.
        Como produto do seu trabalho, você deverá me entregar uma minuta que
        deverá ser produzida com base nos [MODELOS DE REJEIÇÃO DE EMBARGOS] descrito no final deste prompt.
        Você deverá preencher os trechos indicados no [MODELOS DE REJEIÇÃO DE EMBARGOS] por elementos constantes do recurso
        apresentado, da seguinte forma:
        -Relatório: você vai sintetizar os argumentos apresentados pela(s) parte(s) em
        um texto corrido (não use bullets, na medida do possível organize os
        argumentos em parágrafos e detalhe). Caso haja mais de um embargante,
        você deverá separar os argumentos de cada um e, se for o caso, agrupar e
        identificar claramente argumentos semelhantes ou iguais para tratamento em
        conjunto.
        -Voto: você deverá trazer um brevíssimo resumo dos argumentos detalhados
        apenas no Relatório e analisá-los usando o modelo de estrutura de texto do
        documento com base nos [MODELOS DE REJEIÇÃO DE EMBARGOS] descrito no final deste prompt.
        -Acórdão: você deverá preencher os itens indicados no [MODELOS DE REJEIÇÃO DE EMBARGOS] e rejeitar/acolher os
        embargos.
        Caso você não localize na decisão embargada o que o embargante está
        apontando, por favor me sinalize para eu poder analisar.
        O documento final deverá ser apresentado em texto.
        Faça por favor.
        \n[FIM INSTRUÇÕES PREENCHIMENTO]
        \n\n
        Seguem os [MODELOS DE REJEIÇÃO DE EMBARGOS] abaixo:\n
        {exemplos}\n
        """

        Bcolors.print_bold_blue("\n\n\n================> Full prompt" + prompt)

        return prompt

    def _build_final_prompt(self, prompt_pecas, state: Optional[SumarizerState]):
        "Constroi a mensagem final a submetida ao LLM."
        return build_msgs_sys_user_prompt(
            content_system="Não precisa colocar nenhuma pessoa no final do documento como signatário. Nem a data da decisão.",
            content_human=prompt_pecas,
        )

    def _handle_exception(self, be: BusinessException):
        logger.error(be)
        traceback.print_exc()
        raise BusinessException(
            f"Impossibilidade de gerar resposta: {be}", INTERNAL_SERVER_ERROR
        ) from be
