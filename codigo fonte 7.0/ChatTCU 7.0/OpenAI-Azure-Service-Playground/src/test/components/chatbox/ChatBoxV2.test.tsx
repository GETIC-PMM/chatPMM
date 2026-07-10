/* eslint-disable @typescript-eslint/no-extra-semi */
/* eslint-disable @typescript-eslint/no-explicit-any */
import React from 'react'
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ReadableStream, TransformStream } from 'node:stream/web'
import { TextEncoder } from 'util'

import ChatBoxV2 from '../../../components/chat-box/ChatBoxV2'
import { sendMsgToStreamV2 } from '../../../infrastructure/api/fetch'
import { createStreamParserV2 } from '../../../components/chat-box/stream-utils'
import { setError } from '../../../components/chat-box/error/errorHandler'
import { v4 as uuidv4 } from 'uuid'
import { IChat } from '../../../infrastructure/utils/types'

if (typeof global.TextDecoderStream === 'undefined') {
    global.TextDecoderStream = class {
        public encoding = 'utf-8'
        public fatal = false
        public ignoreBOM = false
        private transformStream: TransformStream<Uint8Array, string>

        constructor() {
            this.transformStream = new TransformStream<Uint8Array, string>({
                transform(chunk, controller) {
                    controller.enqueue(new TextDecoder().decode(chunk))
                }
            })
        }

        get readable() {
            return this.transformStream.readable
        }

        get writable() {
            return this.transformStream.writable
        }
    } as any
}

jest.mock('uuid', () => ({
    v4: jest.fn()
}))

jest.mock('src/locales/intlHelper', () => ({
    formatMessage: jest.fn((key: string) => key)
}))

jest.mock('src/hooks/usePreferences', () => ({
    usePreferences: jest.fn(() => ({
        preferences: {
            prompt_sistema: 'System prompt test',
            temperature: 0.3,
            trechos_contextualizacao: 12,
            llm_padrao: 'GPT-4o'
        },
        isLoading: false
    }))
}))

jest.mock('../../../hooks/useChat', () => ({
    __esModule: true,
    default: jest.fn(() => ({
        set: jest.fn(),
        getTokens: jest.fn(() => 0),
        isStreaming: jest.fn(() => false)
    }))
}))

jest.mock('../../../hooks/useFolder', () => ({
    useFolder: jest.fn(() => ({
        getSelectedFileIds: jest.fn(() => []),
        getReadyFileIds: jest.fn(() => [])
    }))
}))

jest.mock('../../../hooks/useUpload', () => ({
    useUpload: jest.fn(() => ({
        uploadedFiles: []
    }))
}))

jest.mock('../../../infrastructure/api/fetch', () => ({
    sendMsgToStreamV2: jest.fn()
}))

// Mock do factory: cada chamada a createStreamParserV2() retorna a mesma instância mockada,
// permitindo configurar o retorno de parseStreamDataV2 por teste via mockParserInstance.
const mockParserInstance = {
    parseStreamDataV2: jest.fn(),
    clearPartialData: jest.fn(),
    isStreamDone: jest.fn()
}

jest.mock('../../../components/chat-box/stream-utils', () => ({
    createStreamParserV2: jest.fn()
}))

jest.mock('../../../components/chat-box/error/errorHandler', () => ({
    setError: jest.fn()
}))

jest.mock('../../../components/sidebar/history/BasesConhecimentosAccordion', () => ({
    atualizaBasesConhecimentosSelecionadoNoCache: jest.fn(),
    getBasesConhecimentosByValue: jest.fn((_queryClient: unknown, value: string | null) =>
        value
            ? { labelAgente: 'Especialista', valueAgente: value, selected: true }
            : { labelAgente: 'Padrão', valueAgente: undefined, selected: true }
    ),
    getBasesConhecimentosSelecionadoDoCache: jest.fn(() => ({
        labelAgente: 'Padrão',
        valueAgente: undefined,
        selected: true
    }))
}))

jest.mock('../../../components/chat-box/InputBox', () => {
    return function MockInputBox(props: any) {
        return (
            <div data-testid='mock-input-box'>
                <textarea
                    data-testid='chat-input'
                    defaultValue='Hello, world!'
                />
                <button
                    data-testid='botao-enviar'
                    onClick={() => props.submitChatMessage('Hello, world!')}>
                    Enviar
                </button>
                <button
                    data-testid='botao-stop'
                    onClick={() => props.abortStream()}>
                    Stop
                </button>
            </div>
        )
    }
})

jest.mock('../../../components/chat-box/MessageBox', () => {
    return function MockMessageBox() {
        return <div data-testid='mock-message-box'>MessageBox</div>
    }
})

jest.mock('../../../components/message-toast/MessageToast', () => {
    return function MockMessageToast({ show, msg }: { show: boolean; msg: string }) {
        return show ? <div data-testid='message-toast'>{msg}</div> : null
    }
})

jest.mock('../../../components/chat-box/components/continue-share-chat-modal/ContinueShareChatModal', () => {
    return function MockContinueShareChatModal({ open, onConfirm, onCancel }: any) {
        if (!open) return null
        return (
            <div data-testid='continue-share-modal'>
                <button
                    data-testid='confirm-clear-all-button'
                    onClick={onConfirm}>
                    Confirmar
                </button>
                <button
                    data-testid='cancel-clear-all-button'
                    onClick={onCancel}>
                    Cancelar
                </button>
            </div>
        )
    }
})

const mockSetActiveChat = jest.fn()
const mockUpdateChatStream = jest.fn()
const mockOnStreamEnd = jest.fn()
const mockOnInitNewChat = jest.fn()
const mockSetSelectedAgent = jest.fn()
const mockOnAlert = jest.fn()
const mockOnUnArchiveChat = jest.fn()
const mockOnGoToOriginalChat = jest.fn()
const mockOnContinueConversation = jest.fn()
const mockHandleStartShareChat = jest.fn()
const mockHandleOpenNewChatOrTab = jest.fn()

const mockProfile = {
    login: 'test@test.com',
    name: 'Test User',
    perfilDevOrPreview: true,
    perfilDev: true,
    perfilPreview: false,
    initialLetters: 'TU'
} as any

const selectedModel = {
    name: 'gpt-4o',
    display_name: 'GPT-4o',
    selected: true,
    max_words: 60000,
    icon: 'icon-chat-gpt'
}

const createStream = (payload: string) => {
    const encoder = new TextEncoder()
    return new ReadableStream({
        start(controller) {
            controller.enqueue(encoder.encode(payload))
            controller.close()
        }
    })
}

const createMultiChunkStream = (chunks: string[]) => {
    const encoder = new TextEncoder()
    return new ReadableStream({
        start(controller) {
            for (const chunk of chunks) {
                controller.enqueue(encoder.encode(chunk))
            }
            controller.close()
        }
    })
}

const baseActiveChat: IChat = {
    id: 'chat-1',
    mensagens: [],
    isLoading: false,
    isStreamActive: false
}

const buildProps = (overrides: Partial<React.ComponentProps<typeof ChatBoxV2>> = {}) => ({
    profile: mockProfile,
    activeChat: baseActiveChat,
    setActiveChat: mockSetActiveChat,
    onInitNewChat: mockOnInitNewChat,
    updateChatStream: mockUpdateChatStream,
    onStreamEnd: mockOnStreamEnd,
    filesSelected: [],
    setFilesSelected: jest.fn(),
    onUnArchiveChat: mockOnUnArchiveChat,
    onAlert: mockOnAlert,
    setSelectedAgent: mockSetSelectedAgent,
    selectedAgent: undefined,
    isSharedChat: false,
    shareId: null,
    onGoToOriginalChat: mockOnGoToOriginalChat,
    onContinueConversation: mockOnContinueConversation,
    handleStartShareChat: mockHandleStartShareChat,
    isModelLocked: false,
    setIsModelLocked: jest.fn(),
    toClearImages: false,
    toClearLLMSettings: false,
    handleOpenNewChatOrTab: mockHandleOpenNewChatOrTab,
    ...overrides
})

const renderComponent = (props = {}) => {
    const queryClient = new QueryClient({
        defaultOptions: {
            queries: { retry: false },
            mutations: { retry: false }
        }
    })
    queryClient.setQueryData(['modelChats'], [selectedModel])

    return render(
        <QueryClientProvider client={queryClient}>
            <ChatBoxV2 {...buildProps(props)} />
        </QueryClientProvider>
    )
}

describe('ChatBoxV2', () => {
    beforeEach(() => {
        jest.clearAllMocks()
        ;(uuidv4 as jest.Mock).mockReturnValue('uuid-1')

        // Configura o factory para retornar a instância mockada reutilizável
        ;(createStreamParserV2 as jest.Mock).mockReturnValue(mockParserInstance)

        // Comportamento padrão do parser: retorna uma resposta de conteúdo
        mockParserInstance.parseStreamDataV2.mockReturnValue([
            {
                chat_id: 'chat-stream-1',
                response: 'Resposta parcial',
                raciocinio: '',
                hasMetadata: false,
                hasSteps: false
            }
        ])
        mockParserInstance.isStreamDone.mockReturnValue(false)
        ;(setError as jest.Mock).mockReturnValue({
            status: 500,
            statusText: 'Erro interno'
        })
    })

    it('renders input for regular chat', () => {
        renderComponent()
        expect(screen.getByTestId('mock-input-box')).toBeInTheDocument()
        expect(screen.getByTestId('mock-message-box')).toBeInTheDocument()
    })

    it('loads selected specialist from the last message', () => {
        const activeChat = {
            ...baseActiveChat,
            mensagens: [{ papel: 'USER', conteudo: 'Oi', especialista_utilizado: 'agent-x' }]
        } as any

        renderComponent({ activeChat })

        expect(mockSetSelectedAgent).toHaveBeenCalledWith(
            expect.objectContaining({
                valueAgente: 'agent-x'
            })
        )
    })

    it('submits message, streams response, and updates chat', async () => {
        ;(sendMsgToStreamV2 as jest.Mock).mockResolvedValue({
            status: 200,
            body: createStream('data: {"chunk":"ok"}\n\n')
        })

        renderComponent()

        await act(async () => {
            fireEvent.click(screen.getByTestId('botao-enviar'))
        })

        await waitFor(() => {
            expect(sendMsgToStreamV2).toHaveBeenCalledWith(
                expect.objectContaining({
                    conteudo: 'Hello, world!',
                    prompt_sistema: 'System prompt test',
                    temperature: 0.3,
                    top_documento: 12,
                    parametro_modelo_llm: 'gpt-4o'
                }),
                expect.any(AbortSignal)
            )
        })

        expect(mockUpdateChatStream).toHaveBeenCalled()
        // onStreamEnd é chamado uma vez ao final do stream com o estado final
        expect(mockOnStreamEnd).toHaveBeenCalledTimes(1)
        expect(mockOnStreamEnd).toHaveBeenCalledWith(
            expect.objectContaining({ isLoading: false, isStreamActive: false })
        )
    })

    it('opens history tab after first response', async () => {
        ;(sendMsgToStreamV2 as jest.Mock).mockResolvedValue({
            status: 200,
            body: createStream('data: {"chunk":"ok"}\n\n')
        })

        renderComponent()

        await act(async () => {
            fireEvent.click(screen.getByTestId('botao-enviar'))
        })

        await waitFor(() => {
            expect(mockHandleOpenNewChatOrTab).toHaveBeenCalledWith('history', 'chat-stream-1')
        })
    })

    it('does not open history tab for second response or more', async () => {
        ;(sendMsgToStreamV2 as jest.Mock).mockResolvedValue({
            status: 200,
            body: createStream('data: {"chunk":"ok"}\n\n')
        })

        const activeChat = {
            ...baseActiveChat,
            mensagens: [
                { papel: 'USER', conteudo: 'pergunta 1' },
                { papel: 'ASSISTANT', conteudo: 'resposta 1' }
            ]
        } as any

        renderComponent({ activeChat })

        await act(async () => {
            fireEvent.click(screen.getByTestId('botao-enviar'))
        })

        await waitFor(() => {
            expect(mockUpdateChatStream).toHaveBeenCalled()
        })
        expect(mockHandleOpenNewChatOrTab).not.toHaveBeenCalled()
    })

    it('handles stream business error response and alerts user', async () => {
        ;(sendMsgToStreamV2 as jest.Mock).mockResolvedValue({
            status: 200,
            body: createStream('data: {"chunk":"error"}\n\n')
        })
        mockParserInstance.parseStreamDataV2.mockReturnValue([
            {
                status: 422,
                message: 'Falha de validação'
            }
        ])

        renderComponent()

        await act(async () => {
            fireEvent.click(screen.getByTestId('botao-enviar'))
        })

        await waitFor(() => {
            expect(mockOnAlert).toHaveBeenCalledWith('error', 'Falha de validação')
        })
    })

    it('handles HTTP error response and shows toast', async () => {
        ;(sendMsgToStreamV2 as jest.Mock).mockResolvedValue({
            status: 500,
            body: undefined
        })

        renderComponent()

        await act(async () => {
            fireEvent.click(screen.getByTestId('botao-enviar'))
        })

        await waitFor(() => {
            expect(mockUpdateChatStream).toHaveBeenCalledWith(
                expect.objectContaining({
                    isLoading: false,
                    isStreamActive: false
                })
            )
        })

        expect(screen.getByTestId('message-toast')).toHaveTextContent('Erro interno')
    })

    it('shows unarchive button for archived chat and triggers callback', () => {
        const activeChat = {
            ...baseActiveChat,
            arquivado: true
        } as any

        renderComponent({ activeChat })

        const btn = screen.getByRole('button', { name: 'label.desarquivar' })
        fireEvent.click(btn)

        expect(mockOnUnArchiveChat).toHaveBeenCalledWith(activeChat)
    })

    it('shows shared action for owner and navigates to original chat', () => {
        const activeChat = {
            ...baseActiveChat,
            usuario: 'test'
        } as any

        renderComponent({ activeChat, isSharedChat: true })

        const btn = screen.getByRole('button', { name: 'Ver chat original' })
        fireEvent.click(btn)

        expect(mockOnGoToOriginalChat).toHaveBeenCalledWith(activeChat)
    })

    it('shows continue modal for non-owner and confirms continuation', () => {
        const activeChat = {
            ...baseActiveChat,
            usuario: 'other-user'
        } as any

        renderComponent({ activeChat, isSharedChat: true, shareId: 'share-123' })

        fireEvent.click(screen.getByRole('button', { name: 'Continuar chat' }))
        expect(screen.getByTestId('continue-share-modal')).toBeInTheDocument()

        fireEvent.click(screen.getByTestId('confirm-clear-all-button'))
        expect(mockOnContinueConversation).toHaveBeenCalledWith('share-123')
    })

    describe('Streaming — chunk and step rendering', () => {
        it('calls updateChatStream for each chunk as content arrives (progressive rendering)', async () => {
            ;(sendMsgToStreamV2 as jest.Mock).mockResolvedValue({
                status: 200,
                body: createMultiChunkStream(['data: {"chunk":"chunk1"}\n\n', 'data: {"chunk":"chunk2"}\n\n'])
            })

            mockParserInstance.parseStreamDataV2
                .mockReturnValueOnce([
                    { chat_id: 'chat-stream-1', response: 'Hel', raciocinio: '', hasMetadata: false, hasSteps: false }
                ])
                .mockReturnValueOnce([
                    { chat_id: 'chat-stream-1', response: 'lo', raciocinio: '', hasMetadata: false, hasSteps: false }
                ])
                .mockReturnValue([])

            renderComponent()
            await act(async () => {
                fireEvent.click(screen.getByTestId('botao-enviar'))
            })

            // 2 chamadas durante o stream (uma por chunk com conteúdo) + 1 chamada
            // final (finalChat com isStreamActive: false) = 3 no total
            await waitFor(() => {
                expect(mockUpdateChatStream).toHaveBeenCalledTimes(3)
            })

            const calls = mockUpdateChatStream.mock.calls
            // Última mensagem é sempre o placeholder ASSISTANT adicionado em handleStream
            const lastMsgOf = (chat: IChat) => chat.mensagens[chat.mensagens.length - 1]

            // 1ª chamada (chunk 1): apenas 'Hel'
            expect(lastMsgOf(calls[0][0]).conteudo).toBe('Hel')
            // 2ª chamada (chunk 2): acumulado 'Hello'
            expect(lastMsgOf(calls[1][0]).conteudo).toBe('Hello')
            // 3ª chamada (final): stream encerrado
            expect(calls[2][0].isStreamActive).toBe(false)
            expect(calls[2][0].isLoading).toBe(false)
        })

        it('merges steps into the last message when chunk contains step data', async () => {
            ;(sendMsgToStreamV2 as jest.Mock).mockResolvedValue({
                status: 200,
                body: createStream('data: {"chunk":"steps"}\n\n')
            })

            const mockStep = {
                type_msg: 'STEPS' as const,
                node_name: 'buscar_documentos',
                status_node: 'PROCESSING' as const,
                content: 'Buscando documentos relevantes'
            }

            mockParserInstance.parseStreamDataV2.mockReturnValue([
                {
                    chat_id: 'chat-stream-1',
                    response: '',
                    raciocinio: '',
                    hasMetadata: false,
                    hasSteps: true,
                    steps: [mockStep]
                }
            ])

            renderComponent()
            await act(async () => {
                fireEvent.click(screen.getByTestId('botao-enviar'))
            })

            await waitFor(() => {
                expect(mockUpdateChatStream).toHaveBeenCalled()
            })

            const firstCall = mockUpdateChatStream.mock.calls[0][0] as IChat
            const lastMsg = firstCall.mensagens[firstCall.mensagens.length - 1]

            expect(lastMsg.steps).toBeDefined()
            expect(lastMsg.steps).toHaveLength(1)
            expect(lastMsg.steps![0].content).toBe('Buscando documentos relevantes')
            expect(lastMsg.steps![0].node_name).toBe('buscar_documentos')
        })

        it('calls onStreamEnd exactly once after all chunks, not during streaming', async () => {
            ;(sendMsgToStreamV2 as jest.Mock).mockResolvedValue({
                status: 200,
                body: createMultiChunkStream(['data: {"chunk":"chunk1"}\n\n', 'data: {"chunk":"chunk2"}\n\n'])
            })

            mockParserInstance.parseStreamDataV2
                .mockReturnValueOnce([
                    {
                        chat_id: 'chat-stream-1',
                        response: 'parte1 ',
                        raciocinio: '',
                        hasMetadata: false,
                        hasSteps: false
                    }
                ])
                .mockReturnValueOnce([
                    {
                        chat_id: 'chat-stream-1',
                        response: 'parte2',
                        raciocinio: '',
                        hasMetadata: false,
                        hasSteps: false
                    }
                ])
                .mockReturnValue([])

            renderComponent()
            await act(async () => {
                fireEvent.click(screen.getByTestId('botao-enviar'))
            })

            await waitFor(() => {
                expect(mockOnStreamEnd).toHaveBeenCalledTimes(1)
            })

            expect(mockUpdateChatStream).toHaveBeenCalledTimes(3)

            expect(mockOnStreamEnd).toHaveBeenCalledWith(
                expect.objectContaining({ isStreamActive: false, isLoading: false })
            )
        })

        it('does not throw when onStreamEnd prop is not provided', async () => {
            ;(sendMsgToStreamV2 as jest.Mock).mockResolvedValue({
                status: 200,
                body: createStream('data: {"chunk":"ok"}\n\n')
            })

            renderComponent({ onStreamEnd: undefined })

            await expect(
                act(async () => {
                    fireEvent.click(screen.getByTestId('botao-enviar'))
                })
            ).resolves.not.toThrow()

            await waitFor(() => {
                expect(mockUpdateChatStream).toHaveBeenCalled()
            })
        })
    })

    describe('Streaming — SSE error chunk closes connection and resets state', () => {
        beforeEach(() => {
            mockParserInstance.parseStreamDataV2.mockReset()
        })
        it('resets isLoading/isStreamActive and calls onStreamEnd after business error chunk', async () => {
            ;(sendMsgToStreamV2 as jest.Mock).mockResolvedValue({
                status: 200,
                body: createStream('data: {"error":"..."}\n\n')
            })
            mockParserInstance.parseStreamDataV2.mockReturnValue([{ status: 422, message: 'Falha de negócio' }])

            renderComponent()
            await act(async () => {
                fireEvent.click(screen.getByTestId('botao-enviar'))
            })

            await waitFor(() => {
                expect(mockOnAlert).toHaveBeenCalledWith('error', 'Falha de negócio')
            })

            expect(mockUpdateChatStream).toHaveBeenCalledWith(
                expect.objectContaining({ isLoading: false, isStreamActive: false })
            )

            expect(mockOnStreamEnd).toHaveBeenCalledTimes(1)
            expect(mockOnStreamEnd).toHaveBeenCalledWith(
                expect.objectContaining({ isLoading: false, isStreamActive: false })
            )
        })

        it('does not navigate to history tab when error chunk is received', async () => {
            ;(sendMsgToStreamV2 as jest.Mock).mockResolvedValue({
                status: 200,
                body: createStream('data: {"error":"..."}\n\n')
            })
            mockParserInstance.parseStreamDataV2.mockReturnValue([{ status: 503, message: 'Serviço indisponível' }])

            renderComponent()
            await act(async () => {
                fireEvent.click(screen.getByTestId('botao-enviar'))
            })

            await waitFor(() => {
                expect(mockOnAlert).toHaveBeenCalledWith('error', 'Serviço indisponível')
            })

            expect(mockHandleOpenNewChatOrTab).not.toHaveBeenCalled()
        })

        it('stops reading the stream after error chunk — subsequent raw chunks are never parsed', async () => {
            ;(sendMsgToStreamV2 as jest.Mock).mockResolvedValue({
                status: 200,
                body: createMultiChunkStream(['data: {"error":"..."}\n\n', 'data: {"chunk":"extra"}\n\n'])
            })

            mockParserInstance.parseStreamDataV2
                .mockReturnValueOnce([{ status: 422, message: 'Erro de negócio' }])
                .mockReturnValueOnce([
                    {
                        chat_id: 'chat-stream-1',
                        response: 'Conteúdo extra (não deve aparecer)',
                        raciocinio: '',
                        hasMetadata: false,
                        hasSteps: false
                    }
                ])

            renderComponent()
            await act(async () => {
                fireEvent.click(screen.getByTestId('botao-enviar'))
            })

            await waitFor(() => {
                expect(mockOnAlert).toHaveBeenCalledWith('error', 'Erro de negócio')
            })

            expect(mockParserInstance.parseStreamDataV2).toHaveBeenCalledTimes(1)

            expect(mockUpdateChatStream).toHaveBeenCalledTimes(1)
            expect(mockUpdateChatStream).toHaveBeenCalledWith(
                expect.objectContaining({ isLoading: false, isStreamActive: false })
            )
        })

        it('updateChatStream is called once for error (not twice) — no double cleanup', async () => {
            ;(sendMsgToStreamV2 as jest.Mock).mockResolvedValue({
                status: 200,
                body: createStream('data: {"error":"..."}\n\n')
            })
            mockParserInstance.parseStreamDataV2.mockReturnValue([{ status: 422, message: 'Falha' }])

            renderComponent()
            await act(async () => {
                fireEvent.click(screen.getByTestId('botao-enviar'))
            })

            await waitFor(() => {
                expect(mockOnAlert).toHaveBeenCalledWith('error', 'Falha')
            })

            expect(mockUpdateChatStream).toHaveBeenCalledTimes(1)
            expect(mockOnStreamEnd).toHaveBeenCalledTimes(1)
        })
    })
})
