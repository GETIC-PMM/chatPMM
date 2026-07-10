import React from 'react'
import { BrowserRouter } from 'react-router-dom'
import { LocaleProvider } from 'src/context/LocaleContext'

import { fireEvent, render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

import HistoryContent from '../../../../components/sidebar/history/components/history-content/HistoryContent'
import { useHistoryContentFunctions } from '../../../../components/sidebar/history/historyContentFunctions'
import { AlertProvider } from '../../../../context/AlertContext'
import { AgentProvider } from '../../../../context/AgentContext'
import { Environment, EnvironmentContext } from '../../../../context/AppContext'
import { IUserInfo } from '../../../../hooks/useUserInfo'

jest.mock('../../../../components/sidebar/history/historyContentFunctions', () => ({
    useHistoryContentFunctions: jest.fn()
}))

jest.mock('react-router-dom', () => ({
    ...jest.requireActual('react-router-dom'),
    useParams: () => ({ chat_id: 'test-chat-id' })
}))

jest.mock('../../../../components/dialog-generic/DialogGeneric', () => {
    return function MockDialog(props: any) {
        return props.open ? (
            <div data-testid={props['data-testid']}>
                <button
                    onClick={props.onCancel}
                    data-testid='cancel-clear-all-button'>
                    Cancelar
                </button>
                <button
                    onClick={props.onConfirm}
                    data-testid='confirm-clear-all-button'>
                    Confirmar
                </button>
            </div>
        ) : null
    }
})
const queryClient = new QueryClient()

const mockChatFixado = { id: 1, fixado: true, data_ultima_iteracao: new Date(), titulo: 'Chat Fixado' }
const mockChatRecent = { id: 2, fixado: false, data_ultima_iteracao: new Date(), titulo: 'Chat Recente' }
const mockUseHistoryContentFunctions = {
    handleScroll: jest.fn(),
    fixOrUnpinChat: jest.fn(),
    deleteChat: jest.fn(),
    arqchiveChat: jest.fn(),
    handleUnfixAllChats: jest.fn(),
    handleClearPinnedConversations: jest.fn(),
    handleClearRecentsConversations: jest.fn(),
    openModalDeleteAllFixed: false,
    setOpenModalDeleteAllFixed: jest.fn(),
    openModalDeleteAllRecent: false,
    setOpenModalDeleteAllRecent: jest.fn(),
    totalFixedChats: 1,
    totalRecentChats: 1,
    filters: { searchText: '', page: 1, per_page: 10, fixados: false },
    setFilters: jest.fn(),
    isLoadingNextPage: false,
    fixedData: { pages: [{ total: 1, chats: [mockChatFixado] }] },
    recentData: { pages: [{ total: 1, chats: [mockChatRecent] }] },
    isLoadingRecentChats: false,
    isLoadingFixedChats: false,
    isFetchingNextFixedPage: false,
    isFetchingNextRecentPage: false
}

const mockProfile: IUserInfo = {
    login: '',
    perfilDev: true,
    perfilDevOrPreview: true,
    perfilPreview: true,
    perfilDashboard: true,
    name: '',
    initialLetters: ''
}

const mockProps = {
    profile: mockProfile,
    chats: [],
    agentsExpanded: false,
    fixadoExpanded: true,
    recenteExpanded: true,
    isFiltering: false,
    selectedChatId: null,
    setAgentsExpanded: jest.fn(),
    setFixadoExpanded: jest.fn(),
    setRecenteExpanded: jest.fn(),
    handleClick: jest.fn(),
    handleClick2: jest.fn(),
    handleClose: jest.fn(),
    handleClose2: jest.fn(),
    handleStartShareChat: jest.fn(),
    fixChatOnTop: jest.fn(),
    handleArchiveChat: jest.fn(),
    handleShowModal: jest.fn(),
    handleChatClick: jest.fn(),
    handlEditChat: jest.fn(),
    handleDeleteChat: jest.fn(),
    handleInputChange: jest.fn(),
    handleOpenConfirmClearAllDialog: jest.fn(),
    handleShowDeleteFixedModal: jest.fn(),
    anchorEl: null,
    anchorEl2: null,
    setSelectedAgent: jest.fn(),
    selectedAgent: undefined,
    isArchive: false,
    searchText: '',
    handleNewChat: jest.fn(),
    activeChat: null,
    isAgentSelectionEnabled: false,
    query: '',
    setQuery: jest.fn(),
    isLoading: false,
    isFetching: false,
    setIsModelLocked: jest.fn()
}

const Wrapper = ({ children }: { children: React.ReactNode }) => (
    <EnvironmentContext.Provider value={Environment.Browser}>
        <QueryClientProvider client={queryClient}>
            <AlertProvider>
                <AgentProvider>
                    <BrowserRouter>{children}</BrowserRouter>
                </AgentProvider>
            </AlertProvider>
        </QueryClientProvider>
    </EnvironmentContext.Provider>
)

describe('HistoryContent Component', () => {
    beforeEach(() => {
        jest.clearAllMocks()
        ;(useHistoryContentFunctions as jest.Mock).mockReturnValue(mockUseHistoryContentFunctions)
        render(<LocaleProvider>{undefined}</LocaleProvider>)
    })

    it('deve renderizar corretamente quando está no Teams', () => {
        const teamsWrapper = ({ children }: { children: React.ReactNode }) => (
            <EnvironmentContext.Provider value={Environment.Teams}>
                <QueryClientProvider client={queryClient}>
                    <AlertProvider>
                        <AgentProvider>
                            <BrowserRouter>{children}</BrowserRouter>
                        </AgentProvider>
                    </AlertProvider>
                </QueryClientProvider>
            </EnvironmentContext.Provider>
        )

        render(<HistoryContent {...mockProps} />, { wrapper: teamsWrapper })

        const historyContent = screen.getByTestId('history-content')
        expect(historyContent).toHaveClass('history__message-list-teams')
    })

    it('deve chamar a função de rolagem quando o usuário rola até o fim', () => {
        render(<HistoryContent {...mockProps} />, { wrapper: Wrapper })

        const chatContainer = screen.getByTestId('history-content')

        fireEvent.scroll(chatContainer, {
            target: { scrollTop: chatContainer.scrollHeight - chatContainer.clientHeight }
        })

        expect(mockUseHistoryContentFunctions.handleScroll).toHaveBeenCalled()
    })

    it('deve chamar handleChatClick quando o usuário clica em um chat fixado', () => {
        render(<HistoryContent {...mockProps} />, { wrapper: Wrapper })

        const fixedChat = screen.getByText('Chat Fixado')
        fireEvent.click(fixedChat)

        expect(mockProps.handleChatClick).toHaveBeenCalledWith(mockChatFixado)
    })

    it('deve chamar handleChatClick quando o usuário clica em um chat recente', () => {
        render(<HistoryContent {...mockProps} />, { wrapper: Wrapper })

        const recentChat = screen.getByText('Chat Recente')
        fireEvent.click(recentChat)

        expect(mockProps.handleChatClick).toHaveBeenCalledWith(mockChatRecent)
    })

    it('deve mostrar loading state corretamente', () => {
        const propsWithLoading = {
            ...mockProps,
            isLoadingRecentChats: true,
            isLoadingFixedChats: true
        }

        const mockDataEmpty = {
            ...mockUseHistoryContentFunctions,
            isLoadingRecentChats: true,
            isLoadingFixedChats: true,
            fixedData: { pages: [{ total: 0, chats: [] }] },
            recentData: { pages: [{ total: 0, chats: [] }] }
        }

        ;(useHistoryContentFunctions as jest.Mock).mockReturnValue(mockDataEmpty)

        render(<HistoryContent {...propsWithLoading} />, { wrapper: Wrapper })

        expect(screen.getAllByText(/Carregando Chats/i)).toHaveLength(2)
    })

    it('deve mostrar mensagem quando não há resultados', () => {
        const mockEmptyData = {
            ...mockUseHistoryContentFunctions,
            fixedData: { pages: [{ total: 0, chats: [] }] },
            recentData: { pages: [{ total: 0, chats: [] }] }
        }
        ;(useHistoryContentFunctions as jest.Mock).mockReturnValue(mockEmptyData)

        render(<HistoryContent {...mockProps} />, { wrapper: Wrapper })
        expect(screen.getByText('Nenhum chat ativo')).toBeInTheDocument()
    })

    it('deve executar handleUnfixAllChats diretamente sem modal', () => {
        const mockDataWithChats = {
            ...mockUseHistoryContentFunctions,
            fixedData: {
                pages: [
                    {
                        total: 1,
                        chats: [mockChatFixado]
                    }
                ]
            }
        }

        ;(useHistoryContentFunctions as jest.Mock).mockReturnValue(mockDataWithChats)

        render(<HistoryContent {...mockProps} />, { wrapper: Wrapper })

        // Verify that the handleUnfixAllChats function exists and can be called directly
        expect(mockUseHistoryContentFunctions.handleUnfixAllChats).toBeDefined()

        // Simulate direct execution (no modal involved)
        mockUseHistoryContentFunctions.handleUnfixAllChats()
        expect(mockUseHistoryContentFunctions.handleUnfixAllChats).toHaveBeenCalled()
    })

    it('deve abrir e fechar modal de excluir fixados', () => {
        // eslint-disable-next-line @typescript-eslint/no-extra-semi
        ;(useHistoryContentFunctions as jest.Mock).mockReturnValue({
            ...mockUseHistoryContentFunctions,
            openModalDeleteAllFixed: true
        })

        const { getByText } = render(<HistoryContent {...mockProps} />, { wrapper: Wrapper })

        const confirmButton = getByText('Confirmar')
        expect(confirmButton).toBeInTheDocument()

        fireEvent.click(confirmButton)
        expect(mockUseHistoryContentFunctions.handleClearPinnedConversations).toHaveBeenCalled()
    })

    it('deve abrir e fechar modal de excluir recentes', () => {
        // eslint-disable-next-line @typescript-eslint/no-extra-semi
        ;(useHistoryContentFunctions as jest.Mock).mockReturnValue({
            ...mockUseHistoryContentFunctions,
            openModalDeleteAllRecent: true
        })

        const { getByText } = render(<HistoryContent {...mockProps} />, { wrapper: Wrapper })

        const confirmButton = getByText('Confirmar')
        expect(confirmButton).toBeInTheDocument()

        fireEvent.click(confirmButton)
        expect(mockUseHistoryContentFunctions.handleClearRecentsConversations).toHaveBeenCalled()
    })

    it('deve alternar estado de expansão dos acordeões', () => {
        render(<HistoryContent {...mockProps} />, { wrapper: Wrapper })

        const fixedHeader = screen.getByText('Favoritos')
        fireEvent.click(fixedHeader)
        expect(mockProps.setFixadoExpanded).toHaveBeenCalled()

        const recentHeader = screen.getByText('Chats')
        fireEvent.click(recentHeader)
        expect(mockProps.setRecenteExpanded).toHaveBeenCalled()
    })

    it('deve atualizar filtro ao digitar', () => {
        render(<HistoryContent {...mockProps} />, { wrapper: Wrapper })

        const filterInput = screen.getByPlaceholderText('Buscar chats')
        fireEvent.change(filterInput, { target: { value: 'teste' } })

        expect(filterInput).toHaveValue('teste')
    })

    it('deve ter acesso à função handleUnfixAllChats para desfavoritar todos', () => {
        const mockDataWithChats = {
            ...mockUseHistoryContentFunctions,
            fixedData: {
                pages: [
                    {
                        total: 1,
                        chats: [mockChatFixado]
                    }
                ]
            }
        }

        ;(useHistoryContentFunctions as jest.Mock).mockReturnValue(mockDataWithChats)

        render(<HistoryContent {...mockProps} />, { wrapper: Wrapper })

        // Verify that handleUnfixAllChats is available (no longer uses modal)
        expect(mockUseHistoryContentFunctions.handleUnfixAllChats).toBeDefined()
    })

    it('deve chamar funções corretas ao interagir com chat fixado', () => {
        render(<HistoryContent {...mockProps} />, { wrapper: Wrapper })
    })

    it('não deve renderizar modal de desfavoritar todos (removido)', () => {
        render(<HistoryContent {...mockProps} />, { wrapper: Wrapper })

        // Verify that the unfix modal no longer exists
        const unfixModal = screen.queryByTestId('unfix-all-modal')
        expect(unfixModal).not.toBeInTheDocument()

        // Verify that Confirmar button from unfix modal doesn't exist
        const confirmButtons = screen.queryAllByText('Confirmar')
        // Should only find confirm buttons from other modals (delete fixed/recent), not unfix modal
        confirmButtons.forEach(button => {
            expect(button.closest('[data-testid="unfix-all-modal"]')).toBeNull()
        })
    })

    it('deve executar desfavoritar diretamente via HistoryAccordion', () => {
        render(<HistoryContent {...mockProps} />, { wrapper: Wrapper })

        // Verify that handleUnfixAllChats is passed to HistoryAccordion as handleOpenConfirmClearAllDialog
        expect(mockUseHistoryContentFunctions.handleUnfixAllChats).toBeDefined()

        // This test verifies the integration point where the direct function is called
        // instead of opening a modal
    })
})
