import os
from collections import defaultdict
from typing import List

from src.domain.documento import Documento
from src.domain.enum.vote_example_enum import VotoTipoExemploEnum
from src.infrastructure.lang_graph.state.vote_states import DocumentoVoto
from src.infrastructure.realtimeaudio.util_realtime import Bcolors


def save_graph_image_local(graph, img_name):
    if graph:
        graph_image_path = os.path.join(os.path.dirname(__file__), img_name)
        graph_image = graph.get_graph().draw_mermaid_png()
        with open(graph_image_path, "wb") as f:
            f.write(graph_image)
            print(f"grafo salvo: {graph_image_path}")
    else:
        Bcolors.print_bold_red("Grafo não salvo")


def buscar_conteudo_peca_por_tipo(pecas, cod_tipo_documento):
    for peca in pecas:
        if peca.cod_tipo_documento == cod_tipo_documento:
            return peca.conteudo_peca
    return None


def filtrar_ultimas_pecas_por_tipo(
    pecas: List[Documento], quantidade: int = None, tipos: List[str] = None
) -> List[DocumentoVoto]:
    pecas_por_tipo = defaultdict(list)

    for peca in pecas:
        if not tipos or peca.tipo_documento in tipos:
            peca_dict = peca.dict()
            peca_dict.pop("conteudo_peca", None)
            pecas_por_tipo[peca.tipo_documento].append(
                DocumentoVoto(
                    **peca_dict, conteudo_peca="", tipo_documento_equivalente=""
                )
            )

    pecas_filtradas = []
    for tipo in tipos or pecas_por_tipo.keys():
        lista_pecas = pecas_por_tipo[tipo]
        lista_pecas.sort(key=lambda p: p.numero_ordem_peca, reverse=True)
        pecas_filtradas.extend(lista_pecas[:quantidade] if quantidade else lista_pecas)
    return pecas_filtradas


def obter_exemplos_de_voto(tipo_exemplo: VotoTipoExemploEnum) -> str:
    if tipo_exemplo == VotoTipoExemploEnum.VOTO_RECURSO_RESCONSIDERACAO_INICIAL:
        return """
        Ao elaborar o voto, sua tarefa prioritária é utilizar os votos indicados abaixo como referência de estrutura, sequência e
        encadeamento de ideias, estilo, linguagem e tom.
        Exemplos:
            Voto
            Aprecio recurso de reconsideração interposto por Francisco Cordeiro Moreira, à época dos fatos prefeito do município
            de General Sampaio, estado do Ceará, contra o Acórdão 8376/2023-TCU-Primeira Câmara, relatado pelo Ministro Jorge
            Oliveira.
            A deliberação foi prolatada nos autos da tomada de contas especial instaurada pela Caixa Econômica Federal (Caixa)
            ante a ausência de funcionalidade do objeto de contrato de repasse, sem aproveitamento útil da parcela executada.
            Segundo o parecer técnico emitido pela instituição, a estrutura de aço da cobertura da quadra necessita de reforço
            estrutural, e outras fiscalizações apontam que a obra não oferece estabilidade, havendo risco de desabamento dos
            pilares.
            No âmbito do TCU, a ex-prefeita Maria Ediene Monteiro do Nascimento de Castro foi condenada a ressarcimento do débit
            o e pagamento de multa uma vez que a inutilidade do objeto do convênio foi detectada ainda na primeira metade de seu
            mandato, permanecendo assim até o final de sua gestão.
            Quanto ao prefeito sucessor, Francisco Cordeiro Moreira, em face de sua revelia e da ausência de evidências nos autos
            que pudessem demonstrar ter ele envidado esforços para corrigir os problemas, o TCU julgou irregulares suas contas e
            impôs multa fundamentada no art. 58 da Lei 8.443/1992; outra irregularidade a ele atribuída foi o não atendimento da
            diligência efetuada pelo Tribunal, conforme ofício que consta da peça 54.
            Em síntese, o recorrente alega inexigibilidade da conclusão da obra em sua gestão em virtude da insuficiência de
            recursos financeiros e do término iminente do prazo da avença no momento da notificação sobre a paralisação da obra.
            Adicionalmente, sustenta ter havido erro de julgamento na decisão devido à falta de detalhamento dos critérios para
            determinação do valor da multa imposta, que teria excedido o mínimo estabelecido pelo Regimento Interno do TCU.
            Por fim, afirma a ocorrência de violação dos princípios da razoabilidade, proporcionalidade e isonomia porquanto a
            multa aplicada seria superior à infligida à sua antecessora.
            Em sua instrução a AudRecursos conclui que as alegações de defesa devem ser rejeitadas, propondo o não provimento
            ao apelo. Por seu turno, o Ministério Público junto ao TCU manifesta-se de acordo com as conclusões e proposta
            formulada pela unidade especializada.
            Feito o necessário resumo, passo a decidir.
            Quanto à preliminar de mérito, o exame de ofício realizado pela AudRecursos à peça 115 demonstra que não se operou a
            prescrição ordinária das pretensões punitiva e ressarcitória e que o processo não ficou paralisado por mais de três
            anos, afastando-se, também, a incidência da intercorrente.
            Já em relação ao mérito endosso os pareceres da unidade técnica e do MPTCU, adotando-os como fundamentos da minha
            decisão, sem prejuízos de fazer breves comentários sobre a matéria em discussão.
            De fato, o recorrente não trouxe aos autos documentos aptos a afastar as ocorrências que levaram à irregularidade de
            suas contas e à aplicação da multa. Não foi apresentado documento ou evidência de que tenha adotado providências no
            sentido de dar funcionalidade à obra parcialmente executada, tampouco justificou o não atendimento da diligência
            realizada pelo TCU.
            11. Contrapondo a alegação de Francisco Cordeiro Moreira sobre falta de tempo e recursos, observo que o contrato
            esteve ativo por um ano e meio durante seu mandato e, conforme indicado pela unidade técnica, havia saldo de
            R$ 85.693,83 na conta bancária vinculada ao contrato em 3/1/2017 (peça 31, fl. 5).
            12. Em relação ao valor da sanção aplicada, esta Corte não empreende dosimetria objetiva da multa. A fixação do valor
            pecuniário das penas a serem
            aplicadas tem como balizador o nível de gravidade dos ilícitos apurados, as circunstâncias fáticas e jurídicas
            envolvidas e a isonomia de tratamento em casos análogos; diante disso, as objeções do recorrente quanto a esse
            aspecto não encontram respaldo para serem acatadas.
            13. Por fim, quanto ao argumento de desproporcionalidade e irrazoabilidade do valor da multa, especialmente em
            comparação com a pena aplicada à ex-prefeita, é importante enfatizar que o valor mais elevado atribuído ao recorrente
            encontra justificativa por ter incorrido em duas condutas reprováveis. A fixação da multa levou em conta não apenas
            a gravidade individual de cada uma das condutas de Francisco Moreira, mas também a análise conjunta das
            irregularidades; portanto, também quanto a esse ponto, a decisão contestada não apresenta falhas que justifiquem
            alterações.
            Isso posto, VOTO no sentido de que o Tribunal acolha a minuta de acórdão que submeto à deliberação deste Colegiado.
            TCU, Sala das Sessões, em 19 de março de 2024.

            Exemplo 5:
            Voto
            Cuidam os autos de tomada de contas especial (TCE) autuada em razão de indícios de sobrepreço em contrato celebrado
            entre a Companhia Docas do Rio Grande do Norte (Codern) e o Consórcio Areia Branca, constituído pelas empresas
            Carioca Christiani-Nielsen Engenharia S.A., Construtora Queiroz Galvão S.A. e Constremac Construções Ltda., com o
            objetivo de realizar as obras de ampliação do Terminal Salineiro de Areia Branca, no Rio Grande do Norte.
            2. Esta TCE teve origem em processo que tratou de auditoria realizada no âmbito do Fiscobras 2011, quando foram
            identificados os seguintes indícios de irregularidade nas obras em tela: i) projeto básico deficiente; ii)
            sobrepreço decorrente de preços excessivos frente ao mercado; iii) inclusão de parcela referente ao IRPJ e CSLL
            na composição do BDI; iv) inexistência dos critérios de aceitabilidade de preços unitário e global; e v) deficiência
            na apresentação das informações constantes da planilha orçamentária do edital.
            3. Instada a se manifestar sobre os problemas no projeto das obras, a Codern apontou Emerson Fernandes Daniel Júnior
            - então gerente de Infraestrutura e Suporte Operacional - e Márcio Breno de Lima Paula - na qualidade de membro da
            Comissão de Fiscalização - como os profissionais que atestaram o serviço de elaboração do projeto.
            4. Ouvidos em audiência, Emerson Fernandes e Márcio Breno tiveram suas justificativas rejeitadas e, por meio do
            Acórdão 2754/2022-TCU-Segunda Câmara, de relatoria do Ministro-Substituto Emérito André Luís de Carvalho - esta
            Corte de Contas, entre outras decisões, julgou irregulares suas contas e aplicou-lhes multa.
            5. Irresignados com essa decisão, esses responsáveis interpuseram o recurso de reconsideração ora em análise.
            6. De início ratifico o despacho exarado pelo Ministro Bruno Dantas no sentido de que o presente recurso merece
            ser conhecido, porquanto preenche os requisitos de admissibilidade previstos no art. 33 da Lei 8.443/1992.
            6.1. Nesta oportunidade, os recorrentes alegam, preliminarmente, prescrição das pretensões punitiva e ressarcitória
            do TCU e, no mérito, responsabilidade da empresa Hidrotopo; observação de normas e obrigações contratuais e ausência
            de débito; ausência de benefício pessoal aliada a boa-fé, zelo, prudência e aplicação dos conhecimentos profissionais
            dos responsáveis; ausência de nexo causal entre a aprovação do projeto básico e eventual irregularidade; e
            desproporcionalidade da multa.
            7. No que tange à prescrição, tomando como marco inicial do prazo prescricional a data do conhecimento da
            irregularidade em fiscalização realizada pelo Tribunal (30/07/2011) e considerando os atos interruptivos relacionados
            pela unidade técnica e reproduzidos em meu relatório, concluo que, à luz do novel normativo do TCU que trata do tema
            - Resolução-TCU 344/2022 -, não estão prescritas as pretensões punitiva e ressarcitória em relação aos responsáveis.
            8. No mérito, peço vênias para discordar parcialmente da análise elaborada pela extinta Secretaria de Recursos e
            corroborada no parecer do Procurador Júlio Marcelo de Oliveira, representando o Ministério Público junto ao TCU,
            pelas razões que passo a expor.
            ***
            9. Para melhor entendimento do caso aqui tratado, rememoro que a empresa Hidrotopo foi a vencedora de processo
            licitatório realizado pela Codern visando à contratação de empresa de consultoria com vistas à elaboração e
            desenvolvimento de projeto executivo para ampliação do cais de barcaças e da plataforma do terminal salineiro de
            areia branca, conforme especificações técnicas constantes do Anexo I do edital de licitação
            (TC Processo 012.903/2011-6, peça 92, fls. 13-19).
            10. As mencionadas especificações estabeleciam os projetos específicos que deveriam ser elaborados pela empresa
            contratada (TC Processo 012.903/2011-6, peça 92, fls. 6-9):
            "1.3.Projetos específicos que deverão ser executados:
            ¿ 'Lay-out' geral definitivo, obtido a partir do desenho da área do Porto Ilha fornecido, com a incorporação das
            sugestões aprovadas de comum acordo com a CODERN.
            ¿ Ampliação do Porto Ilha mediante a incorporação de mais 2 linhas de 5 células no sentido longitudinal e mais 1
            linha de 5 células no sentido transversal, perfazendo uma área de 75 x 75 metros, aproximadamente, com profundidade
            natural da ordem de 8 metros;
            ¿ Aterro hidraúlico da área assim obtida com areia proveniente de jazida local;
            ¿ Ampliação do cais para barcaças existente em mais 75 metros, aproximadamente e profundidade de 8 metros;
            ¿ Sistema de iluminação e sinalização."
            11. Da mesma forma, definiam os elementos mínimos que deveriam compor cada projeto específico:
            "1.4. Tipo de documentos a serem elaborados:
            Para cada projeto básico específico deverão ser elaborados, no mínimo, os seguintes documentos, complementares
            entres si:
            ¿ Desenhos;
            ¿ Memórias de cálculo;
            ¿ Especificações;
            ¿ Memoriais descritivos;
            ¿ Planilhas e listas de quantidades;
            ¿ Orçamentos preliminares." 12. No relatório da auditoria (TC Processo 012.903/2011-6, peça 55), entre outras
            irregularidades, a equipe do TCU apontou os seguintes problemas no projeto básico das obras, decorrentes da ausência
            de:
            12.1. estudos prévios de sondagens geológicas;
            12.2. estudo de altura máxima de onda;
            12.3. estudo sobre empuxo ativo das células;
            12.4. memórias de cálculo de itens relevantes do orçamento;
            12.5. projeto do descarregador de barcaças;
            12.6. projeto para o sistema de proteção catódica; e
            12.7. projetos complementares de instalações prediais dos alojamentos, vestiários e sanitários.
            13. A ausência desses elementos levou à realização de alterações durante a execução do empreendimento, o que demandou
            a celebração de dois termos aditivos, que, somados, alcançaram 24,99% do valor contratado, equivalente ao valor
            histórico de R$ 43,7 milhões. 14. Em instrução à peça 99 do TC Processo 012.903/2011-6 (que deu origem à presente TCE)
            , a extinta Secretaria de Fiscalização de Obras Portuárias, Hídricas e Ferroviárias (SecobHidroFerrovia) detalhou os
            motivos para a responsabilização de Emerson Fernandes e Márcio Breno pelos problemas identificados no projeto das
            obras:
            "34. Por outro lado, as demais deficiências poderiam ser evitadas caso as especificações técnicas para contratação
            do projeto básico fossem melhor delineadas. Por exemplo, a especificação técnica (...), subscrita pelo gerente de
            infraestrutura e suporte operacional, Sr. Emerson Fernandes Daniel Junior, não descreve os estudos que a empresa
            projetista deveria realizar durante a elaboração do projeto.
            (...)
            36. As deficiências também poderiam ter sido evitadas com uma avaliação mais criteriosa dos parâmetros utilizados
            na elaboração dos projetos, bem como uma análise mais detalhada a respeito dos projetos entregues pela Hidrotopo.
            Caso os responsáveis exigissem novas sondagens geológicas e estudos de altura máxima de onda, não haveria
            necessidade de alteração, durante a execução da obra, das estruturas de contenção (estacas prancha). Se os
            responsáveis exigissem levantamentos batimétricos recentes, não haveria diferença significativa no volume de material
            necessário para o enchimento com areia das células de contenção da ampliação da ilha.
            37. Além disso, se os responsáveis tivessem realizado uma análise cuidadosa, teriam notado a ausência dos projetos
            arquitetônicos, dos projetos complementares de instalações prediais e de proteção catódica, e ainda teriam avaliado
            detalhadamente as memórias de cálculo utilizadas para justificar os coeficientes das composições de preços unitários.
            Também poderiam ter verificado que o projeto do descarregador de barcaças estava insuficiente, uma vez que não
            possuía identificação dos componentes básicos e não seria possível o aproveitamento dos perfis existentes." (grifei)
            15. Portanto, conforme justificou o ministro relator no voto condutor da decisão vergastada, Emerson Fernandes e
            Márcio Breno foram apenados em razão da aprovação do projeto das obras na forma apresentada pela empresa Hidrotopo
            Consultoria e Projetos, sem uma análise mais profunda da documentação ou sem a solicitação da projetista para a
            reformulação dos estudos juntamente com o fornecimento de toda a documentação exigida no edital de licitação.
            ***
            16. De acordo com os recorrentes, a Hidrotopo deveria ser responsabilizada civil, penal e administrativamente pelas
            deficiências no projeto, pois foi contratada em razão de a equipe técnica da Codern não possuir conhecimentos
            técnicos suficientes para a elaboração do projeto básico e da planilha orçamentária de obra com a complexidade
            que possui a ampliação do Terminal Salineiro de Areia Branca.
            17. De fato, a obra em tela é singular, e as especificações técnicas constantes do Anexo I do edital de licitação -
            assinadas por Emerson Fernandes -, bastante singelas, contrastam com a complexidade do empreendimento.
            18. Por esse mesmo motivo, quando da avaliação dos problemas identificados no projeto das obras (peça 99 do TC
            Processo 012.903/2011-6), a SecobHidroFerrovia apontou cuidados que poderiam ter sido adotados na elaboração do
            projeto de obra com tais características:
            28. (...) a análise indicou que o projeto original era antigo (anterior a 1974) e que a investigação da adequação
            dos parâmetros geotécnicos do projeto original deveria ter sido realizada nos estudos preliminares à elaboração do
            projeto básico, e não durante a elaboração do projeto executivo.
            29. Também foi destacado que a Codern e a empresa projetista admitiram a não realização dos estudos de campo e mar
            na elaboração do projeto básico com a profundidade que o TCU entende necessária, devido ao prazo de execução da obra
            e às limitações financeiras. Verificou-se que o projeto básico poderia ser realizado de forma mais criteriosa,
            especialmente quanto à seleção de seus parâmetros, haja vista a relevância para o mercado nacional e as
            características singulares de sua execução, conforme destacado pela própria autoridade portuária.
            19. Por entender que a equipe da Codern não possuía conhecimentos técnicos suficientes para a elaboração do projeto
            básico, a SecobHidroFerrovia foi criteriosa em sua avaliação, não propondo a responsabilização de Emerson Fernandes
            e Márcio Breno por questões que demandariam conhecimentos técnicos mais aprofundados, como a ausência de estudos
            sobre o empuxo ativo sobre as células de contenção, mas manteve seu entendimento quanto às ausências de:
            19.1. estudos prévios de sondagens geológicas;
            19.2. estudo de altura máxima de onda;
            19.3. memórias de cálculo de itens relevantes do orçamento;
            19.4. projeto do descarregador de barcaças;
            19.5. projeto do sistema de proteção catódica; e
            19.6. projetos complementares de instalações prediais dos alojamentos, vestiários e sanitários.
            20. Por certo, como responsáveis pela atestação do projeto da obra, Emerson Fernandes e Márcio Breno deveriam ter
            garantido a estrita observância ao que determina o inciso IX do art. 6º da Lei 8.666/1993, pois o projeto deveria
            estar acompanhado dos elementos necessários e suficientes, além de nível de precisão adequado, para caracterizar
            e permitir a perfeita execução do empreendimento. Deveriam, igualmente, ter exigido que a Hidrotopo apresentasse
            todos os documentos descritos no subitem 1.4 das especificações técnicas, transcritas acima.
            21. Ao receberem e aprovarem o projeto sem essas características, violaram esse dispositivo legal, o que demonstra
            falta de zelo e de prudência e, independentemente de auferição de benefícios ou vantagens pessoais, afasta sua boa-fé.
            22. No entanto, ao confrontar a relação de projetos que, por não terem sido elaborados pela Hidrotopo, levaram
            à responsabilização de Emerson Fernandes e Márcio Breno, verifico que os projetos do sistema de proteção catódica
            e de instalações prediais dos alojamentos, vestiários e sanitários não faziam parte do escopo da licitação.
            23. Em razão disso, pedindo vênias à Unidade de Auditoria Especializada em Recursos e ao Procurador Júlio Marcelo
            de Oliveira, que atuou nesta fase processual, tenho por justa a redução da multa aplicada aos responsáveis.
            ***
            24. Concluo, portanto, pelo conhecimento do recurso de reconsideração para, no mérito, dar-lhe provimento parcial,
            alterando a decisão questionada.
            Ante o exposto, voto por que este Colegiado aprove a minuta de acórdão que submeto à sua apreciação.¿¿
            TCU, Sala das Sessões, em tagDataSessao.

            Exemplo 5:
            VOTO
            Aprecio recurso de reconsideração interposto por Francisco Cordeiro Moreira, à época dos fatos prefeito do município
            de General Sampaio, estado do Ceará, contra o Acórdão 8.376/2023-TCU-1ª Câmara, relatado pelo Ministro Jorge Oliveira.
            2. A deliberação foi prolatada nos autos da tomada de contas especial instaurada pela Caixa Econômica Federal (Caixa)
            ante a ausência de funcionalidade do objeto de contrato de repasse, sem aproveitamento útil da parcela executada.
            Segundo o parecer técnico emitido pela instituição, a estrutura de aço da cobertura da quadra necessita de reforço
            estrutural, e outras fiscalizações apontam que a obra não oferece estabilidade, havendo risco de desabamento dos
            pilares.
            3. No âmbito do TCU, a ex-prefeita Maria Ediene Monteiro do Nascimento de Castro foi condenada a ressarcimento do
            débito e pagamento de multa uma vez que a inutilidade do objeto do convênio foi detectada ainda na primeira metade
            de seu mandato, permanecendo assim até o final de sua gestão.
            4. Quanto ao prefeito sucessor, Francisco Cordeiro Moreira, em face de sua revelia e da ausência de evidências nos
            autos que pudessem demonstrar ter ele envidado esforços para corrigir os problemas, o TCU julgou irregulares suas
            contas e impôs multa fundamentada no art. 58 da Lei 8.443/1992; outra irregularidade a ele atribuída foi o não
            atendimento da diligência efetuada pelo Tribunal, conforme ofício que consta da peça 54.
            5. Em síntese, o recorrente alega inexigibilidade da conclusão da obra em sua gestão em virtude da insuficiência
            de recursos financeiros e do término iminente do prazo da avença no momento da notificação sobre a paralisação da
            obra. Adicionalmente, sustenta ter havido erro de julgamento na decisão devido à falta de detalhamento dos critérios
            para determinação do valor da multa imposta, que teria excedido o mínimo estabelecido pelo Regimento Interno do TCU.
            Por fim, afirma a ocorrência de violação dos princípios da razoabilidade, proporcionalidade e isonomia porquanto a
            multa aplicada seria superior à infligida à sua antecessora.
            6. Em sua instrução a AudRecursos conclui que as alegações de defesa devem ser rejeitadas, propondo o não provimento
            ao apelo. Por seu turno, o Ministério Público junto ao TCU manifesta-se de acordo com as conclusões e proposta
            formulada pela unidade especializada.
            7. Feito o necessário resumo, passo a decidir.
            8. Quanto à preliminar de mérito, o exame de ofício realizado pela AudRecursos à peça 115 demonstra que não se operou
            a prescrição ordinária das pretensões punitiva e
            ressarcitória e que o processo não ficou paralisado por mais de três anos, afastando-se, também, a incidência da
            intercorrente.
            9. Já em relação ao mérito endosso os pareceres da unidade técnica e do MPTCU, adotando-os como fundamentos da minha
            decisão, sem prejuízos de fazer breves comentários sobre a matéria em discussão.
            10. De fato, o recorrente não trouxe aos autos documentos aptos a afastar as ocorrências que levaram à irregularidade
            de suas contas e à aplicação da multa. Não foi apresentado documento ou evidência de que tenha adotado providências
            no sentido de dar funcionalidade à obra parcialmente executada, tampouco justificou o não atendimento da diligência
            realizada pelo TCU.
            11. Contrapondo a alegação de Francisco Cordeiro Moreira sobre falta de tempo e recursos, observo que o contrato
            esteve ativo por um ano e meio durante seu mandato e, conforme indicado pela unidade técnica, havia saldo de
            R$ 85.693,83 na conta bancária vinculada ao contrato em 3/1/2017 (peça 31, fl. 5).
            12. Em relação ao valor da sanção aplicada, esta Corte não empreende dosimetria objetiva da multa. A fixação do
            valor pecuniário das penas a serem aplicadas tem como balizador o nível de gravidade dos ilícitos apurados, as
            circunstâncias fáticas e jurídicas envolvidas e a isonomia de tratamento em casos análogos; diante disso, as
            objeções do recorrente quanto a esse aspecto não encontram respaldo para serem acatadas.
            13. Por fim, quanto ao argumento de desproporcionalidade e irrazoabilidade do valor da multa, especialmente em
            comparação com a pena aplicada à ex-prefeita, é importante enfatizar que o valor mais elevado atribuído ao recorrente
            encontra justificativa por ter incorrido em duas condutas reprováveis. A fixação da multa levou em conta não apenas
            a gravidade individual de cada uma das condutas de Francisco Moreira, mas também a análise conjunta das
            irregularidades; portanto, também quanto a esse ponto, a decisão contestada não apresenta falhas que justifiquem
            alterações.
            Isso posto, VOTO no sentido de que o Tribunal acolha a minuta de acórdão que submeto à deliberação deste Colegiado.
        """
    elif tipo_exemplo == VotoTipoExemploEnum.VOTO_RECURSO_RECONSIDECAO_FINAL:
        return """
            Ao elaborar o voto, sua tarefa prioritária é utilizar os votos indicados abaixo como referência de estrutura,
            sequência e encadeamento de ideias, estilo, linguagem e tom.
            Exemplos:

            Exemplo 1
            Voto
            Aprecio recurso de reconsideração interposto por Francisco Cordeiro Moreira, à época dos fatos prefeito do município
            de General Sampaio, estado do Ceará, contra o Acórdão 8376/2023-TCU-Primeira Câmara, relatado pelo Ministro Jorge
            Oliveira.
            A deliberação foi prolatada nos autos da tomada de contas especial instaurada pela Caixa Econômica Federal (Caixa)
            ante a ausência de funcionalidade do objeto de contrato de repasse, sem aproveitamento útil da parcela executada.
            Segundo o parecer técnico emitido pela instituição, a estrutura de aço da cobertura da quadra necessita de reforço
            estrutural, e outras fiscalizações apontam que a obra não oferece estabilidade, havendo risco de desabamento dos
            pilares.
            No âmbito do TCU, a ex-prefeita Maria Ediene Monteiro do Nascimento de Castro foi condenada a ressarcimento do débito
            e pagamento de multa uma vez que a inutilidade do objeto do convênio foi detectada ainda na primeira metade de seu
            mandato, permanecendo assim até o final de sua gestão.
            Quanto ao prefeito sucessor, Francisco Cordeiro Moreira, em face de sua revelia e da ausência de evidências nos autos
            que pudessem demonstrar ter ele envidado esforços para corrigir os problemas, o TCU julgou irregulares suas contas e
             impôs multa fundamentada no art. 58 da Lei 8.443/1992; outra irregularidade a ele atribuída foi o não atendimento da
             diligência efetuada pelo Tribunal, conforme ofício que consta da peça 54.
            Em síntese, o recorrente alega inexigibilidade da conclusão da obra em sua gestão em virtude da insuficiência de
            recursos financeiros e do término iminente do prazo da avença no momento da notificação sobre a paralisação da obra
            . Adicionalmente, sustenta ter havido erro de julgamento na decisão devido à falta de detalhamento dos critérios
            para determinação do valor da multa imposta, que teria excedido o mínimo estabelecido pelo Regimento Interno do TCU.
            Por fim, afirma a ocorrência de violação dos princípios da razoabilidade, proporcionalidade e isonomia porquanto a
            multa aplicada seria superior à infligida à sua antecessora.
            Em sua instrução a AudRecursos conclui que as alegações de defesa devem ser rejeitadas, propondo o não provimento ao
            apelo. Por seu turno, o Ministério Público junto ao TCU manifesta-se de acordo com as conclusões e proposta formulada
            pela unidade especializada.
            Feito o necessário resumo, passo a decidir.
            Quanto à preliminar de mérito, o exame de ofício realizado pela AudRecursos à peça 115 demonstra que não se operou
            a prescrição ordinária das pretensões punitiva e ressarcitória e que o processo não ficou paralisado por mais de
            três anos, afastando-se, também, a incidência da intercorrente.
            Já em relação ao mérito endosso os pareceres da unidade técnica e do MPTCU, adotando-os como fundamentos da minha
            decisão, sem prejuízos de fazer breves comentários sobre a matéria em discussão.
            De fato, o recorrente não trouxe aos autos documentos aptos a afastar as ocorrências que levaram à irregularidade
            de suas contas e à aplicação da multa. Não foi apresentado documento ou evidência de que tenha adotado providências
            no sentido de dar funcionalidade à obra parcialmente executada, tampouco justificou o não atendimento da diligência
            realizada pelo TCU.
            Contrapondo a alegação de Francisco Cordeiro Moreira sobre falta de tempo e recursos, observo que o contrato esteve
            ativo por um ano e meio durante seu mandato e, conforme indicado pela unidade técnica, havia saldo de R$ 85.693,83
            na conta bancária vinculada ao contrato em 3/1/2017 (peça 31, fl. 5).
            12. Em relação ao valor da sanção aplicada, esta Corte não empreende dosimetria objetiva da multa. A fixação do
            valor pecuniário das penas a serem aplicadas tem como balizador o nível de gravidade dos ilícitos apurados, as
            circunstâncias fáticas e jurídicas envolvidas e a isonomia de tratamento em casos análogos; diante disso, as
            objeções do recorrente quanto a esse aspecto não encontram respaldo para serem acatadas.
            13. Por fim, quanto ao argumento de desproporcionalidade e irrazoabilidade do valor da multa, especialmente em
            comparação com a pena aplicada à ex-prefeita, é importante enfatizar que o valor mais elevado atribuído ao
            recorrente encontra justificativa por ter incorrido em duas condutas reprováveis. A fixação da multa levou em
            conta não apenas a gravidade individual de cada uma das condutas de Francisco Moreira, mas também a análise
            conjunta das irregularidades; portanto, também quanto a esse ponto, a decisão contestada não apresenta falhas
            que justifiquem alterações.
            Isso posto, VOTO no sentido de que o Tribunal acolha a minuta de acórdão que submeto à deliberação deste Colegiado.


            Exemplo 2:

            Voto
            Trata-se de tomada de contas especial instaurada pelo Ministério do Turismo em desfavor
            de Gilseppe de Oliveira Sousa, prefeito de Aroeiras/PB na gestão 2009-2012, em razão da
            impugnação total dos valores repassados por meio de convênio que teve por objeto a
            realização do projeto intitulado "Festa de São Pedro".
            Apesar de não se questionar a execução do objeto da avença, a irregularidade na
            contratação das atrações musicais por inexigibilidade de licitação e a ausência de nexo
            causal entre os recursos transferidos e a realização do evento culminaram na prolação
            do Acórdão 821/2020-TCU-Segunda Câmara, relator Ministro Aroldo Cedraz, por meio do
            qual o Tribunal julgou irregulares as contas do recorrente, condenando-o ao pagamento
            do débito apurado e da multa prevista no art. 57 da Lei 8.443/1992.
            Irresignado com a decisão, o ex-gestor interpôs o presente recurso de revisão,
            argumentando, em suma que: as cartas de exclusividade da empresa contratada, Carlos
            Abílio Ferreira da Silva EPP, demonstrariam a ausência de irregularidades no
            procedimento de inexigibilidade de licitação; os documentos juntados em sede recursal
            comprovariam a legalidade da contratação e o efetivo pagamento à referida empresa; e o
            julgamento pela irregularidade das contas e a imputação do débito não teriam justa
            causa, pois o objeto foi executado e a contratação por via de exclusividade temporária
            seria prática admitida à época.
            A Unidade de Auditoria Especializada em Recursos (AudRecursos), em pareceres
            uniformes, após analisar os argumentos e os elementos apresentados, propõe negar
            provimento ao apelo; o Ministério Público de Contas, representado pelo Procurador
            Rodrigo Medeiros de Lima, manifesta-se de acordo com o encaminhamento.
            Apresentado o histórico, passo a decidir.
            Ratifico o conhecimento do recurso realizado no despacho de peça 67 ante o
            preenchimento dos requisitos de admissibilidade, previstos nos arts. 32, inciso III, e 35,
            inciso III, da Lei 8.443/1992.
            Quanto ao mérito, acolho as análises promovidas e incorporo seus fundamentos a este
            voto, sem prejuízo dos comentários a seguir.
            De início, verifico a não incidência de prescrição ao caso, conforme análise contida no
            item 5 da instrução reproduzida no relatório antecedente.
            Como bem avaliou a unidade técnica, os novos documentos colacionados pelo
            recorrente não se mostraram suficientes para afastar as irregularidades que motivaram
            sua condenação: a) contratação de artistas por inexigibilidade de licitação baseada em
            cartas de exclusividade apenas para data e local específico; e b) ausência de
            comprovação de nexo de causalidade entre os recursos federais repassados e os
            pagamentos efetivamente realizados aos artistas, em descumprimento a cláusula
            expressa do convênio.
            A contratação direta de artistas com suporte em cartas de exclusividade temporárias,
            considerada irregular pelo Tribunal em reiteradas deliberações, tal como no Acórdão
            96/2008-TCU-Plenário, relator Ministro Benjamin Zymler, também constituiu afronta direta
            à Cláusula Terceira, inciso II, alínea "oo", do ajuste em questão.
            De igual modo, a ausência de comprovação do efetivo recebimento do cachê por parte
            dos artistas, além de impedir a confirmação do nexo de causalidade entre recursos e
            execução do objeto, também caracterizou descumprimento de dispositivos do termo de
            convênio (Cláusula Terceira, inciso II, alínea "oo" e Cláusula Décima Segunda, parágrafo
            primeiro, alínea "g"):
            "CLÁUSULA TERCEIRA - DAS OBRIGAÇÕES DOS PARTÍCIPES
            [...]
            II. Compete ao CONVENENTE:
            [...]
            oo) apresentar na prestação de contas, quando da contratação de artistas, consagrados,
            enquadrados na hipótese de inexigibilidade prevista no inciso III do art. 25 da Lei nº
            8.666/1993, atualizada, por meio de intermediários ou representantes, cópia do contrato
            de exclusividade dos artistas com o empresário contratado, registrado em cartório, sob
            pena de glosa dos valores envolvidos. Ressalta-se que o contrato de exclusividade
            difere da autorização que confere exclusividade apenas para os dias
            correspondentes à apresentação dos artistas e que é restrita à localidade do evento,
            conforme dispõe o Acórdão 296/2008-TCU-Plenário do TCU;
            pp) encaminhar ao CONCEDENTE documento comprobatório do efetivo recebimento do
            cachê por parte dos artistas, e/ou bandas, e/ou grupos, emitido pelo contratante dos
            mesmos.
            [...]
            CLÁUSULA DÉCIMA SEGUNDA - DA PRESTAÇÃO DE CONTAS
            [...]
            PARÁGRAFO PRIMEIRO. A prestação de contas deverá ser elaborada com rigorosa
            observância às disposições da Portaria Interministerial n2 127/2008, atualizada, devendo
            ser composta, além dos documentos e informações inseridos pelo CONVENENTE no
            SICONV, do seguinte:
            [...]
            g) documento comprobatório do efetivo recebimento do cachê por parte dos artistas,
            e/ou bandas, e/ou grupos, emitido pelo contratante dos mesmos;" (grifos nossos)
            Dessa forma, concluo que as razões recursais apresentadas por Gilseppe de Oliveira
            Sousa não se mostram suficientes para elidir as irregularidades que levaram à sua
            condenação, razão pela qual deve o presente recurso de revisão ser considerado
            improcedente.
            Ante o exposto, VOTO no sentido de que o Tribunal adote a minuta de acórdão que ora
            submeto à deliberação deste Colegiado.

            Exemplo 3:

            VOTO

            Em exame, recurso de reconsideração interposto por Carlos Augusto Silveira Sobral
            contra o Acórdão 11534/2022-TCU-Primeira Câmara, da relatoria do Ministro-Substituto
            Weder de Oliveira.
            Cuidam os autos de tomada de contas especial instaurada pelo Fundo Nacional de
            Desenvolvimento da Educação (FNDE) em desfavor do recorrente e de José Romualdo
            Souza Costa, ex-prefeitos de Coronel João Sá/BA nos períodos respectivos de 2009 a 2012
            e 2017 a 2020, para o primeiro, e de 2013 a 2016, para o segundo, em razão da omissão no
            dever de prestar contas da aplicação dos recursos repassados por força do Termo de
            Compromisso 2812/2012.
            O referido ajuste teve como objeto a aquisição de mobiliário escolar, equipamentos de
            climatização, projetor multimídia e ônibus escolar e vigeu entre 1º/6/2012 e 1º/8/2014,
            com data final para prestação de contas fixada em 9/9/2017 e valor de R$ 1.366.424,00,
            integralmente repassado ao município em 28/6/2012.
            A prestação de contas não foi apresentada pelos responsáveis no prazo estabelecido,
            razão pela qual foram notificados pelo tomador de contas para que regularizassem a
            pendência ou devolvessem os recursos, porém, permaneceram inertes.
            Com base em informações sobre a movimentação financeira do termo de compromisso
            obtidas em diligência feita ao Banco do Brasil, a unidade técnica concluiu que apenas
            Carlos Augusto Silveira Sobral foi responsável pela gestão da quase totalidade dos valores
            repassados, assim como pela prestação de contas da avença, o que resultou na exclusão
            de José Romualdo Souza Costa da relação processual.
            Antes de esta Corte realizar a citação e a audiência do responsável remanescente no
            processo, o FNDE informou que recebeu a prestação de contas em 28/1/2019,
            intempestivamente, concluindo pela execução parcial do objeto, pois 6 dos 28 aparelhos
            de ar-condicionado adquiridos não foram distribuídos às escolas (peça 76), e que restaria
            ainda o débito de R$ 252.548,00, descontado o depósito de restituição, pelo município
            com recursos oriundos da conta do Fundeb, em 1º/4/2019, de R$ 1.911.249,04 (peça 77),
            relacionado à diferença no cálculo da atualização monetária.
            Regularmente citado, o responsável não apresentou alegações de defesa nem efetuou o
            recolhimento do débito atribuído, fato que conduziu ao julgamento pela irregularidade de
            suas contas e à condenação ao pagamento de débito atualizado e de multa.
            Irresignado, interpôs a peça recursal ora examinada.
            II
            Preliminarmente, ratifico o teor do despacho de admissibilidade no sentido de conhecer
            do recurso de reconsideração, nos termos do art. 32 da Lei 8.443/1992 c/c o art. 285 do
            RITCU.
            Foram as seguintes as questões invocadas pelo recorrente: a) nulidade do acórdão por ter
            declarado o responsável revel apesar de ter apresentado sua defesa de forma tempestiva
            (peça 145, p. 2-3); e b) condenação ao pagamento de débito e multa, mesmo
            reconhecendo a devolução dos recursos (peça 145, p. 3-5).
            Quanto à primeira, como observado pelas instâncias antecedentes, o tema já foi por ele
            suscitado, em sede de embargos de declaração (peça 122), e foi apropriadamente
            enfrentado pelo relator a quo (peça 135, p. 3-4). Em suma, os ofícios citatórios que lhe
            foram dirigidos - Ofícios 16752 e 16753/2022-TCU/Seproc (peças 99 e 100) - não foram
            respondidos, fato que ensejou sua revelia; a resposta ao Ofício 69154/2021-TCU/Seproc
            (peça 86) se deu pela municipalidade, em sede de oitiva que lhe foi dirigida, com o
            objetivo de dirimir dúvida específica naquela ocasião não esclarecida nos autos, como
            procedimento preliminar à citação do ex-prefeito.
            O relator a quo ponderou que, ainda que fosse considerada a aludida peça, esta seria
            inepta à defesa de Carlos Augusto Silveira Sobral, tendo em vista que a unidade técnica
            promovera a análise do seu conteúdo, concluindo que a resposta do município era
            imprestável para dirimir a questão levantada ou modificar as conclusões (peça 135, p. 4),
            na forma que segue (peça 95, p. 3):
            "23. Nesse passo, cumpre observar que o Município nada esclareceu sobre o contexto e
            os cálculos que resultaram nas transferências de R$ 981.824,04, R$ 446.400,00 e R$
            483.025,00, totalizando R$ 1.911.249,04, da Conta corrente 14476-2 mantida na Agência
            3913-6 do Banco do Brasil S/A, relacionada ao Fundo de Manutenção e Desenvolvimento
            da Educação Básica e de Valorização dos Profissionais da Educação (Fundeb), para conta
            corrente de titularidade da referida prefeitura.
            24. Com efeito, sua resposta à peça 92 limitou a afirmar que: envidou esforços para
            levantar o máximo de informações sobre este processo, uma vez que os fatos são
            relativos ao mandato que se findou em 31/12/2012; como os recursos somente foram
            repassados em setembro de 2012, não houve tempo hábil para implementar todas as
            ações previstas no ajuste; somente foi possível efetuar a compra de 28 aparelhos de ar-condicionado,
            sendo que a instalação deveria ter sido realizada pelo prefeito sucessor; e
            ante a impossibilidade de executar todas as ações pactuadas, o Município devolveu os
            recursos em 2019 (peça 92).
            25. Veja-se que a questão das transferências ocorridas em 2019 fora apenas tangenciada
            na manifestação do Município, ao alegar que devolveu recursos ante a impossibilidade de
            executar o objeto do Termo de Compromisso à época, porém nenhuma linha foi dedicada
            ao motivo de ter se valido de recursos do Fundeb para tanto, nem mesmo os cálculos que
            o levaram a devolver o valor mencionado."
            A revelia, portanto, está devidamente caracterizada, não havendo razão para declarar a
            nulidade do acordão recorrido, nos termos dispostos no RITCU: "Art. 173. A parte não
            poderá arguir nulidade a que haja dado causa ou para a qual tenha, de qualquer modo,
            concorrido".
            Relativamente ao segundo ponto arguido, o recorrente aponta que acórdão vergastado,
            embora reconheça a devolução dos recursos, condenou-o ao pagamento de débito e
            imputou-lhe multa. Alega que sua defesa não foi considerada, que a transferência de
            valores entre contas públicas não teria obstruído a fiscalização, que teria o município
            enfrentado crise financeira e, ainda, que sua conduta não se caracterizou por má-fé ou
            desvios.
            No entanto, a defesa de Carlos Augusto Silveira Sobral não foi desconsiderada; apenas
            não foi apropriada para afastar o débito apurado. No caso, o responsável não foi
            condenado em débito pelo fato de haver realizado transferências para outras contas do
            município; tal ocorrência, no entanto, combinada ao fato de a devolução do valor ao
            FNDE ter sido feita a partir de saldo de conta vinculada ao Fundeb da municipalidade,
            motivou comunicação ao Tribunal de Contas dos Municípios do Estado da Bahia e à
            Procuradoria da República no Estado da Bahia para as devidas apurações, pela afronta às
            disposições que regem o termo de compromisso e aos regulamentos pertinentes àquele
            fundo.
            O recorrente foi condenado em débito, como já apresentado pelo relator a quo (peça 135,
            p. 4), porque o montante devolvido pelo município, de R$ 1.911.049,04 em 1º/11/2019,
            era inferior ao valor correto a ser ressarcido aos cofres do FNDE; levou em consideração
            os valores nominais, esquecendo de considerar a atualização monetária que sobre eles
            incide, de acordo com o tempo decorrido entre seus créditos, de sete anos e quatro
            meses.
            Ademais, na quantificação do débito, foram considerados como créditos os valores
            ressarcidos pelo município e a homologação da despesa de R$ 47.740,00, relativa aos 22
            aparelhos de ar-condicionado localizados, em suas respectivas datas de ocorrência,
            conforme tabela constante do acórdão vergastado.
            Sendo assim, concluo que os argumentos recursais são, portanto, insuficientes para
            afastar a irregularidade e a responsabilidade imputadas ao recorrente, motivo pelo qual
            conheço do recurso para, no mérito, negar-lhe provimento.
            Por fim, embora não suscitado pelo recorrente, reitero a inocorrência de prescrição, nos
            moldes já apregoados pelo relator a quo.
            Diante do exposto, manifesto-me pela aprovação da minuta de acórdão que ora submeto
            à apreciação deste Colegiado.

            Exemplo 4:

            VOTO

            Aprecio recurso de reconsideração interposto por Genivaldo Menezes Delgado, ex-prefeito do município de Águas
            Belas/PE (gestões 2009-2012 e 2013-2016), em face do Acórdão 12076/2023-TCU-Primeira Câmara, que julgou irregulares
            suas contas ,impondo-lhe condenação em débito e aplicação de multa em razão da não comprovação
            da boa e regular utilização dos recursos do Programa Nacional de Apoio ao Transporte
            do Escolar (Pnate) referentes ao exercício de 2012.
            2. A decisão recorrida, entre outras medidas, condenou o recorrente ao pagamento de
            débitos totalizando R$ 437.337,10 (valor histórico), bem assim lhe aplicou a multa de
            R$ 40.000,00, com fulcro nos arts. 1º, I, 16, III, "b" e "c", 19, 23, III, e 57 da Lei
            8.443/1992, tendo em conta a inexistência de correlação entre as despesas apontadas no
            extrato bancário e aquelas registradas na relação de pagamentos, o que inviabilizou o
            nexo de causalidade entre os recursos transferidos e a finalidade do programa.
            3. Irresignado, sustenta: i) ocorrência de prescrição; ii) suposta perda de objeto
            da Tomada de Contas Especial (TCE) em face da existência de ações de improbidade
            em curso; iii) ausência de fundamentos para instauração do processo e consequente
            inexistência de dano; e iv) necessidade de redução do valor da multa imposta.
            4. A Unidade de Auditoria Especializada em Recursos (AudRecursos) opina pelo
            conhecimento do apelo e, no mérito, propõe negar-lhe provimento; o Ministério Público
            junto ao TCU se manifesta em igual direção.
            5. Preliminarmente, ratifico o juízo de admissibilidade do recurso, nos termos do exame
            de peça 59 e do despacho de peça 62, que concederam efeito suspensivo aos subitens
            9.1, 9.2, 9.3 e 9.4 do acórdão recorrido, nos termos dos arts. 32, I, e 33 da Lei
            8.443/1992 c/c o art. 285 do RITCU.
            6. Quanto ao mérito, acompanho as conclusões e os encaminhamentos da unidade
            instrutora, cujos fundamentos, reproduzidos no relatório precedente, foram igualmente
            endossados pelo representante do Parquet. Acrescento, ademais, alguns comentários
            sobre a matéria, que entendo serem determinantes para a decisão.
            7. Em relação à alegada prescrição da pretensão punitiva, o responsável sustenta que, se
            adotando o prazo de cinco anos para a prescrição, conforme fixou o STF no Tema 899
            da Repercussão Geral, teria ocorrido o esgotamento do lapso entre a data do último
            repasse (4/12/2012) ou, ainda, da data-limite para prestação de contas (31/12/2015) e a
            da citação efetiva (22/3/2022).
            8. Não procede a assertiva, pois, de acordo com a Resolução-TCU 344/2022 e à luz do
            entendimento sedimentado no STF e na própria jurisprudência desta Casa, os diversos
            marcos interruptivos ocorridos, contados a partir do fim do prazo para prestação de
            contas (30/04/2013), transcritos no § 16 do relatório precedente (notificações, pareceres,
            autorizações de instauração de TCE, citação válida, decisão condenatória recorrível),
            não ensejaram o transcurso de mais de 5 anos sem iniciativa estatal válida ou mais de 3
            anos sem impulso processual; dessa forma, não ocorreu a prescrição ordinária ou a
            intercorrente.
            9. No tocante à suposta perda de objeto, em razão de ações de improbidade em trâmite
            na 23ª Vara Federal da Subseção Judiciária de Garanhuns/PE (processos 0800777-
            52.2021.4.05.8305 e 0800729-93.2021.4.05.8305), importa destacar que o ordenamento
            jurídico brasileiro acolhe o princípio da independência das instâncias, sendo
            perfeitamente possível que, sobre o mesmo fato, haja simultâneas apurações no âmbito
            civil (improbidade), penal (se for o caso) e administrativo (TCE).
            10. Nessa linha, a mera existência de ação judicial, mesmo com objeto semelhante, não
            inviabiliza a atuação fiscalizadora e sancionadora desta Corte de Contas, de modo que
            tal argumentação não se sustenta. Eventual condenação na esfera judicial poderá deduzir
            aquilo que for previamente ressarcido aos cofres públicos, rechaçando-se qualquer
            hipótese de bis in idem.
            11. Esse entendimento tem ampla e consolidada jurisprudência nesta Corte, no STF e no
            STJ. A ementa transcrita a seguir (MS 26.969/DF - relatoria do Ministro Luiz Fux)
            aborda fundamentos e efeitos do princípio da independência das instâncias:
            "Ementa: 1. O Tribunal de Contas tem atribuição fiscalizadora acerca de verbas
            recebidas do Poder Público, sejam públicas ou privadas (MS n° 21.644/DF), máxime
            porquanto implícito ao sistema constitucional a aferição da escorreita aplicação de
            recursos oriundos da União, mercê da interpretação extensiva do inciso II do art. 71 da
            Lei Fundamental. 2. O art. 71, inciso II, da CRFB/88 eclipsa no seu âmago a
            fiscalização da Administração Pública e das entidades privadas. 3. É cediço na doutrina
            pátria que 'o alcance do inciso [II do art. 71] é vasto, de forma a alcançar todos os que
            detenham, de alguma forma, dinheiro público, sem seu sentido amplo. Não há exceção e
            a interpretação deve ser a mais abrangente possível, diante do princípio republicano, (...)
            '. (OLIVEIRA, Regis Fernandes de. Curso de Direito Financeiro. 3ª ed. São Paulo:
            Revista dos Tribunais, 2010. p. 564). 4. O Decreto nº 200/67, dispõe de há muito que
            'quem quer que utilize dinheiros públicos terá de justificar seu bom e regular emprego
            na conformidade das leis, regulamentos e normas emanadas das autoridades
            administrativas competentes.'. 5. O Tribunal de Contas da União, sem prejuízo de sua
            atuação secundum constitutionem, atua com fundamento infraconstitucional, previsto no
            art. 8º da Lei Orgânica desse órgão fiscalizatório. 6. As instâncias judicial e
            administrativa não se confundem, razão pela qual a fiscalização do TCU não inibe
            a propositura da ação civil pública, tanto mais que, consoante informações prestadas
            pela autoridade coatora, 'na hipótese de ser condenada ao final do processo judicial,
            bastaria à Impetrante a apresentação dos documentos comprobatórios da quitação do
            débito na esfera administrativa ou vice-versa.'. Assim, não ocorreria duplo
            ressarcimento em favor da União pelo mesmo fato. 7. Denegação da segurança, sem
            resolução do mérito, diante da falta de apresentação, nesta ação, de fundamento capaz
            de afastar a exigibilidade do título constituído pelo TCU em face da Impetrante, ficando
            ressalvado, ex vi do art. 19 da Lei nº 12.016, o direito de propositura de ação própria, ou
            mesmo de eventual oposição na execução fiscal ou na ação civil pública para o
            afastamento da responsabilidade da Impetrante.
            (MS 26.969, Relator (a): Luiz Fux, Primeira Turma, julgado em 18-11-2014, Acórdão
            Eletrônico DJe 11-12-2014) " (grifos acrescidos)
            12. Portanto, rejeita-se a alegação de perda de objeto por existirem, em paralelo, ações
            de improbidade em curso tratando da mesma matéria.
            13. Alegou-se, ainda, a inexistência de fundamentos para condenação, haja vista o
            parecer da Coordenação de Apoio ao Transporte do Escolar (COATE) e, supostamente,
            o da Diretoria Financeira do FNDE apontarem aprovação com ressalvas das contas e
            inexistência de irregularidades. Entretanto, os autos são claros ao demonstrar que, desde
            a fase interna da TCE, identificou-se prejuízo ao erário, porque as informações
            financeiras apresentadas não permitiram aferir o efetivo nexo de causalidade entre as
            despesas efetuadas e a execução do programa.
            14. O mencionado parecer relata divergências entre as movimentações bancárias e a
            relação de pagamentos, demonstrando que o responsável não comprovou a destinação
            dos valores ao objetivo do Pnate. O mero registro de parcial utilização ou de suposto
            atendimento do transporte escolar não substitui a necessidade de documentação que
            demonstre, inequivocamente, a vinculação dos desembolsos ao programa.
            15. Além disso, consta dos autos que o recorrente, mesmo instado a comprovar o
            correto emprego dos recursos ou a sua devolução (peça 10, p.1), não se manifestou
            durante a fase interna. Nessas circunstâncias, prevalece o entendimento expendido pela
            unidade instrutiva, no sentido de que a irregularidade detectada não foi elidida.
            16. Por fim, quanto ao pleito de redução da multa, não se vislumbra
            desproporcionalidade no valor cominado (R$ 40.000,00), que corresponde a fração
            aproximada de 10% do montante histórico do débito, sendo inferior ao limite legal
            máximo (100% do valor do dano, nos termos do art. 57 da Lei 8.443/1992); também
            não se identificou peculiaridade fática que justificasse a atenuação da sanção.
            17. Registro, ademais, a necessidade de corrigir materialmente o subitem 9.2 do
            acórdão, em razão do alerta do representante do Ministério Público de Contas, para que
            o recolhimento do débito seja direcionado ao Fundo Nacional de Desenvolvimento da
            Educação (FNDE), em vez de ao Tesouro Nacional.
            18. Portanto, ante a insuficiência das razões recursais para alterar a decisão impugnada,
            deve-se negar provimento ao recurso, mantendo-se a condenação em débito e a multa
            impostas a Genivaldo Menezes Delgado, bem como corrigindo-se o subitem 9.2 do
            acórdão relativamente ao cofre público correto para recolhimento do débito apurado.
            Ante o exposto, VOTO pela aprovação da minuta de acórdão que ora submeto ao
            Colegiado.

            Exemplo 5:

            VOTO

            Em exame, recurso de reconsideração interposto por Joselino Padilha, ex-prefeito do município de
            Rurópolis/PA (gestões 2017-2020 e 2021-2024), em face do
            Acórdão 3.287/2024-TCU-1ª Câmara, de relatoria do Ministro Benjamin Zymler,
            prolatado nos autos desta Tomada de Contas Especial (TCE), instaurada pela
            Superintendência de Desenvolvimento da Amazônia (Sudam).
            2. A decisão recorrida julgou irregulares as contas do recorrente, condenando-o a
            ressarcir a quantia histórica de R$ 514.570,00 e a pagar multa no montante de R$
            330.000,00 por não comprovar a boa e regular aplicação dos recursos que lhe foram
            repassados, consoante detalhado no subitem 9.1 do acórdão questionado.
            3. A presente TCE foi instaurada pela Sudam em desfavor de Joselino Padilha, tendo
            em vista as falhas relacionadas ao Convênio 883885/2019, cujo objeto consistiu na
            aquisição de equipamentos (motoniveladora e carreta agrícola) para manutenção de
            estradas vicinais naquela municipalidade, com vigência de 9/12/2019 a 9/6/2020,
            totalizando R$ 604.000,00 (R$ 600.000,00 da União e R$ 4.000,00 de contrapartida).
            4. Ante a ausência de comprovação adequada dos gastos, o responsável foi
            regularmente citado, porém deixou transcorrer in albis o prazo para se manifestar. Com
            base na documentação disponível, a unidade técnica concluiu pela revelia e pela
            irregularidade das contas, entendimento seguido pelo Ministério Público junto ao TCU
            (MPTCU), tendo o Tribunal, em consequência, proferido o Acórdão 3.287/2024-TCU-1ª
            Câmara, ora recorrido.
            5. O recorrente, pois, insurge-se em caráter preliminar, apontando nulidade na
            citação, porquanto os ofícios para apresentação de defesa teriam sido recebidos por pessoa
            estranha ao processo. Já no mérito, argumenta que, embora tenha sido apresentada fora
            do prazo - por falta de conhecimento operacional do sistema -, a prestação de contas do
            convênio foi devidamente protocolada e comprova a correta aplicação dos R$ 514.570,00
            na aquisição do maquinário, afastando qualquer dano ao erário, enriquecimento ilícito ou
            dolo; enfatiza sua boa-fé e pleiteia o provimento do recurso, para que suas contas sejam
            julgadas regulares com ressalva e extintos o débito e a multa imputados.
            6. Em sua análise, endossada pelo MPTCU, a Unidade de Auditoria Especializada
            em Recursos (AudRecursos) propõe negar provimento ao presente apelo por considerar
            válidas as citações dirigidas ao recorrente e por concluir que a prestação de contas
            apresentada é inidônea à comprovação da regularidade físico-financeira da avença;
            destaca, ainda, que eventual ausência de má-fé não possui o condão de afastar a
            cominação de sanções pelo TCU, porquanto não é pressuposto de sua aplicação.
            7. Brevemente historiados os passos processuais, adianto que acolho a referida
            proposta, incorporando-se a respectiva análise às minhas razões de decidir.
            8. Preliminarmente, ratifico o despacho de admissibilidade constante da peça 106,
            proferido nos termos do art. 32, inciso I, c/c o art. 33 da Lei 8.443/1992, conhecendo-se
            do recurso, porquanto atendidos os requisitos legais.
            9. De ofício, e em razão de se tratar de matéria de ordem pública, examino a
            ocorrência de prescrição. À luz do art. 10 da Resolução-TCU 344/2022, que regulamenta
            a Lei 9.873/1999 no âmbito desta Corte de Contas, verifica-se que o termo inicial
            prescricional se deu em 12/8/2021, primeiro dia útil após a data final para prestação de
            contas ao órgão concedente.
            10. O curso do prazo foi interrompido, notadamente, em 13/10/2023, por notificação
            válida do recorrente (art. 5º, inciso I, do normativo), e, posteriormente, em 30/4/2024, por
            prolação do acórdão condenatório (art. 5º, inciso IV), não se configurando, dessa forma,
            nenhuma paralisação superior a três anos que atraísse a prescrição intercorrente (art. 8º);
            assim, não transcorreu prazo suficiente a que se consumasse a prescrição das pretensões
            ressarcitória e punitiva do Tribunal.
            11. Ainda em caráter preliminar, Joselino Padilha suscita a nulidade de sua citação
            sob o argumento de que o Aviso de Recebimento (AR) teria sido assinado por terceiro
            estranho ao processo. Nada obstante, a jurisprudência consolidada do TCU (v.g. Acórdãos
            da 2ª Câmara 2.684/2017, rel. Min. Ana Arraes, e 11.321/2016, rel. Min. Augusto Nardes,
            entre outros), em harmonia com precedentes do Supremo Tribunal Federal, é no sentido
            de que é válida a citação por AR endereçada ao domicílio do responsável,
            independentemente de o próprio destinatário ter aposto a assinatura no documento (art.
            22, inciso II, da Lei 8.443/1992; art. 179, inciso V, do RITCU).
            12. Observa-se que as comunicações foram entregues no endereço devidamente
            indicado no cadastro oficial, inexistindo irregularidade apta a inquinar a citação de
            nulidade.
            13. No mérito, sustenta ter apresentado a prestação de contas em 19/11/2021,
            inclusive anexando relatório do sistema transfere.gov.br e cópia de nota fiscal emitida
            pela empresa fornecedora das motoniveladoras. Verifica-se, no entanto, que a
            documentação foi rejeitada pela Sudam, sobretudo em razão da intempestividade na
            apresentação, inexistindo prova robusta da execução física e financeira do ajuste; o
            Parecer Financeiro 203, de 19/11/2021, que contemplou a apreciação da documentação
            em referência, considerou irregular a execução financeira do convênio, assinalando que,
            in verbis (peça 20, p. 2):
            “4.3 - O convenente não gerou os seguintes relatórios de execução de competência
            de análise financeira: Receita e Despesa do Plano de Trabalho; Financeiro do Plano
            de Trabalho; Pagamentos Realizados; Documentos de Liquidação Incluídos. Os
            referidos relatórios foram aprovados pelo fiscal concedente.
            4.4. - O convenente não devolveu o saldo remanescente (conforme art. 60 da Portaria
            Interministerial 424/2016).
            4.5. - O convenente não enviou a prestação de contas para análise.”
            14. Ainda que se possa afastar a tipificação de “omissão no dever de prestar contas”,
            a prestação de contas, tardia, não alcançou seu intento, porquanto inapta à demonstração
            da congruência entre a movimentação bancária da conta específica do ajuste e os
            respectivos comprovantes das despesas, elementos necessários para estabelecer o nexo de
            causalidade entre os dispêndios realizados e os recursos transferidos (Acórdão
            8.800/2016-2ª Câmara, rel. Min.-Subst. Marcos Bemquerer): em estando ausente o liame
            causal entre repasse e execução, persiste o dano ao erário, correspondente ao total de R$
            514.570,00, efetivamente repassados ao município e não satisfatoriamente comprovados.
            15. As falhas remanescentes impedem, ainda, que se comprove a consecução do
            objeto do repasse e o atingimento do fim público. Há indicativos de que parte do objeto
            pactuado (carreta agrícola) nem sequer foi adquirida, a exemplo da ressalva feita pela
            própria superintendência quanto à licitação correspondente.
            16. Com efeito, a conduta que ensejou a condenação deixa de ser caracterizada como
            “omissão no dever de prestar contas”, considerada mais grave, para se enquadrar como
            ausência de demonstração da boa e regular aplicação dos valores transferidos, em
            consonância com os termos da citação endereçada ao recorrente (peça 51, p. 7-8) e sob a
            mesma fundamentação legal esposada no acórdão combatido (arts. 1º, inciso I, 16, inciso
            III, alínea “c”, 19 e 23, inciso III, da Lei 8.443/1992).
            17. Mesmo que persistam falhas relevantes - as quais mantêm a necessidade de
            ressarcimento ao erário e caracterizam erro grosseiro na forma do art. 28 da Lei de
            Introdução às Normas do Direito Brasileiro (Lindb) -, a circunstância de ter havido
            prestação de contas, embora extemporânea e insuficiente, afasta o responsável do cenário
            de absoluta inércia. Precedentes desta Corte (v.g. Acórdãos 429/2025-TCU-1ª Câmara,
            954/2024-TCU-Plenário, 10.935/2023-TCU-1ª Câmara, entre outros) evidenciam que,
            em casos nos quais não há comprovação de dolo ou má-fé, tampouco desídia absoluta, a
            sanção costuma ser atenuada para 5% do valor do dano, em lugar dos 50% inicialmente
            atribuídos, o que se alinha ao princípio da proporcionalidade e aos critérios de dosimetria
            do Tribunal, que levam em conta o grau de participação e a gravidade da conduta do
            responsável, bem como eventual inexistência de antecedentes indicativos de reincidência
            ou má-fé.
            18. Por fim, ainda que se argua boa-fé ou ausência de dolo, relembre-se que a
            jurisprudência do TCU não exige comprovação de má-fé como requisito para impor
            penalidades. A conduta omissiva ou comissiva, consubstanciada na inobservância do
            dever de prestar contas de modo completo, já enseja a responsabilidade perante o
            Tribunal, independentemente da existência de benefício pessoal; logo, o argumento não
            se mostra capaz de elidir nem o débito nem a multa.
            19. Portanto, apesar de ser possível afastar a irregularidade consistente na “omissão
            no dever de prestar contas” - haja vista a apresentação extemporânea de documentos ao
            concedente -, verifica-se que o conjunto probatório é insuficiente para demonstrar a
            regularidade física e financeira do objeto, em especial pela ausência dos extratos
            bancários da conta específica, dos respectivos comprovantes de despesa e de execução
            efetiva de todos os itens conveniados.
            20. O presente recurso de reconsideração deve, portanto, ser provido parcialmente, de
            modo a reduzir o valor da multa aplicada a Joselino Padilha pelo Acórdão 3.287/2024-
            TCU-1ª Câmara.
            Ante o exposto, manifesto-me por que o Tribunal aprove o acórdão que ora
            submeto à deliberação deste Colegiado.

            Exemplo 6:

            Voto

            Aprecio recurso de reconsideração interposto por Júlio César Ferreira Leite e Karla
            Cominatti Jardim Oliveira contra o Acórdão 10815/2023-TCU-Primeira Câmara, de
            relatoria do Ministro Jorge Oliveira, proferido nos autos da
            presente Tomada de Contas Especial (TCE), instaurada pelo Fundo Nacional de Saúde
            (FNS/MS) em razão de supostas irregularidades na aplicação de recursos do Sistema
            Único de Saúde (SUS) no âmbito do Programa Farmácia Popular do Brasil - Aqui Tem
            Farmácia Popular (PFPB).
            A decisão recorrida julgou irregulares as contas do estabelecimento comercial JGM
            Farmácia Ltda., dos ora recorrentes e de outros responsáveis (Jaques Vasconcelos Araújo
            e Alisson Sena Pontes), condenando-os em débito e aplicando multas com fundamento
            no art. 57 da Lei 8.443/1992 ante falhas na execução do programa, consistentes na
            dispensação de medicamentos sem notas fiscais que comprovassem a aquisição e no
            registro de dispensação de medicamentos em nome de pessoas falecidas.
            Em sua peça recursal, os responsáveis sustentam, em síntese: (i) ocorrência de
            prescrição; (ii) cerceamento de defesa, dado o extenso lapso temporal entre os fatos
            (2014-2015) e a citação nesta TCE; (iii) ilegitimidade passiva a partir de 9/5/2014, pois
            teriam se retirado da sociedade naquele momento; e (iv) ausência de culpa grave que
            justificasse a aplicação da multa pessoal.
            A Unidade de Auditoria Especializada em Recursos examinou os argumentos (peças 192-
            194) e concluiu que não houve prescrição ou cerceamento de defesa e que os recorrentes
            permanecem responsáveis pelo débito, pois, de fato, figuraram como sócios-administradores até 19/9/2014,
            data do efetivo registro na Junta Comercial. Todavia, à luz
            de precedentes recentes sobre a apenação de pessoas físicas no âmbito do Programa
            Farmácia Popular, a unidade técnica propõe afastar as multas do art. 57 da Lei
            8.443/1992 em relação aos ora recorrentes e, por equidade, estender o afastamento a
            todos os demais responsáveis pessoas físicas no processo; o Ministério Público de
            Contas anuiu a tal encaminhamento.
            Acolho os pareceres uníssonos de ambos, incorporando-os às minhas razões de decidir,
            sem prejuízo de tecer considerações apenas sobre os pontos que considero de maior
            relevo, por dever de síntese.
            Em preliminar, os recorrentes alegam consumação da prescrição. Entretanto, conforme
            detalhadamente exposto na instrução, o marco inicial da contagem do prazo
            prescricional deu-se com a emissão do Relatório de Auditoria do Denasus, em 28/6/2016.
            Desde então, vários atos interruptivos se sucederam, entre os quais destaco: notificações
            de cobrança em 2017 e 2020, citação por edital em 30/12/2020, novas citações em 2022
            e o próprio Acórdão 10815/2023-TCU-Primeira Câmara (peça 192, p. 5-7).
            À luz da Resolução-TCU 344/2022, portanto, não se verifica a consumação da prescrição,
            seja principal, seja intercorrente.
            Complementarmente, anoto que a notificação dirigida a um dos responsáveis
            identificados no processo interrompe a contagem da prescrição intercorrente para todos,
            conforme assentado pela jurisprudência desta Corte (Acórdão 3246/2024-TCU-Segunda
            Câmara, rel. Ministro Antonio Anastasia), que, ressalte-se, tem reconhecido a
            possibilidade de múltiplas interrupções no curso prescricional, conforme preconiza o art.
            5º, § 1º, do normativo e o Acórdão 1364/2024-TCU-Plenário, rel. Min. Jorge Oliveira; assim,
            afasto a tese de prescrição.
            Também não prospera a alegação de cerceamento de defesa. Os autos registram que os
            ora recorrentes foram notificados diversas vezes, tanto na fase interna do procedimento
            quanto na fase externa, recebendo oportunidade para apresentar elementos. A
            AudRecursos demonstrou não haver omissão ou demora injustificada que prejudiquem a
            ampla defesa (peça 192, p. 8), sendo certo que o mero transcurso do tempo, por si só, não
            conduz ao reconhecimento de iliquidabilidade das contas ou à impossibilidade de
            contraditório se os responsáveis não comprovam, objetivamente, ser inviável juntar
            documentos.
            Nesse passo, observo que a jurisprudência desta Corte é firme em exigir, para o
            reconhecimento de prejuízo efetivo à ampla defesa, que o interessado demonstre,
            concretamente, a inviabilidade de produção de provas - o que não foi feito.
            Os recorrentes sustentam que, a partir de 9/5/2014, teriam deixado a sociedade
            comercial, amparados em instrumento de transferência firmado com outros sócios.
            Contudo, como bem pontuou a então SecexTCE e confirmou a AudRecursos, sobreveio,
            somente em 19/9/2014, o registro efetivo de alteração do contrato social na Junta
            Comercial, conforme preveem o Código Civil (arts. 1.150 e 1.151) e a Lei 8.934/1994 (arts.
            32 e 36). Até aquela data, a posição formal dos recorrentes ainda era de sócios-administradores da JGM
            Farmácia Ltda., inclusive perante terceiros e órgãos de controle.
            Assim, não há como afastar a responsabilidade de Júlio César Ferreira Leite e Karla
            Cominatti Jardim Oliveira pelos fatos ocorridos até 18/9/2014, tampouco excluir seu dever
            de prestar contas e responder pela irregularidade aqui apurada.
            No mérito, a AudRecursos e o Ministério Público de Contas, após verificarem que os
            recorrentes não trouxeram elementos aptos a afastar o débito, propõem, entretanto, o
            afastamento da multa aplicada às pessoas físicas, à luz de jurisprudência recente deste
            Tribunal em casos de irregularidades no Programa Farmácia Popular do Brasil (Acórdãos
            de 1ª Câmara 3.796/2024- e 6.202/2024, rel. Ministro Benjamin Zymler, e 3.736/2024, rel.
            Ministro-Substituto Weder de Oliveira).
            Essa linha de precedentes, inaugurada pelo Acórdão 954/2024-TCU-Plenário, de minha
            relatoria, a despeito de a empresa e seus administradores serem solidariamente
            responsáveis pela reposição dos recursos do programa, a imposição da multa prevista no
            art. 57 da Lei 8.443/1992 a pessoas físicas requer a demonstração de conduta
            individualizada e nexo de causalidade específico, não bastando a mera condição de sócio
            ou administrador. Nos termos desses julgados, o TCU tem entendido que a sanção
            pecuniária não lhes deve ser aplicada de modo automático, salvo se restar delineada a
            atuação culposa ou dolosa do dirigente em particular.
            No caso em exame, a decisão recorrida fixou a multa sem evidenciar condutas
            específicas dos sócios-administradores. A própria instrução originária apontou a
            irregularidade como sendo o descumprimento dos requisitos formais de dispensação e
            guarda dos documentos comprobatórios de aquisição dos medicamentos; não houve,
            contudo, descrição pormenorizada das ações ou omissões de cada dirigente, a revelar
            culpa grave individualmente caracterizada.
            Dessa forma, reputo acertada a conclusão da AudRecursos ao propor o afastamento da
            multa em relação aos recorrentes e aos demais responsáveis pessoas físicas.
            Destaco que persiste o dever de ressarcimento, conforme fundamentado no julgamento
            recorrido, porquanto a pessoa jurídica (JGM Farmácia Ltda.) e quem figurava formalmente
            como responsável no período do dano se mantêm passíveis de responder pelo prejuízo
            histórico causado ao Fundo Nacional de Saúde. Contudo, quanto à aplicação da sanção
            pecuniária do art. 57 da Lei Orgânica do TCU, deve prevalecer o entendimento de que não
            se comprovou, de forma individualizada, a atuação culposa ou dolosa dos sócios-administradores.
            Pelas razões acima, conheço do recurso e acolho-o em parte, apenas para excluir a
            sanção pecuniária aplicada aos ora recorrentes, estendendo-se a exclusão aos demais
            responsáveis pessoas físicas, com fundamento no art. 281 do Regimento Interno do TCU;
            ficam mantidos os demais termos do acórdão recorrido, inclusive a condenação em
            débito.
            Para finalizar, anoto que a AudRecursos destacou ainda erro material na decisão recorrida
            quanto à distribuição de parcelas de débito solidário entre Jaques Vasconcelos Araújo e
            Alisson Sena Pontes: como se trata de responsabilidade atribuída a responsáveis não
            recorrentes, a unidade instrutiva apenas registrou o equívoco, sem propor nenhuma
            retificação formal neste apelo.
            Em atenção à Súmula TCU 145, a correção do erro material acertadamente constatado
            pela unidade técnica pode ser efetuada de ofício. Sendo assim, cabe expurgar duas
            parcelas do cômputo de débito imputado a Jaques Vasconcelos Araújo, nos valores de R$
            28.404,48 (28/11/2014) e R$ 37,80 (28/11/2014). Conquanto ambas tenham sido
            equivocadamente suprimidas do débito associado a Alisson Sena Pontes em
            solidariedade com a empresa JGM Farmácia Ltda., abstenho-me de promover o retorno
            dos autos ao relator a quo para realização de nova citação em razão do estágio avançado
            em que se encontra este processo.
            Ante o exposto, VOTO no sentido de que este Colegiado aprove a minuta de acórdão que
            ora submeto à deliberação
            """
    elif tipo_exemplo == VotoTipoExemploEnum.ACORDAO_RELACAO:
        return """
            Exemplos de Acórdãos de Relação
            Exemplo 1.1:
            Cuidam os autos de representação acerca de possíveis irregularidades
            ocorridas na Oportunidade 7004254859, conduzida pela Petróleo Brasileiro S.A.
            (Petrobras), cujo objeto consiste na aquisição de computadores corporativos (desktops,
            notebooks e acessórios), com garantia estendida e prestação de serviços de suporte
            técnico, processada nos termos da Lei 13.303/2016 e do Regulamento próprio da estatal.
            Considerando que a representação preenche os requisitos de admissibilidade
            previstos no art. 87, § 2º, da Lei 13.303/2016, c/c os arts. 235 e 237, inciso VII, do
            Regimento Interno do TCU, e no art. 103, § 1º, da Resolução-TCU 259/2014
            Considerando que, em sede de exame perfunctório (peça 11), foi indeferido
            pedido de medida cautelar;
            Considerando as informações e documentos encaminhados pela estatal (peças
            15, 16, 17-32 e 54), bem como a oitiva realizada (peça 48), em que, dentre outros pontos,
            restou evidenciada a adoção de modelo de adjudicação por lote único - prática justificada
            pela economia de escala e racionalização de custos - não tendo sido, contudo, definidas
            no edital as necessárias balizas de aceitabilidade de preços unitários;
            Considerando que a ausência de critérios de aceitabilidade de preços unitários
            pode viabilizar jogo de planilha, em afronta ao art. 56, § 4º, da Lei 13.303/2016 e à
            jurisprudência desta Corte de Contas (Acórdãos 2.767/2011-TCU-Plenário e 2.804/2013-
            TCU-2ª Câmara);
            Considerando que a contratação de bens e serviços se revelou vantajosa, a
            despeito da ausência dos referidos critérios, não se verificando, dentro do escopo
            considerado na análise, dano ao erário;
            Considerando o pedido de ingresso como parte interessada formulado por
            Dell Computadores do Brasil Ltda., à luz do art. 146, § 2º, do Regimento Interno/TCU e
            do art. 2º, § 2º, da Resolução-TCU 36/1995, com redação dada pela Resolução-TCU
            213/2008, sem a demonstração de razão legítima ou risco a direito subjetivo próprio;
            Considerando as razões expostas na instrução final (peça 56-58) elaborada
            pela unidade técnica;
            Os Ministros do Tribunal de Contas da União, reunidos em sessão da Primeira
            Câmara, na forma do art. 143, inciso V, alínea “a”, do Regimento Interno, ACORDAM,
            por unanimidade, em:
            a) conhecer da presente representação e, no mérito, considerá-la parcialmente
            procedente;
            b) dar ciência à Petróleo Brasileiro S.A., nos termos do art. 9º, inciso I, da
            Resolução-TCU 315/2020, acerca da ausência de definição de critérios de aceitabilidade
            de preços unitários capazes de prevenir a formulação de propostas globalmente mais
            baratas, porém desequilibradas em itens específicos, em afronta ao art. 56, § 4º, da Lei
            13.303/2016 e aos entendimentos consolidados nos Acórdãos 2.767/2011-TCU-Plenário
            e 2.804/2013-TCU-2ª Câmara.
            c) indeferir, com fulcro no art. 146, § 2º, do Regimento Interno/TCU, o
            pedido de ingresso como parte interessada apresentado por Dell Computadores do Brasil
            Ltda., facultando-lhe, todavia, vista e cópia das peças não sigilosas após a publicação
            desta deliberação, se requerido;
            d) informar à Petrobras e ao representante o teor deste acórdão; e
            e) arquivar os presentes autos, nos termos do art. 169, inciso V, do Regimento
            Interno do TCU.
            Exemplo 1.2:
            Cuidam os autos de tomada de contas especial instaurada pelo Fundo
            Nacional de Saúde/Ministério da Saúde em desfavor da empresa Drogaria Principal de
            Parque Paulista Ltda. e de Leonardo Alves dos Santos em razão da aplicação irregular de
            recursos do Sistema Único de Saúde no âmbito do Programa Farmácia Popular do Brasil
            - Aqui Tem Farmácia Popular (PFPB).
            Considerando que este Tribunal, por meio do Acórdão 2.892/2024-TCU-1ª
            Câmara, entre outras medidas, julgou irregulares as contas da empresa e de Leonardo
            Alves dos Santos, condenando-os ao pagamento do débito descrito no subitem 9.1 e
            aplicando-lhes as multas do subitem 9.2;
            considerando que o Acórdão 5004/2024-TCU-1ª Câmara revisou e apostilou
            o acórdão condenatório sem alterar os valores das dívidas;
            considerando que o TCU, no presente processo, autorizou, excepcionalmente,
            o pagamento das dívidas da empresa em 60 parcelas mensais, conforme o item 9.3 do
            Acórdão 2892/2024-TCU-1ª Câmara;
            considerando que Leonardo Alves dos Santos solicitou o parcelamento em
            240 vezes sem apresentar documentos que comprovem incapacidade econômico financeira ou justifiquem
            nova excepcionalização.
            considerando as razões expostas na instrução elaborada no âmbito da
            Secretaria de Apoio à Gestão de Processos (peças 152 e 153);
            Os ministros do Tribunal de Contas da União, reunidos em sessão da Primeira
            Câmara, na forma dos arts. 143, inciso V, alínea "b" e § 3º, e de acordo com os pareceres
            emitidos nos autos, ACORDAM, por unanimidade, em indeferir o pedido de
            parcelamento extraordinário de dívida, em 240 vezes, apresentado por Leonardo Alves
            dos Santos, por falta de amparo legal ou jurisprudencial para seu deferimento, uma vez
            que o Tribunal já autorizou previamente o parcelamento das dívidas em até 60 parcelas e
            que não há comprovação documental da incapacidade de pagamento por parte dos
            responsáveis.
            Exemplo 2:
            Cuidam os autos de tomada de contas especial instaurada pelo Fundo
            Nacional de Saúde/Ministério da Saúde em desfavor da empresa S.O.S. Farma Ltda., de
            Karla Fogaça da Silveira e de Letícia Pellin Garibaldi em razão da aplicação irregular de
            recursos do Sistema Único de Saúde no âmbito do Programa Farmácia Popular do Brasil
            - Aqui Tem Farmácia Popular (PFPB), no período de 14/3/2013 a 6/8/2015.
            Considerando que o Acórdão 954/2024-TCU-Plenário julgou irregulares as
            contas da empresa, de Karla Fogaça da Silveira e de Letícia Pellin Garibaldi, condenando as ao pagamento de débito e
            aplicando multa à empresa, com base nos arts. 1º, I, e 16, III,
            “b” e “c”, da Lei 8.443/1992 c/c os arts. 19 e 23, III, da mesma lei, e no art. 57 da
            LO/TCU;
            considerando que a empresa S.O.S. Farma Ltda. foi extinta por liquidação
            voluntária em 18/5/2017, antes da decisão condenatória de 15/5/2024, sendo inaplicável
            a multa devido à sua natureza personalíssima, conforme o art. 5º, inciso XLV, da
            Constituição Federal;
            considerando que, em razão disso, a unidade técnica propõe a aplicação, por
            analogia, do art. 3º, § 2º, da Resolução-TCU 178/2005, com redação dada pela Resolução TCU 235/2010,
            para tornar sem efeito a multa aplicada à empresa extinta;
            considerando que a citação da empresa ocorreu após sua extinção, em 2021,
            conforme apontado pelo MPTCU;
            considerando a jurisprudência deste Tribunal considera nulos os atos
            processuais decorrentes da citação de pessoa jurídica já extinta (Acórdãos 2752/2022 e
            3491/2024, ambos da 1ª Câmara);
            considerando a nulidade da citação de peça 71 e dos atos dela decorrentes,
            mantendo-se válidos os atos processuais e deliberações do Acórdão 954/2024 que não
            estejam vinculados à referida citação;
            considerando as razões expostas na instrução elaborada no âmbito da
            Secretaria de Apoio à Gestão de Processos e o parecer exarado pelo MPTCU (peças 30-
            32);
            Os ministros do Tribunal de Contas da União, reunidos em sessão do Plenário,
            na forma dos arts. 143, inciso I, alínea "b", e de acordo com os pareceres emitidos nos
            autos, ACORDAM, por unanimidade, em rever, de ofício, o Acórdão 954/2024-TCU Plenário, sessão de 15/5/2024,
            Ata nº 19/2024, com fundamento no artigo 3º, § 2º, da
            Resolução-TCU 178/2005, com redação dada pela Resolução-TCU 235/2010, para tornar
            insubsistente a penalidade de multa aplicada à empresa S.O.S. Farma Ltda.
            Exemplo 3:
            Trata-se de representação referente a possíveis irregularidades no Pregão Eletrônico
            5/2024, sob a responsabilidade do Conselho de Arquitetura e Urbanismo do Estado do
            Rio de Janeiro (CAU/RJ), cujo objeto é a contratação de solução de tecnologia da
            informação e comunicação de Whatsapp Business.
            Considerando que a representação atende aos requisitos de admissibilidade
            aplicáveis, conforme disposto no art. 170, § 4º, da Lei 14.133/2021, c/c os arts. 235 e 237
            do Regimento Interno deste Tribunal, e no art. 103, § 1º, da Resolução-TCU 259/2014;
            Considerando a ausência dos requisitos necessários para a adoção de medida
            cautelar;
            Considerando que, em análise de mérito às peças 14-15, não foram
            constatadas irregularidades que comprometam a validade do certame;
            Os Ministros do Tribunal de Contas da União, reunidos em sessão da Primeira
            Câmara, na forma do art. 143, inciso V, alínea “a”, do Regimento Interno, e de acordo
            com o parecer emitido nos autos, ACORDAM, por unanimidade, em:
            a) conhecer da representação, por atender aos requisitos de admissibilidade e,
            no mérito, considerá-la improcedente;
            b) informar o Conselho de Arquitetura e Urbanismo do Estado do Rio de
            Janeiro e o representante quanto ao teor desta decisão;
            c) arquivar os autos, nos termos do art. 169, inciso V, do Regimento Interno
            deste Tribunal.
            Exemplo 4:
            Trata-se de representação, com pedido de medida cautelar, a respeito de possíveis
            irregularidades ocorridas no Pregão Eletrônico 14/2024, sob a responsabilidade da
            Coordenação-Geral de Material e Patrimônio do Ministério da Saúde (CGMP/MS), cujo
            objeto é a contratação de serviços de secretariado e vigilância, a serem executados com
            regime de dedicação exclusiva de mão de obra na sede do Ministério da Saúde.
            Considerando que a representação atende aos requisitos de admissibilidade
            constantes no art. 170, § 4º, da Lei 14.133/2021, c/c os arts. 235 e 237 do Regimento
            Interno deste Tribunal, e no art. 103, § 1º, da Resolução-TCU 259/2014;
            Considerando a ausência dos pressupostos necessários à adoção de medida
            cautelar, tendo em vista que não se constatou perigo da demora, bem como não se
            verificou a plausibilidade jurídica dos argumentos apresentados;
            Considerando, no mérito, a improcedência das alegações de irregularidades
            relativas à habilitação da empresa vencedora do Grupo 1 (vigilância) e à suposta
            utilização indevida de “robôs” de lances, não se evidenciando afronta aos princípios da
            isonomia, competitividade e legalidade que comprometam a validade do certame;
            Os Ministros do Tribunal de Contas da União, reunidos em sessão da Primeira
            Câmara, na forma do art. 143, inciso V, alínea “a”, do Regimento Interno, e de acordo
            com o parecer emitido nos autos, ACORDAM, por unanimidade, em:
            a) conhecer da representação, por atender aos requisitos de admissibilidade
            previstos no art. 170, § 4º, da Lei 14.133/2021 c/c os arts. 235 e 237, VII, do Regimento
            Interno do TCU e, no mérito, considerá-la improcedente;
            b) indeferir o pedido de medida cautelar formulado pelo representante, ante a
            inexistência dos requisitos necessários à sua concessão;
            c) informar à Coordenação-Geral de Material e Patrimônio do Ministério da
            Saúde e ao representante quanto ao teor desta decisão; e
            d) arquivar os autos, nos termos do art. 250, inciso I, c/c o art. 169, inciso V,
            do Regimento Interno deste Tribunal.
            Exemplo 5:
            Em exame embargos de declaração opostos por Manoel Santino Nascimento Júnior ao
            Acórdão 2.889/2024-TCU-1ª Câmara, por meio do qual este Tribunal negou provimento
            a recurso de reconsideração interposto por Dilermano Gomes Tavares contra o Acórdão
            169/2019-TCU-1ª Câmara, rel. Min.-Subst. Marcos Bemquerer Costa.
            Considerando que o Acórdão 169/2019-TCU-1ª Câmara julgou irregulares as
            contas do ora recorrente, o condenou em débito solidariamente a outros responsáveis e
            lhe aplicou multa;
            considerando que este Tribunal, por meio do Acórdão 3.587/2019-TCU-1ª
            Câmara, rejeitou os embargos opostos por Manoel Santino Nascimento Júnior contra o
            Acórdão 169/2019-TCU-1ª Câmara;
            considerando que, conforme despacho proferido pelo Ministro Bruno Dantas
            em 6/3/2020 (peça 204), a interposição de recurso de reconsideração por Manoel Santino
            Nascimento Júnior contra o Acórdão 169/2019-TCU-1ª Câmara se deu em inobservância
            ao prazo de quinze dias, tampouco trouxe aos autos documentos novos capazes de
            suplantar a intempestividade;
            considerando que referida decisão monocrática não foi objeto de recurso pelo
            ora embargante;
            considerando que Manoel Santino Nascimento Júnior, nesta oportunidade,
            opõe embargos de declaração contra decisão que julgou recurso de reconsideração não
            interposto por ele;
            considerando que, conforme jurisprudência deste Tribunal, não se conhece de
            embargos de declaração opostos por responsável solidário à decisão que julgou recurso
            que não foi por ele interposto, por preclusão lógica, ainda que os efeitos do recurso se
            estendam a todos os responsáveis no processo (Acórdãos 31/2019-TCU-Plenário, rel.
            Min. Raimundo Carreiro, 11.659/2023-TCU-1ª Câmara, rel. Min. Vital do Rêgo, e
            2.544/2023-TCU-2ª Câmara, rel. Min. Antônio Anastasia);
            considerando, por fim, que não ocorreu a prescrição para exercício das
            pretensões punitiva e ressarcitória do TCU nos autos, à luz da Resolução-TCU 344/2022,
            conforme demonstrado pelo relatório que fundamenta o Acórdão 2.889/2024-TCU-1ª
            Câmara (peça 457, p. 6-7),
            os ministros do Tribunal de Contas da União, reunidos em sessão da Primeira
            Câmara, ACORDAM, por unanimidade, com fundamento no art. 34 da Lei 8.443/1992 e
            na forma do art. 143, inciso V, alínea “f”, e § 3º, em não conhecer dos embargos de
            declaração opostos por Manoel Santino Nascimento Júnior em virtude da preclusão
            lógica, informando-o do teor desta deliberação.
            Exemplo 6:
            Considerando que, no mérito, restou configurada a inabilitação irregular de licitante, uma
            vez que se deixou de considerar documentos válidos emitidos em nome da matriz e da
            filial da empresa participante, em afronta à jurisprudência consolidada desta Corte
            (Acórdãos 3.056/2008, 1.277/2015 e 1.211/2021-TCU-Plenário) e às normas tributárias
            aplicáveis (Instrução Normativa RFB 2119/2022 e Portaria Conjunta RFB/PGFN
            1751/2014);
            Considerando, ainda, que não houve a devida diligência para sanar erros formais, em
            desacordo com o disposto no art. 47 do Decreto 10.024/2019 e com o entendimento
            firmado no Acórdão 1.211/2021-TCU-Plenário;
            Considerando, por fim, que não foram adequadamente registrados, em ata, os motivos da
            inabilitação do licitante, prejudicando o contraditório e a ampla defesa, em afronta à Lei
            10.520/2002, art. 8º; ao Decreto 10.024/2019, art. 8º; e à jurisprudência desta Corte (
            Exemplo 7:
            Trata-se de representação a respeito de possíveis irregularidades ocorridas no
            Pregão Eletrônico 90025/2024, sob a responsabilidade de Arsenal de Marinha do Rio de
            Janeiro, cujo objeto é a contratação de empresa para prestação de serviços especializados
            de calderaria, de isolamento térmico, e outros serviços específicos acessórios, nos
            submarinos e nos navios de superfície da Marinha do Brasil e em outras estruturas em
            reparo ou em manutenção;
            os ministros do Tribunal de Contas da União, reunidos em sessão da Primeira
            Câmara, ACORDAM, por unanimidade, com fundamento nos arts. 143, inciso V, alínea
            ‘a’, 235 e 237, inciso III, do RITCU, e 103, § 1º, da Resolução-TCU 259/2014, e de
            acordo com os pareceres emitidos nos autos, em:
            a) conhecer da representação e, no mérito, considerá-la improcedente;
            b) informar o teor desta decisão ao Arsenal de Marinha do Rio de Janeiro e à
            representante; e
            c) arquivar o processo.
            Exemplo 8:
            Trata-se de representação a respeito de possível irregularidade ocorrida na
            execução do convênio 8/2020 (Siconv 898645) celebrado entre a Superintendência do
            Desenvolvimento do Nordeste (Sudene) e o Município de São Gonçalo do Amarante/RN.
            Considerando que a representação preenche os requisitos de admissibilidade constantes
            nos arts. 235 e 237 do Regimento Interno do TCU e no art. 103, §1º, da Resolução TCU
            259/2014;
            considerando que, em exame sumário realizado pela então
            AudAgroAmbiental, restaram constatados baixo risco, baixa materialidade e baixa
            relevância nos fatos narrados pelo representante;
            considerando que a prestação de contas do convênio ainda está em análise na
            Superintendência do Desenvolvimento do Nordeste (Sudene), de modo que, caso sejam
            verificas irregularidades, medidas pertinentes poderão ser adotadas pelo órgão
            concedente,
            os Ministros do Tribunal de Contas da União, reunidos em sessão de 1ª
            Câmara, ACORDAM, por unanimidade, de acordo com os pareceres emitidos nos autos
            e com fundamento nos arts. 143, inciso III, 169, incisos III e V, 235 e 237, inciso III, do
            Regimento Interno do TCU, no art. 103, § 1º, da Resolução TCU 259/2014, em conhecer
            da representação e considerá-la prejudicada; encaminhar cópia da instrução da
            AudAgroAmbiental, à peça 6 e desta deliberação ao Tribunal de Contas do Estado do Rio
            Grande do Norte (TCE-RN) e a Superintendência do Desenvolvimento do Nordeste
            (Sudene); e arquivar o processo.
            Exemplo 9:
            Trata-se de representação a respeito de possíveis irregularidades ocorridas
            nos contratos firmados entre a Autarquia de Urbanização de Recife (URB) e os
            Consórcios TPF/MAIA MELO/ENGECONSULT, COLMEIA/NORCONSULT/JBR,
            GEOSISTEMAS/FUTURE MOTION/MODERA ENGENHARIA, que tiveram por
            objeto a contratação de empresas para elaboração de projeto executivo de engenharia para
            áreas de encostas e urbanização, áreas de riscos visando a redução de deslizamento
            Considerando que a representação não preenche os requisitos de
            admissibilidade constantes nos arts. 235 e 237 do Regimento Interno do TCU, pois não
            contém nome legível, qualificação e endereço do representante, bem como não se
            encontrar acompanhada do indício concernente à irregularidade ou ilegalidade
            denunciada;
            Considerando que as informações apresentadas quanto à execução dos
            serviços se mostram genéricas desprovidas de identificação suficiente quanto às supostas
            irregularidades ou ilegalidades;
            os Ministros do Tribunal de Contas da União, reunidos em sessão da Primeira
            Câmara, ACORDAM, por unanimidade, com fundamento nos arts. 103, §1º, da
            Resolução - TCU 259/2014; 235 e 237 do Regimento Interno do TCU, de acordo com os
            pareceres emitidos nos autos, em não conhecer a representação, por não preencher os
            requisitos de admissibilidade pertinentes, e arquivar o processo.
            Exemplo 10:
            Trata-se de representação, com pedido de medida cautelar, acerca de
            possíveis irregularidades ocorridas no Pregão Eletrônico 90053/2024, sob a
            responsabilidade do Instituto Federal de Educação, Ciência e Tecnologia Goiano (IF-
            GO), cujo objeto consiste na contratação de solução de tecnologia da informação e
            comunicação de estações de trabalho (desktops), equipamentos móveis (notebooks) e
            monitores.
            Considerando que a representação atende aos requisitos de admissibilidade
            constantes no art. 170, § 4º, da Lei 14.133/2021, c/c os arts. 235 e 237, inciso VII, do
            Regimento Interno deste Tribunal, e no art. 103, § 1º, da Resolução-TCU 259/2014;
            Considerando que, no mérito, foram constatadas exigências editalícias
            potencialmente restritivas à competição, em afronta ao art. 37, inciso XXI, da
            Constituição Federal e aos arts. 5º e 9º, inciso I, alínea “a”, da Lei 14.133/2021, bem como
            à jurisprudência consolidada desta Corte (a exemplo dos Acórdãos 910/2024, 2677/2024,
            898/2021, 2407/2020, 2796/2018, 1881/2015, 2829/2015, 1987/2014, 2383/2014,
            508/2013, 2992/2013, 669/2008, 2407/2006, todos eles do Plenário do TCU);
            Considerando que a adoção de medida cautelar, nos termos do art. 276 do
            Regimento Interno/TCU, exige a presença concomitante da plausibilidade jurídica das
            alegações e do perigo da demora, ausente o perigo da demora reverso;
            Considerando que, embora haja a plausibilidade jurídica das alegações (ou
            seja, indícios de possíveis irregularidades e afronta à legislação), a avaliação concreta
            demonstrou não haver dano iminente ou irreparável que justifique a suspensão imediata
            do certame, de modo que a medida cautelar não se mostra necessária ou proporcional;
            Considerando que as irregularidades não comprometeram a competitividade
            prática do certame, cujo deságio médio registrado chegou a 10% em relação ao valor
            estimado, não havendo, até o momento, evidência de sobrepreço;
            Os Ministros do Tribunal de Contas da União, reunidos em sessão da Primeira
            Câmara, na forma do art. 143, inciso V, alínea “a”, do Regimento Interno, e de acordo
            com os pareceres emitidos nos autos, ACORDAM, por unanimidade, em:
            a) conhecer da representação e, no mérito, considerá-la procedente;
            b) indeferir o pedido de adoção de medida cautelar formulado pela
            representante;
            c) dar ciência ao Instituto Federal de Educação, Ciência e Tecnologia Goiano
            (IF-GO), com fundamento no art. 9º, inciso I, da Resolução-TCU 315/2020, sobre a
            irregularidade identificada no Pregão Eletrônico pelo Sistema de Registro de Preços (PE SRP) 90053/2024, concernente
            à imposição, desprovida de suficiente justificativa
            técnica, de exigências de certificações potencialmente restritivas (itens 1 - Desktop Básico
            e 2 - Desktop Avançado previstos nos seguintes itens do edital/termo de referência:
            1.3.4/2.3.4, 1.13.16/2.13.16, 1.16.2/ 2.16.2, 1.16.3/2.16.3; e item 3 - Notebook do objeto
            licitado, previsto nos itens 3.3.6, 3.15.1, 3.17.2 e 3.17.3) sem a devida previsão de
            comprovação técnica por meio de certificações equivalentes, em afronta ao art. 37, inciso
            XXI, da Constituição Federal, aos arts. 5º, 9º, inciso I, alínea “a”, da Lei 14.133/2021 e à
            jurisprudência deste Tribunal;
            d) informar o Instituto Federal de Educação, Ciência e Tecnologia Goiano
            (IF-GO) e a representante quanto ao teor desta decisão;
            e) arquivar o presente processo, nos termos do art. 250, inciso I, c/c o art.
            169, inciso V, do Regimento Interno do TCU.
            Exemplo 11:
            Trata-se de monitoramento destinado a verificar o cumprimento das
            determinações constantes dos subitens 9.7.1 e 9.7.2 do Acórdão 1.762/2021-TCU Plenário, rel. Ministro Bruno Dantas,
            exarado no âmbito do TC 004.096/2017-7, referente
            à fiscalização realizada na obra de prolongamento do quebra-mar norte do Porto
            Organizado de Salvador/BA, sob a responsabilidade da Companhia das Docas do Estado
            da Bahia (Codeba).
            Considerando que a Codeba apresentou documentos comprobatórios das
            despesas realizadas e efetuou a devolução à União do saldo não aplicado na obra, no valor
            de R$ 4.309.341,74, atualizado pela taxa Selic, consoante guia de recolhimento no total
            de R$ 12.147.465,74;
            Considerando que, no tocante à determinação para definição de preços
            unitários (subitem 9.7.2 do Acórdão 1.762/2021-TCU-Plenário), a Codeba revisou os
            custos dos itens ainda sujeitos a eventual pagamento decorrente de acerto de contas em
            ação judicial, analisando-se a redução dos coeficientes superestimados e adaptando a
            metodologia à execução efetivamente realizada;
            Considerando que a redefinição de preços unitários incluiu a revisão do custo
            do item “Pedra de núcleo (tout-venant)”, com a adoção de composições mais aderentes
            às atividades efetivamente executadas (carga, transporte e descarga), em consonância
            com os valores de referência do Sicro;
            Considerando que, também no que concerne à “Desmobilização de pessoal,
            equipamentos e ferramentas”, a Codeba adequou o valor do serviço à proporção de
            recursos mobilizados pelo consórcio durante a obra;
            Considerando que, desse modo, a companhia atendeu integralmente as
            exigências do subitem 9.7.2 do Acórdão 1.762/2021-TCU-Plenário, pela adoção de custos
            unitários compatíveis com as atividades prestadas;
            Considerando as razões expostas na instrução de mérito elaborada pela
            unidade técnica (peças 67-68) e acolhidas pelo relator;
            Os ministros do Tribunal de Contas da União, reunidos em sessão do Plenário,
            na forma dos arts. 143, inciso V, alínea “a”, 169 e 243 do Regimento Interno,
            ACORDAM, por unanimidade, em considerar cumpridas as determinações constantes
            dos subitens 9.7.1 e 9.7.2 do Acórdão 1.762/2021-TCU-Plenário, informar a Companhia
            das Docas do Estado da Bahia sobre o teor desta deliberação e arquivar os presentes autos.
            Exemplo 12:
            Trata-se de representação, nos termos do art. 237, inciso VI, do Regimento Interno do
            TCU, formulada pela Unidade de Auditoria Especializada em Educação, Cultura, Esporte
            e Direitos Humanos (AudEducação) acerca do descumprimento, por parte de diversos
            órgãos e entidades da Administração Pública Federal, das regras de transparência ativa
            dos processos administrativos eletrônicos, em possível afronta à Lei 12.527/2011 (Lei de
            Acesso à Informação - LAI).
            Considerando que a representação atende aos requisitos de admissibilidade
            previstos nos arts. 235 e 237, inciso VI, do Regimento Interno do TCU, bem como no art.
            103, § 1º, da Resolução-TCU 259/2014, devendo, portanto, ser conhecida, nos termos do
            despacho de peça 11.
            Considerando que este Tribunal, por meio dos Acórdãos 484/2021, rel. Min.
            Walton Alencar Rodrigues, e 391/2023, rel. Min.-Subst. Weder de Oliveira, ambos do
            Plenário, firmou entendimento sobre a obrigatoriedade de implementação de processo
            administrativo eletrônico e da disponibilização de consulta pública do inteiro teor dos
            autos, independentemente de cadastro, autorização ou utilização de login e senha,
            ressalvada a hipótese de informações classificadas em grau de sigilo nos termos da LAI
            e do Decreto 7.724/2012;
            Considerando a importância de fortalecer a transparência ativa como regra,
            promovendo o acesso tempestivo e facilitado pelo cidadão aos atos e documentos
            produzidos na esfera administrativa dos órgãos e entidades públicas;
            Considerando as informações trazidas pelos ministérios e entidades em suas
            manifestações, consoante descrito em instrução de mérito da unidade técnica (peças 74-
            76), das quais se constata que alguns órgãos já atendem plenamente os comandos de
            transparência ativa nos processos eletrônicos, enquanto outros demandam providências
            adicionais para a disponibilização do módulo de pesquisa pública dos documentos e
            processos eletrônicos administrativos;
            Considerando a proposta formulada pela AudEducação no sentido de
            determinar aos órgãos e entidades em desconformidade com o entendimento já firmado
            por este Tribunal que elaborem planos de ação para atender às exigências de transparência
            ativa nos processos administrativos;
            Considerando que, nos termos do art. 7º, § 3º, inciso I, da Resolução-TCU
            315/2020, a proposta de determinação para elaboração de planos de ação, de caráter
            excepcional, justifica-se pela complexidade das providências a serem adotadas pelos
            jurisdicionados, que necessitam de ajustes em sistemas tecnológicos, melhorias
            normativas, revisão de processos de trabalho e ações de capacitação de servidores;
            Considerando que, nos termos do art. 17, § 1º, da Resolução-TCU 315/2020,
            são obrigatoriamente monitoradas todas as determinações expedidas por este Tribunal;
            Os Ministros do Tribunal de Contas da União, reunidos em sessão do
            Plenário, na forma do art. 143, inciso V, alínea “a”, do Regimento Interno, ACORDAM,
            por unanimidade, em:
            a) conhecer da presente representação e, no mérito, considerá-la procedente;
            b) determinar, com fundamento nos arts. 4º, inciso I, e 7º, § 3º, incisos I e III,
            da Resolução-TCU 315/2020 e nos Acórdãos 484/2021 e 391/2023, ambos
            proferidos pelo Plenário do TCU, ao Ministério da Cultura, ao Instituto
            Brasileiro de Museus, à Fundação Biblioteca Nacional, à Fundação Casa
            de Rui Barbosa, à Fundação Cultural Palmares, ao Ministério do Esporte,
            ao Ministério das Mulheres e ao Ministério da Igualdade Racial que, no
            prazo de 90 (noventa) dias, elaborem plano de ação, indicando, de forma
            sintética, as ações, seus responsáveis e os prazos para o efetivo
            cumprimento das seguintes medidas, observadas, se necessário, as
            articulações com o Ministério da Gestão e da Inovação em Serviços
            Públicos (MGI):
            b.1) possibilitar a consulta pública do inteiro teor dos documentos
            dos processos eletrônicos administrativos, independentemente de
            cadastro, autorização ou utilização de login e senha pelo usuário,
            observada a classificação de informações sob restrição de acesso
            nos termos da Lei 12.527/2011 e do Decreto 7.724/2012;
            b.2) como regra, classificar os documentos e processos
            administrativos como públicos, excepcionando-se a classificação
            em outros graus de sigilo nos termos da Lei 12.527/2011 e do
            Decreto 7.724/2012;
            b.3) disponibilizar no seu portal da internet, em destaque,
            funcionalidade de pesquisa pública da ferramenta de processo
            eletrônico;
            b.4) estabelecer ou atualizar normativos internos que disponham
            sobre o uso do meio eletrônico para a gestão de documentos e
            processos, com os adequados requisitos arquivísticos, de
            segurança, de protocolo e de transparência;
            c) informar o Ministério da Gestão e da Inovação em Serviços Públicos
            (MGI) quanto ao teor da presente deliberação; e
            d) arquivar os presentes autos, nos termos do art. 169, inciso V, do
            Regimento Interno do TCU.
            Norma interna:
            Texto do Regimento Interno do TCU que pode ser útil para a elaboração do Acordão de
            relação:
            “Art. 143. A critério do relator poderão ser submetidos, mediante Relação, ao Plenário e
            às câmaras, observadas as respectivas competências, os processos:
            I - de prestação ou tomada de contas, inclusive especial, cuja proposta de deliberação:
            a) acolher os pareceres convergentes do titular da unidade técnica e do representante do
            Ministério Público, desde que se tenham
            pronunciado pela regularidade, pela regularidade com ressalva, pela quitação ao
            responsável ou pelo trancamento;
            b) acolher um dos pareceres que, mesmo divergentes, não concluam pela irregularidade;
            c) acolher pareceres convergentes dos quais conste proposta de rejeição das alegações
            de defesa ou de irregularidade, desde que o valor de ressarcimento, acrescido dos
            encargos legais, seja igual ou inferior ao valor fixado pelo Tribunal, a partir do qual a
            tomada de contas especial deverá ser imediatamente encaminhada para julgamento,
            observado o disposto no § 3º;
            d) for pela regularidade ou regularidade com ressalva nos processos em que se levantar o
            estado de diferimento, nos termos do parágrafo único do art. 195;
            II - de admissão e concessão de aposentadoria, reforma ou pensão cuja proposta de
            deliberação acolher os pareceres convergentes do titular da unidade técnica e do
            representante do Ministério Público, desde que se tenham pronunciado pela legalidade,
            ou, ainda que tenham sido pela ilegalidade, tratem exclusivamente de questão jurídica de
            solução já compendiada na Súmula da Jurisprudência;
            III - referentes a auditorias e inspeções, exceto as mencionadas no § 4º, e outras matérias
            relativas a fiscalização de atos sujeitos a registro e de atos e contratos em que o relator
            esteja de acordo com as conclusões do servidor responsável pela análise do processo,
            ou, quando houver, da equipe de fiscalização, e com os pareceres das chefias da unidade
            técnica e do Ministério Público, se existente, desde que estes não concluam pela
            ocorrência de ilegalidade ou irregularidade;
            IV - em que se apreciem recursos cuja proposta de deliberação acolher pareceres
            convergentes da unidade técnica e do Ministério Público, quando existente, que
            concluírem pelo:
            a) conhecimento e provimento total, quando a decisão recorrida tiver sido adotada em
            processos incluídos em Relação;
            b) não conhecimento, observado o disposto no § 3º;
            V - em que o relator acolha pareceres convergentes ou, na inexistência destes, formule
            proposta de deliberação acerca das seguintes matérias:
            a) apensamento ou arquivamento de processos;
            b) pedido de recolhimento parcelado de dívida que, se denegatório, observará o disposto
            no § 3º;
            c) adoção de medida saneadora;
            d) correção de erro material;
            e) pedido de prorrogação de prazo fixado pelo Tribunal que, se denegatório, observará o
            disposto no § 3º;
            f) não conhecimento de embargos de declaração, observado o disposto no § 3º;
            g) conversão de processo em tomada de contas especial.
            § 1º. Qualquer ministro, ministro-substituto convocado ou o representante do Ministério
            Público poderá requerer destaque de processo constante de Relação, para deliberação
            em separado.
            § 2º. Os processos julgados ou apreciados consoante o rito previsto neste artigo
            receberão, no gabinete do relator, a devida formalização do acórdão proferido, nos termos
            estabelecidos em ato normativo.
            § 3º. O acórdão proferido em processos constantes de Relação, em que haja deliberação
            pela rejeição das alegações de defesa, pela irregularidade de contas, pelo não
            conhecimento de recurso ou pela denegação de pedido de recolhimento parcelado de
            dívida ou de prorrogação de prazo, ou, ainda, pela ilegalidade do ato de admissão ou
            concessão previsto na parte final do inciso II deste artigo, conterá os considerandos nos
            quais estarão descritos todos os elementos e fatos indispensáveis ao juízo de mérito.
            § 4º. Não poderão constar de Relação os processos que tratem de:
            I - proposta de aplicação de multa;
            II - proposta de fixação de entendimento prevista no art. 16, inciso
            V, de determinação de caráter normativo, de suspensão de pagamentos de parcelas de
            vencimentos, proventos e benefícios e de estudos sobre procedimentos técnicos;
            III - solicitação de qualquer natureza oriunda do Congresso Nacional, de suas casas ou
            comissões;
            IV - auditoria, inspeção ou acompanhamento realizado por solicitação do Congresso
            Nacional;
            V - auditoria, inspeção ou acompanhamento de obra pública determinado pela lei de
            diretrizes orçamentárias ou pela lei orçamentária anual da União;
            VI - obra pública incluída em plano de fiscalização;
            VII - auditoria operacional;
            VIII - auditoria ou inspeção classificada no Grupo II, na forma do §
            5º do art. 141.
            § 5º. - revogado. § 6º. A inclusão em Relação de processo de que trata a alínea d do inciso
            I do caput dar-se-á até o dia 1º de dezembro do exercício seguinte ao da apresentação
            das contas.
    """
    elif tipo_exemplo == VotoTipoExemploEnum.EMBARGO_DECLARACAO:
        return """
            TRIBUNAL DE CONTAS DA UNIÃO

            GRUPO II - CLASSE II - Segunda Câmara
            Natureza: Embargos de Declaração (Tomada de Contas Especial)
            Embargantes: Emília Nazaré Menezes Ribeiro Pimentel
            (507.993.472-72) e Sílvia Maria Neri Piedade (558.627.212-15).
            Representação legal: Sérgio da Silva Mendes (OAB/DF 79.339)
            (peça 135), representando Emília Nazaré Menezes Ribeiro Pimentel
            e Sílvia Maria Neri Piedade.
            SUMÁRIO: TOMADA DE CONTAS ESPECIAL.
            SUPERFATURAMENTO. ORÇAMENTO DO CERTAME COM
            PREÇOS ACIMA DA PESQUISA DE PREÇO REALIZADA.
            CONTAS IRREGULARES DOS ENVOLVIDOS, COM
            CONDENAÇÃO EM DÉBITO E APLICAÇÃO DA PENA DE
            MULTA. AFASTAMENTO DA RESPONSABILIDADE DE
            MEMBRO DA CPL QUE NÃO PARTICIPOU DA
            ELABORAÇÃO DO ORÇAMENTO. EMBARGOS DE
            DECLARAÇÃO. ALEGAÇÃO DE OMISSÃO, CONTRADIÇÃO
            E OBSCURIDADE RELATIVAS À IMPOSSIBILIDADE DE
            QUANTIFICAÇÃO DO SOBREPREÇO DEVIDO À
            DIFERENÇA ENTRE O OBJETO ORÇADO E O ADQUIRIDO; E
            RELATIVAS A ERRO MEDIANTE FRAUDE DE TERCEIROS.
            AUSÊNCIA DE CONTRADIÇÃO, OBSCURIDADE OU
            OMISSÃO. CONHECIMENTO E REJEIÇÃO.
            RELATÓRIO
            Trata-se de embargos de declaração opostos por Emília Nazaré Menezes Ribeiro Pimentel e
            Sílvia Maria Neri Piedade (peça 135) em face do Acórdão 8.151/2024-TCU-2ª Câmara (peça 125), por
            meio do qual o Tribunal julgou irregulares suas contas, condenando-as solidariamente ao pagamento de
            débito e aplicando-lhes multa
            2. Ciente do teor do acórdão embargado por meio de comparecimento aos autos em 26/12/2024
            (peças 199-201), opuseram os presentes embargos em 14/1/2025 (peça 204), que deve ser considerado
            tempestivo em razão da suspensão de prazos processuais entre 17/12/2024 e 16/1/2025 por força da
            Portaria-TCU 162/2024.
            3. Nesta oportunidade, as embargantes alegam, em primeiro lugar, omissão, contradição e
            obscuridade relativamente à impossibilidade de quantificação do sobrepreço, argumentando que a
            divergência entre o objeto orçado (“cadeiras para público” de espaldar baixo) e o objeto efetivamente
            adquirido (“cadeiras (poltronas) de aproximação com espaldar alto”) impede a aferição exata do débito,
            ponto que alegam não ter sido devidamente enfrentado no Relatório e Voto.
            4. Em segundo lugar, suscitam omissão, contradição e obscuridade relativas ao erro mediante
            fraude de terceiros, sustentando que foram induzidas a erro por Reni de Paula Fernandes, igualmente
            responsável nos autos e presidente da comissão de licitação do Conselho Federal de Enfermagem, que
            teria atestado a conformidade dos preços com o mercado. Afirmam que a decisão as responsabilizou
            contraditoriamente, desconsiderando o pedido de apoio técnico ao Cofen e a possibilidade de suas
            vontades terem sido fraudadas, invocando o art. 39 do Decreto 93.872/1986 e o Acórdão 6.787/2012-
            TCU-Primeira Câmara.
            5. Diante das questões aduzidas, finalizam o expediente com o seguinte pedido:

            “Pelo exposto, requer o conhecimento dos presentes embargos de declaração, presentes os
            requisitos extrínsecos e intrínsecos de admissibilidade, para, reconhecendo as omissões,
            obscuridades e contradições apontadas, supri-las, de forma a provê-los com efeitos
            infringentes, julgando regulares com ressalvas as contas das embargantes EMÍLIA
            NAZARÉ MENEZES RIBEIRO PIMENTEL e SÍLVIA MARIA NERI PIEDADE.”
            É o relatório.
            \n\n
            VOTO\n
            Trata-se de embargos de declaração opostos por <<<NOME>>> contra o Acórdão
            XXX/20XX-TCU-Primeira Câmara/Plenário, por meio do qual o Tribunal XXX (EXEMPLO: julgou
            improcedente representação acerca de XXX; julgou irregulares suas contas no tocante a XXX; etc) e, no
            que interessa ao/à embargante, <<<caracterizar a situação específica do embargante>>> (EXEMPLO:
            imputou-lhe débito de R$ XXX; aplicou-lhe multa de R$ XXX; etc).
            2. Nesta oportunidade, o/a embargante alega que a deliberação recorrida estaria eivada de XXX
            (EXEMPLO: contradição no que diz respeito a XXX; obscuridade em relação a XXX; omissão sobre
            XXX).
            3. Satisfeitos os requisitos atinentes à espécie, os presentes embargos devem ser conhecidos,
            com fundamento nos arts. 32, inciso II, e 34 da Lei 8.443/1992. [LEMBRAR DAS PORTARIAS-TCU
            61 E 71/2020 - SUSPENSÃO DOS PRAZOS PROCESSUAIS DE 19/3/2020 A 20/5/2020 EM RAZÃO
            DA PANDEMIA]
            4. Inicialmente, acerca da natureza dos embargos declaratórios, julgo relevante transcrever o
            seguinte excerto do Acórdão 1.218/2015-TCU-Plenário:
            “Antes de tratar especificamente dos argumentos trazidos pelos embargantes, lembro que essa
            espécie recursal, cujo objetivo é sanar eventuais omissões, obscuridades ou contradições, não deve
            ser manejada para rediscussão de mérito, o que representa, na prática, a possibilidade de repetição
            de um mesmo recurso, ferindo os princípios da singularidade, da isonomia e da celeridade processual.
            Os embargos declaratórios devem ter como fundamentação a obscuridade (falta de clareza na redação
            do julgado), contradição (existência de proposições inconciliáveis entre si) e omissão (falta de
            pronunciamento judicial sobre matéria que deveria ter sido apreciada pelo juiz).”
            ---OU---
            5. Inicialmente, acerca da natureza dos embargos declaratórios, julgo relevante transcrever o
            seguinte excerto do elucidativo Acórdão 3.339/2013-TCU-Primeira Câmara:
            “A omissão para o acolhimento dos declaratórios é a que diz respeito à questão que deveria ter sido
            apreciada pelo colegiado mas não o foi. Não constitui omissão ou contradição a adoção de
            entendimento diverso do preferido pela parte, segundo seus próprios critérios de justiça e de acordo
            com sua particular interpretação das leis e da jurisprudência. Não há falar em omissão quando o
            acórdão analisa todas as questões submetidas a exame e as decide com base em teses jurídicas,
            jurisprudência, interpretação de leis e análise dos fatos que são diversos dos que os jurisdicionados
            entendem como mais adequados.
            (...) a contradição deve estar contida nos termos do decisum atacado, este compreendido no âmbito
            desta Corte como o conjunto: Relatório, Voto e Acórdão. Não cabe alegação de contradição entre o
            acórdão embargado e ‘doutrina’, ‘jurisprudência’ ou mesmo ‘comando legal’. A alegação é
            pertinente em recurso de reconsideração ou pedido de reexame, no qual o comando atacado é
            contrastado com a jurisprudência, a doutrina e o ordenamento jurídico. Entretanto, é descabida em
            embargos de declaração, cuja única finalidade é esclarecer ou integrar a decisão embargada,
            excepcionalmente modificando-a.”
            6. (OBS.: apresenta-se duas sugestões de jurisprudência sobre a natureza dos embargos, o
            primeiro mais simples, mais recente, do Plenário e mencionando os três vícios previstos na lei, o outro
            mais detalhado, um pouco mais antigo, da 1ª Câmara e que não menciona obscuridade; atentar para
            escolher o mais adequado conforme cada caso; eventualmente, os dois podem ser mantidos, o segundo
            reforçando o primeiro: “Em reforço, pertinente destacar a natureza das contradições e omissões
            embargáveis, consoante elucidativa explanação contida no Acórdão 3.339/2013-TCU-1ª Câmara”)
            7. Dito isso, observo que XXX <<<ANÁLISE DE TODAS AS QUESTÕES>>>.
            8. <<<Exemplos de parágrafos-padrões aplicáveis:>>>

            9. No tocante a TAL ARGUMENTO, não vislumbro as contradições ventiladas. Não há
            incoerência entre afirmações contidas na motivação ou entre proposições da parte decisória, nem entre
            alguma asserção proferida nas razões de decidir e o dispositivo.
            10. Quanto a TAL ARGUMENTO, embora os embargantes tenham aludido a uma suposta
            obscuridade atinente à deliberação embargada, não há dificuldade no entendimento do texto da
            deliberação que torne incompreensível o comando imposto ou a manifestação de vontade do Tribunal.
            11. Em verdade, as presentes razões recursais já foram analisadas na deliberação recorrida e
            todas as questões foram decididas, não caracterizando omissão o fato de não terem sido adotadas as teses
            e interpretações preferidas pelo embargante.
            12. (OBS.: se for alegado “erro de fato”, é provável que o Acórdão 1.625/2016-TCU-Primeira
            Câmara seja aplicável; se for alegada “omissão acerca da tese firmada pelo STF no âmbito da
            repercussão geral”, é provável que o Acórdão 1.593/2017-TCU-Primeira Câmara seja aplicável).
            13. Na realidade, ficou claro que a maioria das ilações lançadas consistem em tentativa de
            rediscutir o mérito da matéria decidida por este Colegiado. Contudo, tal finalidade é incabível na espécie
            recursal eleita, a qual é via estreita destinada tão somente a integrar ou esclarecer a decisão impugnada.
            Se os embargantes querem demonstrar seu inconformismo com o resultado do julgamento e reinstalar a
            discussão jurídica já apreciada pelo Tribunal, deverão fazê-lo pelas vias recursais adequadas, pois
            extrapola os limites dos embargos de declaração o rejulgamento da causa.
            14. Inexistindo as alegadas contradições, obscuridades, omissões, e não havendo sido
            identificados outros vícios a serem sanados na deliberação atacada, devem ser rejeitados os presentes
            embargos.
            15. Ante o exposto, voto por que o Tribunal adote o Acórdão que ora submeto à deliberação
            deste Colegiado.
            TCU, Sala das Sessões, em tagDataSessao.
            Ministro BRUNO DANTAS
            Relator
            \n\n

            ACÓRDÃO Nº tagNumAcordao - TCU - tagColegiado\n
            2. Grupo II - Classe de Assunto: I - Embargos de Declaração (<<<NAT_ORIGINAL>>>).
            3. Embargante: <<<NOME>>> (999.999.999-99) (OBS1: não escrever “CPF” ou “CNPJ”, só o número;
            OBS2: apenas embargante, e não todos os responsáveis de fases anteriores).
            6. Representante do Ministério Público: não atuou.
            8. Representação legal:
            8.1. <<<NOME>>> (OAB/UF 999) e outros, representando <<<NOME>>>. (OBS: só o advogado do
            embargante)
            9. Acórdão:
            VISTOS, relatados e discutidos estes embargos de declaração opostos por <<<NOME>>>
            contra o Acórdão XXX/20XX-TCU-Colegiado, por meio do qual o Tribunal XXX (EXEMPLO: julgou
            improcedente representação acerca de XXX; julgou irregulares suas contas no tocante a XXX; etc) e, no
            que interessa ao/à embargante, <<<caracterizar a situação específica do embargante>>> (EXEMPLO:
            cominou-lhe débito de R$ XXX; imputou-lhe multa de R$ XXX; etc),
            ACORDAM os Ministros do Tribunal de Contas da União, reunidos em Sessão da Primeira
            Câmara/do Plenário, diante das razões expostas pelo Relator, em:
            9.1. com fundamento nos arts. 32, inciso II, e 34 da Lei 8.443/1992, conhecer e rejeitar os
            presentes embargos de declaração.
            9.2. dar ciência deste acórdão ao/à embargante.
    """
