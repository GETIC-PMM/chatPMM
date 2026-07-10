import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import UploadFileModal from 'src/components/upload-file-modal/UploadFileModal'
import { useUploadModal } from 'src/context/UploadModalContext'
import { useAgent } from 'src/context/AgentContext'
import { getTipoURL, TipoUrlEnum } from 'src/utils/enum/TiposUrlEnum'

jest.mock('src/context/UploadModalContext')
jest.mock('src/context/AgentContext')
jest.mock('src/utils/enum/TiposUrlEnum')

jest.mock('src/locales/intlHelper', () => ({
    formatMessage: (key: string) => key
}))

jest.mock('src/components/create-folder/CreateFolder', () => ({
    __esModule: true,
    default: ({ handleTrasitionField }: any) => (
        <div
            data-testid='create-folder'
            role='button'
            tabIndex={0}
            onClick={handleTrasitionField}
            onKeyDown={e => {
                if (e.key === 'Enter' || e.key === ' ') {
                    handleTrasitionField(e)
                }
            }}>
            Create Folder
        </div>
    )
}))

jest.mock('src/components/select_folder/SelectFolder', () => ({
    __esModule: true,
    default: () => <div data-testid='select-folder'>Select Folder</div>
}))

jest.mock('src/components/sidebar/upload/upload-drope-zone-list/UploadDropeZoneList', () => ({
    UploadDropZoneList: ({ onFilesSelected }: any) => (
        <div
            data-testid='upload-dropzone'
            role='button'
            tabIndex={0}
            onClick={() => {
                const file = new File(['content'], 'test.pdf', { type: 'application/pdf' })
                onFilesSelected([file])
            }}
            onKeyDown={e => {
                if (e.key === 'Enter' || e.key === ' ') {
                    const file = new File(['content'], 'test.pdf', { type: 'application/pdf' })
                    onFilesSelected([file])
                }
            }}>
            Upload Dropzone
        </div>
    )
}))

jest.mock('src/components/sidebar/upload/upload-drope-zone-list/UploadFileList', () => ({
    UploadFileList: ({ files, onSend, onRemoveFile, onCloseModal }: any) => (
        <div data-testid='upload-file-list'>
            {files.map((file: File, idx: number) => (
                <div
                    key={idx}
                    data-testid={`file-${idx}`}>
                    {file.name}
                    <button onClick={() => onRemoveFile(idx)}>Remove</button>
                </div>
            ))}
            <button
                onClick={onSend}
                data-testid='send-button'>
                Send
            </button>
            <button onClick={onCloseModal}>Close</button>
        </div>
    )
}))

jest.mock('src/components/sidebar/upload/upload-status/upload-error/UploadError', () => ({
    __esModule: true,
    default: ({ name, msgError, removeErrorMessage }: any) => (
        <div data-testid={`error-${name}`}>
            {msgError}
            <button onClick={() => removeErrorMessage(name)}>Remove Error</button>
        </div>
    )
}))

describe('UploadFileModal Component', () => {
    const mockSetIsUploadModalExternalCalled = jest.fn()
    const mockHandleOpenModal = jest.fn()
    const mockSetFolderName = jest.fn()
    const mockSetOpcaoSelecionada = jest.fn()
    const mockHandleFolderField = jest.fn()
    const mockUploadFile = jest.fn()
    const mockErrorFiles = jest.fn()
    const mockSetIsDownloading = jest.fn()
    const mockSetYoutubeLink = jest.fn()
    const mockSetIsInvalidLink = jest.fn()
    const mockHandleClearLink = jest.fn()
    const mockHandleLinkSubmit = jest.fn()
    const mockHandleCreateFolder = jest.fn()
    const mockHandleLinkChange = jest.fn()

    const defaultProps = {
        openModalUpdateFile: true,
        folderName: null,
        setFolderName: mockSetFolderName,
        handleOpenModal: mockHandleOpenModal,
        folders: [],
        opcaoSelecionada: 'folder1',
        setOpcaoSelecionada: mockSetOpcaoSelecionada,
        handleFolderField: mockHandleFolderField,
        uploadFile: mockUploadFile,
        errorFiles: mockErrorFiles,
        desabledUpload: false,
        isDownloading: false,
        setIsDownloading: mockSetIsDownloading,
        youtubeLink: '',
        setYoutubeLink: mockSetYoutubeLink,
        isInvalidLink: false,
        setIsInvalidLink: mockSetIsInvalidLink,
        handleClearLink: mockHandleClearLink,
        handleLinkSubmit: mockHandleLinkSubmit,
        handleCreateFolder: mockHandleCreateFolder,
        handleLinkChange: mockHandleLinkChange
    }

    beforeEach(() => {
        jest.clearAllMocks()
        ;(useUploadModal as jest.Mock).mockReturnValue({
            isUploadModalExternalCalled: false,
            setIsUploadModalExternalCalled: mockSetIsUploadModalExternalCalled
        })
        ;(useAgent as jest.Mock).mockReturnValue({
            agentId: 'default'
        })
        ;(getTipoURL as jest.Mock).mockReturnValue(TipoUrlEnum.YOUTUBE)
    })

    describe('Rendering', () => {
        it('should render modal when open', () => {
            render(<UploadFileModal {...defaultProps} />)
            expect(screen.getByText('label.carregarArquivosOuLinks')).toBeInTheDocument()
        })

        it('should not render modal when closed', () => {
            render(
                <UploadFileModal
                    {...defaultProps}
                    openModalUpdateFile={false}
                />
            )
            expect(screen.queryByText('label.carregarArquivosOuLinks')).not.toBeInTheDocument()
        })

        it('should render correct description for Gabi agent', () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(useAgent as jest.Mock).mockReturnValue({ agentId: 'gabi' })
            render(<UploadFileModal {...defaultProps} />)
            expect(screen.getByText('Carregue mídias de vídeo, áudio ou links do YouTube')).toBeInTheDocument()
        })

        it('should render correct description for non-Gabi agent', () => {
            render(<UploadFileModal {...defaultProps} />)
            expect(
                screen.getByText('Carregue arquivos ou cole links do YouTube ou de páginas da web')
            ).toBeInTheDocument()
        })
    })

    describe('Modal Close', () => {
        it('should call handleOpenModal when close button is clicked', () => {
            render(<UploadFileModal {...defaultProps} />)
            const closeButton = screen.getByLabelText('Fechar')
            fireEvent.click(closeButton)
            expect(mockHandleOpenModal).toHaveBeenCalledWith(false)
        })

        it('should reset state when modal is closed', () => {
            render(<UploadFileModal {...defaultProps} />)
            fireEvent.click(screen.getByLabelText('Fechar'))
            expect(mockHandleOpenModal).toHaveBeenCalled()
        })
    })

    describe('Folder Management', () => {
        it('should show SelectFolder by default', () => {
            render(<UploadFileModal {...defaultProps} />)
            expect(screen.getByTestId('select-folder')).toBeInTheDocument()
        })

        it('should toggle to CreateFolder when create button is clicked', async () => {
            render(<UploadFileModal {...defaultProps} />)
            const createButton = screen.getByText('Criar pasta')
            fireEvent.click(createButton)
            await waitFor(() => {
                expect(screen.getByTestId('create-folder')).toBeInTheDocument()
            })
        })
    })

    describe('File Upload', () => {
        it('should add files when dropzone is used', async () => {
            render(<UploadFileModal {...defaultProps} />)
            const dropzone = screen.getByTestId('upload-dropzone')
            fireEvent.click(dropzone)
            await waitFor(() => {
                expect(screen.getByText('test.pdf')).toBeInTheDocument()
            })
        })

        it('should remove file when remove button is clicked', async () => {
            render(<UploadFileModal {...defaultProps} />)
            fireEvent.click(screen.getByTestId('upload-dropzone'))
            await waitFor(() => {
                expect(screen.getByText('test.pdf')).toBeInTheDocument()
            })
            const removeButton = screen.getByText('Remove')
            fireEvent.click(removeButton)
            await waitFor(() => {
                expect(screen.queryByText('test.pdf')).not.toBeInTheDocument()
            })
        })

        it('should call uploadFile when send button is clicked with files', async () => {
            render(<UploadFileModal {...defaultProps} />)
            fireEvent.click(screen.getByTestId('upload-dropzone'))
            await waitFor(() => {
                expect(screen.getByText('test.pdf')).toBeInTheDocument()
            })
            const sendButton = screen.getByTestId('send-button')
            fireEvent.click(sendButton)
            expect(mockUploadFile).toHaveBeenCalled()
            expect(mockHandleOpenModal).toHaveBeenCalledWith(false)
        })

        it('should not upload when no files are selected', () => {
            render(<UploadFileModal {...defaultProps} />)
            const sendButton = screen.getByTestId('send-button')
            fireEvent.click(sendButton)
            expect(mockUploadFile).not.toHaveBeenCalled()
        })
    })

    describe('Link Handling', () => {
        it('should display link input field', () => {
            render(<UploadFileModal {...defaultProps} />)
            expect(screen.getByPlaceholderText('label.coleLink')).toBeInTheDocument()
        })

        it('should show clear button when link is entered', () => {
            render(
                <UploadFileModal
                    {...defaultProps}
                    youtubeLink='https://youtube.com/test'
                />
            )
            expect(screen.getByTestId('clear-button')).toBeInTheDocument()
        })

        it('should call handleClearLink when clear button is clicked', () => {
            render(
                <UploadFileModal
                    {...defaultProps}
                    youtubeLink='https://youtube.com/test'
                />
            )
            const clearButton = screen.getByTestId('clear-button')
            fireEvent.click(clearButton)
            expect(mockHandleClearLink).toHaveBeenCalled()
        })

        it('should convert valid YouTube link to file', async () => {
            render(
                <UploadFileModal
                    {...defaultProps}
                    youtubeLink='https://youtube.com/test'
                />
            )
            const submitButton = screen.getByTestId('submit-button')
            fireEvent.click(submitButton)
            await waitFor(() => {
                expect(mockSetYoutubeLink).toHaveBeenCalledWith('')
            })
        })

        it('should show error for invalid link', async () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(getTipoURL as jest.Mock).mockReturnValue(TipoUrlEnum.INVALID)
            render(
                <UploadFileModal
                    {...defaultProps}
                    youtubeLink='invalid-link'
                />
            )
            const submitButton = screen.getByTestId('submit-button')
            fireEvent.click(submitButton)
            await waitFor(() => {
                expect(mockSetIsInvalidLink).toHaveBeenCalledWith(true)
            })
        })

        it('should show Gabi-specific error message for invalid link', () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(useAgent as jest.Mock).mockReturnValue({ agentId: 'gabi' })
            render(
                <UploadFileModal
                    {...defaultProps}
                    isInvalidLink={true}
                />
            )
            expect(screen.getByText('Apenas links do YouTube são permitidos')).toBeInTheDocument()
        })

        it('should reject link when Gabi agent has existing files', async () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(useAgent as jest.Mock).mockReturnValue({ agentId: 'gabi' })
            render(
                <UploadFileModal
                    {...defaultProps}
                    youtubeLink='https://youtube.com/test'
                />
            )

            fireEvent.click(screen.getByTestId('upload-dropzone'))
            await waitFor(() => {
                expect(screen.getByText('test.pdf')).toBeInTheDocument()
            })

            const submitButton = screen.getByTestId('submit-button')
            fireEvent.click(submitButton)

            await waitFor(() => {
                expect(screen.getByText('No Gabi, você pode carregar apenas 1 arquivo por vez')).toBeInTheDocument()
            })
        })
    })

    describe('Modal Instance Management', () => {
        it('should dispatch uploadModalOpened event when modal opens', () => {
            const dispatchEventSpy = jest.spyOn(window, 'dispatchEvent')
            render(<UploadFileModal {...defaultProps} />)
            expect(dispatchEventSpy).toHaveBeenCalled()
        })

        it('should close modal when another modal instance opens', async () => {
            render(<UploadFileModal {...defaultProps} />)

            const event = new CustomEvent('uploadModalOpened', {
                detail: { instanceId: 'different-id' }
            })
            window.dispatchEvent(event)

            await waitFor(() => {
                expect(mockHandleOpenModal).toHaveBeenCalledWith(false)
            })
        })
    })

    describe('External Modal Call', () => {
        it('should reset external call flag when modal closes', () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(useUploadModal as jest.Mock).mockReturnValue({
                isUploadModalExternalCalled: true,
                setIsUploadModalExternalCalled: mockSetIsUploadModalExternalCalled
            })

            const { rerender } = render(<UploadFileModal {...defaultProps} />)
            rerender(
                <UploadFileModal
                    {...defaultProps}
                    openModalUpdateFile={false}
                />
            )

            expect(mockSetIsUploadModalExternalCalled).toHaveBeenCalledWith(false)
        })
    })

    describe('Link Input Disabled State', () => {
        it('should disable link input when downloading', () => {
            render(
                <UploadFileModal
                    {...defaultProps}
                    isDownloading={true}
                />
            )
            const input = screen.getByPlaceholderText('label.coleLink')
            expect(input).toBeDisabled()
        })

        it('should disable submit button when no link is entered', () => {
            render(
                <UploadFileModal
                    {...defaultProps}
                    youtubeLink=''
                />
            )
            const submitButton = screen.getByTestId('submit-button')
            expect(submitButton).toBeDisabled()
        })
    })
})
