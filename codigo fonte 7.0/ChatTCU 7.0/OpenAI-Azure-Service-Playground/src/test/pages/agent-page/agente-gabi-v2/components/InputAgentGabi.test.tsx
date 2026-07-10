import React from 'react'
import { fireEvent, render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import InputAgentGabi from '../../../../../pages/agent-page/agente-gabi-v2/components/InputAgentGabi'
import { LocaleProvider } from 'src/context/LocaleContext'
import { IInputAgentGabiProps } from 'src/pages/agent-page/agente-gabi-v2/types/GabiTypes'
import { IChat } from 'src/infrastructure/utils/types'
import { AgentModel } from 'src/shared/interfaces/AgentModel'
import { IUserInfo } from 'src/hooks/useUserInfo'

jest.mock('../../../../../components/chat-box/InputBox', () => {
    return function MockInputBox(props: any) {
        // eslint-disable-next-line no-extra-semi, @typescript-eslint/no-extra-semi
        ;(global as any).mockInputBoxProps = props

        return <div data-testid='input-box'>Mock InputBox</div>
    }
})

jest.mock('../../../../../components/operator/if', () => {
    return function MockIf({ test, children }: { test: boolean; children: React.ReactNode }) {
        return test ? <div data-testid='if-component'>{children}</div> : null
    }
})

jest.mock('../../../../../locales/intlHelper', () => ({
    formatMessage: jest.fn((key: string) => key),
    setIntl: jest.fn()
}))

const mockProfile: IUserInfo = {
    login: 'test-user',
    name: 'Test User',
    initialLetters: 'TU',
    perfilDev: false,
    perfilPreview: false,
    perfilDevOrPreview: false
}

const mockAgent: AgentModel = {
    labelAgente: 'Test Agent',
    valueAgente: 'test-agent',
    selected: true,
    disabled: false,
    quebraGelo: ['Hello', 'How are you?'],
    autor: 'Test Author',
    descricao: 'Test Agent Description',
    icon: 'test-icon',
    instrucoes: 'Test instructions'
}

const mockChat: IChat = {
    id: 'chat-1',
    mensagens: [],
    isLoading: false,
    arquivado: false
}

const mockArchivedChat: IChat = {
    id: 'chat-2',
    mensagens: [],
    isLoading: false,
    arquivado: true
}

const mockState = {
    messages: [],
    fileType: 'pdf',
    selectedFile: null,
    inputBoxOn: true,
    selectedAgent: mockAgent,
    availableFiles: [],
    groupedFiles: {},
    filesSelected: [],
    chatId: 'chat-1',
    chat: mockChat,
    isModelLocked: false,
    titleAlertModal: '',
    messageAlertModal: '',
    openAlertModal: false,
    controller: null,
    responseMap: {},
    streamRunning: false,
    isDownloading: false,
    isSelectedFileDisabled: false,
    promptSistema: 'test prompt',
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

const mockServiceFunctions = {
    handleFileSelect: jest.fn(),
    handleFileTypeSelect: jest.fn(),
    handleStopChat: jest.fn(),
    addMessage: jest.fn(),
    submitChatMessage: jest.fn(),
    handleDownloadFile: jest.fn()
}

const mockTextareaRef = React.createRef<HTMLTextAreaElement>()
const mockFoldersRef = React.createRef<any[]>()
const mockBotaoSetaRef = React.createRef<any>()
const mockDividerRef = React.createRef<any>()

const defaultProps: IInputAgentGabiProps = {
    state: mockState,
    actions: mockActions,
    serviceFunctions: mockServiceFunctions,
    profile: mockProfile,
    activeChat: mockChat,
    textareaRef: mockTextareaRef,
    foldersRef: mockFoldersRef as React.MutableRefObject<any[]>,
    chatHandler: jest.fn(),
    onUnArchiveChat: jest.fn(),
    botaoSetaRef: mockBotaoSetaRef,
    dividerRef: mockDividerRef,
    handleArrow: jest.fn(),
    getSelectedModelFromActiveChat: jest.fn(() => 'gpt-4')
}

const renderWithProviders = (props: Partial<IInputAgentGabiProps> = {}) => {
    const queryClient = new QueryClient({
        defaultOptions: {
            queries: { retry: false },
            mutations: { retry: false }
        }
    })

    const finalProps = { ...defaultProps, ...props }

    return render(
        <QueryClientProvider client={queryClient}>
            <LocaleProvider>
                <InputAgentGabi {...finalProps} />
            </LocaleProvider>
        </QueryClientProvider>
    )
}

describe('InputAgentGabi Component', () => {
    beforeEach(() => {
        jest.clearAllMocks()
        jest.spyOn(console, 'log').mockImplementation(() => {})
    })

    afterEach(() => {
        jest.restoreAllMocks()
    })

    it('should call handleStopChat when abortStream is called', () => {
        const mockHandleStopChat = jest.fn()

        renderWithProviders({
            serviceFunctions: {
                ...mockServiceFunctions,
                handleStopChat: mockHandleStopChat
            }
        })

        const props = (global as any).mockInputBoxProps

        props.abortStream()

        expect(mockHandleStopChat).toHaveBeenCalledTimes(1)
    })

    it('should update foldersRef.current when called', () => {
        const mockFoldersRefWithCurrent = { current: [] }
        const testFolders = [
            { id: 1, name: 'folder1' },
            { id: 2, name: 'folder2' }
        ]

        renderWithProviders({
            foldersRef: mockFoldersRefWithCurrent
        })

        const props = (global as any).mockInputBoxProps

        props.setUpdatedFoldersFromChipsActions(testFolders)

        expect(mockFoldersRefWithCurrent.current).toEqual(testFolders)
    })

    it('should call actions.setSelectedAgent when agent is provided', () => {
        const newAgent = { ...mockAgent, id: 'new-agent' }

        renderWithProviders()

        const props = (global as any).mockInputBoxProps

        props.setSelectedAgent(newAgent)

        expect(mockActions.setSelectedAgent).toHaveBeenCalledWith(newAgent)
        expect(mockActions.setSelectedAgent).toHaveBeenCalledTimes(1)
    })

    it('should call onUnArchiveChat when unarchive button is clicked', () => {
        const mockOnUnArchiveChat = jest.fn()

        renderWithProviders({
            activeChat: mockArchivedChat,
            onUnArchiveChat: mockOnUnArchiveChat
        })

        const button = screen.getByText('label.desarquivar')
        fireEvent.click(button)

        expect(mockOnUnArchiveChat).toHaveBeenCalledWith(mockArchivedChat)
        expect(mockOnUnArchiveChat).toHaveBeenCalledTimes(1)
    })

    it('should not render unarchive section when activeChat is not archived', () => {
        renderWithProviders({
            activeChat: mockChat
        })

        expect(
            screen.queryByText('Esta converssa foi arquivada. Para continuar, desarquive-a primeiro.')
        ).not.toBeInTheDocument()
        expect(screen.queryByText('label.desarquivar')).not.toBeInTheDocument()
    })
})
