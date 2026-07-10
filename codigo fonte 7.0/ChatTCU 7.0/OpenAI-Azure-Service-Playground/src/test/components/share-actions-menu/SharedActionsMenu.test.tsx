import { render, screen, fireEvent } from '@testing-library/react'
import SharedActionsMenu, { SharedActionMenuType } from '../../../components/share-actions-menu/SharedActionsMenu'
import { ISharedChat } from '../../../infrastructure/utils/types'
import { AlertProvider } from '../../../context/AlertContext'
import removeMd from 'remove-markdown'
import { LocaleProvider } from 'src/context/LocaleContext'
import React from 'react'

const mockSharedChatItem: ISharedChat = {
    id: '1',
    usuario: 'test_user',
    st_removido: false,
    arquivos: [],
    chat: {
        id: 'chat1',
        mensagens: [],
        isLoading: false
    },
    data_compartilhamento: new Date(),
    destinatarios: [],
    messages: [],
    timestamp: new Date()
}

const mockOnDeleteItem = jest.fn()

jest.mock('../../../components/sidebar/sharing/ClipBoardUtils', () => ({
    handleCopyLink: jest.fn()
}))

describe('SharedActionsMenu component', () => {
    beforeEach(() => {
        render(<LocaleProvider>{undefined}</LocaleProvider>)
    })

    it('renders the menu button with the MoreVertRounded icon', () => {
        render(
            <AlertProvider>
                <SharedActionsMenu
                    type={SharedActionMenuType.SENT}
                    item={mockSharedChatItem}
                    onDeleteItem={mockOnDeleteItem}
                />
            </AlertProvider>
        )
        const menuButton = screen.getByRole('button')
        expect(menuButton).toBeInTheDocument()
    })

    test('shows "Excluir chat recebida" for received items', () => {
        render(
            <AlertProvider>
                <SharedActionsMenu
                    type={SharedActionMenuType.RECEIVED}
                    item={mockSharedChatItem}
                    onDeleteItem={mockOnDeleteItem}
                />
            </AlertProvider>
        )
        fireEvent.click(screen.getByRole('button'))
        const deleteText = screen.getByText(/Excluir chat recebido/i)
        expect(deleteText).toBeInTheDocument()
    })

    test('shows "Copiar link" and "Revogar link" for sent items', () => {
        render(
            <AlertProvider>
                <SharedActionsMenu
                    type={SharedActionMenuType.SENT}
                    item={mockSharedChatItem}
                    onDeleteItem={mockOnDeleteItem}
                />
            </AlertProvider>
        )
        fireEvent.click(screen.getByRole('button'))
        const copyLink = screen.getByText(/Copiar link/i)
        const revokeLink = screen.getByText(/Revogar link/i)
        expect(copyLink).toBeInTheDocument()
        expect(revokeLink).toBeInTheDocument()
    })

    test('calls onDeleteItem when "Revogar link" is clicked', () => {
        render(
            <AlertProvider>
                <SharedActionsMenu
                    type={SharedActionMenuType.SENT}
                    item={mockSharedChatItem}
                    onDeleteItem={mockOnDeleteItem}
                />
            </AlertProvider>
        )
        fireEvent.click(screen.getByRole('button'))
        fireEvent.click(screen.getByText(/Revogar link/i))
        expect(mockOnDeleteItem).toHaveBeenCalledWith(mockSharedChatItem)
    })

    test('calls handleCopyLink when "Copiar link" is clicked', () => {
        const { handleCopyLink } = require('../../../components/sidebar/sharing/ClipBoardUtils')
        render(
            <AlertProvider>
                <SharedActionsMenu
                    type={SharedActionMenuType.SENT}
                    item={mockSharedChatItem}
                    onDeleteItem={mockOnDeleteItem}
                />
            </AlertProvider>
        )
        fireEvent.click(screen.getByRole('button'))
        fireEvent.click(screen.getByText(/Copiar link/i))
        expect(handleCopyLink).toHaveBeenCalledWith(mockSharedChatItem.id, expect.any(Function))
    })
})
