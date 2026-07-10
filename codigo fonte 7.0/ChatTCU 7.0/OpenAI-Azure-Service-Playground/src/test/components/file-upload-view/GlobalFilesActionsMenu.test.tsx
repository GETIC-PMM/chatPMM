/* eslint-disable no-irregular-whitespace */
import React from 'react'
import { fireEvent, render, screen } from '@testing-library/react'
import '@testing-library/jest-dom/extend-expect'

import { AlertProvider } from '../../../../src/context/AlertContext'
import { Environment, EnvironmentContext } from '../../../context/AppContext'
import { LocaleProvider } from '../../../context/LocaleContext'
import { ISelectedFiles } from 'src/shared/interfaces/SelectedFiles'
import GlobalFilesActionsMenu from 'src/components/global-files-actions-menu/GlobalFilesActionsMenu'

jest.mock('src/locales/intlHelper', () => ({
    formatMessage: jest.fn(key => {
        if (key === 'label.excluirSelecionados') return 'Excluir Selecionados'
        if (key === 'label.moverAllSelecionados') return 'Mover Selecionados'
        if (key === 'label.excluirAllSelecionados') return 'Excluir todos selecionados'
        return key
    }),
    setIntl: jest.fn()
}))

jest.mock(
    '../../../components/folder-actions-menu/components/delete-selected-file-modal/DeleteSelectedFileModal',
    () => {
        return function MockDeleteSelectedFileModal(props: any) {
            if (!props.open) {
                return <div data-testid='modal-open-status'>false</div>
            }

            return (
                <div data-testid='mock-delete-modal'>
                    <div data-testid='modal-open-status'>true</div>{' '}
                    <button
                        data-testid='modal-confirm-button'
                        onClick={props.onConfirm}>
                        Confirmar
                    </button>
                    <button
                        data-testid='modal-cancel-button'
                        onClick={props.onCancel}>
                        Cancelar
                    </button>
                </div>
            )
        }
    }
)

jest.mock('../../../components/move-file-modal/MoveFileModal', () => {
    return function MockMoveFileModal(props: any) {
        if (!props.openModalMoveFile) {
            return null
        }
        return (
            <div data-testid='mock-move-modal'>
                <button
                    data-testid='modal-move-confirm-button'
                    onClick={() =>
                        props.onMoveFile({ itens: [], itens_com_erros: [], mensagem: 'Movido' }, 'folder-dest', {})
                    }>
                    Confirmar Mover
                </button>
            </div>
        )
    }
})

const Wrapper = ({ children }: { children: React.ReactNode }) => (
    <EnvironmentContext.Provider value={Environment.Browser}>
        <LocaleProvider>
            <AlertProvider>{children}</AlertProvider>
        </LocaleProvider>
    </EnvironmentContext.Provider>
)

const mockFile: any = { id: 'file-1', nome: 'arquivo.txt' }

const mockFilesSelectedEmpty: ISelectedFiles[] = []

const mockFilesSelectedOne: ISelectedFiles[] = [{ folder_name: 'Pasta A', selected_files: [mockFile] }]

const mockFilesSelectedMultiple: ISelectedFiles[] = [
    { folder_name: 'Pasta A', selected_files: [mockFile] },
    { folder_name: 'Pasta B', selected_files: [mockFile] }
]

const mockFilteredFolder = [
    { id: '1', nome: 'Pasta A' },
    { id: '2', nome: 'Pasta B' },
    { id: '3', nome: 'Pasta C' }
]

describe('GlobalFilesActionsMenu Component', () => {
    const mockHandleDeleteFiles = jest.fn()
    const mockHandleMoveFiles = jest.fn()

    beforeEach(() => {
        mockHandleDeleteFiles.mockClear()
        mockHandleMoveFiles.mockClear()
        ;(jest.requireMock('src/locales/intlHelper').formatMessage as jest.Mock).mockClear()
        ;(jest.requireMock('src/locales/intlHelper').setIntl as jest.Mock).mockClear()
    })

    it('não deve renderizar nada se "filesSelected" estiver vazio', () => {
        render(
            <GlobalFilesActionsMenu
                filesSelected={mockFilesSelectedEmpty}
                handleDeleteFiles={mockHandleDeleteFiles}
                handleMoveFiles={mockHandleMoveFiles}
                filteredFolder={mockFilteredFolder}
            />,
            { wrapper: Wrapper }
        )

        expect(screen.queryByTestId('global-files-action-menu-3-dots')).not.toBeInTheDocument()
    })

    it('não deve renderizar nada se arquivos de apenas UMA pasta estiverem selecionados', () => {
        render(
            <GlobalFilesActionsMenu
                filesSelected={mockFilesSelectedOne}
                handleDeleteFiles={mockHandleDeleteFiles}
                handleMoveFiles={mockHandleMoveFiles}
                filteredFolder={mockFilteredFolder}
            />,
            { wrapper: Wrapper }
        )

        expect(screen.queryByTestId('global-files-action-menu-3-dots')).not.toBeInTheDocument()
    })

    it('deve renderizar o botão de menu quando arquivos de MÚLTIPLAS pastas estiverem selecionados', () => {
        render(
            <GlobalFilesActionsMenu
                filesSelected={mockFilesSelectedMultiple}
                handleDeleteFiles={mockHandleDeleteFiles}
                handleMoveFiles={mockHandleMoveFiles}
                filteredFolder={mockFilteredFolder}
            />,
            { wrapper: Wrapper }
        )

        expect(screen.getByTestId('global-files-action-menu-3-dots')).toBeInTheDocument()
    })

    it('deve abrir o menu, o modal de exclusão e chamar "handleDeleteFiles" ao confirmar', () => {
        render(
            <GlobalFilesActionsMenu
                filesSelected={mockFilesSelectedMultiple}
                handleDeleteFiles={mockHandleDeleteFiles}
                handleMoveFiles={mockHandleMoveFiles}
                filteredFolder={mockFilteredFolder}
            />,
            { wrapper: Wrapper }
        )

        const menuButton = screen.getByTestId('global-files-action-menu-3-dots')
        fireEvent.click(menuButton)

        const deleteMenuItem = screen.getByTestId('delete-selected-files-button')
        expect(deleteMenuItem).toBeInTheDocument()

        fireEvent.click(deleteMenuItem)
        expect(screen.getByTestId('mock-delete-modal')).toBeInTheDocument()
        expect(screen.getByTestId('modal-open-status')).toHaveTextContent('true')

        expect(mockHandleDeleteFiles).not.toHaveBeenCalled()

        const confirmButton = screen.getByTestId('modal-confirm-button')
        fireEvent.click(confirmButton)
        expect(mockHandleDeleteFiles).toHaveBeenCalledTimes(1)
        expect(screen.getByTestId('modal-open-status')).toHaveTextContent('false')
    })

    it('deve fechar o modal ao clicar em cancelar', () => {
        render(
            <GlobalFilesActionsMenu
                filesSelected={mockFilesSelectedMultiple}
                handleDeleteFiles={mockHandleDeleteFiles}
                handleMoveFiles={mockHandleMoveFiles}
                filteredFolder={mockFilteredFolder}
            />,
            { wrapper: Wrapper }
        )

        fireEvent.click(screen.getByTestId('global-files-action-menu-3-dots'))
        fireEvent.click(screen.getByTestId('delete-selected-files-button'))

        expect(screen.getByTestId('modal-open-status')).toHaveTextContent('true')

        fireEvent.click(screen.getByTestId('modal-cancel-button'))

        expect(screen.getByTestId('modal-open-status')).toHaveTextContent('false')

        expect(mockHandleDeleteFiles).not.toHaveBeenCalled()
    })
})
