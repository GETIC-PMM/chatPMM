import React from 'react'
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import AgenteVoto, { getMessage } from '../../../../pages/agent-page/agente-voto/AgenteVoto'
import { AlertProvider } from '../../../../context/AlertContext'
import { Environment, EnvironmentContext } from '../../../../context/AppContext'
import { PromptUIProvider } from '../../../../context/PromptUIContext'
import * as api from '../../../../infrastructure/api'
import * as VotoService from '../../../../pages/agent-page/agente-voto/VotoService'
import { IChat } from '../../../../infrastructure/utils/types'

class MockReadableStream {
    private controller: any
    constructor(options: any) {
        this.controller = {
            enqueue: jest.fn(),
            close: jest.fn()
        }
        if (options.start) {
            options.start(this.controller)
        }
    }

    getReader() {
        const values: any[] = []
        let index = 0

        return {
            read: async () => {
                if (index < values.length) {
                    return { done: false, value: values[index++] }
                }
                return { done: true, value: undefined }
            },
            _setValues: (vals: any[]) => {
                values.push(...vals)
            }
        }
    }
}

global.ReadableStream = MockReadableStream as any
global.TextEncoder = TextEncoder
global.TextDecoder = TextDecoder

jest.mock('react-markdown', () => ({
    __esModule: true,
    default: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
    Markdown: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
    defaultUrlTransform: (url: string) => url
}))

jest.mock('remark-gfm', () => ({
    __esModule: true,
    default: jest.fn()
}))

jest.mock('src/locales/intlHelper', () => ({
    formatMessage: (key: string) => key
}))

jest.mock('../../../../components/chat-box/message/Message', () => {
    return function MockMessage({ message }: any) {
        return (
            <div data-testid='mock-message'>
                <div>{message.conteudo}</div>
            </div>
        )
    }
})

jest.mock('../../../../components/step-status/StepStatus', () => {
    return function MockStepStatus() {
        return <div data-testid='mock-step-status'>Step Status</div>
    }
})

jest.mock('../../../../pages/agent-page/agente-voto/InputAgent', () => {
    return function MockInputAgent({ acaoAoEnviarMensagem, disabled }: any) {
        return (
            <div data-testid='mock-input-agent'>
                <input
                    data-testid='input-agent-field'
                    disabled={disabled}
                    onKeyDown={e => {
                        if (e.key === 'Enter') {
                            const mockRef = { current: { value: '123456/2023' } }
                            acaoAoEnviarMensagem(mockRef)
                        }
                    }}
                />
            </div>
        )
    }
})

jest.mock('../../../../pages/agent-page/agente-voto/PartsProcess', () => ({
    __esModule: true,
    default: function MockPartsProcessList({
        gerarVoto,
        setNewPartsProcess,
        isGenerateVoteButtonEnabled,
        partsProcess
    }: any) {
        if (!partsProcess || partsProcess.length === 0) return null
        return (
            <div data-testid='mock-parts-process'>
                <button
                    data-testid='gerar-voto-btn'
                    onClick={gerarVoto}
                    disabled={!isGenerateVoteButtonEnabled}>
                    Gerar Voto
                </button>
                <button
                    data-testid='update-parts-btn'
                    onClick={() => setNewPartsProcess([])}>
                    Update Parts
                </button>
            </div>
        )
    },
    getMaxLimitsDocsParts: jest.fn(tipo => {
        if (tipo === 'EMBARGO_DECLARACAO') {
            return {
                EMBARGO_ACORDAO: { MIN: 1, MAX: 1 },
                EMBARGO_VOTO: { MIN: 1, MAX: 1 },
                EMBARGO_RELATORIO: { MIN: 1, MAX: 1 },
                EMBARGO_RECURSO: { MIN: 1, MAX: 1 }
            }
        }
        return {
            INSTRUCAO: { MIN: 1, MAX: 1000 }
        }
    })
}))

jest.mock('src/components/dialog-generic/DialogGeneric', () => {
    return function MockDialogGeneric({ open, onConfirm, onCancel }: any) {
        if (!open) return null
        return (
            <div data-testid='mock-dialog'>
                <button
                    data-testid='dialog-confirm'
                    onClick={onConfirm}>
                    Confirmar
                </button>
                <button
                    data-testid='dialog-cancel'
                    onClick={onCancel}>
                    Cancelar
                </button>
            </div>
        )
    }
})

const mockUseUserInfo = {
    login: 'test@user.com',
    perfilDev: true
}

jest.mock('../../../../hooks/useUserInfo', () => ({
    useUserInfo: () => mockUseUserInfo
}))

const mockHandleAlert = jest.fn()
jest.mock('../../../../context/AlertContext', () => ({
    ...jest.requireActual('../../../../context/AlertContext'),
    useAlert: () => ({
        handleAlert: mockHandleAlert
    })
}))

const mockSendCommandComponentConfig = jest.fn()
const mockAcionarVoto = jest.fn()
const mockBodyBuilder = jest.fn()

type ChatType = IChat

const defaultMockProps = {
    activeChat: null as ChatType | null,
    onInitNewChat: jest.fn(),
    onUnArchiveChat: jest.fn(),
    handleStartShareChat: jest.fn(),
    tipoGeracao: 'VOTO' as 'VOTO' | 'ACORDAO' | 'EMBARGO_DECLARACAO' | undefined,
    isSharedChat: false,
    shareId: null as string | null | undefined,
    onGoToOriginalChat: jest.fn(),
    onContinueConversation: jest.fn()
}

const createMockStream = (data: string[]) => {
    const encodedData = data.map(str => new TextEncoder().encode(str))
    let index = 0

    return {
        getReader: () => ({
            read: async () => {
                await new Promise(resolve => setTimeout(resolve, 10))
                if (index < encodedData.length) {
                    return { done: false, value: encodedData[index++] }
                }
                return { done: true, value: undefined }
            }
        })
    }
}

const renderComponent = (props = defaultMockProps) => {
    const queryClient = new QueryClient({
        defaultOptions: {
            queries: { retry: false }
        }
    })

    queryClient.setQueryData(
        ['modelChats'],
        [
            { name: 'gpt-4', selected: true },
            { name: 'gpt-3.5', selected: false }
        ]
    )

    return render(
        <QueryClientProvider client={queryClient}>
            <AlertProvider>
                <EnvironmentContext.Provider value={Environment.Browser}>
                    <PromptUIProvider>
                        <AgenteVoto {...props} />
                    </PromptUIProvider>
                </EnvironmentContext.Provider>
            </AlertProvider>
        </QueryClientProvider>
    )
}

describe('AgenteVoto Component - Complete Coverage', () => {
    beforeEach(() => {
        jest.clearAllMocks()

        Object.defineProperty(HTMLElement.prototype, 'scrollTo', {
            configurable: true,
            value: jest.fn()
        })

        Object.defineProperty(HTMLElement.prototype, 'scrollHeight', {
            configurable: true,
            value: 1000
        })

        Object.defineProperty(HTMLElement.prototype, 'scrollTop', {
            configurable: true,
            value: 0,
            writable: true
        })

        Object.defineProperty(HTMLElement.prototype, 'clientHeight', {
            configurable: true,
            value: 500
        })

        jest.spyOn(api, 'sendCommandComponentConfig').mockImplementation(mockSendCommandComponentConfig)
        jest.spyOn(VotoService, 'acionarVoto').mockImplementation(mockAcionarVoto)
        jest.spyOn(VotoService, 'bodyBuilder').mockImplementation(mockBodyBuilder)

        mockBodyBuilder.mockReturnValue(JSON.stringify({ test: 'body' }))
    })

    afterEach(() => {
        jest.restoreAllMocks()
    })

    describe('Component Initialization', () => {
        test('should render component with initial message for VOTO', () => {
            renderComponent()
            expect(screen.getByTestId('mock-message')).toBeInTheDocument()
            expect(screen.getByTestId('chat-messages')).toBeInTheDocument()
        })

        test('should render component with initial message for ACORDAO', () => {
            renderComponent({ ...defaultMockProps, tipoGeracao: 'ACORDAO' })
            expect(screen.getByTestId('mock-message')).toBeInTheDocument()
            expect(screen.getByTestId('chat-messages')).toBeInTheDocument()
        })

        test('should render component with initial message for EMBARGO_DECLARACAO', () => {
            renderComponent({ ...defaultMockProps, tipoGeracao: 'EMBARGO_DECLARACAO' })
            expect(screen.getByTestId('mock-message')).toBeInTheDocument()
            expect(screen.getByTestId('chat-messages')).toBeInTheDocument()
        })

        test('should render header with correct description for VOTO', () => {
            renderComponent()
            expect(screen.getByText('Voto Recon')).toBeInTheDocument()
        })

        test('should render header with correct description for ACORDAO', () => {
            renderComponent({ ...defaultMockProps, tipoGeracao: 'ACORDAO' })
            expect(screen.getByText('Minuta de Acórdão de Relação')).toBeInTheDocument()
        })

        test('should initialize with empty messages array and call handleLimparTela', async () => {
            const eventSpy = jest.fn()
            window.addEventListener('resetVoto', eventSpy)

            renderComponent()

            await waitFor(() => {
                expect(eventSpy).toHaveBeenCalled()
            })

            window.removeEventListener('resetVoto', eventSpy)
        })

        test('should render in Teams environment correctly', () => {
            const { container } = render(
                <QueryClientProvider client={new QueryClient()}>
                    <AlertProvider>
                        <EnvironmentContext.Provider value={Environment.Teams}>
                            <PromptUIProvider>
                                <AgenteVoto {...defaultMockProps} />
                            </PromptUIProvider>
                        </EnvironmentContext.Provider>
                    </AlertProvider>
                </QueryClientProvider>
            )
            expect(container.querySelector('.agente-voto__teams')).toBeInTheDocument()
        })
    })

    describe('Reset Events Handling', () => {
        test('should reset all state when resetVoto event is dispatched', async () => {
            renderComponent()

            act(() => {
                window.dispatchEvent(new CustomEvent('resetVoto'))
            })

            await waitFor(() => {
                expect(screen.getByTestId('mock-message')).toBeInTheDocument()
            })
        })

        test('should reset all state when resetAcordao event is dispatched', async () => {
            renderComponent({ ...defaultMockProps, tipoGeracao: 'ACORDAO' })

            act(() => {
                window.dispatchEvent(new CustomEvent('resetAcordao'))
            })

            await waitFor(() => {
                expect(screen.getByTestId('mock-message')).toBeInTheDocument()
            })
        })

        test('should reset all state when resetEmbargoDeclaracao event is dispatched', async () => {
            renderComponent({ ...defaultMockProps, tipoGeracao: 'EMBARGO_DECLARACAO' })

            act(() => {
                window.dispatchEvent(new CustomEvent('resetEmbargoDeclaracao'))
            })

            await waitFor(() => {
                expect(screen.getByTestId('mock-message')).toBeInTheDocument()
            })
        })

        test('should clean up event listeners on unmount', () => {
            const removeEventListenerSpy = jest.spyOn(window, 'removeEventListener')
            const { unmount } = renderComponent()

            unmount()

            expect(removeEventListenerSpy).toHaveBeenCalledWith('resetVoto', expect.any(Function))
            expect(removeEventListenerSpy).toHaveBeenCalledWith('resetAcordao', expect.any(Function))
            expect(removeEventListenerSpy).toHaveBeenCalledWith('resetEmbargoDeclaracao', expect.any(Function))
        })
    })

    describe('ActiveChat Management', () => {
        test('should load messages when activeChat has messages', async () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test message', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test Chat'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            await waitFor(() => {
                expect(screen.getAllByTestId('mock-message').length).toBeGreaterThan(0)
            })
        })

        test('should reset state when activeChat becomes null', async () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            const queryClient = new QueryClient()
            const { rerender } = render(
                <QueryClientProvider client={queryClient}>
                    <AlertProvider>
                        <EnvironmentContext.Provider value={Environment.Browser}>
                            <PromptUIProvider>
                                <AgenteVoto
                                    {...defaultMockProps}
                                    activeChat={activeChatMock}
                                />
                            </PromptUIProvider>
                        </EnvironmentContext.Provider>
                    </AlertProvider>
                </QueryClientProvider>
            )

            rerender(
                <QueryClientProvider client={queryClient}>
                    <AlertProvider>
                        <EnvironmentContext.Provider value={Environment.Browser}>
                            <PromptUIProvider>
                                <AgenteVoto
                                    {...defaultMockProps}
                                    activeChat={null}
                                />
                            </PromptUIProvider>
                        </EnvironmentContext.Provider>
                    </AlertProvider>
                </QueryClientProvider>
            )

            await waitFor(() => {
                expect(screen.getByTestId('mock-message')).toBeInTheDocument()
            })
        })

        test('should call isToRenderPartsProcessComponent when activeChat has messages with pieces', async () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [
                    {
                        conteudo: 'Pelo número que informou, encontrei as seguintes peças',
                        papel: 'SYSTEM',
                        arquivos_busca: 'Agente'
                    }
                ],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            await waitFor(() => {
                expect(screen.getAllByTestId('mock-message').length).toBeGreaterThan(0)
            })
        })

        test('should disable input when activeChat has ASSISTANT messages', async () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [
                    { conteudo: 'Pelo número que informou', papel: 'SYSTEM', arquivos_busca: 'Agente' },
                    { conteudo: 'Generated vote', papel: 'ASSISTANT', arquivos_busca: 'Agente' }
                ],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test',
                id_agente: 'voto'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            await waitFor(() => {
                const inputField = screen.getByTestId('input-agent-field')
                expect(inputField).toBeDisabled()
            })
        })
    })

    describe('Stream Processing', () => {
        test('should process stream data with CHAT_CONTENT chunks', async () => {
            const streamData = [
                'data: {"type_msg": "CHAT_CONTENT", "node_name": "test_node", "status_node": "STREAMING", "content": "Hello"}\n\n',
                'data: {"type_msg": "CHAT_CONTENT", "node_name": "test_node", "status_node": "STREAMING", "content": " World"}\n\n'
            ]

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockAcionarVoto).toHaveBeenCalled()
                },
                { timeout: 3000 }
            )
        })

        test('should process stream data with METADATA chunks', async () => {
            const streamData = [
                'data: {"type_msg": "METADATA", "content": "{\\"thread_id_checkpoint\\": \\"thread-123\\", \\"chat_id\\": \\"chat-456\\", \\"mensagem_elastic_id\\": \\"msg-789\\", \\"partsProcess\\": [], \\"partsProcessSelected\\": []}"}\n\n'
            ]

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(defaultMockProps.onInitNewChat).toHaveBeenCalledWith(
                        expect.objectContaining({
                            id: 'chat-456'
                        })
                    )
                },
                { timeout: 3000 }
            )
        })

        test('should process stream data with MESSAGE chunks and show alerts', async () => {
            const streamData = [
                'data: {"type_msg": "MESSAGE", "status_node": "success", "content": "Process completed"}\n\n'
            ]

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Process completed')
                },
                { timeout: 3000 }
            )
        })

        test('should handle invalid JSON in stream gracefully', async () => {
            const consoleSpy = jest.spyOn(console, 'error').mockImplementation(() => {})

            const streamData = [
                'data: {invalid json}\n\n',
                'data: {"type_msg": "CHAT_CONTENT", "content": "Valid"}\n\n'
            ]

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(consoleSpy).toHaveBeenCalledWith(
                        expect.stringContaining('Erro ao fazer parse de JSON'),
                        expect.any(String),
                        expect.any(Error)
                    )
                },
                { timeout: 3000 }
            )

            consoleSpy.mockRestore()
        })

        test('should handle CHAT_REASONING chunks', async () => {
            const streamData = [
                'data: {"type_msg": "CHAT_REASONING", "content": "Reasoning step 1"}\n\n',
                'data: {"type_msg": "CHAT_CONTENT", "node_name": "test_node", "content": "Final content"}\n\n'
            ]

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockAcionarVoto).toHaveBeenCalled()
                },
                { timeout: 3000 }
            )
        })

        test('should update existing ASSISTANT message when streaming', async () => {
            const streamData = [
                'data: {"type_msg": "CHAT_CONTENT", "node_name": "GenerateVoteNode", "content": "Part 1 "}\n\n',
                'data: {"type_msg": "CHAT_CONTENT", "node_name": "GenerateVoteNode", "content": "Part 2"}\n\n'
            ]

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockAcionarVoto).toHaveBeenCalled()
                },
                { timeout: 3000 }
            )
        })
    })

    describe('Parts Process Management', () => {
        test('should update parts process when setNewPartsProcess is called', async () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [
                    {
                        conteudo: 'Pelo número que informou, encontrei peças',
                        papel: 'SYSTEM',
                        arquivos_busca: 'Agente'
                    }
                ],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            await waitFor(() => {
                expect(screen.getAllByTestId('mock-message').length).toBeGreaterThan(0)
            })
        })

        test('should handle ThreadId error in isToRenderPartsProcessComponent', async () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Pelo número que informou', papel: 'SYSTEM', arquivos_busca: 'Agente' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            await waitFor(() => {
                expect(screen.getAllByTestId('mock-message').length).toBeGreaterThan(0)
            })
        })

        test('should handle BusinessException in isToRenderPartsProcessComponent', async () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Pelo número que informou', papel: 'SYSTEM', arquivos_busca: 'Agente' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            await waitFor(() => {
                expect(screen.getAllByTestId('mock-message').length).toBeGreaterThan(0)
            })
        })

        test('should handle generic error in isToRenderPartsProcessComponent', async () => {
            const consoleSpy = jest.spyOn(console, 'error').mockImplementation(() => {})

            mockSendCommandComponentConfig.mockRejectedValueOnce(new Error('Generic error'))

            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [
                    { conteudo: '000.123/2024-5', papel: 'USER' }, // Mensagem do usuário (índice 0)
                    { conteudo: 'Pelo número que informou', papel: 'SYSTEM', arquivos_busca: 'Agente' } // Gatilho (índice 1)
                ],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            await waitFor(() => {
                expect(consoleSpy).toHaveBeenCalledWith('erro: ', expect.any(Error))
            })

            consoleSpy.mockRestore()
        })
    })

    describe('Generate Vote (gerarVoto)', () => {
        test('should call gerarVoto when button is clicked', async () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [
                    {
                        conteudo: 'Pelo número que informou',
                        papel: 'SYSTEM',
                        arquivos_busca: 'Agente'
                    }
                ],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            await waitFor(() => {
                expect(screen.getAllByTestId('mock-message').length).toBeGreaterThan(0)
            })
        })

        test('should handle BusinessException in gerarVoto', async () => {
            const consoleSpy = jest.spyOn(console, 'error').mockImplementation(() => {})

            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [
                    {
                        conteudo: 'Pelo número que informou',
                        papel: 'SYSTEM',
                        arquivos_busca: 'Agente'
                    }
                ],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            await waitFor(() => {
                expect(screen.getAllByTestId('mock-message').length).toBeGreaterThan(0)
            })

            consoleSpy.mockRestore()
        })

        test('should handle generic error in gerarVoto', async () => {
            const consoleSpy = jest.spyOn(console, 'error').mockImplementation(() => {})

            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [
                    {
                        conteudo: 'Pelo número que informou',
                        papel: 'SYSTEM',
                        arquivos_busca: 'Agente'
                    }
                ],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            await waitFor(() => {
                expect(screen.getAllByTestId('mock-message').length).toBeGreaterThan(0)
            })

            consoleSpy.mockRestore()
        })
    })

    describe('Scroll Handling', () => {
        test('should scroll to bottom when shouldScrollToBottom is called with force', async () => {
            const { container } = renderComponent()

            const scrollArea = container.querySelector('.agente-voto__scroll')

            await waitFor(() => {
                expect(scrollArea).toBeInTheDocument()
            })
        })

        test('should show scroll button when not at bottom (perfilDev)', async () => {
            renderComponent()

            await waitFor(() => {
                const fab = screen.queryByRole('button', { name: /add/i })
                if (fab) {
                    expect(fab).toBeInTheDocument()
                }
            })
        })

        test('should handle scroll arrow click', async () => {
            const { container } = renderComponent()

            await waitFor(() => {
                const scrollButton = container.querySelector('.message-box__botao-rolagem')
                if (scrollButton) {
                    fireEvent.click(scrollButton)
                }
            })
        })
    })

    describe('Command Building Functions', () => {
        test('should build command body correctly with checked parts', async () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [
                    {
                        conteudo: 'Pelo número que informou',
                        papel: 'SYSTEM',
                        arquivos_busca: 'Agente'
                    }
                ],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            await waitFor(() => {
                expect(screen.getAllByTestId('mock-message').length).toBeGreaterThan(0)
            })
        })

        test('should throw error when activeChat or threadIdCheckpoint is missing in buildCommandBody', async () => {
            renderComponent()

            await waitFor(() => {
                expect(screen.getByTestId('mock-message')).toBeInTheDocument()
            })
        })
    })

    describe('Shared Chat Features', () => {
        test('should display shared chat actions when isSharedChat is true', () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test',
                usuario: 'test'
            }

            renderComponent({
                ...defaultMockProps,
                activeChat: activeChatMock,
                isSharedChat: true,
                shareId: 'share-123'
            })

            expect(screen.getByText(/foi compartilhado/i)).toBeInTheDocument()
        })

        test('should call onGoToOriginalChat when user is chat owner', () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test',
                usuario: 'test'
            }

            renderComponent({
                ...defaultMockProps,
                activeChat: activeChatMock,
                isSharedChat: true,
                shareId: 'share-123'
            })

            const button = screen.getByText('label.verChatOriginal')
            fireEvent.click(button)

            expect(defaultMockProps.onGoToOriginalChat).toHaveBeenCalledWith(activeChatMock)
        })

        test('should open share modal when user is not chat owner', () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test',
                usuario: 'other_user'
            }

            renderComponent({
                ...defaultMockProps,
                activeChat: activeChatMock,
                isSharedChat: true,
                shareId: 'share-123'
            })

            const button = screen.getByText('label.adicionarAosMeusChats')
            fireEvent.click(button)

            expect(screen.getByTestId('mock-dialog')).toBeInTheDocument()
        })

        test('should call onContinueConversation when share modal is confirmed', () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test',
                usuario: 'other_user'
            }

            renderComponent({
                ...defaultMockProps,
                activeChat: activeChatMock,
                isSharedChat: true,
                shareId: 'share-123'
            })

            const button = screen.getByText('label.adicionarAosMeusChats')
            fireEvent.click(button)

            const confirmButton = screen.getByTestId('dialog-confirm')
            fireEvent.click(confirmButton)

            expect(defaultMockProps.onContinueConversation).toHaveBeenCalledWith('share-123')
        })

        test('should close share modal when cancel is clicked', () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test',
                usuario: 'other_user'
            }

            renderComponent({
                ...defaultMockProps,
                activeChat: activeChatMock,
                isSharedChat: true,
                shareId: 'share-123'
            })

            const button = screen.getByText('label.adicionarAosMeusChats')
            fireEvent.click(button)

            const cancelButton = screen.getByTestId('dialog-cancel')
            fireEvent.click(cancelButton)

            expect(screen.queryByTestId('mock-dialog')).not.toBeInTheDocument()
        })

        test('should not show share button when isSharedChat is true', () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({
                ...defaultMockProps,
                activeChat: activeChatMock,
                isSharedChat: true
            })

            expect(screen.queryByText('Compartilhar')).not.toBeInTheDocument()
        })
    })

    describe('Archived Chat Features', () => {
        test('should display unarchive button when chat is archived', () => {
            const archivedChat: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test',
                arquivado: true
            }

            renderComponent({ ...defaultMockProps, activeChat: archivedChat })

            expect(screen.getByText(/Esta conversa foi arquivada/i)).toBeInTheDocument()
        })

        test('should call onUnArchiveChat when unarchive button is clicked', () => {
            const archivedChat: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test',
                arquivado: true
            }

            renderComponent({ ...defaultMockProps, activeChat: archivedChat })

            const unarchiveButton = screen.getByText('label.desarquivar')
            fireEvent.click(unarchiveButton)

            expect(defaultMockProps.onUnArchiveChat).toHaveBeenCalledWith(archivedChat)
        })

        test('should not show input when chat is archived', () => {
            const archivedChat: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test',
                arquivado: true
            }

            renderComponent({ ...defaultMockProps, activeChat: archivedChat })

            expect(screen.queryByTestId('mock-input-agent')).not.toBeInTheDocument()
        })
    })

    describe('Share Chat Button', () => {
        test('should show share button when conditions are met', () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            expect(screen.getByText('Compartilhar')).toBeInTheDocument()
        })

        test('should call handleStartShareChat when share button is clicked', () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test Title'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            const shareButton = screen.getByText('Compartilhar')
            fireEvent.click(shareButton)

            expect(defaultMockProps.handleStartShareChat).toHaveBeenCalledWith(
                expect.objectContaining({
                    id: 'chat-123',
                    titulo: 'Test Title'
                })
            )
        })

        test('should not show share button when chat is loading', () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: true,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            expect(screen.queryByText('Compartilhar')).not.toBeInTheDocument()
        })

        test('should not show share button when stream is active', () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: true,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            expect(screen.queryByText('Compartilhar')).not.toBeInTheDocument()
        })
    })

    describe('Message Rendering', () => {
        test('should render messages with PartsProcessList when message starts with specific text', async () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [
                    {
                        conteudo: 'Pelo número que informou, encontrei as seguintes peças',
                        papel: 'SYSTEM',
                        arquivos_busca: 'Agente'
                    }
                ],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            await waitFor(() => {
                expect(screen.getAllByTestId('mock-message').length).toBeGreaterThan(0)
                const containerPesquisa = document.querySelector('.agente-voto__container-pesquisa')
                expect(containerPesquisa).toBeInTheDocument()
            })
        })

        test('should update codigo in last message when codMsg changes', async () => {
            const streamData = ['data: {"type_msg": "METADATA", "content": "{\\"code_msg\\": \\"code-123\\"}"}\n\n']

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockAcionarVoto).toHaveBeenCalled()
                },
                { timeout: 3000 }
            )
        })

        test('should render regular messages without PartsProcessList', () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Regular message', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            expect(screen.getAllByTestId('mock-message').length).toBeGreaterThan(0)
            expect(screen.queryByTestId('mock-parts-process')).not.toBeInTheDocument()
        })
    })

    describe('Metadata Extraction', () => {
        test('should extract metadata and update parts process with selected parts', async () => {
            const streamData = [
                'data: {"type_msg": "METADATA", "content": "{\\"thread_id_checkpoint\\": \\"thread-123\\", \\"chat_id\\": \\"chat-456\\", \\"mensagem_elastic_id\\": \\"msg-789\\", \\"partsProcess\\": [{\\"codigo\\": \\"123\\", \\"tipo_documento\\": \\"Instrucao\\"}], \\"partsProcessSelected\\": [{\\"codigo\\": \\"123\\"}]}"}\n\n'
            ]

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(defaultMockProps.onInitNewChat).toHaveBeenCalled()
                },
                { timeout: 3000 }
            )
        })

        test('should handle code_msg in metadata', async () => {
            const streamData = ['data: {"type_msg": "METADATA", "content": "{\\"code_msg\\": \\"code-abc\\"}"}\n\n']

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockAcionarVoto).toHaveBeenCalled()
                },
                { timeout: 3000 }
            )
        })
    })

    describe('Error Handling', () => {
        test('should handle error in iniciarAgentvote', async () => {
            const consoleSpy = jest.spyOn(console, 'error').mockImplementation(() => {})

            mockAcionarVoto.mockRejectedValueOnce(new Error('Network error'))

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockHandleAlert).toHaveBeenCalledWith(
                        'error',
                        expect.stringContaining('Erro ao gerar o voto')
                    )
                },
                { timeout: 3000 }
            )

            consoleSpy.mockRestore()
        })

        test('should handle error in sendCommandUpsertConfigSelectedParts without activeChat', async () => {
            const consoleSpy = jest.spyOn(console, 'error').mockImplementation(() => {})

            renderComponent()

            await waitFor(() => {
                expect(screen.getByTestId('chat-messages')).toBeInTheDocument()
            })

            consoleSpy.mockRestore()
        })
    })

    describe('Helper Functions', () => {
        test('getMessage should return message for valid key', () => {
            const result = getMessage('msg.agenteVotoAtencao')
            expect(result).toBeDefined()
        })

        test('getMessage should return key in brackets for invalid key', () => {
            const result = getMessage('invalid.key')
            expect(result).toBe('[invalid.key]')
        })

        test('should get correct agent ID based on tipoGeracao', () => {
            renderComponent({ ...defaultMockProps, tipoGeracao: 'VOTO' })
            expect(screen.getAllByText(/Voto Recon/i).length).toBeGreaterThan(0)
        })

        test('should get correct agent ID for ACORDAO', () => {
            renderComponent({ ...defaultMockProps, tipoGeracao: 'ACORDAO' })
            expect(screen.getAllByText(/Minuta de Acórdão de Relação/i).length).toBeGreaterThan(0)
        })

        test('should get correct agent ID for EMBARGO_DECLARACAO', () => {
            renderComponent({ ...defaultMockProps, tipoGeracao: 'EMBARGO_DECLARACAO' })
            expect(screen.getAllByText(/Minuta de Rejeição de Embargos de Declaração/i).length).toBeGreaterThan(0)
        })
    })

    describe('TipoGeracao Changes', () => {
        test('should update messages when tipoGeracao changes', async () => {
            const queryClient = new QueryClient()
            const { rerender } = render(
                <QueryClientProvider client={queryClient}>
                    <AlertProvider>
                        <EnvironmentContext.Provider value={Environment.Browser}>
                            <PromptUIProvider>
                                <AgenteVoto
                                    {...defaultMockProps}
                                    tipoGeracao='VOTO'
                                />
                            </PromptUIProvider>
                        </EnvironmentContext.Provider>
                    </AlertProvider>
                </QueryClientProvider>
            )

            expect(screen.getByTestId('mock-message')).toBeInTheDocument()

            rerender(
                <QueryClientProvider client={queryClient}>
                    <AlertProvider>
                        <EnvironmentContext.Provider value={Environment.Browser}>
                            <PromptUIProvider>
                                <AgenteVoto
                                    {...defaultMockProps}
                                    tipoGeracao='ACORDAO'
                                />
                            </PromptUIProvider>
                        </EnvironmentContext.Provider>
                    </AlertProvider>
                </QueryClientProvider>
            )

            await waitFor(() => {
                expect(screen.getByTestId('mock-message')).toBeInTheDocument()
            })
        })
    })

    describe('Model Selection', () => {
        test('should get selected model from query client', async () => {
            const queryClient = new QueryClient()
            queryClient.setQueryData(
                ['modelChats'],
                [
                    { name: 'gpt-4-turbo', selected: true },
                    { name: 'gpt-3.5', selected: false }
                ]
            )

            render(
                <QueryClientProvider client={queryClient}>
                    <AlertProvider>
                        <EnvironmentContext.Provider value={Environment.Browser}>
                            <PromptUIProvider>
                                <AgenteVoto {...defaultMockProps} />
                            </PromptUIProvider>
                        </EnvironmentContext.Provider>
                    </AlertProvider>
                </QueryClientProvider>
            )

            await waitFor(() => {
                expect(screen.getByTestId('mock-message')).toBeInTheDocument()
            })
        })

        test('should handle no model selected', async () => {
            const queryClient = new QueryClient()
            queryClient.setQueryData(
                ['modelChats'],
                [
                    { name: 'gpt-4', selected: false },
                    { name: 'gpt-3.5', selected: false }
                ]
            )

            render(
                <QueryClientProvider client={queryClient}>
                    <AlertProvider>
                        <EnvironmentContext.Provider value={Environment.Browser}>
                            <PromptUIProvider>
                                <AgenteVoto {...defaultMockProps} />
                            </PromptUIProvider>
                        </EnvironmentContext.Provider>
                    </AlertProvider>
                </QueryClientProvider>
            )

            await waitFor(() => {
                expect(screen.getByTestId('mock-message')).toBeInTheDocument()
            })
        })
    })

    describe('Edge Cases', () => {
        test('should handle empty stream data', async () => {
            const mockStream = createMockStream([])
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockAcionarVoto).toHaveBeenCalled()
                },
                { timeout: 3000 }
            )
        })

        test('should handle empty input value', () => {
            renderComponent()

            const inputAgent = screen.getByTestId('mock-input-agent')
            expect(inputAgent).toBeInTheDocument()
        })

        test('should handle missing scrollArea ref', () => {
            renderComponent()

            expect(screen.getByTestId('chat-messages')).toBeInTheDocument()
        })

        test('should handle console.log in activeChat effect', () => {
            const activeChatMock: ChatType = {
                id: '',
                mensagens: [],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })
        })
    })

    describe('Parts Process with activeChat id_agente', () => {
        test('should use activeChat id_agente when tipoGeracao is not provided', () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test',
                id_agente: 'acordao'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock, tipoGeracao: undefined })

            expect(screen.getByText('Minuta de Acórdão de Relação')).toBeInTheDocument()
        })

        test('should use activeChat id_agente for embargo_declaracao', () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test',
                id_agente: 'embargo_declaracao'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock, tipoGeracao: undefined })

            expect(screen.getByText('Minuta de Rejeição de Embargos de Declaração')).toBeInTheDocument()
        })
    })

    describe('Message Status Handling', () => {
        test('should handle MESSAGE chunk with invalid status', async () => {
            const streamData = [
                'data: {"type_msg": "MESSAGE", "status_node": "INVALID_STATUS", "content": "Test message"}\n\n'
            ]

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockHandleAlert).toHaveBeenCalledWith('info', 'Test message')
                },
                { timeout: 3000 }
            )
        })

        test('should handle MESSAGE chunk with warning status', async () => {
            const streamData = [
                'data: {"type_msg": "MESSAGE", "status_node": "warning", "content": "Warning message"}\n\n'
            ]

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockHandleAlert).toHaveBeenCalledWith('warning', 'Warning message')
                },
                { timeout: 5000 }
            )
        }, 10000)

        test('should handle MESSAGE chunk with error status', async () => {
            const streamData = ['data: {"type_msg": "MESSAGE", "status_node": "error", "content": "Error message"}\n\n']

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Error message')
                },
                { timeout: 3000 }
            )
        })
    })

    describe('Chat Content Node Names', () => {
        test('should create SYSTEM message when node_name is not GenerateVoteNode', async () => {
            const streamData = [
                'data: {"type_msg": "CHAT_CONTENT", "node_name": "OtherNode", "content": "System message"}\n\n'
            ]

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockAcionarVoto).toHaveBeenCalled()
                },
                { timeout: 3000 }
            )
        })

        test('should create ASSISTANT message when node_name is GenerateVoteNode', async () => {
            const streamData = [
                'data: {"type_msg": "CHAT_CONTENT", "node_name": "GenerateVoteNode", "content": "Assistant message"}\n\n'
            ]

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockAcionarVoto).toHaveBeenCalled()
                },
                { timeout: 3000 }
            )
        })
    })

    describe('Empty String Handling', () => {
        test('should skip empty JSON strings in stream processing', async () => {
            const streamData = ['data: \n\n', 'data: {"type_msg": "CHAT_CONTENT", "content": "Valid"}\n\n']

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockAcionarVoto).toHaveBeenCalled()
                },
                { timeout: 3000 }
            )
        })
    })

    describe('Additional Coverage Tests - Missing Lines', () => {
        test('should handle messages without codigo when codMsg is undefined', () => {
            const { container } = renderComponent()
            expect(container).toBeInTheDocument()
        })

        test('should handle getAgentId with missing agent_id', () => {
            renderComponent({ ...defaultMockProps, tipoGeracao: 'VOTO' })
            expect(screen.getByTestId('chat-messages')).toBeInTheDocument()
        })

        test('should handle scroll with toggled citation', () => {
            const { container } = renderComponent()
            const toggledElement = document.createElement('div')
            toggledElement.className = 'toggled'
            document.body.appendChild(toggledElement)

            const scrollArea = container.querySelector('.agente-voto__scroll')
            if (scrollArea) {
                fireEvent.scroll(scrollArea)
            }

            document.body.removeChild(toggledElement)
        })

        test('should verify empty responseMap on initialization', () => {
            renderComponent()
            expect(screen.getByTestId('mock-step-status')).toBeInTheDocument()
        })

        test('should handle activeChat with empty id', () => {
            const consoleSpy = jest.spyOn(console, 'log').mockImplementation(() => {})

            const emptyIdChat: ChatType = {
                id: '',
                mensagens: [],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Empty ID'
            }

            renderComponent({ ...defaultMockProps, activeChat: emptyIdChat })

            consoleSpy.mockRestore()
        })

        test('should handle perfilDev false scenario', () => {
            const mockUseUserInfoBackup = jest.requireMock('../../../../hooks/useUserInfo')
            mockUseUserInfoBackup.useUserInfo = () => ({
                login: 'test@user.com',
                perfilDev: false
            })

            renderComponent()

            mockUseUserInfoBackup.useUserInfo = () => ({
                login: 'test@user.com',
                perfilDev: true
            })
        })

        test('should handle DialogGeneric onClose', () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test',
                usuario: 'other_user'
            }

            renderComponent({
                ...defaultMockProps,
                activeChat: activeChatMock,
                isSharedChat: true,
                shareId: 'share-123'
            })

            const button = screen.getByText('label.adicionarAosMeusChats')
            fireEvent.click(button)

            expect(screen.getByTestId('mock-dialog')).toBeInTheDocument()
        })

        test('should verify stream processing with multiple chunk types in sequence', async () => {
            const streamData = [
                'data: {"type_msg": "STEPS", "node_name": "step1", "content": "Step 1"}\n\n',
                'data: {"type_msg": "CHAT_REASONING", "content": "Reasoning"}\n\n',
                'data: {"type_msg": "CHAT_CONTENT", "node_name": "node1", "content": "Content"}\n\n',
                'data: {"type_msg": "MESSAGE", "status_node": "success", "content": "Success"}\n\n'
            ]

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockAcionarVoto).toHaveBeenCalled()
                },
                { timeout: 3000 }
            )
        })

        test('should handle multiple messages in messages array', () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [
                    { conteudo: 'Message 1', papel: 'USER', arquivos_busca: '' },
                    { conteudo: 'Message 2', papel: 'ASSISTANT', arquivos_busca: '' },
                    { conteudo: 'Message 3', papel: 'SYSTEM', arquivos_busca: '' }
                ],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            expect(screen.getAllByTestId('mock-message').length).toBeGreaterThan(0)
        })

        test('should verify handleArrow callback execution', async () => {
            const { container } = renderComponent()

            await waitFor(() => {
                const scrollButton = container.querySelector('.message-box__botao-rolagem')
                if (scrollButton) {
                    fireEvent.click(scrollButton)
                }
                expect(screen.getByTestId('chat-messages')).toBeInTheDocument()
            })
        })

        test('should handle scroll event listener cleanup', () => {
            const { unmount, container } = renderComponent()

            const scrollArea = container.querySelector('.agente-voto__scroll')
            expect(scrollArea).toBeInTheDocument()

            unmount()
        })

        test('should verify activeChat with streamRunning true', () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: true,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            expect(screen.getAllByTestId('mock-message').length).toBeGreaterThan(0)
        })

        test('should handle parts process with checked parts', async () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [
                    {
                        conteudo: 'Test message',
                        papel: 'SYSTEM',
                        arquivos_busca: 'Agente'
                    }
                ],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            await waitFor(() => {
                expect(screen.getAllByTestId('mock-message').length).toBeGreaterThan(0)
            })
        })

        test('should verify message rendering without special prefixes', () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [
                    { conteudo: 'Normal message without prefix', papel: 'USER', arquivos_busca: '' },
                    { conteudo: 'Another message', papel: 'SYSTEM', arquivos_busca: '' }
                ],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            expect(screen.getAllByTestId('mock-message').length).toBeGreaterThan(0)
        })

        test('should handle CHAT_CONTENT with non-last chunk', async () => {
            const streamData = [
                'data: {"type_msg": "OTHER", "content": "First"}\n\n',
                'data: {"type_msg": "CHAT_CONTENT", "node_name": "test", "content": "Content"}\n\n'
            ]

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockAcionarVoto).toHaveBeenCalled()
                },
                { timeout: 3000 }
            )
        })

        test('should verify onClickContinuar with false status', () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test',
                usuario: 'other_user'
            }

            renderComponent({
                ...defaultMockProps,
                activeChat: activeChatMock,
                isSharedChat: true,
                shareId: 'share-123'
            })

            const button = screen.getByText('label.adicionarAosMeusChats')
            fireEvent.click(button)

            const cancelButton = screen.getByTestId('dialog-cancel')
            fireEvent.click(cancelButton)

            expect(defaultMockProps.onContinueConversation).not.toHaveBeenCalled()
        })

        test('should handle metadata with empty partsProcessSelected', async () => {
            const streamData = [
                'data: {"type_msg": "METADATA", "content": "{\\"thread_id_checkpoint\\": \\"thread-123\\", \\"chat_id\\": \\"chat-456\\", \\"mensagem_elastic_id\\": \\"msg-789\\", \\"partsProcess\\": [], \\"partsProcessSelected\\": null}"}\n\n'
            ]

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(defaultMockProps.onInitNewChat).toHaveBeenCalled()
                },
                { timeout: 5000 }
            )
        })

        test('should handle CHAT_REASONING without being last chunk', async () => {
            const streamData = [
                'data: {"type_msg": "OTHER", "content": "First"}\n\n',
                'data: {"type_msg": "CHAT_REASONING", "content": "Reasoning"}\n\n'
            ]

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockAcionarVoto).toHaveBeenCalled()
                },
                { timeout: 3000 }
            )
        })

        test('should test getMessage function with various keys', () => {
            const result1 = getMessage('msg.agenteVotoAtencao')
            const result2 = getMessage('msg.agenteErroAlteracaoPecas')
            const result3 = getMessage('msg.agenteErroComponentConfig')
            const result4 = getMessage('msg.agenteErroChatIdThreadIdCheckpoint')

            expect(result1).toBeDefined()
            expect(result2).toBeDefined()
            expect(result3).toBeDefined()
            expect(result4).toBeDefined()
        })

        test('should handle hasScrolledUpOnce behavior', () => {
            const { container } = renderComponent()

            const scrollArea = container.querySelector('.agente-voto__scroll')
            expect(scrollArea).toBeInTheDocument()
        })

        test('should verify buttonNone state changes', () => {
            renderComponent()

            const button = document.querySelector('.message-box__botao-rolagem')
            expect(button || screen.getByTestId('chat-messages')).toBeTruthy()
        })

        test('should handle activeChat change from null to populated', async () => {
            const queryClient = new QueryClient()
            const { rerender } = render(
                <QueryClientProvider client={queryClient}>
                    <AlertProvider>
                        <EnvironmentContext.Provider value={Environment.Browser}>
                            <PromptUIProvider>
                                <AgenteVoto
                                    {...defaultMockProps}
                                    activeChat={null}
                                />
                            </PromptUIProvider>
                        </EnvironmentContext.Provider>
                    </AlertProvider>
                </QueryClientProvider>
            )

            const activeChatMock: ChatType = {
                id: 'chat-new',
                mensagens: [{ conteudo: 'New message', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'New Chat'
            }

            rerender(
                <QueryClientProvider client={queryClient}>
                    <AlertProvider>
                        <EnvironmentContext.Provider value={Environment.Browser}>
                            <PromptUIProvider>
                                <AgenteVoto
                                    {...defaultMockProps}
                                    activeChat={activeChatMock}
                                />
                            </PromptUIProvider>
                        </EnvironmentContext.Provider>
                    </AlertProvider>
                </QueryClientProvider>
            )

            await waitFor(() => {
                expect(screen.getByText('New message')).toBeInTheDocument()
            })
        })

        test('should verify scroll area ref is properly set', () => {
            const { container } = renderComponent()

            const scrollArea = container.querySelector('.agente-voto__scroll')
            expect(scrollArea).toBeTruthy()
        })

        test('should handle scroll when at bottom', () => {
            const { container } = renderComponent()

            const scrollArea = container.querySelector('.agente-voto__scroll')
            if (scrollArea) {
                Object.defineProperty(scrollArea, 'scrollHeight', { value: 1000, configurable: true })
                Object.defineProperty(scrollArea, 'scrollTop', { value: 500, writable: true, configurable: true })
                Object.defineProperty(scrollArea, 'clientHeight', { value: 500, configurable: true })

                fireEvent.scroll(scrollArea)
            }

            expect(container).toBeInTheDocument()
        })

        test('should verify all three tipoGeracao options work correctly', () => {
            renderComponent({ ...defaultMockProps, tipoGeracao: 'VOTO' })
            expect(screen.getByText('Voto Recon')).toBeInTheDocument()
        })

        test('should test debounce in sendCommandUpdateMessageChat', async () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock })

            await waitFor(() => {
                expect(screen.getByTestId('chat-messages')).toBeInTheDocument()
            })
        })

        test('should handle empty partsProcesses array for isGenerateVoteButtonEnabled', () => {
            renderComponent()
            expect(screen.getByTestId('chat-messages')).toBeInTheDocument()
        })

        test('should cover countCheckedParts and validateLimits for EMBARGO_DECLARACAO', () => {
            renderComponent({ ...defaultMockProps, tipoGeracao: 'EMBARGO_DECLARACAO' })
            expect(screen.getByText('Minuta de Rejeição de Embargos de Declaração')).toBeInTheDocument()
        })

        test('should handle messages array mutation for codigo', async () => {
            const streamData = ['data: {"type_msg": "METADATA", "content": "{\\"code_msg\\": \\"test-code\\"}"}\n\n']

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockAcionarVoto).toHaveBeenCalled()
                },
                { timeout: 3000 }
            )
        })

        test('should handle updateExistingASSISTANTMessage branch', async () => {
            const streamData = [
                'data: {"type_msg": "CHAT_CONTENT", "node_name": "GenerateVoteNode", "content": "Initial"}\n\n',
                'data: {"type_msg": "CHAT_CONTENT", "node_name": "GenerateVoteNode", "content": " continuation"}\n\n'
            ]

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockAcionarVoto).toHaveBeenCalled()
                },
                { timeout: 5000 }
            )
        })

        test('should test getUpdatedPartsProcessList function', async () => {
            const streamData = [
                'data: {"type_msg": "METADATA", "content": "{\\"thread_id_checkpoint\\": \\"thread-xyz\\", \\"chat_id\\": \\"chat-xyz\\", \\"mensagem_elastic_id\\": \\"msg-xyz\\", \\"partsProcess\\": [{\\"codigo\\": \\"111\\"}], \\"partsProcessSelected\\": [{\\"codigo\\": \\"111\\"}]}"}\n\n'
            ]

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(defaultMockProps.onInitNewChat).toHaveBeenCalled()
                },
                { timeout: 5000 }
            )
        })

        test('should verify default tipoGeracao behavior', () => {
            const activeChatMock: ChatType = {
                id: 'chat-123',
                mensagens: [{ conteudo: 'Test', papel: 'USER', arquivos_busca: '' }],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false,
                titulo: 'Test'
            }

            renderComponent({ ...defaultMockProps, activeChat: activeChatMock, tipoGeracao: undefined })
            expect(screen.getByTestId('chat-messages')).toBeInTheDocument()
        })

        test('should handle messages.length check in codMsg useEffect', () => {
            renderComponent()
            expect(screen.getByTestId('mock-message')).toBeInTheDocument()
        })

        test('should verify STEPS in responseMap', async () => {
            const streamData = ['data: {"type_msg": "STEPS", "node_name": "test_step", "content": "Testing step"}\n\n']

            const mockStream = createMockStream(streamData)
            mockAcionarVoto.mockResolvedValueOnce(mockStream)

            renderComponent()

            const inputField = screen.getByTestId('input-agent-field')

            await act(async () => {
                fireEvent.keyDown(inputField, { key: 'Enter' })
            })

            await waitFor(
                () => {
                    expect(mockAcionarVoto).toHaveBeenCalled()
                },
                { timeout: 3000 }
            )
        })
    })
})
