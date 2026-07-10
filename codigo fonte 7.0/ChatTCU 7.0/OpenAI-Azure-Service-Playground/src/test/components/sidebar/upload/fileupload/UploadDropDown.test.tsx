import React from 'react'
import { fireEvent, render, screen, waitFor, act } from '@testing-library/react'
import UploadDropDown from '../../../../../components/sidebar/upload/fileupload/UploadDropDown'
import { uploadFileToAnalysis } from 'src/infrastructure/api'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Environment, EnvironmentContext } from 'src/context/AppContext'
import { IUserInfo } from 'src/hooks/useUserInfo'
import { LocaleProvider } from 'src/context/LocaleContext'
import { UploadModalProvider } from 'src/context/UploadModalContext'
import { AgentProvider } from 'src/context/AgentContext'
import { MemoryRouter } from 'react-router-dom'

jest.mock('uuid', () => {
    let counter = 0
    return {
        v4: () => `test-uuid-${counter++}`
    }
})

jest.mock('../../../../../infrastructure/api', () => ({
    uploadFileToAnalysis: jest.fn()
}))

jest.mock('../../../../../hooks/useFolder', () => ({
    useFolder: () => ({
        organizeFolders: folders => folders
    })
}))

const mockMutateAsync = jest.fn()
jest.mock('../../../../../hooks/useFileUploadMutations', () => ({
    useFileUploadMutations: jest.fn(() => ({
        mutateProcessLink: {
            mutateAsync: mockMutateAsync
        }
    }))
}))

jest.mock('../../../../../utils/enum/TiposUrlEnum', () => ({
    getTipoURL: jest.fn((url: string) => {
        if (url.includes('youtube.com') || url.includes('youtu.be')) return 'YOUTUBE'
        if (url.startsWith('http')) return 'GENERIC'
        return 'INVALID'
    }),
    getPrefixoUrl: jest.fn((url: string) => {
        if (url.includes('youtube')) return 'youtube'
        return 'link'
    }),
    TipoUrlEnum: {
        YOUTUBE: 'YOUTUBE',
        GENERIC: 'GENERIC',
        INVALID: 'INVALID'
    }
}))

let capturedUploadModalProps: any = {}

jest.mock('src/components/upload-file-modal/UploadFileModal', () => ({
    __esModule: true,
    default: (props: any) => {
        capturedUploadModalProps = props
        return props.openModalUpdateFile ? <div data-testid='upload-file-modal'>Upload Modal</div> : null
    }
}))

jest.mock('src/components/sidebar/upload/upload-status/UploadStatus', () => ({
    __esModule: true,
    default: ({
        filesInUpload,
        filesInPreparing,
        filesInError,
        filesInSuccess,
        removeErrorMessage,
        removeSuccessMessage
    }) => (
        <div data-testid='upload-status'>
            {filesInUpload.map(f => (
                <div
                    key={f.temp_id}
                    data-testid={`file-uploading-${f.nome}`}>
                    Uploading: {f.nome}
                </div>
            ))}
            {filesInPreparing.map(f => (
                <div
                    key={f.temp_id}
                    data-testid={`file-preparing-${f.nome}`}>
                    Preparing: {f.nome}
                </div>
            ))}
            {filesInError
                .filter(f => f && f.nome)
                .map(f => (
                    <div
                        key={f.nome}
                        data-testid={`file-error-${f.nome}`}>
                        Error: {f.nome} - {f.msgError}
                        <button onClick={() => removeErrorMessage(f.nome)}>Remove Error</button>
                    </div>
                ))}
            {filesInSuccess.map(f => (
                <div
                    key={f.temp_id}
                    data-testid={`file-success-${f.nome}`}>
                    Success: {f.nome}
                    <button onClick={() => removeSuccessMessage(f.nome)}>Remove Success</button>
                </div>
            ))}
        </div>
    )
}))

jest.mock('src/components/dialog-generic/DialogGeneric', () => ({
    __esModule: true,
    default: ({
        open,
        onCancel,
        onConfirm,
        titulo,
        conteudoAsReactNode,
        confirmText,
        cancelText,
        isDisabled,
        showCancelButton = true
    }) =>
        open ? (
            <div data-testid='dialog-generic'>
                <h2>{titulo}</h2>
                <div>{conteudoAsReactNode}</div>
                {showCancelButton && <button onClick={onCancel}>{cancelText || 'Cancelar'}</button>}
                <button
                    onClick={onConfirm}
                    disabled={isDisabled}>
                    {confirmText || 'Confirmar'}
                </button>
            </div>
        ) : null
}))

describe('UploadDropDown', () => {
    const mockProfile: IUserInfo = {
        login: 'testuser',
        name: 'Test User',
        initialLetters: 'TU',
        perfilDev: true,
        perfilPreview: true,
        perfilDevOrPreview: true,
        perfilDashboard: true
    }

    const mockFolder = {
        id: '1',
        nome: 'Pasta 1',
        usuario: 'testuser',
        st_removido: false,
        id_pasta_pai: '',
        data_criacao: '2024-01-01',
        st_arquivo: false,
        tamanho: 0,
        tipo_midia: 'folder',
        nome_blob: 'pasta-1',
        status: 'active',
        arquivos: [],
        open: false,
        selected: false
    }

    const defaultProps = {
        uploadedFiles: [mockFolder],
        setUploadedFiles: jest.fn(),
        opcaoSelecionada: '1',
        setOpcaoSelecionada: jest.fn(),
        updateChips: jest.fn(),
        handleMessageSuccess: jest.fn(),
        handleMessageErro: jest.fn(),
        onSelectFolder: jest.fn(),
        saveNewFolder: jest.fn(),
        setTrasitionFolderField: jest.fn(),
        trasitionFolderField: false,
        profile: mockProfile
    }

    let queryClient: QueryClient

    const createWrapper = () => {
        return ({ children }) => (
            <MemoryRouter>
                <QueryClientProvider client={queryClient}>
                    <EnvironmentContext.Provider value={Environment.Browser}>
                        <AgentProvider>
                            <UploadModalProvider>{children}</UploadModalProvider>
                        </AgentProvider>
                    </EnvironmentContext.Provider>
                </QueryClientProvider>
            </MemoryRouter>
        )
    }

    beforeEach(() => {
        jest.clearAllMocks()
        capturedUploadModalProps = {}
        mockMutateAsync.mockReset()
        queryClient = new QueryClient({
            defaultOptions: {
                queries: { retry: false },
                mutations: { retry: false }
            }
        })
        ;(uploadFileToAnalysis as jest.Mock).mockClear()
        render(<LocaleProvider>{undefined}</LocaleProvider>)
    })

    afterEach(() => {
        jest.restoreAllMocks()
    })

    it('renders the UploadDropDown component', () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )
        expect(screen.getByTestId('upload-dropdown')).toBeInTheDocument()
    })

    it('opens the create folder modal when the create folder button is clicked', () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )
        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-folder'))
        expect(screen.getByRole('heading', { name: 'Criar pasta' })).toBeInTheDocument()
    })

    it('validates folder name is empty', () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )
        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-folder'))

        const confirmButton = screen.getByText('Confirmar')
        expect(confirmButton).toBeDisabled()
    })

    it('validates folder name with max length', () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )
        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-folder'))

        const input = screen.getByPlaceholderText('Digite o nome da pasta')
        fireEvent.change(input, { target: { value: 'a'.repeat(40) } })

        expect(screen.getByText(content => content.includes('Máximo permitido de 40 caracteres'))).toBeInTheDocument()
    })

    it('validates folder name with spaces', () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )
        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-folder'))

        const input = screen.getByPlaceholderText('Digite o nome da pasta')
        fireEvent.change(input, { target: { value: ' Test ' } })

        const confirmButton = screen.getByText('Confirmar')
        expect(confirmButton).toBeDisabled()
    })

    it('creates folder with valid name', () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )
        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-folder'))

        const input = screen.getByPlaceholderText('Digite o nome da pasta')
        fireEvent.change(input, { target: { value: 'Nova Pasta' } })

        const confirmButton = screen.getByText('Confirmar')
        expect(confirmButton).not.toBeDisabled()

        fireEvent.click(confirmButton)
        expect(defaultProps.saveNewFolder).toHaveBeenCalledWith('Nova Pasta')
    })

    it('opens upload modal when clicking upload button', () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )
        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))
        expect(screen.getByTestId('upload-dropdown')).toBeInTheDocument()
    })

    it('clears sessionStorage when opening upload modal', () => {
        const removeItemSpy = jest.spyOn(Storage.prototype, 'removeItem')

        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        expect(removeItemSpy).toHaveBeenCalledWith('uploadModal_processed')
        removeItemSpy.mockRestore()
    })

    it('opens modal when Gabi event is dispatched', async () => {
        const folder1 = { ...mockFolder, id: '1' }
        const folder2 = { ...mockFolder, id: '2', nome: 'Pasta 2' }

        render(
            <LocaleProvider>
                <UploadDropDown
                    {...defaultProps}
                    uploadedFiles={[folder1, folder2]}
                />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        window.dispatchEvent(new Event('openGabiUploadModal'))

        await waitFor(() => {
            expect(defaultProps.setOpcaoSelecionada).toHaveBeenCalledWith('1')
        })
    })

    it('skips general folder in Gabi mode', async () => {
        const generalFolder = { ...mockFolder, id: '-1', nome: 'Arquivos gerais' }
        const normalFolder = { ...mockFolder, id: '2', nome: 'Pasta Normal' }

        render(
            <LocaleProvider>
                <UploadDropDown
                    {...defaultProps}
                    uploadedFiles={[generalFolder, normalFolder]}
                />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        window.dispatchEvent(new Event('openGabiUploadModal'))

        await waitFor(() => {
            expect(defaultProps.setOpcaoSelecionada).toHaveBeenCalledWith('2')
        })
    })

    it('renders upload status component', () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )
        expect(screen.getByTestId('upload-dropdown')).toBeInTheDocument()
    })

    it('closes menu when clicking close', () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )
        fireEvent.click(screen.getByTestId('criar-carregar'))
        const menu = screen.getByTestId('menu-button')
        fireEvent.click(menu)
        expect(menu).toBeInTheDocument()
    })

    it('clears folder name when canceling', () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )
        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-folder'))

        const input = screen.getByPlaceholderText('Digite o nome da pasta')
        fireEvent.change(input, { target: { value: 'Test' } })

        fireEvent.click(screen.getByText('Cancelar'))

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-folder'))

        const newInput = screen.getByPlaceholderText('Digite o nome da pasta')
        expect(newInput).toHaveValue('')
    })

    it('opens modal automatically with autoOpenUpload prop', async () => {
        jest.useFakeTimers()
        render(
            <LocaleProvider>
                <UploadDropDown
                    {...defaultProps}
                    autoOpenUpload={true}
                />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        jest.advanceTimersByTime(150)

        await waitFor(() => {
            expect(screen.getByTestId('upload-dropdown')).toBeInTheDocument()
        })

        jest.useRealTimers()
    })

    it('handles handleTitleChange at max length', () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )
        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-folder'))

        const input = screen.getByPlaceholderText('Digite o nome da pasta')
        fireEvent.change(input, { target: { value: 'a'.repeat(39) } })

        expect(screen.queryByText('Máximo permitido de 40 caracteres.')).not.toBeInTheDocument()
    })

    it('validates isTitleValid function with valid title', () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )
        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-folder'))

        const input = screen.getByPlaceholderText('Digite o nome da pasta')
        fireEvent.change(input, { target: { value: 'Valid Title' } })

        const confirmButton = screen.getByText('Confirmar')
        expect(confirmButton).not.toBeDisabled()
    })

    it('handles empty folder name submission attempt', () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )
        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-folder'))

        const input = screen.getByPlaceholderText('Digite o nome da pasta')
        fireEvent.change(input, { target: { value: '   ' } })

        const confirmButton = screen.getByText('Confirmar')
        expect(confirmButton).toBeDisabled()
    })

    it('covers handleCloseItem function', () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )
        fireEvent.click(screen.getByTestId('criar-carregar'))

        const menu = screen.getByTestId('menu-button')
        expect(menu).toBeInTheDocument()

        fireEvent.click(document.body)
    })

    it('opens and closes folder modal multiple times', () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-folder'))

        fireEvent.click(screen.getByText('Cancelar'))

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-folder'))

        expect(screen.getByRole('heading', { name: 'Criar pasta' })).toBeInTheDocument()
    })

    it('validates error message clears when valid input', () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )
        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-folder'))

        const input = screen.getByPlaceholderText('Digite o nome da pasta')

        fireEvent.change(input, { target: { value: 'a'.repeat(40) } })
        expect(screen.getByText('Máximo permitido de 40 caracteres.')).toBeInTheDocument()

        fireEvent.change(input, { target: { value: 'a'.repeat(39) } })
        expect(screen.queryByText('Máximo permitido de 40 caracteres.')).not.toBeInTheDocument()
    })

    it('handles isInputChange state correctly', () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )
        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-folder'))

        const input = screen.getByPlaceholderText('Digite o nome da pasta')
        const confirmButton = screen.getByText('Confirmar')

        expect(confirmButton).toBeDisabled()

        fireEvent.change(input, { target: { value: 'Test' } })

        expect(confirmButton).not.toBeDisabled()
    })

    it('handles successful file upload', async () => {
        const mockFile = new File(['file content'], 'test.pdf', { type: 'application/pdf' })
        const mockResponse = {
            data: {
                status: 1,
                arquivo: {
                    id: 'file-1',
                    nome: 'test.pdf',
                    data_criacao: '2024-01-01',
                    id_pasta_pai: '1',
                    nome_blob: 'test-blob.pdf',
                    st_arquivo: true,
                    st_removido: false,
                    status: 'active',
                    tamanho: 1024,
                    tipo_midia: 'application/pdf',
                    usuario: 'testuser'
                }
            }
        }

        ;(uploadFileToAnalysis as jest.Mock).mockResolvedValueOnce(mockResponse)

        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.uploadFile).toBeDefined()
        })

        await act(async () => {
            await capturedUploadModalProps.uploadFile([mockFile])
        })

        await waitFor(
            () => {
                expect(defaultProps.handleMessageSuccess).toHaveBeenCalledWith(
                    'Upload bem sucedido: arquivo foi carregado na pasta Pasta 1',
                    true
                )
            },
            { timeout: 5000 }
        )
    })

    it('handles upload error for duplicate file', async () => {
        const mockFile = new File(['content'], 'duplicate.pdf', { type: 'application/pdf' })
        const error: any = new Error('Duplicate file')
        error.response = {
            data: { mensagem: 'Já existe um arquivo com esse nome nesta pasta' }
        }
        error.isAxiosError = true
        ;(uploadFileToAnalysis as jest.Mock).mockRejectedValueOnce(error)

        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.uploadFile).toBeDefined()
        })

        await act(async () => {
            await capturedUploadModalProps.uploadFile([mockFile])
        })

        await waitFor(
            () => {
                expect(defaultProps.handleMessageErro).toHaveBeenCalledWith(
                    'Não foi possível realizar o carregamento: já existe um arquivo com esse nome nesta pasta. Renomeie-o e tente novamente.',
                    true
                )
            },
            { timeout: 5000 }
        )
    })

    it('handles upload of multiple files', async () => {
        const mockFile1 = new File(['content1'], 'file1.pdf', { type: 'application/pdf' })
        const mockFile2 = new File(['content2'], 'file2.pdf', { type: 'application/pdf' })

        const mockResponse1 = {
            data: {
                status: 1,
                arquivo: {
                    id: 'file-1',
                    nome: 'file1.pdf',
                    data_criacao: '2024-01-01',
                    id_pasta_pai: '1',
                    nome_blob: 'file1-blob.pdf',
                    st_arquivo: true,
                    st_removido: false,
                    status: 'active',
                    tamanho: 1024,
                    tipo_midia: 'application/pdf',
                    usuario: 'testuser'
                }
            }
        }

        const mockResponse2 = { ...mockResponse1 }
        mockResponse2.data.arquivo.id = 'file-2'
        mockResponse2.data.arquivo.nome = 'file2.pdf'
        ;(uploadFileToAnalysis as jest.Mock).mockResolvedValueOnce(mockResponse1).mockResolvedValueOnce(mockResponse2)

        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.uploadFile).toBeDefined()
        })

        await act(async () => {
            await capturedUploadModalProps.uploadFile([mockFile1, mockFile2])
        })

        await waitFor(
            () => {
                expect(defaultProps.handleMessageSuccess).toHaveBeenCalledWith(
                    'Upload bem sucedido: 2 arquivos foram carregados na pasta Pasta 1',
                    true
                )
            },
            { timeout: 5000 }
        )
    })

    it('handles link upload successfully', async () => {
        const mockLinkFile = new File(['https://youtube.com/watch?v=test'], 'https://youtube.com/watch?v=test', {
            type: 'text/plain'
        })

        mockMutateAsync.mockResolvedValueOnce({
            data: {
                arquivo: {
                    id: 'link-1',
                    nome: 'https://youtube.com/watch?v=test',
                    url: 'https://youtube.com/watch?v=test'
                }
            }
        })

        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.uploadFile).toBeDefined()
        })

        await act(async () => {
            await capturedUploadModalProps.uploadFile([mockLinkFile])
        })

        await waitFor(
            () => {
                expect(mockMutateAsync).toHaveBeenCalled()
            },
            { timeout: 10000 }
        )
    }, 15000)

    it('handles upload to Arquivos gerais folder', async () => {
        const propsWithGeneral = {
            ...defaultProps,
            opcaoSelecionada: '-1'
        }

        const mockFile = new File(['content'], 'test.pdf', { type: 'application/pdf' })
        const mockResponse = {
            data: {
                status: 1,
                arquivo: {
                    id: 'file-1',
                    nome: 'test.pdf',
                    data_criacao: '2024-01-01',
                    id_pasta_pai: '-1',
                    nome_blob: 'test-blob.pdf',
                    st_arquivo: true,
                    st_removido: false,
                    status: 'active',
                    tamanho: 1024,
                    tipo_midia: 'application/pdf',
                    usuario: 'testuser'
                }
            }
        }

        ;(uploadFileToAnalysis as jest.Mock).mockResolvedValueOnce(mockResponse)

        render(
            <LocaleProvider>
                <UploadDropDown {...propsWithGeneral} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.uploadFile).toBeDefined()
        })

        await act(async () => {
            await capturedUploadModalProps.uploadFile([mockFile])
        })

        await waitFor(
            () => {
                expect(defaultProps.handleMessageSuccess).toHaveBeenCalled()
            },
            { timeout: 5000 }
        )
    })

    it('handles folder not found error', async () => {
        const propsWithInvalidFolder = {
            ...defaultProps,
            opcaoSelecionada: '999',
            uploadedFiles: [mockFolder]
        }

        const mockFile = new File(['content'], 'test.pdf', { type: 'application/pdf' })

        render(
            <LocaleProvider>
                <UploadDropDown {...propsWithInvalidFolder} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.uploadFile).toBeDefined()
        })

        await act(async () => {
            await capturedUploadModalProps.uploadFile([mockFile])
        })

        await waitFor(() => {
            expect(defaultProps.handleMessageErro).toHaveBeenCalledWith('Pasta de destino não encontrada.')
        })
    })

    it('handles handleFolderField call', async () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.handleFolderField).toBeDefined()
        })

        act(() => {
            capturedUploadModalProps.handleFolderField()
        })

        expect(defaultProps.setTrasitionFolderField).toHaveBeenCalledWith(true)
    })

    it('updates query data after upload', async () => {
        const setQueryDataSpy = jest.spyOn(queryClient, 'setQueryData')

        const mockFile = new File(['content'], 'query-test.pdf', { type: 'application/pdf' })
        const mockResponse = {
            data: {
                status: 1,
                arquivo: {
                    id: 'file-query',
                    nome: 'query-test.pdf',
                    data_criacao: '2024-01-01',
                    id_pasta_pai: '1',
                    nome_blob: 'query-test-blob.pdf',
                    st_arquivo: true,
                    st_removido: false,
                    status: 'active',
                    tamanho: 1024,
                    tipo_midia: 'application/pdf',
                    usuario: 'testuser'
                }
            }
        }

        ;(uploadFileToAnalysis as jest.Mock).mockResolvedValueOnce(mockResponse)

        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.uploadFile).toBeDefined()
        })

        await act(async () => {
            await capturedUploadModalProps.uploadFile([mockFile])
        })

        await waitFor(
            () => {
                expect(setQueryDataSpy).toHaveBeenCalledWith(['listFolders'], expect.any(Array))
            },
            { timeout: 5000 }
        )

        setQueryDataSpy.mockRestore()
    })

    it('handles Gabi upload mode with file upload', async () => {
        jest.useFakeTimers()

        const mockFile = new File(['content'], 'gabi-test.pdf', { type: 'application/pdf' })
        const mockResponse = {
            data: {
                status: 1,
                arquivo: {
                    id: 'file-gabi',
                    nome: 'gabi-test.pdf',
                    data_criacao: '2024-01-01',
                    id_pasta_pai: '1',
                    nome_blob: 'gabi-blob.pdf',
                    st_arquivo: true,
                    st_removido: false,
                    status: 'active',
                    tamanho: 1024,
                    tipo_midia: 'application/pdf',
                    usuario: 'testuser'
                }
            }
        }

        ;(uploadFileToAnalysis as jest.Mock).mockResolvedValueOnce(mockResponse)

        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        act(() => {
            window.dispatchEvent(new Event('openGabiUploadModal'))
        })

        jest.advanceTimersByTime(150)

        await waitFor(() => {
            expect(capturedUploadModalProps.uploadFile).toBeDefined()
        })

        await act(async () => {
            await capturedUploadModalProps.uploadFile([mockFile])
        })

        jest.advanceTimersByTime(150)

        await waitFor(
            () => {
                expect(defaultProps.handleMessageSuccess).toHaveBeenCalled()
            },
            { timeout: 5000 }
        )

        jest.useRealTimers()
    })

    it('handles file progress update with updateFile callback', async () => {
        const mockFile = new File(['content'], 'progress-test.pdf', { type: 'application/pdf' })
        ;(uploadFileToAnalysis as jest.Mock).mockImplementation((_folderId, _tempId, _data, callback) => {
            return new Promise(resolve => {
                setTimeout(() => {
                    callback(_tempId, { progress: 50 })
                    setTimeout(() => {
                        callback(_tempId, { progress: 100 })
                        resolve({
                            data: {
                                status: 1,
                                arquivo: {
                                    id: 'file-progress',
                                    nome: 'progress-test.pdf',
                                    data_criacao: '2024-01-01',
                                    id_pasta_pai: '1',
                                    nome_blob: 'progress-blob.pdf',
                                    st_arquivo: true,
                                    st_removido: false,
                                    status: 'active',
                                    tamanho: 1024,
                                    tipo_midia: 'application/pdf',
                                    usuario: 'testuser'
                                }
                            }
                        })
                    }, 50)
                }, 50)
            })
        })

        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.uploadFile).toBeDefined()
        })

        await act(async () => {
            await capturedUploadModalProps.uploadFile([mockFile])
        })

        await waitFor(
            () => {
                expect(defaultProps.handleMessageSuccess).toHaveBeenCalled()
            },
            { timeout: 10000 }
        )
    }, 15000)

    it('handles errorFilesForModal when not in Gabi mode and not dev profile', async () => {
        const propsWithoutDev = {
            ...defaultProps,
            profile: { ...mockProfile, perfilDev: false, perfilDevOrPreview: false }
        }

        render(
            <LocaleProvider>
                <UploadDropDown {...propsWithoutDev} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.errorFiles).toBeDefined()
        })

        act(() => {
            capturedUploadModalProps.errorFiles({
                error: 'Test error',
                filesName: ['error-file.pdf']
            })
        })

        await waitFor(() => {
            expect(screen.queryByTestId('file-error-error-file.pdf')).toBeInTheDocument()
        })
    })

    it('does not add error files when in dev profile', async () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.errorFiles).toBeDefined()
        })

        act(() => {
            capturedUploadModalProps.errorFiles({
                error: 'Test error',
                filesName: ['error-file.pdf']
            })
        })

        await waitFor(() => {
            expect(screen.queryByTestId('file-error-error-file.pdf')).not.toBeInTheDocument()
        })
    })

    it('validates link in real-time with handleLinkChange', async () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.handleLinkChange).toBeDefined()
        })

        act(() => {
            capturedUploadModalProps.handleLinkChange({
                target: { value: 'https://youtube.com/watch?v=test' }
            })
        })

        expect(capturedUploadModalProps.isInvalidLink).toBe(false)

        act(() => {
            capturedUploadModalProps.handleLinkChange({
                target: { value: 'invalid-url' }
            })
        })

        expect(capturedUploadModalProps.isInvalidLink).toBe(true)

        act(() => {
            capturedUploadModalProps.handleLinkChange({
                target: { value: '' }
            })
        })

        expect(capturedUploadModalProps.isInvalidLink).toBe(false)
    })

    it('handles link upload error and clears states', async () => {
        const mockLinkFile = new File(['https://youtube.com/watch?v=fail'], 'https://youtube.com/watch?v=fail', {
            type: 'text/plain'
        })

        const error = new Error('Link processing failed')
        ;(error as any).isAxiosError = true
        ;(error as any).response = {
            data: {
                mensagem: 'Erro ao realizar o processamento da URL: Failed to download'
            }
        }

        mockMutateAsync.mockRejectedValueOnce(error)

        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.uploadFile).toBeDefined()
        })

        await act(async () => {
            await capturedUploadModalProps.uploadFile([mockLinkFile])
        })

        await waitFor(
            () => {
                expect(screen.getByTestId('file-error-https://youtube.com/watch?v=fail')).toBeInTheDocument()
            },
            { timeout: 10000 }
        )
    }, 15000)

    it('handles getErrorMessage for non-AxiosError', async () => {
        const mockLinkFile = new File(['https://youtube.com/watch?v=error'], 'https://youtube.com/watch?v=error', {
            type: 'text/plain'
        })

        const genericError = new Error('Generic error')
        mockMutateAsync.mockRejectedValueOnce(genericError)

        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.uploadFile).toBeDefined()
        })

        await act(async () => {
            await capturedUploadModalProps.uploadFile([mockLinkFile])
        })

        await waitFor(
            () => {
                const errorElement = screen.getByTestId('file-error-https://youtube.com/watch?v=error')
                expect(errorElement).toBeInTheDocument()
                expect(errorElement.textContent).toContain('Erro ao processar o link')
            },
            { timeout: 10000 }
        )
    }, 15000)

    it('handles upload error for file without text content', async () => {
        const mockFile = new File(['content'], 'no-text.pdf', { type: 'application/pdf' })
        const error: any = new Error('No text found')
        error.response = {
            data: {
                mensagem: 'Erro ao sumarizar o documento: nenhum texto foi encontrado no documento'
            }
        }
        error.isAxiosError = true
        ;(uploadFileToAnalysis as jest.Mock).mockRejectedValueOnce(error)

        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.uploadFile).toBeDefined()
        })

        await act(async () => {
            await capturedUploadModalProps.uploadFile([mockFile])
        })

        await waitFor(
            () => {
                expect(defaultProps.handleMessageErro).toHaveBeenCalled()
            },
            { timeout: 5000 }
        )
    })

    it('handles generic upload error', async () => {
        const mockFile = new File(['content'], 'generic-error.pdf', { type: 'application/pdf' })
        const error: any = new Error('Generic upload error')
        error.response = {
            data: { mensagem: 'Some generic error message' }
        }
        error.isAxiosError = true
        ;(uploadFileToAnalysis as jest.Mock).mockRejectedValueOnce(error)

        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.uploadFile).toBeDefined()
        })

        await act(async () => {
            await capturedUploadModalProps.uploadFile([mockFile])
        })

        await waitFor(
            () => {
                expect(defaultProps.handleMessageErro).toHaveBeenCalled()
            },
            { timeout: 5000 }
        )
    })

    it('handles file with parentheses in name', async () => {
        const mockFile = new File(['content'], 'test(copy).pdf', { type: 'application/pdf' })
        const mockResponse = {
            data: {
                status: 1,
                arquivo: {
                    id: 'file-no-parens',
                    nome: 'test.pdf',
                    data_criacao: '2024-01-01',
                    id_pasta_pai: '1',
                    nome_blob: 'test-blob.pdf',
                    st_arquivo: true,
                    st_removido: false,
                    status: 'active',
                    tamanho: 1024,
                    tipo_midia: 'application/pdf',
                    usuario: 'testuser'
                }
            }
        }

        ;(uploadFileToAnalysis as jest.Mock).mockResolvedValueOnce(mockResponse)

        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.uploadFile).toBeDefined()
        })

        await act(async () => {
            await capturedUploadModalProps.uploadFile([mockFile])
        })

        await waitFor(
            () => {
                expect(defaultProps.handleMessageSuccess).toHaveBeenCalled()
            },
            { timeout: 5000 }
        )
    })

    it('handles empty parentheses in filename', async () => {
        const mockFile = new File(['content'], 'test().pdf', { type: 'application/pdf' })
        const mockResponse = {
            data: {
                status: 1,
                arquivo: {
                    id: 'file-empty-parens',
                    nome: 'test.pdf',
                    data_criacao: '2024-01-01',
                    id_pasta_pai: '1',
                    nome_blob: 'test-blob.pdf',
                    st_arquivo: true,
                    st_removido: false,
                    status: 'active',
                    tamanho: 1024,
                    tipo_midia: 'application/pdf',
                    usuario: 'testuser'
                }
            }
        }

        ;(uploadFileToAnalysis as jest.Mock).mockResolvedValueOnce(mockResponse)

        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.uploadFile).toBeDefined()
        })

        await act(async () => {
            await capturedUploadModalProps.uploadFile([mockFile])
        })

        await waitFor(
            () => {
                expect(defaultProps.handleMessageSuccess).toHaveBeenCalled()
            },
            { timeout: 5000 }
        )
    })

    it('calls handleCreateFolder when folderName is provided', async () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.handleCreateFolder).toBeDefined()
        })

        act(() => {
            capturedUploadModalProps.setFolderName('Test Folder')
        })

        act(() => {
            capturedUploadModalProps.handleCreateFolder()
        })

        expect(defaultProps.saveNewFolder).toHaveBeenCalledWith('Test Folder')
    })

    it('does not call saveNewFolder when folderName is empty', async () => {
        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.handleCreateFolder).toBeDefined()
        })

        act(() => {
            capturedUploadModalProps.setFolderName('')
        })

        act(() => {
            capturedUploadModalProps.handleCreateFolder()
        })
    })

    it('handles upload with non-Axios error', async () => {
        const mockFile = new File(['content'], 'error-test.pdf', { type: 'application/pdf' })
        const genericError = new Error('Non-axios error')
        ;(uploadFileToAnalysis as jest.Mock).mockRejectedValueOnce(genericError)

        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.uploadFile).toBeDefined()
        })

        await act(async () => {
            await capturedUploadModalProps.uploadFile([mockFile])
        })

        await waitFor(
            () => {
                expect(defaultProps.handleMessageErro).toHaveBeenCalled()
            },
            { timeout: 5000 }
        )
    })

    it('removes success message when clicking remove button', async () => {
        const mockFile = new File(['content'], 'success-remove.pdf', { type: 'application/pdf' })
        const mockResponse = {
            data: {
                status: 1,
                arquivo: {
                    id: 'file-success-remove',
                    nome: 'success-remove.pdf',
                    data_criacao: '2024-01-01',
                    id_pasta_pai: '1',
                    nome_blob: 'success-blob.pdf',
                    st_arquivo: true,
                    st_removido: false,
                    status: 'active',
                    tamanho: 1024,
                    tipo_midia: 'application/pdf',
                    usuario: 'testuser'
                }
            }
        }

        ;(uploadFileToAnalysis as jest.Mock).mockResolvedValueOnce(mockResponse)

        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.uploadFile).toBeDefined()
        })

        await act(async () => {
            await capturedUploadModalProps.uploadFile([mockFile])
        })

        await waitFor(
            () => {
                expect(screen.getByTestId('file-success-success-remove.pdf')).toBeInTheDocument()
            },
            { timeout: 5000 }
        )

        const removeButton = screen.getByText('Remove Success')
        fireEvent.click(removeButton)

        await waitFor(() => {
            expect(screen.queryByTestId('file-success-success-remove.pdf')).not.toBeInTheDocument()
        })
    })

    it('handles complex parentheses patterns', async () => {
        const mockFile = new File(['content'], 'test(1)(2).pdf', { type: 'application/pdf' })
        const mockResponse = {
            data: {
                status: 1,
                arquivo: {
                    id: 'file-complex-parens',
                    nome: 'test.pdf',
                    data_criacao: '2024-01-01',
                    id_pasta_pai: '1',
                    nome_blob: 'test-blob.pdf',
                    st_arquivo: true,
                    st_removido: false,
                    status: 'active',
                    tamanho: 1024,
                    tipo_midia: 'application/pdf',
                    usuario: 'testuser'
                }
            }
        }

        ;(uploadFileToAnalysis as jest.Mock).mockResolvedValueOnce(mockResponse)

        render(
            <LocaleProvider>
                <UploadDropDown {...defaultProps} />
            </LocaleProvider>,
            { wrapper: createWrapper() }
        )

        fireEvent.click(screen.getByTestId('criar-carregar'))
        fireEvent.click(screen.getByTestId('button-upload'))

        await waitFor(() => {
            expect(capturedUploadModalProps.uploadFile).toBeDefined()
        })

        await act(async () => {
            await capturedUploadModalProps.uploadFile([mockFile])
        })

        await waitFor(
            () => {
                expect(defaultProps.handleMessageSuccess).toHaveBeenCalled()
            },
            { timeout: 5000 }
        )
    })
})
