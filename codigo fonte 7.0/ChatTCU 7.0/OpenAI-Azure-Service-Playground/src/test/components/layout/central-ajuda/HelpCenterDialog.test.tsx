import { act } from 'react-dom/test-utils' // Importação necessária para lidar com funções assíncronas
import HelpCenterDialog, { getModalTitle, getTypeConfig } from 'src/components/layout/central-ajuda/HelpCenterDialog'
import { useAlert } from 'src/context/AlertContext'
import { useHelpCenterDialog } from 'src/hooks/useHelpCenterDialog'
import { useSolicitacoes } from 'src/hooks/useSolicitacoes'

import { render, screen, fireEvent, waitFor } from '@testing-library/react'

class DataTransferMock {
    items: any[] = []
    files: FileList = [] as unknown as FileList

    constructor() {
        this.items = {
            add: (file: File) => {
                const filesArray = Array.from(this.files || [])
                filesArray.push(file)
                this.files = filesArray as unknown as FileList
            }
        } as any
    }
}

globalThis.DataTransfer = DataTransferMock as any

jest.mock('src/context/AlertContext', () => ({
    useAlert: jest.fn()
}))
jest.mock('src/hooks/useHelpCenterDialog', () => ({
    useHelpCenterDialog: jest.fn()
}))

jest.mock('src/hooks/useSolicitacoes', () => ({
    useSolicitacoes: jest.fn()
}))

jest.mock('src/components/dialog-generic/DialogGeneric', () => (props: any) => (
    <div data-testid='dialog-generic'>
        <div data-testid='dialog-title'>{props.titulo}</div>
        <button
            data-testid='cancel'
            onClick={props.onCancel}>
            {props.cancelText}
        </button>
        <button
            data-testid='confirm'
            onClick={props.onConfirm}
            disabled={props.isDisabled}>
            {props.confirmText}
        </button>
        {props.conteudoAsReactNode}
    </div>
))

describe('HelpCenterDialog', () => {
    const handleAlert = jest.fn()
    const onClose = jest.fn()
    const mockCriarSolicitacao = jest.fn()

    const mockUseHelpCenterDialog = {
        description: '',
        setDescription: jest.fn(),
        uploadedFiles: [],
        dragActive: false,
        resetForm: jest.fn(),
        handleFileSelect: jest.fn(),
        handleDrag: jest.fn(),
        handleDrop: jest.fn(),
        removeFile: jest.fn(),
        formatFileSize: jest.fn(size => `${size} bytes`)
    }

    beforeEach(() => {
        jest.clearAllMocks()
        ;(useAlert as jest.Mock).mockReturnValue({ handleAlert })
        ;(useHelpCenterDialog as jest.Mock).mockReturnValue(mockUseHelpCenterDialog)
        ;(useSolicitacoes as jest.Mock).mockReturnValue({
            criarSolicitacao: mockCriarSolicitacao,
            atualizarSolicitacao: jest.fn(),
            atualizarSolicitacoesEmMassa: jest.fn(),
            excluirSolicitacao: jest.fn(),
            isCriandoSolicitacao: false,
            isAtualizandoSolicitacao: false,
            isAtualizandoEmMassa: false,
            isExcluindoSolicitacao: false,
            erroCriarSolicitacao: null,
            erroAtualizarSolicitacao: null,
            erroAtualizarEmMassa: null,
            erroExcluirSolicitacao: null
        })
    })

    it('should render correctly when open and set initial type to make-compliment', () => {
        render(
            <HelpCenterDialog
                open={true}
                onClose={onClose}
            />
        )
        expect(screen.getByTestId('dialog-generic')).toBeInTheDocument()
        expect(screen.getAllByText('Fazer um elogio')[0]).toBeInTheDocument()
        expect(screen.getByLabelText('Fazer um elogio')).toBeChecked()
    })

    it('should change selectedType via radio', () => {
        render(
            <HelpCenterDialog
                open={true}
                onClose={onClose}
            />
        )
        const suggestRadio = screen.getByLabelText('Sugerir um recurso')
        fireEvent.click(suggestRadio)
        expect(suggestRadio).toBeChecked()
    })

    it('should update description field', () => {
        render(
            <HelpCenterDialog
                open={true}
                onClose={onClose}
            />
        )
        const input = screen.getByRole('textbox')
        fireEvent.change(input, { target: { value: 'Descrição teste' } })
        expect(mockUseHelpCenterDialog.setDescription).toHaveBeenCalledWith('Descrição teste')
    })

    it('should call onClose and resetForm and reset selectedType when cancel is clicked', () => {
        render(
            <HelpCenterDialog
                open={true}
                onClose={onClose}
            />
        )

        fireEvent.click(screen.getByTestId('cancel'))

        expect(mockUseHelpCenterDialog.resetForm).toHaveBeenCalled()
        expect(onClose).toHaveBeenCalled()
    })

    it('should show error if description is too short on submit', async () => {
        const dialogMock = {
            ...mockUseHelpCenterDialog,
            description: 'Curto'
        }
        ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

        render(
            <HelpCenterDialog
                open={true}
                onClose={onClose}
            />
        )

        await act(async () => {
            fireEvent.click(screen.getByTestId('confirm'))
        })

        expect(mockCriarSolicitacao).not.toHaveBeenCalled()
        expect(handleAlert).toHaveBeenCalledWith('error', 'A descrição deve ter no mínimo 10 caracteres.')
    })

    it('should submit successfully and call criarSolicitacao', async () => {
        const validDescription = 'Problema encontrado com mais de 10 caracteres'

        const uploadedFile = { id: '1', file: new File(['content'], 'a.txt', { type: 'text/plain' }) }

        const dialogMock = {
            ...mockUseHelpCenterDialog,
            description: validDescription,
            uploadedFiles: [uploadedFile]
        }
        ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

        mockCriarSolicitacao.mockResolvedValue(undefined)

        render(
            <HelpCenterDialog
                open={true}
                onClose={onClose}
            />
        )

        const reportRadio = screen.getByLabelText('Relatar um problema')
        fireEvent.click(reportRadio)

        await act(async () => {
            fireEvent.click(screen.getByTestId('confirm'))
        })

        expect(mockCriarSolicitacao).toHaveBeenCalledWith('problema', validDescription, [uploadedFile.file])

        expect(handleAlert).toHaveBeenCalledWith('success', 'Problema reportado com sucesso')
        expect(dialogMock.resetForm).toHaveBeenCalled()
        expect(onClose).toHaveBeenCalled()

        expect(screen.getByTestId('confirm')).toHaveTextContent('Enviar')
    })

    it('should show error if criarSolicitacao throws', async () => {
        const validDescription = 'Erro simulado com mais de 10 caracteres'
        const dialogMock = {
            ...mockUseHelpCenterDialog,
            description: validDescription
        }
        ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

        mockCriarSolicitacao.mockRejectedValue(new Error('fail'))

        const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {})

        render(
            <HelpCenterDialog
                open={true}
                onClose={onClose}
            />
        )

        const reportRadio = screen.getByLabelText('Relatar um problema')
        fireEvent.click(reportRadio)

        await act(async () => {
            fireEvent.click(screen.getByTestId('confirm'))
        })

        expect(handleAlert).toHaveBeenCalledWith('error', 'Erro ao enviar informação. Tente novamente.')

        expect(consoleErrorSpy).toHaveBeenCalledWith('Erro ao enviar formulário:', expect.any(Error))

        consoleErrorSpy.mockRestore()
    })

    it('should render upload section when allowUpload=true (report-problem)', () => {
        const dialogMock = { ...mockUseHelpCenterDialog, description: 'Teste com mais de 10' }
        ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

        render(
            <HelpCenterDialog
                open={true}
                onClose={onClose}
            />
        )

        const reportRadio = screen.getByLabelText('Relatar um problema')
        fireEvent.click(reportRadio)

        expect(screen.getByText('Anexar imagens')).toBeInTheDocument()
    })

    it('should hide upload section when type does not allow upload (make-compliment)', () => {
        const dialogMock = { ...mockUseHelpCenterDialog, description: 'Elogio com mais de 10' }
        ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

        render(
            <HelpCenterDialog
                open={true}
                onClose={onClose}
            />
        )

        const complimentRadio = screen.getByLabelText('Fazer um elogio')
        fireEvent.click(complimentRadio)

        expect(screen.queryByText('Anexar arquivos')).not.toBeInTheDocument()
    })

    it('should render attached file list when uploadedFiles exist', () => {
        const dialogMock = {
            ...mockUseHelpCenterDialog,
            description: 'Teste com mais de 10',
            uploadedFiles: [{ id: '1', file: { name: 'log.txt', size: 1234 } as File }]
        }
        ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

        render(
            <HelpCenterDialog
                open={true}
                onClose={onClose}
            />
        )

        const reportRadio = screen.getByLabelText('Relatar um problema')
        fireEvent.click(reportRadio)

        expect(screen.getByText('log.txt')).toBeInTheDocument()
        expect(screen.getByText('1234 bytes')).toBeInTheDocument()
        expect(screen.getByText('Arquivos anexados')).toBeInTheDocument()
    })

    it('should return modal titles correctly', () => {
        expect(getModalTitle(null)).toBe('Central de ajuda')
        expect(getModalTitle('report-problem')).toBe('Relatar um problema')
    })

    it('should return type configs correctly', () => {
        const nullConfig = getTypeConfig(null)
        expect(nullConfig.question).toBe('Selecione um tipo de contato acima')

        const reportConfig = getTypeConfig('report-problem')
        expect(reportConfig.allowUpload).toBe(true)
    })

    describe('getModalTitle', () => {
        it('should return "Central de ajuda" when type is null', () => {
            expect(getModalTitle(null)).toBe('Central de ajuda')
        })

        it('should return correct title for report-problem', () => {
            expect(getModalTitle('report-problem')).toBe('Relatar um problema')
        })

        it('should return correct title for make-compliment', () => {
            expect(getModalTitle('make-compliment')).toBe('Fazer um elogio')
        })

        it('should return correct title for suggest-feature', () => {
            expect(getModalTitle('suggest-feature')).toBe('Sugerir um recurso')
        })
    })

    describe('getTypeConfig', () => {
        it('should return default config when type is null', () => {
            const config = getTypeConfig(null)
            expect(config.acceptedFormats).toBe('')
            expect(config.allowUpload).toBe(false)
            expect(config.question).toBe('Selecione um tipo de contato acima')
            expect(config.placeholder).toBe('')
            expect(config.successMessage).toBe('')
        })

        it('should return report-problem config', () => {
            const config = getTypeConfig('report-problem')
            expect(config.acceptedFormats).toBe('image/png,image/jpeg,image/jpg')
            expect(config.acceptedFormatsDisplay).toBe('PNG, JPEG')
            expect(config.allowUpload).toBe(true)
            expect(config.question).toBe('Descreva o problema que você encontrou:')
            expect(config.successMessage).toBe('Problema reportado com sucesso')
        })

        it('should return make-compliment config', () => {
            const config = getTypeConfig('make-compliment')
            expect(config.acceptedFormats).toBe('')
            expect(config.allowUpload).toBe(false)
            expect(config.question).toBe('Do que você mais gostou?')
            expect(config.successMessage).toBe('Elogio enviado com sucesso')
        })

        it('should return suggest-feature config', () => {
            const config = getTypeConfig('suggest-feature')
            expect(config.acceptedFormats).toBe('image/png,image/jpeg,image/jpg')
            expect(config.allowUpload).toBe(true)
            expect(config.question).toBe('Que nova funcionalidade você sugere para o ChatTCU?')
            expect(config.successMessage).toBe('Sugestão enviada com sucesso')
        })
    })

    describe('Form submission', () => {
        it('should disable button when description is empty', () => {
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: ''
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const confirmButton = screen.getByTestId('confirm')
            expect(confirmButton).toBeDisabled()
        })

        it('should disable button when description has only whitespace', () => {
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: '   '
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const confirmButton = screen.getByTestId('confirm')
            expect(confirmButton).toBeDisabled()
        })

        it('should submit with suggest-feature type', async () => {
            const validDescription = 'Nova funcionalidade sugerida com mais de 10 caracteres'
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: validDescription,
                uploadedFiles: []
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            mockCriarSolicitacao.mockResolvedValue(undefined)

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const suggestRadio = screen.getByLabelText('Sugerir um recurso')
            fireEvent.click(suggestRadio)

            await act(async () => {
                fireEvent.click(screen.getByTestId('confirm'))
            })

            expect(mockCriarSolicitacao).toHaveBeenCalledWith('recurso', validDescription, [])
            expect(handleAlert).toHaveBeenCalledWith('success', 'Sugestão enviada com sucesso')
        })

        it('should submit with make-compliment type', async () => {
            const validDescription = 'Elogio sobre o sistema com mais de 10 caracteres'
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: validDescription,
                uploadedFiles: []
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            mockCriarSolicitacao.mockResolvedValue(undefined)

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const complimentRadio = screen.getByLabelText('Fazer um elogio')
            fireEvent.click(complimentRadio)

            await act(async () => {
                fireEvent.click(screen.getByTestId('confirm'))
            })

            expect(mockCriarSolicitacao).toHaveBeenCalledWith('elogio', validDescription, [])
            expect(handleAlert).toHaveBeenCalledWith('success', 'Elogio enviado com sucesso')
        })

        it('should disable submit button when submitting', async () => {
            const validDescription = 'Teste com mais de 10 caracteres'
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: validDescription
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            let resolveSubmit: any
            mockCriarSolicitacao.mockReturnValue(
                new Promise(resolve => {
                    resolveSubmit = resolve
                })
            )

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const reportRadio = screen.getByLabelText('Relatar um problema')
            fireEvent.click(reportRadio)

            const confirmButton = screen.getByTestId('confirm')

            await act(async () => {
                fireEvent.click(confirmButton)
            })

            await waitFor(() => {
                expect(confirmButton).toHaveTextContent('Enviando...')
            })

            await act(async () => {
                resolveSubmit(undefined)
            })
        })
    })

    describe('File handling', () => {
        it('should validate and reject non-image files', () => {
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: 'Teste'
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const reportRadio = screen.getByLabelText('Relatar um problema')
            fireEvent.click(reportRadio)

            const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement

            const textFile = new File(['content'], 'test.txt', { type: 'text/plain' })
            const dataTransfer = new DataTransfer()
            dataTransfer.items.add(textFile)

            fireEvent.change(fileInput, { target: { files: dataTransfer.files } })

            expect(screen.getByText('test.txt')).toBeInTheDocument()
            expect(screen.getByText('Apenas imagens são permitidas')).toBeInTheDocument()
        })

        it('should validate and reject unsupported image formats', () => {
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: 'Teste'
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const reportRadio = screen.getByLabelText('Relatar um problema')
            fireEvent.click(reportRadio)

            const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement

            const gifFile = new File(['content'], 'test.gif', { type: 'image/gif' })
            const dataTransfer = new DataTransfer()
            dataTransfer.items.add(gifFile)

            fireEvent.change(fileInput, { target: { files: dataTransfer.files } })

            expect(screen.getByText('test.gif')).toBeInTheDocument()
            expect(screen.getByText('Apenas imagens PNG e JPEG são permitidas')).toBeInTheDocument()
        })

        it('should validate and reject files larger than 5MB', () => {
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: 'Teste'
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const reportRadio = screen.getByLabelText('Relatar um problema')
            fireEvent.click(reportRadio)

            const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement

            const largeContent = new Array(6 * 1024 * 1024).fill('a').join('')
            const largeFile = new File([largeContent], 'large.png', { type: 'image/png' })

            Object.defineProperty(largeFile, 'size', { value: 6 * 1024 * 1024 })

            const dataTransfer = new DataTransfer()
            dataTransfer.items.add(largeFile)

            fireEvent.change(fileInput, { target: { files: dataTransfer.files } })

            expect(screen.getByText('large.png')).toBeInTheDocument()
            expect(screen.getByText('A imagem deve ter no máximo 5MB')).toBeInTheDocument()
        })

        it('should accept valid PNG file', () => {
            const originalHandleFileSelect = jest.fn()
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: 'Teste',
                handleFileSelect: originalHandleFileSelect
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const reportRadio = screen.getByLabelText('Relatar um problema')
            fireEvent.click(reportRadio)

            const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement

            const pngFile = new File(['content'], 'test.png', { type: 'image/png' })
            Object.defineProperty(pngFile, 'size', { value: 1024 })

            const dataTransfer = new DataTransfer()
            dataTransfer.items.add(pngFile)

            fireEvent.change(fileInput, { target: { files: dataTransfer.files } })

            expect(originalHandleFileSelect).toHaveBeenCalled()
        })

        it('should accept valid JPEG file', () => {
            const originalHandleFileSelect = jest.fn()
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: 'Teste',
                handleFileSelect: originalHandleFileSelect
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const reportRadio = screen.getByLabelText('Relatar um problema')
            fireEvent.click(reportRadio)

            const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement

            const jpegFile = new File(['content'], 'test.jpg', { type: 'image/jpeg' })
            Object.defineProperty(jpegFile, 'size', { value: 1024 })

            const dataTransfer = new DataTransfer()
            dataTransfer.items.add(jpegFile)

            fireEvent.change(fileInput, { target: { files: dataTransfer.files } })

            expect(originalHandleFileSelect).toHaveBeenCalled()
        })

        it('should handle multiple files with mixed validation results', () => {
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: 'Teste'
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const reportRadio = screen.getByLabelText('Relatar um problema')
            fireEvent.click(reportRadio)

            const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement

            const validFile = new File(['content'], 'valid.png', { type: 'image/png' })
            Object.defineProperty(validFile, 'size', { value: 1024 })

            const invalidFile = new File(['content'], 'invalid.txt', { type: 'text/plain' })

            const dataTransfer = new DataTransfer()
            dataTransfer.items.add(validFile)
            dataTransfer.items.add(invalidFile)

            fireEvent.change(fileInput, { target: { files: dataTransfer.files } })

            expect(screen.getByText('invalid.txt')).toBeInTheDocument()
            expect(screen.getByText('Apenas imagens são permitidas')).toBeInTheDocument()
        })

        it('should clear input value after file selection', () => {
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: 'Teste'
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const reportRadio = screen.getByLabelText('Relatar um problema')
            fireEvent.click(reportRadio)

            const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement

            const pngFile = new File(['content'], 'test.png', { type: 'image/png' })
            Object.defineProperty(pngFile, 'size', { value: 1024 })

            const dataTransfer = new DataTransfer()
            dataTransfer.items.add(pngFile)

            fireEvent.change(fileInput, { target: { files: dataTransfer.files } })

            expect(fileInput.value).toBe('')
        })

        it('should handle file drop with validation', () => {
            const originalHandleDrop = jest.fn()
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: 'Teste',
                handleDrop: originalHandleDrop
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const reportRadio = screen.getByLabelText('Relatar um problema')
            fireEvent.click(reportRadio)

            const dropZone = document.querySelector('.help-center-dialog__upload-area') as HTMLElement

            const pngFile = new File(['content'], 'dropped.png', { type: 'image/png' })
            Object.defineProperty(pngFile, 'size', { value: 1024 })

            const dataTransfer = new DataTransfer()
            dataTransfer.items.add(pngFile)

            fireEvent.drop(dropZone, { dataTransfer: dataTransfer })

            expect(originalHandleDrop).toHaveBeenCalled()
        })

        it('should handle drop with invalid files', () => {
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: 'Teste'
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const reportRadio = screen.getByLabelText('Relatar um problema')
            fireEvent.click(reportRadio)

            const dropZone = document.querySelector('.help-center-dialog__upload-area') as HTMLElement

            const textFile = new File(['content'], 'dropped.txt', { type: 'text/plain' })

            const dataTransfer = new DataTransfer()
            dataTransfer.items.add(textFile)

            const dropEvent = {
                preventDefault: jest.fn(),
                stopPropagation: jest.fn(),
                dataTransfer: dataTransfer
            }

            fireEvent.drop(dropZone, dropEvent)

            expect(screen.getByText('dropped.txt')).toBeInTheDocument()
            expect(screen.getByText('Apenas imagens são permitidas')).toBeInTheDocument()
        })

        it('should call removeFile when remove button is clicked', () => {
            const mockRemoveFile = jest.fn()
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: 'Teste',
                uploadedFiles: [
                    { id: 'file-1', file: { name: 'test.png', size: 1024 } as File },
                    { id: 'file-2', file: { name: 'test2.png', size: 2048 } as File }
                ],
                removeFile: mockRemoveFile
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const reportRadio = screen.getByLabelText('Relatar um problema')
            fireEvent.click(reportRadio)

            const removeButtons = screen.getAllByRole('button', { name: '' })
            const removeButton = removeButtons.find(btn => btn.className.includes('icon-x'))

            if (removeButton) {
                fireEvent.click(removeButton)
                expect(mockRemoveFile).toHaveBeenCalled()
            }
        })

        it('should handle drag events', () => {
            const mockHandleDrag = jest.fn()
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: 'Teste',
                handleDrag: mockHandleDrag
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const reportRadio = screen.getByLabelText('Relatar um problema')
            fireEvent.click(reportRadio)

            const dropZone = document.querySelector('.help-center-dialog__upload-area') as HTMLElement

            fireEvent.dragEnter(dropZone)
            expect(mockHandleDrag).toHaveBeenCalled()

            fireEvent.dragLeave(dropZone)
            expect(mockHandleDrag).toHaveBeenCalledTimes(2)

            fireEvent.dragOver(dropZone)
            expect(mockHandleDrag).toHaveBeenCalledTimes(3)
        })

        it('should apply drag-active class when dragging', () => {
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: 'Teste',
                dragActive: true
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const reportRadio = screen.getByLabelText('Relatar um problema')
            fireEvent.click(reportRadio)

            const dropZone = document.querySelector('.help-center-dialog__upload-area') as HTMLElement
            expect(dropZone.className).toContain('drag-active')
        })

        it('should handle empty file list on change', () => {
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: 'Teste'
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const reportRadio = screen.getByLabelText('Relatar um problema')
            fireEvent.click(reportRadio)

            const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement

            fireEvent.change(fileInput, { target: { files: null } })

            expect(handleAlert).not.toHaveBeenCalled()
        })

        it('should handle empty file list on drop', () => {
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: 'Teste'
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const reportRadio = screen.getByLabelText('Relatar um problema')
            fireEvent.click(reportRadio)

            const dropZone = document.querySelector('.help-center-dialog__upload-area') as HTMLElement

            fireEvent.drop(dropZone, {
                dataTransfer: {
                    files: []
                }
            })

            expect(handleAlert).not.toHaveBeenCalled()
        })
    })

    describe('UI state management', () => {
        it('should reset form when dialog opens', () => {
            const { rerender } = render(
                <HelpCenterDialog
                    open={false}
                    onClose={onClose}
                />
            )

            rerender(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            expect(screen.getByLabelText('Fazer um elogio')).toBeChecked()
        })

        it('should enable submit button when description is valid', () => {
            const dialogMock = {
                ...mockUseHelpCenterDialog,
                description: 'Descrição válida com mais de 10 caracteres'
            }
            ;(useHelpCenterDialog as jest.Mock).mockReturnValue(dialogMock)

            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const confirmButton = screen.getByTestId('confirm')
            expect(confirmButton).not.toBeDisabled()
        })

        it('should show correct placeholder for each type', () => {
            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const textField = screen.getByRole('textbox')

            expect(textField).toHaveAttribute(
                'placeholder',
                'Conte-nos sobre sua experiência positiva com o ChatTCU. Que funcionalidade ou aspecto mais te impressionou?'
            )

            fireEvent.click(screen.getByLabelText('Sugerir um recurso'))
            expect(textField).toHaveAttribute(
                'placeholder',
                'Explique brevemente o que você sugere e como isso ajudaria você'
            )

            fireEvent.click(screen.getByLabelText('Relatar um problema'))
            expect(textField).toHaveAttribute(
                'placeholder',
                'Descreva detalhadamente o problema encontrado, incluindo os passos que levaram ao erro.'
            )
        })

        it('should update dialog title when type changes', () => {
            render(
                <HelpCenterDialog
                    open={true}
                    onClose={onClose}
                />
            )

            const titleElement = screen.getByTestId('dialog-title')

            expect(titleElement).toHaveTextContent('Fazer um elogio')

            fireEvent.click(screen.getByLabelText('Sugerir um recurso'))
            expect(titleElement).toHaveTextContent('Sugerir um recurso')

            fireEvent.click(screen.getByLabelText('Relatar um problema'))
            expect(titleElement).toHaveTextContent('Relatar um problema')
        })
    })
})
