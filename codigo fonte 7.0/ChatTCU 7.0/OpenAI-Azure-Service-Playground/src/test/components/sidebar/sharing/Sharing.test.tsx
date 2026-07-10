import React from 'react'

import { render, screen, fireEvent, waitFor } from '@testing-library/react'

import '@testing-library/jest-dom'
import Sharing from '../../../../components/sidebar/sharing/Sharing'
import { Environment, EnvironmentContext } from '../../../../context/AppContext'

jest.mock('../../../../context/AppContext', () => ({
    Environment: { Teams: 'teams', Browser: 'browser' },
    EnvironmentContext: React.createContext('browser')
}))

jest.mock('../../../../context/AlertContext', () => ({
    useAlert: jest.fn()
}))

jest.mock('../../../../hooks/useSharingFunctions', () => ({
    useSharingFunctions: jest.fn()
}))

jest.mock('../../../../utils/FilterUtils', () => ({
    filterSharedChats: jest.fn()
}))

jest.mock('../../../../locales/intlHelper', () => ({
    formatMessage: jest.fn()
}))

jest.mock('../../../../locales', () => ({
    LOCALES: { PORTUGUESE: 'pt' },
    messages: { pt: { 'test.key': 'Test Message' } }
}))

jest.mock('../../../../components/dialog-generic/DialogGeneric', () => {
    return function MockDialogGeneric({ open, titulo, onConfirm, onCancel }) {
        return open ? (
            <div data-testid='dialog'>
                <div>{titulo}</div>
                <button onClick={onConfirm}>Confirmar</button>
                <button onClick={onCancel}>Cancelar</button>
            </div>
        ) : null
    }
})

jest.mock('../../../../components/filter-field/FilterField', () => {
    return function MockFilterField({ query, onFilterChange, placeholder }) {
        return (
            <input
                data-testid='filter-field'
                value={query}
                onChange={e => onFilterChange(e.target.value)}
                placeholder={placeholder}
            />
        )
    }
})

jest.mock('../../../../components/sidebar/sharing/SharingAccordion', () => {
    return function MockSharingAccordion({
        chats,
        onClickDeleteAll,
        onDeleteItem,
        onRefresh,
        onChatClick,
        onToggleSelectionMode,
        onToggleSelectChat,
        onSelectAllChats,
        onDeleteSelectedChats,
        onCopySelectedLinks,
        isSelectionMode,
        selectedChats
    }) {
        return (
            <div data-testid='sharing-accordion'>
                <button onClick={onClickDeleteAll}>Delete All</button>
                <button onClick={onRefresh}>Refresh</button>
                <button onClick={onToggleSelectionMode}>Toggle Selection</button>
                <button onClick={onSelectAllChats}>Select All</button>
                <button onClick={onDeleteSelectedChats}>Delete Selected</button>
                <button onClick={onCopySelectedLinks}>Copy Links</button>
                {chats?.map(chat => (
                    <div key={chat.id}>
                        <button onClick={() => onChatClick(chat)}>Chat {chat.id}</button>
                        <button onClick={() => onDeleteItem(chat)}>Delete {chat.id}</button>
                        <button onClick={() => onToggleSelectChat(chat.id)}>
                            {selectedChats?.includes(chat.id) ? 'Unselect' : 'Select'} {chat.id}
                        </button>
                    </div>
                ))}
                <div>Selection Mode: {isSelectionMode ? 'ON' : 'OFF'}</div>
            </div>
        )
    }
})

jest.mock('../../../../components/operator/if', () => {
    return function MockIf({ test, children }) {
        return test ? children : null
    }
})

jest.mock('moment', () => {
    const moment = jest.requireActual('moment')
    return {
        ...moment,
        __esModule: true,
        default: jest.fn(() => ({
            format: jest.fn(() => '01/01/2023')
        }))
    }
})

Object.assign(navigator, {
    clipboard: {
        writeText: jest.fn().mockResolvedValue(undefined)
    }
})

Object.defineProperty(window, 'location', {
    value: { origin: 'http://localhost:3000' },
    writable: true
})

const mockSharedChats = [
    {
        id: '1',
        chat: { titulo: 'Test Chat 1' },
        data_compartilhamento: '2023-01-01'
    },
    {
        id: '2',
        chat: { titulo: 'Test Chat 2' },
        data_compartilhamento: '2023-01-02'
    }
]

const mockHandleAlert = jest.fn()
const mockUseSharingFunctions = jest.fn()
const mockFilterSharedChats = jest.fn()
const mockFormatMessage = jest.fn()
const mockUseAlert = jest.fn()

const { useSharingFunctions } = require('../../../../hooks/useSharingFunctions')
const { filterSharedChats } = require('../../../../utils/FilterUtils')
const { formatMessage } = require('../../../../locales/intlHelper')
const { useAlert } = require('../../../../context/AlertContext')

beforeEach(() => {
    jest.clearAllMocks()

    mockUseSharingFunctions.mockReturnValue({
        sharedChats: mockSharedChats,
        isLoading: false,
        isError: false,
        refetch: jest.fn(),
        handleDeleteAllChats: jest.fn(),
        handleDeleteSingleChat: jest.fn(),
        deleteMultipleChats: jest.fn()
    })

    mockFilterSharedChats.mockImplementation(
        (chats, query) => chats?.filter(chat => chat.chat.titulo.includes(query)) || []
    )

    mockFormatMessage.mockImplementation(key => `Formatted: ${key}`)

    mockUseAlert.mockReturnValue({
        handleAlert: mockHandleAlert
    })

    useSharingFunctions.mockImplementation(mockUseSharingFunctions)
    filterSharedChats.mockImplementation(mockFilterSharedChats)
    formatMessage.mockImplementation(mockFormatMessage)
    useAlert.mockImplementation(mockUseAlert)
})

describe('Sharing Component', () => {
    const mockProps = {
        onSharedChatSelect: jest.fn(),
        profile: {
            name: 'Test User',
            login: 'testuser',
            initialLetters: 'TU',
            perfilDev: false,
            perfilPreview: false,
            perfilDevOrPreview: false
        },
        handleNewChat: jest.fn(),
        share_id: null
    }

    describe('Basic Rendering', () => {
        it('renders no chats message when loading is false and no chats', () => {
            mockUseSharingFunctions.mockReturnValue({
                sharedChats: null,
                isLoading: false,
                isError: false,
                refetch: jest.fn(),
                handleDeleteAllChats: jest.fn(),
                handleDeleteSingleChat: jest.fn(),
                deleteMultipleChats: jest.fn()
            })

            render(<Sharing {...mockProps} />)
            expect(screen.getByText('Nenhum chat compartilhado')).toBeInTheDocument()
        })
    })

    describe('Delete All Modal', () => {
        it('closes delete all modal when cancel clicked', () => {
            render(<Sharing {...mockProps} />)

            fireEvent.click(screen.getByText('Delete All'))
            fireEvent.click(screen.getByText('Cancelar'))

            expect(screen.queryByText('Revogar todos os links compartilhados')).not.toBeInTheDocument()
        })

        it('calls handleDeleteAllChats when confirm clicked', async () => {
            const mockDeleteAll = jest.fn()
            mockUseSharingFunctions.mockReturnValue({
                sharedChats: mockSharedChats,
                isLoading: false,
                isError: false,
                refetch: jest.fn(),
                handleDeleteAllChats: mockDeleteAll,
                handleDeleteSingleChat: jest.fn(),
                deleteMultipleChats: jest.fn()
            })

            render(<Sharing {...mockProps} />)

            fireEvent.click(screen.getByText('Delete All'))
            fireEvent.click(screen.getByText('Confirmar'))

            await waitFor(() => {
                expect(mockDeleteAll).toHaveBeenCalled()
            })
        })
    })

    describe('Delete Single Modal', () => {
        it('closes delete single modal when cancel clicked', () => {
            render(<Sharing {...mockProps} />)

            fireEvent.click(screen.getByText('Delete 1'))
            fireEvent.click(screen.getByText('Cancelar'))

            expect(screen.queryByText('Revogar Link compartilhado')).not.toBeInTheDocument()
        })

        it('calls handleDeleteSingleChat when confirm clicked', async () => {
            const mockDeleteSingle = jest.fn()
            mockUseSharingFunctions.mockReturnValue({
                sharedChats: mockSharedChats,
                isLoading: false,
                isError: false,
                refetch: jest.fn(),
                handleDeleteAllChats: jest.fn(),
                handleDeleteSingleChat: mockDeleteSingle,
                deleteMultipleChats: jest.fn()
            })

            render(<Sharing {...mockProps} />)

            fireEvent.click(screen.getByText('Delete 1'))
            fireEvent.click(screen.getByText('Confirmar'))

            await waitFor(() => {
                expect(mockDeleteSingle).toHaveBeenCalledWith('1')
            })
        })
    })

    describe('Selection Mode', () => {
        it('toggles selection mode when toggle button clicked', () => {
            render(<Sharing {...mockProps} />)

            expect(screen.getByText('Selection Mode: OFF')).toBeInTheDocument()

            fireEvent.click(screen.getByText('Toggle Selection'))

            expect(screen.getByText('Selection Mode: ON')).toBeInTheDocument()
        })

        it('deselects all chats when all are already selected', () => {
            render(<Sharing {...mockProps} />)

            fireEvent.click(screen.getByText('Select All'))
            fireEvent.click(screen.getByText('Select All'))

            expect(screen.getByText('Select 1')).toBeInTheDocument()
            expect(screen.getByText('Select 2')).toBeInTheDocument()
        })
    })

    describe('Delete Selected Functionality', () => {
        it('does not open modal when delete selected clicked without selections', () => {
            render(<Sharing {...mockProps} />)

            fireEvent.click(screen.getByText('Delete Selected'))

            expect(screen.queryByText('Revogar link selecionado')).not.toBeInTheDocument()
        })

        it('calls deleteMultipleChats when confirm delete selected', async () => {
            const mockDeleteMultiple = jest.fn()
            mockUseSharingFunctions.mockReturnValue({
                sharedChats: mockSharedChats,
                isLoading: false,
                isError: false,
                refetch: jest.fn(),
                handleDeleteAllChats: jest.fn(),
                handleDeleteSingleChat: jest.fn(),
                deleteMultipleChats: mockDeleteMultiple
            })

            render(<Sharing {...mockProps} />)

            fireEvent.click(screen.getByText('Select 1'))
            fireEvent.click(screen.getByText('Delete Selected'))
            fireEvent.click(screen.getByText('Confirmar'))

            await waitFor(() => {
                expect(mockDeleteMultiple).toHaveBeenCalledWith(['1'])
            })
        })
    })

    describe('Copy Links Functionality', () => {
        beforeEach(() => {
            jest.clearAllMocks()
            ;(navigator.clipboard.writeText as jest.Mock).mockResolvedValue(undefined)
        })

        it('does not copy when no chats selected', async () => {
            render(<Sharing {...mockProps} />)

            fireEvent.click(screen.getByText('Copy Links'))

            expect(navigator.clipboard.writeText).not.toHaveBeenCalled()
        })

        it('copies single link when one chat selected', async () => {
            render(<Sharing {...mockProps} />)

            fireEvent.click(screen.getByText('Select 1'))
            fireEvent.click(screen.getByText('Copy Links'))

            await waitFor(() => {
                expect(navigator.clipboard.writeText).toHaveBeenCalledWith('http://localhost:3000/share/1')
                expect(mockHandleAlert).toHaveBeenCalledWith('success', expect.any(String))
            })
        })

        it('copies formatted list when multiple chats selected', async () => {
            render(<Sharing {...mockProps} />)

            fireEvent.click(screen.getByText('Select 1'))
            fireEvent.click(screen.getByText('Select 2'))
            fireEvent.click(screen.getByText('Copy Links'))

            await waitFor(() => {
                expect(navigator.clipboard.writeText).toHaveBeenCalledWith(expect.stringContaining('1. Test Chat 1'))
                expect(mockHandleAlert).toHaveBeenCalledWith('success', '2 links copiados para a área de transferência')
            })
        })

        it('handles copy error gracefully', async () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(navigator.clipboard.writeText as jest.Mock).mockRejectedValueOnce(new Error('Copy failed'))

            render(<Sharing {...mockProps} />)

            fireEvent.click(screen.getByText('Select 1'))
            fireEvent.click(screen.getByText('Copy Links'))

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith('error', expect.any(String))
            })
        })
    })

    describe('Environment Context', () => {
        it('applies teams class when in teams environment', () => {
            const TeamsProvider = ({ children }) => (
                <EnvironmentContext.Provider value={Environment.Teams}>{children}</EnvironmentContext.Provider>
            )

            const { container } = render(
                <TeamsProvider>
                    <Sharing {...mockProps} />
                </TeamsProvider>
            )

            expect(container.querySelector('.sharing__container__teams')).toBeInTheDocument()
        })
    })
})
