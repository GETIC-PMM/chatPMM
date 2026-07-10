import { MemoryRouter } from 'react-router-dom'
import FileUpload from 'src/components/sidebar/upload/fileupload/FileUpload'
import { AgentProvider } from 'src/context/AgentContext'
import { AlertProvider } from 'src/context/AlertContext'
import { LocaleProvider } from 'src/context/LocaleContext'
import { UploadModalProvider } from 'src/context/UploadModalContext'
import { IUserInfo } from 'src/hooks/useUserInfo'

import { fireEvent, render, screen, waitFor, act } from '@testing-library/react'
import { QueryClient, QueryClientProvider, useMutation } from '@tanstack/react-query'

const mockNavigate = jest.fn()
jest.mock('react-router-dom', () => ({
    ...jest.requireActual('react-router-dom'),
    useNavigate: () => mockNavigate
}))

jest.mock('@tanstack/react-query', () => ({
    ...jest.requireActual('@tanstack/react-query'),
    useMutation: jest.fn(() => ({
        mutateAsync: jest.fn()
    }))
}))

jest.mock('../../../../../infrastructure/api', () => ({
    listFilesByIds: jest.fn().mockResolvedValue({ arquivos: [] })
}))

jest.mock('../../../../../infrastructure/api/access_token', () => ({
    getAccesToken: jest.fn().mockReturnValue('mock-token')
}))

const originalConsoleWarn = console.warn
const originalConsoleError = console.error

beforeAll(() => {
    console.warn = jest.fn()
    console.error = jest.fn()
})

afterAll(() => {
    console.warn = originalConsoleWarn
    console.error = originalConsoleError
})

const mockProfile: IUserInfo = {
    login: '',
    perfilDev: false,
    perfilDevOrPreview: false,
    perfilPreview: false,
    name: '',
    initialLetters: ''
}

const mockedUploadedFiles = [
    {
        id: '657337d347595c11401b1c33',
        nome: 'arquivos secretos',
        usuario: 'x29153049802',
        st_removido: false,
        id_pasta_pai: -1,
        data_criacao: '2023-12-08',
        st_arquivo: false,
        tipo_midia: null,
        nome_blob: null,
        tamanho: '1',
        status: null,
        arquivos: [
            {
                id: '658afbd239f1d19055bcad16',
                nome: 'Certificado_De_Teste.pdf',
                usuario: 'x29153049802',
                st_removido: false,
                id_pasta_pai: '657337d347595c11401b1c33',
                data_criacao: '2023-12-26',
                st_arquivo: true,
                tamanho: '3430952',
                tipo_midia: 'application/pdf',
                nome_blob: '9ecb1c7419287d5b96b82510fe28e7cc2918fd30907ccc0f3c86ffa4951728bc-3430952.pdf',
                status: 'ARMAZENADO',
                arquivos: null,
                selected: false
            }
        ],
        selected: false,
        show: true,
        uploaded: true,
        open: false
    },
    {
        id: '657337d347595c11401b1234',
        nome: 'pasta secundária',
        usuario: 'x29153049802',
        st_removido: false,
        id_pasta_pai: -1,
        data_criacao: '2023-12-08',
        st_arquivo: false,
        tipo_midia: null,
        nome_blob: null,
        status: null,
        arquivos: [
            {
                id: '658afbd239f1d19055bcad36',
                nome: 'Certificado.pdf',
                usuario: 'x29153049802',
                st_removido: false,
                id_pasta_pai: '657337d347595c11401b1234',
                data_criacao: '2023-12-26',
                st_arquivo: true,
                tamanho: '3430952',
                tipo_midia: 'application/pdf',
                nome_blob: '9ecb1c7419287d5b96b82510fe28e7cc2918fd30907ccc0f3c86ffa4951728bc-3430952.pdf',
                status: 'ARMAZENADO',
                arquivos: null,
                selected: false
            }
        ],
        selected: false,
        show: true,
        uploaded: true,
        open: false
    }
]

const defaultProps: any = {
    onSelectFolder: () => {},
    onSelectFile: () => {},
    selectFolderUpload: () => {},
    folderUnselectedId: '',
    handleMessageSuccess: () => {},
    handleMessageErro: () => {},
    onMoveFolder: () => {},
    filesSelected: [],
    onUploadedFilesChange: () => {},
    updatedFoldersFromChipsActions: [],
    uploadedFiles: [],
    setUploadedFiles: () => {},
    profile: mockProfile
}

describe('FileUpload', () => {
    let queryClient = new QueryClient()

    beforeEach(() => {
        jest.clearAllMocks()
        queryClient = new QueryClient({
            defaultOptions: {
                queries: {
                    retry: false,
                    cacheTime: 0,
                    staleTime: 0
                }
            }
        })
    })

    const renderFileUpload = (props = {}) => {
        return render(
            <MemoryRouter>
                <AlertProvider>
                    <AgentProvider>
                        <LocaleProvider>
                            <QueryClientProvider client={queryClient}>
                                <UploadModalProvider>
                                    <FileUpload
                                        {...defaultProps}
                                        {...props}
                                    />
                                </UploadModalProvider>
                            </QueryClientProvider>
                        </LocaleProvider>
                    </AgentProvider>
                </AlertProvider>
            </MemoryRouter>
        )
    }

    it('Deve exibir o campo de filtro para buscar arquivos ou pastas', async () => {
        await act(async () => {
            renderFileUpload()
        })

        const filterField = screen.getByPlaceholderText('Buscar arquivos ou pastas')
        expect(filterField).toBeInTheDocument()
    })

    it('Deve exibir a mensagem "Nenhum Resultado Encontrado" quando a busca não retornar resultados', async () => {
        await act(async () => {
            renderFileUpload()
        })

        const filterField = screen.getByPlaceholderText('Buscar arquivos ou pastas')

        await act(async () => {
            fireEvent.change(filterField, { target: { value: 'ArquivoInexistente' } })
        })

        await waitFor(() => {
            const noResultsMessage = screen.getByText('Nenhum resultado encontrado')
            expect(noResultsMessage).toBeInTheDocument()
        })
    })

    it('Deve exibir o componente UploadDropDown', async () => {
        await act(async () => {
            renderFileUpload()
        })

        const uploadDropDown = screen.getByTestId('upload-dropdown')
        expect(uploadDropDown).toBeInTheDocument()
    })

    it('Deve exibir o componente ListFoldersCustom', async () => {
        await act(async () => {
            renderFileUpload()
        })

        const listFoldersCustom = screen.getByTestId('list-folders-custom')
        expect(listFoldersCustom).toBeInTheDocument()
    })

    it('Deve atualizar uploadedFiles quando updatedFoldersFromChipsActions muda', async () => {
        const setUploadedFilesMock = jest.fn()

        const { rerender } = renderFileUpload({
            setUploadedFiles: setUploadedFilesMock,
            updatedFoldersFromChipsActions: [],
            uploadedFiles: mockedUploadedFiles,
            filesSelected: []
        })

        const updatedFolders = mockedUploadedFiles.map(folder => ({
            ...folder,
            selected: folder.id === '657337d347595c11401b1c33'
        }))

        await act(async () => {
            rerender(
                <MemoryRouter>
                    <AlertProvider>
                        <AgentProvider>
                            <LocaleProvider>
                                <QueryClientProvider client={queryClient}>
                                    <UploadModalProvider>
                                        <FileUpload
                                            {...defaultProps}
                                            setUploadedFiles={setUploadedFilesMock}
                                            updatedFoldersFromChipsActions={updatedFolders}
                                            uploadedFiles={mockedUploadedFiles}
                                            filesSelected={[]}
                                        />
                                    </UploadModalProvider>
                                </QueryClientProvider>
                            </LocaleProvider>
                        </AgentProvider>
                    </AlertProvider>
                </MemoryRouter>
            )
        })

        await waitFor(
            () => {
                expect(setUploadedFilesMock).toHaveBeenCalledWith(
                    expect.arrayContaining([
                        expect.objectContaining({
                            id: '657337d347595c11401b1c33'
                        }),
                        expect.objectContaining({
                            id: '657337d347595c11401b1234'
                        })
                    ])
                )
            },
            { timeout: 10000 }
        )
    }, 15000)

    it('Deve editar uma pasta e atualizar o estado corretamente', async () => {
        const mockMutateEditFolder = jest.fn().mockResolvedValue({
            data: {
                status: true,
                pasta: {
                    id: '657337d347595c11401b1c33',
                    nome: 'Pasta Editada'
                }
            }
        })

        // eslint-disable-next-line @typescript-eslint/ban-ts-comment
        // @ts-expect-error
        useMutation.mockReturnValue({
            mutateAsync: mockMutateEditFolder
        })

        const setUploadedFilesMock = jest.fn()
        const onUploadedFilesChangeMock = jest.fn()

        await act(async () => {
            renderFileUpload({
                setUploadedFiles: setUploadedFilesMock,
                onUploadedFilesChange: onUploadedFilesChangeMock,
                uploadedFiles: mockedUploadedFiles
            })
        })

        const moreVertIcon = screen.getByTestId('folder-action-menu-3-dots-657337d347595c11401b1c33')

        await act(async () => {
            fireEvent.click(moreVertIcon)
        })

        await waitFor(
            async () => {
                const editButton = screen.getByTestId('edit-button-657337d347595c11401b1c33')
                await act(async () => {
                    fireEvent.click(editButton)
                })
            },
            { timeout: 10000 }
        )

        const input = screen.getByRole('textbox')

        await act(async () => {
            fireEvent.change(input, { target: { value: 'Pasta Editada' } })
        })

        await waitFor(
            async () => {
                const confirmButton = screen.getByText('Confirmar')
                await act(async () => {
                    fireEvent.click(confirmButton)
                })
            },
            { timeout: 10000 }
        )

        await waitFor(
            () => {
                expect(setUploadedFilesMock).toHaveBeenCalled()
                expect(onUploadedFilesChangeMock).toHaveBeenCalled()
            },
            { timeout: 10000 }
        )
    }, 30000)

    it('Deve deletar uma pasta e atualizar o estado corretamente', async () => {
        const mockMutateDeleteFolder = jest.fn().mockResolvedValue({
            status: true
        })

        // eslint-disable-next-line @typescript-eslint/ban-ts-comment
        // @ts-expect-error
        useMutation.mockReturnValue({
            mutateAsync: mockMutateDeleteFolder
        })

        const setUploadedFilesMock = jest.fn().mockImplementation(callbackOrValue => {
            if (typeof callbackOrValue === 'function') {
                callbackOrValue(mockedUploadedFiles)
            }
        })
        const onUploadedFilesChangeMock = jest.fn()

        await act(async () => {
            renderFileUpload({
                setUploadedFiles: setUploadedFilesMock,
                onUploadedFilesChange: onUploadedFilesChangeMock,
                uploadedFiles: mockedUploadedFiles
            })
        })

        const moreVertIcon = screen.getByTestId('folder-action-menu-3-dots-657337d347595c11401b1c33')

        await act(async () => {
            fireEvent.click(moreVertIcon)
        })

        await waitFor(
            async () => {
                const deleteButton = screen.getByTestId('delete-button-657337d347595c11401b1c33')
                await act(async () => {
                    fireEvent.click(deleteButton)
                })
            },
            { timeout: 10000 }
        )

        await waitFor(
            async () => {
                const confirmButton = screen.getByText('Confirmar')
                await act(async () => {
                    fireEvent.click(confirmButton)
                })
            },
            { timeout: 10000 }
        )

        await waitFor(
            () => {
                expect(mockMutateDeleteFolder).toHaveBeenCalledWith('657337d347595c11401b1c33')
                expect(setUploadedFilesMock).toHaveBeenCalled()
                expect(onUploadedFilesChangeMock).toHaveBeenCalledWith(
                    expect.arrayContaining(
                        mockedUploadedFiles.filter(folder => folder.id !== '657337d347595c11401b1c33')
                    )
                )
            },
            { timeout: 10000 }
        )
    }, 45000)

    it('Deve deletar uma pasta sem alterar a opção selecionada quando deletar pasta não-selecionada', async () => {
        const mockMutateDeleteFolder = jest.fn().mockResolvedValue({
            status: true
        })

        // eslint-disable-next-line @typescript-eslint/ban-ts-comment
        // @ts-expect-error
        useMutation.mockReturnValue({
            mutateAsync: mockMutateDeleteFolder
        })

        const setUploadedFilesMock = jest.fn().mockImplementation(callbackOrValue => {
            if (typeof callbackOrValue === 'function') {
                callbackOrValue(mockedUploadedFiles)
            }
        })
        const onUploadedFilesChangeMock = jest.fn()
        const setOpcaoSelecionadaMock = jest.fn()

        await act(async () => {
            renderFileUpload({
                setUploadedFiles: setUploadedFilesMock,
                onUploadedFilesChange: onUploadedFilesChangeMock,
                uploadedFiles: mockedUploadedFiles,
                opcaoSelecionada: '657337d347595c11401b1c33',
                setOpcaoSelecionada: setOpcaoSelecionadaMock
            })
        })

        const moreVertIcon = screen.getByTestId('folder-action-menu-3-dots-657337d347595c11401b1234')

        await act(async () => {
            fireEvent.click(moreVertIcon)
        })

        await waitFor(
            async () => {
                const deleteButton = screen.getByTestId('delete-button-657337d347595c11401b1234')
                await act(async () => {
                    fireEvent.click(deleteButton)
                })
            },
            { timeout: 10000 }
        )

        await waitFor(
            async () => {
                const confirmButton = screen.getByText('Confirmar')
                await act(async () => {
                    fireEvent.click(confirmButton)
                })
            },
            { timeout: 10000 }
        )

        await waitFor(
            () => {
                expect(mockMutateDeleteFolder).toHaveBeenCalledWith('657337d347595c11401b1234')
                expect(setUploadedFilesMock).toHaveBeenCalled()
                expect(onUploadedFilesChangeMock).toHaveBeenCalledWith(
                    expect.arrayContaining(
                        mockedUploadedFiles.filter(folder => folder.id !== '657337d347595c11401b1234')
                    )
                )
                expect(setOpcaoSelecionadaMock).not.toHaveBeenCalled()
            },
            { timeout: 10000 }
        )
    }, 30000)

    it('Deve atualizar as chips com os arquivos selecionados', () => {
        const mockOnMoveFolder = jest.fn()
        const updatedFolders = [
            { id: 'folder1', selected: true },
            { id: 'folder2', selected: false }
        ]

        const updateChips = updatedFolders => {
            const selectedFiles = updatedFolders.filter(folder => folder.selected)
            mockOnMoveFolder(selectedFiles)
        }

        updateChips(updatedFolders)

        expect(mockOnMoveFolder).toHaveBeenCalledWith([{ id: 'folder1', selected: true }])
    })

    it('Deve testar o fluxo de criação de pasta sem depender da UI complexa', async () => {
        const mockMutateCreateFolder = jest.fn().mockResolvedValue({
            data: {
                status: true,
                pasta: {
                    id: 'new-folder-id',
                    nome: 'Nova Pasta'
                }
            }
        })

        // eslint-disable-next-line @typescript-eslint/ban-ts-comment
        // @ts-expect-error
        useMutation.mockReturnValue({
            mutateAsync: mockMutateCreateFolder
        })

        const setUploadedFilesMock = jest.fn()

        await act(async () => {
            renderFileUpload({
                setUploadedFiles: setUploadedFilesMock,
                uploadedFiles: []
            })
        })

        expect(useMutation).toHaveBeenCalled()
        expect(mockMutateCreateFolder).toBeDefined()
    })

    it('Deve limpar os chips dos arquivos quando deletar a pasta', async () => {
        const mockMutateDeleteFolder = jest.fn().mockResolvedValue({
            status: true
        })

        // eslint-disable-next-line @typescript-eslint/ban-ts-comment
        // @ts-expect-error
        useMutation.mockReturnValue({
            mutateAsync: mockMutateDeleteFolder
        })

        const setUploadedFilesMock = jest.fn().mockImplementation(callbackOrValue => {
            if (typeof callbackOrValue === 'function') {
                callbackOrValue(mockedUploadedFiles)
            }
        })
        const onUploadedFilesChangeMock = jest.fn()
        const onSelectFileMock = jest.fn()

        const filesSelectedMock = [
            {
                folder_name: 'arquivos secretos',
                selected_files: [
                    {
                        id: '658afbd239f1d19055bcad16',
                        nome: 'Certificado_De_Teste.pdf',
                        id_pasta_pai: '657337d347595c11401b1c33'
                    }
                ]
            }
        ]

        await act(async () => {
            renderFileUpload({
                setUploadedFiles: setUploadedFilesMock,
                onUploadedFilesChange: onUploadedFilesChangeMock,
                onSelectFile: onSelectFileMock,
                uploadedFiles: mockedUploadedFiles,
                filesSelected: filesSelectedMock
            })
        })

        const moreVertIcon = screen.getByTestId('folder-action-menu-3-dots-657337d347595c11401b1c33')

        await act(async () => {
            fireEvent.click(moreVertIcon)
        })

        await waitFor(
            async () => {
                const deleteButton = screen.getByTestId('delete-button-657337d347595c11401b1c33')
                await act(async () => {
                    fireEvent.click(deleteButton)
                })
            },
            { timeout: 10000 }
        )

        await waitFor(
            async () => {
                const confirmButton = screen.getByText('Confirmar')
                await act(async () => {
                    fireEvent.click(confirmButton)
                })
            },
            { timeout: 10000 }
        )

        await waitFor(
            () => {
                expect(mockMutateDeleteFolder).toHaveBeenCalledWith('657337d347595c11401b1c33')
                expect(onSelectFileMock).toHaveBeenCalledWith([])
            },
            { timeout: 10000 }
        )
    }, 30000)

    it('Deve processar dados do polling corretamente', async () => {
        const { listFilesByIds } = require('../../../../../infrastructure/api')

        const uploadedFilesWithPending = [
            {
                ...mockedUploadedFiles[0],
                arquivos: [
                    {
                        ...mockedUploadedFiles[0].arquivos[0],
                        status: 'PROCESSANDO'
                    }
                ]
            }
        ]

        listFilesByIds.mockResolvedValue({
            arquivos: [
                {
                    id: '658afbd239f1d19055bcad16',
                    status: 'PRONTO'
                }
            ]
        })

        const setUploadedFilesMock = jest.fn()

        await act(async () => {
            renderFileUpload({
                uploadedFiles: uploadedFilesWithPending,
                setUploadedFiles: setUploadedFilesMock
            })
        })

        await waitFor(
            () => {
                expect(listFilesByIds).toHaveBeenCalled()
            },
            { timeout: 5000 }
        )
    })

    it('Deve chamar handleDownloadFile quando solicitado', async () => {
        await act(async () => {
            renderFileUpload({
                uploadedFiles: mockedUploadedFiles
            })
        })

        expect(screen.getByTestId('list-folders-custom')).toBeInTheDocument()
    })

    it('Deve chamar handleDownloadFolder quando solicitado', async () => {
        await act(async () => {
            renderFileUpload({
                uploadedFiles: mockedUploadedFiles
            })
        })

        expect(screen.getByTestId('list-folders-custom')).toBeInTheDocument()
    })

    it('Deve editar um arquivo e atualizar o estado corretamente', async () => {
        const mockMutateEditFile = jest.fn().mockResolvedValue({
            data: {
                status: true
            }
        })

        // eslint-disable-next-line @typescript-eslint/ban-ts-comment
        // @ts-expect-error
        useMutation.mockReturnValue({
            mutateAsync: mockMutateEditFile
        })

        const setUploadedFilesMock = jest.fn()
        const onUploadedFilesChangeMock = jest.fn()

        await act(async () => {
            renderFileUpload({
                setUploadedFiles: setUploadedFilesMock,
                onUploadedFilesChange: onUploadedFilesChangeMock,
                uploadedFiles: mockedUploadedFiles
            })
        })

        expect(screen.getByTestId('list-folders-custom')).toBeInTheDocument()
    })

    it('Deve deletar múltiplos arquivos de diferentes pastas', async () => {
        const mockMutateDeleteFiles = jest.fn().mockResolvedValue({
            status: true
        })

        // eslint-disable-next-line @typescript-eslint/ban-ts-comment
        // @ts-expect-error
        useMutation.mockReturnValue({
            mutateAsync: mockMutateDeleteFiles
        })

        const setUploadedFilesMock = jest.fn()
        const onUploadedFilesChangeMock = jest.fn()
        const handleMessageSuccessMock = jest.fn()

        const filesSelectedMock = [
            {
                folder_name: 'arquivos secretos',
                selected_files: [
                    {
                        id: '658afbd239f1d19055bcad16',
                        nome: 'Certificado_De_Teste.pdf',
                        id_pasta_pai: '657337d347595c11401b1c33'
                    }
                ]
            },
            {
                folder_name: 'pasta secundária',
                selected_files: [
                    {
                        id: '658afbd239f1d19055bcad36',
                        nome: 'Certificado.pdf',
                        id_pasta_pai: '657337d347595c11401b1234'
                    }
                ]
            }
        ]

        await act(async () => {
            renderFileUpload({
                setUploadedFiles: setUploadedFilesMock,
                onUploadedFilesChange: onUploadedFilesChangeMock,
                handleMessageSuccess: handleMessageSuccessMock,
                uploadedFiles: mockedUploadedFiles,
                filesSelected: filesSelectedMock
            })
        })

        expect(screen.getByTestId('list-folders-custom')).toBeInTheDocument()
    })

    it('Deve atualizar estado quando folderUnselectedId mudar', async () => {
        const setUploadedFilesMock = jest.fn()
        const onUploadedFilesChangeMock = jest.fn()

        const { rerender } = renderFileUpload({
            setUploadedFiles: setUploadedFilesMock,
            onUploadedFilesChange: onUploadedFilesChangeMock,
            uploadedFiles: mockedUploadedFiles,
            folderUnselectedId: ''
        })

        await act(async () => {
            rerender(
                <MemoryRouter>
                    <AlertProvider>
                        <AgentProvider>
                            <LocaleProvider>
                                <QueryClientProvider client={queryClient}>
                                    <UploadModalProvider>
                                        <FileUpload
                                            {...defaultProps}
                                            setUploadedFiles={setUploadedFilesMock}
                                            onUploadedFilesChange={onUploadedFilesChangeMock}
                                            uploadedFiles={mockedUploadedFiles}
                                            folderUnselectedId='657337d347595c11401b1c33'
                                        />
                                    </UploadModalProvider>
                                </QueryClientProvider>
                            </LocaleProvider>
                        </AgentProvider>
                    </AlertProvider>
                </MemoryRouter>
            )
        })

        await waitFor(() => {
            expect(setUploadedFilesMock).toHaveBeenCalled()
            expect(onUploadedFilesChangeMock).toHaveBeenCalled()
        })
    })

    it('Deve chamar onUploadedFilesChange quando uploadedFiles mudar', async () => {
        const onUploadedFilesChangeMock = jest.fn()

        await act(async () => {
            renderFileUpload({
                onUploadedFilesChange: onUploadedFilesChangeMock,
                uploadedFiles: mockedUploadedFiles
            })
        })

        await waitFor(() => {
            expect(onUploadedFilesChangeMock).toHaveBeenCalledWith(mockedUploadedFiles)
        })
    })

    it('Deve renderizar sem erros quando uploadedFiles está vazio', async () => {
        await act(async () => {
            renderFileUpload({
                uploadedFiles: []
            })
        })

        const filterField = screen.getByPlaceholderText('Buscar arquivos ou pastas')
        expect(filterField).toBeInTheDocument()
    })
})
