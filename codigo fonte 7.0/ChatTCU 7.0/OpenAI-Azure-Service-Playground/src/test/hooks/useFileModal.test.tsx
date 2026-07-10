import { renderHook, act, waitFor } from '@testing-library/react'
import { SelectChangeEvent } from '@mui/material'
import { useFileModal } from '../../hooks/useFileModal'
import { moveFile } from '../../infrastructure/api'

jest.mock('../../infrastructure/api', () => ({
    moveFile: jest.fn()
}))

describe('useFileModal', () => {
    const mockHandleOpenModal = jest.fn()
    const mockOnMoveFile = jest.fn()

    const mockFile = {
        id: '1',
        st_arquivo: true,
        id_pasta_pai: '10',
        nome: 'test-file.txt'
    }

    const mockFolder = {
        id: '2',
        st_arquivo: false,
        arquivos: [
            { id: '3', selected: true, nome: 'file1.txt' },
            { id: '4', selected: true, nome: 'file2.txt' },
            { id: '5', selected: false, nome: 'file3.txt' }
        ],
        id_pasta_pai: '10'
    }

    const mockFilteredFolder = [
        { id: '10', nome: 'Parent Folder', arquivos: [] },
        { id: '20', nome: 'Target Folder', arquivos: [] }
    ]

    const defaultProps = {
        handleOpenModal: mockHandleOpenModal,
        file: mockFile,
        filteredFolder: mockFilteredFolder,
        onMoveFile: mockOnMoveFile
    }

    beforeEach(() => {
        jest.clearAllMocks()
    })

    describe('Initial State', () => {
        it('should initialize with correct default values', () => {
            const { result } = renderHook(() => useFileModal(defaultProps))

            expect(result.current.selectedFolder).toBe('')
            expect(result.current.openModalFileExists).toBe(false)
            expect(result.current.titleMessageExists).toBe('')
            expect(result.current.messageExistsFile).toBe('')
            expect(result.current.showCancelButton).toBe(false)
            expect(result.current.showProgress).toBe(false)
            expect(result.current.isFolder).toBe(false)
        })

        it('should identify file correctly when st_arquivo is true', () => {
            const { result } = renderHook(() => useFileModal(defaultProps))

            expect(result.current.isFolder).toBe(false)
        })

        it('should identify folder correctly when st_arquivo is false', () => {
            const props = { ...defaultProps, file: mockFolder }
            const { result } = renderHook(() => useFileModal(props))

            expect(result.current.isFolder).toBe(true)
        })
    })

    describe('handleClose', () => {
        it('should reset selected folder and close modal', () => {
            const { result } = renderHook(() => useFileModal(defaultProps))

            act(() => {
                result.current.handleFolderChange({
                    target: { value: '20' }
                } as SelectChangeEvent<string>)
            })

            expect(result.current.selectedFolder).toBe('20')

            act(() => {
                result.current.handleClose()
            })

            expect(result.current.selectedFolder).toBe('')
            expect(mockHandleOpenModal).toHaveBeenCalledWith(false)
        })
    })

    describe('handleFolderChange', () => {
        it('should update selected folder', () => {
            const { result } = renderHook(() => useFileModal(defaultProps))

            act(() => {
                result.current.handleFolderChange({
                    target: { value: '20' }
                } as SelectChangeEvent<string>)
            })

            expect(result.current.selectedFolder).toBe('20')
        })
    })

    describe('handleConfirm - Move File', () => {
        it('should move a single file successfully', async () => {
            const mockMoveResponse = {
                itens: [{ id: '1', nome: 'test-file.txt' }]
            }
            ;(moveFile as jest.Mock).mockResolvedValue(mockMoveResponse)

            const { result } = renderHook(() => useFileModal(defaultProps))

            act(() => {
                result.current.handleFolderChange({
                    target: { value: '20' }
                } as SelectChangeEvent<string>)
            })

            await act(async () => {
                await result.current.handleConfirm()
            })

            await waitFor(() => {
                expect(moveFile).toHaveBeenCalledWith(['1'], '20')
                expect(mockOnMoveFile).toHaveBeenCalledWith(mockMoveResponse, mockFile, null)
                expect(mockHandleOpenModal).toHaveBeenCalledWith(false)
                expect(result.current.selectedFolder).toBe('')
                expect(result.current.showProgress).toBe(false)
            })
        })

        it('should not proceed if no folder is selected', async () => {
            const { result } = renderHook(() => useFileModal(defaultProps))

            const consoleError = jest.spyOn(console, 'error').mockImplementation()

            await act(async () => {
                await result.current.handleConfirm()
            })

            expect(consoleError).toHaveBeenCalledWith('Pasta ou arquivo não selecionado.')
            expect(moveFile).not.toHaveBeenCalled()

            consoleError.mockRestore()
        })

        it('should move folder files successfully', async () => {
            const mockMoveResponse = {
                itens: [
                    { id: '3', nome: 'file1.txt' },
                    { id: '4', nome: 'file2.txt' }
                ]
            }
            ;(moveFile as jest.Mock).mockResolvedValue(mockMoveResponse)

            const props = { ...defaultProps, file: mockFolder }
            const { result } = renderHook(() => useFileModal(props))

            act(() => {
                result.current.handleFolderChange({
                    target: { value: '20' }
                } as SelectChangeEvent<string>)
            })

            await act(async () => {
                await result.current.handleConfirm()
            })

            await waitFor(() => {
                expect(moveFile).toHaveBeenCalledWith(['3', '4'], '20')
                expect(mockOnMoveFile).toHaveBeenCalled()
            })
        })

        it('should show error if no files are selected in folder', async () => {
            const folderWithNoSelection = {
                ...mockFolder,
                arquivos: mockFolder.arquivos.map(a => ({ ...a, selected: false }))
            }

            const props = { ...defaultProps, file: folderWithNoSelection }
            const { result } = renderHook(() => useFileModal(props))

            act(() => {
                result.current.handleFolderChange({
                    target: { value: '20' }
                } as SelectChangeEvent<string>)
            })

            await act(async () => {
                await result.current.handleConfirm()
            })

            expect(result.current.openModalFileExists).toBe(true)
            expect(result.current.titleMessageExists).toBe('Erro')
            expect(result.current.messageExistsFile).toBe('Para mover, selecione pelo menos um arquivo.')
            expect(result.current.showCancelButton).toBe(false)
            expect(moveFile).not.toHaveBeenCalled()
        })
    })

    describe('setOpenModalFileExists', () => {
        it('should allow setting modal file exists state', () => {
            const { result } = renderHook(() => useFileModal(defaultProps))

            act(() => {
                result.current.setOpenModalFileExists(true)
            })

            expect(result.current.openModalFileExists).toBe(true)

            act(() => {
                result.current.setOpenModalFileExists(false)
            })

            expect(result.current.openModalFileExists).toBe(false)
        })
    })

    describe('Progress State', () => {
        it('should show progress during file move operation', async () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(moveFile as jest.Mock).mockImplementation(
                () =>
                    new Promise(resolve => {
                        setTimeout(() => resolve({ itens: [{ id: '1' }] }), 100)
                    })
            )

            const { result } = renderHook(() => useFileModal(defaultProps))

            act(() => {
                result.current.handleFolderChange({
                    target: { value: '20' }
                } as SelectChangeEvent<string>)
            })

            act(() => {
                result.current.handleConfirm()
            })

            await waitFor(() => {
                expect(result.current.showProgress).toBe(true)
            })

            await waitFor(
                () => {
                    expect(result.current.showProgress).toBe(true)
                },
                { timeout: 200 }
            )
        })
    })
})
