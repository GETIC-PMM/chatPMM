import React from 'react'
import { fireEvent, render, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom/extend-expect'
import BasesConhecimentosAccordion, {
    atualizaBasesConhecimentosDesabilitadoNoCache,
    atualizaBasesConhecimentosSelecionadoNoCache,
    getBasesConhecimentosByValue,
    getBasesConhecimentosSelecionadoDoCache
} from '../../../../components/sidebar/history/BasesConhecimentosAccordion'
import { IUserInfo } from '../../../../hooks/useUserInfo'
import { AgentModel } from '../../../../shared/interfaces/AgentModel'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

jest.setTimeout(30000)

jest.mock('react-window', () => ({
    FixedSizeList: ({ children, itemCount, height }) => (
        <div
            data-testid='fixed-size-list'
            style={{ height }}>
            {Array.from({ length: itemCount }).map((_, index) => children({ index, style: {} }))}
        </div>
    )
}))

const mockProfile: IUserInfo = {
    login: 'Test Login',
    name: 'Test User',
    initialLetters: 'TU',
    perfilDev: true,
    perfilPreview: false,
    perfilDevOrPreview: true
}

const mockAgents: AgentModel[] = [
    {
        valueAgente: 'agent1',
        labelAgente: 'Agent 1',
        selected: false,
        disabled: false,
        icon: 'agent1-icon',
        quebraGelo: ['Olá, como posso ajudar?'],
        autor: 'Test Author 1',
        descricao: 'Test Description 1'
    },
    {
        valueAgente: 'agent2',
        labelAgente: 'Agent 2',
        selected: true,
        disabled: false,
        icon: 'agent2-icon',
        quebraGelo: ['Olá, estou aqui para ajudar!'],
        autor: 'Test Author 2',
        descricao: 'Test Description 2'
    },
    {
        valueAgente: 'agent3',
        labelAgente: 'Agent 3',
        selected: false,
        disabled: true,
        icon: 'agent3-icon',
        quebraGelo: ['Em que posso ajudar hoje?'],
        autor: 'Test Author 3',
        descricao: 'Test Description 3'
    }
]

const defaultProps = {
    profile: mockProfile,
    expanded: false,
    onChange: jest.fn(),
    summaryClassName: 'test-summary',
    summaryTitle: 'Test Agents',
    summaryClassNameTitle: 'test-title',
    summaryAriaControls: 'test-controls',
    summaryId: 'test-id',
    setSelectedAgent: jest.fn(),
    isArchive: false,
    isDisabled: false,
    handleNewChat: jest.fn(),
    setIsModelLocked: jest.fn()
}

interface InitialQueryData {
    basesConhecimentos?: AgentModel[]
}

const createTestQueryClient = (initialData: InitialQueryData = {}) => {
    const queryClient = new QueryClient({
        defaultOptions: {
            queries: {
                retry: false
            }
        },
        logger: {
            // eslint-disable-next-line no-console
            log: console.log,
            warn: console.warn,
            error: () => {}
        }
    })

    if (initialData.basesConhecimentos) {
        queryClient.setQueryData(['basesConhecimentos'], initialData.basesConhecimentos)
    }

    return queryClient
}

const renderWithQueryClient = (ui: React.ReactElement, initialData: InitialQueryData = {}) => {
    const testQueryClient = createTestQueryClient(initialData)
    return {
        ...render(<QueryClientProvider client={testQueryClient}>{ui}</QueryClientProvider>),
        queryClient: testQueryClient
    }
}

describe('BasesConhecimentosAccordion - Component Tests', () => {
    beforeEach(() => {
        jest.clearAllMocks()
    })

    test('renders correctly with agents data', async () => {
        const { getByText, getByTestId } = renderWithQueryClient(
            <BasesConhecimentosAccordion
                {...defaultProps}
                expanded={true}
            />,
            { basesConhecimentos: mockAgents }
        )

        await waitFor(() => {
            expect(getByText('Test Agents')).toBeInTheDocument()
            expect(getByTestId('fixed-size-list')).toBeInTheDocument()
            expect(getByText('Agent 1')).toBeInTheDocument()
            expect(getByText('Agent 2')).toBeInTheDocument()
            expect(getByText('Agent 3')).toBeInTheDocument()
        })
    })

    test('renders with correct height when agents exist', async () => {
        const { getByTestId } = renderWithQueryClient(
            <BasesConhecimentosAccordion
                {...defaultProps}
                expanded={true}
            />,
            { basesConhecimentos: mockAgents }
        )

        await waitFor(() => {
            const listElement = getByTestId('fixed-size-list')
            expect(listElement).toHaveStyle({ height: `${Math.min(mockAgents.length * 50, 330)}px` })
        })
    })

    test('renders with zero height when agents are empty', async () => {
        const { getByTestId } = renderWithQueryClient(
            <BasesConhecimentosAccordion
                {...defaultProps}
                expanded={true}
            />,
            { basesConhecimentos: [] }
        )

        await waitFor(() => {
            const listElement = getByTestId('fixed-size-list')
            expect(listElement).toHaveStyle({ height: '0px' })
        })
    })

    test('calls handleSelect when agent item is clicked', async () => {
        const setSelectedAgent = jest.fn()
        const handleNewChat = jest.fn()
        const setIsModelLocked = jest.fn()

        const { getAllByRole } = renderWithQueryClient(
            <BasesConhecimentosAccordion
                {...defaultProps}
                expanded={true}
                setSelectedAgent={setSelectedAgent}
                handleNewChat={handleNewChat}
                setIsModelLocked={setIsModelLocked}
            />,
            { basesConhecimentos: mockAgents }
        )

        await waitFor(() => {
            const buttons = getAllByRole('button').filter(button =>
                button.classList.contains('history__chat-list-name')
            )

            expect(buttons.length).toBe(3)

            fireEvent.click(buttons[0])
        })

        expect(handleNewChat).toHaveBeenCalledTimes(1)
        expect(setSelectedAgent).toHaveBeenCalledTimes(1)
        expect(setSelectedAgent).toHaveBeenCalledWith(
            expect.objectContaining({
                valueAgente: 'agent1',
                labelAgente: 'Agent 1'
            })
        )
        expect(setIsModelLocked).toHaveBeenCalledWith(false)
    })

    test('does not call handleSelect when isArchive is true', async () => {
        const setSelectedAgent = jest.fn()
        const handleNewChat = jest.fn()

        const { getAllByRole } = renderWithQueryClient(
            <BasesConhecimentosAccordion
                {...defaultProps}
                expanded={true}
                setSelectedAgent={setSelectedAgent}
                handleNewChat={handleNewChat}
                isArchive={true}
            />,
            { basesConhecimentos: mockAgents }
        )

        await waitFor(() => {
            const buttons = getAllByRole('button').filter(button =>
                button.classList.contains('history__chat-list-name')
            )
            fireEvent.click(buttons[0])
        })

        expect(handleNewChat).not.toHaveBeenCalled()
        expect(setSelectedAgent).not.toHaveBeenCalled()
    })

    test('does not call handleSelect when isDisabled is true', async () => {
        const setSelectedAgent = jest.fn()
        const handleNewChat = jest.fn()

        const { getAllByRole } = renderWithQueryClient(
            <BasesConhecimentosAccordion
                {...defaultProps}
                expanded={true}
                setSelectedAgent={setSelectedAgent}
                handleNewChat={handleNewChat}
                isDisabled={true}
            />,
            { basesConhecimentos: mockAgents }
        )

        await waitFor(() => {
            const buttons = getAllByRole('button').filter(button =>
                button.classList.contains('history__chat-list-name')
            )
            fireEvent.click(buttons[0])
        })

        expect(handleNewChat).not.toHaveBeenCalled()
        expect(setSelectedAgent).not.toHaveBeenCalled()
    })

    test('does not trigger onChange when accordion is disabled', async () => {
        const onChange = jest.fn()

        const { getByText } = renderWithQueryClient(
            <BasesConhecimentosAccordion
                {...defaultProps}
                onChange={onChange}
                isDisabled={true}
            />
        )

        await waitFor(() => {
            const summaryElement = getByText('Test Agents')
            fireEvent.click(summaryElement)
        })

        expect(onChange).not.toHaveBeenCalled()
    })
})

describe('BasesConhecimentosAccordion - Utility Functions Tests', () => {
    let queryClient: QueryClient

    beforeEach(() => {
        queryClient = createTestQueryClient()
        queryClient.setQueryData(['basesConhecimentos'], [...mockAgents])
    })

    test('atualizaBasesConhecimentosSelecionadoNoCache updates selected agent correctly', async () => {
        const agent = { ...mockAgents[0] }

        await atualizaBasesConhecimentosSelecionadoNoCache(queryClient, agent)

        const updatedAgents = queryClient.getQueryData<AgentModel[]>(['basesConhecimentos'])

        expect(updatedAgents).toBeDefined()
        expect(updatedAgents![0].selected).toBe(true)
        expect(updatedAgents![1].selected).toBe(false)
        expect(updatedAgents![2].selected).toBe(false)
    })

    test('atualizaBasesConhecimentosSelecionadoNoCache does nothing if agent is undefined', async () => {
        const initialAgents = queryClient.getQueryData<AgentModel[]>(['basesConhecimentos'])

        await atualizaBasesConhecimentosSelecionadoNoCache(queryClient, undefined)

        const updatedAgents = queryClient.getQueryData<AgentModel[]>(['basesConhecimentos'])
        expect(updatedAgents).toEqual(initialAgents)
    })

    test('atualizaBasesConhecimentosDesabilitadoNoCache updates disabled status correctly', async () => {
        const agent = { ...mockAgents[0] }

        await atualizaBasesConhecimentosDesabilitadoNoCache(queryClient, agent, true)

        const updatedAgents = queryClient.getQueryData<AgentModel[]>(['basesConhecimentos'])

        expect(updatedAgents).toBeDefined()
        expect(updatedAgents![0].disabled).toBe(true)
        expect(updatedAgents![1].disabled).toBe(false)
        expect(updatedAgents![2].disabled).toBe(true)
    })

    test('atualizaBasesConhecimentosDesabilitadoNoCache does nothing if agent is undefined', async () => {
        const initialAgents = queryClient.getQueryData<AgentModel[]>(['basesConhecimentos'])

        await atualizaBasesConhecimentosDesabilitadoNoCache(queryClient, undefined, true)

        const updatedAgents = queryClient.getQueryData<AgentModel[]>(['basesConhecimentos'])
        expect(updatedAgents).toEqual(initialAgents)
    })

    test('getBasesConhecimentosSelecionadoDoCache returns the selected agent', () => {
        const selectedAgent = getBasesConhecimentosSelecionadoDoCache(queryClient)

        expect(selectedAgent).toBeDefined()
        expect(selectedAgent?.valueAgente).toBe('agent2')
        expect(selectedAgent?.selected).toBe(true)
    })

    test('getBasesConhecimentosByValue returns the agent with matching value', () => {
        const agent = getBasesConhecimentosByValue(queryClient, 'agent1')

        expect(agent).toBeDefined()
        expect(agent?.valueAgente).toBe('agent1')
    })

    test('getBasesConhecimentosByValue handles undefined value correctly', () => {
        const agent = getBasesConhecimentosByValue(queryClient, undefined)

        // When value is undefined, it's converted to null, and we should find no matching agent
        expect(agent).toBeUndefined()
    })

    test('getBasesConhecimentosByValue finds agent with null value when passed undefined', () => {
        // Add an agent with null value
        const agentsWithNull = [
            ...mockAgents,
            {
                valueAgente: null,
                labelAgente: 'Null Agent',
                selected: false,
                disabled: false,
                icon: 'null-icon'
            }
        ]

        queryClient.setQueryData(['basesConhecimentos'], agentsWithNull)

        const agent = getBasesConhecimentosByValue(queryClient, undefined)

        expect(agent).toBeDefined()
        expect(agent?.valueAgente).toBeNull()
        expect(agent?.labelAgente).toBe('Null Agent')
    })
})

describe('BasesConhecimentosAccordion - Edge Cases', () => {
    test('renders correctly when agents list is undefined', async () => {
        const { getByText, getByTestId } = renderWithQueryClient(
            <BasesConhecimentosAccordion
                {...defaultProps}
                expanded={true}
            />
        )

        await waitFor(() => {
            expect(getByText('Test Agents')).toBeInTheDocument()
            const listElement = getByTestId('fixed-size-list')
            expect(listElement).toHaveStyle({ height: '0px' })
        })
    })

    test('renderRow returns null when agents is undefined', async () => {
        const { getByTestId } = renderWithQueryClient(
            <BasesConhecimentosAccordion
                {...defaultProps}
                expanded={true}
            />
        )

        await waitFor(() => {
            const listElement = getByTestId('fixed-size-list')
            expect(listElement).toBeInTheDocument()
            expect(listElement.childElementCount).toBe(0)
        })
    })

    test('component renders correctly with empty agents array', async () => {
        const { getByText, getByTestId } = renderWithQueryClient(
            <BasesConhecimentosAccordion
                {...defaultProps}
                expanded={true}
            />,
            { basesConhecimentos: [] }
        )

        await waitFor(() => {
            expect(getByText('Test Agents')).toBeInTheDocument()
            const listElement = getByTestId('fixed-size-list')
            expect(listElement).toHaveStyle({ height: '0px' })
            expect(listElement.childElementCount).toBe(0)
        })
    })
})
