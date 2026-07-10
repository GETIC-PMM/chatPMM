import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import FolderActionsMenu from '../../../components/folder-actions-menu/FolderActionsMenu'
import { AlertProvider } from '../../../context/AlertContext'
import { LocaleProvider } from 'src/context/LocaleContext'

jest.mock(
    '../../../components/edit-folder-modal/EditFolderModal',
    () =>
        ({ openModalEditFolder }) =>
            openModalEditFolder ? <div>Mock EditFolderModal</div> : null
)
jest.mock('../../../components/dialog-generic/DialogGeneric', () => {
    return function MockDialogGeneric({ open, titulo, onConfirm, onCancel }) {
        return open ? (
            <div data-testid='dialog'>
                <div>{titulo}</div>
                <button onClick={onConfirm}>Confirmar</button>
                <button onClick={onCancel}>Cancelar</button>
            </div>
        ) : null
    }
})

jest.mock(
    '../../../components/move-file-modal/MoveFileModal',
    () =>
        ({ openModalMoveFile }) =>
            openModalMoveFile ? <div>Mock MoveFileModal</div> : null
)

describe('FolderActionsMenu', () => {
    const mockFolder = {
        id: 'id',
        nome: 'Pasta Teste',
        arquivos: [
            { id: 'arquivo1', selected: true },
            { id: 'arquivo2', selected: false }
        ]
    }
    const mockHandleEditFolder = jest.fn()
    const mockHandleDeleteFolder = jest.fn()
    const mockHandleMovedFileBulk = jest.fn()
    const mockHandleDeleteFiles = jest.fn()

    const renderComponent = (props = {}) => {
        return render(
            <LocaleProvider>
                <AlertProvider>
                    <FolderActionsMenu
                        folder={mockFolder}
                        filteredFolder={[{}, {}]}
                        handleEditFolder={mockHandleEditFolder}
                        handleDeleteFolder={mockHandleDeleteFolder}
                        handleMovedFileBulk={mockHandleMovedFileBulk}
                        handleDeleteFiles={mockHandleDeleteFiles}
                        filesSelected={[]}
                        {...props}
                    />
                </AlertProvider>
            </LocaleProvider>
        )
    }

    beforeEach(() => {
        jest.clearAllMocks()
    })

    it('deve renderizar o botão de menu', () => {
        renderComponent()
        expect(screen.getByTestId(`folder-action-menu-3-dots-${mockFolder.id}`)).toBeInTheDocument()
    })

    it('deve abrir o menu ao clicar no botão', () => {
        renderComponent()
        fireEvent.click(screen.getByTestId(`folder-action-menu-3-dots-${mockFolder.id}`))
        expect(screen.getByRole('menu')).toBeInTheDocument()
    })

    it('deve abrir o modal de edição ao clicar em "Renomear"', async () => {
        renderComponent()
        fireEvent.click(screen.getByTestId(`folder-action-menu-3-dots-${mockFolder.id}`))
        fireEvent.click(screen.getByText('Renomear'))
        await waitFor(() => {
            expect(screen.getByText('Mock EditFolderModal')).toBeInTheDocument()
        })
    })

    it('deve abrir o modal de exclusão ao clicar em "Excluir pasta"', async () => {
        renderComponent()
        fireEvent.click(screen.getByTestId(`folder-action-menu-3-dots-${mockFolder.id}`))
        fireEvent.click(screen.getByText('Excluir pasta'))
        await waitFor(() => {
            expect(screen.getByTestId('dialog')).toBeInTheDocument()
        })
    })

    it('deve abrir o modal de exclusão de arquivos selecionados', async () => {
        renderComponent()
        fireEvent.click(screen.getByTestId(`folder-action-menu-3-dots-${mockFolder.id}`))
        fireEvent.click(screen.getByText('Excluir'))
        await waitFor(() => {
            expect(screen.getByText('Excluir arquivos selecionados')).toBeInTheDocument()
        })
    })

    it('deve abrir o modal de movimentação de arquivos selecionados', async () => {
        renderComponent()
        fireEvent.click(screen.getByTestId(`folder-action-menu-3-dots-${mockFolder.id}`))
        fireEvent.click(screen.getByText('Mover'))
        await waitFor(() => {
            expect(screen.getByText('Mock MoveFileModal')).toBeInTheDocument()
        })
    })

    it('não deve mostrar opção de mover quando há apenas uma pasta', () => {
        renderComponent({ filteredFolder: [{}] })
        fireEvent.click(screen.getByTestId(`folder-action-menu-3-dots-${mockFolder.id}`))
        expect(screen.queryByText('Copiar')).not.toBeInTheDocument()
        expect(screen.queryByText('Mover ')).not.toBeInTheDocument()
    })
})
