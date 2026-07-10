/* eslint-disable prettier/prettier */
import { act, renderHook } from '@testing-library/react'
import { useHelpCenterDialog } from 'src/hooks/useHelpCenterDialog'
import { v4 } from 'uuid'


jest.mock('uuid', () => ({
    v4: jest.fn()
}))

describe('useHelpCenterDialog', () => {

    beforeEach(() => {
        (v4 as jest.Mock).mockReturnValue('mock-id-1')
    })

    afterEach(() => {
        jest.clearAllMocks()
    })

    it('deve inicializar com os estados corretos', () => {
        const { result } = renderHook(() => useHelpCenterDialog())

        expect(result.current.description).toBe('')
        expect(result.current.attachFiles).toBe(false)
        expect(result.current.shareContent).toBe('')
        expect(result.current.allowContact).toBe('')
        expect(result.current.uploadedFiles).toEqual([])
        expect(result.current.dragActive).toBe(false)
    })

    it('deve atualizar a descrição corretamente', () => {
        const { result } = renderHook(() => useHelpCenterDialog())
        const newDescription = 'Novo problema'

        act(() => {
            result.current.setDescription(newDescription)
        })

        expect(result.current.description).toBe(newDescription)
    })

    it('deve atualizar o estado dragActive corretamente no drag', () => {
        const { result } = renderHook(() => useHelpCenterDialog())

        act(() => {
            result.current.handleDrag({
                type: 'dragenter',
                preventDefault: () => {},
                stopPropagation: () => {}
            } as unknown as React.DragEvent)
        })
        expect(result.current.dragActive).toBe(true)

        act(() => {
            result.current.handleDrag({
                type: 'dragleave',
                preventDefault: () => {},
                stopPropagation: () => {}
            } as unknown as React.DragEvent)
        })
        expect(result.current.dragActive).toBe(false)


        act(() => {
            result.current.handleDrag({
                type: 'dragover',
                preventDefault: () => {},
                stopPropagation: () => {}
            } as unknown as React.DragEvent)
        })
        expect(result.current.dragActive).toBe(true)
    })



    it('deve adicionar arquivos selecionados ao estado uploadedFiles', () => {
        const { result } = renderHook(() => useHelpCenterDialog())
        const mockFile = new File(['conteudo'], 'teste.pdf', { type: 'application/pdf' })

        const mockChangeEvent = {
            target: {
                files: [mockFile]
            }
        } as unknown as React.ChangeEvent<HTMLInputElement>

        act(() => {
            (v4 as jest.Mock).mockReturnValue('file-id-1')
            result.current.handleFileSelect(mockChangeEvent)
        })

        expect(result.current.uploadedFiles).toHaveLength(1)
        expect(result.current.uploadedFiles[0].id).toBe('file-id-1')
        expect(result.current.uploadedFiles[0].file.name).toBe('teste.pdf')

        const mockFile2 = new File(['conteudo2'], 'imagem.png', { type: 'image/png' })
        const mockChangeEvent2 = {
            target: {
                files: [mockFile2]
            }
        } as unknown as React.ChangeEvent<HTMLInputElement>

        act(() => {
            (v4 as jest.Mock).mockReturnValue('file-id-2')
            result.current.handleFileSelect(mockChangeEvent2)
        })

        expect(result.current.uploadedFiles).toHaveLength(2)
        expect(result.current.uploadedFiles[1].id).toBe('file-id-2')
    })

    it('deve adicionar arquivos ao soltar (handleDrop) e resetar dragActive', () => {
        const { result } = renderHook(() => useHelpCenterDialog())
        const mockFile = new File(['conteudo'], 'dragged.txt', { type: 'text/plain' })

        const mockDropEvent = {
            preventDefault: () => {},
            stopPropagation: () => {},
            dataTransfer: {
                files: [mockFile]
            }
        } as unknown as React.DragEvent

        act(() => {
            result.current.handleDrag({
                type: 'dragenter',
                preventDefault: () => {},
                stopPropagation: () => {}
            } as unknown as React.DragEvent)
        })
        expect(result.current.dragActive).toBe(true)

        act(() => {
            (v4 as jest.Mock).mockReturnValue('drop-file-id-1')
            result.current.handleDrop(mockDropEvent)
        })

        expect(result.current.dragActive).toBe(false)
        expect(result.current.uploadedFiles).toHaveLength(1)
        expect(result.current.uploadedFiles[0].id).toBe('drop-file-id-1')
        expect(result.current.uploadedFiles[0].file.name).toBe('dragged.txt')
    })

    it('não deve adicionar arquivos ao soltar se dataTransfer.files for null', () => {
        const { result } = renderHook(() => useHelpCenterDialog())

        const mockDropEvent = {
            preventDefault: () => {},
            stopPropagation: () => {},
            dataTransfer: {
                files: null
            }
        } as unknown as React.DragEvent

        act(() => {
            result.current.handleDrop(mockDropEvent)
        })

        expect(result.current.uploadedFiles).toHaveLength(0)
    })

    it('deve remover um arquivo do estado uploadedFiles', () => {
        const { result } = renderHook(() => useHelpCenterDialog())
        const file1 = { id: 'a', file: new File([''], 'a.txt', { type: 'text/plain' }) }
        const file2 = { id: 'b', file: new File([''], 'b.pdf', { type: 'application/pdf' }) }

        act(() => {
            result.current.setUploadedFiles([file1, file2])
        })
        expect(result.current.uploadedFiles).toHaveLength(2)

        act(() => {
            result.current.removeFile('a')
        })

        expect(result.current.uploadedFiles).toHaveLength(1)
        expect(result.current.uploadedFiles[0].id).toBe('b')
    })



    it('deve formatar o tamanho do arquivo corretamente', () => {
        const { result } = renderHook(() => useHelpCenterDialog())
        expect(result.current.formatFileSize(0)).toBe('0 Bytes')
        expect(result.current.formatFileSize(512)).toBe('512 Bytes')
        expect(result.current.formatFileSize(1024)).toBe('1 KB')
        expect(result.current.formatFileSize(1536)).toBe('1.5 KB')
        expect(result.current.formatFileSize(1048576)).toBe('1 MB')
        expect(result.current.formatFileSize(1073741824)).toBe('1 GB')
    })

    it('deve chamar onSubmit com os dados corretos e resetar o formulário', () => {
        const { result } = renderHook(() => useHelpCenterDialog())
        const mockOnSubmit = jest.fn()
        const mockFile = new File(['teste'], 'file.txt', { type: 'text/plain' })

        act(() => {
            result.current.setDescription('Testando submissão')
            result.current.setAttachFiles(true)
            result.current.setShareContent('sim')
            result.current.setAllowContact('nao')
            ;(v4 as jest.Mock).mockReturnValue('submit-file-id-1')
            result.current.setUploadedFiles([{ id: 'submit-file-id-1', file: mockFile }])
        })

        act(() => {
            result.current.handleSubmit(mockOnSubmit)
        })


        expect(mockOnSubmit).toHaveBeenCalledWith({
            description: 'Testando submissão',
            attachFiles: true,
            shareContent: 'sim',
            allowContact: 'nao',
            files: [mockFile]
        })

        expect(result.current.description).toBe('')
        expect(result.current.attachFiles).toBe(false)
        expect(result.current.shareContent).toBe('')
        expect(result.current.allowContact).toBe('')
        expect(result.current.uploadedFiles).toEqual([])
    })

    it('deve resetar o formulário (resetForm)', () => {
        const { result } = renderHook(() => useHelpCenterDialog())
        const mockFile = new File(['teste'], 'reset.txt', { type: 'text/plain' })

        act(() => {
            result.current.setDescription('descrição de teste')
            result.current.setAttachFiles(true)
            result.current.setShareContent('sim')
            result.current.setAllowContact('sim')
            result.current.setUploadedFiles([{ id: 'r1', file: mockFile }])
            result.current.setDragActive(true)
        })

        expect(result.current.description).not.toBe('')
        expect(result.current.dragActive).toBe(true)
        expect(result.current.uploadedFiles).toHaveLength(1)

        act(() => {
            result.current.resetForm()
        })

        expect(result.current.description).toBe('')
        expect(result.current.attachFiles).toBe(false)
        expect(result.current.shareContent).toBe('')
        expect(result.current.allowContact).toBe('')
        expect(result.current.uploadedFiles).toEqual([])
        expect(result.current.dragActive).toBe(false)
    })
})
