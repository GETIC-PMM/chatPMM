import logging
import ssl
import traceback
from datetime import datetime
from http.client import BAD_REQUEST, INTERNAL_SERVER_ERROR, NOT_FOUND
from typing import List, Tuple

import aiohttp
import pdfplumber

from src.conf.env import get_configs
from src.domain.documento import Documento
from src.domain.tempestividade.acordao_comunicacao_etcu import AcordaoEtcu
from src.domain.tempestividade.comunicacao_etcu import ComunicacaoEtcu
from src.domain.tempestividade.recurso_etcu import RecursoEtcu
from src.domain.tempestividade.responsavel_etcu import ResponsavelETCU
from src.exceptions import BusinessException, ServiceException
from src.infrastructure.lang_graph.utils.llm_streams_utils import (
    LLMHandler,
    build_msgs_sys_user_prompt,
)
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.service import image_service
from src.service.auth_service import autenticar_servico
from src.service.documento_service import (
    HEADERS,
    RECURSO_COMPUTACIONAL_PECAS_PROCESSOS,
    obter_codigo_tipo_processo,
    obter_documento_pdf,
)

configs = get_configs()
logger = logging.getLogger(__name__)

MAX_PRAZO_DIAS_RECURSO_TEMPESTIVO = 10


class TempestividadeService:
    """
    Classe de Serviço que relaciona as operações de tempestividade de recursos e acordãos no TCU.

    """

    async def obter_insumos_tempestividade(
        self,
        numero_completo: str,
        codigo_acordao_selecionado: str,
        token: str,
        codigo_recurso_selecionado: str,
    ) -> Tuple[
        List["RecursoEtcu"],
        List["ComunicacaoEtcu"],
        "AcordaoEtcu",
        List["Documento"],
    ]:
        """
        Obtém os recursos, responsáveis, comunicações e acórdãos do processo.
        """
        try:
            HEADERS["Authorization"] = (
                f"Bearer {await autenticar_servico(token, RECURSO_COMPUTACIONAL_PECAS_PROCESSOS)}"
            )

            ssl_context = self.get_ssl_connector()
            async with aiohttp.ClientSession(
                connector=ssl_context,
            ) as session:
                # codigo_processo = await obter_codigo_processo(numero_completo, session)
                resp_cod_tipo = await obter_codigo_tipo_processo(
                    numero_completo, session
                )
                codigo_processo: str = resp_cod_tipo["codigo"]
                tipo_processo: str = resp_cod_tipo["tipo"]
                url_isumos = (
                    f"{configs.BASE_PROCESSO_NOVO_URL}/processos/{numero_completo}/numero-completo-sem-formatacao"
                    if tipo_processo.upper() != "ADM"
                    else f"{configs.BASE_PROCESSO_ADMINISTRATIVO_URL}/processos-administrativos/{codigo_processo}"
                )

                async with session.get(
                    url_isumos,
                    headers=HEADERS,
                ) as response:
                    if response.status == 412:
                        content_data = await response.text()
                        logger.error(
                            Bcolors.BOLD
                            + Bcolors.FAIL
                            + f""">> {token} - Código 412 recebido ao tentar obter insumos (tempestividade) Nº:{numero_completo}.
                            Dados do conteúdo: {content_data}"""
                            + Bcolors.ENDC
                        )
                    response.raise_for_status()

                    json_response = await response.json()
                    pecas = json_response["pecas"]
                    recursos = None
                    try:
                        recursos = sorted(
                            list(
                                map(
                                    RecursoEtcu.recurso_etcu_assembly,
                                    json_response["recursos"],
                                )
                            ),
                            key=lambda recurso: recurso.data_hora_interposicao,
                            reverse=True,
                        )
                    except Exception as e:
                        # dto de PROCESSO ADM não tem lista de recursos, então irei usar o recurso selecionado.
                        if tipo_processo.upper() != "ADM":
                            raise e
                        else:
                            recursos = []
                            recurso = RecursoEtcu(
                                documentos=[int(codigo_recurso_selecionado)],
                                responsaveis=[
                                    ResponsavelETCU(
                                        nome="Recurso Administrativo",
                                        tipo_responsavel="PARTE",
                                    )
                                ],
                                data_hora_interposicao=None,
                            )
                            for peca in pecas:
                                if peca["codigo"] == codigo_recurso_selecionado:
                                    recurso.data_hora_interposicao = (
                                        datetime.fromisoformat(peca["dataHora"])
                                    )
                                    break
                            recursos.append(recurso)

                    comunicacoes = sorted(
                        list(
                            map(
                                ComunicacaoEtcu.comunicacao_assembly,
                                json_response["comunicacoes"],
                            )
                        ),
                        key=lambda comunicacao: comunicacao.codigo_documento,
                        reverse=True,
                    )

                    acordaos = None
                    try:
                        acordaos = [
                            AcordaoEtcu.acordao_assembly(a)
                            for a in json_response["acordaos"]
                        ]
                        acordaos.sort(key=lambda a: a.codigo_documento)
                        acordao = next(
                            (
                                a
                                for a in acordaos
                                if int(codigo_acordao_selecionado) == a.codigo_documento
                            ),
                            None,
                        )
                    except Exception as e:
                        # processo ADM não possui no DTO acórdãos, logo monto o acórdão baseado na seleção do usuário.
                        # preciso somente do código, criação completa somente para manter compatibilidade com fluxo feliz.
                        if tipo_processo.upper() != "ADM":
                            raise e
                        else:
                            acordao = AcordaoEtcu(
                                numero=0,
                                codigo_apreciacao=0,
                                ano=0,
                                codigo_documento=int(codigo_acordao_selecionado),
                                colegiado="",
                                relator="",
                                data_sessao=None,
                                grupo_acordao="",
                                relacao_unitario="",
                                numero_formatado="0",
                                numero_ata="",
                                data_publicacao_sistema=None,
                            )

                    # preciso pegar a data que está na peça do acórdão que é a data da publicação no sistema,
                    # e não a data de sessão.
                    for peca in pecas:
                        if peca["codigo"] == acordao.codigo_documento:
                            acordao.data_publicacao_sistema = datetime.fromisoformat(
                                peca["dataHora"]
                            )
                            break

                    return recursos, comunicacoes, acordao, pecas
        except Exception as erro:
            logger.error(erro)
            traceback.print_exc()
            raise BusinessException(
                "Impossibilidade de obter insumos para análise de tempestividade do recurso.",
                code=NOT_FOUND,
            ) from erro

    async def obter_data_prazo_tempestiva_por(
        self, data_inicio_contagem: str, qte_dias: int, token: str
    ) -> str:
        """
        Obtém a data de prazo vencimento com base na data de início e quantidade de dias.

        Args:
            :param data_inicio: Data de início ex.: "30/06/2025".
            :param qte_dias: Quantidade de dias para o prazo. ex.: 10

        :return: Data de prazo vencimento ex.: "10/07/2025".
        """
        try:
            HEADERS["Authorization"] = (
                f"Bearer {await autenticar_servico(token, RECURSO_COMPUTACIONAL_PECAS_PROCESSOS)}"
            )
            ssl_context = self.get_ssl_connector()
            async with aiohttp.ClientSession(
                connector=ssl_context,
            ) as session:
                async with session.get(
                    f"{configs.BASE_URL_COMUNICACOES_NOVO}/comunicacoes/calcular-data-prazo-dias-uteis?dataReferencia={data_inicio_contagem}&prazo={qte_dias}",
                    headers=HEADERS,
                ) as response:
                    response.raise_for_status()

                    if response.status == 412:
                        content_data = await response.text()
                        logger.error(
                            Bcolors.BOLD
                            + Bcolors.FAIL
                            + f""">> {token} - Código 412 recebido ao tentar recuperar prazo para a data: {data_inicio_contagem}.
                            Dados do conteúdo: {content_data}"""
                            + Bcolors.ENDC
                        )

                    data_prazo = await response.text()
                    return str(data_prazo)

        except Exception as erro:
            logger.error(erro)
            traceback.print_exc()
            raise ServiceException(
                "Impossibilidade de obter recursos do processo"
            ) from erro

    @staticmethod
    def verificar_tempestividade_datas(
        data_interposicao_recurso: str,
        data_ciencia: str,
        data_prazo_calendario_etcu: str,
    ) -> bool:
        """
        Calcula se a operação é tempestiva com base nas datas:

        Args:
            :param data_interposicao_recurso: Data de que o recurso foi apresentado ex.: 08/07/2025.
            :param data_ciencia: Data de que a parte tomou ciência 05/07/2025.
            :data_prazo_calendario_etcu: Data de prazo calculada pelo serviço externo ex.: 10/07/2025.

        :return: True se for tempestiva, False caso contrário.
        """

        if (
            not data_interposicao_recurso
            or not data_ciencia
            or not data_prazo_calendario_etcu
        ):
            raise BusinessException(
                "As datas de interposição, ciência e prazo não podem ser vazias.",
                code=BAD_REQUEST,
            )

        interposica_recurso = datetime.strptime(data_interposicao_recurso, "%d/%m/%Y")
        ciencia_oficio = datetime.strptime(data_ciencia, "%d/%m/%Y")
        data_prazo_max = datetime.strptime(data_prazo_calendario_etcu, "%d/%m/%Y")

        Bcolors.print_bold_red(
            f"""DATA INTERPOSIÇÃO RECURSO: {data_interposicao_recurso} | DATA CIÊNCIA: {data_ciencia} | DATA PRAZO CALENDÁRIO: \
                {data_prazo_calendario_etcu}"""
        )

        # 1 - ser o recurso é interposto antes da data de prazo vencimento, já é tempestivo de cara
        # uma vez que há muitas ocasiões em que representantes entram antes do ofício que irá gerar a ciência
        # há ainda uma situação que recursos de partes que ainda não foram citadas/oficializadas, mas que já interporam recursos
        if interposica_recurso <= data_prazo_max:
            return True

        # 2 - O recurso é tempestivo se a data de interposição estiver entre a data de ciência e a data de prazo máximo.
        if ciencia_oficio <= interposica_recurso <= data_prazo_max:
            return True

        return False

    async def processar_tempestividade(
        self,
        numero_processo_completo: str,
        codigo_recurso_selecionado: str,
        codigo_acordao_selecionado: str,
        token: str,
        llm_handler: LLMHandler,
    ) -> dict:
        """
        Processa a tempestividade, emitindo um parecer sobre a tempestividade do recurso e acórdão selecionados.

        Args:
            :numero_processo_completo: Número do processo completo.
            :codigo_recurso_selecionado: Código do recurso selecionado.
            :codigo_acordao_selecionado: Código do acórdão selecionado.
            :token: Token de autenticação EntraID.
            :llm_handler: Instância do manipulador LLM.

        :return: dict com a resposta do parecer e o relatório detalhado do processo.
        """
        try:
            (
                recursos,
                comunicacoes,
                acordao,
                pecas,
            ) = await self.obter_insumos_tempestividade(
                numero_completo=numero_processo_completo,
                codigo_acordao_selecionado=codigo_acordao_selecionado,
                token=token,
                codigo_recurso_selecionado=codigo_recurso_selecionado,
            )

            recurso = next(
                (
                    r
                    for r in recursos
                    if int(codigo_recurso_selecionado) in r.documentos
                ),
                None,
            )
            if not recurso or not recurso.data_hora_interposicao:
                raise BusinessException(
                    "Recurso ou sua Data de interposição não foi encontrada na lista de documentos de insumo!",
                    code=NOT_FOUND,
                )

            data_interposicao_recurso = datetime.fromisoformat(
                recurso.data_hora_interposicao
            )

            if data_interposicao_recurso < acordao.data_publicacao_sistema:
                raise BusinessException(
                    "A data de interposição do Recurso não poder ser anterior à data de publicação do Acórdão.",
                    code=BAD_REQUEST,
                )

            observacoes_fluxo_processo = [
                (
                    f"\n\n&nbsp;"
                    f"\n\n1 - Verificação de tempestividade do Recurso com base na data do Acórdão:** *{acordao.numero_formatado}*\n\n"
                )
            ]

            # [1] - se a data de interposição do RECURSO é anterior a data de prazo observando a criação do ACÓRDÃO
            # não há o que se analisar em tempestividade, pois o RECURSO é tempestivo logo de início.
            data_max_prazo_by_acordao = await self.obter_data_prazo_tempestiva_por(
                data_inicio_contagem=acordao.data_publicacao_sistema.strftime(
                    "%d/%m/%Y"
                ),
                qte_dias=MAX_PRAZO_DIAS_RECURSO_TEMPESTIVO,
                token=token,
            )

            if (
                data_interposicao_recurso.date()
                <= datetime.strptime(data_max_prazo_by_acordao, "%d/%m/%Y").date()
            ):
                return {
                    "resposta": (
                        f"**Recurso Tempestivo, data de interposição está dentro do prazo observada a criação do acórdão.**\n\n"
                        f"*Data de interposição do recurso:* {data_interposicao_recurso.strftime('%d/%m/%Y')}.\n\n"
                        f"*Data de publicação do acórdão:* {acordao.data_publicacao_sistema.strftime('%d/%m/%Y')}.\n\n"
                        f"*Data do prazo máximo:* {data_max_prazo_by_acordao}. (calendário e-tcu)\n\n"
                    ),
                    "relatorio": "Não foi necessário verificar a(s) ciência(s) do(s) ofício(s) para certificar a tempestividade.",
                }
            observacoes_fluxo_processo.append(
                f"\nEsse passo verifica se a data de interposição do recurso ({data_interposicao_recurso.strftime('%d/%m/%Y')}) "
                f"é anterior ou igual à data do prazo ({data_max_prazo_by_acordao}), considerando a publicação do acórdão. "
                f"\nComo não está dentro do prazo, torna-se necessário analisar os ofícios e as respectivas datas de ciências."
            )

            comunicacoes.sort(key=lambda c: datetime.fromisoformat(c.data_hora_criacao))

            # filtrar as comunicações que são do tipo NOTIFICAÇÃO e que foram criadas a partir da data de interposição do recurso
            # e que são do tipo NOTIFICAÇÃO e que possuem o código do documento de indicação do acórdão selecionado.
            comunicacoes_filtradas: List[ComunicacaoEtcu] = []

            for c in comunicacoes:
                if c.natureza.startswith(
                    "NOTIFIC"
                ) and c.codigo_documento_indicacao == int(codigo_acordao_selecionado):
                    comunicacoes_filtradas.append(c)

            if not comunicacoes_filtradas or len(comunicacoes_filtradas) == 0:
                raise BusinessException(
                    """Não foram encontradas Comunicações, do tipo Notificação, para o Acórdão passado. \
Não foi possível estimar a tempestividade.""",
                    code=NOT_FOUND,
                )
            observacoes_fluxo_processo.append(
                (
                    f"\n\n&nbsp;"
                    f"\n\n2 - Filtragem de Ofícios do tipo notificação:"
                    f"\n\n*Quantidade de Ofício(s): {len(comunicacoes_filtradas)}*"
                )
            )

            # [2] - se tem MAIS de UMA COMUNICAÇÃO, coletar data_ciencia, documento origem, documento ciência o conteúdo
            # para o LLM elucidar casos onde o órgão é cientificado porém a pessoa responsável que acaba respondendo
            # como título de Presidente por exemplo ou diretor, etc.
            # ex.: processo 335120190 | Acórdão: peça 138 | Ofício peça: 165 | Ciência peça: 166 | Recurso peça: 176
            # recurso só precisa da primeira página que tem o destinatário e a última que tem os advogados
            try:
                recurso_pdf = await obter_documento_pdf(
                    codigo_recurso_selecionado, token
                )
                with pdfplumber.open(recurso_pdf) as pdf:
                    Bcolors.print_bold_blue(
                        f"Recurso PDF obtido: {codigo_recurso_selecionado} e Peças length: {len(pecas)}"
                    )
                    recurso_text = (
                        f"Número da Peça: {self.get_numero_ordem_peca_by_codigo_doc(codigo_recurso_selecionado, pecas)}"
                        f" - Data de Interposição: {data_interposicao_recurso.strftime('%d/%m/%Y')}\n"
                    )

                    if pdf.pages:
                        first_page_text = pdf.pages[0].extract_text() or ""
                        last_page_text = pdf.pages[-1].extract_text() or ""
                        recurso_text += f"{first_page_text}\n{last_page_text}"
            except Exception as e:
                raise BusinessException(
                    f"Erro ao obter o PDF do recurso: {codigo_recurso_selecionado}. Detalhes: {str(e)}",
                    code=NOT_FOUND,
                ) from e

            observacoes_fluxo_processo.append(
                (
                    "\n\n&nbsp;"
                    "\n\n3 - Análise e detecção de entidade de relacionamento entre: Recurso, Ofício e Ciência:\n\n"
                )
            )
            ciencias_total = 1
            for comunicacao in comunicacoes_filtradas[0:33]:
                if comunicacao.data_hora_primeira_ciencia:
                    oficio_text = f"Nº da Peça: {self.get_numero_ordem_peca_by_codigo_doc(comunicacao.codigo_documento, pecas)}\n"
                    # pego o conteúdo do oficio, ciencia e recurso:
                    try:
                        oficio_pdf = await obter_documento_pdf(
                            comunicacao.codigo_documento, token
                        )
                        with pdfplumber.open(oficio_pdf) as pdf:
                            oficio_text += (
                                pdf.pages[0].extract_text() if pdf.pages else ""
                            )
                    except Exception as e:
                        raise BusinessException(
                            f"Erro ao obter o PDF do ofício: {comunicacao.codigo_documento}. Detalhes: {str(e)}",
                            code=NOT_FOUND,
                        ) from e

                    # tenho que verificar pela lista de ciências se a ciência em questão é da Parte de Recurso.
                    for ciencia in comunicacao.ciencias:
                        for cod_doc in ciencia.documentos:
                            data_ciencia = datetime.fromisoformat(
                                ciencia.data_hora_ciencia
                            ).strftime("%d/%m/%Y")

                            ciencia_text = (
                                f"Número da Peça: {self.get_numero_ordem_peca_by_codigo_doc(cod_doc, pecas)} - "
                                f"Ciência: {str(ciencia.codigo)} - "
                                f"Data: {str(data_ciencia)} - "
                                f"Tipo Ciência: **{ciencia.tipo_ciencia}**\n"
                            )

                            observacoes_fluxo_processo.append(
                                f"3.{ciencias_total} - Análise de inferência: {ciencias_total}\n\n"
                            )
                            ciencias_total += 1
                            try:
                                # pego a ciência relacionada ao ofício, que é a parte que tem o destinatário
                                ciencia_pdf = await obter_documento_pdf(cod_doc, token)
                                with pdfplumber.open(ciencia_pdf) as pdf:
                                    # se não é AR extrai o texto do PDF normalmente
                                    if "AR" != ciencia.tipo_ciencia.strip().upper():
                                        ciencia_text += (
                                            pdf.pages[0].extract_text()
                                            if pdf.pages
                                            else ""
                                        )
                                    else:
                                        resposta_ar = (
                                            await self.check_aviso_recebimento_pdf(
                                                ciencia_pdf, llm_handler
                                            )
                                        )
                                        resposta_ar = (
                                            "**Documento Aviso de Recebimento (AR)**\n\n"
                                            + f"Número da Peça: {self.get_numero_ordem_peca_by_codigo_doc(cod_doc, pecas)} - "
                                            + (
                                                resposta_ar.content
                                                if hasattr(resposta_ar, "content")
                                                else str(resposta_ar)
                                            )
                                        )
                                        ciencia_text = resposta_ar

                            except Exception as e:
                                raise BusinessException(
                                    f"Erro ao obter o PDF da ciência: {cod_doc}. Detalhes: {str(e)}",
                                    code=NOT_FOUND,
                                ) from e

                            # submeto ao LLM para verificar se as partes arroladas foram cientificadas
                            prompt = self.prompt_tempestividade(
                                # partes="\n".join([r.nome for r in recorrentes_recurso]),
                                partes="",
                                recurso=recurso_text,
                                oficio=oficio_text,
                                ciencia=ciencia_text,
                            )

                            msgs = build_msgs_sys_user_prompt(
                                content_system="""Você é um analista perito em víncular entidades entre diferentes documentos.
                                Observe os documentos abaixo e verifique se a parte recorrente foi cientificada. \
                                A saída precisa ser obrigatoriamente sem markdown, sem formatação, somente texto puro.""",
                                content_human=prompt,
                            )

                            response_llm = (
                                await llm_handler.call_llm_structured_without_event(
                                    messages=msgs,
                                )
                            )

                            # se o vinculo de ciência entre os documentos bateu (SIM), pegar o prazo para a data_ciencia da vez
                            is_vinculacao_entidade_ciencia, justifcativa = (
                                response_llm.content.split("<-->")
                            )
                            is_vinculacao_entidade_ciencia = (
                                is_vinculacao_entidade_ciencia.strip().upper() == "SIM"
                            )

                            if is_vinculacao_entidade_ciencia:
                                data_prazo_by_ciencia = (
                                    await self.obter_data_prazo_tempestiva_por(
                                        data_inicio_contagem=data_ciencia,
                                        qte_dias=MAX_PRAZO_DIAS_RECURSO_TEMPESTIVO,
                                        token=token,
                                    )
                                )
                                is_tempestivo = self.verificar_tempestividade_datas(
                                    datetime.fromisoformat(
                                        recurso.data_hora_interposicao
                                    ).strftime("%d/%m/%Y"),
                                    data_ciencia,
                                    data_prazo_by_ciencia,
                                )

                                if is_tempestivo:
                                    response_llm = self.get_formatted_resposta(
                                        "**Recurso Tempestivo, a data de interposição está dentro do prazo observado.**",
                                        pecas,
                                        data_interposicao_recurso,
                                        comunicacao,
                                        cod_doc,
                                        data_ciencia,
                                        justifcativa,
                                        data_prazo_by_ciencia,
                                        ciencia,
                                    )
                                else:
                                    response_llm = self.get_formatted_resposta(
                                        "**Recurso NÃO Tempestivo, a data de interposição está fora do prazo observado.**",
                                        pecas,
                                        data_interposicao_recurso,
                                        comunicacao,
                                        cod_doc,
                                        data_ciencia,
                                        justifcativa,
                                        data_prazo_by_ciencia,
                                        ciencia,
                                    )
                                observacoes_fluxo_processo.append(
                                    self.get_formatted_comunicacao_detail(
                                        pecas,
                                        comunicacao,
                                        data_ciencia,
                                        justifcativa,
                                        cod_doc,
                                        ciencia,
                                    )
                                )
                                observacoes_fluxo_processo.append(
                                    "Por ter encontrado vínculo, encerra-se a análise de tempestividade."
                                )
                            else:
                                if comunicacao.data_hora_primeira_ciencia:
                                    data_ciencia = datetime.fromisoformat(
                                        comunicacao.data_hora_primeira_ciencia
                                    ).strftime("%d/%m/%Y")

                                else:
                                    data_ciencia = "não informada"

                                observacoes_fluxo_processo.append(
                                    self.get_formatted_comunicacao_detail(
                                        pecas,
                                        comunicacao,
                                        data_ciencia,
                                        justifcativa,
                                        cod_doc,
                                        ciencia,
                                    )
                                )
                                continue

                            return {
                                "resposta": response_llm,
                                "relatorio": (chr(10) * 2).join(
                                    obs for obs in observacoes_fluxo_processo
                                ),
                            }
            return {
                "resposta": (
                    "**Não foi possível identificar a Ciência da parte recorrente nos "
                    "documentos. Verifique o Relatório para mais detalhes.**"
                ),
                "relatorio": (
                    "*Etapas de análise de tempestividade executadas nos seguintes passos:*\n"
                    + chr(10).join(list(obs for obs in observacoes_fluxo_processo))
                ),
            }

        except BusinessException as erro:
            traceback.print_exc()
            raise ServiceException(
                f"Erro ao processar tempestividade: {erro.message}"
            ) from erro

        except Exception as erro:
            traceback.print_exc()
            raise ServiceException(
                f"Impossibilidade de obter insumos para a tempestividade, certifique-se de possuir acesso. erro: {erro}"
            ) from erro

    async def check_aviso_recebimento_pdf(
        self,
        pdf_binary: bytes,
        llm_handler: LLMHandler,
    ) -> str:
        try:
            # TESTE MOCADO:
            # pdf_path = os.path.abspath(
            #     os.path.join(
            #         "src/service", "AR-bem-apagado.pdf"
            #     )
            # )
            # async with aiofiles.open(pdf_path, "rb") as f:
            #     pdf_binary = await f.read()
            merged_img_binario = image_service.merge_pdf_pages_to_single_image(
                pdf_binary, dpi=150
            )
            img_base64 = image_service.image_to_base64(merged_img_binario)
            msgs = build_msgs_sys_user_prompt(
                content_system="""Você é perito em resgatar informações de imagens, seu foco são correspondências. \
                        Observe a imagem e extraia informações relevantes como: destinatário, data, assunto \
                        para análise de datas leia sempre no formato brasileiro, ou seja, dd/mm/yyyy ou dd/mm/yy \
                        havendo mais de uma data tente identificar a que corresponda com data de ciência ou data de recebimento da \
                        respectiva correspondência. Atente-se para carimbos de recebido, geralmente contém a data desejada \
                        na ausência ou dificuldade de leitura da data presente no carimbo tente buscar outros elementos que possam \
                        indicar a data de recebimento ou ciência. \

                        A saída precisa ser obrigatoriamente sem markdown, sem formatação, somente texto puro.

                        Retorne os dados extraídos no seguinte formato tabular:
                        destinatario: "Nome do destinatário",
                        data recebimento: "Data da recebimento correspondência",
                        observacoes: "Observações relevantes detalhes que possam trazer maior luz ao contexto,  \
                        como por exemplo se há carimbo de recebido, assinatura, etc."

                        IMPORTANTE:
                        Se houver qualquer carimbo que indique "AO REMETENTE", sobre o corpo da correspondência, indica que NÃO \
                        foi possível realizar a entrega, portanto a ciência não ocorreu, desta forma, retorne um texto de no \
                        máximo 5 linhas informando que a ciência não ocorreu, que o destinatário não foi encontrado e justifique \
                        a sua resposta explicando o motivo de ter inferido que a ciência não ocorreu, pode falar que encontrou um \
                        carimbo de retorno ao remetente ou algum carimbo/evidências com a mesma semântica que de a entender que a \
                        correspondência voltou.
                        """,
                content_human=[
                    {
                        "type": "text",
                        "text": "Devolva-me o máximo de informações possíveis sobre a imagem abaixo.",
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{img_base64}"},
                    },
                ],
            )
            resp = await llm_handler.call_llm_structured_without_event(messages=msgs)

            return resp if resp else "Nenhuma informação extraída do AR."
        except Exception as e:
            traceback.print_exc()
            raise BusinessException(
                f"Erro ao submeter a imagem extraída do documento de ciência do AR: {str(e)}",
                code=INTERNAL_SERVER_ERROR,
            ) from e

    def get_formatted_resposta(
        self,
        first_message,
        pecas,
        data_interposicao_recurso,
        comunicacao,
        cod_doc,
        data_ciencia,
        justifcativa,
        data_prazo_by_ciencia,
        ciencia,
    ):
        return (
            f"{first_message}\n\n"
            f"Data de interposição do recurso: {data_interposicao_recurso.strftime('%d/%m/%Y')}.\n\n"
            f"Data do prazo máximo(Ciência): {data_prazo_by_ciencia}. (calendário e-tcu)\n\n"
            f"{self.get_formatted_comunicacao_detail(pecas, comunicacao, data_ciencia, justifcativa, cod_doc, ciencia)}"
        )

    def get_formatted_comunicacao_detail(
        self,
        pecas: dict,
        comunicacao: ComunicacaoEtcu,
        data_ciencia: str,
        justifcativa: str,
        cod_documento_ciencia: int,
        ciencia: ComunicacaoEtcu,
    ):
        """
        Formata os detalhes da comunicação para exibição.
        Onde lê-se Comunicação entenda-se Ofício (para o domínio do negócio do TCU).
        """
        return (
            f"*Número Peça (Ofício):* {self.get_numero_ordem_peca_by_codigo_doc(comunicacao.codigo_documento, pecas)} [link]({configs.SISTEMA_GER_DOC_URL}/documentos/codigo/{self.get_codigo_documento_gestao_by_codigo_doc(comunicacao.codigo_documento, pecas)})\n\n"
            f"*Destinatário:* {comunicacao.nome_destinatario}\n\n"
            f"*Natureza:* {comunicacao.natureza}\n\n"
            f"*Número Peça (Ciência):* {self.get_numero_ordem_peca_by_codigo_doc(cod_documento_ciencia, pecas)} [link]({configs.SISTEMA_GER_DOC_URL}/documentos/codigo/{self.get_codigo_documento_gestao_by_codigo_doc(cod_documento_ciencia, pecas)})\n\n"
            f"*Ciência em:* {data_ciencia} (sistema)\n\n"
            f"*Justificativa:*  {'' if ciencia.tipo_ciencia.strip().upper() != 'AR' else 'Atenção documento AR (Aviso de Recebimento)\n\n'} `{justifcativa.strip()}`\n\n"
            f"&nbsp;\n\n"
        )

    def get_comunicacao_detail_structured(
        self,
        pecas: dict,
        comunicacao: ComunicacaoEtcu,
        data_ciencia: str,
        justifcativa: str,
        cod_documento_ciencia: int,
    ) -> dict:
        """
        Retorna os detalhes da comunicação em formato estruturado (dicionário).
        """
        return {
            "numero_peca_oficio": self.get_numero_ordem_peca_by_codigo_doc(
                comunicacao.codigo_documento, pecas
            ),
            "link_oficio": f"{configs.SISTEMA_GER_DOC_URL}/documentos/codigo/{self.get_codigo_documento_gestao_by_codigo_doc(comunicacao.codigo_documento, pecas)}",
            "destinatario": comunicacao.nome_destinatario,
            "natureza": comunicacao.natureza,
            "numero_peca_ciencia": self.get_numero_ordem_peca_by_codigo_doc(
                cod_documento_ciencia, pecas
            ),
            "link_ciencia": f"{configs.SISTEMA_GER_DOC_URL}/documentos/codigo/{self.get_codigo_documento_gestao_by_codigo_doc(cod_documento_ciencia, pecas)}",
            "data_ciencia": data_ciencia,
            "justificativa": justifcativa.strip(),
        }

    def get_codigo_documento_gestao_by_codigo_doc(
        self, codigo_documento: int, pecas: List[dict]
    ) -> str:
        """
        Obtém o número gestão documento que ser para buscar no gerancial-e-tcu

        Args:
            :param codigo: Código da peça.
            :param pecas: Lista de peças do processo.

        :return: Número de ordem da peça ou uma string vazia se não encontrado.
        """
        for peca in pecas:
            if peca["codigo"] == codigo_documento:
                return peca["codigoDocumentoGestao"]
        return ""

    def get_numero_ordem_peca_by_codigo_doc(
        self, codigo_documento: int, pecas: List[dict]
    ) -> str:
        """
        Obtém o número de ordem da peça com base no código.

        Args:
            :param codigo: Código da peça.
            :param pecas: Lista de peças do processo.

        :return: Número de ordem da peça ou uma string vazia se não encontrado.
        """
        for peca in pecas:
            if peca["codigo"] == codigo_documento:
                return peca["numeroOrdemPeca"]
        return ""

    def formatar_resposta_comunicacao_etcu(
        self, comunicacoes: List[ComunicacaoEtcu], pecas: List[dict]
    ) -> str:
        if not comunicacoes:
            return "Nenhuma comunicação encontrada."
        texto_formatado = ""
        for comunicacao in comunicacoes:
            codigo_documento = comunicacao.codigo_documento
            if codigo_documento not in [p["codigo"] for p in pecas]:
                continue

            documento = next(
                (p for p in pecas if p["codigo"] == codigo_documento), None
            )
            if documento:
                texto_formatado += (
                    f"\n\nPeça de Nº: {documento['numeroOrdemPeca']}\n\n"
                    f"Assunto: {documento['assunto']}\n\n"
                    f"Tipo Comunicação: {comunicacao.natureza} - \n\n"
                    f"Data hora: {datetime.fromisoformat(documento['dataHora']).strftime('%d/%m/%Y %H:%M:%S')}\n\n"
                    f"-------------------------------------"
                )

        return f"Exibindo Comunicações encontradas: {texto_formatado}"

    def prompt_tempestividade(
        self,
        partes: str,
        recurso: str,
        oficio: str,
        ciencia: str,
    ) -> str:
        """
        Gera um prompt para o LLM com as informações de tempestividade.

        Args:
            :param recurso: Recurso a ser avaliado.
            :param acordao: Acordão relacionado ao recurso.
            :param comunicacoes: Lista de comunicações relacionadas.

        :return: Prompt formatado.
        """
        return f"""
        O seguinte documento é um **ofício de comunicação**, indicando o(s) Órgão(s), Parte(s) ou Advogado(s) oficiado(s):
        <INICIO-OFICIO>
        {oficio}
        <FIM-OFICIO>

        O documento abaixo é a **ciência da comunicação**, contendo os destinatários que acusaram ciência:
        <INICIO-DOC-CIENCIA>
        {ciencia}
        <FIM-DOC-CIENCIA>

        A seguir, apresenta-se o documento de **Recurso**, impetrado pela parte interessada.
        Atente-se: a parte que recorre pode ser um Órgão, Parte ou Advogado.
        <INICIO-RECURSO>
        {recurso}
        <FIM-RECURSO>

        Com base nos documentos acima, verifique se a parte que consta no RECURSO foi **cientificada** por meio do OFÍCIO e \
        do DOCUMENTO DE CIÊNCIA.

        Para isso:
        - Extraia de cada documento os nomes ou entidades envolvidos.
        - Compare se a parte recorrente no RECURSO está também identificada no OFÍCIO e na CIÊNCIA.
        - Lembre-se que a ciência pode ter sido dada pelo próprio interessado ou por seu representante \
        (ex: advogado, responsável legal ou órgão representativo).

        **IMPORTANTE:**
        No documento de ciência, ignore trechos com a seguinte estrutura:
        `(Assinado eletronicamente) FULANO DE TAL Usuário habilitado a receber e a acessar comunicações pela plataforma \
        Conecta-TCU`
        → O nome apresentado nesses trechos **não deve ser considerado na análise**.

        **Responda apenas da seguinte forma:**
        - **SIM<-->** se identificar que a parte do recurso foi cientificada.
        - **NÃO<-->** se entender que a parte do recurso **não** foi cientificada.

        Após o `<-->`, justifique de forma **objetiva e sucinta**, mencionando **quais nomes ou entidades** você identificou e \
        por que acredita que houve (ou não) a ciência da parte recorrente.
        """

    def get_ssl_connector(self) -> aiohttp.TCPConnector:
        """
        Cria um conector SSL para a sessão HTTP.
        Utilizado para ignorar o certificado SSL auto-assinado.

        :return: Conector SSL configurado.
        """
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        return aiohttp.TCPConnector(ssl=ssl_context)
