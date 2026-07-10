import { act, renderHook } from '@testing-library/react'
import { useFileSelection } from '../../hooks/useFileSelection'
import { IFolder, IFile } from '../../shared/interfaces/Folder'

const mockIsAllFilesSelected = jest.fn()
const mockGetSelectedFiles = jest.fn()

const createMockFile = (overrides: Partial<IFile> = {}): IFile => ({
    id: 'file1',
    nome: 'test-file.pdf',
    usuario: 'test-user',
    st_removido: false,
    id_pasta_pai: '1',
    data_criacao: new Date(),
    st_arquivo: true,
    tamanho: 1024,
    tipo_midia: 'application/pdf',
    nome_blob: 'test-file.pdf',
    status: 'PRONTO',
    selected: false,
    progress: 100,
    show: true,
    uploaded: true,
    ...overrides
})

// Helper para criar mock de IFolder
const createMockFolder = (overrides: Partial<IFolder> = {}): IFolder => ({
    id: '1',
    nome: 'Folder 1',
    usuario: 'test-user',
    st_removido: false,
    id_pasta_pai: '',
    data_criacao: new Date(),
    st_arquivo: false,
    tamanho: 0,
    tipo_midia: '',
    nome_blob: '',
    status: 'PRONTO',
    arquivos: [],
    open: true,
    upload: false,
    show: true,
    selected: false,
    ...overrides
})

describe('useFileSelection', () => {
    let uploadedFilesMock: IFolder[]
    let setUploadedFilesMock
    let onUploadedFilesChangeMock
    let onSelectFileMock

    beforeEach(() => {
        uploadedFilesMock = [
            createMockFolder({
                id: '1',
                nome: 'Folder 1',
                selected: false,
                open: true,
                arquivos: [
                    createMockFile({ id: 'file1', selected: true, id_pasta_pai: '1' }),
                    createMockFile({ id: 'file2', nome: 'test-file2.pdf', selected: true, id_pasta_pai: '1' })
                ]
            }),
            createMockFolder({
                id: '2',
                nome: 'Folder 2',
                selected: false,
                arquivos: [
                    createMockFile({ id: 'file3', nome: 'test-file3.pdf', selected: false, id_pasta_pai: '2' }),
                    createMockFile({ id: 'file4', nome: 'test-file4.pdf', selected: true, id_pasta_pai: '2' })
                ]
            })
        ]

        setUploadedFilesMock = jest.fn()
        onUploadedFilesChangeMock = jest.fn()
        onSelectFileMock = jest.fn()

        mockIsAllFilesSelected.mockReset()
        mockGetSelectedFiles.mockReset()
    })

    it('should not proceed if the file to update is not found', () => {
        const { result } = renderHook(() =>
            useFileSelection({
                uploadedFiles: uploadedFilesMock,
                setUploadedFiles: setUploadedFilesMock,
                onUploadedFilesChange: onUploadedFilesChangeMock,
                onSelectFile: onSelectFileMock,
                isAllFilesSelected: mockIsAllFilesSelected,
                getSelectedFiles: mockGetSelectedFiles,
                setIsSelectingFile: mockGetSelectedFiles
            })
        )

        act(() => {
            result.current.handleSelectFile(uploadedFilesMock[0], 'non-existent-file-id', true)
        })

        expect(setUploadedFilesMock).not.toHaveBeenCalled()
        expect(onUploadedFilesChangeMock).not.toHaveBeenCalled()
        expect(onSelectFileMock).not.toHaveBeenCalled()
    })

    it('should update the selected status of a file and refresh the folders', () => {
        mockGetSelectedFiles.mockReturnValue([{ id: 'file1', selected: true }])

        const { result } = renderHook(() =>
            useFileSelection({
                uploadedFiles: uploadedFilesMock,
                setUploadedFiles: setUploadedFilesMock,
                onUploadedFilesChange: onUploadedFilesChangeMock,
                onSelectFile: onSelectFileMock,
                isAllFilesSelected: mockIsAllFilesSelected,
                getSelectedFiles: mockGetSelectedFiles,
                setIsSelectingFile: mockGetSelectedFiles
            })
        )

        act(() => {
            result.current.handleSelectFile(uploadedFilesMock[0], 'file1', true)
        })

        expect(setUploadedFilesMock).toHaveBeenCalledWith(
            expect.arrayContaining([
                expect.objectContaining({
                    id: '1',
                    arquivos: expect.arrayContaining([expect.objectContaining({ id: 'file1', selected: true })])
                })
            ])
        )
        expect(onUploadedFilesChangeMock).toHaveBeenCalled()
        expect(onSelectFileMock).toHaveBeenCalledWith([{ id: 'file1', selected: true }])
    })

    it('should not call onUploadedFilesChange if it is not provided', () => {
        mockGetSelectedFiles.mockReturnValue([{ id: 'file1', selected: true }])

        const { result } = renderHook(() =>
            useFileSelection({
                uploadedFiles: uploadedFilesMock,
                setUploadedFiles: setUploadedFilesMock,
                onUploadedFilesChange: undefined,
                onSelectFile: onSelectFileMock,
                isAllFilesSelected: mockIsAllFilesSelected,
                getSelectedFiles: mockGetSelectedFiles,
                setIsSelectingFile: mockGetSelectedFiles
            })
        )

        act(() => {
            result.current.handleSelectFile(uploadedFilesMock[0], 'file1', true)
        })

        expect(setUploadedFilesMock).toHaveBeenCalled()
        expect(onUploadedFilesChangeMock).not.toHaveBeenCalled()
        expect(onSelectFileMock).toHaveBeenCalled()
    })

    it('should handle selecting all files in a folder maintaining folder state (Option A)', () => {
        mockGetSelectedFiles.mockReturnValue([
            { id: 'file1', selected: true },
            { id: 'file2', selected: true }
        ])

        const { result } = renderHook(() =>
            useFileSelection({
                uploadedFiles: uploadedFilesMock,
                setUploadedFiles: setUploadedFilesMock,
                onUploadedFilesChange: onUploadedFilesChangeMock,
                onSelectFile: onSelectFileMock,
                isAllFilesSelected: mockIsAllFilesSelected,
                getSelectedFiles: mockGetSelectedFiles,
                setIsSelectingFile: mockGetSelectedFiles
            })
        )

        act(() => {
            result.current.handleSelectFile(uploadedFilesMock[0], 'file1', true)
        })

        expect(mockIsAllFilesSelected).not.toHaveBeenCalled()
        expect(setUploadedFilesMock).toHaveBeenCalledWith(
            expect.arrayContaining([
                expect.objectContaining({
                    id: '1',
                    selected: false,
                    arquivos: expect.arrayContaining([expect.objectContaining({ id: 'file1', selected: true })])
                })
            ])
        )
        expect(onUploadedFilesChangeMock).toHaveBeenCalled()
        expect(onSelectFileMock).toHaveBeenCalled()
    })

    it('should unselect folder when unchecking a file (Option A behavior)', () => {
        const uploadedFilesWithSelectedFolder: IFolder[] = [
            createMockFolder({
                id: '1',
                nome: 'Folder 1',
                selected: true,
                open: true,
                arquivos: [
                    createMockFile({ id: 'file1', selected: true, id_pasta_pai: '1' }),
                    createMockFile({ id: 'file2', nome: 'test-file2.pdf', selected: true, id_pasta_pai: '1' })
                ]
            })
        ]

        mockGetSelectedFiles.mockReturnValue([{ id: 'file2', selected: true }])

        const { result } = renderHook(() =>
            useFileSelection({
                uploadedFiles: uploadedFilesWithSelectedFolder,
                setUploadedFiles: setUploadedFilesMock,
                onUploadedFilesChange: onUploadedFilesChangeMock,
                onSelectFile: onSelectFileMock,
                isAllFilesSelected: mockIsAllFilesSelected,
                getSelectedFiles: mockGetSelectedFiles,
                setIsSelectingFile: mockGetSelectedFiles
            })
        )

        // Desmarca file1
        act(() => {
            result.current.handleSelectFile(uploadedFilesWithSelectedFolder[0], 'file1', false)
        })

        expect(setUploadedFilesMock).toHaveBeenCalledWith(
            expect.arrayContaining([
                expect.objectContaining({
                    id: '1',
                    selected: false,
                    arquivos: expect.arrayContaining([expect.objectContaining({ id: 'file1', selected: false })])
                })
            ])
        )
        expect(mockIsAllFilesSelected).not.toHaveBeenCalled()
        expect(onUploadedFilesChangeMock).toHaveBeenCalled()
        expect(onSelectFileMock).toHaveBeenCalled()
    })
})
