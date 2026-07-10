import moment from 'moment-timezone'

import { render, screen, fireEvent } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

import '@testing-library/jest-dom/extend-expect'
import ArchiveAccordion from '../../../components/sidebar/archive/ArchiveAccordion'
import { LocaleProvider } from 'src/context/LocaleContext'
import { AlertProvider } from 'src/context/AlertContext'

jest.mock('react-router-dom', () => ({
    useParams: () => ({ chat_id: null })
}))

jest.mock('../../../components/archive-actions-menu/ArchiveActionsMenu', () => () => (
    <div data-testid='archive-actions-menu' />
))

jest.mock('../../../components/counter-accordeon/CounterAccordeon', () => ({ chatCounter }) => (
    <div data-testid='counter-accordion'>{chatCounter}</div>
))

jest.mock(
    '../../../components/operator/if',
    () =>
        ({ test, children }) =>
            test ? children : null
)

const profile = {
    perfilDev: true
}

const chats = [
    {
        id: '1',
        titulo: 'Chat 1',
        data_ultima_iteracao: new Date('2024-03-18T19:04:48Z'),
        id_agente: 'geral',
        data_atualizacao_conteudo: new Date('2024-03-18T19:04:48Z')
    },
    {
        id: '2',
        titulo: 'Chat 2',
        data_ultima_iteracao: new Date('2024-03-19T18:05:48Z'),
        id_agente: 'gabi',
        data_atualizacao_conteudo: new Date('2024-03-19T18:05:48Z')
    }
]

const mockHandlers = {
    onChatClick: jest.fn(),
    onClickAllUnArchive: jest.fn(),
    onUnArchive: jest.fn(),
    handleDeleteChat: jest.fn().mockResolvedValue(undefined),
    setChatAtivo: jest.fn(),
    onToggleSelectionMode: jest.fn(),
    onToggleSelectChat: jest.fn(),
    onSelectAllChats: jest.fn(),
    onDeleteSelectedChats: jest.fn(),
    onUnArchiveSelectedChats: jest.fn()
}

const defaultProps = {
    profile,
    title: 'Archived Chats',
    chats,
    isLoading: false,
    isError: false,
    totalArquivedChats: 2,
    isSelectionMode: false,
    selectedChats: [],
    ...mockHandlers
}

describe('ArchiveAccordion', () => {
    const queryClient = new QueryClient()
    beforeEach(() => {
        jest.clearAllMocks()
        render(
            <QueryClientProvider client={queryClient}>
                <AlertProvider>
                    <LocaleProvider>{undefined}</LocaleProvider>
                </AlertProvider>
            </QueryClientProvider>
        )
    })

    test('renders correctly with given props', () => {
        render(
            <QueryClientProvider client={queryClient}>
                <AlertProvider>
                    <ArchiveAccordion {...defaultProps} />
                </AlertProvider>
            </QueryClientProvider>
        )

        expect(screen.getByText('Archived Chats')).toBeInTheDocument()
        expect(screen.getByText('Chat 1')).toBeInTheDocument()
        expect(screen.getByText('Gabi: Chat 2')).toBeInTheDocument()

        const formattedDate1 = moment
            .utc(chats[0].data_atualizacao_conteudo, 'YYYY-MM-DD HH:mm:ss')
            .tz('America/Sao_Paulo')
            .format('DD/MM/YYYY - HH[h]mm')
        const formattedDate2 = moment
            .utc(chats[1].data_atualizacao_conteudo, 'YYYY-MM-DD HH:mm:ss')
            .tz('America/Sao_Paulo')
            .format('DD/MM/YYYY - HH[h]mm')

        expect(screen.getByText(formattedDate1)).toBeInTheDocument()
        expect(screen.getByText(formattedDate2)).toBeInTheDocument()
    })

    test('should render Lottie animation when isLoading is true', () => {
        render(
            <QueryClientProvider client={queryClient}>
                <AlertProvider>
                    <ArchiveAccordion
                        {...defaultProps}
                        chats={[]}
                        isLoading={true}
                        totalArchivedChats={0}
                    />
                </AlertProvider>
            </QueryClientProvider>
        )

        const loadingAnimation = screen.getByTestId('lottie-animation')
        expect(loadingAnimation).toBeInTheDocument()
    })

    test('should not render Lottie animation when isLoading is false', () => {
        render(
            <QueryClientProvider client={queryClient}>
                <AlertProvider>
                    <ArchiveAccordion
                        {...defaultProps}
                        chats={[]}
                        isLoading={false}
                        totalArchivedChats={0}
                    />
                </AlertProvider>
            </QueryClientProvider>
        )

        const loadingAnimation = screen.queryByTestId('lottie-animation')
        expect(loadingAnimation).not.toBeInTheDocument()
    })

    test('calls onChatClick when a chat is clicked in normal mode', () => {
        render(
            <QueryClientProvider client={queryClient}>
                <AlertProvider>
                    <ArchiveAccordion {...defaultProps} />
                </AlertProvider>
            </QueryClientProvider>
        )

        fireEvent.click(screen.getByText('Chat 1'))

        expect(mockHandlers.onChatClick).toHaveBeenCalledWith(chats[0])
    })

    test('calls onToggleSelectChat when a chat is clicked in selection mode', () => {
        render(
            <QueryClientProvider client={queryClient}>
                <AlertProvider>
                    <ArchiveAccordion
                        {...defaultProps}
                        isSelectionMode={true}
                    />
                </AlertProvider>
            </QueryClientProvider>
        )

        fireEvent.click(screen.getByText('Chat 1'))

        expect(mockHandlers.onToggleSelectChat).toHaveBeenCalledWith('1')
        expect(mockHandlers.onChatClick).not.toHaveBeenCalled()
    })

    // test('displays no chats available message when there are no chats', () => {
    //     render(
    //         <QueryClientProvider client={queryClient}>
    //             <AlertProvider>
    //                 <ArchiveAccordion
    //                     {...defaultProps}
    //                     chats={[]}
    //                     totalArquivedChats={0}
    //                 />
    //             </AlertProvider>
    //         </QueryClientProvider>
    //     )

    //     expect(screen.getByText('Nenhum Resultado Encontrado')).toBeInTheDocument()
    // })

    test('shows checkboxes in selection mode', () => {
        render(
            <QueryClientProvider client={queryClient}>
                <AlertProvider>
                    <ArchiveAccordion
                        {...defaultProps}
                        isSelectionMode={true}
                    />
                </AlertProvider>
            </QueryClientProvider>
        )

        const checkboxes = screen.getAllByRole('checkbox')
        expect(checkboxes).toHaveLength(3) // 1 "selecionar todos" + 2 chats individuais
    })

    test('opens menu when clicking on more options', () => {
        render(
            <QueryClientProvider client={queryClient}>
                <AlertProvider>
                    <ArchiveAccordion {...defaultProps} />
                </AlertProvider>
            </QueryClientProvider>
        )

        const menuIcon = document.querySelector('.icon-more-vertical')
        fireEvent.click(menuIcon)

        expect(screen.getByText('Selecionar chats')).toBeInTheDocument()
        expect(screen.getByText('Desarquivar todos os chats')).toBeInTheDocument()
    })

    test('calls onToggleSelectionMode when clicking on select chats menu item', () => {
        render(
            <QueryClientProvider client={queryClient}>
                <AlertProvider>
                    <ArchiveAccordion {...defaultProps} />
                </AlertProvider>
            </QueryClientProvider>
        )

        const menuIcon = document.querySelector('.icon-more-vertical')
        fireEvent.click(menuIcon)

        fireEvent.click(screen.getByText('Selecionar chats'))

        expect(mockHandlers.onToggleSelectionMode).toHaveBeenCalled()
    })

    test('shows selection mode actions when in selection mode', () => {
        render(
            <QueryClientProvider client={queryClient}>
                <AlertProvider>
                    <ArchiveAccordion
                        {...defaultProps}
                        isSelectionMode={true}
                    />
                </AlertProvider>
            </QueryClientProvider>
        )

        expect(screen.queryByText('Selecionar todos')).not.toBeInTheDocument()

        const selectionActions = document.querySelector('.archive__selection-mode-actions')
        expect(selectionActions).toBeInTheDocument()

        const unarchiveIcon = document.querySelector('.icon-archive')
        const trashIcon = document.querySelector('.icon-trash')
        const closeIcon = document.querySelector('.icon-x')

        expect(unarchiveIcon).toBeInTheDocument()
        expect(trashIcon).toBeInTheDocument()
        expect(closeIcon).toBeInTheDocument()
    })

    test('hides menu in selection mode', () => {
        render(
            <QueryClientProvider client={queryClient}>
                <AlertProvider>
                    <ArchiveAccordion
                        {...defaultProps}
                        isSelectionMode={true}
                    />
                </AlertProvider>
            </QueryClientProvider>
        )

        const menuIcon = document.querySelector('.icon-more-vertical')
        expect(menuIcon).not.toBeInTheDocument()
    })

    test('shows correct chat titles based on agent type', () => {
        const chatsWithDifferentAgents = [
            { id: '1', titulo: 'processo123', id_agente: 'voto', data_ultima_iteracao: new Date() },
            { id: '2', titulo: 'Chat Gabi', id_agente: 'gabi', data_ultima_iteracao: new Date() },
            { id: '3', titulo: 'Chat Normal', id_agente: 'other', data_ultima_iteracao: new Date() }
        ]

        render(
            <QueryClientProvider client={queryClient}>
                <AlertProvider>
                    <ArchiveAccordion
                        {...defaultProps}
                        chats={chatsWithDifferentAgents}
                        totalArchivedChats={3}
                    />
                </AlertProvider>
            </QueryClientProvider>
        )

        expect(screen.getByText('Voto: processo processo123')).toBeInTheDocument()
        expect(screen.getByText('Gabi: Chat Gabi')).toBeInTheDocument()
        expect(screen.getByText('Chat Normal')).toBeInTheDocument()
    })

    test('calls onUnArchiveSelectedChats when clicking unarchive icon in selection mode', () => {
        render(
            <QueryClientProvider client={queryClient}>
                <AlertProvider>
                    <ArchiveAccordion
                        {...defaultProps}
                        isSelectionMode={true}
                        selectedChats={['1']}
                    />
                </AlertProvider>
            </QueryClientProvider>
        )

        const unarchiveIcon = document.querySelector('.icon-archive')
        fireEvent.click(unarchiveIcon)

        expect(mockHandlers.onUnArchiveSelectedChats).toHaveBeenCalled()
    })

    test('calls onDeleteSelectedChats when clicking trash icon in selection mode', () => {
        render(
            <QueryClientProvider client={queryClient}>
                <AlertProvider>
                    <ArchiveAccordion
                        {...defaultProps}
                        isSelectionMode={true}
                        selectedChats={['1']}
                    />
                </AlertProvider>
            </QueryClientProvider>
        )

        const trashIcon = document.querySelector('.icon-trash')
        fireEvent.click(trashIcon)

        expect(mockHandlers.onDeleteSelectedChats).toHaveBeenCalled()
    })

    test('calls onToggleSelectionMode when clicking close icon in selection mode', () => {
        render(
            <QueryClientProvider client={queryClient}>
                <AlertProvider>
                    <ArchiveAccordion
                        {...defaultProps}
                        isSelectionMode={true}
                    />
                </AlertProvider>
            </QueryClientProvider>
        )

        const closeIcon = document.querySelector('.icon-x')
        fireEvent.click(closeIcon)

        expect(mockHandlers.onToggleSelectionMode).toHaveBeenCalled()
    })
})
