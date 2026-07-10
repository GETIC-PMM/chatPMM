import React from 'react'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import CommentDetailsModal from 'src/components/sidebar/tickets/comment_manager/comment-details-modal/CommentDetailsModal'
import { useHistoricoComentario } from 'src/components/sidebar/tickets/utils/useHistorico'
import { listChatMessagesByFeedback } from 'src/infrastructure/api'
import { IComentario, IMessageHistory } from 'src/infrastructure/utils/types'

jest.mock('src/components/sidebar/tickets/utils/useHistorico', () => ({
    useHistoricoComentario: jest.fn()
}))

jest.mock('src/infrastructure/api', () => ({
    listChatMessagesByFeedback: jest.fn()
}))

jest.mock('src/components/simple-loading/SimpleLoading', () => () => <div data-testid='simple-loading'>loading</div>)

jest.mock('src/components/chat-box/message/markdown-link/markdown-link', () => ({
    __esModule: true,
    default: ({ conteudo }: { conteudo: string }) => <div data-testid='markdown-link'>{conteudo}</div>
}))

jest.mock('src/design-system', () => ({
    ButtonUnio: ({ children, ...props }: any) => <button {...props}>{children}</button>
}))

const mockedUseHistoricoComentario = useHistoricoComentario as jest.Mock
const mockedListChatMessagesByFeedback = listChatMessagesByFeedback as jest.Mock

const mockProfile = {
    nome: 'Admin',
    email: 'admin@tcu.gov.br'
} as any

const createComentario = (overrides: Partial<IComentario> = {}): IComentario => ({
    id: 'com-1',
    avaliacao: 'DISLIKED',
    chatId: 'chat-1',
    mensagemId: 'msg-assistant',
    pontoCritico: false,
    observacoesPontoCritico: null,
    usuario: 'Lucas',
    data: '2026-04-10T10:30:00.000Z',
    motivo: 'Resposta incorreta',
    comentarios: 'Comentário detalhado',
    acao: 'avaliacao',
    tem_historico: false,
    resolvido: false,
    modelo: 'gpt-4.1',
    autoriza_acesso_interacao: true,
    ...overrides
})

const createHistoricoItem = (overrides: Record<string, any> = {}) => ({
    id: `h-${Math.random()}`,
    entidade_tipo: 'comentario',
    entidade_id: 'com-1',
    acao: 'update',
    descricao: 'ajuste_padrao',
    usuario_nome: 'Analista 1',
    data_acao: '2026-04-10T15:45:00',
    ...overrides
})

const createQueryClient = () =>
    new QueryClient({
        defaultOptions: {
            queries: { retry: false }
        }
    })

const renderComponent = (comentario: IComentario, onClose = jest.fn()) => {
    const queryClient = createQueryClient()

    render(
        <QueryClientProvider client={queryClient}>
            <CommentDetailsModal
                open={true}
                comentario={comentario}
                profile={mockProfile}
                onClose={onClose}
                onComentarioUpdated={jest.fn()}
            />
        </QueryClientProvider>
    )

    return { onClose, queryClient }
}

describe('CommentDetailsModal', () => {
    beforeEach(() => {
        jest.clearAllMocks()
        mockedUseHistoricoComentario.mockReturnValue({
            historico: [],
            isLoading: false
        })
    })

    it('renderiza detalhes principais e mapeia dados sigilosos para Sim/Não/—', () => {
        const queryClient = createQueryClient()

        const { rerender } = render(
            <QueryClientProvider client={queryClient}>
                <CommentDetailsModal
                    open={true}
                    comentario={createComentario({ autoriza_acesso_interacao: false })}
                    profile={mockProfile}
                    onClose={jest.fn()}
                    onComentarioUpdated={jest.fn()}
                />
            </QueryClientProvider>
        )

        expect(screen.getByText('Detalhes do comentário')).toBeInTheDocument()
        expect(screen.getByText('Lucas')).toBeInTheDocument()
        expect(screen.getAllByText('Resposta incorreta').length).toBeGreaterThan(0)
        expect(screen.getByText('Comentário detalhado')).toBeInTheDocument()
        expect(screen.getByText('10/04/2026')).toBeInTheDocument()
        expect(screen.getByText('gpt-4.1')).toBeInTheDocument()
        expect(screen.getByText('Sim')).toBeInTheDocument()

        rerender(
            <QueryClientProvider client={queryClient}>
                <CommentDetailsModal
                    open={true}
                    comentario={createComentario({ autoriza_acesso_interacao: true })}
                    profile={mockProfile}
                    onClose={jest.fn()}
                    onComentarioUpdated={jest.fn()}
                />
            </QueryClientProvider>
        )
        expect(screen.getByText('Não')).toBeInTheDocument()

        rerender(
            <QueryClientProvider client={queryClient}>
                <CommentDetailsModal
                    open={true}
                    comentario={createComentario({ autoriza_acesso_interacao: undefined, modelo: undefined })}
                    profile={mockProfile}
                    onClose={jest.fn()}
                    onComentarioUpdated={jest.fn()}
                />
            </QueryClientProvider>
        )
        expect(screen.getAllByText('—').length).toBeGreaterThan(0)
    })

    it('aciona onClose no botão X e no botão Fechar', () => {
        const { onClose } = renderComponent(createComentario())

        const closeX = document.querySelector('.comment-details-modal__close-btn')
        expect(closeX).toBeInTheDocument()

        fireEvent.click(closeX!)
        fireEvent.click(screen.getByRole('button', { name: 'Fechar' }))

        expect(onClose).toHaveBeenCalledTimes(2)
    })

    it('não renderiza acordeão de últimos chats quando não há autorização', () => {
        renderComponent(createComentario({ autoriza_acesso_interacao: false }))

        expect(screen.queryByText('Últimos chats')).not.toBeInTheDocument()
    })

    it('busca e exibe últimos chats quando abre acordeão', async () => {
        const mensagens: IMessageHistory[] = [
            {
                codigo: 'msg-user',
                conteudo: 'Pergunta do usuário',
                papel: 'USER',
                arquivos_busca: 'Base A',
                parametro_modelo_llm: 'gpt-4o'
            },
            {
                codigo: 'msg-assistant',
                conteudo: 'Resposta final do assistente',
                papel: 'ASSISTANT'
            }
        ]

        mockedListChatMessagesByFeedback.mockResolvedValue({ mensagens })

        renderComponent(createComentario({ autoriza_acesso_interacao: true }))

        fireEvent.click(screen.getByText('Últimos chats'))

        await waitFor(() => {
            expect(mockedListChatMessagesByFeedback).toHaveBeenCalledWith('chat-1')
        })

        expect(screen.getByText('Pergunta do usuário')).toBeInTheDocument()
        expect(screen.getByTestId('markdown-link')).toHaveTextContent('Resposta final do assistente')
        expect(screen.getByText('Base A')).toBeInTheDocument()
        expect(screen.getByText('gpt-4o')).toBeInTheDocument()
    })

    it('renderiza loading ao abrir últimos chats e depois mostra fallback quando não encontra mensagens', async () => {
        let resolvePromise: ((value: unknown) => void) | undefined
        const pendingPromise = new Promise(resolve => {
            resolvePromise = resolve
        })
        mockedListChatMessagesByFeedback.mockReturnValue(pendingPromise)

        renderComponent(createComentario({ autoriza_acesso_interacao: true }))

        fireEvent.click(screen.getByText('Últimos chats'))
        expect(screen.getByTestId('simple-loading')).toBeInTheDocument()

        resolvePromise?.({ mensagens: [] })

        await waitFor(() => {
            expect(screen.getByText('Mensagens não encontradas.')).toBeInTheDocument()
        })
    })

    it('renderiza fallback de mensagens quando API falha', async () => {
        mockedListChatMessagesByFeedback.mockRejectedValue(new Error('falha'))

        renderComponent(createComentario({ autoriza_acesso_interacao: true }))

        fireEvent.click(screen.getByText('Últimos chats'))

        await waitFor(() => {
            expect(screen.getByText('Mensagens não encontradas.')).toBeInTheDocument()
        })
    })

    it('renderiza loading do histórico e usa enable correto ao abrir acordeão', async () => {
        mockedUseHistoricoComentario.mockImplementation((_id: string, enabled: boolean) => ({
            historico: [],
            isLoading: enabled
        }))

        renderComponent(
            createComentario({
                tem_historico: true,
                chatId: 'chat-hist',
                mensagemId: 'msg-hist'
            })
        )

        expect(mockedUseHistoricoComentario).toHaveBeenCalledWith('chat-hist|||msg-hist', false)

        fireEvent.click(screen.getByText('Histórico'))

        await waitFor(() => {
            expect(mockedUseHistoricoComentario).toHaveBeenLastCalledWith('chat-hist|||msg-hist', true)
            expect(screen.getByTestId('simple-loading')).toBeInTheDocument()
        })
    })

    it('renderiza estado vazio do histórico quando não há ações', () => {
        mockedUseHistoricoComentario.mockReturnValue({
            historico: [],
            isLoading: false
        })

        renderComponent(createComentario({ tem_historico: true }))

        fireEvent.click(screen.getByText('Histórico'))

        expect(screen.getByText('Nenhuma ação registrada ainda.')).toBeInTheDocument()
    })

    it('renderiza timeline de histórico com classificação de ação e blocos opcionais', () => {
        mockedUseHistoricoComentario.mockReturnValue({
            historico: [
                createHistoricoItem({
                    id: 'h-critico',
                    descricao: "Mudou de 'Pendente' para 'Crítico'",
                    usuario_nome: 'Analista Critico',
                    data_acao: '2026-04-10T08:15:00'
                }),
                createHistoricoItem({
                    id: 'h-resolvido',
                    descricao: 'ticket_resolvido',
                    usuario_nome: 'Analista Resolvido',
                    data_acao: '2026-04-10T09:30:00',
                    motivo_resolucao: 'Problema corrigido',
                    observacoes_equipe: 'Ação concluída com sucesso'
                }),
                createHistoricoItem({
                    id: 'h-observacao',
                    descricao: 'ajuste_documentacao',
                    usuario_nome: 'Analista Observacao',
                    data_acao: '2026-04-10T11:00:00'
                })
            ],
            isLoading: false
        })

        renderComponent(createComentario({ tem_historico: true }))

        fireEvent.click(screen.getByText('Histórico'))

        expect(screen.getByText("Mudou de 'pendente' para 'crítico'", { exact: false })).toBeInTheDocument()
        expect(screen.getByText('Ticket Resolvido')).toBeInTheDocument()
        expect(screen.getByText('Ajuste Documentacao')).toBeInTheDocument()

        expect(document.querySelectorAll('.historico-modal__date')).toHaveLength(3)
        expect(screen.getByText('08:15')).toBeInTheDocument()
        expect(screen.getByText('09:30')).toBeInTheDocument()
        expect(screen.getByText('11:00')).toBeInTheDocument()

        expect(screen.getByText('Motivo da resolução:')).toBeInTheDocument()
        expect(screen.getByText('Problema corrigido')).toBeInTheDocument()
        expect(screen.getByText('Ação concluída com sucesso')).toBeInTheDocument()

        expect(document.querySelectorAll('.historico-modal__dot--critico')).toHaveLength(1)
        expect(document.querySelectorAll('.historico-modal__dot--resolvido')).toHaveLength(1)
        expect(document.querySelectorAll('.historico-modal__dot--observacao')).toHaveLength(1)
    })
})
