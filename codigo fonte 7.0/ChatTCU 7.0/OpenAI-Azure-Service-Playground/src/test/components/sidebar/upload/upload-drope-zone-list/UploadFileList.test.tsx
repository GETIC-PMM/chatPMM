import React from 'react'
import { render, screen, fireEvent } from '@testing-library/react'
import '@testing-library/jest-dom'
import { UploadFileList } from 'src/components/sidebar/upload/upload-drope-zone-list/UploadFileList'

jest.mock('src/design-system', () => ({
    ButtonUnio: ({ children, onClick, ...rest }: any) => (
        <button
            onClick={onClick}
            {...rest}>
            {children}
        </button>
    )
}))

jest.mock('./UploadFileList.scss', () => ({}))

const createMockFile = (overrides: Partial<File> = {}) =>
    ({
        name: 'file.pdf',
        size: 2 * 1024 * 1024,
        type: 'application/pdf',
        lastModified: 1,
        ...overrides
    } as File)

const renderComponent = (props: Partial<React.ComponentProps<typeof UploadFileList>> = {}) => {
    const files = props.files ?? [createMockFile()]
    const onSend = props.onSend ?? jest.fn()
    const onCloseModal = props.onCloseModal ?? jest.fn()
    const onRemoveFile = props.onRemoveFile
    return {
        files,
        onSend,
        onCloseModal,
        onRemoveFile,
        ...render(
            <UploadFileList
                files={files}
                onSend={onSend}
                onCloseModal={onCloseModal}
                onRemoveFile={onRemoveFile}
            />
        )
    }
}

describe('UploadFileList', () => {
    it('returns null when there are no files', () => {
        const { container } = renderComponent({ files: [] })
        expect(container).toBeEmptyDOMElement()
    })

    it('renders file names with formatted pdf size', () => {
        const pdfFile = createMockFile({ name: 'note.pdf', size: 3 * 1024 * 1024 })
        renderComponent({ files: [pdfFile] })
        expect(screen.getByText('note.pdf')).toBeInTheDocument()
        expect(screen.getByText('3.00 MB')).toBeInTheDocument()
    })

    it('does not show size text for non-pdf files', () => {
        const pngFile = createMockFile({ name: 'image.png', type: 'image/png' })
        const { container } = renderComponent({ files: [pngFile] })
        const sizeBox = container.querySelector('.upload-list__size')
        expect(sizeBox).not.toHaveTextContent('MB')
    })

    it('triggers onRemoveFile with the clicked index', () => {
        const onRemoveFile = jest.fn()
        renderComponent({ onRemoveFile, files: [createMockFile()] })
        const removeButton = screen.getByRole('button', { name: '' })
        fireEvent.click(removeButton)
        expect(onRemoveFile).toHaveBeenCalledWith(0)
    })

    it('calls onCloseModal when Cancelar is clicked', () => {
        const onCloseModal = jest.fn()
        renderComponent({ onCloseModal })
        fireEvent.click(screen.getByRole('button', { name: 'Cancelar' }))
        expect(onCloseModal).toHaveBeenCalledTimes(1)
    })

    it('calls onSend with the files when Enviar is pressed', () => {
        const files = [createMockFile(), createMockFile({ name: 'other.pdf' })]
        const onSend = jest.fn()
        renderComponent({ files, onSend })
        fireEvent.click(screen.getByRole('button', { name: 'Enviar' }))
        expect(onSend).toHaveBeenCalledWith(files)
    })
})
