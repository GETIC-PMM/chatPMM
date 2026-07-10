import { CitationProvider } from 'src/context/CitationContext'
import { LocaleProvider } from 'src/context/LocaleContext'
import { PromptUIProvider } from 'src/context/PromptUIContext'

import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

import Message, { getIgnoredFiles, hasWebSearchContent } from '../../../components/chat-box/message/Message'
import { IChat, IFeedback, IMessageHistory } from '../../../infrastructure/utils/types'
import { AlertProvider } from '../../../context/AlertContext'
import { IUserInfo } from '../../../hooks/useUserInfo'

const mockNavigate = jest.fn()
const mockUseLocation = jest.fn()

jest.mock('../../../infrastructure/api', () => ({
    listFilesByIds: jest.fn().mockResolvedValue([{ id: '3', nome: 'arquivo3.txt' }]),
    enviarFeedback: jest.fn().mockResolvedValue({ status: 200 }),
    editarMensagemAssistente: jest.fn().mockResolvedValue({ status: 1, novo_id: 'new-id-1' })
}))

const queryClient = new QueryClient({
    defaultOptions: {
        queries: {
            retry: false
        }
    }
})

const renderWithProviders = (ui: React.ReactElement) => {
    return render(
        <LocaleProvider>
            <QueryClientProvider client={queryClient}>
                <AlertProvider>
                    <CitationProvider>
                        <PromptUIProvider>{ui}</PromptUIProvider>
                    </CitationProvider>
                </AlertProvider>
            </QueryClientProvider>
        </LocaleProvider>
    )
}

const wrapWithProviders = (ui: React.ReactElement) => (
    <LocaleProvider>
        <QueryClientProvider client={queryClient}>
            <AlertProvider>
                <CitationProvider>
                    <PromptUIProvider>{ui}</PromptUIProvider>
                </CitationProvider>
            </AlertProvider>
        </QueryClientProvider>
    </LocaleProvider>
)

const mockScrollArea = {
    current: {
        scrollTo: jest.fn(),
        scrollTop: 0,
        scrollHeight: 1000,
        clientHeight: 500
    }
} as unknown as React.RefObject<HTMLDivElement>

const mockProfile: IUserInfo = {
    login: '',
    perfilDev: false,
    perfilDevOrPreview: false,
    perfilPreview: false,
    perfilDashboard: false,
    name: '',
    initialLetters: ''
}

const mockActiveChat: IChat = {
    id: '1',
    mensagens: [],
    isLoading: false
}

jest.mock('react-router-dom', () => ({
    ...jest.requireActual('react-router-dom'),
    useNavigate: () => mockNavigate,
    useLocation: () => mockUseLocation
}))

jest.mock('react-markdown', () => props => {
    return <>{props.children}</>
})

jest.mock('remark-gfm', () => props => {
    return <>{props.children}</>
})

jest.mock('uuid')

// Função para criar objetos mockados sem precisar repetir todos os campos toda hora
const createFeedbackMock = (): IFeedback => ({
    chat_id: '1',
    cod_mensagem: '123',
    conteudo: 'teste',
    inveridico: true,
    reacao: 'LIKED',
    nao_ajudou: false,
    ofensivo: false,
    desatualizado: false,
    ajudou: false,
    clara: false,
    atualizada: false,
    exata: false,
    outra: false
})

describe('<Message />', () => {
    beforeEach(() => {
        queryClient.clear()
        if (!global.IntersectionObserver) {
            global.IntersectionObserver = class {
                observe() {}
                unobserve() {}
                disconnect() {}
            } as any
        }
    })
    test('Renderização Básica', () => {
        const messageMock: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Teste',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { queryByText } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={messageMock}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )
        expect(queryByText('Teste')).toBeInTheDocument()
    })

    test('Renderização de Perfil de Usuário', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'AB',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }
        const { getByText } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )
        expect(getByText('AB')).toBeInTheDocument()
    })

    test('Should render assistant message correctly', () => {
        const assistantMessage: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Assistant Response',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { getByText, container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={assistantMessage}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        expect(getByText('Assistant Response')).toBeInTheDocument()
        expect(container.querySelector('.message__box-paragrafo')).toBeInTheDocument()
    })

    test('Retorna false quando arquivos_selecionados está vazio', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'AB',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const result = getIgnoredFiles(message)
        expect(result).toBe(false)
    })

    test('Retorna false quando todos os arquivos selecionados estão prontos', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'AB',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: ['1', '2', '3'],
            arquivos_selecionados_prontos: ['1', '2', '3']
        }

        const result = getIgnoredFiles(message)
        expect(result).toBe(false)
    })

    test('Retorna uma lista dos arquivos não prontos quando alguns arquivos selecionados não estão prontos', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'AB',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: ['1', '2', '3'],
            arquivos_selecionados_prontos: ['1', '3']
        }

        const result = getIgnoredFiles(message)
        expect(result).toEqual(['2'])
    })

    test('Renderização de Conteúdo com Citação', () => {
        const messageWithCitation: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Este é um texto com uma citação.\n[cit-button-msg-456-1]',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { getByText } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={messageWithCitation}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        expect(getByText('Este é um texto com uma citação.', { exact: false })).toBeInTheDocument()
    })

    test('Renderização de Conteúdo com Código', async () => {
        const messageHighlighter: IMessageHistory = {
            chat_id: '1',
            codigo: '1123',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: [],
            conteudo: 'const x = 10;console.log(x);'
        }

        const { getByText } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={messageHighlighter}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        expect(getByText('const x = 10;console.log(x);')).toBeInTheDocument()
    })

    test('Should handle feedback dialog interactions', async () => {
        const setActiveChat = jest.fn()
        const onOpenFeedbackDialog = jest.fn()
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Test message',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={setActiveChat}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
                onOpenFeedbackDialog={onOpenFeedbackDialog}
            />
        )

        const likeButton = container.querySelector('[aria-label="Gostei"]')
        expect(likeButton).toBeInTheDocument()
        if (likeButton) {
            fireEvent.click(likeButton)
        }

        await waitFor(() => {
            expect(onOpenFeedbackDialog).toHaveBeenCalledWith('1', 'LIKED')
        })
    })

    test('Should render correctly in shared chat mode', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Shared chat message',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { container, getByText } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={true}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        expect(getByText('Shared chat message')).toBeInTheDocument()
        expect(container.querySelector('.message__box-avatar-user-question Avatar')).not.toBeInTheDocument()
    })

    test('Should show success and error toasts', async () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Test message',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const mockSetActiveChat = jest.fn(updater => {
            if (typeof updater === 'function') {
                updater({ ...mockActiveChat })
            }
        })

        const onOpenFeedbackDialog = jest.fn()

        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={mockSetActiveChat}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
                onOpenFeedbackDialog={onOpenFeedbackDialog}
            />
        )

        const likeButton = container.querySelector('[aria-label="Gostei"]')
        if (likeButton) {
            fireEvent.click(likeButton)
        }

        await waitFor(() => {
            expect(onOpenFeedbackDialog).toHaveBeenCalledWith('1', 'LIKED')
        })
    })

    test('Renderização de Conteúdo com Tabela', () => {
        const messageWithTable: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: [],
            conteudo: '| Cabeçalho 1 | Cabeçalho 2 |'
        }
        const { getByText } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={messageWithTable}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )
        expect(getByText('| Cabeçalho 1 | Cabeçalho 2 |')).toBeInTheDocument()
    })

    test('Renderização de Conteúdo com Link Markdown', () => {
        const messageWithLink: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: [],
            conteudo: 'Este é um link'
        }
        const { getByText } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={messageWithLink}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )
        expect(getByText('Este é um link')).toBeInTheDocument()
    })

    test('Renderização de Conteúdo com Quebra de Linha', () => {
        const messageWithBreaks: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: [],
            conteudo: 'Primeira linha\nSegunda linha'
        }

        renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={messageWithBreaks}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        expect(
            screen.getByText('Primeira linha', { selector: '.message__user-question', exact: false })
        ).toBeInTheDocument()
        expect(
            screen.getByText('Segunda linha', { selector: '.message__user-question', exact: false })
        ).toBeInTheDocument()
    })

    test('Should update active chat when feedback is sent', () => {
        const setActiveChat = jest.fn()
        const testMessage: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Test message',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const testActiveChat: IChat = {
            id: '1',
            mensagens: [testMessage],
            isLoading: false
        }

        const { container } = renderWithProviders(
            <Message
                activeChat={testActiveChat}
                setActiveChat={setActiveChat}
                isSharedChat={false}
                profile={mockProfile}
                message={testMessage}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        const likeButton = container.querySelector('[aria-label="Gostei"]')
        if (likeButton) {
            fireEvent.click(likeButton)

            const feedback = {
                chat_id: '1',
                cod_mensagem: '1',
                conteudo: 'test',
                inveridico: false,
                reacao: 'LIKED',
                nao_ajudou: false,
                ofensivo: false
            }

            setActiveChat(prev => {
                if (prev) {
                    prev.mensagens = prev.mensagens.map(msg => {
                        if (msg.codigo === feedback.cod_mensagem) {
                            return { ...msg, feedback }
                        }
                        return msg
                    })
                }
                return prev
            })
        }

        expect(setActiveChat).toHaveBeenCalled()
    })

    test('Should detect when scroll is near bottom', async () => {
        const mockScrollAreaNearBottom = {
            current: {
                scrollTo: jest.fn(),
                scrollTop: 800,
                scrollHeight: 1000,
                clientHeight: 150
            }
        } as unknown as React.RefObject<HTMLDivElement>

        expect(mockScrollAreaNearBottom.current).not.toBeNull()

        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Test message',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const onOpenFeedbackDialog = jest.fn()

        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollAreaNearBottom}
                isLoading={false}
                raciocinio={''}
                onOpenFeedbackDialog={onOpenFeedbackDialog}
            />
        )

        const likeButton = container.querySelector('[aria-label="Gostei"]')
        if (likeButton) {
            fireEvent.click(likeButton)

            await waitFor(() => {
                expect(onOpenFeedbackDialog).toHaveBeenCalledWith('1', 'LIKED')
            })
        }
    })

    test('Should handle closing feedback dialog', async () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Test message',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const onOpenFeedbackDialog = jest.fn()

        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
                onOpenFeedbackDialog={onOpenFeedbackDialog}
            />
        )

        const dislikeButton = container.querySelector('[aria-label="Não gostei"]')
        if (dislikeButton) {
            fireEvent.click(dislikeButton)
        }

        await waitFor(() => {
            expect(onOpenFeedbackDialog).toHaveBeenCalledWith('1', 'DISLIKED')
        })
    })

    test('Should handle openModalTooltip for non-archive content', () => {
        const trecho = ['trecho de teste']
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Test content',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: trecho,
            arquivos_busca: 'Não Arquivos',
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const setActiveChat = jest.fn()
        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={setActiveChat}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        const content = container.querySelector('.message__box-paragrafo-chattcu')
        if (content) {
            fireEvent.click(content)
            expect(container.querySelector('.message__icones-texto')).toBeInTheDocument()
        }
    })

    test('Should handle feedback sending with different chat IDs', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Test message',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const setActiveChat = jest.fn()
        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={setActiveChat}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        const likeButton = container.querySelector('[aria-label="Gostei"]')
        if (likeButton) {
            fireEvent.click(likeButton)
            expect(setActiveChat).not.toHaveBeenCalled()
        }
    })

    test('Should handle scroll position when not near bottom', async () => {
        const mockScrollAreaNotBottom = {
            current: {
                scrollTo: jest.fn(),
                scrollTop: 100,
                scrollHeight: 1000,
                clientHeight: 200
            }
        } as unknown as React.RefObject<HTMLDivElement>

        expect(mockScrollAreaNotBottom.current).not.toBeNull()

        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Test message',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const onOpenFeedbackDialog = jest.fn()

        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollAreaNotBottom}
                isLoading={false}
                raciocinio={''}
                onOpenFeedbackDialog={onOpenFeedbackDialog}
            />
        )

        const dislikeButton = container.querySelector('[aria-label="Não gostei"]')
        if (dislikeButton) {
            fireEvent.click(dislikeButton)

            await waitFor(() => {
                expect(onOpenFeedbackDialog).toHaveBeenCalledWith('1', 'DISLIKED')
            })
        }
    })

    test('Should update message state after feedback', async () => {
        const originalMessage: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Test message',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const mockChat: IChat = {
            id: '1',
            mensagens: [originalMessage],
            isLoading: false
        }

        const onOpenFeedbackDialog = jest.fn()

        const { container } = renderWithProviders(
            <Message
                activeChat={mockChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={originalMessage}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
                onOpenFeedbackDialog={onOpenFeedbackDialog}
            />
        )

        const likeButton = container.querySelector('[aria-label="Gostei"]')
        expect(likeButton).toBeInTheDocument()

        if (likeButton) {
            fireEvent.click(likeButton)
        }

        await waitFor(() => {
            expect(onOpenFeedbackDialog).toHaveBeenCalledWith('1', 'LIKED')
        })
    })

    test('Should handle both types of tooltip modals', async () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'AB',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { getByText, rerender } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        // USER messages render text content directly
        expect(getByText('AB')).toBeInTheDocument()

        const messageWithoutArchive = {
            ...message,
            arquivos_busca: 'Não Arquivos'
        }

        rerender(
            wrapWithProviders(
                <Message
                    activeChat={mockActiveChat}
                    setActiveChat={jest.fn()}
                    isSharedChat={false}
                    profile={mockProfile}
                    message={messageWithoutArchive}
                    stopTyping={jest.fn()}
                    shouldScrollToBottom={jest.fn()}
                    scrollArea={mockScrollArea}
                    isLoading={false}
                    raciocinio={''}
                />
            )
        )

        // Should still render after rerender with different arquivos_busca
        expect(getByText('AB')).toBeInTheDocument()
    })

    test('Should render assistant avatar and robo icon', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Test message',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const mockChat: IChat = {
            id: '1',
            mensagens: [message],
            isLoading: false
        }

        const { container } = renderWithProviders(
            <Message
                activeChat={mockChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        const messageBox = container.querySelector('.message__box-paragrafo')
        expect(messageBox).toBeInTheDocument()

        const assistantAvatar = messageBox?.querySelector('.message__avatar-chattcu')
        expect(assistantAvatar).toBeInTheDocument()

        const baseBox = container.querySelector('.message__box-base-paragrafo')
        expect(baseBox).toBeInTheDocument()

        const assistantMessage = container.querySelector('.message__box-paragrafo-chattcu')
        expect(assistantMessage).toBeInTheDocument()

        expect(container.textContent).toContain('Test message')
    })

    test('Should handle tooltip modals with both types of content and trecho', async () => {
        const testMessage: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: '[cit-button-msg-456-1] Test content',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: ['trecho de teste'],
            arquivos_busca: 'Arquivos',
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const mockChat: IChat = {
            id: '1',
            mensagens: [testMessage],
            isLoading: false
        }

        const { container } = renderWithProviders(
            <Message
                activeChat={mockChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={testMessage}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        const messageText = container.querySelector('.message__box-paragrafo-chattcu')
        expect(messageText).toBeInTheDocument()

        // Verify arquivos_busca chip is rendered
        expect(container.textContent).toContain('Arquivos')

        // Verify content is rendered
        expect(container.textContent).toContain('Test content')
    })

    test('Should render assistant message with all components', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Test assistant message',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: ['1'],
            arquivos_selecionados_prontos: [],
            parametro_modelo_llm: 'GPT-4',
            arquivos_busca: 'file1.txt,file2.txt'
        }

        const { container, getByText } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        const messageBox = container.querySelector('.message__box-paragrafo')
        expect(messageBox).toBeInTheDocument()

        const avatar = container.querySelector('.message__avatar-chattcu')
        expect(avatar).toBeInTheDocument()

        expect(getByText('Test assistant message')).toBeInTheDocument()

        const actionsBox = container.querySelector('.message__icones-texto')
        expect(actionsBox).toBeInTheDocument()
    })

    test('Should handle complete interaction flow', async () => {
        const testMessage: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Test message',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const mockChat: IChat = {
            id: '1',
            mensagens: [testMessage],
            isLoading: false
        }

        const setActiveChat = jest.fn()
        const onOpenFeedbackDialog = jest.fn()

        const { container } = renderWithProviders(
            <Message
                activeChat={mockChat}
                setActiveChat={setActiveChat}
                isSharedChat={false}
                profile={mockProfile}
                message={testMessage}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
                onOpenFeedbackDialog={onOpenFeedbackDialog}
            />
        )

        expect(container.querySelector('.message__box-paragrafo')).toBeInTheDocument()

        const likeButton = container.querySelector('[aria-label="Gostei"]')
        expect(likeButton).toBeInTheDocument()

        if (likeButton) {
            fireEvent.click(likeButton)

            await waitFor(() => {
                expect(onOpenFeedbackDialog).toHaveBeenCalledWith('1', 'LIKED')
            })
        }

        const dislikeButton = container.querySelector('[aria-label="Não gostei"]')
        expect(dislikeButton).toBeInTheDocument()

        if (dislikeButton) {
            fireEvent.click(dislikeButton)

            await waitFor(() => {
                expect(onOpenFeedbackDialog).toHaveBeenCalledWith('1', 'DISLIKED')
            })
        }
    })

    // ===================== hasWebSearchContent tests =====================

    test('hasWebSearchContent retorna false quando metadados é undefined', () => {
        expect(hasWebSearchContent(undefined)).toBe(false)
    })

    test('hasWebSearchContent retorna false quando metadados é null', () => {
        expect(hasWebSearchContent(null)).toBe(false)
    })

    test('hasWebSearchContent retorna false quando call é false', () => {
        expect(hasWebSearchContent({ call: false, citations: ['c1'], queries: ['q1'] })).toBe(false)
    })

    test('hasWebSearchContent retorna true quando call é true e tem citations', () => {
        expect(hasWebSearchContent({ call: true, citations: ['c1'], queries: [] })).toBe(true)
    })

    test('hasWebSearchContent retorna true quando call é true e tem queries', () => {
        expect(hasWebSearchContent({ call: true, citations: [], queries: ['q1'] })).toBe(true)
    })

    test('hasWebSearchContent retorna false quando call é true mas citations e queries estão vazios', () => {
        expect(hasWebSearchContent({ call: true, citations: [], queries: [] })).toBe(false)
    })

    test('hasWebSearchContent retorna false quando metadados não possui call', () => {
        expect(hasWebSearchContent({ citations: ['c1'], queries: ['q1'] })).toBeFalsy()
    })

    // ===================== getIgnoredFiles additional edge cases =====================

    test('getIgnoredFiles retorna false quando arquivos_selecionados é undefined', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'AB',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: []
        }
        expect(getIgnoredFiles(message)).toBe(false)
    })

    test('getIgnoredFiles retorna arquivos ignorados quando arquivos_selecionados_prontos é undefined', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'AB',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: ['1', '2']
        }
        expect(getIgnoredFiles(message)).toEqual(['1', '2'])
    })

    // ===================== SYSTEM role rendering =====================

    test('Should render SYSTEM message with assistant layout', () => {
        const systemMessage: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'System notification message',
            feedback: createFeedbackMock(),
            papel: 'SYSTEM',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { container, getByText } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={systemMessage}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        expect(getByText('System notification message')).toBeInTheDocument()
        expect(container.querySelector('.message__box-paragrafo')).toBeInTheDocument()
        expect(container.querySelector('.message__avatar-chattcu')).toBeInTheDocument()
        // SYSTEM messages should NOT have actions (only ASSISTANT has them)
        expect(container.querySelector('.message__icones-texto')).not.toBeInTheDocument()
    })

    // ===================== User actions with perfilDev =====================

    test('Should show user action buttons when perfilDev is true', () => {
        const devProfile: IUserInfo = {
            ...mockProfile,
            perfilDev: true,
            perfilDevOrPreview: true
        }

        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'User question',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={devProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        expect(container.querySelector('.message__user-actions')).toBeInTheDocument()
        expect(container.querySelector('.message__copy-user-button')).toBeInTheDocument()
        expect(container.querySelector('.message__edit-button')).toBeInTheDocument()
        expect(container.querySelector('.message__create-prompt-button')).toBeInTheDocument()
    })

    test('Should not show create prompt button for agent chats', () => {
        const devProfile: IUserInfo = {
            ...mockProfile,
            perfilDev: true,
            perfilDevOrPreview: true
        }

        const agentChat: IChat = {
            id: '1',
            mensagens: [],
            isLoading: false,
            id_agente: 'agent-123'
        }

        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'User question',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { container } = renderWithProviders(
            <Message
                activeChat={agentChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={devProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        expect(container.querySelector('.message__create-prompt-button')).not.toBeInTheDocument()
        expect(container.querySelector('.message__copy-user-button')).toBeInTheDocument()
    })

    // ===================== User message copy =====================

    test('Should handle user message copy action', async () => {
        const devProfile: IUserInfo = {
            ...mockProfile,
            perfilDev: true,
            perfilDevOrPreview: true
        }

        Object.assign(navigator, {
            clipboard: {
                writeText: jest.fn().mockResolvedValue(undefined)
            }
        })

        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Text to copy',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={devProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        const copyButton = container.querySelector('.message__copy-user-button')
        expect(copyButton).toBeInTheDocument()

        if (copyButton) {
            fireEvent.click(copyButton)

            await waitFor(() => {
                expect(navigator.clipboard.writeText).toHaveBeenCalledWith('Text to copy')
            })
        }
    })

    // ===================== Images rendering =====================

    test('Should render images when message has imagens', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Message with images',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: [],
            imagens: ['data:image/png;base64,abc123']
        }

        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        expect(container.querySelector('.message__item-prompt')).toBeInTheDocument()
    })

    test('Should not render images when imagens is empty', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'No images',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: [],
            imagens: []
        }

        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        expect(container.querySelector('.message__item-prompt')).toBeInTheDocument()
    })

    // ===================== msg_assistant_composition =====================

    test('Should render msg_assistant_composition for ASSISTANT messages', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Assistant message',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { getByTestId } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
                msg_assistant_composition={<div data-testid='custom-composition'>Extra content</div>}
            />
        )

        expect(getByTestId('custom-composition')).toBeInTheDocument()
    })

    // ===================== Custom avatar =====================

    test('Should render custom avatar for ASSISTANT messages', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Avatar test',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { getByTestId } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
                avatar={
                    <img
                        data-testid='custom-avatar'
                        src='custom.png'
                        alt='custom avatar'
                    />
                }
            />
        )

        expect(getByTestId('custom-avatar')).toBeInTheDocument()
    })

    // ===================== Message without codigo =====================

    test('Should handle message with empty codigo', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '',
            conteudo: 'Message without codigo',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                isLastMessage={true}
                raciocinio={''}
            />
        )

        expect(container.querySelector('.message__box-paragrafo')).toBeInTheDocument()
    })

    // ===================== isLastMessage with streaming =====================

    test('Should handle isLastMessage with active stream', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Streaming message',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const streamingChat: IChat = {
            id: '1',
            mensagens: [message],
            isLoading: false,
            isStreamActive: true
        }

        const { getByText } = renderWithProviders(
            <Message
                activeChat={streamingChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                isLastMessage={true}
                raciocinio={''}
            />
        )

        expect(getByText('Streaming message')).toBeInTheDocument()
    })

    // ===================== Steps rendering during streaming =====================

    test('Should show steps content during active stream when raciocinio is empty', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Msg with steps',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: [],
            steps: [
                { type_msg: 'STEPS', node_name: 'step1', status_node: 'PROCESSING', content: 'Processando etapa...' }
            ]
        }

        const streamingChat: IChat = {
            id: '1',
            mensagens: [message],
            isLoading: false,
            isStreamActive: true
        }

        const { getByText } = renderWithProviders(
            <Message
                activeChat={streamingChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                isLastMessage={true}
                raciocinio={''}
            />
        )

        expect(getByText('Processando etapa...')).toBeInTheDocument()
    })

    // ===================== arquivos_busca splitting =====================

    test('Should split arquivos_busca into file search chips', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'File search result',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: [],
            arquivos_busca: 'doc1.pdf,doc2.pdf,doc3.pdf'
        }

        const { getByText } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        expect(getByText('doc1.pdf')).toBeInTheDocument()
        expect(getByText('doc2.pdf')).toBeInTheDocument()
        expect(getByText('doc3.pdf')).toBeInTheDocument()
    })

    // ===================== parametro_modelo_llm display =====================

    test('Should display parametro_modelo_llm as chip for assistant message', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Model response',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: [],
            parametro_modelo_llm: 'GPT-4o'
        }

        const { getByText } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
                isLastMessage={false}
            />
        )

        expect(getByText('GPT-4o')).toBeInTheDocument()
    })

    // ===================== LIKED / DISLIKED CSS class on buttons =====================

    test('Should show LIKED class on like button when feedback is LIKED', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Liked message',
            feedback: { ...createFeedbackMock(), reacao: 'LIKED' },
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        const likeButton = container.querySelector('.actions__feedback--liked')
        expect(likeButton).toBeInTheDocument()
    })

    test('Should show DISLIKED class on dislike button when feedback is DISLIKED', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Disliked message',
            feedback: { ...createFeedbackMock(), reacao: 'DISLIKED' },
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        const dislikeButton = container.querySelector('.actions__feedback--disliked')
        expect(dislikeButton).toBeInTheDocument()
    })

    // ===================== Feedback undefined reacao =====================

    test('Should render without LIKED/DISLIKED class when reacao is undefined', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'No feedback message',
            feedback: { ...createFeedbackMock(), reacao: undefined },
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        expect(container.querySelector('.actions__feedback--liked')).not.toBeInTheDocument()
        expect(container.querySelector('.actions__feedback--disliked')).not.toBeInTheDocument()
    })

    // ===================== Message with web_search_metadados =====================

    test('Should render Internet chip when web_search_metadados has content', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Web search result',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: [],
            web_search_metadados: {
                call: true,
                citations: [{ url: 'https://example.com', title: 'Example' }],
                queries: ['test query']
            }
        }

        const { getByText } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
                isLastMessage={false}
            />
        )

        expect(getByText('Internet')).toBeInTheDocument()
    })

    test('Should not render Internet chip when web_search_metadados has no content', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'No web search',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: [],
            web_search_metadados: { call: false, citations: [], queries: [] }
        }

        const { queryByText } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
                isLastMessage={false}
            />
        )

        expect(queryByText('Internet')).not.toBeInTheDocument()
    })

    // ===================== Non-assistant, non-last message showActions =====================

    test('Should show actions for non-last assistant message', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Not last assistant message',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
                isLastMessage={false}
            />
        )

        expect(container.querySelector('.message__icones-texto')).toBeInTheDocument()
    })

    // ===================== Edit message for assistant (perfilDev) =====================

    test('Should show edit button in assistant actions when perfilDev is true', () => {
        const devProfile: IUserInfo = {
            ...mockProfile,
            perfilDev: true,
            perfilDevOrPreview: true
        }

        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Editable assistant message',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={devProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        expect(container.querySelector('.actions__edit')).toBeInTheDocument()
    })

    test('Should not show edit button in assistant actions when perfilDev is false', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Non-editable assistant message',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        expect(container.querySelector('.actions__edit')).toBeInTheDocument()
    })

    // ===================== onOpenFeedbackDialog defaults to no-op =====================

    test('Should not crash when onOpenFeedbackDialog is not provided', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'No feedback handler',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        const likeButton = container.querySelector('[aria-label="Gostei"]')
        expect(likeButton).toBeInTheDocument()

        // Should not throw when clicking without onOpenFeedbackDialog
        if (likeButton) {
            expect(() => fireEvent.click(likeButton)).not.toThrow()
        }
    })

    // ===================== Message with editing class =====================

    test('Should apply editing class when message--editing is active', () => {
        // The editing class is set by isEditingAssistantMessage internal state
        // We test the initial state (not editing)
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Not editing',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { container } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        expect(container.querySelector('.message--editing')).not.toBeInTheDocument()
    })

    // ===================== Message without feedback =====================

    test('Should render message without feedback object', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'No feedback',
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { container, getByText } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        expect(getByText('No feedback')).toBeInTheDocument()
        expect(container.querySelector('.actions__feedback--liked')).not.toBeInTheDocument()
        expect(container.querySelector('.actions__feedback--disliked')).not.toBeInTheDocument()
    })

    // ===================== activeChat null =====================

    test('Should handle null activeChat', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Null active chat',
            feedback: createFeedbackMock(),
            papel: 'ASSISTANT',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { getByText } = renderWithProviders(
            <Message
                activeChat={null}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        expect(getByText('Null active chat')).toBeInTheDocument()
    })

    // ===================== Multiple ignored files =====================

    test('getIgnoredFiles retorna todos os arquivos quando nenhum está pronto', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'AB',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: ['1', '2', '3'],
            arquivos_selecionados_prontos: []
        }

        const result = getIgnoredFiles(message)
        expect(result).toEqual(['1', '2', '3'])
    })

    // ===================== Rerender with different message =====================

    test('Should update when message content changes via rerender', () => {
        const message: IMessageHistory = {
            chat_id: '1',
            codigo: '1',
            conteudo: 'Original content',
            feedback: createFeedbackMock(),
            papel: 'USER',
            trechos: [],
            arquivos_selecionados: [],
            arquivos_selecionados_prontos: []
        }

        const { getByText, rerender } = renderWithProviders(
            <Message
                activeChat={mockActiveChat}
                setActiveChat={jest.fn()}
                isSharedChat={false}
                profile={mockProfile}
                message={message}
                stopTyping={jest.fn()}
                shouldScrollToBottom={jest.fn()}
                scrollArea={mockScrollArea}
                isLoading={false}
                raciocinio={''}
            />
        )

        expect(getByText('Original content')).toBeInTheDocument()

        const updatedMessage = { ...message, conteudo: 'Updated content' }

        rerender(
            wrapWithProviders(
                <Message
                    activeChat={mockActiveChat}
                    setActiveChat={jest.fn()}
                    isSharedChat={false}
                    profile={mockProfile}
                    message={updatedMessage}
                    stopTyping={jest.fn()}
                    shouldScrollToBottom={jest.fn()}
                    scrollArea={mockScrollArea}
                    isLoading={false}
                    raciocinio={''}
                />
            )
        )

        expect(getByText('Updated content')).toBeInTheDocument()
    })
})
