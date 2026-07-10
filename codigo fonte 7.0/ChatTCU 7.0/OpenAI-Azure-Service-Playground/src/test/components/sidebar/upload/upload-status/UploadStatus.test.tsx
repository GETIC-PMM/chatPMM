import React from 'react'
import { render, screen, fireEvent } from '@testing-library/react'
import UploadStatus from '../../../../../components/sidebar/upload/upload-status/UploadStatus'

jest.mock('../../../../../components/sidebar/upload/upload-status/upload-progress/UploadProgress', () => ({
    UploadProgress: ({ name, size }: any) => (
        <div
            data-testid={`upload-progress-${name}`}
            data-size={size}>
            {name}
        </div>
    )
}))

jest.mock('../../../../../components/sidebar/upload/upload-status/upload-preparing/UploadPreparing', () => ({
    __esModule: true,
    default: ({ name, size }: any) => (
        <div
            data-testid={`upload-preparing-${name}`}
            data-size={size}>
            {name}
        </div>
    )
}))

jest.mock('../../../../../components/sidebar/upload/upload-status/upload-success/UploadSuccess', () => ({
    __esModule: true,
    default: ({ name, removeSuccessMessage }: any) => (
        <button
            data-testid={`upload-success-${name}`}
            onClick={() => removeSuccessMessage(name)}>
            success-{name}
        </button>
    )
}))

jest.mock('../../../../../components/sidebar/upload/upload-status/upload-error/UploadError', () => ({
    __esModule: true,
    default: ({ name, removeErrorMessage, msgError }: any) => (
        <button
            data-testid={`upload-error-${name}`}
            data-error={msgError}
            onClick={() => removeErrorMessage(name)}>
            error-{name}
        </button>
    )
}))

const mockFile = {} as File

describe('UploadStatus', () => {
    beforeEach(() => {
        jest.clearAllMocks()
    })

    it('renders pluralized title and child blocks with converted sizes', () => {
        render(
            <UploadStatus
                filesInUpload={[
                    {
                        temp_id: '1',
                        nome: 'doc1.pdf',
                        size: 1048576,
                        progress: 45,
                        id: '',
                        file: mockFile,
                        uploaded: false,
                        error: false,
                        selected: false
                    },
                    {
                        temp_id: '2',
                        nome: 'doc2.pdf',
                        size: 2097152,
                        progress: 80,
                        id: '',
                        file: mockFile,
                        uploaded: false,
                        error: false,
                        selected: false
                    }
                ]}
                filesInPreparing={[
                    {
                        temp_id: '3',
                        nome: 'prep.mov',
                        size: 5242880,
                        id: '',
                        file: mockFile,
                        uploaded: false,
                        error: false,
                        selected: false
                    }
                ]}
                filesInError={[]}
                filesInSuccess={[]}
                removeErrorMessage={jest.fn()}
                removeSuccessMessage={jest.fn()}
            />
        )

        expect(screen.getByText('Carregando - 2 Arquivos')).toBeInTheDocument()
        expect(screen.getByTestId('upload-progress-doc1.pdf')).toHaveAttribute('data-size', '1.00')
        expect(screen.getByTestId('upload-progress-doc2.pdf')).toHaveAttribute('data-size', '2.00')
        expect(screen.getByTestId('upload-preparing-prep.mov')).toHaveAttribute('data-size', '5.00')
    })

    it('omits title when no uploads and triggers callbacks from success/error entries', () => {
        const removeErrorMessage = jest.fn()
        const removeSuccessMessage = jest.fn()

        render(
            <UploadStatus
                filesInUpload={[]}
                filesInPreparing={[]}
                filesInError={[
                    {
                        nome: 'bad.doc',
                        size: 0,
                        temp_id: '4',
                        msgError: 'failed',
                        id: '',
                        file: mockFile,
                        uploaded: false,
                        error: false,
                        selected: false
                    }
                ]}
                filesInSuccess={[
                    {
                        nome: 'good.pdf',
                        size: 0,
                        temp_id: '5',
                        id: '',
                        file: mockFile,
                        uploaded: false,
                        error: false,
                        selected: false
                    }
                ]}
                removeErrorMessage={removeErrorMessage}
                removeSuccessMessage={removeSuccessMessage}
            />
        )

        expect(screen.queryByText(/Carregando/)).not.toBeInTheDocument()

        fireEvent.click(screen.getByTestId('upload-success-good.pdf'))
        expect(removeSuccessMessage).toHaveBeenCalledWith('good.pdf')

        fireEvent.click(screen.getByTestId('upload-error-bad.doc'))
        expect(removeErrorMessage).toHaveBeenCalledWith('bad.doc')
    })
})
