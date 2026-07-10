import { fireEvent, render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AlertProvider } from 'src/context/AlertContext'

import { IChat } from 'src/infrastructure/utils/types'
import { LocaleProvider } from 'src/context/LocaleContext'
import React from 'react'
import HistoryAccordion from 'src/components/sidebar/history/components/history-content/components/history-accordion/HistoryAccordion'

const renderWithProviders = (ui: React.ReactElement) => {
    const queryClient = new QueryClient()
    return render(
        <QueryClientProvider client={queryClient}>
            <AlertProvider>
                <LocaleProvider>{ui}</LocaleProvider>
            </AlertProvider>
        </QueryClientProvider>
    )
}

describe('HistoryAccordion', () => {
    const mockProfile = {
        login: 'testuser',
        name: 'Test User',
        initialLetters: 'TU',
        perfilPreview: false,
        perfilDevOrPreview: true,
        perfilDev: true,
        nome: 'Test User'
    }

    const mockChats: IChat[] = [
        {
            id: '1',
            titulo: 'Test Chat 1',
            id_agente: 'gabi',
            data_ultima_iteracao: new Date('2023-01-01T10:00:00'),
            mensagens: [],
            isLoading: false
        },
        {
            id: '2',
            titulo: 'Test Chat 2',
            id_agente: 'voto',
            data_ultima_iteracao: new Date('2023-01-02T11:00:00'),
            mensagens: [],
            isLoading: false
        }
    ]

    const mockHandleClose = jest.fn()
    const mockOnToggleSelectionMode = jest.fn()
    const mockHandleShowModal = jest.fn()
    const mockHandleOpenConfirmClearAllDialog = jest.fn()
    const mockHandleShowDeleteFixedModal = jest.fn()

    const defaultProps = {
        profile: mockProfile,
        chats: mockChats,
        expanded: true,
        onChange: jest.fn(),
        summaryClassName: 'test-summary',
        summaryTitle: 'Test Title',
        summaryClassNameTitle: 'test-title',
        counter: 2,
        summaryAriaControls: 'panel1a-content',
        summaryId: 'panel1a-header',
        handleChatClick: jest.fn(),
        fixChatOnTop: jest.fn(),
        handleArchiveChat: jest.fn(),
        handleStartShareChat: jest.fn(),
        handleInputChange: jest.fn(),
        handlEditChat: jest.fn(),
        activeChat: null,
        handleClick: jest.fn(),
        anchorEl: null,
        handleClose: mockHandleClose,
        handleOpenConfirmClearAllDialog: mockHandleOpenConfirmClearAllDialog,
        handleShowDeleteFixedModal: mockHandleShowDeleteFixedModal,
        handleShowModal: mockHandleShowModal,
        isLoadingNextPage: false,
        isSelectionMode: false,
        selectedChats: [],
        onToggleSelectionMode: mockOnToggleSelectionMode,
        onToggleSelectChat: jest.fn(),
        onSelectAllChats: jest.fn(),
        onDeleteSelectedChats: jest.fn(),
        hasNextPage: false,
        onLoadMore: jest.fn(),
        handleNewChat: jest.fn(),
        handleDeleteChat: jest.fn()
    }

    it('should render accordion with correct title', () => {
        renderWithProviders(<HistoryAccordion {...defaultProps} />)
        expect(screen.getByText('Test Title')).toBeInTheDocument()
    })

    it('should format chat titles correctly', () => {
        renderWithProviders(<HistoryAccordion {...defaultProps} />)
        expect(screen.getByText('Gabi: Test Chat 1')).toBeInTheDocument()
        expect(screen.getByText('Voto: processo Test Chat 2')).toBeInTheDocument()
    })

    // it('should format dates correctly', () => {
    //     render(<HistoryAccordion {...defaultProps} />)
    //     expect(screen.getByText('01/01/2023 - 10h00')).toBeInTheDocument()
    //     expect(screen.getByText('02/01/2023 - 11h00')).toBeInTheDocument()
    // })

    it('should handle selection mode', () => {
        const props = {
            ...defaultProps,
            isSelectionMode: true,
            selectedChats: ['1']
        }
        renderWithProviders(<HistoryAccordion {...props} />)
        expect(screen.getByText('1 selecionado')).toBeInTheDocument()
    })

    it('should handle chat click in normal mode', () => {
        renderWithProviders(<HistoryAccordion {...defaultProps} />)
        fireEvent.click(screen.getByText('Gabi: Test Chat 1'))
        expect(defaultProps.handleChatClick).toHaveBeenCalledWith(mockChats[0])
    })

    it('should handle chat click in selection mode', () => {
        const props = {
            ...defaultProps,
            isSelectionMode: true
        }
        renderWithProviders(<HistoryAccordion {...props} />)
        fireEvent.click(screen.getByText('Gabi: Test Chat 1'))
        expect(props.onToggleSelectChat).toHaveBeenCalledWith('1')
    })

    it('should show loading indicator when loading next page', () => {
        renderWithProviders(
            <HistoryAccordion
                {...defaultProps}
                isLoadingNextPage={true}
            />
        )
        expect(screen.getByTestId('lottie-animation')).toBeInTheDocument()
    })

    it('should show delete selected button when chats are selected', () => {
        const props = {
            ...defaultProps,
            isSelectionMode: true,
            selectedChats: ['1', '2']
        }
        renderWithProviders(<HistoryAccordion {...props} />)
        expect(screen.getByTestId('delete-selected-icon-button')).toBeInTheDocument()
    })

    it('should handle menu open/close', () => {
        const props = {
            ...defaultProps,
            anchorEl: document.createElement('div')
        }
        renderWithProviders(<HistoryAccordion {...props} />)
        expect(screen.getByRole('menu')).toBeInTheDocument()
    })

    it('should display correct title in selection mode with multiple selections', () => {
        const props = {
            ...defaultProps,
            isSelectionMode: true,
            selectedChats: ['1', '2']
        }
        renderWithProviders(<HistoryAccordion {...props} />)
        expect(screen.getByText('2 selecionados')).toBeInTheDocument()
    })

    it('should handle cancel selection mode', () => {
        const props = {
            ...defaultProps,
            isSelectionMode: true
        }
        renderWithProviders(<HistoryAccordion {...props} />)
        const cancelButton = screen.getByTestId('cancel-selection-icon-button')
        fireEvent.click(cancelButton)
        expect(props.onToggleSelectionMode).toHaveBeenCalled()
        expect(props.handleClose).toHaveBeenCalled()
    })

    it('should format chat title correctly for acordao agent', () => {
        const acordaoChat = {
            ...mockChats[0],
            id_agente: 'acordao',
            titulo: '123456'
        }
        renderWithProviders(
            <HistoryAccordion
                {...defaultProps}
                chats={[acordaoChat]}
            />
        )
        expect(screen.getByText('Acórdão Rel.: processo 123456')).toBeInTheDocument()
    })

    it('should render fixed chats menu with dev profile', () => {
        const { getByTestId } = renderWithProviders(
            <HistoryAccordion
                {...defaultProps}
                isFixeds={true}
                anchorEl={document.createElement('div')}
            />
        )

        expect(getByTestId('select-multiple-button')).toBeInTheDocument()
        expect(getByTestId('clear-all-button')).toBeInTheDocument()
        expect(getByTestId('clear-pinned-button')).toBeInTheDocument()
    })

    it('should handle clear all chats action', () => {
        const { getByTestId } = renderWithProviders(
            <HistoryAccordion
                {...defaultProps}
                isFixeds={true}
                anchorEl={document.createElement('div')}
            />
        )

        fireEvent.click(getByTestId('clear-all-button'))
        expect(defaultProps.handleOpenConfirmClearAllDialog).toHaveBeenCalled()
    })

    it('should handle delete fixed chats action', () => {
        const { getByTestId } = renderWithProviders(
            <HistoryAccordion
                {...defaultProps}
                isFixeds={true}
                anchorEl={document.createElement('div')}
            />
        )

        fireEvent.click(getByTestId('clear-pinned-button'))
        expect(mockHandleShowDeleteFixedModal).toHaveBeenCalled()
    })

    it('should show loading indicator when loading next page', () => {
        const { container } = renderWithProviders(
            <HistoryAccordion
                {...defaultProps}
                isLoadingNextPage={true}
            />
        )

        expect(screen.getByTestId('lottie-animation')).toBeInTheDocument()
    })
})
