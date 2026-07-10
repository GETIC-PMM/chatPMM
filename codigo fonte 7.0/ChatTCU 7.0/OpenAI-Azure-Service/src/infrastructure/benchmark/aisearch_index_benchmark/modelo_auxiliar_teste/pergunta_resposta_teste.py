from dataclasses import dataclass
from typing import List


@dataclass
class PerguntaRespostaTeste:
    """Classe auxiliar que representa uma pergunta e sua resposta correta para testes de LLMs.
    Com metodos contendo stubs de perguntas e respostas previamete submetidas a modelos LLM para
    facilitar a criação de testes automatizados.
    """

    pergunta: str
    resposta_correta: str
    referencia: str = ""
    resposta_base_indice_aisearch: str = ""

    @staticmethod
    def get_stub_vinte_perguntas_respostas_conecta() -> List["PerguntaRespostaTeste"]:
        """
        Essas vinte perguntas e respostas foram geradas por modelo de LLM com o seguinte prompt:

        'Crie 20 perguntas, baseadas no arquivo de contexto, objetivando fazer uma teste por meio de LLMs,
        visando medir a acurácia de cada um, tenha em mente que no caso que irei submeter suas perguntas e
        devidas respostas, a um sistema que consulta esse arquivo que estará em seções do AI search com seu
        conteúdo vetorizado no ADA 003. Sendo assim me dê as perguntas e respostas de maneira que eu possa
        depois fazer um contraste total, dessas perguntas e resposta com a indexação que farei no IA Search.'

        Sendo ofertado como contexto o arquivo 'Guia de Credenciamento e Acesso à Plataforma Conecta-TCU'.
        """
        return [
            PerguntaRespostaTeste(
                pergunta="Qual é a definição da Plataforma de Serviços Digitais Conecta-TCU segundo o guia?",
                resposta_correta="""É um instrumento de governança, gestão e interação que centraliza, consolida e estrutura \
                    informações e serviços integrados sob perspectivas e contextos de uso das instituições usuárias.""",
                referencia="Apresentação",
            ),
            PerguntaRespostaTeste(
                pergunta="Quais níveis de autenticação da conta gov.br são exigidos para acessar o Conecta-TCU?",
                resposta_correta="É necessário possuir identidade de Nível Verificado - Prata ou Nível Comprovado - Ouro.",
                referencia="Capítulo 2 - Requisitos para acesso e uso dos serviços.",
            ),
            PerguntaRespostaTeste(
                pergunta="Qual documento é de preenchimento obrigatório para que órgãos e entidades façam a adesão à plataforma?",
                resposta_correta="O documento 'termo de adesão à plataforma'.",
                referencia="1.1 - Órgãos e entidades.",
            ),
            PerguntaRespostaTeste(
                pergunta="Para qual endereço de e-mail deve ser enviado o termo de adesão após o preenchimento?",
                resposta_correta="Deve ser enviado para o e-mail: conectatcu@tcu.gov.br.",
                referencia="1.1 - Órgãos e entidades.",
            ),
            PerguntaRespostaTeste(
                pergunta="Qual é a responsabilidade de quem recebe o perfil de gestor no órgão ou entidade?",
                resposta_correta="Terá o papel de conceder e revogar os perfis de acesso no âmbito do próprio órgão ou entidade.",
                referencia="1.1 - Órgãos e entidades.",
            ),
            PerguntaRespostaTeste(
                pergunta="Qual a recomendação de quantidade mínima de servidores para o perfil de gestor em cada órgão?",
                resposta_correta="Recomenda-se a indicação de pelo menos dois servidores para receber esse perfil.",
                referencia="1.1 - Órgãos e entidades.",
            ),
            PerguntaRespostaTeste(
                pergunta="""Que tipo de endereço de e-mail o órgão deve indicar para o recebimento de alertas de comunicações \
                    expedidas pelo TCU?""",
                resposta_correta="""Deve ser indicado um endereço eletrônico institucional (como da auditoria interna ou\
                    presidência).""",
                referencia="1.1 - Órgãos e entidades.",
            ),
            PerguntaRespostaTeste(
                pergunta="Qual a norma mencionada que dispõe sobre as comunicações processuais no âmbito da plataforma?",
                resposta_correta="Resolução TCU nº 360/2023.",
                referencia="1.1 - Órgãos e entidades.",
            ),
            PerguntaRespostaTeste(
                pergunta="Onde o usuário deve clicar no Portal TCU para dar início ao seu processo de cadastro?",
                resposta_correta="Deve clicar em 'Entrar' (no canto superior direito) e, em seguida, na opção 'CADASTRE-SE'.",
                referencia="2.1-Cadastro no Portal TCU e credenciamento.",
            ),
            PerguntaRespostaTeste(
                pergunta="""Qual opção específica deve ser marcada por quem deseja usar o Conecta-TCU ou o protocolo eletrônico \
                    no momento do cadastro?""",
                resposta_correta="A opção 'Desejo utilizar os serviços da Plataforma Conecta-TCU ou do protocolo eletrônico'.",
                referencia="2.1-Cadastro no Portal TCU e credenciamento.",
            ),
            PerguntaRespostaTeste(
                pergunta="Para onde o usuário é direcionado ao selecionar o credenciamento como 'servidor público'?",
                resposta_correta="""É direcionado para a página do Cadastro Único do Governo Federal (gov.br) para autenticação \
                    de dados.""",
                referencia="2.1-Cadastro no Portal TCU e credenciamento.",
            ),
            PerguntaRespostaTeste(
                pergunta="No caso de advogados, qual e-mail deve ser informado no cadastro para viabilizar o credenciamento automático?",
                resposta_correta="O mesmo e-mail cadastrado no Cadastro Nacional da OAB.",
                referencia="2.1-Cadastro no Portal TCU e credenciamento.",
            ),
            PerguntaRespostaTeste(
                pergunta="""Quais profissionais devem informar o mesmo e-mail da base de dados SIAPE para validação automática \
                    do credenciamento?""",
                resposta_correta="""Delegado da Polícia Federal, integrante da carreira jurídica da AGU e procurador da \
                    República do Ministério Público Federal.""",
                referencia="2.1-Cadastro no Portal TCU e credenciamento.",
            ),
            PerguntaRespostaTeste(
                pergunta="""Qual endereço de e-mail o usuário deve autorizar em seus bloqueadores de spam para receber a \
                    confirmação de cadastro?""",
                resposta_correta="O endereço naoresponda@tcu.gov.br.",
                referencia="2.1-Cadastro no Portal TCU e credenciamento.",
            ),
            PerguntaRespostaTeste(
                pergunta="Qual o caminho para um usuário já cadastrado atualizar seus dados ou qualificação profissional?",
                resposta_correta="""Deve efetuar o login, clicar na seta no canto superior direito (sobre seu nome) e acessar a \
                    opção 'Alterar Cadastro'.""",
                referencia="2.1.2 – Atualização de cadastro.",
            ),
            PerguntaRespostaTeste(
                pergunta="Qual é o formato exemplificado de 'usuário' para quem utiliza o login manual no portal?",
                resposta_correta="A letra 'X' seguida do número do CPF (exemplo: X43556093200).",
                referencia="2.1.2 – Atualização de cadastro.",
            ),
            PerguntaRespostaTeste(
                pergunta="""Se um usuário já possui cadastro em outros sistemas do Portal TCU, ele precisa de um novo \
                    cadastramento para o Conecta-TCU?""",
                resposta_correta="""Não há necessidade de novo cadastramento, devendo utilizar o mesmo login e manter os dados \
                    atualizados.""",
                referencia="2.3 – Usuários já cadastrados no Portal TCU.",
            ),
            PerguntaRespostaTeste(
                pergunta="""A quem o servidor de um órgão deve solicitar o perfil necessário para desenvolver suas atividades na \
                    plataforma?""",
                resposta_correta="Deve solicitar ao gestor do Conecta-TCU no seu próprio órgão ou entidade.",
                referencia="2.2 – Usuários de órgãos e entidades – concessão de perfil pelo gestor.",
            ),
            PerguntaRespostaTeste(
                pergunta="Quais ações e informações podem ser acessadas on-line através da solução?",
                resposta_correta="""Deliberações, processos e recursos, envio de documentos e resposta a comunicações, \
                    determinações e recomendações.""",
                referencia="Apresentação.",
            ),
            PerguntaRespostaTeste(
                pergunta="Onde o usuário pode visualizar vídeos explicativos sobre os serviços disponíveis na plataforma?",
                resposta_correta="Na página inicial da plataforma Conecta-TCU.",
                referencia="Apresentação.",
            ),
        ]

    def get_stub_vinte_perguntas_respostas_teste_rudi() -> List[
        "PerguntaRespostaTeste"
    ]:
        """
        Crie 20 perguntas, baseadas no arquivo de contexto, objetivando fazer uma teste por meio de LLMs,
        visando medir a acurácia de cada um, tenha em mente que no caso que irei submeter suas perguntas e
        devidas respostas, a um sistema que consultá esse arquivo que estara em seções do AI search com seu
        conteúdo vetorizado no ADA 003-LARGE. Sendo assim me dê as perguntas e respostas de maneira que eu possa
        depois fazer um contraste total, dessas perguntas e resposta com a indexação que farei no Azure AI Search.'
        Sendo ofertado como contexto o arquivo 'Roteiro para atendimento ao público externo
        """
        return [
            PerguntaRespostaTeste(
                pergunta="""Quais são as competências da Central de Atendimento ao Cidadão (CA-Cidadão) segundo a \
                    Portaria-Seproc nº 1/2023?""",
                resposta_correta="""Tratar demandas de advogados e partes; pedidos de vista/cópia de terceiros; solicitações de \
                    certidão e LAI; apoiar atendimentos nos estados e tratar a conversão de processos físicos em eletrônicos.""",
                referencia="Seção: COMPETÊNCIAS DA CA-CIDADÃO (Pág. 4)",
            ),
            PerguntaRespostaTeste(
                pergunta="Como deve ser feito o cadastro de um responsável que recebeu uma comunicação de 'oitiva' no processo?",
                resposta_correta="""Caso receba uma comunicação de oitiva, o responsável deverá ser cadastrado como 'interessado'\
                 no processo.""",
                referencia="Seção: INCLUIR RESPONSÁVEL/INTERESSADO (Pág. 16/21)",
            ),
            PerguntaRespostaTeste(
                pergunta="Qual o procedimento no e-TCU para conceder perfis do SIGA a um novo servidor ou colaborador?",
                resposta_correta="""Acessar o sistema e-TCU, entrar no menu 'Configurações' e selecionar a opção 'Conceder \
                    perfis do SIGA'.""",
                referencia="Seção: CONCESSÃO DE PERFIL PARA NOVO SERVIDOR/COLABORADOR (Pág. 5)",
            ),
            PerguntaRespostaTeste(
                pergunta="""Quais níveis de confiabilidade da conta gov.br são exigidos para o uso do Protocolo Eletrônico \
                    e Conecta-TCU?""",
                resposta_correta="É necessário possuir conta no gov.br com Nível Verificado (Prata) ou Nível Comprovado (Ouro).",
                referencia="""Seção: CREDENCIAMENTO NO PORTAL TCU - Como conferir nível de confiabilidade da conta GOV.BR \
                    (Pág. 29)""",
            ),
            PerguntaRespostaTeste(
                pergunta="De acordo com o art. 144 do Regimento Interno do TCU, quem são as partes de um processo?",
                resposta_correta="""São partes do processo o responsável e o interessado, bem como seus respectivos \
                    representantes legais.""",
                referencia="Seção: PARTES DO PROCESSO (Pág. 13)",
            ),
            PerguntaRespostaTeste(
                pergunta="Qual o telefone de contato para dúvidas de mérito em processos da AudPessoal (antiga SEFIP)?",
                resposta_correta="O telefone de contato indicado é o (61) 3527-7655.",
                referencia="Seção: Processos AudPessoal (antiga SEFIP) (Pág. 13)",
            ),
            PerguntaRespostaTeste(
                pergunta="Como deve ser processado um pedido de cópia de um processo que possui natureza administrativa?",
                # No roteiro, indica-se que processos administrativos devem ser direcionados à Ouvidoria.
                resposta_correta="""Pedidos de cópia de processos de natureza administrativa são, via de regra, tratados pela \
                    Ouvidoria.""",
                referencia="Seção: Ouvidoria - Cópia de processo de natureza administrativa (Pág. 22)",
            ),
            PerguntaRespostaTeste(
                pergunta="""Qual orientação deve ser dada caso um processo esteja 'ENCERRADO POR ECONOMIA PROCESSUAL' mas \
                    ainda apresente dívida?""",
                resposta_correta="Deve-se orientar o interessado a enviar um e-mail para parcelamento@tcu.gov.br.",
                referencia="Seção: Processo encerrado por economia processual com dívida (Pág. 13)",
            ),
            PerguntaRespostaTeste(
                pergunta="Qual o procedimento ao receber documentos físicos ou digitais que não são endereçados ao TCU?",
                resposta_correta="Devem ser devolvidos ao remetente por meio de ofício, utilizando a SOLI TC 022.194/2023-1.",
                referencia="Seção: Recebimento de documentos que não sejam endereçados ao TCU (Pág. 22)",
            ),
            PerguntaRespostaTeste(
                pergunta="Qual é o prazo regulamentar para atendimento de Medidas Cautelares mencionada na tabela de prazos?",
                resposta_correta="O prazo para Medida Cautelar é de 5 dias úteis.",
                referencia="Seção: TABELA DE PRAZOS - Resolução TCU 259/2014 (Pág. 26)",
            ),
            PerguntaRespostaTeste(
                pergunta="Como um cidadão pode verificar a autenticidade de um documento ou certidão emitida pelo TCU?",
                resposta_correta="""Acessando a página do TCU, clicando em 'Conferência de assinatura' e inserindo o número \
                    localizado ao final da página do documento.""",
                referencia="Seção: Autenticidade de documentos (Pág. 22)",
            ),
            PerguntaRespostaTeste(
                pergunta="""No caso de empresas estatais, quem deve formular o pedido de prorrogação de prazo para o relatório \
                    de gestão?""",
                resposta_correta="""O pedido deve ser formulado pelo presidente da empresa estatal, com a ciência da autoridade\
                    supervisora.""",
                referencia="Seção: RELATÓRIO DE GESTÃO - PRORROGAÇÃO DE PRAZO (Pág. 28)",
            ),
            PerguntaRespostaTeste(
                pergunta="""Para qual unidade devem ser encaminhados os documentos da AGU que solicitam subsídios para a defesa\
                    da União?""",
                resposta_correta="Devem ser encaminhados para análise externa na unidade CONJUR-STP.",
                referencia="Seção: Recebimento de documentos da AGU solicitando subsídios (Pág. 22)",
            ),
            PerguntaRespostaTeste(
                pergunta="Denunciantes e representantes tornam-se automaticamente partes do processo após a admissibilidade?",
                resposta_correta="Não. Denunciante e representante não são, automaticamente, considerados partes do processo.",
                referencia="Seção: Denunciante e Representante (Pág. 21)",
            ),
            PerguntaRespostaTeste(
                pergunta="""Onde o atendente deve procurar as partes de um processo de 'Atos de Pessoal' se elas não estiverem\
                    na capa do e-TCU?""",
                resposta_correta="""Na aba 'Demais dados', subaba 'Atos de pessoal', consultando o Acórdão ou verificando \
                    ofícios de oitiva/audiência na aba de comunicações.""",
                referencia="Seção: Como consultar as partes no processo - Processos AudPessoal (Pág. 13)",
            ),
            PerguntaRespostaTeste(
                pergunta="Como é classificada e tratada uma demanda de informação vinda de um Deputado Federal?",
                resposta_correta="A demanda é tratada como uma SOLI (Solicitação de Informação) dentro da CA-Cidadão.",
                referencia="Seção: ATIVIDADES DESENVOLVIDAS - SOLI (Pág. 11)",
            ),
            PerguntaRespostaTeste(
                pergunta="Quais são os canais oficiais para registrar uma manifestação na Ouvidoria do TCU?",
                resposta_correta="Pelo Portal TCU na opção 'Fale conosco' ou pelo telefone gratuito 0800-644-2300 (opção 1).",
                referencia="Seção: Ouvidoria - Canais de atendimento (Pág. 22)",
            ),
            PerguntaRespostaTeste(
                pergunta="""O que deve ser feito com um documento que está associado a um processo antes de enviá-lo para a \
                    Ouvidoria?""",
                resposta_correta="O documento deve ser desassociado do processo antes do encaminhamento para a SESOUV.",
                referencia="Seção: Encaminhar documento para Ouvidoria (Pág. 22)",
            ),
            PerguntaRespostaTeste(
                pergunta="Qual a exigência para que órgãos federais iniciem a adesão à plataforma Conecta-TCU?",
                resposta_correta="""Realizar o cadastro e adesão prévia via termo de adesão enviado por e-mail e indicar \
                    pelo menos um gestor para o órgão.""",
                referencia="Seção: Órgãos e Entidades da Administração Pública Federal (Pág. 29)",
            ),
            PerguntaRespostaTeste(
                pergunta="Como funciona o credenciamento de advogados privados no Portal TCU?",
                resposta_correta="""O credenciamento é automático através da integração com dados institucionais da OAB/CNA, \
                    desde que os dados sejam compatíveis.""",
                referencia="Seção: Credenciamento de Advogado Privado (Pág. 29)",
            ),
        ]
