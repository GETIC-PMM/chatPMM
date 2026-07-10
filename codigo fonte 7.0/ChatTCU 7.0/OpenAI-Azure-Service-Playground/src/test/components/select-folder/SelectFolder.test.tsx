import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import SelectDir from '../../../components/select_folder/SelectFolder'

jest.mock('uuid', () => ({
    v4: jest.fn(() => 'test-uuid')
}))

describe('SelectFolder', () => {
    const mockFolders = [
        { id: '1', nome: 'Folder 1' },
        { id: '2', nome: 'Folder 2' },
        { id: '3', nome: 'Folder 3' }
    ]

    const mockSetOpcaoSelecionada = jest.fn()
    const mockHandleFolderField = jest.fn()

    const defaultProps = {
        folders: mockFolders,
        opcaoSelecionada: '',
        setOpcaoSelecionada: mockSetOpcaoSelecionada,
        handleFolderField: mockHandleFolderField
    }

    beforeEach(() => {
        jest.clearAllMocks()
    })

    it('should render without crashing', () => {
        render(<SelectDir {...defaultProps} />)
        expect(screen.getByRole('combobox')).toBeInTheDocument()
    })

    it('should display all folders in the dropdown', async () => {
        render(<SelectDir {...defaultProps} />)

        const select = screen.getByRole('combobox')
        fireEvent.mouseDown(select)

        await waitFor(() => {
            mockFolders.forEach(folder => {
                expect(screen.getByText(folder.nome)).toBeInTheDocument()
            })
        })
    })

    it('should call setOpcaoSelecionada when a folder is selected', async () => {
        render(<SelectDir {...defaultProps} />)

        const select = screen.getByRole('combobox')
        fireEvent.mouseDown(select)

        await waitFor(() => {
            const option = screen.getByText('Folder 1')
            fireEvent.click(option)
        })

        expect(mockSetOpcaoSelecionada).toHaveBeenCalledWith('1')
    })

    it('should toggle chevron icon when clicking', async () => {
        render(<SelectDir {...defaultProps} />)

        const chevronDown = document.querySelector('.icon-chevron-down')
        expect(chevronDown).toBeInTheDocument()

        const select = screen.getByRole('combobox')
        fireEvent.mouseDown(select)

        await waitFor(() => {
            const chevronUp = document.querySelector('.icon-chevron-up')
            expect(chevronUp).toBeInTheDocument()
        })
    })

    it('should render with empty folders array', () => {
        render(
            <SelectDir
                {...defaultProps}
                folders={[]}
            />
        )

        const select = screen.getByRole('combobox')
        fireEvent.mouseDown(select)

        expect(screen.queryByRole('option')).not.toBeInTheDocument()
    })

    it('should apply correct CSS classes', () => {
        const { container } = render(<SelectDir {...defaultProps} />)

        expect(container.querySelector('.select-folder')).toBeInTheDocument()
        expect(container.querySelector('.select-folder__select')).toBeInTheDocument()
    })
})
