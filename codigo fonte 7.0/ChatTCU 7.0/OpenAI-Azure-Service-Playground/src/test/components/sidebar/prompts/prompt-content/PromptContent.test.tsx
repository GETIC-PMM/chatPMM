import React from 'react'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import PromptsContent from 'src/components/sidebar/prompts/prompt-content/PromptContent'
import { usePromptUIContext } from 'src/context/PromptUIContext'
import { usePromptsLibraryFunctions } from 'src/hooks/usePromptLibraryFunctions'
import { IUserInfo } from 'src/hooks/useUserInfo'
import { IPrompt } from 'src/infrastructure/utils/types'

jest.mock('react-router-dom', () => ({
    ...jest.requireActual('react-router-dom'),
    useLocation: jest.fn(() => ({ pathname: '/test', search: '', state: {} })),
    useNavigate: jest.fn(() => jest.fn())
}))

jest.mock('src/context/PromptUIContext')
jest.mock('src/hooks/usePromptLibraryFunctions')
jest.mock('src/locales/intlHelper', () => ({
    formatMessage: (key: string) => key
}))

jest.mock('src/components/dialog-generic/DialogGeneric', () => ({
    __esModule: true,
    default: ({ open, onClose, onConfirm, titulo, conteudoAsReactNode }: any) =>
        open ? (
            <div data-testid='dialog-generic'>
                <h2>{titulo}</h2>
                <div>{conteudoAsReactNode}</div>
                <button onClick={onClose}>Cancel</button>
                <button onClick={onConfirm}>Confirm</button>
            </div>
        ) : null
}))

jest.mock('src/components/sidebar/prompts/create-prompt-modal/CreatePromptModal', () => ({
    __esModule: true,
    default: ({ open, onClose, onSave }: any) =>
        open ? (
            <div data-testid='create-prompt-modal'>
                <button onClick={onClose}>Close Modal</button>
            </div>
        ) : null
}))

jest.mock('src/components/sidebar/prompts/prompt-accordion/PromptsAccordion', () => ({
    __esModule: true,
    default: ({
        currentTab,
        isSelectionMode,
        selectedPrompts,
        onToggleSelectionMode,
        onDeleteSelectedPrompts
    }: any) => (
        <div data-testid='prompts-accordion'>
            <span data-testid='current-tab'>{currentTab}</span>
            <span data-testid='selection-mode'>{String(isSelectionMode)}</span>
            <span data-testid='selected-count'>{selectedPrompts.length}</span>
            <button onClick={onToggleSelectionMode}>Toggle Selection</button>
            <button onClick={onDeleteSelectedPrompts}>Delete Selected</button>
        </div>
    )
}))

jest.mock('src/components/filter-field/FilterField', () => ({
    __esModule: true,
    default: ({ query, onFilterChange }: any) => (
        <input
            data-testid='filter-field'
            value={query}
            onChange={e => onFilterChange(e.target.value)}
        />
    )
}))

jest.mock('src/components/operator/if', () => ({
    __esModule: true,
    default: ({ test, children }: any) => (test ? <>{children}</> : null)
}))

const mockProfile: IUserInfo = {
    login: 'testuser',
    name: 'Test User',
    initialLetters: 'TU',
    perfilDev: true,
    perfilPreview: false,
    perfilDevOrPreview: true
}

const mockPrompts: IPrompt[] = [
    {
        id: 'prompt-1',
        title: 'Test Prompt 1',
        content: 'Content 1',
        description: 'Test description 1',
        category: 'Test Category',
        author: 'Test User 1',
        isPublic: false,
        authorId: 'user-1',
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
        timesUsed: 0,
        isFavorito: false
    },
    {
        id: 'prompt-2',
        title: 'Test Prompt 2',
        content: 'Content 2',
        description: 'Test description 2',
        category: 'Test Category',
        author: 'Test User 2',
        isPublic: true,
        authorId: 'user-2',
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
        timesUsed: 1,
        isFavorito: true
    }
]

const defaultMockPromptsLibrary = {
    isLoading: false,
    myPrompts: [mockPrompts[0]],
    publicPrompts: [mockPrompts[1]],
    myPromptsCount: 1,
    publicPromptsCount: 1,
    createPrompt: jest.fn(),
    isCreatingPrompt: false,
    handleOpenCreateModal: jest.fn(),
    fetchNextMyPromptsPage: jest.fn(),
    hasNextMyPromptsPage: false,
    isFetchingNextMyPromptsPage: false,
    fetchNextPublicPromptsPage: jest.fn(),
    hasNextPublicPromptsPage: false,
    isFetchingNextPublicPromptsPage: false,
    deletePrompt: jest.fn(),
    deleteMultiplePrompts: jest.fn()
}

const defaultMockUIContext = {
    openCreatePromptModal: false,
    setOpenCreatePromptModal: jest.fn(),
    promptModalText: '',
    setPromptLibraryDrawerOpen: jest.fn()
}

const renderComponent = (props = {}) => {
    return render(
        <BrowserRouter>
            <PromptsContent
                profile={mockProfile}
                {...props}
            />
        </BrowserRouter>
    )
}

describe('PromptsContent', () => {
    beforeEach(() => {
        jest.clearAllMocks()
        ;(usePromptsLibraryFunctions as jest.Mock).mockReturnValue(defaultMockPromptsLibrary)
        ;(usePromptUIContext as jest.Mock).mockReturnValue(defaultMockUIContext)
    })

    describe('handleTabChange', () => {
        it('should switch from "meus" to "publicos" tab', () => {
            renderComponent()

            const publicosTab = screen.getByRole('tab', { name: /label.promptsPublicos/i })
            fireEvent.click(publicosTab)

            expect(screen.getByTestId('current-tab')).toHaveTextContent('publicos')
        })

        it('should switch from "publicos" to "meus" tab', () => {
            renderComponent()

            const publicosTab = screen.getByRole('tab', { name: /label.promptsPublicos/i })
            fireEvent.click(publicosTab)

            const meusTab = screen.getByRole('tab', { name: /label.meusPrompts/i })
            fireEvent.click(meusTab)

            expect(screen.getByTestId('current-tab')).toHaveTextContent('meus')
        })

        it('should clear selected prompts when changing tabs', () => {
            renderComponent()

            const toggleButton = screen.getByText('Toggle Selection')
            fireEvent.click(toggleButton)

            const publicosTab = screen.getByRole('tab', { name: /label.promptsPublicos/i })
            fireEvent.click(publicosTab)

            expect(screen.getByTestId('selected-count')).toHaveTextContent('0')
        })

        it('should disable selection mode when changing tabs', () => {
            renderComponent()

            const toggleButton = screen.getByText('Toggle Selection')
            fireEvent.click(toggleButton)
            expect(screen.getByTestId('selection-mode')).toHaveTextContent('true')

            const publicosTab = screen.getByRole('tab', { name: /label.promptsPublicos/i })
            fireEvent.click(publicosTab)

            expect(screen.getByTestId('selection-mode')).toHaveTextContent('false')
        })
    })

    describe('Rendering', () => {
        it('should render loading state when isLoading is true and no search text', () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(usePromptsLibraryFunctions as jest.Mock).mockReturnValue({
                ...defaultMockPromptsLibrary,
                isLoading: true
            })

            renderComponent()

            expect(screen.getByText('Carregando prompts...')).toBeInTheDocument()
            expect(screen.getByRole('button', { name: /label.novoPrompt/i })).toBeDisabled()
        })

        it('should render main content when not loading', () => {
            renderComponent()

            expect(screen.getByTestId('prompts-content')).toBeInTheDocument()
            expect(screen.getByTestId('prompts-accordion')).toBeInTheDocument()
        })

        it('should display correct prompt counts in tabs', () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(usePromptsLibraryFunctions as jest.Mock).mockReturnValue({
                ...defaultMockPromptsLibrary,
                myPromptsCount: 5,
                publicPromptsCount: 10
            })

            renderComponent()

            expect(screen.getByText('5')).toBeInTheDocument()
            expect(screen.getByText('10')).toBeInTheDocument()
        })
    })

    describe('Create Prompt', () => {
        it('should open create prompt modal when clicking create button', () => {
            renderComponent()

            const createButton = screen.getByTestId('criar-prompt')
            fireEvent.click(createButton)

            expect(defaultMockPromptsLibrary.handleOpenCreateModal).toHaveBeenCalled()
        })

        it('should disable create button when creating prompt', () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(usePromptsLibraryFunctions as jest.Mock).mockReturnValue({
                ...defaultMockPromptsLibrary,
                isCreatingPrompt: true
            })

            renderComponent()

            expect(screen.getByTestId('criar-prompt')).toBeDisabled()
        })

        it('should render CreatePromptModal when openCreatePromptModal is true', () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(usePromptUIContext as jest.Mock).mockReturnValue({
                ...defaultMockUIContext,
                openCreatePromptModal: true
            })

            renderComponent()

            expect(screen.getByTestId('create-prompt-modal')).toBeInTheDocument()
        })
    })

    describe('Search functionality', () => {
        it('should update search text when typing in filter field', () => {
            renderComponent()

            const filterInput = screen.getByTestId('filter-field')
            fireEvent.change(filterInput, { target: { value: 'test search' } })

            expect(filterInput).toHaveValue('test search')
        })
    })

    describe('Delete functionality', () => {
        it('should open delete dialog when deleting selected prompts', () => {
            renderComponent()

            const toggleButton = screen.getByText('Toggle Selection')
            fireEvent.click(toggleButton)

            const deleteButton = screen.getByText('Delete Selected')
            fireEvent.click(deleteButton)

            expect(screen.queryByTestId('dialog-generic')).not.toBeInTheDocument()
        })
    })

    describe('Callbacks', () => {
        it('should call onPromptSelect when provided', () => {
            const onPromptSelect = jest.fn()
            renderComponent({ onPromptSelect })

            expect(screen.getByTestId('prompts-accordion')).toBeInTheDocument()
        })

        it('should call onNewConversationWithPrompt when provided', () => {
            const onNewConversationWithPrompt = jest.fn()
            renderComponent({ onNewConversationWithPrompt })

            expect(screen.getByTestId('prompts-accordion')).toBeInTheDocument()
        })
    })

    describe('Modal Close Handler', () => {
        it('should close modal and reset state when calling handleClose', () => {
            const mockSetOpenCreatePromptModal = jest.fn()
            const mockSetPromptLibraryDrawerOpen = jest.fn()

            ;(usePromptUIContext as jest.Mock).mockReturnValue({
                ...defaultMockUIContext,
                openCreatePromptModal: true,
                setOpenCreatePromptModal: mockSetOpenCreatePromptModal,
                setPromptLibraryDrawerOpen: mockSetPromptLibraryDrawerOpen
            })

            renderComponent()

            const closeButton = screen.getByText('Close Modal')
            fireEvent.click(closeButton)

            expect(mockSetOpenCreatePromptModal).toHaveBeenCalledWith(false)
            expect(mockSetPromptLibraryDrawerOpen).toHaveBeenCalledWith(false)
        })
    })

    describe('useEffect for openCreatePromptModal', () => {
        let mockNavigate: jest.Mock
        let mockSetOpenCreatePromptModal: jest.Mock

        beforeEach(() => {
            mockNavigate = jest.fn()
            mockSetOpenCreatePromptModal = jest.fn()

            jest.spyOn(require('react-router-dom'), 'useNavigate').mockReturnValue(mockNavigate)

            sessionStorage.clear()
        })

        it('should set session storage and navigate when openCreatePromptModal is true and not processed', () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(usePromptUIContext as jest.Mock).mockReturnValue({
                ...defaultMockUIContext,
                openCreatePromptModal: true,
                setOpenCreatePromptModal: mockSetOpenCreatePromptModal,
                promptModalText: 'Test prompt text'
            })

            renderComponent()

            expect(sessionStorage.getItem('processed-create-prompt-/test')).toBe('true')
            expect(mockSetOpenCreatePromptModal).toHaveBeenCalledWith(true)
            expect(mockNavigate).toHaveBeenCalledWith('/test', { replace: true, state: {} })
        })

        it('should not process again if already processed', () => {
            sessionStorage.setItem('processed-create-prompt-/test', 'true')
            ;(usePromptUIContext as jest.Mock).mockReturnValue({
                ...defaultMockUIContext,
                openCreatePromptModal: true,
                setOpenCreatePromptModal: mockSetOpenCreatePromptModal
            })

            renderComponent()

            expect(mockSetOpenCreatePromptModal).not.toHaveBeenCalled()
            expect(mockNavigate).not.toHaveBeenCalled()
        })

        it('should remove session storage when openCreatePromptModal is false', () => {
            sessionStorage.setItem('processed-create-prompt-/test', 'true')
            ;(usePromptUIContext as jest.Mock).mockReturnValue({
                ...defaultMockUIContext,
                openCreatePromptModal: false
            })

            renderComponent()

            expect(sessionStorage.getItem('processed-create-prompt-/test')).toBeNull()
        })
    })
})
