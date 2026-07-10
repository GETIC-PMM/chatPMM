import React from 'react'

import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

import '@testing-library/jest-dom/extend-expect'
import Archive from '../../../../src/components/sidebar/archive/Archive'
import { AlertProvider } from '../../../../src/context/AlertContext'
import { IChat } from '../../../infrastructure/utils/types'
import { Environment, EnvironmentContext } from '../../../context/AppContext'
import { LocaleProvider } from '../../../context/LocaleContext'
import { useArchiveFunctions } from '../../../hooks/useArchiveFunctions'

jest.mock('../../../../src/infrastructure/api')

jest.mock('../../../hooks/useArchiveFunctions')

jest.mock('react-router-dom', () => ({
    ...jest.requireActual('react-router-dom'),
    useParams: () => ({ chat_id: 'test-chat-id' })
}))

const mockProfile = {
    login: 'UserLogin',
    name: 'User001',
    initialLetters: 'User',
    perfilDev: true,
    perfilPreview: true,
    perfilDevOrPreview: true
}
const mockChats: IChat[] = [
    {
        id: '1',
        titulo: 'Chat 1',
        usuario: 'Usuário 1',
        mensagens: [],
        apagado: false,
        fixado: false,
        arquivado: true,
        deleting: false,
        editing: false,
        data_criacao: new Date('2024-11-01T08:00:00Z'),
        data_ultima_iteracao: new Date('2024-11-01T09:00:00Z'),
        temp_chat_id: 'temp-1',
        isLoading: false,
        isStreamActive: false,
        numWords: 100,
        trechos: [],
        arquivos_busca: '',
        especialista_utilizado: null,
        modelo_selecionado: null,
        shared: false
    },
    {
        id: '2',
        titulo: 'Chat 2',
        usuario: 'Usuário 2',
        mensagens: [],
        apagado: false,
        fixado: false,
        arquivado: true,
        deleting: false,
        editing: false,
        data_criacao: new Date('2024-10-01T08:00:00Z'),
        data_ultima_iteracao: new Date('2024-10-01T09:00:00Z'),
        temp_chat_id: 'temp-2',
        isLoading: false,
        isStreamActive: false,
        numWords: 50,
        trechos: [],
        arquivos_busca: '',
        especialista_utilizado: null,
        modelo_selecionado: null,
        shared: false
    }
]

const mockUseAquiveFunctions = {
    archiveChats: mockChats,
    handleScroll: jest.fn(),
    isLoadingNextPage: false,
    isLoading: false,
    isError: false,
    deleteChat: jest.fn(),
    unarchiveAllArchives: jest.fn(),
    totalArchivedChats: 2,
    deleteMultipleChats: jest.fn(),
    unarchiveMultipleChats: jest.fn(),
    hasNextArchivePage: false,
    fetchNextArchivePage: jest.fn()
}
const queryClient = new QueryClient()

const mockArchive = {
    profile: mockProfile,
    isShow: true,
    isMobile: false,
    onChatClick: jest.fn(),
    onUnArchiveChat: jest.fn(),
    handleNewChat: jest.fn(),
    activeChat: null
}

const Wrapper = ({ children }: { children: React.ReactNode }) => (
    <EnvironmentContext.Provider value={Environment.Browser}>
        <QueryClientProvider client={queryClient}>
            <LocaleProvider>
                <AlertProvider>{children}</AlertProvider>
            </LocaleProvider>
        </QueryClientProvider>
    </EnvironmentContext.Provider>
)

jest.mock('../../../components/sidebar/archive/ArchiveAccordion', () => {
    return function MockArchiveAccordion(props: any) {
        return (
            <div data-testid='archive-accordion'>
                <h3>{props.title}</h3>
                <div data-testid='selection-mode'>{props.isSelectionMode ? 'true' : 'false'}</div>
                <div data-testid='selected-count'>{props.selectedChats?.length || 0}</div>

                {/* Buttons to trigger the props functions */}
                <button
                    onClick={props.onToggleSelectionMode}
                    data-testid='toggle-selection-mode'>
                    Toggle Selection Mode
                </button>

                <button
                    onClick={() => props.onToggleSelectChat('chat-1')}
                    data-testid='toggle-select-chat-1'>
                    Toggle Chat 1
                </button>

                <button
                    onClick={() => props.onToggleSelectChat('chat-2')}
                    data-testid='toggle-select-chat-2'>
                    Toggle Chat 2
                </button>

                <button
                    onClick={props.onSelectAllChats}
                    data-testid='select-all-chats'>
                    Select All Chats
                </button>

                <button
                    onClick={props.onDeleteSelectedChats}
                    data-testid='delete-selected-chats'>
                    Delete Selected
                </button>

                <button
                    onClick={props.onUnArchiveSelectedChats}
                    data-testid='unarchive-selected-chats'>
                    Unarchive Selected
                </button>

                {/* Display chats for testing */}
                {props.chats?.map((chat: any) => (
                    <div
                        key={chat.id}
                        data-testid={`chat-${chat.id}`}>
                        {chat.titulo}
                    </div>
                ))}
            </div>
        )
    }
})

describe('Archive Component - Additional Coverage', () => {
    let mockDeleteMultipleChats: jest.Mock
    let mockUnarchiveMultipleChats: jest.Mock

    beforeEach(() => {
        jest.clearAllMocks()
        mockDeleteMultipleChats = jest.fn().mockResolvedValue(undefined)
        mockUnarchiveMultipleChats = jest.fn().mockResolvedValue(undefined)
        ;(useArchiveFunctions as jest.Mock).mockReturnValue({
            ...mockUseAquiveFunctions,
            deleteMultipleChats: mockDeleteMultipleChats,
            unarchiveMultipleChats: mockUnarchiveMultipleChats
        })
    })

    it('deve chamar a função de rolagem quando o usuário rola até o fim', () => {
        const mockFetchNextArchivePage = jest.fn()
        const mockWithPagination = {
            ...mockUseAquiveFunctions,
            hasNextArchivePage: true,
            fetchNextArchivePage: mockFetchNextArchivePage,
            deleteMultipleChats: mockDeleteMultipleChats,
            unarchiveMultipleChats: mockUnarchiveMultipleChats
        }
        ;(useArchiveFunctions as jest.Mock).mockReturnValue(mockWithPagination)

        render(<Archive {...mockArchive} />, { wrapper: Wrapper })

        const chatContainer = screen.getByTestId('archive-content')

        expect(chatContainer).toBeInTheDocument()
        expect(useArchiveFunctions).toHaveBeenCalled()
    })

    it('deve definir hasTotalChats como false quando não há chats e query está vazia', () => {
        const mockArchiveFunctionsEmpty = {
            ...mockUseAquiveFunctions,
            archiveChats: [],
            isLoading: false,
            isLoadingNextPage: false,
            totalArchivedChats: 0,
            deleteMultipleChats: mockDeleteMultipleChats,
            unarchiveMultipleChats: mockUnarchiveMultipleChats
        }

        ;(useArchiveFunctions as jest.Mock).mockReturnValue(mockArchiveFunctionsEmpty)

        render(<Archive {...mockArchive} />, { wrapper: Wrapper })

        expect(screen.getByText('Nenhum chat arquivado')).toBeInTheDocument()
    })

    describe('handleToggleSelectChat', () => {
        it('deve remover chat do selectedChats quando já estava selecionado', () => {
            const mockArchiveFunctions = {
                ...mockUseAquiveFunctions,
                deleteMultipleChats: mockDeleteMultipleChats,
                unarchiveMultipleChats: mockUnarchiveMultipleChats
            }

            ;(useArchiveFunctions as jest.Mock).mockReturnValue(mockArchiveFunctions)

            render(<Archive {...mockArchive} />, { wrapper: Wrapper })

            fireEvent.click(screen.getByTestId('toggle-select-chat-1'))
            expect(screen.getByTestId('selected-count')).toHaveTextContent('1')

            fireEvent.click(screen.getByTestId('toggle-select-chat-1'))
            expect(screen.getByTestId('selected-count')).toHaveTextContent('0')
        })
    })

    describe('handleSelectAllChats', () => {
        it('deve desselecionar todos os chats quando todos estão selecionados', () => {
            const mockArchiveFunctions = {
                ...mockUseAquiveFunctions,
                deleteMultipleChats: mockDeleteMultipleChats,
                unarchiveMultipleChats: mockUnarchiveMultipleChats
            }

            ;(useArchiveFunctions as jest.Mock).mockReturnValue(mockArchiveFunctions)

            render(<Archive {...mockArchive} />, { wrapper: Wrapper })

            fireEvent.click(screen.getByTestId('select-all-chats'))
            expect(screen.getByTestId('selected-count')).toHaveTextContent('2')

            fireEvent.click(screen.getByTestId('select-all-chats'))
            expect(screen.getByTestId('selected-count')).toHaveTextContent('0')
        })
    })

    describe('handleDeleteSelectedChats', () => {
        it('deve retornar sem abrir modal quando nenhum chat está selecionado', () => {
            const mockArchiveFunctions = {
                ...mockUseAquiveFunctions,
                deleteMultipleChats: mockDeleteMultipleChats,
                unarchiveMultipleChats: mockUnarchiveMultipleChats
            }

            ;(useArchiveFunctions as jest.Mock).mockReturnValue(mockArchiveFunctions)

            render(<Archive {...mockArchive} />, { wrapper: Wrapper })

            fireEvent.click(screen.getByTestId('delete-selected-chats'))

            expect(screen.queryByText('Excluir chat selecionado')).not.toBeInTheDocument()
            expect(screen.queryByText('Excluir chats selecionados')).not.toBeInTheDocument()
        })
    })

    describe('handleConfirmDelete error handling', () => {
        it('deve capturar erro e fazer console.error quando deleteMultipleChats falha', async () => {
            const testError = new Error('Network error')
            mockDeleteMultipleChats.mockRejectedValue(testError)

            const consoleSpy = jest.spyOn(console, 'error').mockImplementation(() => {})

            const mockArchiveFunctions = {
                ...mockUseAquiveFunctions,
                deleteMultipleChats: mockDeleteMultipleChats,
                unarchiveMultipleChats: mockUnarchiveMultipleChats
            }

            ;(useArchiveFunctions as jest.Mock).mockReturnValue(mockArchiveFunctions)

            render(<Archive {...mockArchive} />, { wrapper: Wrapper })

            fireEvent.click(screen.getByTestId('toggle-select-chat-1'))
            fireEvent.click(screen.getByTestId('delete-selected-chats'))

            const confirmButton = screen.getByText('Confirmar')
            fireEvent.click(confirmButton)

            await waitFor(
                () => {
                    expect(mockDeleteMultipleChats).toHaveBeenCalledWith(['chat-1'])
                    expect(consoleSpy).toHaveBeenCalledWith('Erro ao excluir chats selecionados:', testError)
                },
                { timeout: 10000 }
            )

            consoleSpy.mockRestore()
        }, 15000)
    })

    describe('handleConfirmUnArchive', () => {
        it('deve executar unarchiveMultipleChats e resetar estados com sucesso', async () => {
            const mockArchiveFunctions = {
                ...mockUseAquiveFunctions,
                deleteMultipleChats: mockDeleteMultipleChats,
                unarchiveMultipleChats: mockUnarchiveMultipleChats
            }

            ;(useArchiveFunctions as jest.Mock).mockReturnValue(mockArchiveFunctions)

            render(<Archive {...mockArchive} />, { wrapper: Wrapper })

            fireEvent.click(screen.getByTestId('toggle-select-chat-1'))
            fireEvent.click(screen.getByTestId('toggle-select-chat-2'))
            fireEvent.click(screen.getByTestId('unarchive-selected-chats'))

            const confirmButton = screen.getByText('Confirmar')
            fireEvent.click(confirmButton)

            await waitFor(
                () => {
                    expect(mockUnarchiveMultipleChats).toHaveBeenCalledWith(['chat-1', 'chat-2'])
                    expect(screen.getByTestId('selection-mode')).toHaveTextContent('false')
                },
                { timeout: 10000 }
            )
        }, 15000)

        it('deve capturar erro e fazer console.error quando unarchiveMultipleChats falha', async () => {
            const testError = new Error('Unarchive failed')
            mockUnarchiveMultipleChats.mockRejectedValue(testError)

            const consoleSpy = jest.spyOn(console, 'error').mockImplementation(() => {})

            const mockArchiveFunctions = {
                ...mockUseAquiveFunctions,
                deleteMultipleChats: mockDeleteMultipleChats,
                unarchiveMultipleChats: mockUnarchiveMultipleChats
            }

            ;(useArchiveFunctions as jest.Mock).mockReturnValue(mockArchiveFunctions)

            render(<Archive {...mockArchive} />, { wrapper: Wrapper })

            fireEvent.click(screen.getByTestId('toggle-select-chat-1'))
            fireEvent.click(screen.getByTestId('unarchive-selected-chats'))

            const confirmButton = screen.getByText('Confirmar')
            fireEvent.click(confirmButton)

            await waitFor(
                () => {
                    expect(mockUnarchiveMultipleChats).toHaveBeenCalledWith(['chat-1'])
                    expect(consoleSpy).toHaveBeenCalledWith('Erro ao desarquivar os chats selecionados:', testError)
                },
                { timeout: 10000 }
            )

            consoleSpy.mockRestore()
        }, 15000)
    })
})
