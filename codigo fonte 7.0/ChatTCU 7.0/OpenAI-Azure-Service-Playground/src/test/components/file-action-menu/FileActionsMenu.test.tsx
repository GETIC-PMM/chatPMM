/* eslint-disable @typescript-eslint/no-extra-semi */
import React from 'react'

import { fireEvent, render, screen } from '@testing-library/react'

import '@testing-library/jest-dom'
import FileActionsMenu from '../../../components/file-actions-menu/FileActionsMenu'
import { AlertProvider } from '../../../context/AlertContext'
import { LocaleProvider } from 'src/context/LocaleContext'

jest.mock('../../../components/file-actions-menu/DownloadMenu', () => ({ file, handleDownloadFile }) => (
    <div data-testid='download-menu'>
        <button
            data-testid='download-button'
            onClick={() => handleDownloadFile(file, false)}>
            Download
        </button>
    </div>
))
jest.mock('../../../utils/enum/MidiasAceitasEnum', () => {
    const MidiasAceitasEnumMock = {
        PDF: { label: 'pdf', icon: 'icon-pdf', extensaoSimplificada: 'pdf' },
        DOCX: {
            label: 'docx',
            icon: 'icon-doc-word',
            extensaoSimplificada: 'vnd.openxmlformats-officedocument.wordprocessingml.document'
        },
        XLSX: {
            label: 'xlsx',
            icon: 'icon-xls-excel',
            extensaoSimplificada: 'vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        },
        LINK: { label: 'link', icon: 'icon-link', extensaoSimplificada: '' },
        CSV: { label: 'csv', icon: 'icon-xls-excel', extensaoSimplificada: 'csv' }
    }

    return {
        MidiasAceitasEnum: MidiasAceitasEnumMock,
        getMidiaByExtensao: jest.fn().mockImplementation(tipo_midia => {
            if (tipo_midia === 'link') return MidiasAceitasEnumMock.LINK
            if (tipo_midia === 'pdf') return MidiasAceitasEnumMock.PDF
            return null
        })
    }
})

jest.mock('../../../components/move-file-modal/MoveFileModal', () => ({ openModalMoveFile, file, onMoveFile }) => (
    <div
        data-testid='move-file-modal'
        style={{ display: openModalMoveFile ? 'block' : 'none' }}>
        <button
            data-testid='move-success-btn'
            onClick={() =>
                onMoveFile(
                    {
                        mensagem: 'Arquivo movido com sucesso',
                        itens: [file],
                        itens_com_erros: []
                    },
                    file
                )
            }>
            Success
        </button>
        <button
            data-testid='move-error-btn'
            onClick={() =>
                onMoveFile(
                    {
                        mensagem: 'Erro ao mover arquivo',
                        itens: [],
                        itens_com_erros: [{ arquivo: file.nome, erro: 'Erro ao mover' }]
                    },
                    file
                )
            }>
            Error
        </button>
    </div>
))

jest.mock(
    '../../../components/dialog-generic/DialogGeneric',
    () =>
        ({ open, titulo, confirmText, onConfirm, showCancelButton }) =>
            (
                <div
                    data-testid='dialog-generic'
                    style={{ display: open ? 'block' : 'none' }}>
                    <div data-testid='dialog-title'>{titulo}</div>
                    <button
                        data-testid='dialog-confirm-btn'
                        onClick={onConfirm}>
                        {confirmText}
                    </button>
                    {!showCancelButton && <span data-testid='no-cancel-button' />}
                </div>
            )
)

describe('FileActionsMenu', () => {
    const originalAddEventListener = document.addEventListener
    const originalRemoveEventListener = document.removeEventListener

    beforeAll(() => {
        document.addEventListener = jest.fn()
        document.removeEventListener = jest.fn()
    })

    afterAll(() => {
        document.addEventListener = originalAddEventListener
        document.removeEventListener = originalRemoveEventListener
    })

    const mockFile = {
        id: 'file1',
        id_pasta_pai: 'folder1',
        tipo_midia: 'pdf',
        nome: 'Test File.pdf'
    }

    const mockLinkFile = {
        id: 'link1',
        id_pasta_pai: 'folder1',
        tipo_midia: 'link',
        nome: 'Test Link'
    }

    const mockFilteredFolder = [{ id: '1' }, { id: '2' }]
    const mockHandleEditFile = jest.fn().mockImplementation(() => Promise.resolve(true))
    const mockHandleDeleteFile = jest.fn()
    const mockHandleDownloadFile = jest.fn().mockImplementation(() => Promise.resolve())
    const mockHandleMovedFile = jest.fn()

    const mockProfile = {
        perfilDev: true
    }

    const renderComponent = (props = {}) => {
        return render(
            <LocaleProvider>
                <AlertProvider>
                    <FileActionsMenu
                        file={mockFile}
                        filteredFolder={mockFilteredFolder}
                        handleEditFile={mockHandleEditFile}
                        handleDeleteFile={mockHandleDeleteFile}
                        handleDownloadFile={mockHandleDownloadFile}
                        handleMovedFile={mockHandleMovedFile}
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

    it('deve renderizar o botão do menu', () => {
        renderComponent()
        expect(screen.getByRole('button')).toBeInTheDocument()
    })

    it('deve abrir o menu quando o botão é clicado', () => {
        renderComponent()
        fireEvent.click(screen.getByRole('button'))
        expect(screen.getByRole('menu')).toBeInTheDocument()
    })

    it('deve renderizar todos os itens do menu', () => {
        renderComponent()
        fireEvent.click(screen.getByRole('button'))
        const menuItems = screen.getAllByRole('menuitem')

        expect(menuItems).toHaveLength(4)
        expect(screen.getByText('Renomear')).toBeInTheDocument()
        expect(screen.getByText('Excluir')).toBeInTheDocument()
        expect(screen.getByText('Mover')).toBeInTheDocument()
        expect(screen.getByRole('menuitem', { name: /informações/i })).toBeInTheDocument()
    })

    it('deve chamar handleEditFile quando Renomear é clicado', () => {
        renderComponent()
        fireEvent.click(screen.getByRole('button'))
        fireEvent.click(screen.getByText('Renomear'))

        const dialogs = screen.getAllByTestId('dialog-generic')
        const editDialog = dialogs.find(dialog =>
            dialog.querySelector('[data-testid="dialog-title"]')?.textContent?.includes('Renomear')
        )

        if (editDialog) {
            expect(editDialog).toHaveStyle('display: block')
            const confirmButtons = screen.getAllByTestId('dialog-confirm-btn')
            const editConfirmButton = confirmButtons.find(
                btn => btn.textContent === 'Confirmar' && btn.closest('[data-testid="dialog-generic"]') === editDialog
            )
            fireEvent.click(editConfirmButton!)
        } else {
            expect(screen.getByTestId('edit-file-modal')).toHaveStyle('display: block')
            fireEvent.click(screen.getByTestId('save-edit-btn'))
        }

        expect(mockHandleEditFile).toHaveBeenCalledWith(mockFile)
    })

    it('deve chamar handleDeleteFile quando Excluir é clicado', () => {
        renderComponent()
        fireEvent.click(screen.getByRole('button'))
        fireEvent.click(screen.getByText('Excluir'))

        expect(screen.getByText('Excluir arquivo')).toBeInTheDocument()

        const confirmButtons = screen.getAllByTestId('dialog-confirm-btn')
        const deleteConfirmButton = confirmButtons.find(
            btn =>
                btn.textContent === 'Confirmar' &&
                btn.parentElement?.querySelector('[data-testid="dialog-title"]')?.textContent === 'Excluir arquivo'
        )
        fireEvent.click(deleteConfirmButton!)
        expect(mockHandleDeleteFile).toHaveBeenCalledWith('folder1', 'file1')
    })

    it('não deve renderizar opção Mover quando filteredFolder tem tamanho 1', () => {
        renderComponent({ filteredFolder: [{ id: '1' }] })
        fireEvent.click(screen.getByRole('button'))
        expect(screen.queryByText('Copiar')).not.toBeInTheDocument()
        expect(screen.queryByText('Mover')).not.toBeInTheDocument()
    })

    it('deve abrir MoveFileModal quando Mover é clicado', () => {
        renderComponent()
        fireEvent.click(screen.getByRole('button'))
        fireEvent.click(screen.getByText('Mover'))
        expect(screen.getByTestId('move-file-modal')).toHaveStyle('display: block')
    })

    it('deve retornar null quando file prop é null', () => {
        const { container } = renderComponent({ file: null })
        expect(container).toBeEmptyDOMElement()
    })

    it('deve processar sucesso na operação de movimentação', async () => {
        renderComponent()
        fireEvent.click(screen.getByRole('button'))
        fireEvent.click(screen.getByText('Mover'))

        fireEvent.click(screen.getByTestId('move-success-btn'))

        expect(mockHandleMovedFile).toHaveBeenCalledWith(mockFile, mockFile, 'Arquivo movido com sucesso')
    })

    it('deve mostrar o botão de propriedades quando perfilDev é true', () => {
        renderComponent({ profile: mockProfile })
        fireEvent.click(screen.getByRole('button'))
        expect(screen.getByRole('menuitem', { name: /informações/i })).toBeInTheDocument()
    })

    it('deve abrir o diálogo de propriedades quando o botão é clicado', () => {
        renderComponent({ profile: mockProfile })
        fireEvent.click(screen.getByRole('button'))

        fireEvent.click(screen.getByRole('menuitem', { name: /informações/i }))

        const dialogTitles = screen.getAllByTestId('dialog-title')
        const propertiesTitle = dialogTitles.find(title => title.textContent === 'Informações')
        expect(propertiesTitle).toBeInTheDocument()

        const propertiesDialog = propertiesTitle?.closest('[data-testid="dialog-generic"]')
        expect(propertiesDialog).toHaveStyle('display: block')

        const confirmButtons = screen.getAllByTestId('dialog-confirm-btn')
        const closeButton = confirmButtons.find(btn => btn.textContent === 'Fechar')
        fireEvent.click(closeButton!)
        expect(propertiesDialog).toHaveStyle('display: none')
    })

    it('deve registrar e remover event listener para clicks externos', () => {
        renderComponent()

        expect(document.addEventListener).toHaveBeenCalledWith('click', expect.any(Function))

        const { unmount } = renderComponent()
        unmount()

        expect(document.removeEventListener).toHaveBeenCalledWith('click', expect.any(Function))
    })

    it('deve mostrar menu de download adicional para arquivos do tipo link', () => {
        renderComponent({ file: mockLinkFile })
        fireEvent.click(screen.getByRole('button'))

        const linkMenuItems = screen.getAllByRole('menuitem')
        expect(linkMenuItems.length).toBeGreaterThanOrEqual(4)
    })
})
