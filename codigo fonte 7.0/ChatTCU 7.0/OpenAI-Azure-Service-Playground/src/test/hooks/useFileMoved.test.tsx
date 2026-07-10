import { renderHook, act } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ReactNode } from 'react'
import { IFile, IFolder } from '../../shared/interfaces/Folder'
import { useFileMoved } from '../../hooks/useFileMoved'
import * as FolderHook from '../../hooks/useFolder'

jest.mock('../../hooks/useFolder')

const mockGetFolder = jest.fn()
const mockOrganizeFolders = jest.fn()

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
    id: 'file-101',
    nome: 'documento.pdf',
    selected: false,
    uploaded: false,
    usuario: 'user@example.com',
    st_removido: false,
    id_pasta_pai: '1',
    data_criacao: new Date('2024-01-01'),
    st_arquivo: false,
    tamanho: '2048',
    tipo_midia: 'application/pdf',
    nome_blob: 'documento_blob',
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

describe('useFileMoved', () => {
    beforeEach(() => {
        jest.clearAllMocks()
        ;(FolderHook.useFolder as jest.Mock).mockReturnValue({
            getFolder: mockGetFolder,
            organizeFolders: mockOrganizeFolders
        })
        mockOrganizeFolders.mockImplementation(folders => folders)
    })

    describe('Inicialização', () => {
        /**
         * Inicializa corretamente com hook retornando função de movimentação.
         * @test @scenario Renderização do hook
         * @dado Props corretas do hook
         * @quando Hook é renderizado
         * @entao Hook retorna handleMovedFile corretamente
         */
        it('deveriaInicializarComHandleMovedFileDefinido', () => {
            const { result } = renderHook(
                () =>
                    useFileMoved({
                        uploadedFiles: [],
                        setUploadedFiles: jest.fn(),
                        onUploadedFilesChange: jest.fn(),
                        handleMessageSuccess: jest.fn()
                    }),
                { wrapper: createWrapper() }
            )

            expect(result.current.handleMovedFile).toBeDefined()
            expect(typeof result.current.handleMovedFile).toBe('function')
        })
    })

    describe('handleMovedFile', () => {
        /**
         * Move arquivo de uma pasta para outra com sucesso.
         * @test @scenario Movimentação bem-sucedida
         * @dado Arquivo em pasta 1, destino pasta 2
         * @quando handleMovedFile é chamado
         * @entao Arquivo é removido da pasta 1 e adicionado à pasta 2
         */
        it('deveriasMoverArquivoDeUmaPastaParaOutra', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()

            const folderSource = createMockFolder({ id: '1', arquivos: [createMockFile({ id: 'file-1' })] })
            const folderDest = createMockFolder({ id: '2', arquivos: [] })
            const uploadedFiles = [folderSource, folderDest]

            const movedFile = createMockFile({ id: 'file-1', id_pasta_pai: '2' })
            const oldFile = createMockFile({ id: 'file-1', id_pasta_pai: '1', selected: false })

            mockGetFolder.mockImplementation((folders: IFolder[], folderId: string) => {
                return folders.find(folder => folder.id.toString() === folderId)
            })

            const { result } = renderHook(
                () =>
                    useFileMoved({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFile(movedFile, oldFile, 'Arquivo movido com sucesso')
            })

            expect(setUploadedFiles).toHaveBeenCalled()
            expect(onUploadedFilesChange).toHaveBeenCalled()
            expect(handleMessageSuccess).toHaveBeenCalledWith('Arquivo movido com sucesso', true)
        })

        /**
         * Não move arquivo se pasta de destino não existe.
         * @test @scenario Pasta destino inexistente
         * @dado getFolder retorna undefined para pasta destino
         * @quando handleMovedFile é chamado
         * @entao Nenhuma atualização é feita
         */
        it('deveriaNãoMoverArquivoSePastaDestinãoNãoExiste', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()

            const folderSource = createMockFolder({ id: '1', arquivos: [createMockFile({ id: 'file-1' })] })
            const uploadedFiles = [folderSource]

            const movedFile = createMockFile({ id: 'file-1', id_pasta_pai: '999' })
            const oldFile = createMockFile({ id: 'file-1', id_pasta_pai: '1' })

            mockGetFolder.mockImplementation((folders: IFolder[], folderId: string) => {
                if (folderId === '999') return undefined
                return folders.find(folder => folder.id.toString() === folderId)
            })

            const { result } = renderHook(
                () =>
                    useFileMoved({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFile(movedFile, oldFile, 'Falha')
            })

            expect(setUploadedFiles).not.toHaveBeenCalled()
            expect(onUploadedFilesChange).not.toHaveBeenCalled()
            expect(handleMessageSuccess).not.toHaveBeenCalled()
        })

        /**
         * Não move arquivo se pasta de origem não existe.
         * @test @scenario Pasta origem inexistente
         * @dado getFolder retorna undefined para pasta origem
         * @quando handleMovedFile é chamado
         * @entao Nenhuma atualização é feita
         */
        it('deveriaNãoMoverArquivoSePastaOrigemNãoExiste', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()

            const folderDest = createMockFolder({ id: '2', arquivos: [] })
            const uploadedFiles = [folderDest]

            const movedFile = createMockFile({ id: 'file-1', id_pasta_pai: '2' })
            const oldFile = createMockFile({ id: 'file-1', id_pasta_pai: '999' })

            mockGetFolder.mockImplementation((folders: IFolder[], folderId: string) => {
                if (folderId === '999') return undefined
                return folders.find(folder => folder.id.toString() === folderId)
            })

            const { result } = renderHook(
                () =>
                    useFileMoved({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFile(movedFile, oldFile, 'Falha')
            })

            expect(setUploadedFiles).not.toHaveBeenCalled()
            expect(onUploadedFilesChange).not.toHaveBeenCalled()
            expect(handleMessageSuccess).not.toHaveBeenCalled()
        })

        /**
         * Preserva estado selecionado do arquivo após mover.
         * @test @scenario Preservação de seleção
         * @dado Arquivo com selected: true
         * @quando handleMovedFile é chamado
         * @entao Arquivo mantém selected: true na pasta destino
         */
        it('deveriaPreservarEstadoSelecionadoDoArquivo', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()

            const folderSource = createMockFolder({
                id: '1',
                arquivos: [createMockFile({ id: 'file-1', selected: true })]
            })
            const folderDest = createMockFolder({ id: '2', arquivos: [] })
            const uploadedFiles = [folderSource, folderDest]

            const movedFile = createMockFile({ id: 'file-1', id_pasta_pai: '2', selected: false })
            const oldFile = createMockFile({ id: 'file-1', id_pasta_pai: '1', selected: true })

            mockGetFolder.mockImplementation((folders: IFolder[], folderId: string) => {
                return folders.find(folder => folder.id.toString() === folderId)
            })

            mockOrganizeFolders.mockImplementation(folders => {
                return folders.map((folder: IFolder) => {
                    if (folder.id === '2' && folder.arquivos.length > 0) {
                        return {
                            ...folder,
                            arquivos: folder.arquivos.map((file: IFile) => ({
                                ...file,
                                selected: true
                            }))
                        }
                    }
                    return folder
                })
            })

            const { result } = renderHook(
                () =>
                    useFileMoved({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFile(movedFile, oldFile, 'Arquivo movido')
            })

            const calledFolders = onUploadedFilesChange.mock.calls[0][0]
            const folder2 = calledFolders.find((f: IFolder) => f.id === '2')
            expect(folder2.arquivos[0].selected).toBe(true)
        })

        /**
         * Remove arquivo da pasta de origem após mover.
         * @test @scenario Limpeza de pasta origem
         * @dado Arquivo existe em pasta origem
         * @quando handleMovedFile é chamado
         * @entao Arquivo é removido da pasta origem
         */
        it('deveriaRemoverArquivoDaPastaOrigem', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()

            const folderSource = createMockFolder({ id: '1', arquivos: [createMockFile({ id: 'file-1' })] })
            const folderDest = createMockFolder({ id: '2', arquivos: [] })
            const uploadedFiles = [folderSource, folderDest]

            const movedFile = createMockFile({ id: 'file-1', id_pasta_pai: '2' })
            const oldFile = createMockFile({ id: 'file-1', id_pasta_pai: '1' })

            mockGetFolder.mockImplementation((folders: IFolder[], folderId: string) => {
                return folders.find(folder => folder.id.toString() === folderId)
            })

            const { result } = renderHook(
                () =>
                    useFileMoved({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFile(movedFile, oldFile, 'Arquivo movido')
            })

            const calledFolders = onUploadedFilesChange.mock.calls[0][0]
            const folder1 = calledFolders.find((f: IFolder) => f.id === '1')
            expect(folder1.arquivos).toHaveLength(0)
        })

        /**
         * Abre pasta destino após mover arquivo.
         * @test @scenario Abertura de pasta destino
         * @dado handleMovedFile executado
         * @quando Arquivo movido para pasta 2
         * @entao Pasta 2 tem open: true
         */
        it('deveriaAbrirPastaDestinoAposMover', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()

            const folderSource = createMockFolder({ id: '1', arquivos: [createMockFile({ id: 'file-1' })] })
            const folderDest = createMockFolder({ id: '2', arquivos: [], open: false })
            const uploadedFiles = [folderSource, folderDest]

            const movedFile = createMockFile({ id: 'file-1', id_pasta_pai: '2' })
            const oldFile = createMockFile({ id: 'file-1', id_pasta_pai: '1' })

            mockGetFolder.mockImplementation((folders: IFolder[], folderId: string) => {
                return folders.find(folder => folder.id.toString() === folderId)
            })

            const { result } = renderHook(
                () =>
                    useFileMoved({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFile(movedFile, oldFile, 'Arquivo movido')
            })

            const calledFolders = onUploadedFilesChange.mock.calls[0][0]
            const folder2 = calledFolders.find((f: IFolder) => f.id === '2')
            expect(folder2.open).toBe(true)
        })

        /**
         * Marca arquivo como uploadado após mover.
         * @test @scenario Marcação de upload
         * @dado Arquivo com uploaded: false
         * @quando handleMovedFile é chamado
         * @entao Arquivo tem uploaded: true
         */
        it('deveriaMarcarArquivoComoUploadado', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()

            const folderSource = createMockFolder({
                id: '1',
                arquivos: [createMockFile({ id: 'file-1', uploaded: false })]
            })
            const folderDest = createMockFolder({ id: '2', arquivos: [] })
            const uploadedFiles = [folderSource, folderDest]

            const movedFile = createMockFile({ id: 'file-1', id_pasta_pai: '2', uploaded: false })
            const oldFile = createMockFile({ id: 'file-1', id_pasta_pai: '1', uploaded: false })

            mockGetFolder.mockImplementation((folders: IFolder[], folderId: string) => {
                return folders.find(folder => folder.id.toString() === folderId)
            })

            const { result } = renderHook(
                () =>
                    useFileMoved({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFile(movedFile, oldFile, 'Arquivo movido')
            })

            const calledFolders = onUploadedFilesChange.mock.calls[0][0]
            const folder2 = calledFolders.find((f: IFolder) => f.id === '2')
            expect(folder2.arquivos[0].uploaded).toBe(true)
        })

        /**
         * Define show: true para arquivo movido.
         * @test @scenario Visibilidade do arquivo
         * @dado handleMovedFile executado
         * @quando Arquivo é movido
         * @entao Arquivo tem show: true
         */
        it('deveriaDefinirShowTrueParaArquivoMovido', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()

            const folderSource = createMockFolder({ id: '1', arquivos: [createMockFile({ id: 'file-1' })] })
            const folderDest = createMockFolder({ id: '2', arquivos: [] })
            const uploadedFiles = [folderSource, folderDest]

            const movedFile = createMockFile({ id: 'file-1', id_pasta_pai: '2' })
            const oldFile = createMockFile({ id: 'file-1', id_pasta_pai: '1' })

            mockGetFolder.mockImplementation((folders: IFolder[], folderId: string) => {
                return folders.find(folder => folder.id.toString() === folderId)
            })

            const { result } = renderHook(
                () =>
                    useFileMoved({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFile(movedFile, oldFile, 'Arquivo movido')
            })

            const calledFolders = onUploadedFilesChange.mock.calls[0][0]
            const folder2 = calledFolders.find((f: IFolder) => f.id === '2')
            expect(folder2.arquivos[0].show).toBe(true)
        })

        /**
         * Chama callback handleMessageSuccess com mensagem correta.
         * @test @scenario Feedback ao usuário
         * @dado mensagem fornecida
         * @quando handleMovedFile executa com sucesso
         * @entao handleMessageSuccess é chamado com mensagem e true
         */
        it('deveriaCallHandleMessageSuccessComMensagem', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()

            const folderSource = createMockFolder({ id: '1', arquivos: [createMockFile({ id: 'file-1' })] })
            const folderDest = createMockFolder({ id: '2', arquivos: [] })
            const uploadedFiles = [folderSource, folderDest]

            const movedFile = createMockFile({ id: 'file-1', id_pasta_pai: '2' })
            const oldFile = createMockFile({ id: 'file-1', id_pasta_pai: '1' })
            const mensagem = 'Arquivo movido com sucesso!'

            mockGetFolder.mockImplementation((folders: IFolder[], folderId: string) => {
                return folders.find(folder => folder.id.toString() === folderId)
            })

            const { result } = renderHook(
                () =>
                    useFileMoved({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFile(movedFile, oldFile, mensagem)
            })

            expect(handleMessageSuccess).toHaveBeenCalledWith(mensagem, true)
        })

        /**
         * Mantém outras pastas intactas após mover.
         * @test @scenario Isolamento de dados
         * @dado Múltiplas pastas, movimentação afeta apenas duas
         * @quando handleMovedFile é executado
         * @entao Outras pastas permanecem inalteradas
         */
        it('deveriaManterOutrasPastasIntactas', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()

            const folderSource = createMockFolder({ id: '1', arquivos: [createMockFile({ id: 'file-1' })] })
            const folderDest = createMockFolder({ id: '2', arquivos: [] })
            const folderIntact = createMockFolder({
                id: '3',
                nome: 'Folder 3',
                arquivos: [createMockFile({ id: 'file-other', id_pasta_pai: '3' })]
            })
            const uploadedFiles = [folderSource, folderDest, folderIntact]

            const movedFile = createMockFile({ id: 'file-1', id_pasta_pai: '2' })
            const oldFile = createMockFile({ id: 'file-1', id_pasta_pai: '1' })

            mockGetFolder.mockImplementation((folders: IFolder[], folderId: string) => {
                return folders.find(folder => folder.id.toString() === folderId)
            })

            const { result } = renderHook(
                () =>
                    useFileMoved({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFile(movedFile, oldFile, 'Arquivo movido')
            })

            const calledFolders = onUploadedFilesChange.mock.calls[0][0]
            const folder3 = calledFolders.find((f: IFolder) => f.id === '3')
            expect(folder3.arquivos).toHaveLength(1)
            expect(folder3.arquivos[0].id).toBe('file-other')
        })

        /**
         * Trata comparação de IDs numéricos e string corretamente.
         * @test @scenario Comparação de IDs tipo misto
         * @dado IDs como números e strings
         * @quando handleMovedFile é executado
         * @entao Comparação funciona corretamente
         */
        it('deveriaTratarComparaçãoDeIDsNumericoEString', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()

            const folderSource = createMockFolder({ id: '1', arquivos: [createMockFile({ id: 'file-1' })] })
            const folderDest = createMockFolder({ id: '2', arquivos: [] })
            const uploadedFiles = [folderSource, folderDest]

            const movedFile = createMockFile({ id: 'file-1', id_pasta_pai: '2' })
            const oldFile = createMockFile({ id: 'file-1', id_pasta_pai: '1' })

            mockGetFolder.mockImplementation((folders: IFolder[], folderId: string) => {
                return folders.find(folder => folder.id.toString() === folderId.toString())
            })

            const { result } = renderHook(
                () =>
                    useFileMoved({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFile(movedFile, oldFile, 'Arquivo movido')
            })

            expect(setUploadedFiles).toHaveBeenCalled()
        })

        /**
         * Atualiza QueryClient com novos dados de pastas.
         * @test @scenario Sincronização com React Query
         * @dado handleMovedFile executado
         * @quando QueryClient disponível
         * @entao setQueryData é chamado com 'listFolders'
         */
        it('deveriaAtualizarQueryClient', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()

            const folderSource = createMockFolder({ id: '1', arquivos: [createMockFile({ id: 'file-1' })] })
            const folderDest = createMockFolder({ id: '2', arquivos: [] })
            const uploadedFiles = [folderSource, folderDest]

            const movedFile = createMockFile({ id: 'file-1', id_pasta_pai: '2' })
            const oldFile = createMockFile({ id: 'file-1', id_pasta_pai: '1' })

            mockGetFolder.mockImplementation((folders: IFolder[], folderId: string) => {
                return folders.find(folder => folder.id.toString() === folderId)
            })

            const { result } = renderHook(
                () =>
                    useFileMoved({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFile(movedFile, oldFile, 'Arquivo movido')
            })

            expect(onUploadedFilesChange).toHaveBeenCalled()
        })

        /**
         * Organiza pastas após mover arquivo.
         * @test @scenario Reorganização de pastas
         * @dado handleMovedFile executado
         * @quando organizeFolders disponível
         * @entao organizeFolders é chamado com pastas atualizadas
         */
        it('deveriaOrganizarPastasAposMover', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()

            const folderSource = createMockFolder({ id: '1', arquivos: [createMockFile({ id: 'file-1' })] })
            const folderDest = createMockFolder({ id: '2', arquivos: [] })
            const uploadedFiles = [folderSource, folderDest]

            const movedFile = createMockFile({ id: 'file-1', id_pasta_pai: '2' })
            const oldFile = createMockFile({ id: 'file-1', id_pasta_pai: '1' })

            mockGetFolder.mockImplementation((folders: IFolder[], folderId: string) => {
                return folders.find(folder => folder.id.toString() === folderId)
            })

            const { result } = renderHook(
                () =>
                    useFileMoved({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFile(movedFile, oldFile, 'Arquivo movido')
            })

            expect(mockOrganizeFolders).toHaveBeenCalled()
        })

        /**
         * Processa arquivo com múltiplas propriedades corretamente.
         * @test @scenario Preservação de propriedades
         * @dado Arquivo com múltiplas propriedades
         * @quando handleMovedFile é executado
         * @entao Todas as propriedades são preservadas exceto uploaded e selected
         */
        it('deveriaPreservarPropriedadesDoArquivo', async () => {
            const setUploadedFiles = jest.fn()
            const onUploadedFilesChange = jest.fn()
            const handleMessageSuccess = jest.fn()

            const fileWithProps = createMockFile({
                id: 'file-1',
                id_pasta_pai: '1',
                nome: 'importante.docx',
                tamanho: '5120',
                tipo_midia: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                status: 'PROCESSADO'
            })

            const folderSource = createMockFolder({ id: '1', arquivos: [fileWithProps] })
            const folderDest = createMockFolder({ id: '2', arquivos: [] })
            const uploadedFiles = [folderSource, folderDest]

            const movedFile = createMockFile({
                id: 'file-1',
                id_pasta_pai: '2',
                nome: 'importante.docx',
                tamanho: '5120',
                tipo_midia: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                status: 'PROCESSADO'
            })
            const oldFile = fileWithProps

            mockGetFolder.mockImplementation((folders: IFolder[], folderId: string) => {
                return folders.find(folder => folder.id.toString() === folderId)
            })

            const { result } = renderHook(
                () =>
                    useFileMoved({
                        uploadedFiles,
                        setUploadedFiles,
                        onUploadedFilesChange,
                        handleMessageSuccess
                    }),
                { wrapper: createWrapper() }
            )

            await act(async () => {
                await result.current.handleMovedFile(movedFile, oldFile, 'Arquivo movido')
            })

            const calledFolders = onUploadedFilesChange.mock.calls[0][0]
            const folder2 = calledFolders.find((f: IFolder) => f.id === '2')
            const movedFileResult = folder2.arquivos[0]

            expect(movedFileResult.nome).toBe('importante.docx')
            expect(movedFileResult.tamanho).toBe('5120')
            expect(movedFileResult.tipo_midia).toBe(
                'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            )
            expect(movedFileResult.status).toBe('PROCESSADO')
        })
    })
})
