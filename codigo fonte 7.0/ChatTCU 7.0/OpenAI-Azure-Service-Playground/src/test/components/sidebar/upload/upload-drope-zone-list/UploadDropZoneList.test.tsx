import React from 'react'
import { act } from 'react-dom/test-utils'
import { render, screen } from '@testing-library/react'
import { LocaleProvider } from 'src/context/LocaleContext'
import { UploadDropZoneList } from 'src/components/sidebar/upload/upload-drope-zone-list/UploadDropeZoneList'
import { IUserInfo } from 'src/hooks/useUserInfo'

const mockUseDropzone = jest.fn()
jest.mock('react-dropzone', () => ({
    useDropzone: (options: any) => mockUseDropzone(options)
}))

jest.mock('src/components/sidebar/upload/upload-drop-zone/DragMessage', () => ({
    DragMessage: ({ isDragAccept, isDragReject, isDragActive, profile, desabledUpload, isGabiAgent }: any) => (
        <div data-testid='drag-message'>
            {isDragAccept && <span data-testid='drag-accept'>Drag Accept</span>}
            {isDragReject && <span data-testid='drag-reject'>Drag Reject</span>}
            {isDragActive && <span data-testid='drag-active'>Drag Active</span>}
            {desabledUpload && <span data-testid='upload-disabled'>Upload Disabled</span>}
            {isGabiAgent && <span data-testid='gabi-agent'>Gabi Agent</span>}
        </div>
    )
}))

const mockProfile: IUserInfo = {
    login: 'test-user',
    perfilDev: false,
    perfilDevOrPreview: false,
    perfilPreview: false,
    name: 'Test User',
    initialLetters: 'TU'
}

describe('UploadDropZoneList', () => {
    const mockHandleMessageErro = jest.fn()
    const mockOnFilesSelected = jest.fn()

    beforeEach(() => {
        jest.clearAllMocks()
        mockUseDropzone.mockImplementation(options => {
            const onDrop = options?.onDrop
            return {
                getRootProps: () => ({}),
                getInputProps: () => ({}),
                isDragActive: false,
                isDragAccept: false,
                isDragReject: false,
                onDrop
            }
        })
        render(<LocaleProvider>{undefined}</LocaleProvider>)
    })

    afterAll(() => {
        jest.restoreAllMocks()
        jest.resetModules()
    })

    describe('Renderização básica', () => {
        it('deve renderizar o componente corretamente', () => {
            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    profile={mockProfile}
                />
            )

            expect(screen.getByTestId('dropzone-box')).toBeInTheDocument()
            expect(screen.getByTestId('dropzone')).toBeInTheDocument()
            expect(screen.getByTestId('drag-message')).toBeInTheDocument()
        })

        it('deve renderizar com props opcionais', () => {
            render(<UploadDropZoneList handleMessageErro={mockHandleMessageErro} />)

            expect(screen.getByTestId('dropzone-box')).toBeInTheDocument()
        })
    })

    describe('Classes CSS baseadas no estado do drag', () => {
        it('deve aplicar dragActive quando arquivo é aceito durante drag', () => {
            mockUseDropzone.mockImplementation(() => ({
                getRootProps: () => ({}),
                getInputProps: () => ({}),
                isDragActive: false,
                isDragAccept: true,
                isDragReject: false
            }))

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                />
            )

            expect(screen.getByTestId('dropzone-box')).toHaveClass('dropzone dragActive')
        })

        it('deve aplicar dragReject quando arquivo inválido é arrastado', () => {
            mockUseDropzone.mockImplementation(() => ({
                getRootProps: () => ({}),
                getInputProps: () => ({}),
                isDragActive: false,
                isDragAccept: false,
                isDragReject: true
            }))

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                />
            )

            expect(screen.getByTestId('dropzone-box')).toHaveClass('dropzone dragReject')
        })

        it('não deve aplicar classes adicionais quando não há drag', () => {
            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                />
            )

            const dropzoneElement = screen.getByTestId('dropzone-box')
            expect(dropzoneElement).toHaveClass('dropzone')
            expect(dropzoneElement).not.toHaveClass('dragActive')
            expect(dropzoneElement).not.toHaveClass('dragReject')
        })
    })

    describe('Upload desabilitado', () => {
        it('deve passar disabled=true para useDropzone quando desabledUpload é true', () => {
            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    desabledUpload={true}
                />
            )

            expect(mockUseDropzone).toHaveBeenCalledWith(
                expect.objectContaining({
                    disabled: true
                })
            )
        })

        it('deve passar disabled=false quando desabledUpload é false', () => {
            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    desabledUpload={false}
                />
            )

            expect(mockUseDropzone).toHaveBeenCalledWith(
                expect.objectContaining({
                    disabled: false
                })
            )
        })
    })

    describe('Validações Gabi Agent - Limite de arquivos', () => {
        it('deve rejeitar upload quando Gabi já tem 1 arquivo carregado', async () => {
            const acceptedFile = new File(['content'], 'audio.mp3', { type: 'audio/mpeg' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={true}
                    currentFilesCount={1}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([acceptedFile], [])
            })

            expect(mockHandleMessageErro).toHaveBeenCalledWith({
                error: 'No Gabi, você pode carregar apenas 1 arquivo por vez',
                filesName: ['audio.mp3']
            })
            expect(mockOnFilesSelected).not.toHaveBeenCalled()
        })

        it('deve aceitar arquivo quando Gabi não tem arquivos carregados', async () => {
            const acceptedFile = new File(['content'], 'audio.mp3', { type: 'audio/mpeg' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={true}
                    currentFilesCount={0}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([acceptedFile], [])
            })

            expect(mockHandleMessageErro).not.toHaveBeenCalled()
            expect(mockOnFilesSelected).toHaveBeenCalled()
        })
    })

    describe('Validações Gabi Agent - Múltiplos arquivos', () => {
        it('deve aceitar apenas o primeiro arquivo quando Gabi recebe múltiplos', async () => {
            const file1 = new File(['content1'], 'audio1.mp3', { type: 'audio/mpeg' })
            const file2 = new File(['content2'], 'audio2.mp3', { type: 'audio/mpeg' })
            const file3 = new File(['content3'], 'audio3.mp3', { type: 'audio/mpeg' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={true}
                    currentFilesCount={0}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([file1, file2, file3], [])
            })

            expect(mockHandleMessageErro).toHaveBeenCalledWith({
                error: 'No Gabi, você pode carregar apenas 1 arquivo por vez',
                filesName: ['audio2.mp3', 'audio3.mp3']
            })
            expect(mockOnFilesSelected).toHaveBeenCalledWith([file1])
        })

        it('deve aceitar arquivo único sem erro quando Gabi recebe 1 arquivo', async () => {
            const file1 = new File(['content1'], 'audio1.mp3', { type: 'audio/mpeg' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={true}
                    currentFilesCount={0}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([file1], [])
            })

            expect(mockHandleMessageErro).not.toHaveBeenCalled()
            expect(mockOnFilesSelected).toHaveBeenCalledWith([file1])
        })
    })

    describe('Validações Gabi Agent - Tipos de arquivo', () => {
        it('deve aceitar arquivo MP4 válido para Gabi', async () => {
            const acceptedFile = new File(['content'], 'video.mp4', { type: 'video/mp4' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={true}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([acceptedFile], [])
            })

            expect(mockHandleMessageErro).not.toHaveBeenCalled()
            expect(mockOnFilesSelected).toHaveBeenCalledWith([acceptedFile])
        })

        it('deve aceitar arquivo MP3 válido para Gabi', async () => {
            const acceptedFile = new File(['content'], 'audio.mp3', { type: 'audio/mpeg' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={true}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([acceptedFile], [])
            })

            expect(mockHandleMessageErro).not.toHaveBeenCalled()
            expect(mockOnFilesSelected).toHaveBeenCalledWith([acceptedFile])
        })

        it('deve aceitar arquivo WAV válido para Gabi', async () => {
            const acceptedFile = new File(['content'], 'audio.wav', { type: 'audio/wav' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={true}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([acceptedFile], [])
            })

            expect(mockHandleMessageErro).not.toHaveBeenCalled()
            expect(mockOnFilesSelected).toHaveBeenCalledWith([acceptedFile])
        })

        it('deve aceitar arquivo com extensão maiúscula para Gabi', async () => {
            const acceptedFile = new File(['content'], 'audio.MP3', { type: 'audio/mpeg' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={true}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([acceptedFile], [])
            })

            expect(mockHandleMessageErro).not.toHaveBeenCalled()
            expect(mockOnFilesSelected).toHaveBeenCalledWith([acceptedFile])
        })

        it('deve rejeitar arquivo PDF para Gabi', async () => {
            const acceptedFile = new File(['content'], 'document.pdf', { type: 'application/pdf' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={true}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([acceptedFile], [])
            })

            expect(mockHandleMessageErro).toHaveBeenCalledWith({
                error: 'Tipo de arquivo não permitido (MP4, MP3, WAV)',
                filesName: ['document.pdf']
            })
            expect(mockOnFilesSelected).not.toHaveBeenCalled()
        })

        it('deve rejeitar arquivo TXT para Gabi', async () => {
            const acceptedFile = new File(['content'], 'document.txt', { type: 'text/plain' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={true}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([acceptedFile], [])
            })

            expect(mockHandleMessageErro).toHaveBeenCalledWith({
                error: 'Tipo de arquivo não permitido (MP4, MP3, WAV)',
                filesName: ['document.txt']
            })
            expect(mockOnFilesSelected).not.toHaveBeenCalled()
        })

        it('deve aceitar arquivo com tipo MIME vazio mas extensão válida para Gabi', async () => {
            const acceptedFile = new File(['content'], 'audio.mp3', { type: '' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={true}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([acceptedFile], [])
            })

            expect(mockHandleMessageErro).not.toHaveBeenCalled()
            expect(mockOnFilesSelected).toHaveBeenCalledWith([acceptedFile])
        })
    })

    describe('Validações modo padrão (não-Gabi) - Tipos de arquivo', () => {
        it('deve aceitar arquivo PDF no modo padrão', async () => {
            const acceptedFile = new File(['content'], 'document.pdf', { type: 'application/pdf' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={false}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([acceptedFile], [])
            })

            expect(mockHandleMessageErro).not.toHaveBeenCalled()
            expect(mockOnFilesSelected).toHaveBeenCalledWith([acceptedFile])
        })

        it('deve aceitar arquivo DOCX no modo padrão', async () => {
            const acceptedFile = new File(['content'], 'document.docx', {
                type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={false}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([acceptedFile], [])
            })

            expect(mockHandleMessageErro).not.toHaveBeenCalled()
            expect(mockOnFilesSelected).toHaveBeenCalledWith([acceptedFile])
        })

        it('deve aceitar arquivo XLSX no modo padrão', async () => {
            const acceptedFile = new File(['content'], 'spreadsheet.xlsx', {
                type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={false}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([acceptedFile], [])
            })

            expect(mockHandleMessageErro).not.toHaveBeenCalled()
            expect(mockOnFilesSelected).toHaveBeenCalledWith([acceptedFile])
        })

        it('deve aceitar arquivo CSV no modo padrão', async () => {
            const acceptedFile = new File(['content'], 'data.csv', { type: 'text/csv' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={false}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([acceptedFile], [])
            })

            expect(mockHandleMessageErro).not.toHaveBeenCalled()
            expect(mockOnFilesSelected).toHaveBeenCalledWith([acceptedFile])
        })

        it('deve aceitar arquivo MP3 no modo padrão', async () => {
            const acceptedFile = new File(['content'], 'audio.mp3', { type: 'audio/mpeg' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={false}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([acceptedFile], [])
            })

            expect(mockHandleMessageErro).not.toHaveBeenCalled()
            expect(mockOnFilesSelected).toHaveBeenCalledWith([acceptedFile])
        })

        it('deve aceitar arquivo MP4 no modo padrão', async () => {
            const acceptedFile = new File(['content'], 'video.mp4', { type: 'video/mp4' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={false}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([acceptedFile], [])
            })

            expect(mockHandleMessageErro).not.toHaveBeenCalled()
            expect(mockOnFilesSelected).toHaveBeenCalledWith([acceptedFile])
        })

        it('deve aceitar múltiplos arquivos válidos no modo padrão', async () => {
            const file1 = new File(['content1'], 'doc1.pdf', { type: 'application/pdf' })
            const file2 = new File(['content2'], 'doc2.pdf', { type: 'application/pdf' })
            const file3 = new File(['content3'], 'doc3.pdf', { type: 'application/pdf' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={false}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([file1, file2, file3], [])
            })

            expect(mockHandleMessageErro).not.toHaveBeenCalled()
            expect(mockOnFilesSelected).toHaveBeenCalledWith([file1, file2, file3])
        })
    })

    describe('Validações de arquivos rejeitados pelo dropzone', () => {
        it('deve chamar handleMessageErro quando arquivo inválido é rejeitado no modo padrão', async () => {
            const fileRejections = [
                {
                    file: { name: 'invalid.txt' } as File,
                    errors: [{ code: 'file-invalid-type', message: 'File type not accepted' }]
                }
            ]

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={false}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([], fileRejections)
            })

            expect(mockHandleMessageErro).toHaveBeenCalledWith({
                error: 'Tipo de arquivo não permitido (PDF, XLSX, DOCX, CSV)',
                filesName: ['invalid.txt']
            })
            expect(mockOnFilesSelected).not.toHaveBeenCalled()
        })

        it('deve chamar handleMessageErro com mensagem Gabi quando arquivo inválido é rejeitado no modo Gabi', async () => {
            const fileRejections = [
                {
                    file: { name: 'invalid.txt' } as File,
                    errors: [{ code: 'file-invalid-type', message: 'File type not accepted' }]
                }
            ]

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={true}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([], fileRejections)
            })

            expect(mockHandleMessageErro).toHaveBeenCalledWith({
                error: 'Tipo de arquivo não permitido (MP4, MP3, WAV)',
                filesName: ['invalid.txt']
            })
            expect(mockOnFilesSelected).not.toHaveBeenCalled()
        })

        it('deve processar múltiplos arquivos rejeitados', async () => {
            const fileRejections = [
                {
                    file: { name: 'invalid1.txt' } as File,
                    errors: [{ code: 'file-invalid-type', message: 'File type not accepted' }]
                },
                {
                    file: { name: 'invalid2.exe' } as File,
                    errors: [{ code: 'file-invalid-type', message: 'File type not accepted' }]
                }
            ]

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([], fileRejections)
            })

            expect(mockHandleMessageErro).toHaveBeenCalledWith({
                error: 'Tipo de arquivo não permitido (PDF, XLSX, DOCX, CSV)',
                filesName: ['invalid1.txt', 'invalid2.exe']
            })
        })

        it('não deve processar arquivos rejeitados com outros tipos de erro', async () => {
            const fileRejections = [
                {
                    file: { name: 'toobig.pdf' } as File,
                    errors: [{ code: 'file-too-large', message: 'File is too large' }]
                }
            ]

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([], fileRejections)
            })

            expect(mockHandleMessageErro).not.toHaveBeenCalled()
            expect(mockOnFilesSelected).toHaveBeenCalled()
        })

        it('não deve processar rejections sem erros', async () => {
            const fileRejections = [
                {
                    file: { name: 'file.pdf' } as File,
                    errors: []
                }
            ]

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([], fileRejections)
            })

            expect(mockHandleMessageErro).not.toHaveBeenCalled()
            expect(mockOnFilesSelected).toHaveBeenCalled()
        })
    })

    describe('Configuração de tipos de arquivo aceitos', () => {
        it('deve configurar tipos de arquivo para Gabi', () => {
            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    isGabiAgent={true}
                />
            )

            const gabiTypes = {
                'video/mp4': ['.mp4', '.MP4'],
                'audio/mpeg': ['.mp3', '.MP3'],
                'audio/wav': ['.wav', '.WAV']
            }

            expect(mockUseDropzone).toHaveBeenCalledWith(
                expect.objectContaining({
                    accept: gabiTypes
                })
            )
        })

        it('deve configurar tipos de arquivo padrão quando não é Gabi', () => {
            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    isGabiAgent={false}
                />
            )

            const defaultTypes = {
                'application/pdf': ['.pdf', '.PDF'],
                'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx', '.DOCX'],
                'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx', '.XLSX'],
                'text/csv': ['.csv', '.CSV'],
                'audio/mpeg': ['.mp3', '.MP3'],
                'video/mp4': ['.mp4', '.MP4']
            }

            expect(mockUseDropzone).toHaveBeenCalledWith(
                expect.objectContaining({
                    accept: defaultTypes
                })
            )
        })
    })

    describe('Callback onFilesSelected', () => {
        it('deve chamar onFilesSelected com arquivos aceitos', async () => {
            const acceptedFile = new File(['content'], 'document.pdf', { type: 'application/pdf' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([acceptedFile], [])
            })

            expect(mockOnFilesSelected).toHaveBeenCalledWith([acceptedFile])
        })

        it('não deve chamar onFilesSelected quando não é fornecido', async () => {
            const acceptedFile = new File(['content'], 'document.pdf', { type: 'application/pdf' })

            render(<UploadDropZoneList handleMessageErro={mockHandleMessageErro} />)

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([acceptedFile], [])
            })
        })

        it('deve chamar onFilesSelected para cada drop de arquivos', async () => {
            const file1 = new File(['content1'], 'doc1.pdf', { type: 'application/pdf' })
            const file2 = new File(['content2'], 'doc2.pdf', { type: 'application/pdf' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop

            await act(async () => {
                onDrop([file1], [])
            })

            expect(mockOnFilesSelected).toHaveBeenCalledWith([file1])
            expect(mockOnFilesSelected).toHaveBeenCalledTimes(1)

            await act(async () => {
                onDrop([file2], [])
            })

            expect(mockOnFilesSelected).toHaveBeenCalledTimes(2)
            expect(mockOnFilesSelected).toHaveBeenLastCalledWith([file2])
        })
    })

    describe('Passagem de props para DragMessage', () => {
        it('deve passar props corretas para DragMessage quando é Gabi', () => {
            mockUseDropzone.mockImplementation(() => ({
                getRootProps: () => ({}),
                getInputProps: () => ({}),
                isDragActive: true,
                isDragAccept: true,
                isDragReject: false
            }))

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    profile={mockProfile}
                    desabledUpload={false}
                    isGabiAgent={true}
                />
            )

            expect(screen.getByTestId('drag-accept')).toBeInTheDocument()
            expect(screen.getByTestId('drag-active')).toBeInTheDocument()
            expect(screen.getByTestId('gabi-agent')).toBeInTheDocument()
        })

        it('deve passar desabledUpload para DragMessage', () => {
            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    desabledUpload={true}
                />
            )

            expect(screen.getByTestId('upload-disabled')).toBeInTheDocument()
        })

        it('deve passar isDragReject para DragMessage', () => {
            mockUseDropzone.mockImplementation(() => ({
                getRootProps: () => ({}),
                getInputProps: () => ({}),
                isDragActive: false,
                isDragAccept: false,
                isDragReject: true
            }))

            render(<UploadDropZoneList handleMessageErro={mockHandleMessageErro} />)

            expect(screen.getByTestId('drag-reject')).toBeInTheDocument()
        })
    })

    describe('Cenários edge case', () => {
        it('deve lidar com currentFilesCount undefined para Gabi', async () => {
            const acceptedFile = new File(['content'], 'audio.mp3', { type: 'audio/mpeg' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={true}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([acceptedFile], [])
            })

            expect(mockHandleMessageErro).not.toHaveBeenCalled()
            expect(mockOnFilesSelected).toHaveBeenCalled()
        })

        it('deve aceitar arquivo quando apenas rejeições vazias são passadas', async () => {
            const acceptedFile = new File(['content'], 'document.pdf', { type: 'application/pdf' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([acceptedFile], [])
            })

            expect(mockHandleMessageErro).not.toHaveBeenCalled()
            expect(mockOnFilesSelected).toHaveBeenCalledWith([acceptedFile])
        })

        it('deve processar corretamente quando não há arquivos aceitos nem rejeitados', async () => {
            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([], [])
            })

            expect(mockHandleMessageErro).not.toHaveBeenCalled()
            expect(mockOnFilesSelected).toHaveBeenCalledWith([])
        })
    })

    describe('Fluxo completo Gabi - Validações em cascata', () => {
        it('deve validar limite de arquivos antes de validar tipo (Gabi)', async () => {
            const pdfFile = new File(['content'], 'document.pdf', { type: 'application/pdf' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={true}
                    currentFilesCount={1}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([pdfFile], [])
            })

            expect(mockHandleMessageErro).toHaveBeenCalledWith({
                error: 'No Gabi, você pode carregar apenas 1 arquivo por vez',
                filesName: ['document.pdf']
            })
            expect(mockOnFilesSelected).not.toHaveBeenCalled()
        })

        it('deve validar múltiplos arquivos e depois validar tipo (Gabi)', async () => {
            const file1 = new File(['content1'], 'audio.mp3', { type: 'audio/mpeg' })
            const file2 = new File(['content2'], 'video.mp4', { type: 'video/mp4' })

            render(
                <UploadDropZoneList
                    handleMessageErro={mockHandleMessageErro}
                    onFilesSelected={mockOnFilesSelected}
                    isGabiAgent={true}
                    currentFilesCount={0}
                />
            )

            const onDrop = mockUseDropzone.mock.calls[0][0].onDrop
            await act(async () => {
                onDrop([file1, file2], [])
            })

            expect(mockHandleMessageErro).toHaveBeenCalledWith({
                error: 'No Gabi, você pode carregar apenas 1 arquivo por vez',
                filesName: ['video.mp4']
            })
            expect(mockOnFilesSelected).toHaveBeenCalledWith([file1])
        })
    })
})
