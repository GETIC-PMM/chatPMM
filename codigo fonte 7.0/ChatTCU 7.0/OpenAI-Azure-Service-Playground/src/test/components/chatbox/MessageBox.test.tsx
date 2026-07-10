import React from 'react'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import MessageBox from '../../../components/chat-box/MessageBox'
import { IChat, IMessageHistory } from '../../../infrastructure/utils/types'
import { IUserInfo } from '../../../hooks/useUserInfo'

// Mock components
jest.mock('../../../components/panel/Panel', () => {
    return function MockPanel() {
        return <div data-testid='panel'>Panel Component</div>
    }
})

jest.mock('../../../components/chat-box/message/Message', () => {
    return function MockMessage() {
        return <div data-testid='message'>Message Component</div>
    }
})

jest.mock('../../../components/dots-loader/DotsLoader', () => {
    return function MockDotsLoader() {
        return <div data-testid='dots-loader'>Loading...</div>
    }
})

jest.mock('../../../components/operator/if', () => {
    return function MockIf({ test, children }: { test: boolean; children: React.ReactNode }) {
        return test ? <>{children}</> : null
    }
})

const mockProfile: IUserInfo = {
    login: 'testuser',
    name: 'Test User',
    initialLetters: 'TU',
    perfilDev: true,
    perfilPreview: false,
    perfilDevOrPreview: true,
    perfilDashboard: false
}

const mockMessage: IMessageHistory = {
    codigo: '1',
    papel: 'USER',
    conteudo: 'Test message',
    raciocinio: 'Test reasoning'
}

const mockChat: IChat = {
    id: 'chat-1',
    titulo: 'Test Chat',
    usuario: 'testuser',
    mensagens: [mockMessage],
    apagado: false,
    fixado: false,
    arquivado: false,
    deleting: false,
    editing: false,
    data_criacao: new Date(),
    data_ultima_iteracao: new Date(),
    temp_chat_id: 'temp-1',
    isLoading: false,
    isStreamActive: false,
    numWords: 10,
    trechos: [],
    arquivos_busca: '',
    especialista_utilizado: null,
    modelo_selecionado: null,
    shared: false
}

const defaultProps = {
    isSharedChat: false,
    scrollArea: React.createRef<HTMLDivElement>(),
    chat: mockChat,
    setChat: jest.fn(),
    submitChatMessage: jest.fn(),
    profile: mockProfile,
    stopTyping: jest.fn(),
    shouldScrollToBottom: jest.fn(),
    handleStartShareChat: jest.fn()
}

// Mock scrollTo method
const mockScrollTo = jest.fn()
Object.defineProperty(HTMLElement.prototype, 'scrollTo', {
    configurable: true,
    value: mockScrollTo
})

const queryClient = new QueryClient({
    defaultOptions: {
        queries: { retry: false },
        mutations: { retry: false }
    }
})

const renderWithQueryClient = (ui: React.ReactElement) =>
    render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>)

describe('MessageBox Component', () => {
    beforeEach(() => {
        jest.clearAllMocks()
        jest.useFakeTimers()
        document.querySelector = jest.fn()

        // Mock scroll properties
        Object.defineProperty(HTMLElement.prototype, 'scrollHeight', {
            configurable: true,
            value: 1000
        })
        Object.defineProperty(HTMLElement.prototype, 'scrollTop', {
            configurable: true,
            value: 900
        })
        Object.defineProperty(HTMLElement.prototype, 'clientHeight', {
            configurable: true,
            value: 100
        })
    })

    afterEach(() => {
        jest.useRealTimers()
    })

    it('should handle arrow click and scroll to bottom', async () => {
        document.querySelector = jest.fn().mockReturnValue(null)

        const scrollAreaRef = React.createRef<HTMLDivElement>()
        const props = {
            ...defaultProps,
            scrollArea: scrollAreaRef,
            chat: { ...mockChat, mensagens: [mockMessage] }
        }

        const mockScrollElement = {
            scrollHeight: 1000,
            scrollTop: 500,
            clientHeight: 100,
            scrollTo: mockScrollTo,
            addEventListener: jest.fn(),
            removeEventListener: jest.fn()
        }

        Object.defineProperty(scrollAreaRef, 'current', {
            value: mockScrollElement,
            writable: true
        })

        renderWithQueryClient(<MessageBox {...props} />)
        const scrollButton = screen.getByLabelText('add')
        fireEvent.click(scrollButton)

        // Verify scrollTo was called with correct parameters
        expect(mockScrollTo).toHaveBeenCalledWith({
            top: 1000,
            behavior: 'smooth'
        })

        // Fast-forward the setTimeout
        jest.advanceTimersByTime(100)

        await waitFor(() => {
            expect(mockScrollTo).toHaveBeenCalled()
        })
    })

    it('should not handle scroll when scrollArea ref is null', () => {
        const scrollAreaRef = React.createRef<HTMLDivElement>()
        const props = { ...defaultProps, scrollArea: scrollAreaRef }

        // Keep ref.current as null
        Object.defineProperty(scrollAreaRef, 'current', {
            value: null,
            writable: true
        })

        renderWithQueryClient(<MessageBox {...props} />)

        // No scroll handler should be registered when ref is null
        expect(document.querySelector).not.toHaveBeenCalled()
    })

    it('should not handle scroll when chat is null', () => {
        const scrollAreaRef = React.createRef<HTMLDivElement>()
        const props = { ...defaultProps, scrollArea: scrollAreaRef, chat: null }

        const mockScrollElement = {
            scrollHeight: 1000,
            scrollTop: 500,
            clientHeight: 100,
            addEventListener: jest.fn(),
            removeEventListener: jest.fn()
        }

        Object.defineProperty(scrollAreaRef, 'current', {
            value: mockScrollElement,
            writable: true
        })

        renderWithQueryClient(<MessageBox {...props} />)

        // Trigger scroll event
        const scrollHandler = mockScrollElement.addEventListener.mock.calls.find(call => call[0] === 'scroll')?.[1]

        if (scrollHandler) {
            scrollHandler()
        }

        // Should not query for citations when chat is null
        expect(document.querySelector).not.toHaveBeenCalled()
    })
})
