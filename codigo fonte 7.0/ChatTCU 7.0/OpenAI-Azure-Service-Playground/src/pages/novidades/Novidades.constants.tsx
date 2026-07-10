import React from 'react'
import AutoAwesomeTwoToneIcon from '@mui/icons-material/AutoAwesomeTwoTone'
import { AgentCard, FeatureCard, HeroStat, NavItem, VersionBlock } from './Novidades.types'

export const NAV_ITEMS: NavItem[] = [
    { section: 'recursos', title: 'Recursos', icon: 'icon-sliders' },
    { section: 'agentes', title: 'Agentes', icon: 'icon-agentes-IA' },
    { section: 'historico', title: 'Histórico', icon: 'icon-clock' }
]

export const HERO_STATS: HeroStat[] = [
    { value: '10+', label: 'Modelos de IA' },
    { value: '2', label: 'Novos Agentes' },
    { value: '9', label: 'Novos Recursos' }
]

export const FEATURES: FeatureCard[] = [
    {
        icon: 'icon-chat-gpt',
        iconComponent: <AutoAwesomeTwoToneIcon />,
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
            'Use 👍 ou 👎 nas respostas para indicar o que foi útil ou precisa melhorar. Esses feedbacks são acompanhados de perto pela equipe.'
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
        description: 'Edite mensagens e respostas sem precisar refazer toda a interação.'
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
    }
]

export const VERSION_HISTORY: VersionBlock[] = [
    {
        version: '7.0',
        date: 'Jan. 2026',
        title: 'Personalização e multimodalidade',
        highlights: [
            'Personalização de respostas',
            'Exibição do raciocínio dos modelos',
            'Conversas Multimodais',
            '3 agentes especializados'
        ]
    },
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
