import type { Tour } from 'nextstepjs'

export const chatTours: Tour[] = [
    {
        tour: 'welcomeTour',
        steps: [
            {
                icon: '',
                title: 'Conheça os recursos do ChatTCU',
                content:
                    'Antes de começar, faça um tour rápido pelas principais funcionalidades e saiba como o Chat pode ser ainda mais útil em sua rotina.',
                selector: '',
                side: 'bottom',
                showControls: true,
                showSkip: true,
                pointerPadding: 5, // Reduz o padding ao redor do elemento (padrão é maior)
                pointerRadius: 4 // Ajusta o border-radius se necessário
            },
            {
                icon: '',
                title: 'Agentes de IA (assistentes por tarefa)',
                content:
                    'Use os Agentes de IA sempre que precisar realizar uma atividade específica. Cada agente já possui instruções, contexto e estrutura preparados para aquele tipo de trabalho, ajudando você a obter resultados com mais rapidez e consistência.\n Selecione um agente na lista para iniciar um chat.',
                selector: '.new-sidebar-switcher__label',
                side: 'right',
                showControls: true,
                disableInteraction: true, // Desabilita interação com o elemento durante a etapa
                showSkip: true,
                pointerPadding: 5, // Reduz o padding ao redor do elemento (padrão é maior)
                pointerRadius: 4 // Ajusta o border-radius se necessário
            },
            {
                icon: '',
                title: 'Troque os modelos de IA',
                content: (
                    <span>
                        Cada modelo de IA possui características diferentes de resposta. Alguns são mais rápidos,
                        enquanto outros entregam respostas mais detalhadas e analíticas.
                        <br />
                        Aqui você também pode:
                        <ul style={{ margin: '8px 0', paddingLeft: '16px' }}>
                            <li>Definir o modelo padrão;</li>
                            <li>Habilitar a busca na internet;</li>
                            <li>Ativar o modo de raciocínio (thinking).</li>
                        </ul>
                        Se o resultado não ficar como esperado, troque o modelo e tente novamente.
                    </span>
                ),
                selector: '.input-box__modelos-bases .input-box__model-wrapper:first-child',
                side: 'top',
                showControls: true,
                disableInteraction: true, // Desabilita interação com o elemento durante a etapa
                showSkip: true,
                pointerPadding: 5, // Reduz o padding ao redor do elemento (padrão é maior)
                pointerRadius: 4 // Ajusta o border-radius se necessário
            },
            {
                icon: '',
                title: 'Bases de conhecimento',
                content:
                    'Escolha de onde o ChatTCU vai buscar informações. Direcionar a base costuma deixar a resposta mais precisa.',
                selector: '.input-box__modelos-bases .input-box__model-wrapper:last-child',
                side: 'top',
                showControls: true,
                disableInteraction: true, // Desabilita interação com o elemento durante a etapa
                showSkip: true,
                pointerPadding: 5, // Reduz o padding ao redor do elemento (padrão é maior)
                pointerRadius: 4 // Ajusta o border-radius se necessário
            },
            {
                icon: '',
                title: 'Uso de arquivos no chat',
                content:
                    'Utilize arquivos nos seus chats. A IA pode analisá-los, responder perguntas sobre o conteúdo e ajudar a otimizar atividades do seu trabalho.',
                selector: "[data-testid='icon-attach-menu']",
                side: 'top-right',
                showControls: true,
                disableInteraction: true, // Desabilita interação com o elemento durante a etapa
                showSkip: true,
                pointerPadding: 5, // Reduz o padding ao redor do elemento (padrão é maior)
                pointerRadius: 4 // Ajusta o border-radius se necessário
            },
            {
                icon: '',
                title: 'Biblioteca de prompts',
                content: 'Compartilhe seus prompts e também utilize os compartilhados por outros usuários do ChatTCU.',
                selector: "[data-testid='prompt-library-drawer']",
                side: 'top-right',
                showControls: true,
                disableInteraction: true, // Desabilita interação com o elemento durante a etapa
                showSkip: true,
                pointerPadding: 5, // Reduz o padding ao redor do elemento (padrão é maior)
                pointerRadius: 4 // Ajusta o border-radius se necessário
            },
            {
                icon: '',
                title: 'Deixe o chat do seu jeito',
                content: (
                    <span>
                        Defina como a IA vai responder nos seus chats:
                        <ul style={{ margin: '8px 0', paddingLeft: '16px' }}>
                            <li>
                                <strong>Modelo padrão</strong>: escolhe o modelo usado por padrão em novos chats.
                            </li>
                            <li>
                                <strong>Prompt de sistema</strong>: defina a forma e o tom que o modelo deve responder
                                (mais formal, direto, detalhado, etc.);
                            </li>
                            <li>
                                <strong>Temperatura</strong>: valores menores geram respostas mais previsíveis; valores
                                maiores, respostas mais criativas.
                            </li>
                            <li>
                                <strong>Trechos para contextualização</strong>: mais trechos ajudam a gerar respostas
                                mais detalhadas e contextualizadas.
                            </li>
                        </ul>
                        Você pode alterar essas configurações ou restaurar os padrões quando quiser.
                    </span>
                ),
                selector: "[data-testid='icon-temperatura']",
                side: 'top-right',
                showControls: true,
                disableInteraction: true, // Desabilita interação com o elemento durante a etapa
                showSkip: true,
                pointerPadding: 5, // Reduz o padding ao redor do elemento (padrão é maior)
                pointerRadius: 4 // Ajusta o border-radius se necessário
            },
            {
                icon: '',
                title: 'Fale conosco',
                content:
                    'Encontrou algum problema ou tem sugestões de melhoria? Use o Fale Conosco para enviar seu feedback.\nEstamos acompanhando as mensagens para evoluir continuamente o ChatTCU e melhorar sua experiência.',
                selector: "[aria-label='Fale conosco']",
                side: 'bottom-right',
                showControls: true,
                disableInteraction: true, // Desabilita interação com o elemento durante a etapa
                showSkip: true,
                pointerPadding: 5, // Reduz o padding ao redor do elemento (padrão é maior)
                pointerRadius: 4 // Ajusta o border-radius se necessário
            },
            {
                icon: '',
                title: 'Novidades da plataforma',
                content:
                    'Acompanhe os recursos e melhorias lançados em cada versão do ChatTCU. Nesta página, você encontra as principais atualizações da plataforma.',
                selector: "[aria-label='Novidades']",
                side: 'bottom-right',
                showControls: true,
                disableInteraction: true, // Desabilita interação com o elemento durante a etapa
                showSkip: true,
                pointerPadding: 5, // Reduz o padding ao redor do elemento (padrão é maior)
                pointerRadius: 4 // Ajusta o border-radius se necessário
            }
        ]
    }
]
