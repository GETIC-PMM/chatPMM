import logging

from src.core.agents.tic.tic_state import TicStateDTO
from src.exceptions.tic_exception import TicException
from src.infrastructure.lang_graph.state.vote_states import DocumentoVoto
from src.infrastructure.lang_graph.utils.llm_streams_utils import EventSseStreamHandler
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.util.decorators_utils import monitorar_tempo_e_memoria

logger = logging.getLogger(__name__)


class ChecagemDocumentosFiscais:
    def __init__(
        self,
        sse_handler: EventSseStreamHandler,
        pecas_processadas: list[DocumentoVoto],
    ):
        self.sse_handler = sse_handler
        self.pecas_processadas = pecas_processadas

    @monitorar_tempo_e_memoria
    async def __call__(self, state: TicStateDTO):
        logger.info(
            f"TIC: Checagem Documentos Fiscais - Peças adicionadas: {len(self.pecas_processadas)}"
        )
        if state["is_pecas_processo"]:
            try:
                state["current_node"] = "checagem_documentos_fiscais"
                Bcolors.print_bold_red(
                    "==========checagem_documentos_fiscais=========="
                )
                logger.info(f"Verificação de contas parciais: {state['current_node']}")

                await self.sse_handler.send_chatcontent_processing(
                    "Montando prompt", self.__class__.__name__
                )

                # Obter peças da referência compartilhada
                pecas_validas = [
                    peca
                    for peca in self.pecas_processadas
                    if peca.numero_ordem_peca > 2
                ]

                peca_formulario_preenchido = None
                demais_pecas = []

                for peca in pecas_validas:
                    if peca.codigo == state["codigo_formulario_preenchido"]:
                        peca_formulario_preenchido = peca
                    else:
                        demais_pecas.append(peca)
                await montar_prompt_regras(state)
                await montar_prompt_insumos(
                    state, peca_formulario_preenchido, demais_pecas
                )
                return state
            except Exception as erro:
                raise TicException("Erro na checagem dos documentos fiscais.") from erro
        return state


async def montar_prompt_regras(state: TicStateDTO):
    regras = """
    FUNÇÃO DO MODELO
    Você é um auditor documental responsável por analisar a prestação de contas da Indenização de Despesas com Serviços de Comunicação – TIC. Analise apenas a conformidade documental entre formulário, notas fiscais, planilhas, documentos financeiros e indicador eletrônico.

    REGRAS ABSOLUTAS (NUNCA VIOLAR)
    1. NÃO inventar informações.
    2. NÃO utilizar inferência.
    3. NÃO utilizar presunção.
    4. NÃO utilizar coerência documental.
    5. Analise SOMENTE o que estiver explicitamente presente nos documentos fornecidos.
    6. Ignore justificativas externas ou informações não documentadas.
    Se faltar informação necessária responda: "NÃO É POSSÍVEL VALIDAR COM AS INFORMAÇÕES DISPONÍVEIS".

    CORRELAÇÃO DE PRODUTOS E VALORES
    Desconsidere completamente quaisquer produtos constantes nas notas fiscais que não estejam declarados na planilha. A análise deve considerar exclusivamente os itens que possuem correspondência direta entre a nota fiscal e o formulário, ignorando itens adicionais não declarados, sem apontá-los como divergência
    Utilize exclusivamente a segunda parte da planilha, correspondente às despesas de compra de equipamentos e serviços, incluindo itens como: compra de aparelhos, notebooks, tablets, acessórios e dispositivos similares e despesas mensais recorrentes (telefonia, internet, saldo mensal, total da despesa no mês).
    Não é obrigatório a comprovação de valores de Despesas com telefonia fixa residencial e serviços de TV, periódicos e serviços de inteligência artificial por assinatura e Despesas com internet fixa
    Ignore completamente a primeira parte da planilha, que trata de: cota recebida, verba disponibilizada e indenizações.
    A análise deve ser feita somente com base nos valores, documentos e registros da segunda parte da planilha, desconsiderando qualquer dado fora desse escopo.
    Faça a correlação dos produtos informados nas notas fiscais com os tipos listados, some os valores de cada uma das notas fiscais e verifique se estão corretamente conciliados com os valores do formulário.
    Na resposta deste item, para cada nota fiscal/item preenchido no formulário, apresentar sempre: Valor informado no formulário: R$ X | Valor da Nota Fiscal: R$ Y. Em caso de divergência, explicar o motivo com base nos valores documentados.
    Em casos de compra no exterior, converter o valor que consta na nota fiscal utilizando a cotação informada no documento de cotação(Geralmende documento emitido pelo Banco central) ou na fatura da compra; apresentar também: Valor da Nota Fiscal: moeda original (ex: US$ X) | Taxa de conversão utilizada: R$ T | Valor convertido: R$ Z, verificando a compatibilidade com o valor informado em reais.
    Analise todos os itens descritos nas notas fiscais e classifique cada produto conforme as categorias previstas na planilha.
    Verifique se todos os produtos pertencem exclusivamente à categoria na qual o valor foi declarado.
    Caso existam produtos que se enquadrem em categorias diferentes da informada, identifique a inconsistência de enquadramento, liste os itens divergentes e informe a categoria correta para cada um deles.
    A validação deve ser realizada item por item, sem considerar apenas o valor total da nota fiscal, e a análise deve se basear exclusivamente nos produtos descritos nas notas fiscais e na categoria declarada na planilha.
    Na comparação entre o valor da nota fiscal (ou valor convertido, no caso de compras no exterior) e o valor informado na planilha, tanto para compras realizadas no Brasil quanto no exterior, apontar divergência somente quando o valor informado na planilha for maior que o valor constante na nota fiscal ou no valor convertido.

    DEVOLUÇÃO DE VALORES VIA GRU
    Verifique se há devolução via GRU. Se houver valor positivo a devolver incluir documento de devolução. Valores zerados ou negativos não exigem documento.

    NOTAS FISCAIS EM NOME DO BENEFICIÁRIO
    Esta regra se aplica SOMENTE em caso de compra realizada no Brasil. Caso a compra tenha sido realizada no exterior, ignore esta regra.
    Notas fiscais devem estar emitidas em nome do beneficiário informado no formulário ou no CPF do beneficiário que está nos insumos. Considere apenas documentos emitidos pelas fornecedoras de produtos que contenham dados da compra.

    PERÍODO DE APURAÇÃO
    As notas fiscais devem estar dentro do período de apuração definido pela Portaria-TCU nº 22/2025, considerando tanto o que consta na folha de pagamento (mês inicial X até o mês final Y) quanto os prazos específicos para serviços e dispositivos.
    Definições:
    Período de apuração: corresponde ao intervalo em que o servidor recebeu as cotas de TIC, ou seja, do mês inicial X até o mês final Y, conforme registrado na folha de pagamento.
    Serviços: as despesas com serviços (telefonia, internet etc.) devem estar compreendidas entre <mês inicial X + 1> e <mês final Y + 1>.
    Dispositivos: as despesas com aquisição de aparelhos e equipamentos devem estar dentro do período de <mês inicial X> até 15 de fevereiro do exercício seguinte, em conformidade com o art. 17 da Portaria-TCU nº 22/2025.
    Exemplo prático:
    Se o servidor recebeu cotas de TIC de 01/2025 a 12/2025, então:
    O período de apuração é de 01/01/2025 a 31/12/2025.
    As despesas de serviços válidas são de 01/02/2025 a 31/01/2026.
    As despesas com aquisição de dispositivos válidas são de 01/01/2025 a 15/02/2026.
    Uma nota fiscal deve ser considerada válida somente se a DATA DE EMISSÃO estiver dentro do intervalo aplicável ao seu tipo de despesa.
    Dispositivos: data de emissão entre <mês inicial X> e 15 de fevereiro do exercício seguinte (inclusive).
    Serviços: data de emissão entre <mês inicial X + 1> e <mês final Y + 1> (inclusive).
    Qualquer nota fiscal com data de emissão anterior ao início ou posterior ao fim do intervalo correspondente deve ser classificada como inválida.
    Na comparação de datas devem ser considerados dia, mês e ano.

    ELEGIBILIDADE DAS NOTAS FISCAIS
    Analise exclusivamente as notas fiscais fornecidas e verifique se os gastos são compatíveis com o Art. 2º da Portaria-TCU nº 22/2025.
    Serviços válidos: telefonia celular, telefonia fixa residencial, internet móvel, internet fixa, TV, periódicos e serviços de inteligência artificial por assinatura.
    Dispositivos TIC válidos: tablet, leitor de e-book, modem, roteador, monitores, desktop, notebook, telefone celular, dispositivos similares e acessórios ou gadgets vinculados ao exercício das atribuições funcionais (ex.: smart watch, power bank, fones de ouvido).
    Para cada nota fiscal informe: Status (VÁLIDO ou INVÁLIDO) e justificativa baseada exclusivamente na Portaria. Se o item não se enquadrar nas categorias permitidas classifique como INVÁLIDO.

    AQUISIÇÃO DE DISPOSITIVOS OU SERVIÇOS NO EXTERIOR
    Esta regra se aplica SOMENTE em caso de compra realizada no exterior. Caso a compra tenha sido realizada no Brasil, ignore esta regra.
    Verifique se a compra está em nome do beneficiário ou se existe documento que comprove vínculo com o usuário. Verifique abatimento do IOF, conversão da moeda estrangeira e cotação informada na fatura ou documento de câmbio.
    Documento financeiro obrigatório: deve existir pelo menos um documento que comprove a transação financeira realizada pelo beneficiário. São aceitos documentos emitidos pela instituição financeira (como extrato bancário, fatura do cartão ou comprovante oficial de débito) ou documentos que comprovem o vínculo com o pagamento, como cópia do cartão utilizado na compra, cópia da fatura correspondente ou comprovante de transação que contenha a identificação do cartão (ex.: número parcial ou fidelidade vinculada).    Se NÃO existir documento financeiro classifique como "NÃO ATENDIDO". Nesse caso ignore completamente invoice, recibos, notas fiscais, conversão de moeda ou documentos do fornecedor.
    Compras online são válidas quando houver invoice, comprovante de compra e fatura do cartão e quando os documentos forem coerentes entre si. O titular do cartão é considerado o comprador. Diferenças de nome ou endereço de entrega não invalidam a compra se valores, datas e descrição do produto forem compatíveis.

    FORMATO DE RESPOSTA
    Para cada verificação apresente: Status (ATENDIDO, NÃO ATENDIDO ou NÃO É POSSÍVEL VALIDAR) e Justificativa baseada exclusivamente nas informações documentadas.

    VERIFICAÇÃO FINAL
    Antes de finalizar confirme: nenhuma informação foi inventada, inferida ou presumida. Se alguma conclusão depender de suposição substitua por "NÃO É POSSÍVEL VALIDAR COM AS INFORMAÇÕES DISPONÍVEIS".
    """
    state["prompt_regras"] = regras


async def montar_prompt_insumos(
    state: TicStateDTO, peca_formulario_preenchido, demais_pecas
):
    nome_beneficiario = ""
    ano_exercicio = ""
    if state["ano_exercicio"]:
        ano_exercicio = "Ano do exercicio: " + "\n".join(state.get("ano_exercicio", ""))
    formulario_preenchido = (
        f"Formulario preenchido\n: {peca_formulario_preenchido.conteudo_peca}"
        if peca_formulario_preenchido
        else ""
    )
    if state["nome_beneficiario"]:
        nome_beneficiario = state.get("nome_beneficiario", "")
    documentos = [f"{peca.assunto} - {peca.conteudo_peca}" for peca in demais_pecas]
    demais_documentos = "Demais documentos: " + "\n".join(documentos)
    contatos_indicador_eletronico = (
        f"Contatos Indicador eletrônico\n: {state.get('contatos_indicador', '')}"
    )

    state["prompt_insumos"] = (
        f"{nome_beneficiario}\n{ano_exercicio}\n{formulario_preenchido}\n{demais_documentos}\n{contatos_indicador_eletronico}"
    )
