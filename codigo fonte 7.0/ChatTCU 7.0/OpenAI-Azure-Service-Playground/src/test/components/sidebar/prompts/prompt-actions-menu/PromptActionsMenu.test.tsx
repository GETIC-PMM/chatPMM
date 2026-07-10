import React from 'react'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom'
import PromptActionsMenu from 'src/components/sidebar/prompts/prompt-actions-menu/PromptActionsMenu'
import { usePromptsLibraryFunctions } from 'src/hooks/usePromptLibraryFunctions'
import { IPrompt } from 'src/infrastructure/utils/types'
import { IUserInfo } from 'src/hooks/useUserInfo'

jest.mock('src/hooks/usePromptLibraryFunctions')
jest.mock('src/locales/intlHelper', () => ({
    formatMessage: (key: string) => key
}))
jest.mock('src/components/dialog-generic/DialogGeneric', () => ({
    __esModule: true,
    default: ({ open, onConfirm, onCancel, titulo, confirmText, cancelText }: any) =>
        open ? (
            <div data-testid='dialog-generic'>
                <div>{titulo}</div>
                <button
                    onClick={onConfirm}
                    data-testid='dialog-confirm'>
                    {confirmText}
                </button>
                <button
                    onClick={onCancel}
                    data-testid='dialog-cancel'>
                    {cancelText}
                </button>
            </div>
        ) : null
}))
jest.mock('src/components/sidebar/prompts/edit-prompt-modal/EditPromptModal', () => ({
    __esModule: true,
    default: ({ open, onClose }: any) =>
        open ? (
            <div
                data-testid='edit-prompt-modal'
                role='button'
                tabIndex={0}
                onClick={onClose}
                onKeyDown={(e: any) => e.key === 'Enter' && onClose()}>
                Edit Modal
            </div>
        ) : null
}))
jest.mock('src/components/sidebar/prompts/visualizar-prompt-modal/VisualizarPromptModal', () => ({
    __esModule: true,
    default: ({ open, onClose }: any) =>
        open ? (
            <div
                data-testid='visualizar-prompt-modal'
                role='button'
                tabIndex={0}
                onClick={onClose}
                onKeyDown={(e: any) => e.key === 'Enter' && onClose()}>
                Visualizar Modal
            </div>
        ) : null
}))
jest.mock('src/components/message-toast/MessageToast', () => ({
    __esModule: true,
    default: ({ show, msg, onClose }: any) =>
        show ? (
            <div
                data-testid='message-toast'
                role='button'
                tabIndex={0}
                onClick={onClose}
                onKeyDown={(e: any) => e.key === 'Enter' && onClose()}>
                {msg}
            </div>
        ) : null
}))
jest.mock('src/components/operator/if', () => ({
    __esModule: true,
    default: ({ test, children }: any) => (test ? children : null)
}))

const mockUsePromptsLibraryFunctions = usePromptsLibraryFunctions as jest.MockedFunction<
    typeof usePromptsLibraryFunctions
>

describe('PromptActionsMenu', () => {
    const mockProfile: IUserInfo = {
        login: 'testuser',
        name: 'Test User',
        initialLetters: 'TU',
        perfilDev: true,
        perfilPreview: false,
        perfilDevOrPreview: true
    }

    const mockPrompt: IPrompt = {
        id: '123',
        title: 'Test Prompt',
        description: 'Test Description',
        content: 'Test Content',
        authorId: 'testuser',
        isFavorito: false,
        createdAt: '2024-01-01',
        updatedAt: '2024-01-01',
        category: 'Test Category',
        author: 'Test User',
        isPublic: false,
        timesUsed: 0
    }

    const mockProps = {
        prompt: mockPrompt,
        anchorEl: document.createElement('div'),
        setAnchorEl: jest.fn(),
        open: true,
        onClose: jest.fn(),
        handleEditPrompt: jest.fn(),
        handleFavoritarPrompt: jest.fn(),
        handleVisualizarrPrompt: jest.fn(),
        profile: mockProfile,
        onNewConversationWithPrompt: jest.fn(),
        onCloseDrawer: jest.fn()
    }

    const mockHookReturn = {
        openModalEditPrompt: false,
        setOpenModalEditPrompt: jest.fn(),
        openModalVisualizarPrompt: false,
        setOpenModalVisualizarPrompt: jest.fn(),
        handleOpenEditModal: jest.fn(),
        handleOpenVisualizartModal: jest.fn(),
        editPrompt: jest.fn(),
        deletePrompt: jest.fn(),
        toggleFavorite: jest.fn(),
        isFavoriting: false
    }

    beforeEach(() => {
        jest.clearAllMocks()
        mockUsePromptsLibraryFunctions.mockReturnValue(mockHookReturn as any)
    })

    describe('Rendering', () => {
        it('should render the menu when open is true', () => {
            render(<PromptActionsMenu {...mockProps} />)
            expect(screen.getByRole('menu')).toBeInTheDocument()
        })

        it('should return null when prompt is null', () => {
            const { container } = render(
                <PromptActionsMenu
                    {...mockProps}
                    prompt={null}
                />
            )
            expect(container.firstChild).toBeNull()
        })

        it('should return null when profile is undefined', () => {
            const { container } = render(
                <PromptActionsMenu
                    {...mockProps}
                    profile={undefined}
                />
            )
            expect(container.firstChild).toBeNull()
        })

        it('should render favorite button with correct icon when not favorited', () => {
            render(<PromptActionsMenu {...mockProps} />)
            const favoriteButton = screen.getByTestId(`favorite-button-${mockPrompt.id}`)
            expect(favoriteButton).toBeInTheDocument()
            expect(favoriteButton.querySelector('.icon-star')).toBeInTheDocument()
        })

        it('should render favorite button with filled icon when favorited', () => {
            const favoritedPrompt = { ...mockPrompt, isFavorito: true }
            render(
                <PromptActionsMenu
                    {...mockProps}
                    prompt={favoritedPrompt}
                />
            )
            const favoriteButton = screen.getByTestId(`favorite-button-${favoritedPrompt.id}`)
            expect(favoriteButton.querySelector('.icon-star-filled')).toBeInTheDocument()
        })

        it('should render visualizar button', () => {
            render(<PromptActionsMenu {...mockProps} />)
            expect(screen.getByTestId(`move-button-${mockPrompt}`)).toBeInTheDocument()
        })
    })

    describe('Author-specific features', () => {
        it('should render edit and delete buttons when user is author', () => {
            render(<PromptActionsMenu {...mockProps} />)
            expect(screen.getByTestId(`edit-button--${mockPrompt}`)).toBeInTheDocument()
            expect(screen.getByTestId(`file-delete-button-${mockPrompt.id}`)).toBeInTheDocument()
        })

        it('should not render edit and delete buttons when user is not author', () => {
            const differentProfile = { ...mockProfile, login: 'otheruser@example.com' }
            render(
                <PromptActionsMenu
                    {...mockProps}
                    profile={differentProfile}
                />
            )
            expect(screen.queryByTestId(`edit-button--${mockPrompt}`)).not.toBeInTheDocument()
            expect(screen.queryByTestId(`file-delete-button-${mockPrompt.id}`)).not.toBeInTheDocument()
        })

        it('should handle case-insensitive author comparison', () => {
            const upperCasePrompt = { ...mockPrompt, authorId: 'TESTUSER' }
            render(
                <PromptActionsMenu
                    {...mockProps}
                    prompt={upperCasePrompt}
                />
            )
            expect(screen.getByTestId(`edit-button--${upperCasePrompt}`)).toBeInTheDocument()
        })
    })

    describe('User interactions', () => {
        it('should call toggleFavorite when favorite button is clicked', () => {
            render(<PromptActionsMenu {...mockProps} />)
            const favoriteButton = screen.getByTestId(`favorite-button-${mockPrompt.id}`)
            fireEvent.click(favoriteButton)
            expect(mockHookReturn.toggleFavorite).toHaveBeenCalledWith(mockPrompt.id, mockPrompt.isFavorito)
            expect(mockProps.setAnchorEl).toHaveBeenCalledWith(null)
        })

        it('should disable favorite button when favoriting is in progress', () => {
            mockUsePromptsLibraryFunctions.mockReturnValue({ ...(mockHookReturn as any), isFavoriting: true })
            render(<PromptActionsMenu {...mockProps} />)
            const favoriteButton = screen.getByTestId(`favorite-button-${mockPrompt.id}`)
            expect(favoriteButton).toHaveAttribute('aria-disabled', 'true')
        })

        it('should open visualizar modal when visualizar button is clicked', () => {
            render(<PromptActionsMenu {...mockProps} />)
            const visualizarButton = screen.getByTestId(`move-button-${mockPrompt}`)
            fireEvent.click(visualizarButton)
            expect(mockHookReturn.handleOpenVisualizartModal).toHaveBeenCalled()
            expect(mockProps.setAnchorEl).toHaveBeenCalledWith(null)
        })

        it('should open edit modal when edit button is clicked', () => {
            render(<PromptActionsMenu {...mockProps} />)
            const editButton = screen.getByTestId(`edit-button--${mockPrompt}`)
            fireEvent.click(editButton)
            expect(mockHookReturn.handleOpenEditModal).toHaveBeenCalled()
            expect(mockProps.setAnchorEl).toHaveBeenCalledWith(null)
        })

        it('should open delete dialog when delete button is clicked', () => {
            render(<PromptActionsMenu {...mockProps} />)
            const deleteButton = screen.getByTestId(`file-delete-button-${mockPrompt.id}`)
            fireEvent.click(deleteButton)

            waitFor(() => {
                expect(screen.getByTestId('dialog-generic')).toBeInTheDocument()
                expect(mockProps.setAnchorEl).toHaveBeenCalledWith(null)
            })
        })
    })

    describe('Delete functionality', () => {
        it('should delete prompt and close modal when confirmed', () => {
            render(<PromptActionsMenu {...mockProps} />)
            const deleteButton = screen.getByTestId(`file-delete-button-${mockPrompt.id}`)
            fireEvent.click(deleteButton)

            waitFor(() => {
                const confirmButton = screen.getByTestId('dialog-confirm')
                fireEvent.click(confirmButton)

                expect(mockHookReturn.deletePrompt).toHaveBeenCalledWith(mockPrompt.id)
            })
        })

        it('should close delete dialog when cancel is clicked', () => {
            render(<PromptActionsMenu {...mockProps} />)
            const deleteButton = screen.getByTestId(`file-delete-button-${mockPrompt.id}`)
            fireEvent.click(deleteButton)

            waitFor(() => {
                const cancelButton = screen.getByTestId('dialog-cancel')
                fireEvent.click(cancelButton)

                expect(mockHookReturn.deletePrompt).not.toHaveBeenCalled()
            })
        })
    })

    describe('Modals', () => {
        it('should render EditPromptModal when open', () => {
            mockUsePromptsLibraryFunctions.mockReturnValue({
                ...(mockHookReturn as any),
                openModalEditPrompt: true
            })
            render(<PromptActionsMenu {...mockProps} />)
            expect(screen.getByTestId('edit-prompt-modal')).toBeInTheDocument()
        })

        it('should render VisualizarPromptModal when open', () => {
            mockUsePromptsLibraryFunctions.mockReturnValue({
                ...(mockHookReturn as any),
                openModalVisualizarPrompt: true
            })
            render(<PromptActionsMenu {...mockProps} />)
            expect(screen.getByTestId('visualizar-prompt-modal')).toBeInTheDocument()
        })
    })
})
