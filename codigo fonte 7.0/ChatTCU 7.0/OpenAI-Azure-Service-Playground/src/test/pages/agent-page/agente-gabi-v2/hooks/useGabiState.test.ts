import { renderHook, act, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter } from 'react-router-dom'
import React from 'react'

import { useGabiState } from '../../../../../pages/agent-page/agente-gabi-v2/hooks/useGabiState'
import { IChat } from '../../../../../infrastructure/utils/types'
import { IFolder, IFile } from '../../../../../shared/interfaces/Folder'

jest.mock('react-router-dom', () => ({
    ...jest.requireActual('react-router-dom'),
    useNavigate: jest.fn(() => jest.fn())
}))

jest.mock('@tanstack/react-query', () => ({
    ...jest.requireActual('@tanstack/react-query'),
    useQueryClient: jest.fn(() => ({
        invalidateQueries: jest.fn(),
        setQueryData: jest.fn(),
        getQueryData: jest.fn()
    }))
}))

jest.mock('../../../../../hooks/useUpload', () => ({
    useUpload: jest.fn(() => ({
        uploadedFiles: [],
        setUploadedFiles: jest.fn()
    }))
}))

jest.mock('../../../../../hooks/useFileDownload', () => ({
    useFileDownload: jest.fn(() => ({
        downloadSingleFile: jest.fn()
    }))
}))

jest.mock('../../../../../hooks/useChat', () => ({
    __esModule: true,
    default: jest.fn(() => ({
        startChat: jest.fn(),
        updateChat: jest.fn()
    }))
}))

jest.mock('../../../../../context/AlertContext', () => ({
    useAlert: jest.fn(() => ({
        alerts: [],
        handleAlert: jest.fn()
    }))
}))

jest.mock('../../../../../pages/agent-page/utils/scroll_util', () => ({
    useScrollUtil: jest.fn(() => ({
        shouldScrollToBottom: true,
        handleScroll: jest.fn(),
        handleArrow: jest.fn(),
        botaoSetaRef: { current: null },
        dividerRef: { current: null }
    }))
}))

jest.mock('../../../../../pages/agent-page/agente-gabi-v2/utils/GabiUtils', () => ({
    isAudioOrVideoFile: jest.fn(() => true),
    groupFilesByFolder: jest.fn(() => ({}))
}))

jest.mock('../../../../../pages/agent-page/agente-gabi-v2/services/GabiService', () => ({
    GabiService: jest.fn().mockImplementation(() => ({
        processMessage: jest.fn()
    }))
}))

jest.mock('../../../../../pages/agent-page/agente-gabi-v2/processors/ProcessGabi', () => ({
    GabiProcessor: jest.fn().mockImplementation(() => ({
        processMessage: jest.fn()
    }))
}))

import { useUpload } from '../../../../../hooks/useUpload'
import { useAlert } from '../../../../../context/AlertContext'
import { isAudioOrVideoFile, groupFilesByFolder } from '../../../../../pages/agent-page/agente-gabi-v2/utils/GabiUtils'
import { useScrollUtil } from '../../../../../pages/agent-page/utils/scroll_util'

const mockUseUpload = useUpload as jest.MockedFunction<typeof useUpload>
const mockUseAlert = useAlert as jest.MockedFunction<typeof useAlert>
const mockIsAudioOrVideoFile = isAudioOrVideoFile as jest.MockedFunction<typeof isAudioOrVideoFile>
const mockGroupFilesByFolder = groupFilesByFolder as jest.MockedFunction<typeof groupFilesByFolder>
const mockUseScrollUtil = useScrollUtil as jest.MockedFunction<typeof useScrollUtil>

const createWrapper = () => {
    const queryClient = new QueryClient({
        defaultOptions: {
            queries: { retry: false },
            mutations: { retry: false }
        }
    })

    return ({ children }: { children: React.ReactNode }) =>
        React.createElement(
            QueryClientProvider,
            { client: queryClient },
            React.createElement(BrowserRouter, null, children)
        )
}

const createMockFile = (overrides: Partial<IFile> = {}): IFile => ({
    id: 'file1',
    nome: 'test.mp3',
    usuario: 'test-user',
    st_removido: false,
    id_pasta_pai: 'folder1',
    data_criacao: new Date(),
    st_arquivo: true,
    tamanho: 1024,
    tipo_midia: 'audio/mp3',
    nome_blob: 'test.mp3',
    status: 'completed',
    selected: false,
    progress: 100,
    show: true,
    uploaded: true,
    ...overrides
})

const createMockFolder = (overrides: Partial<IFolder> = {}): IFolder => ({
    id: 'folder1',
    nome: 'Test Folder',
    usuario: 'test-user',
    st_removido: false,
    id_pasta_pai: '',
    data_criacao: new Date(),
    st_arquivo: false,
    tamanho: 0,
    tipo_midia: '',
    nome_blob: '',
    status: 'active',
    arquivos: [],
    open: false,
    selected: false,
    ...overrides
})

const createMockChat = (overrides: Partial<IChat> = {}): IChat => ({
    id: 'chat1',
    titulo: 'Test Chat',
    mensagens: [],
    isLoading: false,
    ...overrides
})

describe('useGabiState Hook', () => {
    const mockOnInitNewChat = jest.fn()
    const mockUpdateChatStream = jest.fn()
    const mockHandleAlert = jest.fn()
    const mockRemoveAlert = jest.fn()
    const mockSetUploadedFiles = jest.fn()

    beforeEach(() => {
        jest.clearAllMocks()

        mockUseUpload.mockReturnValue({
            uploadedFiles: [],
            setUploadedFiles: mockSetUploadedFiles
        })

        mockUseAlert.mockReturnValue({
            alerts: [],
            handleAlert: mockHandleAlert,
            removeAlert: mockRemoveAlert
        })

        mockUseScrollUtil.mockReturnValue({
            shouldScrollToBottom: jest.fn(() => true),
            handleScroll: jest.fn(),
            handleArrow: jest.fn(),
            botaoSetaRef: { current: null },
            dividerRef: { current: null }
        })

        mockIsAudioOrVideoFile.mockReturnValue(true)
        mockGroupFilesByFolder.mockReturnValue({})
    })

    describe('useEffect - uploadedFiles processing', () => {
        it('should process uploaded files and update availableFiles and groupedFiles', async () => {
            const mockFiles: IFolder[] = [
                createMockFolder({
                    id: 'folder1',
                    nome: 'Test Folder',
                    arquivos: [
                        createMockFile({
                            id: 'file1',
                            nome: 'test-audio.mp3',
                            tipo_midia: 'audio/mp3',
                            status: 'PRONTO'
                        }),
                        createMockFile({
                            id: 'file2',
                            nome: 'test-video.mp4',
                            tipo_midia: 'video/mp4',
                            status: 'PRONTO'
                        })
                    ]
                })
            ]

            const groupedFilesResult = {
                'Test Folder': [
                    {
                        id: 'file1',
                        name: 'test-audio.mp3',
                        folder: 'Test Folder',
                        folderId: 'folder1',
                        file: mockFiles[0].arquivos[0]
                    }
                ]
            }

            mockUseUpload.mockReturnValue({
                uploadedFiles: mockFiles,
                setUploadedFiles: mockSetUploadedFiles
            })

            mockGroupFilesByFolder.mockReturnValue(groupedFilesResult)

            const { result } = renderHook(() => useGabiState(null, mockOnInitNewChat, mockUpdateChatStream), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.state.availableFiles).toHaveLength(2)
                expect(result.current.state.groupedFiles).toEqual(groupedFilesResult)
            })

            expect(mockIsAudioOrVideoFile).toHaveBeenCalled()
            expect(mockGroupFilesByFolder).toHaveBeenCalledWith(
                expect.arrayContaining([
                    expect.objectContaining({
                        id: 'file1',
                        name: 'test-audio.mp3',
                        folder: 'Test Folder',
                        folderId: 'folder1'
                    }),
                    expect.objectContaining({
                        id: 'file2',
                        name: 'test-video.mp4',
                        folder: 'Test Folder',
                        folderId: 'folder1'
                    })
                ])
            )
        })
    })

    describe('useEffect - inputBoxOn logic for meeting flow', () => {
        it('should enable inputBox when chat exists with ata and no stream running', async () => {
            const mockChat = createMockChat({
                id: 'chat1',
                titulo: 'Test Chat',
                mensagens: [
                    {
                        codigo: 'test_ata',
                        conteudo: 'Reunião test',
                        papel: 'USER'
                    }
                ]
            })

            const { result } = renderHook(() => useGabiState(null, mockOnInitNewChat, mockUpdateChatStream), {
                wrapper: createWrapper()
            })

            act(() => {
                result.current.actions.setChat(mockChat)
                result.current.actions.setStreamRunning(false)
            })

            await waitFor(() => {
                expect(result.current.state.inputBoxOn).toBe(true)
            })
        })

        it('should disable inputBox when chat exists with reunião but no ata and stream not running', async () => {
            const mockChat = createMockChat({
                id: 'chat1',
                titulo: 'Test Chat',
                mensagens: [
                    {
                        codigo: 'test_msg',
                        conteudo: 'Reunião test',
                        papel: 'USER'
                    }
                ]
            })

            const { result } = renderHook(() => useGabiState(null, mockOnInitNewChat, mockUpdateChatStream), {
                wrapper: createWrapper()
            })

            act(() => {
                result.current.actions.setChat(mockChat)
                result.current.actions.setStreamRunning(false)
            })

            await waitFor(() => {
                expect(result.current.state.inputBoxOn).toBe(false)
            })
        })
    })

    describe('useEffect - activeChat processing', () => {
        it('should process activeChat and set appropriate states', async () => {
            const mockActiveChat = createMockChat({
                id: 'chat1',
                titulo: 'Test Chat',
                mensagens: [
                    {
                        papel: 'SYSTEM',
                        conteudo: 'System message'
                    },
                    {
                        papel: 'USER',
                        conteudo: 'audio',
                        arquivos_selecionados_prontos: ['file1']
                    },
                    {
                        papel: 'ASSISTANT',
                        conteudo: 'Response'
                    }
                ]
            })

            const { result } = renderHook(() => useGabiState(mockActiveChat, mockOnInitNewChat, mockUpdateChatStream), {
                wrapper: createWrapper()
            })

            const filteredMessages = mockActiveChat.mensagens.filter(msg => msg.papel !== 'SYSTEM')

            await waitFor(() => {
                expect(result.current.state.chatId).toBe('chat1')
                expect(result.current.state.chat).toEqual({
                    ...mockActiveChat,
                    mensagens: filteredMessages
                })
                expect(result.current.state.messages).toHaveLength(2) // Excluding SYSTEM message
                expect(result.current.state.fileType).toBe('audio')
                expect(result.current.state.selectedFile).toEqual({
                    id: 'file1',
                    name: '',
                    folder: '',
                    folderId: '',
                    file: { id: 'file1' }
                })
            })
        })
    })
})
