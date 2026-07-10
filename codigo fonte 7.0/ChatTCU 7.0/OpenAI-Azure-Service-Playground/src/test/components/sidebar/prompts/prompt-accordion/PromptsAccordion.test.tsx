import React from 'react'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom'
import PromptsAccordion from 'src/components/sidebar/prompts/prompt-accordion/PromptsAccordion'
import { usePromptContext } from 'src/context/PromptContext'
import { usePromptsLibraryFunctions } from 'src/hooks/usePromptLibraryFunctions'
import { formatMessage } from 'src/locales/intlHelper'
import { IPrompt } from 'src/infrastructure/utils/types'

jest.mock('src/context/PromptContext')
jest.mock('src/hooks/usePromptLibraryFunctions')
jest.mock('src/locales/intlHelper')
jest.mock('src/components/operator/if', () => ({
    __esModule: true,
    default: ({ test, children }: { test: boolean; children: React.ReactNode }) => (test ? <>{children}</> : null)
}))
jest.mock('src/components/sidebar/prompts/prompt-actions-menu/PromptActionsMenu', () => ({
    __esModule: true,
    default: () => <div data-testid='prompt-actions-menu' />
}))

const mockPrompts: IPrompt[] = [
    {
        id: '1',
        title: 'Test Prompt 1',
        description: 'Description 1',
        content: 'Content 1',
        isFavorito: false,
        category: 'Test Category',
        author: 'Test User 1',
        isPublic: false,
        authorId: 'user-1',
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
        timesUsed: 0
    },
    {
        id: '2',
        title: 'Test Prompt 2',
        description: 'Description 2',
        content: 'Content 2',
        category: 'Test Category',
        author: 'Test User 1',
        isPublic: false,
        authorId: 'user-1',
        isFavorito: true,
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
        timesUsed: 1
    }
]

const defaultProps = {
    prompts: mockPrompts,
    title: 'My Prompts',
    isLoading: false,
    currentTab: 'meus' as const,
    onLoadMore: jest.fn(),
    isSelectionMode: false,
    selectedPrompts: [],
    onToggleSelectionMode: jest.fn(),
    onToggleSelectPrompt: jest.fn(),
    onSelectAllPrompts: jest.fn(),
    onDeleteSelectedPrompts: jest.fn(),
    onPromptSelect: jest.fn(),
    hasNextPage: false,
    isFetchingNextPage: false
}

describe('PromptsAccordion', () => {
    const mockSetPromptContent = jest.fn()
    const mockToggleFavorite = jest.fn()

    beforeEach(() => {
        jest.clearAllMocks()
        ;(usePromptContext as jest.Mock).mockReturnValue({
            setPromptContent: mockSetPromptContent
        })
        ;(usePromptsLibraryFunctions as jest.Mock).mockReturnValue({
            toggleFavorite: mockToggleFavorite,
            isFavoriting: false
        })
        ;(formatMessage as jest.Mock).mockImplementation((key: string) => key)
    })

    describe('Rendering', () => {
        it('should render component with title', () => {
            render(<PromptsAccordion {...defaultProps} />)
            expect(screen.getByText('My Prompts')).toBeInTheDocument()
        })

        it('should render prompts list', () => {
            render(<PromptsAccordion {...defaultProps} />)
            expect(screen.getByText('Test Prompt 1')).toBeInTheDocument()
            expect(screen.getByText('Test Prompt 2')).toBeInTheDocument()
        })

        it('should show loading spinner when isLoading is true and no prompts', () => {
            render(
                <PromptsAccordion
                    {...defaultProps}
                    prompts={[]}
                    isLoading={true}
                />
            )
            expect(screen.getByTestId('lottie-animation')).toBeInTheDocument()
        })

        it('should show no prompts message when prompts array is empty', () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(formatMessage as jest.Mock).mockReturnValue('Sem prompts')
            render(
                <PromptsAccordion
                    {...defaultProps}
                    prompts={[]}
                />
            )
            expect(screen.getByText('Sem prompts')).toBeInTheDocument()
        })

        it('should show favorite star for favorited prompts', () => {
            render(<PromptsAccordion {...defaultProps} />)
            const stars = screen.getAllByRole('button').filter(btn => btn.querySelector('.icon-star-filled'))
            expect(stars).toHaveLength(1)
        })
    })

    describe('Selection Mode', () => {
        it('should display selection mode title when in selection mode', () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(formatMessage as jest.Mock).mockReturnValue('Selecionar prompts')
            render(
                <PromptsAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                />
            )
            expect(screen.getByText('Selecionar prompts')).toBeInTheDocument()
        })

        it('should display selected count when prompts are selected', () => {
            render(
                <PromptsAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                    selectedPrompts={['1']}
                />
            )
            expect(screen.getByText('1 selecionado')).toBeInTheDocument()
        })

        it('should display plural count when multiple prompts selected', () => {
            render(
                <PromptsAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                    selectedPrompts={['1', '2']}
                />
            )
            expect(screen.getByText('2 selecionados')).toBeInTheDocument()
        })

        it('should show checkboxes in selection mode', () => {
            render(
                <PromptsAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                />
            )
            const checkboxes = screen.getAllByRole('checkbox')
            expect(checkboxes.length).toBeGreaterThan(0)
        })

        it('should call onToggleSelectPrompt when clicking checkbox', () => {
            render(
                <PromptsAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                />
            )
            const checkboxes = screen.getAllByRole('checkbox')
            fireEvent.click(checkboxes[1])
            expect(defaultProps.onToggleSelectPrompt).toHaveBeenCalled()
        })

        it('should call onSelectAllPrompts when clicking select all checkbox', () => {
            render(
                <PromptsAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                />
            )
            const selectAllCheckbox = screen.getAllByRole('checkbox')[0]
            fireEvent.click(selectAllCheckbox)
            expect(defaultProps.onSelectAllPrompts).toHaveBeenCalled()
        })

        it('should call onDeleteSelectedPrompts when clicking delete button', () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(formatMessage as jest.Mock).mockReturnValue('Excluir selecionados')
            render(
                <PromptsAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                    selectedPrompts={['1']}
                />
            )
            const deleteButtons = screen.getAllByRole('button').filter(btn => btn.querySelector('.icon-trash'))
            fireEvent.click(deleteButtons[0])
            expect(defaultProps.onDeleteSelectedPrompts).toHaveBeenCalled()
        })

        it('should exit selection mode when clicking cancel button', () => {
            render(
                <PromptsAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                />
            )
            const cancelButtons = screen.getAllByRole('button').filter(btn => btn.querySelector('.icon-x'))
            fireEvent.click(cancelButtons[0])
            expect(defaultProps.onToggleSelectionMode).toHaveBeenCalled()
        })
    })

    describe('Prompt Interaction', () => {
        it('should call onPromptSelect when clicking a prompt in normal mode', () => {
            render(<PromptsAccordion {...defaultProps} />)
            const promptItem = screen.getByText('Test Prompt 1').closest('.prompts-accordion__item-content')
            fireEvent.click(promptItem!)
            expect(defaultProps.onPromptSelect).toHaveBeenCalledWith(mockPrompts[0])
        })

        it('should call onToggleSelectPrompt when clicking a prompt in selection mode', () => {
            render(
                <PromptsAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                />
            )
            const promptItem = screen.getByText('Test Prompt 1').closest('.prompts-accordion__item-content')
            fireEvent.click(promptItem!)
            expect(defaultProps.onToggleSelectPrompt).toHaveBeenCalledWith('1')
        })

        it('should call setPromptContent when clicking prompt text button', () => {
            render(<PromptsAccordion {...defaultProps} />)
            const promptButton = screen.getByLabelText('Selecionar prompt: Test Prompt 1')
            fireEvent.click(promptButton)
            expect(mockSetPromptContent).toHaveBeenCalledWith('Content 1')
        })

        it('should call toggleFavorite when clicking unfavorite button', () => {
            render(<PromptsAccordion {...defaultProps} />)
            const favoriteButtons = screen.getAllByRole('button').filter(btn => btn.querySelector('.icon-star-filled'))
            fireEvent.click(favoriteButtons[0])
            expect(mockToggleFavorite).toHaveBeenCalledWith('2', true)
        })

        it('should disable favorite button when isFavoriting is true', () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(usePromptsLibraryFunctions as jest.Mock).mockReturnValue({
                toggleFavorite: mockToggleFavorite,
                isFavoriting: true
            })
            render(<PromptsAccordion {...defaultProps} />)
            const favoriteButtons = screen.getAllByRole('button').filter(btn => btn.querySelector('.icon-star-filled'))
            expect(favoriteButtons[0]).toBeDisabled()
        })
    })

    describe('Menu Interactions', () => {
        it('should open menu when clicking more button', () => {
            render(<PromptsAccordion {...defaultProps} />)
            const moreButtons = screen.getAllByRole('button').filter(btn => btn.querySelector('.icon-more-vertical'))
            fireEvent.click(moreButtons[0])
            waitFor(() => {
                expect(screen.getByRole('menu')).toBeInTheDocument()
            })
        })

        it('should not show menu button in selection mode', () => {
            render(
                <PromptsAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                />
            )
            const promptItems = screen
                .getAllByText(/Test Prompt/)
                .map(el => el.closest('.prompts-accordion__item-content'))
            promptItems.forEach(item => {
                const menuButton = item?.querySelector('.prompts-accordion__item-menu')
                expect(menuButton).not.toBeInTheDocument()
            })
        })
    })

    describe('Tab Specific Behavior', () => {
        it('should show selection options for "meus" tab', () => {
            render(
                <PromptsAccordion
                    {...defaultProps}
                    currentTab='meus'
                />
            )
            const moreButtons = screen.getAllByRole('button').filter(btn => btn.querySelector('.icon-more-vertical'))
            expect(moreButtons.length).toBeGreaterThan(0)
        })

        it('should not show selection options for "publicos" tab', () => {
            render(
                <PromptsAccordion
                    {...defaultProps}
                    currentTab='publicos'
                />
            )
            const summaryButtons = screen
                .getAllByRole('button')
                .filter(
                    btn =>
                        btn.querySelector('.icon-more-vertical') && btn.closest('.prompts-accordion__accordion-summary')
                )
            expect(summaryButtons).toHaveLength(0)
        })

        it('should not show delete button for "publicos" tab', () => {
            render(
                <PromptsAccordion
                    {...defaultProps}
                    currentTab='publicos'
                    isSelectionMode={true}
                />
            )
            const deleteButtons = screen.queryAllByRole('button').filter(btn => btn.querySelector('.icon-trash'))
            expect(deleteButtons).toHaveLength(0)
        })
    })

    describe('Empty States', () => {
        it('should not show prompts when array is empty and loading is false', () => {
            render(
                <PromptsAccordion
                    {...defaultProps}
                    prompts={[]}
                />
            )
            expect(screen.queryByText('Test Prompt 1')).not.toBeInTheDocument()
        })
    })

    describe('Accessibility', () => {
        it('should have proper aria-label for prompt buttons', () => {
            render(<PromptsAccordion {...defaultProps} />)
            expect(screen.getByLabelText('Selecionar prompt: Test Prompt 1')).toBeInTheDocument()
            expect(screen.getByLabelText('Selecionar prompt: Test Prompt 2')).toBeInTheDocument()
        })

        it('should have proper aria-controls and id for accordion', () => {
            const { container } = render(<PromptsAccordion {...defaultProps} />)
            const summary = container.querySelector('#panel-header')
            expect(summary).toHaveAttribute('aria-controls', 'panel-content')
        })
    })

    describe('Event Propagation', () => {
        it('should stop propagation when clicking unfavorite button', () => {
            const mockStopPropagation = jest.fn()
            render(<PromptsAccordion {...defaultProps} />)
            const favoriteButtons = screen.getAllByRole('button').filter(btn => btn.querySelector('.icon-star-filled'))
            const event = new MouseEvent('click', { bubbles: true })
            event.stopPropagation = mockStopPropagation
            fireEvent(favoriteButtons[0], event)
            expect(mockStopPropagation).toHaveBeenCalled()
        })

        it('should stop propagation when clicking checkbox', () => {
            render(
                <PromptsAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                />
            )
            const checkboxes = screen.getAllByRole('checkbox')
            const mockStopPropagation = jest.fn()
            const event = new MouseEvent('click', { bubbles: true })
            event.stopPropagation = mockStopPropagation
            fireEvent(checkboxes[1], event)
            expect(mockStopPropagation).toHaveBeenCalled()
        })
    })
})
