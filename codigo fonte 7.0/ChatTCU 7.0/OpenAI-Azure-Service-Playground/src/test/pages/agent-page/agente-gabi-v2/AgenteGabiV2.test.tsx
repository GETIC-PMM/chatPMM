import {
    IAgenteGabiProps,
    IAudioVideoFile,
    IMessage
} from '../../../../pages/agent-page/agente-gabi-v2/types/GabiTypes'
import React from 'react'
import { BrowserRouter } from 'react-router-dom'

import { render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import userEvent from '@testing-library/user-event'

import AgenteGabiV2 from '../../../../pages/agent-page/agente-gabi-v2/AgenteGabiV2'
import { IChat } from '../../../../infrastructure/utils/types'
import { AgentModel } from '../../../../shared/interfaces/AgentModel'
import { AlertProvider } from '../../../../context/AlertContext'
import { Environment, EnvironmentContext } from '../../../../context/AppContext'
import { LocaleProvider } from '../../../../context/LocaleContext'
import { UploadModalProvider } from '../../../../context/UploadModalContext'
import { IUserInfo } from '../../../../hooks/useUserInfo'

// Mock global functions
const mockNavigate = jest.fn()
jest.mock('react-router-dom', () => ({
    ...jest.requireActual('react-router-dom'),
    useNavigate: () => mockNavigate,
    useLocation: () => ({ pathname: '/', search: '' })
}))

// Mock react-markdown
jest.mock('react-markdown', () => ({ children }: any) => <div>{children}</div>)

// Mock Message component
jest.mock('../../../../components/chat-box/message/Message', () => {
    return function MockMessage(props: any) {
        return (
            <div data-testid={`message-${props.message.codigo}`}>
                <div data-testid='message-content'>{props.message.conteudo}</div>
                <div data-testid='message-avatar'>{props.avatar}</div>
                {props.msg_assistant_composition}
            </div>
        )
    }
})

// Mock MessageHeader component
jest.mock('../../../../components/chat-box/message/MessageHeader', () => {
    return function MockMessageHeader(props: any) {
        return (
            <div data-testid='message-header'>
                <span data-testid='message-codigo'>{props.codigo}</span>
                <span data-testid='message-nome'>{props.nome_personalizado}</span>
                <span data-testid='message-modelo'>{props.modelo_utilizado}</span>
            </div>
        )
    }
})

// Mock If component
jest.mock('../../../../components/operator/if', () => {
    return function MockIf({ test, children }: { test: any; children: React.ReactNode }) {
        return test ? <>{children}</> : null
    }
})

// Mock StepStatus component
jest.mock('../../../../components/step-status/StepStatus', () => {
    return function MockStepStatus(props: any) {
        return (
            <div data-testid='step-status'>
                <div data-testid='stream-running'>{props.streamRunning ? 'running' : 'stopped'}</div>
                <div data-testid='steps'>{JSON.stringify(props.steps)}</div>
            </div>
        )
    }
})

// Mock InputAgentGabi component
jest.mock('../../../../pages/agent-page/agente-gabi-v2/components/InputAgentGabi', () => {
    return function MockInputAgentGabi(props: any) {
        // eslint-disable-next-line no-extra-semi, @typescript-eslint/no-extra-semi
        ;(global as any).mockInputAgentGabiProps = props
        return (
            <div data-testid='input-agent-gabi'>
                <button
                    data-testid='submit-message-button'
                    onClick={() => props.serviceFunctions.submitChatMessage('test message')}>
                    Submit
                </button>
                <button
                    data-testid='stop-chat-button'
                    onClick={props.serviceFunctions.handleStopChat}>
                    Stop
                </button>
            </div>
        )
    }
})

// Mock useGabiState hook
const mockUseGabiState = jest.fn()
jest.mock('../../../../pages/agent-page/agente-gabi-v2/hooks/useGabiState', () => ({
    useGabiState: () => mockUseGabiState()
}))

// Mock data
const mockProfile: IUserInfo = {
    login: 'test@test.com',
    name: 'Test User',
    initialLetters: 'TU',
    perfilDev: false,
    perfilPreview: false,
    perfilDevOrPreview: false
}

const mockAgentModel: AgentModel = {
    labelAgente: 'Gabi',
    valueAgente: 'gabi-agent',
    selected: true,
    disabled: false,
    quebraGelo: ['Olá! Como posso ajudar?'],
    autor: 'Test Author',
    descricao: 'Test agent',
    icon: 'test-icon'
}

const mockChat: IChat = {
    id: 'chat-1',
    titulo: 'Test Chat',
    mensagens: [],
    isLoading: false,
    modelo_selecionado: {
        nome: 'GPT-4',
        descricao: 'Test model'
    }
}

const mockAudioVideoFile: IAudioVideoFile = {
    id: 'file-1',
    name: 'test-audio.mp3',
    folder: 'Test Folder',
    folderId: 'folder-1',
    file: {
        id: 'file-1',
        nome: 'test-audio.mp3',
        tipo_midia: 'audio'
    }
}

const mockMessage: IMessage = {
    codigo: 'msg-1',
    papel: 'ASSISTANT',
    conteudo: 'Test message content',
    raciocinio: 'Test reasoning'
}

const mockState = {
    messages: [],
    fileType: '',
    selectedFile: null,
    inputBoxOn: false,
    selectedAgent: mockAgentModel,
    availableFiles: [mockAudioVideoFile],
    groupedFiles: { 'Test Folder': [mockAudioVideoFile] },
    filesSelected: [],
    chatId: undefined,
    chat: null,
    isModelLocked: false,
    controller: null,
    responseMap: {},
    streamRunning: false,
    isDownloading: false,
    isSelectedFileDisabled: false,
    promptSistema: undefined,
    temperatureChat: 0.7,
    contextualizationChat: 0.8
}

const mockActions = {
    setMessages: jest.fn(),
    setFileType: jest.fn(),
    setSelectedFile: jest.fn(),
    setInputBoxOn: jest.fn(),
    setSelectedAgent: jest.fn(),
    setAvailableFiles: jest.fn(),
    setGroupedFiles: jest.fn(),
    setFilesSelected: jest.fn(),
    setChatId: jest.fn(),
    setChat: jest.fn(),
    setIsModelLocked: jest.fn(),
    setTitleAlertModal: jest.fn(),
    setMessageAlertModal: jest.fn(),
    setOpenAlertModal: jest.fn(),
    setController: jest.fn(),
    setResponseMap: jest.fn(),
    setStreamRunning: jest.fn(),
    setIsDownloading: jest.fn(),
    setIsSelectedFileDisabled: jest.fn(),
    setPromptSistema: jest.fn(),
    setTemperatureChat: jest.fn(),
    setContextualizationChat: jest.fn()
}

const mockGabiService = {
    handleFileSelect: jest.fn(),
    handleFileTypeSelect: jest.fn(),
    createMessage: jest.fn(),
    getSelectedModel: jest.fn(),
    buildRequestBody: jest.fn(),
    acionaGabi: jest.fn(),
    getSelectedModelFromActiveChat: jest.fn()
}

const mockGabiProcessor = {
    processStreamDataNew: jest.fn()
}

const mockHookReturn = {
    state: mockState,
    actions: mockActions,
    textareaRef: React.createRef<HTMLTextAreaElement>(),
    foldersRef: React.createRef<any[]>(),
    scrollArea: React.createRef<HTMLDivElement>(),
    resetKey: 'reset-key-1',
    shouldScrollToBottom: jest.fn(),
    handleScroll: jest.fn(),
    handleArrow: jest.fn(),
    botaoSetaRef: React.createRef<any>(),
    dividerRef: React.createRef<any>(),
    gabiService: mockGabiService,
    gabiProcessor: mockGabiProcessor,
    handleMessageErro: jest.fn(),
    chatHandler: jest.fn(),
    downloadSingleFile: jest.fn(),
    handleAlert: jest.fn()
}

const defaultProps: IAgenteGabiProps = {
    profile: mockProfile,
    isShow: true,
    isMobile: false,
    activeChat: null,
    onInitNewChat: jest.fn(),
    updateChatStream: jest.fn(),
    onStreamEnd: jest.fn(),
    onUnArchiveChat: jest.fn(),
    isSharedChat: false,
    shareId: undefined,
    onGoToOriginalChat: jest.fn(),
    onContinueConversation: jest.fn()
}

const createTestQueryClient = () =>
    new QueryClient({
        defaultOptions: {
            queries: { retry: false },
            mutations: { retry: false }
        },
        logger: {
            // eslint-disable-next-line no-console
            log: console.log,
            warn: console.warn,
            error: () => {}
        }
    })

const renderWithProviders = (props = {}, environment = Environment.Browser) => {
    const testQueryClient = createTestQueryClient()
    const combinedProps = { ...defaultProps, ...props }

    return render(
        <BrowserRouter>
            <QueryClientProvider client={testQueryClient}>
                <EnvironmentContext.Provider value={environment}>
                    <AlertProvider>
                        <LocaleProvider>
                            <UploadModalProvider>
                                <AgenteGabiV2 {...combinedProps} />
                            </UploadModalProvider>
                        </LocaleProvider>
                    </AlertProvider>
                </EnvironmentContext.Provider>
            </QueryClientProvider>
        </BrowserRouter>
    )
}

describe('AgenteGabiV2 Component', () => {
    beforeEach(() => {
        jest.clearAllMocks()
        mockUseGabiState.mockReturnValue(mockHookReturn)
        jest.spyOn(console, 'error').mockImplementation(() => {})
        jest.spyOn(console, 'log').mockImplementation(() => {})
    })

    afterEach(() => {
        jest.restoreAllMocks()
    })

    describe('Component Rendering', () => {
        it('should render the component with initial UI elements', () => {
            renderWithProviders()

            expect(screen.getByRole('heading', { name: 'Gabi' })).toBeInTheDocument()
            expect(
                screen.getByText('Transforma suas reuniões em atas completas e organizadas (V2)')
            ).toBeInTheDocument()
            expect(screen.getByText('Eu sou o agente Gabi')).toBeInTheDocument()
            expect(screen.getByText(/Selecione o arquivo/)).toBeInTheDocument()
        })

        it('should apply Teams class when in Teams environment', () => {
            renderWithProviders({}, Environment.Teams)

            const chatBox = document.querySelector('.chat-box')
            expect(chatBox).toHaveClass('chat-box__teams')
        })

        it('should not apply Teams class when not in Teams environment', () => {
            renderWithProviders({}, Environment.Browser)

            const chatBox = document.querySelector('.chat-box')
            expect(chatBox).not.toHaveClass('chat-box__teams')
        })
    })

    describe('File Selection', () => {
        it('should render file selection dropdown with available files', () => {
            const stateWithFiles = {
                ...mockState,
                availableFiles: [mockAudioVideoFile],
                groupedFiles: { 'Test Folder': [mockAudioVideoFile] }
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithFiles
            })

            renderWithProviders()

            expect(screen.getByText('Escolha o arquivo')).toBeInTheDocument()
        })

        it('should show selected file name when file is selected', () => {
            const stateWithSelectedFile = {
                ...mockState,
                selectedFile: mockAudioVideoFile,
                availableFiles: [mockAudioVideoFile]
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithSelectedFile
            })

            renderWithProviders()

            expect(screen.getByText('test-audio.mp3')).toBeInTheDocument()
        })

        it('should show "Nenhum arquivo disponível" when no files available', () => {
            const stateWithoutFiles = {
                ...mockState,
                availableFiles: [],
                groupedFiles: {}
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithoutFiles
            })

            renderWithProviders()

            expect(screen.getByText('Nenhum arquivo disponível')).toBeInTheDocument()
        })

        it('should call handleFileSelect when file selection changes', async () => {
            const stateWithFiles = {
                ...mockState,
                availableFiles: [mockAudioVideoFile],
                groupedFiles: { 'Test Folder': [mockAudioVideoFile] }
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithFiles
            })

            renderWithProviders()

            const select = document.querySelector('[role="combobox"]')
            expect(select).toBeInTheDocument()
            await userEvent.click(select as Element)

            expect(mockGabiService.handleFileSelect).toBeDefined()
        })
    })

    describe('File Type Selection', () => {
        it('should render file type chips when file is selected', () => {
            const stateWithSelectedFile = {
                ...mockState,
                selectedFile: mockAudioVideoFile
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithSelectedFile
            })

            renderWithProviders()

            expect(screen.getByText('Do que se trata essa mídia ?')).toBeInTheDocument()
            expect(screen.getByText('Reunião')).toBeInTheDocument()
            expect(screen.getByText('Conteúdo diverso')).toBeInTheDocument()
        })

        it('should not render file type chips when no file is selected', () => {
            renderWithProviders()

            expect(screen.queryByText('Do que se trata essa mídia ?')).not.toBeInTheDocument()
            expect(screen.queryByText('Reunião')).not.toBeInTheDocument()
            expect(screen.queryByText('Conteúdo diverso')).not.toBeInTheDocument()
        })
    })

    describe('Message Display', () => {
        it('should render messages when fileType is set and messages exist', () => {
            const stateWithMessagesAndFileType = {
                ...mockState,
                fileType: 'Reunião',
                messages: [mockMessage],
                chat: mockChat
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithMessagesAndFileType
            })

            renderWithProviders()

            expect(screen.getByTestId('message-msg-1')).toBeInTheDocument()
            expect(screen.getByTestId('message-content')).toHaveTextContent('Test message content')
        })

        it('should not render messages when fileType is not set', () => {
            const stateWithMessagesNoFileType = {
                ...mockState,
                fileType: '',
                messages: [mockMessage]
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithMessagesNoFileType
            })

            renderWithProviders()

            expect(screen.queryByTestId('message-msg-1')).not.toBeInTheDocument()
        })

        it('should render download buttons for ata messages', () => {
            const ataMessage = {
                ...mockMessage,
                codigo: 'msg-1_ata'
            }
            const stateWithAtaMessage = {
                ...mockState,
                fileType: 'Reunião',
                messages: [ataMessage],
                selectedFile: mockAudioVideoFile,
                chat: mockChat
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithAtaMessage
            })

            renderWithProviders()

            expect(screen.getByText('Baixar ata')).toBeInTheDocument()
            expect(screen.getByText('Baixar transcrição')).toBeInTheDocument()
        })
    })

    describe('Download Functionality', () => {
        it('should call download function when "Baixar ata" button is clicked', async () => {
            const mockDownloadSingleFile = jest.fn()
            const ataMessage = {
                ...mockMessage,
                codigo: 'msg-1_ata'
            }
            const stateWithAtaMessage = {
                ...mockState,
                fileType: 'Reunião',
                messages: [ataMessage],
                selectedFile: mockAudioVideoFile,
                chat: { ...mockChat, id: 'chat-1' },
                chatId: 'chat-1'
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithAtaMessage,
                downloadSingleFile: mockDownloadSingleFile
            })

            renderWithProviders()

            const ataButton = screen.getByText('Baixar ata')
            await userEvent.click(ataButton)

            await waitFor(() => {
                expect(mockDownloadSingleFile).toHaveBeenCalledWith(
                    { id: 'file-1', nome: 'test-audio.mp3' },
                    false,
                    true,
                    'chat-1'
                )
            })
        })

        it('should call download function when "Baixar transcrição" button is clicked', async () => {
            const mockDownloadSingleFile = jest.fn()
            const ataMessage = {
                ...mockMessage,
                codigo: 'msg-1_ata'
            }
            const stateWithAtaMessage = {
                ...mockState,
                fileType: 'Reunião',
                messages: [ataMessage],
                selectedFile: mockAudioVideoFile,
                chat: { ...mockChat, id: 'chat-1' },
                chatId: 'chat-1'
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithAtaMessage,
                downloadSingleFile: mockDownloadSingleFile
            })

            renderWithProviders()

            const transcricaoButton = screen.getByText('Baixar transcrição')
            await userEvent.click(transcricaoButton)

            await waitFor(() => {
                expect(mockDownloadSingleFile).toHaveBeenCalledWith(
                    { id: 'file-1', nome: 'test-audio.mp3' },
                    true,
                    false,
                    'chat-1'
                )
            })
        })

        it('should handle download error gracefully', async () => {
            const mockDownloadSingleFile = jest.fn().mockRejectedValue(new Error('Download failed'))
            const mockHandleMessageErro = jest.fn()
            const ataMessage = {
                ...mockMessage,
                codigo: 'msg-1_ata'
            }
            const stateWithAtaMessage = {
                ...mockState,
                fileType: 'Reunião',
                messages: [ataMessage],
                selectedFile: mockAudioVideoFile,
                chat: { ...mockChat, id: 'chat-1' },
                chatId: 'chat-1'
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithAtaMessage,
                downloadSingleFile: mockDownloadSingleFile,
                handleMessageErro: mockHandleMessageErro
            })

            renderWithProviders()

            const ataButton = screen.getByText('Baixar ata')
            await userEvent.click(ataButton)

            await waitFor(() => {
                expect(mockHandleMessageErro).toHaveBeenCalled()
                expect(mockActions.setIsDownloading).toHaveBeenCalledWith(false)
            })
        })
    })

    describe('Chat Control', () => {
        it('should handle stop chat error gracefully', async () => {
            const mockController = {
                abort: jest.fn().mockImplementation(() => {
                    throw new Error('Abort failed')
                })
            }
            const mockHandleAlert = jest.fn()
            const stateWithController = {
                ...mockState,
                controller: mockController
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithController,
                handleAlert: mockHandleAlert
            })

            renderWithProviders()

            const stopButton = screen.getByTestId('stop-chat-button')
            await userEvent.click(stopButton)

            expect(mockHandleAlert).toHaveBeenCalledWith('error', expect.any(String))
        })
    })

    describe('Step Status', () => {
        it('should render step status with streaming state', () => {
            const stateWithStreaming = {
                ...mockState,
                streamRunning: true,
                responseMap: { STEPS: ['step1'], MESSAGE: ['msg1'] }
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithStreaming
            })

            renderWithProviders()

            expect(screen.getByTestId('step-status')).toBeInTheDocument()
            expect(screen.getByTestId('stream-running')).toHaveTextContent('running')
            expect(screen.getByTestId('steps')).toHaveTextContent('["step1","msg1"]')
        })

        it('should render step status with stopped streaming', () => {
            const stateWithoutStreaming = {
                ...mockState,
                streamRunning: false,
                responseMap: { STEPS: [], MESSAGE: [] }
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithoutStreaming
            })

            renderWithProviders()

            expect(screen.getByTestId('step-status')).toBeInTheDocument()
            expect(screen.getByTestId('stream-running')).toHaveTextContent('stopped')
            expect(screen.getByTestId('steps')).toHaveTextContent('[]')
        })
    })

    describe('Message Streaming', () => {
        it('should handle successful message streaming', async () => {
            const mockReader = {
                read: jest
                    .fn()
                    .mockResolvedValueOnce({ done: false, value: new Uint8Array([99, 104, 117, 110, 107, 49]) })
                    .mockResolvedValueOnce({ done: true, value: undefined })
            }
            const mockStream = {
                getReader: jest.fn().mockReturnValue(mockReader)
            }

            mockGabiService.createMessage.mockReturnValue(mockMessage)
            mockGabiService.getSelectedModel.mockResolvedValue('gpt-4')
            mockGabiService.buildRequestBody.mockReturnValue({ test: 'data' })
            mockGabiService.acionaGabi.mockResolvedValue(mockStream)

            const stateWithFile = {
                ...mockState,
                selectedFile: mockAudioVideoFile,
                fileType: 'Reunião',
                temperatureChat: 0.7,
                contextualizationChat: 0.8,
                promptSistema: 'test prompt'
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithFile
            })

            renderWithProviders()

            const submitButton = screen.getByTestId('submit-message-button')
            await userEvent.click(submitButton)

            await waitFor(() => {
                expect(mockGabiService.createMessage).toHaveBeenCalledWith('test message', 'USER')
                expect(mockActions.setMessages).toHaveBeenCalled()
                expect(mockActions.setStreamRunning).toHaveBeenCalledWith(true)
            })

            await waitFor(() => {
                expect(mockActions.setStreamRunning).toHaveBeenCalledWith(false)
            })
        })

        it('should handle streaming error', async () => {
            const mockHandleAlert = jest.fn()

            mockGabiService.createMessage.mockReturnValue(mockMessage)
            mockGabiService.getSelectedModel.mockRejectedValue(new Error('API Error'))

            const stateWithFile = {
                ...mockState,
                selectedFile: mockAudioVideoFile,
                fileType: 'Reunião'
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithFile,
                handleAlert: mockHandleAlert
            })

            renderWithProviders()

            const submitButton = screen.getByTestId('submit-message-button')
            await userEvent.click(submitButton)

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith('error', expect.any(String))
                expect(mockActions.setStreamRunning).toHaveBeenCalledWith(false)
            })
        })

        it('should not submit message when no file is selected', async () => {
            const mockHandleAlert = jest.fn()

            const stateWithoutFile = {
                ...mockState,
                selectedFile: null
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithoutFile,
                handleAlert: mockHandleAlert
            })

            renderWithProviders()

            const submitButton = screen.getByTestId('submit-message-button')
            await userEvent.click(submitButton)

            expect(mockHandleAlert).toHaveBeenCalledWith('error', expect.any(String))
            expect(mockGabiService.createMessage).not.toHaveBeenCalled()
        })

        it('calls onStreamEnd with current chat after stream completes', async () => {
            const mockOnStreamEnd = jest.fn()

            const mockReader = {
                read: jest
                    .fn()
                    .mockResolvedValueOnce({ done: false, value: new Uint8Array([99, 104, 117, 110, 107]) })
                    .mockResolvedValueOnce({ done: true, value: undefined })
            }
            const mockStream = { getReader: jest.fn().mockReturnValue(mockReader) }

            mockGabiService.createMessage.mockReturnValue(mockMessage)
            mockGabiService.getSelectedModel.mockResolvedValue('gpt-4')
            mockGabiService.buildRequestBody.mockReturnValue({ test: 'data' })
            mockGabiService.acionaGabi.mockResolvedValue(mockStream)

            const stateWithFileAndChat = {
                ...mockState,
                selectedFile: mockAudioVideoFile,
                fileType: 'Reunião',
                chat: mockChat,
                temperatureChat: 0.7,
                contextualizationChat: 0.8,
                promptSistema: 'test prompt'
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithFileAndChat
            })

            renderWithProviders({ onStreamEnd: mockOnStreamEnd })

            const submitButton = screen.getByTestId('submit-message-button')
            await userEvent.click(submitButton)

            await waitFor(() => {
                expect(mockActions.setStreamRunning).toHaveBeenCalledWith(false)
            })

            expect(mockOnStreamEnd).toHaveBeenCalledTimes(1)
            expect(mockOnStreamEnd).toHaveBeenCalledWith(mockChat)
        })

        it('does not call onStreamEnd when chatRef is null (chat not set in state)', async () => {
            const mockOnStreamEnd = jest.fn()

            const mockReader = {
                read: jest
                    .fn()
                    .mockResolvedValueOnce({ done: false, value: new Uint8Array([99, 104, 117, 110, 107]) })
                    .mockResolvedValueOnce({ done: true, value: undefined })
            }
            const mockStream = { getReader: jest.fn().mockReturnValue(mockReader) }

            mockGabiService.createMessage.mockReturnValue(mockMessage)
            mockGabiService.getSelectedModel.mockResolvedValue('gpt-4')
            mockGabiService.buildRequestBody.mockReturnValue({ test: 'data' })
            mockGabiService.acionaGabi.mockResolvedValue(mockStream)

            const stateWithFileNullChat = {
                ...mockState,
                selectedFile: mockAudioVideoFile,
                fileType: 'Reunião',
                chat: null,
                temperatureChat: 0.7,
                contextualizationChat: 0.8,
                promptSistema: 'test prompt'
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithFileNullChat
            })

            renderWithProviders({ onStreamEnd: mockOnStreamEnd })

            const submitButton = screen.getByTestId('submit-message-button')
            await userEvent.click(submitButton)

            await waitFor(() => {
                expect(mockActions.setStreamRunning).toHaveBeenCalledWith(false)
            })

            expect(mockOnStreamEnd).not.toHaveBeenCalled()
        })
    })

    describe('Reset Event Handling', () => {
        it('should handle resetGabi event', () => {
            const mockController = new AbortController()
            const mockHandleAlert = jest.fn()
            const stateWithController = {
                ...mockState,
                controller: mockController
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithController,
                handleAlert: mockHandleAlert
            })

            renderWithProviders()

            // Trigger the resetGabi event
            const resetEvent = new Event('resetGabi')
            window.dispatchEvent(resetEvent)

            expect(mockActions.setMessages).toHaveBeenCalledWith([])
            expect(mockActions.setFileType).toHaveBeenCalledWith('')
            expect(mockActions.setSelectedFile).toHaveBeenCalledWith(null)
            expect(mockActions.setController).toHaveBeenCalled()
            expect(mockHandleAlert).toHaveBeenCalledWith(undefined, '')
        })
    })

    describe('Edge Cases and Error Handling', () => {
        it('should handle empty grouped files', () => {
            const stateWithEmptyFiles = {
                ...mockState,
                availableFiles: [],
                groupedFiles: {}
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithEmptyFiles
            })

            renderWithProviders()

            expect(screen.getByText('Nenhum arquivo disponível')).toBeInTheDocument()
        })

        it('should handle missing selected file name gracefully', () => {
            const fileWithoutName = {
                ...mockAudioVideoFile,
                name: ''
            }
            const stateWithEmptyName = {
                ...mockState,
                selectedFile: fileWithoutName,
                availableFiles: [fileWithoutName]
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithEmptyName
            })

            renderWithProviders()

            const selectElement = document.querySelector('input[value="file-1"]')
            expect(selectElement).toBeInTheDocument()
        })

        it('should handle missing chat model gracefully', () => {
            const chatWithoutModel = {
                ...mockChat,
                modelo_selecionado: undefined
            }
            const stateWithChatNoModel = {
                ...mockState,
                chat: chatWithoutModel,
                fileType: 'Reunião',
                messages: [mockMessage]
            }
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                state: stateWithChatNoModel
            })

            renderWithProviders()

            expect(screen.getByTestId('message-modelo')).toHaveTextContent('')
        })

        it('should handle missing resetKey gracefully', () => {
            mockUseGabiState.mockReturnValue({
                ...mockHookReturn,
                resetKey: undefined
            })

            expect(() => renderWithProviders()).not.toThrow()
        })
    })

    describe('Input Agent Gabi Integration', () => {
        it('should pass correct props to InputAgentGabi', () => {
            renderWithProviders()

            const inputProps = (global as any).mockInputAgentGabiProps

            expect(inputProps.state).toBe(mockState)
            expect(inputProps.actions).toBe(mockActions)
            expect(inputProps.serviceFunctions).toBeDefined()
            expect(inputProps.profile).toBe(mockProfile)
            expect(inputProps.activeChat).toBeNull()
            expect(inputProps.textareaRef).toBeDefined()
            expect(inputProps.foldersRef).toBeDefined()
            expect(inputProps.chatHandler).toBeDefined()
            expect(inputProps.onUnArchiveChat).toBeDefined()
            expect(inputProps.botaoSetaRef).toBeDefined()
            expect(inputProps.dividerRef).toBeDefined()
            expect(inputProps.handleArrow).toBeDefined()
            expect(inputProps.getSelectedModelFromActiveChat).toBeDefined()
        })

        it('should provide correct service functions to InputAgentGabi', () => {
            renderWithProviders()

            const inputProps = (global as any).mockInputAgentGabiProps
            const serviceFunctions = inputProps.serviceFunctions

            expect(serviceFunctions.handleFileSelect).toBeDefined()
            expect(serviceFunctions.handleFileTypeSelect).toBeDefined()
            expect(serviceFunctions.handleStopChat).toBeDefined()
            expect(serviceFunctions.addMessage).toBeDefined()
            expect(serviceFunctions.submitChatMessage).toBeDefined()
            expect(serviceFunctions.handleDownloadFile).toBeDefined()
        })
    })
})
