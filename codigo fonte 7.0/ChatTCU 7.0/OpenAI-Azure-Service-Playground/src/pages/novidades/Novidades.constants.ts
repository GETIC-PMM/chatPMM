import { AgentCard, FeatureCard, HeroStat, NavItem, VersionBlock } from './Novidades.types'

export const NAV_ITEMS: NavItem[] = [
    { section: 'recursos', title: 'Recursos', icon: 'icon-sliders' },
    { section: 'agentes', title: 'Agentes', icon: 'icon-chat-bot' },
    { section: 'historico', title: 'Histórico', icon: 'icon-clock' }
]

export const HERO_STATS: HeroStat[] = [
    { value: '10+', label: 'Modelos de IA' },
    { value: '3', label: 'Novos Agentes' },
    { value: '9', label: 'Novos Recursos' }
]

export const FEATURES: FeatureCard[] = [
    {
        icon: 'icon-chat-gpt',
        muiIcon: 'AutoAwesomeTwoTone',
        variant: 'purple',
        title: 'Novos modelos de IA',
        description: 'Novos modelos da OpenAI, Gemini e Claude agora estão disponíveis na plataforma.'
    },
    {
        icon: 'icon-globe',
        variant: 'blue',
        title: 'Busca na internet',
        description:
            'Alguns modelos contam com suporte à busca na internet. Modelos com o ícone <i class="icon-globe"></i> podem acessar informações da internet para complementar suas respostas.'
    },
    {
        icon: 'icon-contact-us',
        variant: 'green',
        title: 'Fale conosco',
        description:
            'Envie problemas, sugestões ou elogios diretamente pelo ChatTCU. Um novo canal acompanha de perto os feedbacks e melhora continuamente a experiência.'
    },
    {
        icon: 'icon-thumbs-up',
        variant: 'purple',
        title: 'Avaliação das respostas',
        description:
            'Use <i class="icon-thumbs-up"></i> ou <i class="icon-thumbs-down"></i> nas respostas para indicar o que foi útil ou precisa melhorar. Esses feedbacks são acompanhados de perto pela equipe.'
    },
    {
        icon: 'icon-ia-agent-library',
        variant: 'blue',
        title: 'Biblioteca de prompts',
        description:
            'Crie, salve e reutilize prompts para facilitar tarefas recorrentes. Organize e compartilhe com outros usuários do ChatTCU.'
    },
    {
        icon: 'icon-link',
        variant: 'green',
        title: 'Uso de arquivos por link',
        description:
            'Utilize links de arquivos (PDF, DOCX) ou páginas da web diretamente no ChatTCU, sem precisar fazer upload manual.'
    },
    {
        icon: 'icon-file',
        variant: 'purple',
        title: 'Uso completo de arquivos',
        description:
            'Se os arquivos selecionados couberem na janela de contexto, todo o conteúdo será utilizado. Caso contrário, os trechos mais relevantes serão usados (RAG).'
    },
    {
        icon: 'icon-sliders',
        variant: 'blue',
        title: 'Preferências do usuário',
        description:
            'Personalize o ChatTCU conforme sua necessidade: escolha o modelo padrão, defina instruções e ajuste o estilo e o nível de detalhamento das respostas.'
    },
    {
        icon: 'icon-edit',
        variant: 'green',
        title: 'Edição de mensagens',
        description: 'Edição de mensagens sem precisar refazer toda a interação.'
    }
]

export const AGENTS: AgentCard[] = [
    {
        avatarVariant: 'purple',
        icon: 'icon-file',
        title: 'Agente de Acórdão de Relação',
        description: 'Especializado em elaborar minuta de acórdão de relação com base em peças extraídas do processo.',
        features: ['Análise de peças processuais', 'Geração de minutas estruturadas', 'Conformidade com padrões TCU']
    },
    {
        avatarVariant: 'blue',
        icon: 'icon-file',
        title: 'Agente de Rejeição de Embargos de Declaração',
        description:
            'Especializado em elaborar minuta de rejeição de embargos de declaração com base em peças extraídas do processo.',
        features: [
            'Análise de embargos de declaração',
            'Geração de minutas de rejeição',
            'Conformidade com padrões TCU'
        ]
    },
    {
        avatarVariant: 'blue',
        icon: 'icon-file',
        title: 'Agente TIC',
        description:
            'Especializado em verificar a consistência das informações prestadas por beneficiários em formulários de prestação de contas, analisando valores declarados, notas apresentadas e o correto preenchimento dos dados.',
        titleSuffix: ' (disponibilizado via API)',
        features: [
            'Análise de formulários de prestação de contas',
            'Verificação de consistência de informações',
            'Identificação de possíveis inconsistências ou erros'
        ]
    }
]

export const VERSION_HISTORY: VersionBlock[] = [
    {
        version: '6.0',
        date: '12/05/2025',
        title: 'Personalização e transparência',
        highlights: [
            '10 novos modelos de IA',
            '3 agentes especializados',
            'ChatTCU Multimodal',
            'Exibição de raciocínio'
        ]
    },
    {
        version: '5.0',
        date: '31/10/2024',
        title: 'Especialistas e colaboração',
        highlights: [
            '5 especialistas dedicados',
            'Compartilhamento de conversas',
            'Arquivamento de chats',
            'Seletor automático de especialistas'
        ]
    }
]

export const SECTIONS = ['recursos', 'agentes', 'historico'] as const
