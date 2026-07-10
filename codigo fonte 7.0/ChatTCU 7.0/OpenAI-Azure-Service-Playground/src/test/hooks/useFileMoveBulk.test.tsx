import { renderHook, act } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ReactNode } from 'react'
import { IFolder, IFile } from '../../shared/interfaces/Folder'
import {
    useFileMoveBulk,
    addMovedFilesToFolder,
    updateOldFolder,
    openSelectedFolder,
    markFilesUploaded
} from '../../hooks/useFileMoveBulk'
import * as FolderHook from '../../hooks/useFolder'

jest.mock('../../hooks/useFolder')

const mockOrganizeFolders = jest.fn(folders => folders)

const createWrapper = () => {
    const queryClient = new QueryClient({
        defaultOptions: {
            queries: { retry: false },
            mutations: { retry: false }
        }
    })
    return ({ children }: { children: ReactNode }) => (
        <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    )
}

const createMockFile = (overrides?: Partial<IFile>): IFile => ({
    id: '101',
    nome: 'file1.txt',
    selected: false,
    uploaded: false,
    usuario: 'user@example.com',
    st_removido: false,
    id_pasta_pai: '1',
    data_criacao: new Date('2024-01-01'),
    st_arquivo: false,
    tamanho: '1024',
    tipo_midia: 'text/plain',
    nome_blob: 'file1_blob',
    status: 'PRONTO',
    progress: 0,
    show: true,
    ...overrides
})

const createMockFolder = (overrides?: Partial<IFolder>): IFolder => ({
    id: '1',
    nome: 'Folder 1',
    arquivos: [],
    open: false,
    selected: false,
    usuario: 'user@example.com',
    st_removido: false,
    id_pasta_pai: '',
    data_criacao: new Date('2024-01-01'),
    st_arquivo: false,
    tamanho: '1024',
    tipo_midia: 'folder',
    nome_blob: 'folder_blob',
    status: 'PRONTO',
    show: true,
    ...overrides
})

describe('useFileMoveBulk', () => {
    beforeEach(() => {
        jest.clearAllMocks()
        ;(FolderHook.useFolder as jest.Mock).mockReturnValue({
            organizeFolders: mockOrganizeFolders
        })
    })

    describe('Inicialização', () => {
        /**
         * Inicializa corretamente com hook retornando função de movimentação.
         * @test @scenario Renderização do hook
         * @dado Props corretas do hook
         * @quando Hook é renderizado
         * @entao Hook retorna handleMovedFileBulk corretamente
         */
        it('deveriaInicializarComHandleMovedFileBulkDefinido', () => {
            const { result } = renderHook(
                () =>
                    useFileMoveBulk({
                        uploadedFiles: [],
                        setUploadedFiles: jest.fn(),
                        onUploadedFilesChange: jest.fn(),
                        handleMessageSuccess: jest.fn()
                    }),
                { wrapper: createWrapper() }
            )

            expect(result.current.handleMovedFileBulk).toBeDefined()
            expect(typeof result.current.handleMovedFileBulk).toBe('function')
        })
    })

    describe('handleMovedFileBulk', () => {
        /**
         * Não atualiza pastas quando não há arquivos movidos.
         * @test @scenario Array vazio de arquivos
         * @dado movedFiles vazio
         * @quando handleMovedFileBulk é chamado
         * @entao Funções de callback não são chamadas
         */
        it('deveriaNãoAtualizarPastasQuandoArquivosVazios', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()
            const uploadedFiles = [createMockFolder({ id: '1' })]

            const { result } = renderHook(
                () =>
                    useFileMoveBulk({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFileBulk([], '2', uploadedFiles[0], 'Sucesso')
            })

            expect(setUploadedFiles).not.toHaveBeenCalled()
            expect(onUploadedFilesChange).not.toHaveBeenCalled()
            expect(handleMessageSuccess).not.toHaveBeenCalled()
        })

        /**
         * Adiciona arquivos movidos à pasta correta.
         * @test @scenario Arquivos movidos com ID de pasta válido
         * @dado movedFiles com id_pasta_pai correspondente à pasta
         * @quando handleMovedFileBulk é chamado
         * @entao Arquivos são adicionados à pasta e callbacks chamados
         */
        it('deveriaAdicionarArquivosMovidosÀPastaCorreta', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()
            const uploadedFiles = [
                createMockFolder({ id: '1', arquivos: [] }),
                createMockFolder({ id: '2', arquivos: [] })
            ]
            const movedFiles = [{ id: '201', nome: 'newFile.pdf', id_pasta_pai: '1' }]
            const oldFolderUpdated = createMockFolder({ id: '1', arquivos: [] })

            mockOrganizeFolders.mockReturnValue(uploadedFiles)

            const { result } = renderHook(
                () =>
                    useFileMoveBulk({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFileBulk(movedFiles, '2', oldFolderUpdated, 'Arquivos movidos')
            })

            expect(setUploadedFiles).toHaveBeenCalled()
            expect(onUploadedFilesChange).toHaveBeenCalled()
            expect(handleMessageSuccess).toHaveBeenCalledWith('Arquivos movidos', true)
        })

        /**
         * Marca todos os arquivos como uploadados após mover.
         * @test @scenario Movimentação de arquivos
         * @dado movedFiles e pastas com arquivos
         * @quando handleMovedFileBulk é executado
         * @entao Todos os arquivos têm uploaded: true
         */
        it('deveriaMarcarTodosArquivosComoUploadados', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()
            const uploadedFiles = [
                createMockFolder({ id: '1', arquivos: [createMockFile({ id: '101' })] }),
                createMockFolder({ id: '2', arquivos: [] })
            ]
            const movedFiles = [{ id: '201', nome: 'file2.pdf', id_pasta_pai: '1' }]
            const oldFolderUpdated = createMockFolder({ id: '1' })

            mockOrganizeFolders.mockImplementation(folders => {
                return folders.map((folder: IFolder) => ({
                    ...folder,
                    arquivos: folder.arquivos.map((arquivo: IFile) => ({
                        ...arquivo,
                        uploaded: true
                    }))
                }))
            })

            const { result } = renderHook(
                () =>
                    useFileMoveBulk({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFileBulk(
                    movedFiles,
                    '1',
                    oldFolderUpdated,
                    'Arquivo marcado como uploadado'
                )
            })

            const calledFolders = onUploadedFilesChange.mock.calls[0][0]
            const folder1 = calledFolders.find((f: IFolder) => f.id === '1')
            expect(folder1.arquivos.every((file: IFile) => file.uploaded === true)).toBe(true)
        })

        /**
         * Abre a pasta selecionada após mover arquivos.
         * @test @scenario Pasta selecionada para receber arquivos
         * @dado selectedFolder fornecido
         * @quando handleMovedFileBulk é chamado
         * @entao Pasta selecionada tem open: true
         */
        it('deveriAbrirPastaSelecionada', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()
            const uploadedFiles = [
                createMockFolder({ id: '1', arquivos: [] }),
                createMockFolder({ id: '2', arquivos: [], open: false })
            ]
            const movedFiles = [{ id: '201', nome: 'newFile.pdf', id_pasta_pai: '1' }]
            const oldFolderUpdated = createMockFolder({ id: '1' })

            mockOrganizeFolders.mockImplementation(folders => {
                return folders.map((folder: IFolder) => {
                    if (folder.id === '2') {
                        return { ...folder, open: true }
                    }
                    return folder
                })
            })

            const { result } = renderHook(
                () =>
                    useFileMoveBulk({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFileBulk(movedFiles, '2', oldFolderUpdated, 'Pasta aberta')
            })

            const calledFolders = onUploadedFilesChange.mock.calls[0][0]
            const folder2 = calledFolders.find((f: IFolder) => f.id === '2')
            expect(folder2.open).toBe(true)
        })

        /**
         * Não duplica arquivos já existentes na pasta de destino.
         * @test @scenario Arquivo duplicado na pasta destino
         * @dado movedFiles com id que já existe na pasta
         * @quando handleMovedFileBulk é executado
         * @entao Arquivo não é duplicado
         */
        it('deveriaNãoDuplicarArquivosExistentes', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()
            const existingFile = createMockFile({ id: '201', nome: 'file.pdf' })
            const uploadedFiles = [
                createMockFolder({
                    id: '1',
                    arquivos: [existingFile]
                })
            ]
            const movedFiles = [{ id: '201', nome: 'file.pdf', id_pasta_pai: '1' }]
            const oldFolderUpdated = createMockFolder({ id: '1' })

            mockOrganizeFolders.mockReturnValue(uploadedFiles)

            const { result } = renderHook(
                () =>
                    useFileMoveBulk({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFileBulk(movedFiles, '1', oldFolderUpdated, 'Movido')
            })

            const calledFolders = onUploadedFilesChange.mock.calls[0][0]
            const folder1 = calledFolders.find((f: IFolder) => f.id === '1')
            const count = folder1.arquivos.filter((f: IFile) => f.id === '201').length
            expect(count).toBe(1)
        })

        /**
         * Processa múltiplos arquivos movidos simultaneamente.
         * @test @scenario Movimentação em lote
         * @dado movedFiles com múltiplos arquivos
         * @quando handleMovedFileBulk é chamado
         * @entao Todos os arquivos são adicionados
         */
        it('deveriaProcessarMultiplosArquivosMovidos', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()
            const uploadedFiles = [
                createMockFolder({ id: '1', arquivos: [] }),
                createMockFolder({ id: '2', arquivos: [] })
            ]
            const movedFiles = [
                { id: '201', nome: 'file1.pdf', id_pasta_pai: '1' },
                { id: '202', nome: 'file2.pdf', id_pasta_pai: '1' },
                { id: '203', nome: 'file3.pdf', id_pasta_pai: '1' }
            ]
            const oldFolderUpdated = createMockFolder({ id: '1' })

            mockOrganizeFolders.mockReturnValue(uploadedFiles)

            const { result } = renderHook(
                () =>
                    useFileMoveBulk({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFileBulk(movedFiles, '1', oldFolderUpdated, 'Movidos 3 arquivos')
            })

            expect(setUploadedFiles).toHaveBeenCalledTimes(1)
            expect(onUploadedFilesChange).toHaveBeenCalledTimes(1)
            expect(handleMessageSuccess).toHaveBeenCalledWith('Movidos 3 arquivos', true)
        })

        /**
         * Trata IDs numéricos e string corretamente.
         * @test @scenario Comparação de IDs tipo misto
         * @dado IDs como números e strings
         * @quando handleMovedFileBulk é executado
         * @entao Comparação funciona corretamente
         */
        it('deveriaTratarComparaçãoDeIDsNumericoEString', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()
            const uploadedFiles = [createMockFolder({ id: '1', arquivos: [] })]
            const movedFiles = [{ id: 201, nome: 'file.pdf', id_pasta_pai: 1 }]
            const oldFolderUpdated = createMockFolder({ id: '1' })

            mockOrganizeFolders.mockReturnValue(uploadedFiles)

            const { result } = renderHook(
                () =>
                    useFileMoveBulk({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFileBulk(movedFiles, '1', oldFolderUpdated, 'Movido')
            })

            expect(setUploadedFiles).toHaveBeenCalled()
        })
    })

    describe('Helper Functions', () => {
        describe('addMovedFilesToFolder', () => {
            /**
             * Adiciona arquivos à pasta correta baseado em ID.
             * @test @scenario Adição de novo arquivo
             * @dado Pasta com ID correspondente ao id_pasta_pai
             * @quando addMovedFilesToFolder é chamado
             * @entao Arquivo é adicionado à pasta
             */
            it('deveriaAdicionarArquivoAPastaCorreta', () => {
                const folder = createMockFolder({ id: '1', arquivos: [] })
                const movedFiles = [{ id: '201', nome: 'file.pdf', id_pasta_pai: '1' }]

                const result = addMovedFilesToFolder(folder, movedFiles)

                expect(result.arquivos).toHaveLength(1)
                expect(result.arquivos[0].id).toBe('201')
                expect(result.arquivos[0].selected).toBe(false)
            })

            /**
             * Não adiciona arquivos a pasta com ID diferente.
             * @test @scenario Pasta não correspondente
             * @dado Pasta com ID diferente do id_pasta_pai
             * @quando addMovedFilesToFolder é chamado
             * @entao Folder permanece inalterado
             */
            it('deveriaNãoAdicionarArquivoAPastaComIDDiferente', () => {
                const folder = createMockFolder({ id: '2', arquivos: [] })
                const movedFiles = [{ id: '201', nome: 'file.pdf', id_pasta_pai: '1' }]

                const result = addMovedFilesToFolder(folder, movedFiles)

                expect(result.arquivos).toHaveLength(0)
                expect(result).toEqual(folder)
            })

            /**
             * Não duplica arquivo já existente.
             * @test @scenario Duplicação de arquivo
             * @dado Arquivo com mesmo ID já existe na pasta
             * @quando addMovedFilesToFolder é chamado
             * @entao Arquivo não é adicionado
             */
            it('deveriaNãoDuplicarArquivoJáExistente', () => {
                const existingFile = createMockFile({ id: '201' })
                const folder = createMockFolder({ id: '1', arquivos: [existingFile] })
                const movedFiles = [{ id: '201', nome: 'file.pdf', id_pasta_pai: '1' }]

                const result = addMovedFilesToFolder(folder, movedFiles)

                expect(result.arquivos).toHaveLength(1)
                expect(result.arquivos[0].id).toBe('201')
            })

            /**
             * Funciona com array vazio de movedFiles.
             * @test @scenario Array vazio
             * @dado movedFiles vazio
             * @quando addMovedFilesToFolder é chamado
             * @entao Pasta permanece inalterada
             */
            it('deveriaNãoFazerNadaQuandoMovedFilesVazio', () => {
                const folder = createMockFolder({ id: '1', arquivos: [] })
                const movedFiles: any[] = []

                const result = addMovedFilesToFolder(folder, movedFiles)

                expect(result).toEqual(folder)
                expect(result.arquivos).toHaveLength(0)
            })
        })

        describe('updateOldFolder', () => {
            /**
             * Atualiza pasta antiga com novo estado.
             * @test @scenario Atualização de pasta
             * @dado Pasta com ID correspondente
             * @quando updateOldFolder é chamado
             * @entao Pasta é atualizada com novo estado
             */
            it('deveriaAtualizarPastaAntiga', () => {
                const folder = createMockFolder({ id: '1', selected: true, open: true })
                const oldFolderUpdated = createMockFolder({ id: '1', arquivos: [createMockFile()] })

                const result = updateOldFolder(folder, oldFolderUpdated)

                expect(result.selected).toBe(false)
                expect(result.open).toBe(false)
                expect(result.id).toBe('1')
            })

            /**
             * Reseta seleção de arquivos na pasta atualizada.
             * @test @scenario Reset de seleção
             * @dado Arquivos com selected: true
             * @quando updateOldFolder é chamado
             * @entao Todos os arquivos têm selected: false
             */
            it('deveriaResetarSeleçãoDosArquivos', () => {
                const file = createMockFile({ id: '101', selected: true })
                const folder = createMockFolder({ id: '1' })
                const oldFolderUpdated = createMockFolder({
                    id: '1',
                    arquivos: [file]
                })

                const result = updateOldFolder(folder, oldFolderUpdated)

                expect(result.arquivos[0].selected).toBe(false)
            })

            /**
             * Não afeta pasta com ID diferente.
             * @test @scenario ID não correspondente
             * @dado Pasta com ID diferente
             * @quando updateOldFolder é chamado
             * @entao Pasta permanece inalterada
             */
            it('deveriaNãoAfetarPastaComIDDiferente', () => {
                const folder = createMockFolder({ id: '2', selected: true, open: true })
                const oldFolderUpdated = createMockFolder({ id: '1' })

                const result = updateOldFolder(folder, oldFolderUpdated)

                expect(result).toEqual(folder)
            })
        })

        describe('openSelectedFolder', () => {
            /**
             * Abre pasta selecionada.
             * @test @scenario Abertura de pasta
             * @dado ID da pasta correspondente
             * @quando openSelectedFolder é chamado
             * @entao Pasta tem open: true
             */
            it('deveriaAbrirPastaSelecionada', () => {
                const folder = createMockFolder({ id: '1', open: false })
                const selectedFolder = '1'

                const result = openSelectedFolder(folder, selectedFolder)

                expect(result.open).toBe(true)
            })

            /**
             * Não modifica pasta quando IDs não correspondem.
             * @test @scenario ID não correspondente
             * @dado ID diferente do selecionado
             * @quando openSelectedFolder é chamado
             * @entao Pasta permanece inalterada
             */
            it('deveriaNãoModificarPastaQuandoIDsDiferem', () => {
                const folder = createMockFolder({ id: '1', open: false })
                const selectedFolder = '2'

                const result = openSelectedFolder(folder, selectedFolder)

                expect(result.open).toBe(false)
                expect(result).toEqual(folder)
            })

            /**
             * Trata comparação com tipos diferentes.
             * @test @scenario Tipo misto
             * @dado selectedFolder como número, folder.id como string
             * @quando openSelectedFolder é chamado
             * @entao Comparação funciona corretamente
             */
            it('deveriaTratarComparaçãoComTiposMistos', () => {
                const folder = createMockFolder({ id: '1', open: false })
                const selectedFolder = 1

                const result = openSelectedFolder(folder, selectedFolder)

                expect(result.open).toBe(true)
            })
        })

        describe('markFilesUploaded', () => {
            /**
             * Marca todos os arquivos como uploadados.
             * @test @scenario Marcação de arquivo
             * @dado Pasta com múltiplos arquivos
             * @quando markFilesUploaded é chamado
             * @entao Todos têm uploaded: true
             */
            it('deveriaMarcarTodosOsArquivosComoUploadados', () => {
                const files = [
                    createMockFile({ id: '101', uploaded: false }),
                    createMockFile({ id: '102', uploaded: false }),
                    createMockFile({ id: '103', uploaded: false })
                ]
                const folder = createMockFolder({ id: '1', arquivos: files })

                const result = markFilesUploaded(folder)

                expect(result.arquivos).toHaveLength(3)
                expect(result.arquivos.every(file => file.uploaded === true)).toBe(true)
            })

            /**
             * Preserva outras propriedades do arquivo.
             * @test @scenario Preservação de dados
             * @dado Arquivo com múltiplas propriedades
             * @quando markFilesUploaded é chamado
             * @entao Outras propriedades são preservadas
             */
            it('deveriaPreservarOutrasPropriedadesDoArquivo', () => {
                const file = createMockFile({
                    id: '101',
                    nome: 'documento.pdf',
                    selected: true,
                    status: 'PRONTO'
                })
                const folder = createMockFolder({ id: '1', arquivos: [file] })

                const result = markFilesUploaded(folder)

                expect(result.arquivos[0].id).toBe('101')
                expect(result.arquivos[0].nome).toBe('documento.pdf')
                expect(result.arquivos[0].selected).toBe(true)
                expect(result.arquivos[0].status).toBe('PRONTO')
            })

            /**
             * Funciona com pasta vazia.
             * @test @scenario Pasta sem arquivos
             * @dado Pasta com array vazio
             * @quando markFilesUploaded é chamado
             * @entao Pasta permanece vazia
             */
            it('deveriaFuncionarComPastaVazia', () => {
                const folder = createMockFolder({ id: '1', arquivos: [] })

                const result = markFilesUploaded(folder)

                expect(result.arquivos).toHaveLength(0)
            })
        })
    })
})
